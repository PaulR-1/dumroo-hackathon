"""python -m checks.check_router"""
import contextlib
import json
import os
import secrets
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Set first, so this can never touch the real data folder.
folder = tempfile.mkdtemp()
os.environ["DUMROO_DATA_DIR"] = folder

import uvicorn  # noqa: E402

import app, db, reset, router, signing  # noqa: E401, E402

reset.reset(folder)
conn = db.connect()
started = time.time()
keys = {row["id"]: signing.load_key(row["id"]) for row in conn.execute("SELECT id FROM agents")}
stranger = signing.new_key()

SHEET = {"kind": "worksheet",
         "questions": [{"id": n, "words": "What is one half plus one third?", "sum": "1/2 + 1/3"} for n in range(1, 6)],
         "answer_key": {str(n): "5/6" for n in range(1, 6)}}

CHECK = {"kind": "check", "lesson": "x", "grade": "4",
         "questions": [{"id": q["id"], "words": q["words"]} for q in SHEET["questions"]]}


def all_scores():
    return dict(conn.execute("SELECT id, score FROM agents").fetchall())


expected = all_scores()  # every test below says exactly how this changes


def new_job(waiting_for="brightpage:work", status="working", is_sample=0):
    with db.transaction(conn):
        return conn.execute("INSERT INTO jobs (family, is_sample, status, waiting_for, goal)"
                            " VALUES ('Your family', ?, ?, ?, 'A goal')",
                            (is_sample, status, waiting_for)).lastrowid


def stamp(seconds=0):
    moment = datetime.now(timezone.utc) + timedelta(seconds=seconds)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def message(job, sender="brightpage", key=None, **changes):
    body = {"sender": sender, "receiver": "mayor", "job": job, "type": "work",
            "content": SHEET, "reason": "One sentence.", "time": stamp(),
            "nonce": secrets.token_hex(16), **changes}
    return signing.sign(body, key or keys[sender])


def raw(body):
    return json.dumps(body).encode()


def check_row(result, status, refusal=None, proven=None):
    """The answer, the log row and ALL the scores must match."""
    assert result["status"] == status, result
    assert refusal is None or refusal in result["refusal"], result
    row = conn.execute("SELECT * FROM messages WHERE id = ?", (result["id"],)).fetchone()
    assert (row["status"], row["refusal"]) == (status, result["refusal"]), dict(row)
    assert row["proven_signer"] == proven, dict(row)
    assert all_scores() == expected, all_scores()
    return row


def send(body, status, refusal=None, proven=None):
    data = body if isinstance(body, bytes) else raw(body)
    return check_row(router.receive(conn, data), status, refusal, proven)


def account(agent_id, key, **changes):
    body = {"id": agent_id, "name": agent_id.title(), "owner": "Someone", "skill": "praise",
            "public_key": signing.public_text(key), **changes}
    return signing.sign(body, key)


def register(body, status, refusal=None):
    result = router.register(conn, body if isinstance(body, bytes) else raw(body))
    assert result["status"] == status, result
    assert refusal is None or refusal in result["refusal"], result
    row = conn.execute("SELECT * FROM messages WHERE id = ?", (result["id"],)).fetchone()
    assert row["type"] == "event" and all_scores() == expected, (dict(row), all_scores())
    assert status == "registered" or "Registration refused" in row["reason"]


# ---- Registering ----
copycat = signing.new_key()
expected["copycat"] = 50
register(account("copycat", copycat), "registered")
row = conn.execute("SELECT * FROM agents WHERE id = 'copycat'").fetchone()
assert (row["score"], row["status"], row["can_send"]) == (50, "registered", '["review"]')
print("a new account starts at 50, 'registered', may only review")

other = signing.new_key()
register(account("copycat", other, name="Other"), "refused", "already used")
register(account("fresh", other, name="  brightPAGE worksheet maker "), "refused", "already used")
register(account("fresh", other, name="BrightPage  Worksheet Maker"), "refused", "already used")
register(account("fresh", other, name="Network"), "refused", "bad name")
register(account("fresh", copycat), "refused", "already used")
register({**account("fresh", other), "signature": account("x-y", stranger)["signature"]},
         "refused", "signature")
