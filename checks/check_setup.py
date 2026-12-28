"""python -m checks.check_setup: the Setup page's program side. Makes no Claude calls: the
`claude auth status` run and the call itself are replaced here."""
import asyncio
import contextlib
import hashlib
import io
import json
import logging
import os
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

# Set first, so this can never touch the real data folder.
folder = tempfile.mkdtemp()
os.environ["DUMROO_DATA_DIR"] = folder
os.environ.pop("ANTHROPIC_API_KEY", None)

import uvicorn  # noqa: E402

import app, claude, db, reset, test_student  # noqa: E401, E402

printed, logged = io.StringIO(), io.StringIO()
logging.getLogger().addHandler(logging.StreamHandler(logged))
logging.getLogger().setLevel(logging.DEBUG)
replies = []  # every answer the server sent
PROJECT = Path(__file__).resolve().parent.parent

# Nothing a real answer of `claude auth status` holds besides two fields may get out.
SECRETS = ["SECRET-PLAN", "SECRET-EMAIL@example.com", "SECRET-ORG", "SECRET-FOLDER", "sk-ant-SECRET-KEY"]


def auth(logged_in=True, plan="team SECRET-PLAN", code=0, text=None):
    """Replace the run of `claude auth status`."""
    def run(command, **kwargs):
        assert command[1:] == ["auth", "status"], command
        assert kwargs["cwd"] == claude.EMPTY_FOLDER.name and kwargs["timeout"] == 60
        assert kwargs["stdin"] == subprocess.DEVNULL and "env" not in kwargs
        out = text if text is not None else json.dumps({
            "loggedIn": logged_in, "authMethod": "claude.ai", "subscriptionType": plan,
            "email": SECRETS[1], "orgName": SECRETS[2], "configDirectory": SECRETS[3]})
        return subprocess.CompletedProcess(command, code, out.encode(), b"")
    claude.subprocess.run = run


def found():
    with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
        answer = claude.find_account()
    replies.append(json.dumps(answer))
    assert set(answer) == {"found", "command"}
    return answer


# ---- Which account ----
real_run, real_program = subprocess.run, claude._program
for plan in ("team", "pro", "max", "enterprise", "free", None):
    auth(plan=plan)
    assert found() == {"found": "account", "command": ""}, plan
print("PASS signed in: \"account\", and never which plan")

auth(logged_in=False, plan=None, code=1)
none = found()
assert none["found"] == "none" and none["command"].endswith(" auth login"), none
assert Path.home().name.lower() not in none["command"].lower()
assert (PROJECT / none["command"].removesuffix(" auth login")).is_file(), none["command"]
elsewhere = Path(PROJECT.anchor, "tools", Path.home().name, "claude")
assert claude._login_command(str(elsewhere)) == "claude auth login"
assert claude._login_command(str(PROJECT / "a b" / "claude")) == "claude auth login"
print("PASS not signed in: \"none\", with the command to run:", none["command"])

for name, how in [("junk", {"text": "no JSON " + SECRETS[0]}), ("a list", {"text": "[1]"}),
                  ("no loggedIn", {"text": "{}"}), ("exit code 1", {"code": 1})]:
    auth(**how)
    assert found() == {"found": "missing", "command": ""}, name


def slow(command, **kwargs):
    raise subprocess.TimeoutExpired(command, 20, output=SECRETS[0].encode())


claude.subprocess.run = slow
assert found() == {"found": "slow", "command": ""}
auth()
claude.look_early()
claude._early.result()
auth(logged_in=False, code=1)
assert found()["found"] == "account" and found()["found"] == "none"  # early once, then afresh
claude._program = lambda: None
assert found()["found"] == "missing"
claude._program = real_program
print("PASS no Claude Code or no usable answer: \"missing\"; no answer in time: \"slow\"")
print("PASS the look that began at the start is used once; Check again looks afresh")


def never(command, **kwargs):
    raise AssertionError("ran a program although there is a key")


claude.subprocess.run = never
os.environ["ANTHROPIC_API_KEY"] = SECRETS[4]
assert found() == {"found": "key", "command": ""}
print("PASS an API key: \"key\", and nothing is run")

# ---- The first start ----
with contextlib.redirect_stdout(printed):
    app.prepare_data()
conn = db.connect()
assert conn.execute("SELECT COUNT(*) FROM agents").fetchone()[0] == 8
assert len(list(Path(folder, "keys").glob("*.key"))) == 8
assert "First start" in printed.getvalue()
before = Path(folder, "network.db").read_bytes()
app.prepare_data()
assert Path(folder, "network.db").read_bytes() == before
print("PASS a first start makes its own database and keys; the next start changes nothing")

# A start cut off before anything was saved leaves a database with no table.
half, old = tempfile.mkdtemp(), tempfile.mkdtemp()
Path(half, "network.db").write_bytes(b"")
os.environ["DUMROO_DATA_DIR"] = half
with contextlib.redirect_stdout(printed):
    app.prepare_data()
