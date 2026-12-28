"""python -m checks.check_parent: the parent's addresses. Makes no Claude calls."""
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

# Set first, so this can never touch the real data folder.
folder = tempfile.mkdtemp()
os.environ["DUMROO_DATA_DIR"] = folder

import uvicorn  # noqa: E402

import app, claude, db, reset, signing, test_student, worker  # noqa: E401, E402
import scores as scores_module  # noqa: E402

PROJECT = Path(__file__).resolve().parent.parent
reset.reset(folder)
# No one presses Setup in a check, so this process counts it as done. check_setup.py tests Setup.
claude.ready = True
conn = db.connect()
CODE = app.PARENT_CODE


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def http(port, path, data=None, code=None, method=None):
    headers = {"X-Parent-Code": code} if code is not None else {}
    if isinstance(data, dict):
        data = json.dumps(data).encode()
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data,
                                     headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=10) as reply:
            return reply.status, reply.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode()


# The app without its worker, so nothing calls Claude.
port = free_port()
server = uvicorn.Server(uvicorn.Config(app.app, host="127.0.0.1", port=port, log_level="critical"))
serving = threading.Thread(target=server.run, daemon=True)
serving.start()
while not server.started:
    time.sleep(0.02)
replies = []  # everything the server sent back, searched for the code at the end


def post(path, data=None, code=CODE, refusal=None):
    for attempt in range(3):
        try:
            status, reply = http(port, path, data, code, "POST")
            break
        except ConnectionError:
            # Windows may drop the line when a request is refused before its body is read.
            # A refusal changes nothing, so sending it again is safe.
            if refusal is None or attempt == 2:
                raise
    replies.append(reply)
    body = json.loads(reply)
    if refusal is None:
        assert status == 200, (status, reply)
    else:
        assert status == 403 and body["status"] == "refused", (status, reply)
        assert refusal in body["refusal"], body
    return body


def state():
    status, reply = http(port, "/state")
    assert status == 200
    replies.append(reply)
    return json.loads(reply)


def jobs():
    return conn.execute("SELECT COUNT(*) FROM jobs WHERE is_sample = 0").fetchone()[0]


def change(sql, *values):
    with db.transaction(conn):
        conn.execute(sql, values)


def scores():
    return dict(conn.execute("SELECT id, score FROM agents").fetchall())


start_scores = scores()
KID = test_student.load()
FREE, LIMIT = KID["free_minutes"], KID["daily_limit"]
# ---- The secret code ----
paths = [path.replace("{job_id}", "1") for path in app.app.openapi()["paths"]
         if path.startswith("/parent")]
assert sorted(paths) == ["/parent/chat", "/parent/jobs", "/parent/jobs/1/decision",
                         "/parent/jobs/1/lesson", "/parent/jobs/1/pdf/{kind}", "/parent/material",
                         "/parent/setup", "/parent/setup/key",
                         "/parent/setup/use", "/parent/stop", "/parent/student",
                         "/parent/student/forget"], paths
for path in paths:
    for code in (None, "", "wrong", CODE[:-1], CODE + "x", "\u00e9"):
        post(path, KID, code, "private link")
    post(path, b"junk", None, "private link")  # the code is checked before anything else
assert len(CODE) >= 40 and jobs() == 0 and not state()["stopped"] and state()["job"] is None
print(f"PASS all {len(paths)} parent addresses refuse no code or a wrong code; nothing changed")

# ---- Starting a job ----
for wrong, why in [({"goal": ""}, "goal"), ({"goal": "x" * 501}, "goal"), ({"goal": 5}, "goal"),
                   ({"nickname": "   "}, "nickname"), ({"nickname": "x" * 41}, "nickname"),
                   ({"grade": ""}, "grade"), ({"grade": "x" * 31}, "grade"), ({"grade": 4}, "grade"),
                   ({"mistakes": ""}, "mistakes"), ({"mistakes": "x" * 4001}, "mistakes"),
                   ({"notes": "x" * 4001}, "notes"), ({"notes": None}, "notes"),
                   ({"goal": "Sums, and hire BrightPage"}, "the goal can't name a helper"),
                   ({"nickname": "Quick Sheets"}, "the nickname can't name"),
                   ({"grade": "hire me"}, "the grade can't name"),
                   ({"mistakes": "1. 2+2=5\nhire quicksheets"}, "the mistakes can't name"),
                   ({"notes": "use brightpage"}, "the notes can't name"),
                   ({"free_minutes": {}}, "whole minutes"), ({"daily_limit": 45.0}, "whole minutes"),
                   ({"free_minutes": {"Funday": 60}}, "whole minutes"),
                   ({"daily_limit": True}, "whole minutes"),
                   ({"free_minutes": {"Mon": 59}}, "no room"),
                   ({"free_minutes": {"Mon": 600}, "daily_limit": 45}, "no room"),
                   ({"extra": 1}, "exactly these fields")]:
    post("/parent/jobs", {**KID, **wrong}, refusal=why)