register(account("fresh", other, score=100), "refused", "exactly these fields")
register(account("fresh", other, can_send=["work"]), "refused", "exactly these fields")
register(account("mayor", other), "refused", "id is not allowed")
register(account("../../x", other), "refused", "id is not allowed")
register(account("fresh", other, name="Brightpag\u0435"), "refused", "bad name")  # Cyrillic e
register(account("fresh", other, public_key=signing.public_text(other)[:-2] + "!="), "refused",
         "public_key")
assert conn.execute("SELECT COUNT(*) FROM agents").fetchone()[0] == 9
print("register refuses: used id, name (any case or spacing) or key; wrong signature; extra score or "
      "can_send; reserved or path-like id; look-alike name; bad key")

# ---- Impersonation ----
job = new_job()
send(message(job, key=stranger), "refused", "unknown sender")
print("no account claiming BrightPage: refused, logged, no score moves")

fake = message(job, key=copycat)
expected["copycat"] = 20
assert expected["brightpage"] == 70
send(fake, "refused", "claimed brightpage, proven copycat", "copycat")
print("Copycat claiming BrightPage: refused, proven signer logged, 50 to 20, BrightPage 70")
send(fake, "refused", "proven copycat", "copycat")
send(json.dumps(dict(reversed(list(fake.items()))), indent=3).encode(), "refused", "proven copycat",
     "copycat")
print("the same fake resent, even re-spaced or re-ordered: no second charge")
expected["copycat"] = 0
send(message(job, key=copycat, nonce=fake["nonce"], reason="Again."), "refused", "proven copycat",
     "copycat")
print("a new fake with an already used number: charged again")

# ---- An innocent agent can't be penalised ----
real = message(job)
edits = {"sender": "quicksheets", "receiver": "parent", "job": job + 1, "type": "verdict",
         "content": {"kind": "worksheet"}, "reason": "Edited.", "time": stamp(-5),
         "nonce": secrets.token_hex(16), "signature": message(job)["signature"]}
for field, value in edits.items():
    send({**real, field: value}, "refused", "unknown sender")
    send({k: v for k, v in real.items() if k != field}, "refused", "9 fields")
for name in router.find_agent(conn, "quicksheets")["id"], "mayor", "copycat", "nobody":
    send({**real, "sender": name}, "refused", "unknown sender")
for changes in ({}, {"receiver": "brightpage"}, {"reason": "BrightPage did this"},
                {"content": {"blame": "brightpage"}}):
    send(message(job, key=stranger, **changes), "refused", "unknown sender")
print("real message edited (every field), relabelled, or a stranger naming BrightPage: "
      "refused, no score moves")

# ---- Genuine messages and the other checks ----
row = send(real, "queued", None, "brightpage")
assert json.loads(row["content"]) == SHEET
assert conn.execute("SELECT waiting_for FROM jobs WHERE id = ?", (job,)).fetchone()[0] is None
print("a genuine message is queued and the job stops waiting")
send(real, "refused", "already used", "brightpage")
send(message(job, nonce=real["nonce"]), "refused", "already used", "brightpage")
send(message(job), "refused", "not this agent's turn", "brightpage")
print("resent message, reused number, or a second message for one turn: refused")

job = new_job()
send(message(job, type="verdict"), "refused", "may not send", "brightpage")
send(message(job, type="review", content={"text": "Great"}), "refused", "only for approved",
     "brightpage")
send(message(job, "copycat", copycat, type="review", content={"text": "Great"}), "refused",
     "only for approved", "copycat")
send(message(job, "copycat", copycat), "refused", "may not send", "copycat")
print("wrong type for the sender refused; reviews of an unfinished job refused")
for receiver in ("parent", "quicksheets", "nobody"):
    send(message(job, receiver=receiver), "refused", "wrong receiver", "brightpage")
print("wrong receiver refused")


def with_sheet(**changes):
    return {**SHEET, **changes}