check = db.connect()
assert check.execute("SELECT COUNT(*) FROM agents").fetchone()[0] == 8
check.close()

os.environ["DUMROO_DATA_DIR"] = old
check = db.connect()
check.execute("CREATE TABLE jobs (id INTEGER PRIMARY KEY, family TEXT)")
check.close()
before = hashlib.sha256(Path(old, "network.db").read_bytes()).hexdigest()
try:
    app.prepare_data()
    raise AssertionError("an old database was accepted")
except SystemExit as why:
    assert "old version" in str(why)
assert hashlib.sha256(Path(old, "network.db").read_bytes()).hexdigest() == before
assert os.listdir(old) == ["network.db"]
os.environ["DUMROO_DATA_DIR"] = folder
print("PASS a start cut off half way is made again; an old database is left byte for byte")

# ---- Before and after Setup, over the real addresses ----
calls = []  # what reached the call to Claude
keys = []  # the pasted key each call was given, or None
outcome = claude.ClaudeFailed("the usage limit is reached")


async def fake_call(prompt, options):
    calls.append(options.model)
    keys.append(options.env.get("ANTHROPIC_API_KEY"))
    assert "no-session-persistence" in options.extra_args
    await asyncio.sleep(0.3)
    if outcome:
        raise outcome
    return {"ok": True}


claude._one_call = fake_call

with socket.socket() as probe:
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
server = uvicorn.Server(uvicorn.Config(app.app, host="127.0.0.1", port=port, log_level="warning"))
serving = threading.Thread(target=server.run, daemon=True)
serving.start()
while not server.started:
    time.sleep(0.02)


def http(path, data=None, code=app.PARENT_CODE, method="POST"):
    body = json.dumps(data).encode() if data is not None else None
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=body, method=method,
                                     headers={"X-Parent-Code": code} if code else {})
    try:
        with urllib.request.urlopen(request, timeout=20) as got:
            status, text = got.status, got.read().decode()
    except urllib.error.HTTPError as error:
        status, text = error.code, error.read().decode()
    replies.append(text)
    return status, json.loads(text)


for code in (None, "wrong"):
    for path in ("/parent/setup", "/parent/setup/use", "/parent/setup/key"):
        status, got = http(path, code=code)
        assert status == 403 and set(got) == {"status", "refusal"}, got
assert not calls
print("PASS without the private code there is no Setup answer and no call")

status, got = http("/parent/setup")
assert (status, got) == (200, {"status": "ok", "found": "key", "command": "",
                               "ready": False})
del os.environ["ANTHROPIC_API_KEY"]
auth()
assert http("/parent/setup")[1] == {"status": "ok", "found": "account", 
                                    "command": "", "ready": False}
assert http("/state", method="GET")[1]["ready"] is False


def refused(path, data):
    status, got = http(path, data)
    assert status == 403 and got["refusal"] == "finish Setup first", (path, got)


# A job left from before, waiting for its lesson to be approved.
with db.transaction(conn):
    job = conn.execute("INSERT INTO jobs (goal, lesson, status, waiting_for) VALUES ('g', ?,"
                       " 'lesson_review', NULL)", (json.dumps({"text": "t"}),)).lastrowid
refused(f"/parent/jobs/{job}/lesson", {"text": "t", "approve": True})
assert http(f"/parent/jobs/{job}/lesson", {"text": "edited", "approve": False})[0] == 200
assert conn.execute("SELECT status FROM jobs WHERE id = ?", (job,)).fetchone()[0] == "lesson_review"
assert http("/parent/stop")[0] == 200
refused("/parent/jobs", test_student.load())
for text in ("hello", "start a job", "show the log"):
    refused("/parent/chat", {"text": text, "asking": None})
assert http("/parent/student")[0] == 200
assert http("/parent/student/forget")[0] == 200


async def ask_early():
    try:
        await claude.ask("Hi", "Reply.", {"type": "object"}, "haiku")
    except claude.ClaudeFailed as why:
        return str(why)


assert asyncio.run(ask_early()) == "Setup is not finished yet"
assert not calls
print("PASS before Setup a new job, a lesson approval and the chat are refused and claude.ask"
      " calls nothing; editing, STOP and forget still work")

status, got = http("/parent/setup/use")
assert status == 200 and got["status"] == "failed", got
assert "usage limit" in got["reason"] and "try again" in got["reason"], got
assert calls == ["haiku"] and not claude.ready
refused("/parent/jobs", test_student.load())
print("PASS a failed test call leaves Setup closed:", got["reason"])

for why in (claude.ClaudeFailed("the sign-in or API key was not accepted"), OSError(SECRETS[0])):
    outcome, count = why, len(calls)
    reason = http("/parent/setup/use")[1]["reason"]
    assert len(calls) - count in (1, 2) and "try again" in reason and not claude.ready, reason  # some problems get a second try
print("PASS each failure says what to do next, after at most two tries")