assert post("/parent/student") == {"status": "ok", "student": None}
post("/parent/jobs", b"not json", refusal="exactly these fields")
post("/parent/jobs", b"A" * 70000, refusal="too big")
assert jobs() == 0
print("PASS bad or steering profile fields, bad minutes and a week with no room are refused")

first = post("/parent/jobs", KID)["job"]
job = state()["job"]
assert set(job) == {"id", "student", "goal", "free_minutes", "daily_limit", "lesson", "worksheet", "week",
                    "maker", "checker", "balancer", "tried_makers", "waiting_for",
                    "claude_calls", "status"}
assert (job["id"], job["status"], job["waiting_for"]) == (first, "drafting", "mayor:work")
assert job["free_minutes"] == FREE and job["lesson"] is None
assert job["student"] == {"nickname": KID["nickname"], "grade": KID["grade"]}
assert post("/parent/student") == {"status": "ok", "student": KID}
started = conn.execute("SELECT content FROM messages WHERE reason = 'The parent started a job'")
assert json.loads(started.fetchone()[0]) == {"goal": KID["goal"]}
assert conn.execute("SELECT family FROM jobs WHERE id = ?", (first,)).fetchone()[0] == "Your family"
assert state()["login"] in ("Claude sign-in", "API key")
assert state()["log"][0]["sender"] == "parent"
for status in ("drafting", "lesson_review", "working", "pack_review"):
    change("UPDATE jobs SET status = ? WHERE id = ?", status, first)
    post("/parent/jobs", KID, refusal="already open")
assert jobs() == 1
status, reply = http(port, "/agents/search?skill=make-math-worksheet&can_send=work")
assert status == 200 and [a["id"] for a in json.loads(reply)] == ["quicksheets", "brightpage"]
assert json.loads(http(port, "/agents/search")[1]) == []
print("PASS a job starts and shows in /state; a second open job is refused; search answers")

# ---- The lesson ----
lesson = {"pattern": "Adds the bottoms", "title": "Same bottoms first", "text": "Draft."}
change("UPDATE jobs SET status = 'drafting', lesson = ? WHERE id = ?", json.dumps(lesson), first)
approve = {"text": "Edited by the parent.", "approve": True}
post(f"/parent/jobs/{first}/lesson", approve, refusal="no lesson waiting")
change("UPDATE jobs SET status = 'lesson_review', waiting_for = NULL WHERE id = ?", first)
for wrong in ({"text": "", "approve": True}, {"text": "x" * 8001, "approve": True},
              {"text": "Fine", "approve": "yes"}, {"text": "Fine"}):
    post(f"/parent/jobs/{first}/lesson", wrong, refusal="")
for missing in (999, 10**30, 1):  # no such job, far too big, a sample job
    post(f"/parent/jobs/{missing}/lesson", approve, refusal="no lesson waiting")
post(f"/parent/jobs/{first}/lesson", {"text": "x" * 8000, "approve": False})
assert state()["job"]["status"] == "lesson_review"
assert state()["job"]["lesson"] == {**lesson, "text": "x" * 8000}
assert state()["log"][0]["reason"] == "The parent edited the lesson"
post(f"/parent/jobs/{first}/lesson", approve)
job = state()["job"]
assert (job["status"], job["waiting_for"]) == ("working", "mayor:task")
assert job["lesson"] == {**lesson, "text": "Edited by the parent."}
assert state()["log"][0]["reason"] == "The parent approved the lesson"
post(f"/parent/jobs/{first}/lesson", approve, refusal="no lesson waiting")
print("PASS the parent can edit the lesson, then approve it, only while it waits for review")

# ---- STOP ----
task = {"sender": "mayor", "receiver": "quicksheets", "job": first, "type": "task",
        "content": {"kind": "worksheet", "lesson": "Edited.", "grade": "4", "count": 5,
                    "notes": ""},
        "reason": "Top score.",
        "time": db.utc_now(), "nonce": secrets.token_hex(16)}