def with_question(**changes):  # question 1 changed
    return with_sheet(questions=[{**SHEET["questions"][0], **changes}, *SHEET["questions"][1:]])


bad_sheets = [
    with_sheet(questions=SHEET["questions"][:4]),
    with_sheet(questions=[{**q, "id": 1} for q in SHEET["questions"]]),
    with_question(sum="45 - x"), with_question(sum="1 +\u00e9"), with_question(sum=7),
    with_question(words=""), with_question(words="x" * 501), with_question(extra=1),
    with_sheet(answer_key={**SHEET["answer_key"], "1": "1/0"}),
    with_sheet(answer_key={**SHEET["answer_key"], "1": "5/6\n"}),
    with_sheet(answer_key={**SHEET["answer_key"], "1": "25%"}),
    with_sheet(answer_key={**SHEET["answer_key"], "1": 1}),
    with_sheet(answer_key={**SHEET["answer_key"], "6": "1"}),
    with_sheet(extra=1), with_sheet(kind="week"), {"kind": "lesson"},
]
for content in bad_sheets:
    send(message(job, content=content), "refused", "wrong content", "brightpage")
print(f"{len(bad_sheets)} badly formatted worksheets refused")

send(message(new_job(status="drafting")), "refused", "not ready", "brightpage")
send(message(new_job(is_sample=1)), "refused", "no such open job", "brightpage")
send(message(999999), "refused", "no such open job", "brightpage")
send(message(new_job("quicksheets:work")), "refused", "turn", "brightpage")
print("wrong job state, sample job, missing job or wrong turn refused")
job = new_job()
send(message(job, time=stamp(-320)), "refused", "too old", "brightpage")
send(message(job, time=stamp(90)), "refused", "future", "brightpage")
send(message(job, time=stamp(-280)), "queued", None, "brightpage")
print("over 5 minutes old or over 1 minute ahead refused; 280 seconds old accepted")

# The check task must hold no sum and no key.
for content in ({**CHECK, "questions": SHEET["questions"]},
                {**CHECK, "answer_key": SHEET["answer_key"]},
                {**CHECK, "questions": [{**q, "key": "5/6"} for q in CHECK["questions"]]}):
    send(message(new_job("mayor:task"), "mayor", type="task", receiver="answer-checker",
                 content=content), "refused", "wrong content", "mayor")
print("a check task that carries a sum or the answer key is refused")

# Every other format gets one good message.
lesson = {"kind": "lesson", "pattern": "p", "title": "t", "text": "x"}
week = {"lesson_minutes": 30, "worksheet_minutes": 30, "free_minutes": {"Mon": 60},
        "daily_limit": 45}
good = [
    ("mayor", "work", "parent", "drafting", lesson),
    ("mayor", "work", "parent", "working", {"kind": "pack", "summary": "s"}),
    ("mayor", "task", "brightpage", "working",
     {"kind": "worksheet", "lesson": "x", "grade": "4", "count": 5, "notes": ""}),
    ("mayor", "task", "answer-checker", "working", CHECK),
    ("mayor", "task", "workload-balancer", "working", {"kind": "week", **week}),
    ("mayor", "redo", "workload-balancer", "working",
     {"kind": "week", **week, "problems": ["Wed is over"]}),
    ("brightpage", "accept", "mayor", "working", {"task": "a" * 32}),
    ("answer-checker", "verdict", "mayor", "working",
     {"answers": {**SHEET["answer_key"], "5": "?"}, "fits": True}),
    ("workload-balancer", "work", "mayor", "working",
     {"kind": "week", "blocks": [{"day": "Mon", "item": "lesson", "minutes": 30}]}),
]
for sender, kind, receiver, status, content in good:
    job = new_job(f"{sender}:{kind}", status)
    if kind == "redo":  # a redo goes only to the balancer already hired
        with db.transaction(conn):
            conn.execute("UPDATE jobs SET balancer = ? WHERE id = ?", (receiver, job))
    send(message(job, sender, type=kind, receiver=receiver, content=content), "queued", None, sender)
send(message(new_job("mayor:task"), "mayor", type="task", receiver="number-checker",
             content=CHECK), "refused", "receiver", "mayor")
