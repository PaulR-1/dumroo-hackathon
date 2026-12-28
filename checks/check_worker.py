"""python -m checks.check_worker"""
import asyncio
import os
import shutil
import socket
import tempfile
import threading
import time

# Set first, so this can never touch the real data folder.
folder = tempfile.mkdtemp()
os.environ["DUMROO_DATA_DIR"] = folder

import uvicorn  # noqa: E402

import app, claude, db, reset, worker  # noqa: E401, E402

reset.reset(folder)
# No one presses Setup in a check, so this process counts it as done. check_setup.py tests Setup.
claude.ready = True
conn = db.connect()
started = time.time()
SHEET = {"kind": "worksheet",
         "questions": [{"id": n, "words": "What is one half plus one third?", "sum": "1/2 + 1/3"} for n in range(1, 6)],
         "answer_key": {str(n): "5/6" for n in range(1, 6)}}


def one(sql, *values):
    return conn.execute(sql, values).fetchone()[0]


def all_scores():
    return dict(conn.execute("SELECT id, score FROM agents").fetchall())


def job_status(job):
    return one("SELECT status FROM jobs WHERE id = ?", job)


def message_status(number):
    return one("SELECT status FROM messages WHERE id = ?", number)


def new_job(status="working", waiting_for=None):
    with db.transaction(conn):
        return conn.execute("INSERT INTO jobs (family, goal, status, waiting_for)"
                            " VALUES ('Your family', 'A goal', ?, ?)",
                            (status, waiting_for)).lastrowid


def send(job):
    """Give BrightPage the turn, then send a real signed message through /messages."""
    with db.transaction(conn):
        worker.set_waiting(conn, job, "brightpage:work")
    return asyncio.run(worker.send("brightpage", "mayor", job, "work", SHEET, "One sentence."))["id"]


def refused(send_it, why):
    try:
        send_it()
    except (worker.SendRefused, claude.Stopped, RuntimeError) as error:
        assert why in str(error), error
    else:
        raise AssertionError(f"not refused: {why}")


def wait(condition):
    end = time.time() + 5
    while not condition():
        assert time.time() < end, "timed out"
        time.sleep(0.02)


seen, delay = [], 0.6


async def slow_deliver(message):
    """Stands in for the agents, to watch the loop. It only counts and waits."""
    seen.append(("start", message["id"]))
    try:
        await asyncio.sleep(delay)
    except asyncio.CancelledError:
        seen.append(("cancelled", message["id"]))
        raise
    seen.append(("end", message["id"]))


async def no_claude(*args, **kwargs):
    raise AssertionError("check_worker must not call Claude")


async def idle_step(job):
    """Stands in for the Mayor's two steps, which would call Claude."""


claude.ask = no_claude
worker.draft_lesson = worker.hire = idle_step
worker.deliver = slow_deliver
with socket.socket() as probe:
    probe.bind(("127.0.0.1", 0))
    address = f"http://127.0.0.1:{probe.getsockname()[1]}"
# lifespan off: only the worker started below may run.
server = uvicorn.Server(uvicorn.Config(app.app, host="127.0.0.1", port=int(address.split(":")[-1]),
                                       log_level="critical", lifespan="off"))
loop = asyncio.new_event_loop()
threading.Thread(target=loop.run_until_complete, args=(server.serve(),), daemon=True).start()
wait(lambda: server.started)


def start_worker():
    running = asyncio.run_coroutine_threadsafe(worker.run(address), loop)
    wait(lambda: worker._step is not None)
    return running


scores_before = all_scores()
worker.cancel_current()  # safe before the loop ever started
running = start_worker()

# ---- Delivery ----
job = new_job()
first = send(job)
wait(lambda: seen)
second = send(job)
assert message_status(first) == "working" and message_status(second) == "queued"
wait(lambda: message_status(second) == "done")
time.sleep(1)
assert seen == [("start", first), ("end", first), ("start", second), ("end", second)], seen
assert message_status(first) == "done"
print("each queued message is delivered exactly once; the second waits for the first")

