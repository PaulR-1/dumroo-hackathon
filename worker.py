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
import school
import scores
import search
import signing

IDLE_SECONDS = 0.3
AGAIN = "You can start a new job."
LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # no proxy: stay local

conn = None  # the worker's own database connection, opened by run()
_address = _loop = _step = None
# job id -> the Mayor's picks for the checker and balancer, why each Maker failed, and whether
# the week has had its one redo.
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


def grade(job):
    return json.loads(job["student"])["grade"]


def worksheet_task(job):
    return {"kind": "worksheet", "lesson": lesson_text(job), "grade": grade(job), "count": 5,
            "notes": json.loads(job["student"]).get("notes", "")}


def week_task(job):
    return {"kind": "week", "lesson_minutes": school.LESSON_MINUTES,
            "worksheet_minutes": school.WORKSHEET_MINUTES,
            "free_minutes": json.loads(job["free_minutes"]), "daily_limit": job["daily_limit"]}


def pack_summary(job, blocks):
    """The pack in plain words, written by code from what was saved."""
    names = dict(conn.execute("SELECT id, name FROM agents").fetchall())
    days = []
    for day in router.DAYS:
        parts = [f"{b['item']} {b['minutes']} minutes" for b in blocks if b["day"] == day]
        if parts:
            days.append(f"{day}: {' and '.join(parts)}")
    return (f"Lesson: {json.loads(job['lesson'])['title']}. The worksheet was made by"
            f" {names[job['maker']]} and checked by {names[job['checker']]}; code found all 5"
            f" answers right. The week, planned by {names[job['balancer']]}: {'; '.join(days)}.")


def hooks(job_id):  # for claude.ask: count each try, give up once this job is over
    def count():
        with open_job(job_id):
            conn.execute("UPDATE jobs SET claude_calls = claude_calls + 1 WHERE id = ?", (job_id,))
    return {"on_attempt": count, "should_stop": lambda: not is_open(job_id)}


async def draft_lesson(job):
    student = {**json.loads(job["student"]), "goal": job["goal"]}
    lesson = await agents.draft_lesson(student, **hooks(job["id"]))
    content = {"kind": "lesson", **{key: lesson[key] for key in ("pattern", "title", "text")}}
    await send("mayor", "parent", job["id"], "work", content, lesson["reason"])


async def hire(job):
    """The Mayor hires (after a failed worksheet, only a Maker). The router refuses bad picks."""
    job_id, again = job["id"], json.loads(job["tried_makers"] or "[]")

    def find(skill, can_send):
        found = search.find(conn, skill, can_send, job)
        names = ", ".join(f"{a['name']} (score {a['score']})" for a in found) or "nobody"
        role = next((role[0] for role in agents.ROLES.values() if role[1] == skill), "a helper")
        with open_job(job_id):  # the parent sees what was discovered
            db.log_event(conn, job_id, "mayor", "network", {"skill": skill, "found": found},
                         f"The Mayor looked for: {role}. It found: {names}.")
        return found

    needs = ["maker"] if again else ["maker", "checker", "balancer"]
    picks = await agents.hire(job["goal"], needs, find, **hooks(job_id))
    team.setdefault(job_id, {}).update({role: picks[role] for role in needs if role != "maker"})
    task = worksheet_task(job)
    await send("mayor", picks["maker"]["agent"], job_id, "task", task, picks["maker"]["reason"])


async def run_task(message):
    """The helper accepts its task (or redo), does it and reports back to the Mayor."""
    job_id, helper, task = message["job"], message["receiver"], json.loads(message["content"])
    reply = "verdict" if task["kind"] == "check" else "work"
    with db.transaction(conn):
        set_waiting(conn, job_id, f"{helper}:accept")
    await send(helper, "mayor", job_id, "accept", {"task": message["nonce"]},
               "I accept this task.")
    with db.transaction(conn):
        set_waiting(conn, job_id, f"{helper}:{reply}")
    if task["kind"] == "week":
        answer = await agents.plan_week(task, **hooks(job_id))
        content = {"kind": "week", "blocks": answer["blocks"]}
    elif task["kind"] == "worksheet":
        answer = await agents.make_worksheet(helper, task, **hooks(job_id))
        content = {key: answer[key] for key in ("questions", "answer_key")} | {"kind": "worksheet"}
    else:
        answer = await agents.check_worksheet(task, **hooks(job_id))
        content = {key: answer[key] for key in ("answers", "fits")}
    await send(helper, "mayor", job_id, reply, content, answer["reason"])


