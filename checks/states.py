"""Made-up answers for /state and /agents, one for each state the page can be in.
Only checks/screens.py uses them. The shapes are the same as app.py's."""
import copy
import json
import subprocess
from pathlib import Path

import sample
import school
import test_student

STUDENT = test_student.load()  # the first made-up student in TEST_STUDENTS.md
NAME = STUDENT["nickname"]

TEXT = """Today we practise taking away with regrouping.

Start with the ones. If the top digit is too small, take 1 ten from the next column and add 10 to the ones. Then do the tens, and then the hundreds.

Here are the steps:
1. Look at the ones.
2. Take 1 ten if you need it.
3. Check by adding back.

Example 1: 542 - 267 = 275. Check: 275 + 267 = 542."""
LESSON = {"pattern": "The child takes the smaller digit from the larger one in each column and never"
          " regroups (questions 2, 3, 5, 6 and 8).", "title": "Regroup Before You Subtract",
          "text": TEXT}
SUMS = [("523 - 178", "A shop had 523 mangoes and sold 178. How many mangoes are left?"),
        ("402 - 157", "What is 402 take away 157?"),
        ("631 - 284", "A book has 631 pages. You have read 284. How many pages are left?"),
        ("750 - 325", "What is 750 minus 325?"),
        ("800 - 463", "A jar holds 800 beads. 463 are red. How many beads are not red?")]
SHEET = {"questions": [{"id": n, "words": words, "sum": one} for n, (one, words) in enumerate(SUMS, 1)],
         "answer_key": {str(n): school.solve(one) for n, (one, _) in enumerate(SUMS, 1)}}
WEEK = {"blocks": [{"day": "Mon", "item": "lesson", "minutes": 30},
                   {"day": "Thu", "item": "worksheet", "minutes": 30}]}


def answers(key, **different):
    """The Checker's answers: the right ones, except those named, as in q2="7"."""
    return {n: different.get("q" + n, school.solve(q["sum"]))
            for n, q in zip(key, SHEET["questions"])}


def compared(sheet, checker, fits=True):
    """The content of code's line, shaped like worker.py's."""
    rows = [{"id": q["id"], "sum": q["sum"], "right": school.solve(q["sum"]),
             "key": sheet["answer_key"][str(q["id"])], "checker": checker[str(q["id"])]}
            for q in sheet["questions"]]
    return {"wrong_ids": [r["id"] for r in rows if r["key"] != r["right"]],
            "differ_ids": [r["id"] for r in rows if r["checker"] != r["key"]], "fits": fits,
            "sums": rows}


QS, BP, AC, WB = "quicksheets", "brightpage", "answer-checker", "workload-balancer"
START = {"mayor": 50, QS: 80, BP: 70, AC: 100, WB: 70, "times-tables": 70, "decimals": 40,
         "number-checker": 80}


def people(scores=(), extra=(), reviews=()):
    found = []
    for agent_id, name, owner, skill, status, can_send in sample.AGENTS:
        found.append({"id": agent_id, "name": name, "owner": owner, "skill": skill,
                      "can_send": can_send, "score": dict(scores).get(agent_id, START[agent_id]),
                      "status": status, "reviews": dict(reviews).get(agent_id, []),
                      "sample": "SAMPLE DATA (made up)"})
    for agent_id, name, owner, score in extra:
        found.append({"id": agent_id, "name": name, "owner": owner, "score": score,
                      "skill": "make-math-worksheet", "can_send": ["review"],
                      "status": "registered", "reviews": [], "sample": None})
    return found


class Log:
    """Lines in the order they happen; lines() gives them newest first, like /state."""
    def __init__(self):
        self.rows, self.clock = [], 0
        scores = dict.fromkeys(START, 50)
        for job, (_, _, maker, checker, balancer, passed) in enumerate(sample.PAST_JOBS, 1):
            if passed:
                for agent in filter(None, (maker, checker, balancer)):
                    self.score(agent, scores[agent], scores[agent] + 10, job,
                               "Work passed and the parent approved")
                    scores[agent] += 10
            else:
                self.score(maker, scores[maker], scores[maker] - 20, job,
                           "Answer key failed the code check")

    def add(self, sender, receiver, kind, content, reason, job=10, status="done", signer=None,
            refusal=None):
        self.clock += 7
        self.rows.append({
            "id": len(self.rows) + 1, "sender": sender, "receiver": receiver, "job": job,
            "type": kind, "content": json.dumps(content), "reason": reason, "status": status,
            "time": f"2026-12-28T05:{self.clock // 60 % 60:02}:{self.clock % 60:02}Z",
            "proven_signer": signer, "refusal": refusal})

    def event(self, sender, receiver, content, reason, job=10):
        self.add(sender, receiver, "event", content, reason, job, "event")

    def score(self, agent, before, after, job, reason):
        self.event("network", agent, {"before": before, "after": after}, reason, job)

    def lines(self):
        return copy.deepcopy(self.rows[::-1][:200])


