"""The worker loop: one step at a time, deliver a message or move the job on."""
import asyncio
import json
import secrets
import traceback
import urllib.error
import urllib.request
from contextlib import contextmanager, suppress

import agents
import claude
import db
import router
import sample
import school
import scores
import search
import signing

IDLE_SECONDS = 0.3
LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # no proxy: stay local

conn = None  # the worker's own database connection, opened by run()
_address = _loop = _step = None
# job id -> Principal's picks for the checker and balancer, and why each Maker failed.
team = {}  # in memory only: a restart fails open jobs


class SendRefused(Exception):
    """The router refused our message. The text says why."""


def end_job(conn, job_id, status, reason):
    """End an open job and drop its waiting messages. The caller holds the transaction."""
    if not conn.in_transaction:
        raise RuntimeError("end_job must be inside a transaction")
    ended = conn.execute(
        "UPDATE jobs SET status = ?, waiting_for = NULL WHERE id = ?"
        " AND status NOT IN ('approved', 'rejected', 'failed', 'stopped')", (status, job_id))
    if not ended.rowcount:
        return
    conn.execute("UPDATE messages SET status = 'refused', refusal = ?"
                 " WHERE job = ? AND status = 'queued'", (reason, job_id))
    conn.execute("UPDATE messages SET status = 'done' WHERE job = ? AND status = 'working'",
                 (job_id,))
    db.log_event(conn, job_id, "code", "parent", {"status": status}, reason)


def set_waiting(conn, job_id, waiting_for):
    """Say whose turn it is. The caller holds the transaction."""
    if not conn.in_transaction:
        raise RuntimeError("set_waiting must be inside a transaction")
    # The job's status too: a later new job lifts the network's stopped flag.
    changed = conn.execute(
        "UPDATE jobs SET waiting_for = ? WHERE id = ? AND status IN ('drafting', 'working')"
        " AND (SELECT stopped FROM network) = 0", (waiting_for, job_id))
    if not changed.rowcount:
        raise claude.Stopped("the job is no longer open")


def _post(url, body):
    try:
        with LOCAL.open(url, data=body, timeout=30) as reply:
            return json.load(reply)
    except urllib.error.HTTPError as error:
        if error.code != 403:  # 403 is the router's "refused", with the reason inside
            raise
        return json.load(error)


async def send(sender, receiver, job, kind, content, reason):
    """Sign a message with the sender's key and post it, like any other agent."""
    message = {"sender": sender, "receiver": receiver, "job": job, "type": kind,
               "content": content, "reason": reason[:500], "time": db.utc_now(),
               "nonce": secrets.token_hex(16)}
    body = json.dumps(signing.sign(message, signing.load_key(sender))).encode()
    result = await asyncio.to_thread(_post, _address + "/messages", body)
    if result["status"] == "refused":
        raise SendRefused(result["refusal"])
    return result


def is_open(job_id):  # still being worked on, with STOP not pressed
    return conn.execute("SELECT 1 FROM jobs WHERE id = ? AND status IN ('drafting', 'working')"
                        " AND (SELECT stopped FROM network) = 0", (job_id,)).fetchone() is not None


@contextmanager
def open_job(job_id):  # a transaction that writes only if the job is still open
    with db.transaction(conn):
        if not is_open(job_id):
            raise claude.Stopped("the job is no longer open")
        yield


def get_job(job_id):
    return conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()


def lesson_text(job):
    return "{title}\n\n{text}".format(**json.loads(job["lesson"]))


def hooks(job_id):  # for claude.ask: count each try, give up once this job is over
    def count():
        with open_job(job_id):
            conn.execute("UPDATE jobs SET claude_calls = claude_calls + 1 WHERE id = ?", (job_id,))
    return {"on_attempt": count, "should_stop": lambda: not is_open(job_id)}


async def draft_lesson(job):
    lesson = await agents.draft_lesson(job["goal"], sample.QUIZ, **hooks(job["id"]))
    content = {"kind": "lesson", **{key: lesson[key] for key in ("pattern", "title", "text")}}
    await send("principal", "parent", job["id"], "work", content, lesson["reason"])