# ---- STOP ----
seen.clear()
delay = 30
first = send(job)
wait(lambda: seen)
second = send(job)
with db.transaction(conn):
    conn.execute("UPDATE network SET stopped = 1")
    worker.end_job(conn, job, "stopped", "STOP pressed")
pressed = time.time()
worker.cancel_current()
wait(lambda: ("cancelled", first) in seen)
assert time.time() - pressed < 2
time.sleep(1)
assert seen == [("start", first), ("cancelled", first)], seen
assert (job_status(job), message_status(first), message_status(second)) == ("stopped", "done", "refused")
assert one("SELECT refusal FROM messages WHERE id = ?", second) == "STOP pressed"
assert one("SELECT COUNT(*) FROM messages WHERE job = ? AND receiver = 'parent' AND reason = "
           "'STOP pressed'", job) == 1
assert not running.done()
late = lambda: asyncio.run(worker.send("brightpage", "mayor", job, "work", SHEET, "Late."))
refused(late, "stopped")
conn.execute("UPDATE network SET stopped = 0")  # as a new job would
refused(late, "not ready")
refused(lambda: send(job), "no longer open")
with db.transaction(conn):
    worker.end_job(conn, job, "failed", "again")
assert job_status(job) == "stopped"
refused(lambda: worker.end_job(conn, job, "failed", "x"), "transaction")
print("STOP cancels the slow step; nothing later is delivered; a late send is refused, "
      "even after the flag lifts; an ended job stays ended")

delay = 0.1
again = send(new_job())
wait(lambda: message_status(again) == "done")
print("the loop still works for a new job")


# ---- Errors in a step ----
def broken(error):
    async def deliver(message):
        if error:
            raise error
        await worker.send("brightpage", "parent", message["job"], "work", SHEET, "Wrong receiver.")
    return deliver


for error, reason in ((claude.ClaudeFailed("the usage limit is reached"), "usage limit"),
                      (ValueError("a test error, this traceback is expected"), "The program had a problem"),
                      (None, "A message was refused: wrong receiver")):
    worker.deliver = broken(error)
    job = new_job()
    number = send(job)
    wait(lambda: job_status(job) == "failed")
    assert reason in one("SELECT reason FROM messages WHERE job = ? AND receiver = 'parent'"
                         " AND type = 'event'", job) and message_status(number) == "done"
worker.deliver = slow_deliver
assert not running.done()
print("a Claude failure, a crash and a refused send fail the job with a reason; the loop survives")

# ---- Idle and restart ----
review = new_job("lesson_review")
waiting = new_job("drafting", "mayor:work")
rows = one("SELECT COUNT(*) FROM messages")
time.sleep(1)
assert (job_status(waiting), one("SELECT COUNT(*) FROM messages")) == ("drafting", rows)
seen.clear()
delay = 30
job = new_job()
first = send(job)
wait(lambda: seen)
second = send(job)
running.cancel()  # the server closing in the middle of a step
wait(lambda: worker._step is None)
assert seen == [("start", first), ("cancelled", first)] and job_status(job) == "working"
worker.cancel_current()  # safe with no loop
running = start_worker()
wait(lambda: job_status(job) == "failed")
assert job_status(waiting) == "failed" and job_status(review) == "lesson_review"
assert (message_status(first), message_status(second)) == ("done", "refused")
assert one("SELECT COUNT(*) FROM messages WHERE job = ? AND reason LIKE "
           "'The program was restarted%'", job) == 1
print("closing cancels the step; a restart fails leftover jobs and leaves lesson_review")

assert all_scores() == scores_before and one("SELECT COUNT(*) FROM score_changes WHERE job > 9") == 0
print("no score changed")

running.cancel()
wait(lambda: worker._step is None)
server.should_exit = True
conn.close()
shutil.rmtree(folder, ignore_errors=True)
print(f"PASS in {time.time() - started:.1f} s")
