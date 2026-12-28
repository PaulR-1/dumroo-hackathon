"""The worker loop: one step at a time, deliver a message or move the job on."""
import asyncio
import json
import secrets
import traceback
import urllib.error
import urllib.request

import claude
import db
import router
import signing

IDLE_SECONDS = 0.3
# No proxy: these messages must never leave this computer.
LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))

conn = None  # the worker's own database connection, opened by run()
_address = _loop = _step = None


class SendRefused(Exception):
    """The router refused our message. The text says why."""


# ---- Jobs ----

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


# ---- Sending ----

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


# ---- What each step does ----

async def draft_lesson(job):
    """STEP 4A: Principal drafts the lesson."""


async def hire(job):
    """STEP 4A: Principal hires the helpers."""


async def run_task(message):
    """STEP 4A: the receiving helper does its task (or redo)."""


async def take_work(message):
    """STEP 4A: code takes in finished work."""


async def take_verdict(message):
    """STEP 4A: code takes in the Checker's verdict."""


async def deliver(message):
    handler = {"task": run_task, "redo": run_task, "work": take_work,
               "verdict": take_verdict}.get(message["type"])
    if handler:  # "accept" needs nothing more than being marked done
        await handler(message)


# ---- The loop ----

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
            busy = False
            if not _step.cancelled():
                if _step.exception():  # even the error handling failed: report, go on
                    traceback.print_exception(_step.exception())
                else:
                    busy = _step.result()
            if not busy:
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
        try:
            loop.call_soon_threadsafe(task.cancel)
        except RuntimeError:  # the loop has already closed
            pass
