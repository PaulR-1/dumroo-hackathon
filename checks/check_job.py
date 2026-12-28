"""python -m checks.check_job: the real program, from goal to an approved pack.
Real Claude calls: 2 Opus, 2 Sonnet and 1 Haiku when the worksheet and week pass first time.
python -m checks.check_job stop: presses STOP during the lesson call (1 Opus).
The student is the first in TEST_STUDENTS.md. For another: check_job --student NICKNAME"""
import asyncio
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

# Set first, so this can never touch the real data folder.
folder = tempfile.mkdtemp()
os.environ["DUMROO_DATA_DIR"] = folder
with socket.socket() as probe:
    probe.bind(("127.0.0.1", 0))
    PORT = probe.getsockname()[1]
os.environ["DUMROO_PORT"] = str(PORT)

import uvicorn  # noqa: E402
import uvicorn.config  # noqa: E402

import app, claude, db, reset, school, test_student, worker  # noqa: E401, E402

LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))
STUDENT = test_student.load(sys.argv[2] if sys.argv[1:2] == ["--student"] else None)


def request(path, data=None, method="GET"):
    headers = {"X-Parent-Code": app.PARENT_CODE} if path.startswith("/parent") else {}
    body = json.dumps(data).encode() if data is not None else None
    made = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", data=body,
                                  headers=headers, method=method)
    with LOCAL.open(made, timeout=30) as reply:
        return json.load(reply)


async def http(path, data=None, method="GET"):
    return await asyncio.to_thread(request, path, data, method)


appeared = {}  # message id -> when we first saw it


async def state_when(ready, limit=400):
    """Poll until ready(state), noting when each message first showed up."""
    end = time.time() + limit
    while True:
        state = await http("/state")
        for row in state["log"]:
            appeared.setdefault(row["id"], time.time())
        if ready(state):
            return state
        assert time.time() < end, f"timed out; job is {state['job']}"
        await asyncio.sleep(0.2)


def find_rows(state, kind, sender=None, receiver=None):
    return [row for row in reversed(state["log"]) if row["type"] == kind
            and sender in (None, row["sender"]) and receiver in (None, row["receiver"])]


async def normal_job():
    start = time.time()
    job_id = (await http("/parent/jobs", STUDENT, "POST"))["job"]
    state = await state_when(lambda s: s["job"]["status"] != "drafting")
    job = state["job"]
    assert job["status"] == "lesson_review", [r["reason"] for r in find_rows(state, "event")]
    lesson = job["lesson"]
    print(f"LESSON ({time.time() - start:.1f} s)\nPattern: {lesson['pattern']}\n"
          f"Title: {lesson['title']}\n\n{lesson['text']}\n")
    assert job["worksheet"] is None and job["maker"] is None
    print("PASS a lesson waits for the parent; nobody is hired yet")

    approved = time.time()
    await http(f"/parent/jobs/{job_id}/lesson", {"text": lesson["text"], "approve": True}, "POST")
    state = await state_when(lambda s: s["job"]["status"] != "working")
    job = state["job"]
    print("WHAT THE PARENT'S LOG SAYS")
    for row in find_rows(state, "event", receiver="network") + find_rows(state, "event", "code"):
        print(" ", row["reason"])
    assert job["status"] == "pack_review", job["status"]

    sheet = job["worksheet"]
    print("\nWORKSHEET")
    for q in sheet["questions"]:
        print(f"  {q['id']}. {q['words']}\n     sum: {q['sum']}    key: {sheet['answer_key'][str(q['id'])]}")
    assert school.wrong_answers(**sheet) == [] and job["waiting_for"] is None
    tasks = find_rows(state, "task", "mayor")
    verdict = find_rows(state, "verdict")[-1]
    makers = [r for r in tasks if r["receiver"] not in (job["checker"], job["balancer"])]
    checks = [r for r in tasks if r["receiver"] == job["checker"]]
    weeks = [r for r in tasks if r["receiver"] == job["balancer"]]
    works = find_rows(state, "work", job["maker"])
    plans = find_rows(state, "work", job["balancer"])
    print("\nHIRE REASONS")
    for row in makers:
        print(f"  maker {row['receiver']}: {row['reason']}")
    print(f"  checker {checks[-1]['receiver']}: {checks[-1]['reason']}")
    print(f"  balancer {weeks[0]['receiver']}: {weeks[0]['reason']}")
    print(f"\nWorksheet Maker's note: {works[-1]['reason']}")
    print(f"VERDICT {verdict['content']}\n  {verdict['reason']}")
    blocks = job["week"]["blocks"]
    print("\nWEEK")
    for day, free in STUDENT["free_minutes"].items():
        placed = ", ".join(f"{b['item']} {b['minutes']}" for b in blocks if b["day"] == day)
        print(f"  {day} (at most {min(free, STUDENT["daily_limit"])}): {placed or '-'}")
    print(f"Balancer's note: {plans[-1]['reason']}")
    assert school.week_problems(blocks, school.LESSON_MINUTES, school.WORKSHEET_MINUTES,
                                STUDENT["free_minutes"], STUDENT["daily_limit"]) == []
    packs = [r for r in find_rows(state, "work", "mayor", "parent") if '"pack"' in r["content"]]
    print(f"\nPACK\n  {json.loads(packs[-1]['content'])['summary']}\n  {packs[-1]['reason']}")
    when = lambda row: appeared[row["id"]]
    print(f"\nSECONDS  hire: {when(makers[0]) - approved:.1f}  worksheet: "
          f"{when(works[-1]) - when(makers[-1]):.1f}  check: {when(verdict) - when(checks[-1]):.1f}"
          f"  week: {when(plans[-1]) - when(weeks[0]):.1f}  whole run: {time.time() - start:.1f}")
    print("jobs.claude_calls:", job["claude_calls"])
    assert not [r for r in state["log"] if r["status"] == "refused"]
    print("PASS goal to a pack waiting for the parent")

    async def scores():
        return {a["id"]: a["score"] for a in await http("/agents") if a["status"] == "runs"}

    before = await scores()
    await http(f"/parent/jobs/{job_id}/decision", {"approve": True}, "POST")
    after = await scores()
    print("\nSCORES before -> after approval")
    for agent, score in before.items():
        print(f"  {agent}: {score} -> {after[agent]}")
    assert (await http("/state"))["job"]["status"] == "approved"
    print("PASS the parent approved the pack")
    assert (await http("/parent/student", method="POST"))["student"] == STUDENT
    await http("/parent/student/forget", method="POST")
    raw = b"".join(open(os.path.join(folder, f), "rb").read()
                   for f in os.listdir(folder) if f.startswith("network.db"))
    for text in (STUDENT["nickname"], STUDENT["goal"], lesson["title"], sheet["questions"][0]["words"]):
        assert json.dumps(text)[1:-1].encode() not in raw, f"still saved: {text}"
    assert await scores() == after and (await http("/state"))["job"] is None
    print("PASS Forget this student: nothing of it is left in the database file, scores unchanged")