async def take_work(message):
    """Code takes in what was sent. The check task never holds a sum or the key."""
    job_id, content = message["job"], json.loads(message["content"])
    if content["kind"] == "lesson":
        lesson = {key: content[key] for key in ("pattern", "title", "text")}
        with db.transaction(conn):
            set_waiting(conn, job_id, None)
            conn.execute("UPDATE jobs SET lesson = ?, status = 'lesson_review' WHERE id = ?",
                         (json.dumps(lesson), job_id))
    if content["kind"] == "week":
        await take_week(job_id, content["blocks"])
    if content["kind"] == "pack":
        with db.transaction(conn):
            set_waiting(conn, job_id, None)  # raises if the job is no longer open
            conn.execute("UPDATE jobs SET status = 'pack_review' WHERE id = ?", (job_id,))
    if content["kind"] != "worksheet":
        return
    sheet = {key: content[key] for key in ("questions", "answer_key")}
    with db.transaction(conn):
        set_waiting(conn, job_id, "mayor:task")
        conn.execute("UPDATE jobs SET worksheet = ? WHERE id = ?", (json.dumps(sheet), job_id))
    checker, job = team[job_id]["checker"], get_job(job_id)
    # Only the id and the words: the Checker solves each question blind.
    task = {"kind": "check", "lesson": lesson_text(job), "grade": grade(job),
            "questions": [{"id": q["id"], "words": q["words"]} for q in sheet["questions"]]}
    await send("mayor", checker["agent"], job_id, "task", task, checker["reason"])


async def take_week(job_id, blocks):
    """Code checks the week. It gets one redo; failing that too costs points and ends the job."""
    job, notes = get_job(job_id), team.setdefault(job_id, {})
    task = week_task(job)
    problems = school.week_problems(blocks, task["lesson_minutes"], task["worksheet_minutes"],
                                    task["free_minutes"], task["daily_limit"])
    found = "; ".join(problems)
    with open_job(job_id):  # all or nothing: the log, the score and what happens next
        db.log_event(conn, job_id, "code", "parent", {"problems": problems},
                     f"Code checked the week plan: "
                     f"{found or 'it fits the free time and the daily limit.'}")
        if not problems:
            conn.execute("UPDATE jobs SET week = ? WHERE id = ?",
                         (json.dumps({"blocks": blocks}), job_id))
            set_waiting(conn, job_id, "mayor:work")
        elif not notes.get("redo"):
            set_waiting(conn, job_id, "mayor:redo")
        else:
            scores.failed_redo(conn, job["balancer"], job_id)
            end_job(conn, job_id, "failed", "No pack was made: the week plan still failed after"
                    f" a redo ({found}). You can start a new job.")
            return
    if problems:
        notes["redo"] = True
        await send("mayor", job["balancer"], job_id, "redo", {**task, "problems": problems},
                   f"Please plan the week again: {found}.")
    else:
        await send("mayor", "parent", job_id, "work",
                   {"kind": "pack", "summary": pack_summary(job, blocks)},
                   "Your lesson, worksheet and week plan are ready. Please read them and"
                   " decide.")


def numbered(ids):
    """"question 2" or "questions 2, 4"."""
    return f"question{'s' if len(ids) > 1 else ''} {', '.join(map(str, ids))}"


def what_code_found(sums, wrong, differ):
    """Code's plain sentences, shown after the Checker's verdict."""
    if wrong:
        return " ".join(f"Question {one['id']} is wrong. Its sum gives {one['right']}, but the key"
                        f" says {one['key']}." for one in sums if one["id"] in wrong)
    if differ:
        return ("The key matches its sums. But the Answer Checker got a different answer on"
                f" {numbered(differ)}. Nobody is proven wrong, so no score changes.")
    return "All 5 are right and the Answer Checker agreed. Code confirmed it."


