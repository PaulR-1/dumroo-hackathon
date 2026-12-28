"""python -m checks.check_steps: the job steps and trust rules. Makes no Claude calls.
The agents' functions are replaced by fixed answers. Everything else is real: each message is
signed with that agent's saved key, posted to /messages and handled by the worker."""
import ast
import asyncio
import json
import os
import shutil
import socket
import tempfile
import threading
import time
from pathlib import Path

# Set first, so this can never touch the real data folder.
folder = tempfile.mkdtemp()
os.environ["DUMROO_DATA_DIR"] = folder

import uvicorn  # noqa: E402

import agents, app, claude, db, reset, sample, worker  # noqa: E401, E402


async def no_claude(*args, **kwargs):
    raise AssertionError("check_steps must not call Claude")


claude.ask = no_claude
GOAL = {"goal": "Add and subtract fractions with unlike bottoms",
        "free_minutes": sample.FREE_MINUTES, "daily_limit": sample.DAILY_LIMIT}
QUESTIONS = [{"id": n, "a": "1/2", "op": "+", "b": "1/3"} for n in range(1, 6)]
RIGHT = {str(n): "5/6" for n in range(1, 6)}
WRONG = {**RIGHT, "2": "2/5", "4": "1"}
seen = []  # what each pretend agent was given
plan = {}  # how each pretend agent behaves in this scenario


async def draft_lesson(goal, quiz, on_attempt, should_stop):
    on_attempt()
    return {"pattern": "Adds the bottoms", "title": "Same bottoms first", "text": "Find one bottom.",
            "reason": "Five mistakes share this pattern."}


async def hire(goal, needs, search, on_attempt, should_stop):
    on_attempt()
    found = {role: search(*agents.ROLES[role][1:]) for role in needs}
    seen.append(("hire", list(needs), {r: [a["id"] for a in f] for r, f in found.items()}))
    picks = {role: found[role][0]["id"] for role in needs if found[role]}
    picks.update(plan.get("picks", {}))
    return {role: {"agent": picks[role], "reason": f"I trust {picks[role]} as {role}."}
            for role in needs}


async def make_worksheet(agent_name, task, on_attempt, should_stop):
    on_attempt()
    if plan.get("fails"):
        raise claude.ClaudeFailed("the usage limit is reached")
    seen.append(("make", agent_name, task))
    return {"questions": QUESTIONS, "answer_key": plan["keys"][agent_name], "reason": "Practice."}


async def check_worksheet(task, on_attempt, should_stop):
    on_attempt()
    seen.append(("check", task))
    return {"result": plan["verdicts"].pop(0), "wrong_ids": [],
            "matches_lesson": plan.get("matches", True), "reason": "I checked it."}


agents.draft_lesson, agents.hire = draft_lesson, hire
agents.make_worksheet, agents.check_worksheet = make_worksheet, check_worksheet

with socket.socket() as probe:
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
server = uvicorn.Server(uvicorn.Config(app.app, host="127.0.0.1", port=port,
                                       log_level="critical", lifespan="off"))
threading.Thread(target=server.run, daemon=True).start()
while not server.started:
    time.sleep(0.02)
worker._address = f"http://127.0.0.1:{port}"


def rows(sql, *values):
    return worker.conn.execute(sql, values).fetchall()


def all_scores():
    return dict(rows("SELECT id, score FROM agents"))


def changes(job):
    return [(r[0], r[1], r[2]) for r in rows(
        'SELECT agent, "before", "after" FROM score_changes WHERE job = ? ORDER BY id', job)]


def reasons(job):
    return [r[0] for r in rows("SELECT reason FROM messages WHERE job = ? ORDER BY id", job)]


async def work_off():
    """Run steps until nothing is left to do."""
    for _ in range(40):
        await worker.step()


async def run_job(**how):
    """Fresh data, then goal to lesson, the parent's approval, and everything after it."""
    plan.clear()
    plan.update(how)
    seen.clear()
    worker.team.clear()
    reset.reset(folder)
    job = app.start_job(worker.conn, GOAL)["job"]
    await work_off()
    status, lesson = rows("SELECT status, lesson FROM jobs WHERE id = ?", job)[0]
    assert status == "lesson_review" and json.loads(lesson)["title"] == "Same bottoms first", status
    assert not seen, "a helper worked before the parent approved the lesson"
    app.save_lesson(worker.conn, job, {"text": "Edited by the parent.", "approve": True})
    await work_off()
    return job, rows("SELECT * FROM jobs WHERE id = ?", job)[0]


def checks_sent(job):
    sent = rows("SELECT content, reason FROM messages WHERE job = ? AND type = 'task'"
                " AND receiver = 'answer-checker' AND status = 'done' ORDER BY id", job)
    return [(json.loads(c), r) for c, r in sent]