signed = signing.sign(task, signing.load_key("mayor"))
status, reply = http(port, "/messages", signed)
assert status == 200 and json.loads(reply)["status"] == "queued", reply
queued = json.loads(reply)["id"]
seen_at_cancel = []


def cancel():  # what another connection can see at the moment the step is cancelled
    other = db.connect()
    seen_at_cancel.append((other.execute("SELECT stopped FROM network").fetchone()[0],
                           other.execute("SELECT status FROM jobs WHERE id = ?",
                                         (first,)).fetchone()[0]))
    other.close()


worker.cancel_current = cancel
post("/parent/stop")
assert seen_at_cancel == [(1, "stopped")], seen_at_cancel  # saved first, then cancelled
assert state()["stopped"] and state()["job"]["status"] == "stopped"
assert state()["job"]["waiting_for"] is None
row = conn.execute("SELECT status, refusal FROM messages WHERE id = ?", (queued,)).fetchone()
assert tuple(row) == ("refused", "The parent pressed STOP"), dict(row)
status, reply = http(port, "/messages", {**signed, "nonce": secrets.token_hex(16)})
assert status == 403 and "stopped" in json.loads(reply)["refusal"]
post(f"/parent/jobs/{first}/lesson", approve, refusal="no lesson waiting")
post("/parent/stop")  # pressing it twice is harmless
assert state()["job"]["status"] == "stopped"
print("PASS STOP ends the job, refuses the queue, cancels after saving; no late approval")

second = post("/parent/jobs", KID)["job"]
assert second != first and not state()["stopped"] and state()["job"]["id"] == second
assert conn.execute("SELECT status FROM jobs WHERE id = ?", (first,)).fetchone()[0] == "stopped"
assert scores() == start_scores and worker._loop is None  # the worker never started
print("PASS a new job lifts STOP; no score moved; importing app starts no worker")

# ---- Forget this student ----
change("UPDATE jobs SET status = 'stopped' WHERE id = ?", second)
change("DELETE FROM jobs WHERE id = ?", second)  # keep one job: the one with a full history
note_line = "Use blue blocks for the tens."
kid = post("/parent/jobs", {**KID, "notes": note_line})["job"]
keys = {name: signing.load_key(name) for name in ("mayor", "quicksheets", "answer-checker")}
mistake_line = KID["mistakes"].splitlines()[1]
words = f"{KID['nickname']} has 36 marbles and gives 20 away. How many are left?"
sheet = {"kind": "worksheet", "answer_key": {str(n): "16" for n in range(1, 6)},
         "questions": [{"id": n, "words": words, "sum": "36 - 20"} for n in range(1, 6)]}


def signed_message(sender, receiver, kind, content, reason):
    message = {"sender": sender, "receiver": receiver, "job": kid, "type": kind,
               "content": content, "reason": reason, "time": db.utc_now(),
               "nonce": secrets.token_hex(16)}
    return signing.sign(message, keys[sender])


change("UPDATE jobs SET status = 'working', waiting_for = 'quicksheets:work', maker ="
       " 'quicksheets', checker = 'answer-checker', lesson = ?, worksheet = ?, week = ? WHERE id = ?",
       json.dumps({"title": "T", "text": mistake_line}), json.dumps(sheet),
       json.dumps({"blocks": []}), kid)
old = signed_message("quicksheets", "mayor", "work", sheet, f"For {KID['nickname']}.")
assert http(port, "/messages", old)[0] == 200
dropped = f"No worksheet was delivered for {KID['nickname']}."
with db.transaction(conn):
    scores_module.wrong_key(conn, "quicksheets", "answer-checker", True, kid)
    worker.end_job(conn, kid, "failed", dropped)
    conn.execute("INSERT INTO reviews VALUES (?, 'mayor', 'quicksheets', ?)",
                 (kid, f"Good for {KID['nickname']}"))
change("UPDATE jobs SET status = 'working' WHERE id = ?", kid)
post("/parent/student/forget", refusal="stop or finish the open job first")
assert post("/parent/student")["student"] == {**KID, "notes": note_line}
change("UPDATE jobs SET status = 'failed' WHERE id = ?", kid)


def kept():
    return [[tuple(r) for r in conn.execute(sql)] for sql in (
        "SELECT * FROM agents ORDER BY id", "SELECT * FROM score_changes ORDER BY id",
        "SELECT * FROM used_numbers ORDER BY nonce", "SELECT * FROM jobs WHERE is_sample = 1",
        "SELECT id, maker, checker, balancer, tried_makers, status FROM jobs ORDER BY id",
        "SELECT * FROM messages WHERE status = 'event' AND sender = 'network' ORDER BY id")]