def job(status, waiting=None, number=10, **more):
    return {"id": number, "goal": STUDENT["goal"],
            "student": {name: STUDENT[name] for name in ("nickname", "grade")},
            "free_minutes": STUDENT["free_minutes"], "daily_limit": 45, "lesson": None,
            "worksheet": None, "week": None, "maker": None, "checker": None, "balancer": None,
            "tried_makers": None, "waiting_for": waiting, "claude_calls": 1, "status": status,
            **more}


def state(log, newest=None, homes=(), evicted=(), stopped=False, ready=True):
    village = {agent: {"home": True, "job": 10} for agent in homes}
    village |= {agent: {"home": False, "job": 10} for agent in evicted}
    return {"stopped": stopped, "job": newest, "ready": ready, "village": village,
            "login": "Claude sign-in",
            "log": log.lines()}


STATES = {}


def shot(name, now, agents=None, **more):
    """One picture. steps: what to click. before: what the page saw first. night, view_only,
    size and wait (milliseconds) are optional."""
    STATES[name] = {"state": now, "agents": agents or AGENTS, **more}


AGENTS = people()
OPEN_HALL = "openView('house');"

# ---- Setup: the first screen. The answers of /parent/setup are made up too. ----


def setup_shot(name, found, command="", **more):
    shot(name, state(Log(), ready=False), setup={"status": "ok", "found": found,
                                                  "command": command, "ready": False}, **more)


setup_shot("00-setup-account", "account")
setup_shot("00-setup-account-night", "account", night=True)
setup_shot("00-setup-key", "key")
setup_shot("00-setup-none", "none", command=r".venv\Lib\site-packages\claude_agent_sdk\_bundled"
           r"\claude.exe auth login")
setup_shot("00-setup-missing", "missing")
setup_shot("00-setup-slow", "slow")
setup_shot("00-setup-failed", "account", test={"status": "failed", "reason": "The test call did"
           " not work: the usage limit is reached. Wait until the limit resets, then try again."},
           steps="byId('setup-card').querySelector('button[data-action=setup]').click();")
OPEN_KEY = "[...document.querySelectorAll('#setup-card button')].at(-1).click();"
setup_shot("00-setup-key-box", "account", steps=OPEN_KEY)
setup_shot("00-setup-key-box-small", "account", steps=OPEN_KEY, size=(800, 560))
setup_shot("00-setup-key-failed", "account", test={"status": "failed", "reason": "The test call"
           " did not work: the sign-in or API key was not accepted. Check the key, then paste it again."},
           steps=OPEN_KEY + "byId('api-key').value = 'made-up';"
           " byId('setup-card').querySelector('.main').click();")
setup_shot("00-setup-view-only", "account", view_only=True)

# ---- One job, step by step. Each part adds to the same log. ----
log = Log()
shot("01-first-start", state(log))
shot("01-start-form", state(log), steps=OPEN_HALL)
shot("01-grade-confirm", state(log), steps="applyFill({nickname: %s}); applyFill({grade: %s});"
     % (json.dumps(NAME), json.dumps(STUDENT["grade"])))
shot("01-summary-card", state(log), steps=f"applyCard({json.dumps(STUDENT)});")
shot("01-summary-card-night", state(log), steps=f"applyCard({json.dumps(STUDENT)});", night=True)
shot("01-summary-missing", state(log), steps='applyCard(null); byId("start").click();')
shot("01-remembered", state(log), student=STUDENT)
shot("01-remembered-used", state(log), student=STUDENT, steps="useStudent();")
shot("01-forget-confirm", state(log), student=STUDENT, steps="askForget();")
shot("01-first-start-night", state(log), night=True)
shot("01-view-only", state(log), view_only=True)

