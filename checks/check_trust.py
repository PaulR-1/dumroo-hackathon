"""python -m checks.check_trust: every trust rule in PRD.md. No Claude, no worker."""
import json
import os
import secrets
import shutil
import socket
import tempfile
import threading
import time
import urllib.error
import urllib.request

# Set first, so this can never touch the real data folder.
folder = tempfile.mkdtemp()
os.environ["DUMROO_DATA_DIR"] = folder

import uvicorn  # noqa: E402

import app, claude, db, reset, scores, signing  # noqa: E401, E402

reset.reset(folder)
# No one presses Setup in a check, so this process counts it as done. check_setup.py tests Setup.
claude.ready = True
conn = db.connect()
keys = {row["id"]: signing.load_key(row["id"]) for row in conn.execute("SELECT id FROM agents")}


def change(sql, *values):
    with db.transaction(conn):
        return conn.execute(sql, values).lastrowid


def rule(function, *args):
    with db.transaction(conn):
        function(conn, *args)


def all_scores():
    return dict(conn.execute("SELECT id, score FROM agents").fetchall())


def moved(before):
    """Only the agents whose score changed, and by how much."""
    return {name: score - before[name] for name, score in all_scores().items()
            if score != before.get(name)}


def new_job(status="pack_review", maker="brightpage", checker="answer-checker",
            balancer="workload-balancer", waiting_for=None):
    return change("INSERT INTO jobs (family, goal, status, maker, checker, balancer,"
                  " waiting_for) VALUES ('Your family', 'A goal', ?, ?, ?, ?, ?)", status, maker, checker, balancer,
                  waiting_for)


# ---- The app without its worker, so nothing calls Claude ----
with socket.socket() as probe:
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
server = uvicorn.Server(uvicorn.Config(app.app, host="127.0.0.1", port=port, log_level="critical"))
serving = threading.Thread(target=server.run, daemon=True)
serving.start()
while not server.started:
    time.sleep(0.02)


def http(path, data=None, code=None):
    headers = {"X-Parent-Code": code} if code else {}
    if isinstance(data, dict):
        data = json.dumps(data).encode()
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=20) as reply:
            return reply.status, json.load(reply)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)


def send(sender, receiver, job, kind, content, key=None, refusal=None, status=None):
    """A real signed message through /messages."""
    message = {"sender": sender, "receiver": receiver, "job": job, "type": kind,
               "content": content, "reason": "Because.", "time": db.utc_now(),
               "nonce": secrets.token_hex(16)}
    code, reply = http("/messages", signing.sign(message, key or keys[sender]))
    if refusal is None:
        assert code == 200 and reply["status"] == (status or "queued"), reply
    else:
        assert code == 403 and refusal in reply["refusal"], reply
    return reply


def decide(job, approve, refusal=None, code=app.PARENT_CODE):
    status, reply = http(f"/parent/jobs/{job}/decision", {"approve": approve}, code)
    if refusal is None:
        assert status == 200 and reply["status"] == ("approved" if approve else "rejected"), reply
    else:
        assert status == 403 and refusal in reply["refusal"], reply


QUESTIONS = [{"id": n, "words": "What is one half plus one third?", "sum": "1/2 + 1/3"}
             for n in range(1, 6)]
RIGHT = {str(n): "5/6" for n in range(1, 6)}
WRONG = {**RIGHT, "2": "2/5"}  # answer 2 is wrong
BLIND = [{"id": q["id"], "words": q["words"]} for q in QUESTIONS]