async def hire(job):
    """Principal hires (after a failed worksheet, only a Maker). The router refuses bad picks."""
    job_id, again = job["id"], json.loads(job["tried_makers"] or "[]")

    def find(skill, can_send):
        found = search.find(conn, skill, can_send, job)
        names = ", ".join(f"{a['name']} ({a['score']})" for a in found) or "nobody"
        with open_job(job_id):  # the parent sees what was discovered
            db.log_event(conn, job_id, "principal", "network", {"skill": skill, "found": found},
                         f"Principal searched for {skill} and found: {names}")
        return found

    needs = ["maker"] if again else ["maker", "checker", "balancer"]
    picks = await agents.hire(job["goal"], needs, find, **hooks(job_id))
    team.setdefault(job_id, {}).update({role: picks[role] for role in needs if role != "maker"})
    task = {"kind": "worksheet", "lesson": lesson_text(job), "count": 5}
    await send("principal", picks["maker"]["agent"], job_id, "task", task, picks["maker"]["reason"])


async def run_task(message):
    """The helper accepts its task, does it and reports back to Principal."""
    job_id, helper, task = message["job"], message["receiver"], json.loads(message["content"])
    if task["kind"] == "week":
        return  # STEP 5A: the balancer plans the week
    reply = "work" if task["kind"] == "worksheet" else "verdict"
    with db.transaction(conn):
        set_waiting(conn, job_id, f"{helper}:accept")
    await send(helper, "principal", job_id, "accept", {"task": message["nonce"]}, "Task accepted.")
    with db.transaction(conn):
        set_waiting(conn, job_id, f"{helper}:{reply}")
    if reply == "work":
        answer = await agents.make_worksheet(helper, task, **hooks(job_id))
        content = {key: answer[key] for key in ("questions", "answer_key")} | {"kind": "worksheet"}
    else:
        answer = await agents.check_worksheet(task, **hooks(job_id))
        content = {key: answer[key] for key in ("result", "wrong_ids", "matches_lesson")}
    await send(helper, "principal", job_id, reply, content, answer["reason"])


async def take_work(message):
    """Code takes in a lesson or worksheet. The check task never says what code found."""
    job_id, content = message["job"], json.loads(message["content"])
    if content["kind"] == "lesson":
        lesson = {key: content[key] for key in ("pattern", "title", "text")}
        with db.transaction(conn):
            set_waiting(conn, job_id, None)
            conn.execute("UPDATE jobs SET lesson = ?, status = 'lesson_review' WHERE id = ?",
                         (json.dumps(lesson), job_id))
    if content["kind"] != "worksheet":
        return  # STEP 5A: the week and the pack
    sheet = {key: content[key] for key in ("questions", "answer_key")}
    wrong = school.wrong_answers(**sheet)
    found = "; ".join(
        f"question {q['id']}: {q['a']} {q['op']} {q['b']} = {school.solve(q['a'], q['op'], q['b'])},"
        f" the key says {sheet['answer_key'][str(q['id'])]}"
        for q in sheet["questions"] if q["id"] in wrong)
    with db.transaction(conn):
        set_waiting(conn, job_id, "principal:task")
        conn.execute("UPDATE jobs SET worksheet = ? WHERE id = ?", (json.dumps(sheet), job_id))
        db.log_event(conn, job_id, "code", "parent", {"wrong_ids": wrong}, "Code checked the"
                     f" answers: {f'wrong on {found}' if wrong else 'all 5 right'}")
    checker = team[job_id]["checker"]
    task = {"kind": "check", "lesson": lesson_text(get_job(job_id)), **sheet}
    await send("principal", checker["agent"], job_id, "task", task, checker["reason"])