async def main():
    worker.conn = db.connect()

    # A wrong key the Checker passed, then a right key the Checker fails.
    job, row = await run_job(keys={"quicksheets": WRONG, "brightpage": RIGHT},
                             verdicts=["pass", "fail"], matches=False)
    assert changes(job) == [("quicksheets", 80, 60), ("answer-checker", 100, 80)], changes(job)
    hires = [s for s in seen if s[0] == "hire"]
    assert [h[1] for h in hires] == [["maker", "checker", "balancer"], ["maker"]], hires
    assert hires[1][2] == {"maker": ["brightpage"]}, hires[1]
    assert [s[1] for s in seen if s[0] == "make"] == ["quicksheets", "brightpage"]
    task = [s for s in seen if s[0] == "make"][0][2]
    assert task == {"kind": "worksheet", "count": 5,
                    "lesson": "Same bottoms first\n\nEdited by the parent."}, task
    assert (row["status"], row["waiting_for"], row["maker"], row["checker"]) == (
        "working", None, "brightpage", "answer-checker"), dict(row)
    assert json.loads(row["tried_makers"]) == ["quicksheets"] and row["claude_calls"] == 7
    assert json.loads(row["worksheet"]) == {"questions": QUESTIONS, "answer_key": RIGHT}
    log = reasons(job)
    assert any(r.startswith("Code checked the answers: wrong on question 2: 1/2 + 1/3 = 5/6, "
                            "the key says 2/5; question 4") for r in log), log
    assert "Code checked the answers: all 5 right" in log
    assert ("The worksheet passed the code check. The Answer Checker disagreed and said fail, but"
            " the sums are right. The Answer Checker says it does not match the lesson; please"
            " judge that.") in log
    assert "Principal searched for make-fraction-worksheet and found: BrightPage Worksheet Maker (70)" in log
    print("PASS a wrong key: Maker 80 to 60 and the passing Checker 100 to 80, once; the next hire"
          " can only be BrightPage; a right key with a 'fail' verdict passes and changes no score")

    wrong_check, right_check = checks_sent(job)
    for content, reason in (wrong_check, right_check):
        assert set(content) == {"kind", "lesson", "questions", "answer_key"}, content
        assert reason == "I trust answer-checker as checker."
    assert {**wrong_check[0], "answer_key": RIGHT} == right_check[0]  # only the key differs
    assert [s[1] for s in seen if s[0] == "check"] == [wrong_check[0], right_check[0]]
    print("PASS the check task holds only the lesson, questions and key, with the same reason"
          " whether the code found mistakes or not")

    # Both Makers wrong; the Checker catches both.
    job, row = await run_job(keys={"quicksheets": WRONG, "brightpage": WRONG},
                             verdicts=["fail", "fail"])
    assert changes(job) == [("quicksheets", 80, 60), ("brightpage", 70, 50)], changes(job)
    assert all_scores()["answer-checker"] == 100
    assert (row["status"], row["worksheet"], row["waiting_for"]) == ("failed", None, None)
    assert reasons(job)[-1] == worker.BOTH_FAILED, reasons(job)[-1]
    assert worker.BOTH_FAILED == ("Both Worksheet Makers sent a wrong answer key, so no worksheet"
                                  " was delivered. You can start a new job.")
    assert not rows("SELECT 1 FROM messages WHERE job = ? AND status = 'queued'", job)
    print("PASS a Checker that fails a wrong key loses nothing; both Makers wrong ends the job"
          " with that reason and no worksheet")

    before = {"quicksheets": 80, "brightpage": 70, "answer-checker": 100}
    job, row = await run_job(fails=True)
    assert row["status"] == "failed" and reasons(job)[-1] == "the usage limit is reached"
    assert not changes(job) and before.items() <= all_scores().items()
    print("PASS ClaudeFailed ends the job with its reason and no score change")

    for who in ("times-tables", "answer-checker", "nobody-here"):
        job, row = await run_job(picks={"maker": who})
        assert row["status"] == "failed" and row["maker"] is None, dict(row)
        assert reasons(job)[-1].startswith("A message was refused:"), reasons(job)[-1]
        assert not [s for s in seen if s[0] == "make"] and not changes(job)
        print(f"PASS Principal naming {who} as Maker is refused, nobody is hired:", reasons(job)[-1])
    job, row = await run_job(keys={"quicksheets": WRONG}, verdicts=["fail"],
                             picks={"maker": "quicksheets"})  # the same failed Maker again
    assert row["status"] == "failed" and len([s for s in seen if s[0] == "make"]) == 1
    assert "cannot be hired" in reasons(job)[-1] and len(changes(job)) == 1
    print("PASS a Maker that already failed this job can't be rehired")

    worker.conn.close()


async def tool_checks():
    async def solve(**args):
        return await agents.solve_fractions.handler(args)

    right = await solve(a="3/4", op="-", b="1/2")
    assert right["content"][0]["text"] == "1/4" and not right.get("is_error")
    bad = [{"a": "x", "op": "+", "b": "1"}, {"a": "1/0", "op": "+", "b": "1"}, {"a": "1", "b": "1"},
           {"a": "1", "op": "*", "b": "1"}, {"a": "1e999999999", "op": "+", "b": "1"}]
    for args in bad:
        out = await solve(**args)
        assert out["is_error"] and out["content"][0]["text"].startswith("Error:"), (args, out)
    print(f"PASS solve_fractions answers 1/4, and gives an error text for {len(bad)} bad inputs")


def import_check():
    tree = ast.parse((Path(__file__).resolve().parent.parent / "agents.py").read_text("utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            names.add(node.module.split(".")[0])
    assert not names & {"db", "router", "worker", "search", "sqlite3"}, names
    print("PASS agents.py imports only:", ", ".join(sorted(names)))


asyncio.run(main())
asyncio.run(tool_checks())
import_check()
server.should_exit = True
shutil.rmtree(folder, ignore_errors=True)
print("PASS check_steps")