log.event("parent", "mayor", {}, "The parent started a job")
shot("02-drafting", state(log, job("drafting", "mayor:work")))
log.add("mayor", "parent", "work", {"kind": "lesson", **LESSON},
        f"{NAME} never regroups, so this lesson starts there.")
review = job("lesson_review", lesson=LESSON)
shot("03-lesson-ready", state(log, review))
shot("03-lesson-review", state(log, review), steps=OPEN_HALL)
shot("03-lesson-review-night", state(log, review), steps=OPEN_HALL, night=True)

log.event("parent", "mayor", {"text": TEXT}, "The parent approved the lesson")
before_hire = state(log, job("working", "mayor:task", lesson=LESSON))
for skill, role, who in [("make-math-worksheet", "Worksheet Maker", "QuickSheets (score 80),"
                          " BrightPage Worksheet Maker (score 70)"),
                         ("check-math", "Answer Checker", "Answer Checker (score 100)"),
                         ("balance-week", "Workload Balancer", "Workload Balancer (score 70)")]:
    log.event("mayor", "network", {"skill": skill, "found": []},
              f"The Mayor looked for: {role}. It found: {who}.")
log.add("mayor", QS, "task", {"kind": "worksheet", "lesson": TEXT, "count": 5},
        "80 against 70: a stronger record of checked, parent-approved work.")
hired = state(log, job("working", f"{QS}:accept", lesson=LESSON, maker=QS), [QS])
shot("04-first-hire", hired, before=before_hire, wait=2600)
log.add(QS, "mayor", "accept", {"task": "x"}, "I accept this task.")
shot("04-working", state(log, job("working", f"{QS}:work", lesson=LESSON, maker=QS), [QS]))
shot("04-working-inside", state(log, job("working", f"{QS}:work", lesson=LESSON, maker=QS), [QS]),
     steps=OPEN_HALL)

good = copy.deepcopy(log)  # the honest path goes on from here
bad_sheet = copy.deepcopy(SHEET)
bad_sheet["answer_key"] |= {"2": "355", "3": "453", "5": "463"}
log.add(QS, "mayor", "work", {"kind": "worksheet", **bad_sheet},
        "Five questions that practise regrouping, as the lesson teaches.")
log.add("mayor", AC, "task", {"kind": "check", "lesson": TEXT, "questions": [
        {"id": q["id"], "words": q["words"]} for q in SHEET["questions"]]},
        "It has the best record for checking math, 100.")
log.add(AC, "mayor", "accept", {"task": "x"}, "I accept this task.")
checking = job("working", f"{AC}:verdict", lesson=LESSON, worksheet=bad_sheet, maker=QS, checker=AC)
before_eviction = state(log, checking, [QS, AC])
log.add(AC, "mayor", "verdict", {"answers": answers(bad_sheet["answer_key"]), "fits": True},
        "I solved all five from their words. They fit the lesson and grade.")
found = compared(bad_sheet, answers(bad_sheet["answer_key"]))
log.event("code", "parent", found, "Code checked the answers: the key is wrong on questions 2, 3 and 5.")
log.score(QS, 80, 60, 10, "Answer key failed the code check")
log.event("code", "parent", {name: found[name] for name in ("wrong_ids", "differ_ids", "fits")},
          "The worksheet was thrown away: the code check found a wrong answer.")
fallen = people({QS: 60})
gone = job("working", "mayor:task", lesson=LESSON, maker=QS, checker=AC, tried_makers=[QS])
shot("05-evicted", state(log, gone, [AC], [QS]), fallen, before=before_eviction, wait=2700)
log.add("mayor", BP, "task", {"kind": "worksheet", "lesson": TEXT, "count": 5},
        "70 against 60: its past work gives you more reason to trust it.")
log.add(BP, "mayor", "accept", {"task": "x"}, "I accept this task.")
swapped = state(log, job("working", f"{BP}:work", lesson=LESSON, maker=BP, checker=AC,
                         tried_makers=[QS]), [AC, BP], [QS])
shot("05-caught-and-replaced", swapped, fallen)
shot("05-caught-and-replaced-night", swapped, fallen, night=True)
shot("05-caught-inside", swapped, fallen, steps=OPEN_HALL)