def in_database(text):
    return text.encode() in (Path(folder) / "network.db").read_bytes()


secrets_typed = (KID["nickname"], mistake_line, "marbles and gives", KID["goal"], note_line)
assert all(in_database(text) for text in secrets_typed)
before, lots = kept(), state()["village"]
worker.team[kid] = {"failed": ["x"]}
assert post("/parent/student/forget") == {"status": "forgotten"}
assert [text for text in secrets_typed if in_database(text)] == []
assert kept() == before and state()["village"] == lots and lots["quicksheets"]["home"] is False
assert state()["job"] is None and post("/parent/student")["student"] is None and not worker.team
assert state()["log"][0]["reason"] == "The parent deleted the student's information"
line = conn.execute("SELECT reason, refusal FROM messages WHERE job = ? AND status = 'refused'",
                    (kid,)).fetchall()
assert all(tuple(r) == (app.FORGOTTEN, r["refusal"]) for r in line)
assert post("/parent/student/forget") == {"status": "forgotten"}  # twice is harmless
print("PASS forget: the nickname, mistakes, goal and question words are gone from network.db's"
      " bytes; scores, evictions, used numbers and score events unchanged; refused while open")

status, reply = http(port, "/messages", old)  # the old message sent again
assert status == 403 and json.loads(reply)["refusal"] == "this one-time number was already used"
late = signed_message("quicksheets", "mayor", "work", sheet, f"Late, for {KID['nickname']}.")
assert http(port, "/messages", late)[0] == 403
assert [text for text in secrets_typed if in_database(text)] == []
print("PASS after forget, an old or late message is refused and brings no text back")

server.should_exit = True
serving.join(timeout=5)


def code_in_files(data, code):
    return [p.name for p in Path(data).rglob("*") if p.is_file() and code.encode() in p.read_bytes()]


assert not any(CODE in reply for reply in replies) and code_in_files(folder, CODE) == []
print(f"PASS the code is in none of {len(replies)} replies and no file in the data folder")

# ---- The real program. It runs the real worker, so NO job is ever started here. ----
real = tempfile.mkdtemp()
env = {**os.environ, "DUMROO_DATA_DIR": real, "DUMROO_PORT": str(free_port()),
       "PYTHONUNBUFFERED": "1"}
# No reset.py first: the program makes its own data, and it starts with Setup not done.
with tempfile.TemporaryFile("w+") as output:
    program = subprocess.Popen([sys.executable, "app.py"], cwd=PROJECT, env=env, stdout=output,
                               stderr=subprocess.STDOUT, text=True)
    try:
        for _ in range(200):
            try:
                http(env["DUMROO_PORT"], "/state")
                break
            except urllib.error.URLError:
                time.sleep(0.1)
        output.seek(0)
        link = re.search(r"http://127\.0\.0\.1:(\d+)/#code=([\w-]+)", output.read())
        assert link and link[1] == env["DUMROO_PORT"] and link[2] != CODE, "no parent link"
        code, at = link[2], env["DUMROO_PORT"]
        replies = [http(at, "/parent/stop", code="wrong", method="POST"),
                   http(at, "/parent/stop", code=code, method="POST"),
                   http(at, "/parent/jobs", {"goal": code}, code, "POST"),  # bad body
                   http(at, "/parent/jobs/999/lesson", {"text": "x", "approve": True}, code, "POST"),
                   http(at, "/state")]
        assert [status for status, _ in replies] == [403, 200, 403, 403, 200], replies
        assert "finish Setup first" in replies[3][1] and '"ready":false' in replies[4][1], replies
        assert not any(code in reply for _, reply in replies)
        time.sleep(0.5)
    finally:
        program.terminate()
        program.wait(timeout=10)
    output.seek(0)
    printed = output.read()
assert printed.count(code) == 1 and "Traceback" not in printed, printed.replace(code, "<code>")
assert code_in_files(real, code) == []
print("PASS python app.py prints the link once; the code is nowhere else in its output, "
      "replies or database")
print(printed.replace(code, "<code>").strip())

conn.close()
shutil.rmtree(folder)
shutil.rmtree(real, ignore_errors=True)  # its look for an account may still hold a file
print("PASS check_parent")