async def take_verdict(message):
    """Code compares the key with its own sums and with the Checker's answers. A worksheet is
    thrown away if the key is wrong, the Checker differs or it does not fit. Only a wrong key,
    which code can prove, changes scores."""
    job_id, verdict = message["job"], json.loads(message["content"])
    job = get_job(job_id)
    sheet = json.loads(job["worksheet"])
    key, answers, fits = sheet["answer_key"], verdict["answers"], verdict["fits"]
    wrong = school.wrong_answers(sheet["questions"], key)
    differ = school.different_answers(key, answers)
    sums = [{"id": q["id"], "sum": q["sum"], "right": school.solve(q["sum"]),
             "key": key[str(q["id"])], "checker": answers[str(q["id"])]}
            for q in sorted(sheet["questions"], key=lambda q: q["id"])]
    found = {"wrong_ids": wrong, "differ_ids": differ, "fits": fits}
    passed = not wrong and not differ and fits
    with open_job(job_id):  # all or nothing: the log, scores and what happens next
        db.log_event(conn, job_id, "code", "parent", {**found, "sums": sums},
                     f"Code checked the answers: {what_code_found(sums, wrong, differ)}")
        if passed:
            set_waiting(conn, job_id, "mayor:task")
        else:
            throw_away(job, found)
    if passed:
        balancer = team[job_id]["balancer"]
        await send("mayor", balancer["agent"], job_id, "task", week_task(job),
                   balancer["reason"])


def throw_away(job, found):
    """Drop this worksheet and have the Mayor hire another Maker. The caller holds open_job."""
    job_id, wrong, differ, fits = job["id"], found["wrong_ids"], found["differ_ids"], found["fits"]
    if wrong:
        scores.wrong_key(conn, job["maker"], job["checker"], not differ, job_id)
    tried = json.loads(job["tried_makers"] or "[]") + [job["maker"]]
    conn.execute("UPDATE jobs SET worksheet = NULL, tried_makers = ? WHERE id = ?",
                 (json.dumps(tried), job_id))
    name = conn.execute("SELECT name FROM agents WHERE id = ?", (job["maker"],)).fetchone()[0]
    why, seen = [], []
    if wrong:
        why.append("a wrong answer key")
        seen.append("the code check found a wrong answer")
    elif differ:
        why.append("answers the Answer Checker did not agree with")
        seen.append("the Answer Checker got a different answer")
    if not fits:
        why.append("questions that did not fit the lesson and grade")
        seen.append("the Answer Checker says it does not fit the lesson and grade")
    failed = team.setdefault(job_id, {}).setdefault("failed", [])
    failed.append(f"{name} sent {' and '.join(why)}")
    db.log_event(conn, job_id, "code", "parent", found,
                 f"The worksheet was thrown away: {' and '.join(seen)}."
                 + ("" if wrong else " No score changes."))
    if search.find(conn, "make-math-worksheet", "work", get_job(job_id)):
        set_waiting(conn, job_id, "mayor:task")  # The Mayor hires another
    else:
        end_job(conn, job_id, "failed", f"No worksheet was delivered: {'; '.join(failed)}."
                " You can start a new job.")


async def deliver(message):
    handlers = {"task": run_task, "redo": run_task, "work": take_work, "verdict": take_verdict}
    handler = handlers.get(message["type"])
    if handler:  # "accept" needs nothing more than being marked done
        await handler(message)


def take_next():
    """The oldest waiting message (now marked 'working'), else a job that needs the Mayor."""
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
            "(status = 'drafting' AND waiting_for = 'mayor:work') OR"
            "(status = 'working' AND waiting_for = 'mayor:task'))").fetchone()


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
        fail(job_id, f"The job stopped because of a problem with Claude: {why}. {AGAIN}")
    except SendRefused as why:
        fail(job_id, f"A message was refused: {why}. {AGAIN}")
    except Exception:
        traceback.print_exc()
        fail(job_id, f"The program had a problem. {AGAIN}")
    return message is not None


async def run(address):
    """Runs forever. Each step is its own task, so STOP can cancel it and not the loop."""
    global conn, _address, _loop, _step
    conn, _address, _loop = db.connect(), address, asyncio.get_running_loop()
    try:
        with db.transaction(conn):
            for job in conn.execute("SELECT id FROM jobs"
                                    " WHERE status IN ('drafting', 'working')").fetchall():
                end_job(conn, job["id"], "failed",
                        f"The program was restarted, so this job could not go on. {AGAIN}")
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