print("all 9 other message formats are queued; a task to a profile-only agent is refused")


# ---- Two at once ----
def race(bodies):
    """Send each body from its own thread and connection, at the same moment."""
    gate, results = threading.Barrier(len(bodies)), []

    def one(body):
        own = db.connect()
        gate.wait()
        results.append(router.receive(own, body))
        own.close()

    threads = [threading.Thread(target=one, args=(body,)) for body in bodies]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(results) == len(bodies), "a thread crashed"
    return [result["status"] for result in results]


for _ in range(20):
    body = raw(message(new_job()))
    assert race([body] * 4).count("queued") == 1
    job = new_job()
    assert race([raw(message(job)) for _ in range(4)]).count("queued") == 1
assert all_scores() == expected
print("20 rounds: 4 copies at once, or 4 different messages for one turn: exactly 1 queued")


def charges():
    return conn.execute("SELECT COUNT(*) FROM score_changes WHERE agent = 'copycat'").fetchone()[0]


for _ in range(20):
    conn.execute("UPDATE agents SET score = 50 WHERE id = 'copycat'")  # so a 2nd charge shows
    before = charges()
    assert race([raw(message(new_job(), key=copycat))] * 4) == ["refused"] * 4
    assert charges() == before + 1
    expected["copycat"] = 20
    assert all_scores() == expected
print("20 rounds: the same fake 4 times at once is charged once")

# ---- STOP ----
for round_number in range(5):
    bodies = [raw(message(new_job())) for _ in range(8)]

    def stop():
        own = db.connect()
        time.sleep(0.002 * round_number)
        with db.transaction(own):
            own.execute("UPDATE network SET stopped = 1")
            db.log_event(own, None, "parent", "network", {}, "STOP")
        own.close()

    presser = threading.Thread(target=stop)
    presser.start()
    race(bodies)
    presser.join()
    pressed = conn.execute("SELECT MAX(id) FROM messages WHERE reason = 'STOP'").fetchone()[0]
    late = conn.execute("SELECT COUNT(*) FROM messages WHERE status = 'queued' AND id > ?",
                        (pressed,)).fetchone()[0]
    assert late == 0
    conn.execute("UPDATE network SET stopped = 0")
print("STOP racing with messages: nothing is queued after the STOP")

conn.execute("UPDATE network SET stopped = 1")
send(message(new_job()), "refused", "stopped")
send(message(new_job(), key=copycat), "refused", "stopped")
send(b"not json", "refused", "stopped")
register(account("late-one", signing.new_key()), "refused", "stopped")
conn.execute("UPDATE network SET stopped = 0")
print("STOP refuses everything, including a genuine message and a new account")

# ---- Hostile input ----
job = new_job()
base = message(job)
text = json.dumps(base)


def with_field(name, value_json):
    """The message with one field replaced by any JSON text at all."""
    return json.dumps({**base, name: "@@"}).replace('"@@"', value_json).encode()


hostile = [
    b"", b"\xff\xfe\x00", b"not json", b"[]", b"null", b"5", b'"x"', b"{}",
    b"\xef\xbb\xbf" + text.encode(), text.encode("utf-16"),
    text.replace("{", '{"sender": "mayor", ', 1).encode(),
    with_field("content", '{"a": 1, "a": 2}'),
    b"[" * 30000, b'{"a":' * 10000,
    with_field("content", "[" * 30000 + "]" * 30000),
    with_field("content", '{"a":' * 900 + "1" + "}" * 900),
    with_field("job", "1" * 5000), with_field("job", "1" + "0" * 30), with_field("job", "1e999"),
    with_field("job", "1.0"), with_field("job", "true"), with_field("job", "0"),
    with_field("job", "NaN"), with_field("job", "-Infinity"),
    with_field("content", '{"a": 1.5}'), with_field("content", "[]"),
    with_field("content", '{"a": "\\ud800"}'), with_field("content", '{"\\ud800": 1}'),
    with_field("sender", '"\\ud800"'), with_field("reason", '"\\udfff"'),
    with_field("sender", '""'), with_field("sender", "5"), with_field("sender", '["x"]'),
    with_field("reason", json.dumps("x" * 501)), with_field("nonce", '"ABC"'),
    with_field("nonce", json.dumps("a" * 32 + "\n")), with_field("time", '"2026-1-2T3:4:5Z"'),
    with_field("time", '"2026-13-01T00:00:00Z"'), with_field("signature", "null"),
    raw({**base, "extra": 1}),
]
for number, data in enumerate(hostile):
    try:
        send(data, "refused")
    except Exception:
        print("hostile input number", number, data[:200])
        raise
    register(data, "refused")
