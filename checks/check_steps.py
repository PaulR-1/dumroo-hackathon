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

import agents, app, claude, db, reset, test_student, worker  # noqa: E401, E402


async def no_claude(*args, **kwargs):
    raise AssertionError("check_steps must not call Claude")


claude.ask = no_claude
# No one presses Setup in a check, so this process counts it as done. check_setup.py tests Setup.
claude.ready = True
KID = test_student.load()
QUESTIONS = [{"id": n, "words": "What is one half plus one third?", "sum": "1/2 + 1/3"}
             for n in range(1, 6)]
BLIND = [{"id": q["id"], "words": q["words"]} for q in QUESTIONS]
RIGHT = {str(n): "5/6" for n in range(1, 6)}
WRONG = {**RIGHT, "2": "2/5", "4": "1"}
ODD = {**RIGHT, "3": "?"}  # a Checker that can't solve question 3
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


async def draft_lesson(student, on_attempt, should_stop):
    on_attempt()
    assert student == {name: KID[name] for name in ("nickname", "grade", "goal", "mistakes",
                                                    "notes")}, student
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
    fits = plan["fits"].pop(0) if plan.get("fits") else True  # one per verdict
    return {"answers": plan["checker"].pop(0), "fits": fits, "reason": "I solved them."}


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
    job = app.start_job(worker.conn, KID)["job"]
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

    def checked(job):
        """(reason, content) of code's line after each verdict."""
        found = rows("SELECT reason, content FROM messages WHERE job = ? AND sender = 'code' AND"
                     " reason LIKE 'Code checked the answers: %' ORDER BY id", job)
        return [(r[0], json.loads(r[1])) for r in found]

    # Wrong key, the Checker agrees with all of it: both lose 20. Then a right key.
    job, row = await run_job(keys={"quicksheets": WRONG, "brightpage": RIGHT},
                             checker=[WRONG, RIGHT])
    assert changes(job) == [("quicksheets", 80, 60), ("answer-checker", 100, 80)], changes(job)
    hires = [s for s in seen if s[0] == "hire"]
    assert [h[1] for h in hires] == [["maker", "checker", "balancer"], ["maker"]], hires
    assert hires[1][2] == {"maker": ["brightpage"]}, hires[1]
    assert [s[1] for s in seen if s[0] == "make"] == ["quicksheets", "brightpage"]
    task = [s for s in seen if s[0] == "make"][0][2]
    assert task == {"kind": "worksheet", "count": 5, "grade": KID["grade"], "notes": KID["notes"],
                    "lesson": "Same bottoms first\n\nEdited by the parent."}, task
    assert (row["status"], row["waiting_for"], row["maker"], row["checker"]) == (
        "pack_review", None, "brightpage", "answer-checker"), dict(row)
    assert json.loads(row["tried_makers"]) == ["quicksheets"] and row["claude_calls"] == 8
    assert json.loads(row["worksheet"]) == {"questions": QUESTIONS, "answer_key": RIGHT}
    (bad, found), (good, found2) = checked(job)
    assert bad == ("Code checked the answers: Question 2 is wrong. Its sum gives 5/6, but the key"
                   " says 2/5. Question 4 is wrong. Its sum gives 5/6, but the key says 1."), bad
    assert good == ("Code checked the answers: All 5 are right and the Answer Checker agreed. Code"
                    " confirmed it."), good
    assert set(found) == {"wrong_ids", "differ_ids", "fits", "sums"}
    assert (found["wrong_ids"], found["differ_ids"], found["fits"]) == ([2, 4], [], True)
    assert found["sums"][1] == {"id": 2, "sum": "1/2 + 1/3", "right": "5/6", "key": "2/5",
                                "checker": "2/5"}, found["sums"]
    order = [r[0] for r in rows("SELECT type || ':' || sender FROM messages WHERE job = ? ORDER BY"
                                " id", job)]
    assert order.index("verdict:answer-checker") < order.index("event:code")
    assert "The worksheet was thrown away: the code check found a wrong answer." in reasons(job)
    assert app.checker_earned(worker.conn, row)  # nothing it called was proven otherwise
    print("PASS wrong key, Checker agrees: Maker 80 to 60 and Checker 100 to 80; code logs once,"
          " after the verdict:", bad)

    for content, reason in checks_sent(job):
        assert content == {"kind": "check", "lesson": "Same bottoms first\n\nEdited by the parent.",
                           "grade": KID["grade"], "questions": BLIND}, content
        assert reason == "I trust answer-checker as checker."
    print("PASS the check task holds only the lesson, grade, ids and words: no sum, no key")

    # Wrong key, the Checker differs: only the Maker loses.
    job, row = await run_job(keys={"quicksheets": WRONG, "brightpage": RIGHT},
                             checker=[RIGHT, RIGHT])
    assert changes(job) == [("quicksheets", 80, 60)], changes(job)
    assert row["status"] == "pack_review" and app.checker_earned(worker.conn, row)
    print("PASS wrong key, Checker differs: only the Maker loses 20")

    # Right key, but the Checker differs: thrown away, another Maker, no score.
    job, row = await run_job(keys={"quicksheets": RIGHT, "brightpage": RIGHT},
                             checker=[ODD, RIGHT])
    assert not changes(job) and BEFORE.items() <= all_scores().items(), changes(job)
    assert (row["status"], row["maker"]) == ("pack_review", "brightpage"), dict(row)
    said = checked(job)[0][0]
    assert said == ("Code checked the answers: The key matches its sums. But the Answer Checker got"
                    " a different answer on question 3. Nobody is proven wrong, so no score"
                    " changes."), said
    assert ("The worksheet was thrown away: the Answer Checker got a different answer. No score"
            " changes.") in reasons(job)
    assert not app.checker_earned(worker.conn, row)
    print("PASS right key, Checker differs: no score changes and another Maker;", said)

    # Right key, but off the lesson or grade: the next Maker is hired and no score moves.
    job, row = await run_job(keys={"quicksheets": RIGHT, "brightpage": RIGHT},
                             checker=[RIGHT, RIGHT], fits=[False, True])
    assert not changes(job) and BEFORE.items() <= all_scores().items(), changes(job)
    assert [s[1] for s in seen if s[0] == "make"] == ["quicksheets", "brightpage"]
    assert [s[1] for s in seen if s[0] == "hire"][1:] == [["maker"]]
    assert (row["status"], row["maker"]) == ("pack_review", "brightpage"), dict(row)
    assert json.loads(row["tried_makers"]) == ["quicksheets"] and row["claude_calls"] == 8
    assert ("The worksheet was thrown away: the Answer Checker says it does not fit the lesson and"
            " grade. No score changes.") in reasons(job)
    assert app.checker_earned(worker.conn, row)
    print("PASS right key that does not fit is thrown away, the next Maker is hired, no score"
          " changes")

    # Both Makers fail. Each case: keys, checker answers, fits, the reasons shown, score changes.
    wrong_key = "QuickSheets sent a wrong answer key"
    off = "questions that did not fit the lesson and grade"
    off_two = f"BrightPage Worksheet Maker sent {off}"
    cases = [
        ((WRONG, WRONG), (RIGHT, RIGHT), [True, True],
         f"{wrong_key}; BrightPage Worksheet Maker sent a wrong answer key",
         [("quicksheets", 80, 60), ("brightpage", 70, 50)]),
        ((WRONG, RIGHT), (RIGHT, RIGHT), [True, False], f"{wrong_key}; {off_two}",
         [("quicksheets", 80, 60)]),
        ((RIGHT, RIGHT), (RIGHT, RIGHT), [False, False], f"QuickSheets sent {off}; {off_two}", []),
        ((WRONG, RIGHT), (RIGHT, ODD), [False, True],
         f"{wrong_key} and {off}; BrightPage Worksheet Maker sent answers the Answer Checker did"
         " not agree with", [("quicksheets", 80, 60)]),
    ]
    for (first, second), said, fits, why, expected in cases:
        job, row = await run_job(keys={"quicksheets": first, "brightpage": second},
                                 checker=list(said), fits=list(fits))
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
    job, row = await run_job(keys={"quicksheets": WRONG}, checker=[RIGHT],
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
        return {"keys": {"quicksheets": RIGHT}, "checker": [RIGHT]}

    week_task = {"kind": "week", "lesson_minutes": 30, "worksheet_minutes": 30,
                 "free_minutes": KID["free_minutes"], "daily_limit": KID["daily_limit"]}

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
    async def work_out(args):
        out = await agents.calculate.handler(args)
        return out.get("is_error", False), out["content"][0]["text"]

    five = ["45 - 20% * 45", "1/2 + 1/3", "(3 + 4 + 8) / 3", "6:8", "1/0"]
    jsonschema.validate({"sums": five}, agents.calculate.input_schema)
    failed, out = await work_out({"sums": five})
    out = json.loads(out)
    assert not failed and [o.get("answer") for o in out] == ["36", "5/6", "5", "3/4", None], out
    assert out[4]["error"] == "a sum can't divide by 0"
    bad = [{}, {"sums": []}, {"sums": "1+1"}, {"sums": ["1+1"] * 6}]
    for args in bad:
        failed, out = await work_out(args)
        assert failed and out.startswith("Error:"), (args, out)
    print("PASS calculate answers five sums in one call, with an error text for a bad one")

    good = {str(n): "36" for n in range(1, 6)}
    for answer in ("36", "2.5", "3/4", "1 1/2", "3:4", "-4", "?"):
        jsonschema.validate(answer, agents.CHECKER_ANSWER)
    for schema in (agents.ANSWER, agents.CHECKER_ANSWER, agents.SUM):
        for text in ("36\n", "1\n2", "25 pesos"):
            try:
                jsonschema.validate(text, schema)
                raise AssertionError(f"the schema let {text!r} through")
            except jsonschema.ValidationError:
                pass
    agents.check_verdict({"answers": {**good, "1": "?"}})
    sheet = {"questions": [{"sum": "1+1"}], "answer_key": good}
    agents.check_sheet(sheet)
    for wrong in ({**sheet, "questions": [{"sum": "1+("}]}, {**sheet, "answer_key": {"1": "?"}}):
        try:
            agents.check_sheet(wrong)
            raise AssertionError("a bad worksheet passed")
        except ValueError:
            pass
    print("PASS the answer formats match school.py and let no line break through")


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