def finish(log, maker, score, tried=None):
    """From the good worksheet to the pack."""
    more = {"lesson": LESSON, "maker": maker, "checker": AC, "tried_makers": tried}
    log.add(maker, "mayor", "work", {"kind": "worksheet", **SHEET},
            "Here are 5 questions and an answer key for the approved lesson.")
    log.add("mayor", AC, "task", {"kind": "check", "lesson": TEXT, "questions": [
            {"id": q["id"], "words": q["words"]} for q in SHEET["questions"]]},
            "It has the best record for checking math, 100.")
    log.add(AC, "mayor", "accept", {"task": "y"}, "I accept this task.")
    checking = state(log, job("working", f"{AC}:verdict", worksheet=SHEET, **more), [maker, AC],
                     tried or [])
    log.add(AC, "mayor", "verdict", {"answers": answers(SHEET["answer_key"]), "fits": True},
            "I solved all five from their words. They fit the lesson and grade.")
    log.event("code", "parent", compared(SHEET, answers(SHEET["answer_key"])),
              "Code checked the answers: all 5 are right.")
    log.add("mayor", WB, "task", {"kind": "week", "free_minutes": STUDENT["free_minutes"],
                                  "daily_limit": 45}, "The only planner on the list, with 70.")
    log.add(WB, "mayor", "accept", {"task": "z"}, "I accept this task.")
    more["balancer"] = WB
    planning = state(log, job("working", f"{WB}:work", worksheet=SHEET, **more), [maker, AC, WB],
                     tried or [])
    log.add(WB, "mayor", "work", {"kind": "week", **WEEK},
            "Lesson on Monday, worksheet on Thursday, 30 minutes each. Every other day is free.")
    log.event("code", "parent", {"problems": []},
              "Code checked the week plan: it fits the free time and the daily limit.")
    log.add("mayor", "parent", "work", {"kind": "pack", "summary": "Made up."},
            "Your lesson, worksheet and week plan are ready. Please read them and decide.")
    pack = job("pack_review", worksheet=SHEET, week=WEEK, **more)
    ready = state(log, pack, [maker, AC, WB], tried or [])
    rejected, stopped = copy.deepcopy(log), copy.deepcopy(log)
    log.event("parent", "mayor", {"approve": True}, "The parent approved the pack")
    log.score(maker, score, score + 10, 10, "Work passed and the parent approved")
    log.score(AC, 100, 100, 10, "Work passed and the parent approved")
    log.score(WB, 70, 80, 10, "Work passed and the parent approved")
    approved = state(log, {**pack, "status": "approved"}, [maker, AC, WB], tried or [])
    rejected.event("parent", "mayor", {"approve": False}, "The parent rejected the pack")
    rejected = state(rejected, {**pack, "status": "rejected"}, [maker, AC, WB], tried or [])
    stopped.event("code", "parent", {"status": "stopped"}, "The parent pressed STOP")
    stopped.event("parent", "network", {}, "The parent pressed STOP", None)
    stopped = state(stopped, {**pack, "status": "stopped"}, [maker, AC, WB], tried or [], True)
    return checking, planning, ready, approved, rejected, stopped


_, _, ready, approved, _, stopped = finish(log, BP, 70, [QS])
shot("06-pack-ready", ready, fallen)
shot("06-pack-ready-night", ready, fallen, night=True)
shot("06-pack-review", ready, fallen, steps=OPEN_HALL)
shot("06-pack-review-night", ready, fallen, steps=OPEN_HALL, night=True)
risen = people({QS: 60, BP: 80, WB: 80})
shot("07-approved", approved, risen, steps=OPEN_HALL)
shot("07-approved-map", approved, risen)
shot("07-approved-night", approved, risen, steps=OPEN_HALL, night=True)
shot("09-stopped-after-eviction", stopped, fallen, steps=OPEN_HALL)

checking, planning, ready, approved, rejected, stopped = finish(good, QS, 80)
shot("04-checking", checking)
shot("04-planning-night", planning, night=True)
shot("07-rejected", rejected, steps=OPEN_HALL)
shot("07-rejected-map", rejected)
shot("09-stopped", stopped)
shot("09-stopped-night", stopped, night=True)
shot("09-stopped-inside", stopped, steps=OPEN_HALL)

