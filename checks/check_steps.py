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

import jsonschema  # noqa: E402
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
BEFORE = {"quicksheets": 80, "brightpage": 70, "answer-checker": 100, "workload-balancer": 70}


def block(day, item, minutes=30):
    return {"day": day, "item": item, "minutes": minutes}


GOOD_WEEK = [block("Mon", "lesson"), block("Thu", "worksheet")]
BAD_WEEK = [block("Wed", "lesson"), block("Mon", "worksheet", 20)]  # Wed has no free time
LIMIT_REACHED = ("The job stopped because of a problem with Claude: the usage limit is reached."
                 " You can start a new job.")
PROBLEMS = ["The worksheet needs 30 minutes, but the plan has 20 minutes",
            "Wed has 30 minutes, but the most is 0 minutes"]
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
    matches = plan["matches"].pop(0) if plan.get("matches") else True  # one per verdict
    return {"result": plan["verdicts"].pop(0), "wrong_ids": [],
            "matches_lesson": matches, "reason": "I checked it."}


async def plan_week(task, on_attempt, should_stop):
    on_attempt()
    seen.append(("week", task))
    if plan.get("balancer_fails"):
        raise claude.ClaudeFailed("the usage limit is reached")
    if plan.get("stop"):
        if plan["stop"] == "late":
            worker._loop = None  # STOP cannot cancel: the answer arrives afterwards
        app.stop_all(worker.conn)
        if plan["stop"] == "cancel":
            await asyncio.sleep(10)  # STOP cancels the call here
    weeks = plan.get("weeks")  # one per plan asked for
    return {"blocks": weeks.pop(0) if weeks else GOOD_WEEK, "reason": "Spread out."}


real_hire = agents.hire  # for the check of its search tool
agents.draft_lesson, agents.hire, agents.plan_week = draft_lesson, hire, plan_week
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
    """Run steps until nothing is left to do. Each is its own task, so STOP can cancel it."""
    worker._loop = asyncio.get_running_loop()
    for _ in range(40):
        worker._step = asyncio.create_task(worker.step())
        await asyncio.wait({worker._step})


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

    # A wrong key the Checker passed, then a right key the Checker calls "fail".
    job, row = await run_job(keys={"quicksheets": WRONG, "brightpage": RIGHT},
                             verdicts=["pass", "fail"])
    assert changes(job) == [("quicksheets", 80, 60), ("answer-checker", 100, 80)], changes(job)
    hires = [s for s in seen if s[0] == "hire"]
    assert [h[1] for h in hires] == [["maker", "checker", "balancer"], ["maker"]], hires
    assert hires[1][2] == {"maker": ["brightpage"]}, hires[1]
    assert [s[1] for s in seen if s[0] == "make"] == ["quicksheets", "brightpage"]
    task = [s for s in seen if s[0] == "make"][0][2]
    assert task == {"kind": "worksheet", "count": 5,
                    "lesson": "Same bottoms first\n\nEdited by the parent."}, task
    assert (row["status"], row["waiting_for"], row["maker"], row["checker"]) == (
        "pack_review", None, "brightpage", "answer-checker"), dict(row)
    assert json.loads(row["tried_makers"]) == ["quicksheets"] and row["claude_calls"] == 8
    assert json.loads(row["worksheet"]) == {"questions": QUESTIONS, "answer_key": RIGHT}
    log = reasons(job)
    assert any(r.startswith("Code checked the answers: wrong on question 2: 1/2 + 1/3 = 5/6, "
                            "the key says 2/5; question 4") for r in log), log
    assert "Code checked the answers: all 5 are right." in log
    assert ("Code found that every answer is right. The Answer Checker disagreed, but code"
            " worked out each sum again and the answers are right.") in log
    assert "The worksheet was thrown away: the code check found a wrong answer." in log
    assert not app.checker_earned(worker.conn, row)  # it failed a right key for nothing
    assert ("The Mayor looked for: Worksheet Maker. It found: BrightPage Worksheet Maker (score 70)."
            in log)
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

    # A right key, but off the lesson: the next Maker is hired and no score moves.
    job, row = await run_job(keys={"quicksheets": RIGHT, "brightpage": RIGHT},
                             verdicts=["pass", "pass"], matches=[False, True])
    assert not changes(job) and BEFORE.items() <= all_scores().items(), changes(job)
    assert [s[1] for s in seen if s[0] == "make"] == ["quicksheets", "brightpage"]
    assert [s[1] for s in seen if s[0] == "hire"][1:] == [["maker"]]
    assert (row["status"], row["maker"]) == ("pack_review", "brightpage"), dict(row)
    assert json.loads(row["tried_makers"]) == ["quicksheets"] and row["claude_calls"] == 8
    assert ("The worksheet was thrown away: the Answer Checker says it does not match the lesson."
            " No score changes.") in reasons(job)
    assert app.checker_earned(worker.conn, row)
    print("PASS a right key that does not match the lesson is thrown away, the next Maker is hired"
          " and no score changes")

    # Both Makers fail. Each case: keys, matches, the reasons shown, the score changes.
    wrong_key = "QuickSheets sent a wrong answer key"
    off_two = "BrightPage Worksheet Maker sent questions that did not match the lesson"
    cases = [
        ((WRONG, WRONG), [True, True],
         f"{wrong_key}; BrightPage Worksheet Maker sent a wrong answer key",
         [("quicksheets", 80, 60), ("brightpage", 70, 50)]),
        ((WRONG, RIGHT), [True, False], f"{wrong_key}; {off_two}", [("quicksheets", 80, 60)]),
        ((RIGHT, RIGHT), [False, False],
         f"QuickSheets sent questions that did not match the lesson; {off_two}", []),
        ((WRONG, RIGHT), [False, False],
         f"{wrong_key} and questions that did not match the lesson; {off_two}",
         [("quicksheets", 80, 60)]),
    ]
    for (first, second), matches, why, expected in cases:
        job, row = await run_job(keys={"quicksheets": first, "brightpage": second},
                                 verdicts=["fail", "fail"], matches=list(matches))
        assert changes(job) == expected, changes(job)
        assert all_scores()["answer-checker"] == 100
        assert (row["status"], row["worksheet"], row["waiting_for"]) == ("failed", None, None)
        message = f"No worksheet was delivered: {why}. You can start a new job."
        assert reasons(job)[-1] == message, reasons(job)[-1]
        assert not rows("SELECT 1 FROM messages WHERE job = ? AND status = 'queued'", job)
        print(f"PASS both Makers fail, charged {[c[0] for c in expected] or 'nobody'}: {message}")

    await week_checks()

    job, row = await run_job(fails=True)
    assert row["status"] == "failed" and reasons(job)[-1] == LIMIT_REACHED
    assert not changes(job) and BEFORE.items() <= all_scores().items()
    print("PASS ClaudeFailed ends the job with its reason and no score change")

    for who in ("times-tables", "answer-checker", "nobody-here"):
        job, row = await run_job(picks={"maker": who})
        assert row["status"] == "failed" and row["maker"] is None, dict(row)
        assert reasons(job)[-1].startswith("A message was refused:"), reasons(job)[-1]
        assert not [s for s in seen if s[0] == "make"] and not changes(job)
        print(f"PASS the Mayor naming {who} as Maker is refused, nobody is hired:", reasons(job)[-1])
    job, row = await run_job(keys={"quicksheets": WRONG}, verdicts=["fail"],
                             picks={"maker": "quicksheets"})  # the same failed Maker again
    assert row["status"] == "failed" and len([s for s in seen if s[0] == "make"]) == 1
    assert "cannot be hired" in reasons(job)[-1] and len(changes(job)) == 1
    print("PASS a Maker that already failed this job can't be rehired")

    worker.conn.close()