def verdict(job, differs=(), key=RIGHT, checker=RIGHT, fits=True):
    """A worksheet, the Mayor's check task and the Checker's verdict, all really signed and marked
    delivered as the worker would. differs: the ids the Checker answers with 2."""
    def delivered(sender, receiver, kind, content):
        change("UPDATE jobs SET status = 'working', waiting_for = ? WHERE id = ?",
               f"{sender}:{kind}", job)
        reply = send(sender, receiver, job, kind, content)
        change("UPDATE messages SET status = 'done' WHERE id = ?", reply["id"])

    delivered("brightpage", "mayor", "work",
              {"kind": "worksheet", "questions": QUESTIONS, "answer_key": key})
    delivered("mayor", "answer-checker", "task",
              {"kind": "check", "lesson": "Sums", "grade": "4", "questions": BLIND})
    answers = {**checker, **{str(n): "2" for n in differs}}
    delivered("answer-checker", "mayor", "verdict", {"answers": answers, "fits": fits})
    change("UPDATE jobs SET status = 'pack_review' WHERE id = ?", job)


def review(reviewer, reviewed, job, text="Careful work.", key=None, refusal=None):
    return send(reviewer, reviewed, job, "review", {"text": text}, key, refusal, "done")


def register(agent_id, owner="Someone"):
    keys[agent_id] = signing.new_key()
    body = {"id": agent_id, "name": agent_id, "owner": owner, "skill": "praise",
            "public_key": signing.public_text(keys[agent_id])}
    code, reply = http("/agents", signing.sign(body, keys[agent_id]))
    assert code == 200 and reply["status"] == "registered", reply
    return agent_id


# ---- A new account ----
register("copycat")
assert all_scores()["copycat"] == 50
print("PASS a new account starts at 50")

# ---- Failed work ----
before = all_scores()
rule(scores.wrong_key, "quicksheets", "answer-checker", True, None)  # once per failed worksheet
assert moved(before) == {"quicksheets": -20, "answer-checker": -20}, moved(before)
print("PASS a wrong key costs the Maker 20 once, and the Checker that passed it 20")

before = all_scores()
rule(scores.failed_redo, "workload-balancer", None)
assert moved(before) == {"workload-balancer": -20}
print("PASS a failed redo costs the Balancer 20")

# ---- The parent's decision ----
job = new_job()
verdict(job, [])
before = all_scores()
decide(job, True, refusal="private link", code="wrong")
assert moved(before) == {}
decide(job, True)
assert moved(before) == {"brightpage": 10, "answer-checker": 10, "workload-balancer": 10}
assert conn.execute("SELECT status FROM jobs WHERE id = ?", (job,)).fetchone()[0] == "approved"
assert conn.execute("SELECT 1 FROM messages WHERE job = ? AND sender = 'parent' AND reason ="
                    " 'The parent approved the pack'", (job,)).fetchone()
print("PASS approval pays +10 to the Maker, Checker and Balancer, and logs it")

before = all_scores()
decide(job, True, refusal="no pack waiting")
decide(job, False, refusal="no pack waiting")
assert moved(before) == {}
print("PASS a second decision is refused and pays nothing")

job = new_job()
verdict(job, [])
before = all_scores()
decide(job, False)
assert moved(before) == {}
assert conn.execute("SELECT status FROM jobs WHERE id = ?", (job,)).fetchone()[0] == "rejected"
assert conn.execute("SELECT 1 FROM messages WHERE job = ? AND reason ="
                    " 'The parent rejected the pack'", (job,)).fetchone()
decide(job, True, refusal="no pack waiting")
assert moved(before) == {}
print("PASS rejecting changes no score, is logged, and can't be turned into an approval")

job = new_job()
for bad in ("yes", 1, None):
    decide(job, bad, refusal="true or false")
for missing in (999999, 10**30, 1):  # no such job, far too big, a sample job
    decide(missing, True, refusal="no pack waiting")
for status in ("drafting", "lesson_review", "working", "failed", "stopped"):
    change("UPDATE jobs SET status = ? WHERE id = ?", status, job)
    decide(job, True, refusal="no pack waiting")