send(message(job), "queued", None, "brightpage")
print(f"{len(hostile)} hostile inputs: refused and logged by both doors, no crash, no score moves")

# ---- A real HTTP run ----
with socket.socket() as probe:
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
server = uvicorn.Server(uvicorn.Config(app.app, host="127.0.0.1", port=port, log_level="critical"))
serving = threading.Thread(target=server.run, daemon=True)
serving.start()
while not server.started:
    time.sleep(0.02)


def http(path, data=None, host=None):
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data,
                                     headers={"Host": host} if host else {})
    try:
        with urllib.request.urlopen(request, timeout=5) as reply:
            return reply.status, reply.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode()


status, reply = http("/messages", raw(message(new_job())))
assert status == 200 and json.loads(reply)["status"] == "queued", reply
status, reply = http("/messages", raw(message(new_job(), key=stranger)))
assert status == 403 and json.loads(reply)["refusal"] == "unknown sender", reply
assert http("/agents", raw(account("web-friend", signing.new_key())))[0] == 200
assert http("/agents", raw(account("web-friend", signing.new_key())))[0] == 403
expected["web-friend"] = 50
for path in ("/messages", "/agents"):
    status, reply = http(path, b"A" * 70000)
    assert status == 403, (status, reply)
    check_row(json.loads(reply), "refused", "too big")
    logged = conn.execute("SELECT content, sender FROM messages ORDER BY id DESC").fetchone()
    assert tuple(logged) == (None, None)
status, reply = http("/agents")
profiles = {p["id"]: p for p in json.loads(reply)}
assert all(set(p) == {"id", "name", "owner", "skill", "can_send", "score", "status", "reviews",
                      "sample"} for p in profiles.values())
assert {n: p["score"] for n, p in profiles.items()} == expected
assert sum(bool(p["sample"]) for p in profiles.values()) == 8 and not profiles["copycat"]["sample"]
status, reply = http("/state")
seen = json.loads(reply)
assert seen["stopped"] is False and len(seen["log"]) == 200
assert seen["log"][0]["id"] > seen["log"][-1]["id"]
assert {"proven_signer", "refusal"} <= set(seen["log"][0])
assert not {"nonce", "signature"} & set(seen["log"][0])
assert http("/state", host="evil.example")[0] == 400
assert http("/messages", raw(message(new_job())), host="evil.example")[0] == 400
assert http("/state", host="localhost")[0] == 200
assert http("/docs")[0] == http("/openapi.json")[0] == 404
assert all_scores() == expected
server.should_exit = True
serving.join(timeout=5)
print("real HTTP: 200 queued, 403 refused, 70 KB refused and logged, profiles and log correct, "
      "bad Host 400, no /docs")

older = tempfile.mkdtemp()
with contextlib.closing(sqlite3.connect(Path(older, "network.db"))) as made:
    made.execute("CREATE TABLE jobs (id INTEGER PRIMARY KEY)")
run = subprocess.run([sys.executable, "app.py"], capture_output=True, text=True, timeout=10,
                     cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     env={**os.environ, "DUMROO_DATA_DIR": older})
assert run.returncode == 1 and "run python reset.py once" in run.stderr, run
assert os.listdir(older) == ["network.db"]
print("app.py with a database from the old version says to run reset.py and leaves it alone")

conn.close()
shutil.rmtree(folder)
shutil.rmtree(older)
print(f"PASS in {time.time() - started:.1f} s")