def claude_processes():
    """(pid, name) of the Claude processes started by this Python program, however deep."""
    if os.name == "nt":
        command = ["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process | "
                   "ForEach-Object { '{0} {1} {2}' -f $_.ProcessId, $_.ParentProcessId, $_.Name }"]
    else:
        command = ["ps", "-eo", "pid=,ppid=,comm="]
    lines = subprocess.run(command, capture_output=True, text=True, check=True).stdout.splitlines()
    rows = [line.split(None, 2) for line in lines if line.strip()]
    everyone = {(pid, name) for pid, _, name in rows}
    found, parents = set(), {str(os.getpid())}
    while parents:
        children = {(pid, name) for pid, parent, name in rows if parent in parents}
        parents = {pid for pid, _ in children - found}
        found |= children
    return {p for p in found if "claude" in p[1].lower()}, everyone


async def stopped_job():
    await http("/parent/jobs", STUDENT, "POST")
    await state_when(lambda s: s["job"]["claude_calls"] == 1)
    await asyncio.sleep(3)
    during, _ = await asyncio.to_thread(claude_processes)
    assert during, "found no claude process during the call, so this check proves nothing"
    before = await http("/state")
    assert before["job"]["status"] == "drafting" and before["job"]["lesson"] is None
    pressed = time.time()
    await http("/parent/stop", method="POST")
    while True:
        mine, everyone = await asyncio.to_thread(claude_processes)
        # A killed parent hides its children from the tree, so look for them by pid too.
        left = mine | (during & everyone)
        step_over = worker._step is None or worker._step.done() or not mine
        if not left and step_over:
            break
        assert time.time() - pressed < 20, f"still running: {left}"
        await asyncio.sleep(0.2)
    closed = time.time() - pressed
    print(f"STOP about 3 s into the lesson call: {len(during)} Claude process(es) before,"
          f" 0 after, gone within {closed:.1f} s (timing includes listing the processes)")
    await asyncio.sleep(15)
    after = await http("/state")
    last = max(row["id"] for row in before["log"])
    new = [row for row in reversed(after["log"]) if row["id"] > last]
    for row in new:
        print(f"  new: {row['type']} {row['sender']} -> {row['receiver']}: {row['reason']}")
    assert len(new) == 2 and all(
        row["type"] == "event" and row["reason"] == "The parent pressed STOP" for row in new), new
    old = [row for row in after["log"] if row["id"] <= last]
    assert old == before["log"], "an earlier message changed"
    job = after["job"]
    assert (job["status"], job["lesson"], job["waiting_for"], job["claude_calls"]) == (
        "stopped", None, None, 1), job
    assert not (await asyncio.to_thread(claude_processes))[0]
    print("PASS the call was cancelled, no Claude process is left, and in the next 15 s nothing"
          " but the STOP events was added")


async def main():
    servers = []

    class Kept(uvicorn.Server):  # so that we can shut the program down at the end
        def __init__(self, config):
            super().__init__(config)
            servers.append(self)

    uvicorn.Server = Kept
    uvicorn.config.LOGGING_CONFIG["loggers"]["uvicorn.access"]["level"] = "WARNING"
    app.print = lambda *args, **kwargs: None  # the parent's link holds the code: never show it
    program = asyncio.create_task(app.main())
    while not (servers and servers[0].started):
        assert not program.done(), "the program did not start"
        await asyncio.sleep(0.05)
    try:
        await (stopped_job() if sys.argv[1:] == ["stop"] else normal_job())
    finally:
        calls = db.connect()
        print("Claude calls tried by this run:", calls.execute(
            "SELECT COALESCE(SUM(claude_calls), 0) FROM jobs").fetchone()[0])
        calls.close()
        servers[0].should_exit = True
        await program


sys.stdout.reconfigure(encoding="utf-8")
reset.reset(folder)
# No one presses Setup in a check, so this process counts it as done. check_setup.py tests Setup.
claude.ready = True
try:
    asyncio.run(main())
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("PASS check_job")