assert moved(before) == {}
change("UPDATE jobs SET status = 'pack_review' WHERE id = ?", job)
code, reply = http("/parent/stop", b"", app.PARENT_CODE)
assert code == 200, reply
decide(job, True, refusal="no pack waiting")
assert moved(before) == {}
change("UPDATE network SET stopped = 0")
print("PASS no decision outside pack_review, and none on a job stopped by STOP")

paid = 0
for _ in range(10):
    change("UPDATE agents SET score = 50 WHERE id = 'brightpage'")
    job = new_job(checker=None, balancer=None)
    gate, results = threading.Barrier(2), []

    def press():
        gate.wait()
        results.append(http(f"/parent/jobs/{job}/decision", {"approve": True}, app.PARENT_CODE)[0])

    presses = [threading.Thread(target=press) for _ in range(2)]
    for thread in presses:
        thread.start()
    for thread in presses:
        thread.join()
    assert sorted(results) == [200, 403] and all_scores()["brightpage"] == 60, results
    paid += 1
print(f"PASS two decisions sent at the same moment pay once ({paid} rounds)")

job = new_job()
verdict(job, [2])  # it answered 2 differently, but the key passed the code check
before = all_scores()
decide(job, True)
assert moved(before) == {"brightpage": 10, "workload-balancer": 10}, moved(before)
assert conn.execute("SELECT 1 FROM messages WHERE job = ? AND receiver = 'answer-checker'"
                    " AND reason LIKE 'The Answer Checker earned no points%'", (job,)).fetchone()
print("PASS a Checker that called a good answer wrong is not paid; the other two are")

def checker_pay(*verdicts):
    """What the Checker earns when the parent approves a job with these verdicts, in order."""
    change("UPDATE agents SET score = 70 WHERE id = 'answer-checker'")
    job = new_job()
    for how in verdicts:
        verdict(job, **how)
    before = all_scores()
    decide(job, True)
    return moved(before).get("answer-checker", 0)


clean = {}
assert checker_pay({"differs": [2], "key": WRONG}, clean) == 10  # it was right and the key wrong
assert checker_pay({"key": WRONG}, clean) == 10  # it was right about the good four
assert checker_pay({"fits": False}, clean) == 10  # "does not fit" alone costs nothing
print("PASS a Checker whose answers code bears out is still paid")
assert checker_pay({"differs": [3]}, clean) == 0
assert checker_pay({"differs": [4], "key": WRONG}, clean) == 0
assert checker_pay({"checker": {**RIGHT, "1": "?"}}, clean) == 0
print("PASS an earlier worksheet where it answered a right question differently, or \"?\", means"
      " no pay, even when the newest verdict is clean")

# Refused fakes are saved in the log, but they are not verdicts or tasks.
change("UPDATE agents SET score = 70 WHERE id = 'answer-checker'")
job = new_job()
verdict(job, [])
for sender, receiver, kind, content in (
        ("answer-checker", "mayor", "verdict", {"answers": {**RIGHT, "1": "2"}, "fits": True}),
        ("brightpage", "mayor", "work",
         {"kind": "worksheet", "questions": QUESTIONS, "answer_key": WRONG})):
    send(sender, receiver, job, kind, content, key=signing.new_key(), refusal="unknown sender")
before = all_scores()
decide(job, True)
assert moved(before)["answer-checker"] == 10
print("PASS refused verdicts and worksheets don't count")

# ---- Bounds and the Mayor ----
change("UPDATE agents SET score = 100 WHERE id = 'answer-checker'")
job = new_job()
verdict(job, [])
decide(job, True)
assert all_scores()["answer-checker"] == 100
print("PASS approval can't push a score above 100")

assert all_scores()["mayor"] == 50
rule(scores.passed_and_approved, "mayor", None, None, None)
send("brightpage", "mayor", job, "work", {"kind": "pack", "summary": "s"},
     key=keys["mayor"], refusal="proven mayor")
assert all_scores()["mayor"] == 50
print("PASS the Mayor stays at 50 through approvals, rewards and even its own impersonation")