# ---- An API key pasted on the page ----
PASTED, OTHER = "sk-ant-api03-" + "PASTED-SECRET_" * 5, "sk-ant-api03-" + "OTHER-SECRET_" * 5
SECRETS += ["PASTED-SECRET", "OTHER-SECRET"]
count = len(calls)
for wrong in ("", "hello", None, 5, ["sk-ant-"], "sk-ant-short", PASTED + "\n", PASTED + " x", PASTED + "\u00e9",
              "sk-ant-" + "x" * 300, PASTED.replace("sk-ant-api03", "sk-ant-oat01")):
    got = http("/parent/setup/key", {"key": wrong})[1]
    assert got["status"] == "failed" and got["reason"].startswith("That "), got
assert http("/parent/setup/key", {"key": PASTED, "more": 1})[0] == 403
assert len(calls) == count and not claude.ready
print("PASS a key with the wrong shape is refused in plain words, without a call")

for why, words in [("the sign-in or API key was not accepted", "Check the key"),
                   ("Claude refused the call (status 401)", "Check the key"),
                   ("there is a billing problem on the account", "Check the billing"),
                   ("the usage limit is reached", "limit resets"),
                   ("Claude did not use that API key", "Check the key")]:
    outcome = claude.ClaudeFailed(why)
    got = http("/parent/setup/key", {"key": PASTED})[1]
    assert got["status"] == "failed" and words in got["reason"], got
outcome = OSError(PASTED)  # Claude's own error text could quote the key
assert "internet" in http("/parent/setup/key", {"key": PASTED})[1]["reason"]
assert set(keys[count:]) == {PASTED} and claude._key is None and not claude.ready
assert claude._testing is None and claude.login_type() == "Claude sign-in"
assert http("/parent/setup")[1]["found"] == "account"
print("PASS a key that fails is forgotten; the account is still offered, and each reason is plain")

for source, right in [("ANTHROPIC_API_KEY", True), ("none", False), ("/login managed key", False)]:
    try:
        claude._check_init({"apiKeySource": source}, [], True)
        assert right, source
    except claude.ClaudeFailed as why:
        assert not right and str(why) == "Claude did not use that API key"
claude._key_source = None
print("PASS a call that would use the account instead of the pasted key is a failure")


def together(*presses):
    results = []
    threads = [threading.Thread(target=lambda given=given: results.append(http(*given)[1]))
               for given in presses]
    for thread in threads:
        thread.start()
        time.sleep(0.05)
    for thread in threads:
        thread.join()
    return results


outcome, count = claude.ClaudeFailed("the usage limit is reached"), len(calls)
got = together(("/parent/setup/key", {"key": PASTED}), ("/parent/setup/key", {"key": PASTED}),
               ("/parent/setup/key", {"key": OTHER}), ("/parent/setup/use",))
assert len(calls) == count + 1 and sum("Another test" in one["reason"] for one in got) == 2, got
print("PASS two presses with one key make one call; a different choice meanwhile must wait")

outcome, count = None, len(calls)
with db.transaction(conn):
    conn.execute("UPDATE jobs SET status = 'working' WHERE id = ?", (job,))
assert http("/parent/setup/key", {"key": PASTED})[1]["refusal"] == "a job is running"
with db.transaction(conn):
    conn.execute("UPDATE jobs SET status = 'stopped' WHERE id = ?", (job,))
assert http("/parent/setup/key", {"key": PASTED})[1] == {"status": "ready"} and claude.ready
assert asyncio.run(claude.ask("Hi", "Reply.", {"type": "object"}, "haiku")) == {"ok": True}
assert keys[count:] == [PASTED, PASTED]
assert http("/parent/setup/key", {"key": OTHER})[1]["refusal"] == "Setup is already finished"
assert PASTED not in repr(dict(os.environ))
print("PASS a key that passes opens Setup, and every later call uses it")
claude.ready, claude._key = False, None  # as after a new start

outcome, count, results = None, len(calls), []
presses = [threading.Thread(target=lambda: results.append(http("/parent/setup/use")))
           for _ in range(2)]
for press in presses:
    press.start()
for press in presses:
    press.join()
assert [got for _, got in results] == [{"status": "ready"}] * 2 and len(calls) == count + 1, results
assert claude.ready and http("/state", method="GET")[1]["ready"] is True
assert http("/parent/setup/use")[1] == {"status": "ready"} and len(calls) == count + 1
assert http("/parent/jobs", test_student.load())[0] == 200
print("PASS a passed test call opens Setup; two presses make one call, and later ones none")

assert keys[-1] is None  # the account's own calls carry no key
files = b"".join(path.read_bytes() for path in Path(folder).rglob("*") if path.is_file())
assert not any(secret.encode() in files for secret in SECRETS)
everything = "".join(replies) + printed.getvalue() + logged.getvalue()
for secret in SECRETS:
    assert secret not in everything, secret
print(f"PASS no email, organisation, folder or key in {len(replies)} answers, the files, the log or the"
      " printed text")

claude.subprocess.run = real_run
server.should_exit = True
serving.join(timeout=5)
conn.close()
for made in (folder, half, old):
    shutil.rmtree(made, ignore_errors=True)
print("PASS check_setup")