async def take_verdict(message):
    """A worksheet fails on a wrong answer (code decides, from the saved worksheet) or when the
    Checker says it does not match the lesson. Only a wrong key changes scores."""
    job_id, verdict = message["job"], json.loads(message["content"])
    job = get_job(job_id)
    wrong = school.wrong_answers(**json.loads(job["worksheet"]))
    matches = verdict["matches_lesson"]
    if not wrong and matches:
        note = "The worksheet passed the code check."
        if verdict["result"] != "pass":
            note += " The Answer Checker disagreed and said fail, but the sums are right."
        with db.transaction(conn):
            set_waiting(conn, job_id, None)
            db.log_event(conn, job_id, "code", "parent", verdict, note)
        return  # STEP 5A: hire the balancer's week here. Until then the job stays 'working'.
    with open_job(job_id):  # all or nothing: scores, the failed maker and what happens next
        if wrong:
            scores.wrong_key(conn, job["maker"], job["checker"], verdict["result"] == "pass",
                             job_id)
        tried = json.loads(job["tried_makers"] or "[]") + [job["maker"]]
        conn.execute("UPDATE jobs SET worksheet = NULL, tried_makers = ? WHERE id = ?",
                     (json.dumps(tried), job_id))
        name = conn.execute("SELECT name FROM agents WHERE id = ?", (job["maker"],)).fetchone()[0]
        if not wrong:
            why = f"{name} sent questions that did not match the lesson"
        elif matches:
            why = f"{name} sent a wrong answer key"
        else:
            why = f"{name} sent a wrong answer key and questions that did not match the lesson"
        failed = team.setdefault(job_id, {}).setdefault("failed", [])
        failed.append(why)
        found = ["the code check found a wrong answer"] if wrong else []
        if not matches:
            found.append("the Answer Checker says it does not match the lesson")
        db.log_event(conn, job_id, "code", "parent",
                     {"wrong_ids": wrong, "matches_lesson": matches},
                     f"The worksheet was thrown away: {' and '.join(found)}."
                     + ("" if wrong else " No score changes."))
        if search.find(conn, "make-fraction-worksheet", "work", get_job(job_id)):
            set_waiting(conn, job_id, "principal:task")  # Principal hires another
        else:
            end_job(conn, job_id, "failed", f"No worksheet was delivered: {'; '.join(failed)}."
                    " You can start a new job.")


async def deliver(message):
    handlers = {"task": run_task, "redo": run_task, "work": take_work, "verdict": take_verdict}
    handler = handlers.get(message["type"])
    if handler:  # "accept" needs nothing more than being marked done
        await handler(message)


def take_next():
    """The oldest waiting message (now marked 'working'), else a job that needs Principal."""
    with db.transaction(conn):
        if router.is_stopped(conn):
            return None, None
        message = conn.execute(
            "SELECT messages.* FROM messages JOIN jobs ON jobs.id = messages.job"
            " WHERE messages.status = 'queued' AND jobs.status IN ('drafting', 'working')"
            " ORDER BY messages.id LIMIT 1").fetchone()
        if message:
            conn.execute("UPDATE messages SET status = 'working' WHERE id = ?", (message["id"],))
            return message, None
        return None, conn.execute(
            "SELECT * FROM jobs WHERE is_sample = 0 AND ("
            "(status = 'drafting' AND waiting_for = 'principal:work') OR"
            "(status = 'working' AND waiting_for = 'principal:task'))").fetchone()


def fail(job_id, reason):
    with db.transaction(conn):
        end_job(conn, job_id, "failed", reason)  # no score change


async def step():
    """One step. True if a message was delivered, so the next one need not wait."""
    message, job = take_next()
    if not (message or job):
        return False
    job_id = message["job"] if message else job["id"]
    try:
        if message:
            await deliver(message)
            conn.execute("UPDATE messages SET status = 'done'"
                         " WHERE id = ? AND status = 'working'", (message["id"],))
        elif job["status"] == "drafting":
            await draft_lesson(job)
        else:
            await hire(job)
    except claude.Stopped:
        pass
    except claude.ClaudeFailed as why:
        fail(job_id, str(why))
    except SendRefused as why:
        fail(job_id, f"A message was refused: {why}")
    except Exception:
        traceback.print_exc()
        fail(job_id, "internal error")
    return message is not None


async def run(address):
    """Runs forever. Each step is its own task, so STOP can cancel it and not the loop."""
    global conn, _address, _loop, _step
    conn, _address, _loop = db.connect(), address, asyncio.get_running_loop()
    try:
        with db.transaction(conn):
            for job in conn.execute("SELECT id FROM jobs"
                                    " WHERE status IN ('drafting', 'working')").fetchall():
                end_job(conn, job["id"], "failed", "The program was restarted")
        while True:
            _step = asyncio.create_task(step())
            await asyncio.wait({_step})  # does not raise if the step was cancelled
            error = None if _step.cancelled() else _step.exception()
            if error:  # even the error handling failed: report, go on
                traceback.print_exception(error)
            if error or _step.cancelled() or not _step.result():
                await asyncio.sleep(IDLE_SECONDS)
    finally:  # the server is closing
        if _step and not _step.done():
            _step.cancel()
            await asyncio.wait({_step})
        _loop = _step = None
        conn.close()


def cancel_current():
    """STOP calls this from another thread, after STOP is committed."""
    loop, task = _loop, _step
    if loop and task:
        with suppress(RuntimeError):  # the loop has already closed
            loop.call_soon_threadsafe(task.cancel)