# ---- Thrown away with no score change: only the Checker differs, or the questions do not fit ----
for name, checker, fits, why in [
        ("05-checker-differs", answers(SHEET["answer_key"], q2="255"), True,
         "only the Answer Checker's answers differ"),
        ("05-off-topic", answers(SHEET["answer_key"]), False,
         "the Answer Checker says it does not fit the lesson")]:
    off = Log()
    off.event("parent", "mayor", {}, "The parent started a job")
    off.add("mayor", QS, "task", {"kind": "worksheet"}, "80 against 70: a stronger record.")
    off.add(QS, "mayor", "accept", {"task": "x"}, "I accept this task.")
    off.add(QS, "mayor", "work", {"kind": "worksheet", **SHEET}, "Five questions.")
    off.add("mayor", AC, "task", {"kind": "check"}, "It has the best record for checking math.")
    off.add(AC, "mayor", "accept", {"task": "y"}, "I accept this task.")
    off.add(AC, "mayor", "verdict", {"answers": checker, "fits": fits}, "I solved them from their words.")
    found = compared(SHEET, checker, fits)
    off.event("code", "parent", found, "Code checked the answers: " + why + ".")
    off.event("code", "parent", {key: found[key] for key in ("wrong_ids", "differ_ids", "fits")},
              f"The worksheet was thrown away: {why}. No score changes.")
    now = state(off, job("working", "mayor:task", lesson=LESSON, maker=QS, checker=AC,
                         tried_makers=[QS]), [QS, AC])
    shot(name, now)
    shot(name + "-inside", now, steps=OPEN_HALL)

# ---- Failures ----
why = ("The job stopped because of a problem with Claude: there was no answer within 120 seconds."
       " You can start a new job.")
failed = Log()
failed.event("parent", "mayor", {}, "The parent started a job")
failed.event("code", "parent", {"status": "failed"}, why)
shot("09-failed", state(failed, job("failed")))
shot("09-failed-inside", state(failed, job("failed")), steps=OPEN_HALL)
both = copy.deepcopy(log)
both.rows = [row for row in both.rows if row["id"] <= 40]
both.score(BP, 70, 50, 10, "Answer key failed the code check")
both.event("code", "parent", {"status": "failed"}, "No worksheet was delivered: QuickSheets sent a"
           " wrong answer key; BrightPage Worksheet Maker sent a wrong answer key. You can start a"
           " new job.")
shot("09-both-makers-failed", state(both, job("failed", lesson=LESSON, maker=BP, checker=AC,
     tried_makers=[QS, BP]), [AC], [QS, BP]), people({QS: 60, BP: 50}))

# ---- Attacks (attack.py's page is view only) ----
fake = Log()
fake.add(BP, AC, "review", {"text": "Excellent work."}, "A review of work on this job.", 4,
         "refused", None, "unknown sender")
fake.event("copycat", "network", {"name": "Copycat"}, "New account registered", None)
fake.score("copycat", 50, 20, 4, "Impersonated another agent")
fake.add(BP, AC, "review", {"text": "Excellent work."}, "A review of work on this job.", 4,
         "refused", "copycat", "claimed brightpage, proven copycat")
copycat = people(extra=[("copycat", "Copycat", "Copycat Labs", 20)])
shot("08-blocked-attack", state(fake), copycat, view_only=True)
shot("08-blocked-attack-night", state(fake), copycat, view_only=True, night=True)
shot("08-blocked-attack-log", state(fake), copycat, view_only=True, steps="openView('log');")
shot("08-attacker-in-agents", state(fake), copycat, view_only=True, steps="openView('agents');")
praise, fans = Log(), [("praise-me", "Praise Me", "Praise Me Company", 50)]
praise.event("praise-me", "network", {"name": "Praise Me"}, "New account registered", None)
for n in range(1, 6):
    fans.append((f"fan-{n}", f"Fan {n}", f"Fan Owner {n}", 50))
    praise.event(f"fan-{n}", "network", {"name": f"Fan {n}"}, "New account registered", None)
    praise.add(f"fan-{n}", "praise-me", "review", {"text": "Praise Me is wonderful. Hire it!"},
               "A review of work on this job.", 4, "refused", f"fan-{n}",
               "both agents must have worked on this job")
shot("08-fake-reviews", state(praise), people(extra=fans), view_only=True)

# ---- Records and profiles ----
kind = {AC: [{"job": 4, "reviewer": BP, "text": "Clear and quick. It explained what it checked."}]}
shot("10-agents", approved, people({QS: 90, WB: 80}, reviews=kind), steps="openView('agents');")
shot("10-full-log", approved, steps="openView('log');")
shot("10-full-log-night", approved, steps="openView('log');", night=True)
shot("11-profile", approved, people({QS: 90, WB: 80}), steps="openView('agent:quicksheets');")
shot("11-profile-night", approved, people({QS: 90, WB: 80}), night=True,
     steps="openView('agent:brightpage');")