def sent(job, kind, sender="mayor"):
    """(receiver, content, reason) of every delivered message of one type."""
    found = rows("SELECT receiver, content, reason FROM messages WHERE job = ? AND type = ?"
                 " AND sender = ? AND status = 'done' ORDER BY id", job, kind, sender)
    return [(r[0], json.loads(r[1]), r[2]) for r in found]


def packs(job):
    return [m for m in sent(job, "work") if m[1]["kind"] == "pack"]


async def week_checks():
    def right():  # fresh each time: the fake Checker uses up its verdicts
        return {"keys": {"quicksheets": RIGHT}, "verdicts": ["pass"]}

    week_task = {"kind": "week", "lesson_minutes": 30, "worksheet_minutes": 30,
                 "free_minutes": sample.FREE_MINUTES, "daily_limit": sample.DAILY_LIMIT}

    job, row = await run_job(**right())
    assert (row["status"], row["waiting_for"], row["claude_calls"]) == ("pack_review", None, 5)
    assert json.loads(row["week"]) == {"blocks": GOOD_WEEK} and not changes(job)
    assert [s[1] for s in seen if s[0] == "week"] == [week_task]
    balancer = [m for m in sent(job, "task") if m[0] == "workload-balancer"]
    assert balancer == [("workload-balancer", week_task, "I trust workload-balancer as balancer.")]
    [(receiver, pack, why)] = packs(job)
    assert receiver == "parent" and pack["summary"] == (
        "Lesson: Same bottoms first. The worksheet was made by QuickSheets and checked by Answer"
        " Checker; code found all 5 answers right. The week, planned by Workload Balancer: Mon:"
        " lesson 30 minutes; Thu: worksheet 30 minutes."), pack
    assert why == "Your lesson, worksheet and week plan are ready. Please read them and decide."
    assert app.decide_pack(worker.conn, job, {"approve": True}) == {"status": "approved"}
    assert changes(job) == [("quicksheets", 80, 90), ("answer-checker", 100, 100),
                            ("workload-balancer", 70, 80)], changes(job)
    print("PASS a good week: pack_review in 5 calls with the pack in the log; approval pays Maker,"
          " Checker (capped at 100) and Balancer:", pack["summary"])

    job, row = await run_job(**right(), weeks=[BAD_WEEK, GOOD_WEEK])
    redo = {**week_task, "problems": PROBLEMS}
    assert [m[:2] for m in sent(job, "redo")] == [("workload-balancer", redo)], sent(job, "redo")
    assert [s[1] for s in seen if s[0] == "week"] == [week_task, redo]
    assert (row["status"], row["claude_calls"]) == ("pack_review", 6) and not changes(job)
    assert json.loads(row["week"]) == {"blocks": GOOD_WEEK} and len(packs(job)) == 1
    assert f"Code checked the week plan: {'; '.join(PROBLEMS)}" in reasons(job)
    print("PASS a bad week gets one redo with the exact problems, then passes: 6 calls, no penalty")

    job, row = await run_job(**right(),
                             weeks=[BAD_WEEK, BAD_WEEK])
    assert changes(job) == [("workload-balancer", 70, 50)], changes(job)
    assert all_scores() == {**all_scores(), **BEFORE, "workload-balancer": 50}
    assert (row["status"], row["week"], row["waiting_for"]) == ("failed", None, None)
    assert not packs(job) and len(sent(job, "redo")) == 1
    message = ("No pack was made: the week plan still failed after a redo"
               f" ({'; '.join(PROBLEMS)}). You can start a new job.")
    assert reasons(job)[-1] == message, reasons(job)[-1]
    print("PASS a redo that fails too: Balancer 70 to 50, nobody else moves:", message)

    job, row = await run_job(**right(), balancer_fails=True)
    assert (row["status"], row["week"]) == ("failed", None) and not changes(job)
    assert reasons(job)[-1] == LIMIT_REACHED and not packs(job)
    print("PASS ClaudeFailed in the Balancer ends the job with no score change")

    for stop in ("cancel", "late"):
        job, row = await run_job(**right(), stop=stop)
        assert (row["status"], row["week"], row["waiting_for"], row["claude_calls"]) == (
            "stopped", None, None, 5), dict(row)
        assert not changes(job) and not packs(job) and not sent(job, "work", "workload-balancer")
        after = [r[0] for r in rows("SELECT status FROM messages WHERE id >"
                 " (SELECT MAX(id) FROM messages WHERE reason = 'The parent pressed STOP')")]
        assert after == ([] if stop == "cancel" else ["refused"]), after
        total = rows("SELECT COUNT(*) FROM messages")[0][0]
        await work_off()
        assert rows("SELECT COUNT(*) FROM messages")[0][0] == total
    print("PASS STOP while the Balancer plans: a cancelled call adds nothing, a late answer is"
          " refused, and the job stays stopped with no week, pack or score change")