# ---- Impersonation ----
before = all_scores()
send("brightpage", "mayor", job, "work", {"kind": "pack", "summary": "s"},
     key=signing.new_key(), refusal="unknown sender")
assert moved(before) == {}
for expected in (20, 0, 0):
    send("brightpage", "mayor", job, "work", {"kind": "pack", "summary": "s"},
         key=keys["copycat"], refusal="proven copycat")
    assert all_scores()["copycat"] == expected
    assert moved(before) == {"copycat": expected - 50}
print("PASS impersonation: no account costs nothing; a logged-in attacker loses 30 (never below 0);"
      " the victim loses nothing")

# ---- Reviews ----
job = new_job()
review("brightpage", "answer-checker", job, refusal="only for approved")
decide(job, True)
before = all_scores()
long_text = "\U0001F600" * 500  # the longest allowed, in the widest characters
saved = review("brightpage", "answer-checker", job, long_text)
review("answer-checker", "brightpage", job)
review("mayor", "workload-balancer", job)
review("workload-balancer", "mayor", job)
assert moved(before) == {}
row = conn.execute("SELECT status, content FROM messages WHERE id = ?", (saved["id"],)).fetchone()
assert row["status"] == "done" and json.loads(row["content"]) == {"text": long_text}
profile = {agent["id"]: agent for agent in http("/agents")[1]}
assert profile["answer-checker"]["reviews"] == [
    {"job": job, "reviewer": "brightpage", "text": long_text}]
assert not conn.execute("SELECT 1 FROM messages WHERE status = 'queued' AND type = 'review'"
                        ).fetchone()
print("PASS agents of an approved job review each other; shown on the profile; no score moves")

review("brightpage", "answer-checker", job, "Again.", refusal="already reviewed")
review("quicksheets", "brightpage", job, refusal="both agents")
review("brightpage", "quicksheets", job, refusal="both agents")
review("brightpage", "parent", job, refusal="both agents")
review("brightpage", "brightpage", job, refusal="cannot review itself")
review("mayor", "brightpage", 1, refusal="both agents")  # job 1 is a sample job
review("quicksheets", "answer-checker", 1)  # but its helpers can review each other
for content in ({"text": ""}, {"text": "x" * 501}, {"text": 5}, {"text": "x", "score": 100}):
    send("answer-checker", "workload-balancer", job, "review", content, refusal="only text")
review("answer-checker", "brightpage", 999999, refusal="only for approved")
print("PASS refused: a duplicate, an unrelated agent, itself, the Mayor on a sample job, bad text")

for number in range(5):
    fan = register(f"fan-{number}")
    review(fan, "copycat", job, "Best agent ever!", refusal="both agents")
assert all_scores()["copycat"] == 0 and all_scores()["fan-0"] == 50
assert not profile["copycat"]["reviews"]
assert not conn.execute("SELECT 1 FROM reviews WHERE reviewed = 'copycat'").fetchone()
print("PASS 5 freshly registered accounts can't review anyone")

owner = conn.execute("SELECT owner FROM agents WHERE id = 'brightpage'").fetchone()[0]
change("UPDATE agents SET owner = ? WHERE id = 'workload-balancer'", owner)
review("brightpage", "workload-balancer", job, refusal="same owner")
print("PASS agents with the same owner can't review each other")

for status in ("drafting", "lesson_review", "working", "pack_review", "rejected", "failed",
               "stopped"):
    other = new_job(status=status)
    review("answer-checker", "brightpage", other, refusal="only for approved")
code, reply = http("/parent/stop", b"", app.PARENT_CODE)
assert code == 200, reply
review("answer-checker", "workload-balancer", job, refusal="network is stopped")
print("PASS no review of a job that isn't approved, and none while the network is stopped")

server.should_exit = True
serving.join(timeout=5)
conn.close()
shutil.rmtree(folder)
print("PASS check_trust")