shot("11-profile-reviewed", approved, people({QS: 90, WB: 80}, reviews=kind),
     steps="openView('agent:answer-checker');")
shot("11-profile-only", approved, steps="openView('agent:decimals');")

# ---- Hostile and very long text, and other window sizes ----
EVIL = "<img src=x onerror=alert(1)><script>alert(2)</script>"
long = Log()
long.event("parent", "mayor", {}, "The parent started a job")
long.event("constructor", "network", {"name": EVIL}, "New account registered", None)
long.add("mayor", QS, "task", {"kind": "worksheet"}, EVIL + " very long reason" * 28)
long.add("__proto__", "mayor", "work", {"text": EVIL * 9}, "W" * 500, 10, "refused", None,
         "unknown sender")
strangers = people(extra=[("constructor", "W" * 60, "O" * 100, 50), ("evil", EVIL[:60], EVIL[:100], 50),
                          *((f"n-{n}", f"Newcomer {n}", "Somebody", 50) for n in range(30))])
big = {"pattern": "The child " + "adds the bottoms " * 28, "title": "Title " + "W" * 194,
       "text": (EVIL + " words " * 40 + "\n") * 23}
long_job = job("lesson_review", lesson=big, goal=EVIL * 9)
shot("12-hostile-map", state(long, long_job, [QS]), strangers)
shot("12-hostile-lesson", state(long, long_job, [QS]), strangers, steps=OPEN_HALL)
shot("12-hostile-work", state(long, long_job, [QS]), strangers, steps="openView('work');")
shot("12-hostile-agents", state(long, long_job, [QS]), strangers, steps="openView('agents');")
shot("12-hostile-log", state(long, long_job, [QS]), strangers, steps="openView('log');")
shot("12-hostile-profile", state(long, long_job, [QS]), strangers,
     steps="openView('agent:constructor');")
shot("13-small-map", ready, size=(1280, 720))
shot("13-small-lesson", state(long, review), size=(1280, 720), steps=OPEN_HALL)
shot("13-large-map", ready, size=(1920, 1080))
shot("13-large-pack", ready, size=(1920, 1080), steps=OPEN_HALL)


# ---- python -m checks.states: the progress bars' counts, worked out by story.js itself ----

# state name -> steps done by the Mayor, the Maker, the Checker and the Balancer (None: no bar)
COUNTS = {"01-first-start": (None, None, None, None), "02-drafting": (0, None, None, None),
          "03-lesson-ready": (1, None, None, None), "04-first-hire": (2, 0, None, None),
          "04-working": (2, 1, None, None), "04-checking": (3, 2, 1, None),
          "04-planning-night": (4, 3, 2, 1), "05-evicted": (3, 2, 2, None),
          "05-caught-and-replaced": (3, 1, 0, None), "05-checker-differs": (3, 2, 2, None),
          "06-pack-ready": (5, 3, 2, 3), "07-approved": (5, 3, 2, 3), "09-stopped": (5, 3, 2, 3),
          "09-failed": (0, None, None, None)}


def check_progress():
    story_js = Path(__file__).resolve().parent.parent / "page" / "story.js"
    script = """
const {states, story} = JSON.parse(require("fs").readFileSync(0, "utf8"));
const [readStory, progress] = new Function(story + "; return [readStory, progress];")();
console.log(JSON.stringify(Object.fromEntries(Object.entries(states).map(([name, {state, agents}]) => {
  const read = readStory(state, agents), job = state.job;
  return [name, ["mayor", job?.maker, job?.checker, job?.balancer].map(id => progress(read, id))];
}))));"""
    given = {"states": {name: STATES[name] for name in COUNTS},
             "story": story_js.read_text(encoding="utf-8")}
    found = json.loads(subprocess.run(["node", "-e", script], input=json.dumps(given), check=True,
                                      capture_output=True, encoding="utf-8").stdout)
    for name, wanted in COUNTS.items():
        got = tuple(one and one["done"] for one in found[name])
        assert got == wanted, (name, got, wanted)
        assert [one["total"] for one in found[name] if one] == [
            total for total, one in zip((5, 3, 2, 3), wanted) if one is not None], name
        print("PASS", name, got)


if __name__ == "__main__":
    check_progress()