async def tool_checks():
    async def solve(args):
        out = await agents.solve_fractions.handler(args)
        return out.get("is_error", False), out["content"][0]["text"]

    def q(a="1", op="+", b="1", number=1):
        return {"id": number, "a": a, "op": op, "b": b}

    five = [q("3/4", "-", "1/2")] + [q("1/2", "+", "1/3", n) for n in range(2, 6)]
    jsonschema.validate({"questions": five}, agents.solve_fractions.input_schema)
    failed, out = await solve({"questions": five})
    assert not failed and json.loads(out) == [{"id": 1, "answer": "1/4"}] + [
        {"id": n, "answer": "5/6"} for n in range(2, 6)], out
    bad = [{}, {"questions": []}, {"questions": "1+1"}, {"questions": [q()] * 6},
           {"questions": ["x"]}, {"questions": [{"id": 1, "a": "1", "b": "1"}]},
           *({"questions": [q(), one]} for one in (
               q("x", number=2), q("1/0", number=2), q(op="*", number=2),
               q("1e999999999", number=2), q("9" * 21, number=2)))]
    for args in bad:
        failed, out = await solve(args)
        assert failed and out.startswith("Error:"), (args, out)
    assert (await solve(bad[-1]))[1].startswith("Error: cannot solve question 2 (")
    print(f"PASS solve_fractions answers five sums in one call, and gives an error text for"
          f" {len(bad)} bad inputs")


async def search_tool_check():
    """The real hire() up to the Claude call, to get its search tool and run it."""
    asked, kept = [], {}

    async def keep_tools(*args, tools, **kwargs):
        kept["tool"] = tools[0]
        return {}

    def search(skill, can_send):
        asked.append((skill, can_send))
        return [{"id": skill}]

    claude.ask = keep_tools
    await real_hire("goal", list(agents.ROLES), search)
    claude.ask = no_claude
    wanted = [{"skill": skill, "can_send": sends} for _, skill, sends in agents.ROLES.values()]
    jsonschema.validate({"searches": wanted}, kept["tool"].input_schema)
    out = await kept["tool"].handler({"searches": wanted})
    assert asked == [(w["skill"], w["can_send"]) for w in wanted], asked
    assert json.loads(out["content"][0]["text"]) == [
        {**w, "agents": [{"id": w["skill"]}]} for w in wanted]
    print("PASS one search call finds all three roles, one search each, grouped by skill")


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
asyncio.run(search_tool_check())
import_check()
server.should_exit = True
shutil.rmtree(folder, ignore_errors=True)
print("PASS check_steps")
