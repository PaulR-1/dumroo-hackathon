"""python -m checks.check_school: sums, answers, week limits, search ranking and hire limits."""
import json
import os
import secrets
import shutil
import tempfile

# Set first, so this can never touch the real data folder.
folder = tempfile.mkdtemp()
os.environ["DUMROO_DATA_DIR"] = folder

import db, reset, router, school, search, signing  # noqa: E401, E402

# ---- Sums ----
for text, answer in (("45 - 20% * 45", "36"), ("1/2 + 1/3", "5/6"), ("1/4 - 1/2", "-1/4"),
                     ("(3 + 4 + 8) / 3", "5"), ("6:8", "3/4"), ("2^6", "64"),
                     ("25% * 50", "12.5"), ("0.1 + 0.2", "0.3"), ("684 - 251", "433")):
    assert school.solve(text) == answer, (text, school.solve(text))
assert school.calculate("45 - 20%") != school.calculate("45 - 20% * 45")
assert school.is_sum("(" * 10 + "1+1" + ")" * 10) and school.is_sum("1+" * 99 + "1")
for bad in ("1+" * 100 + "1", "(" * 11 + "1+1" + ")" * 11, "2^7", "1234567890123 + 1", "5",
            "1/0", "2 +", "(1+1", "x + 1", "__import__('os')", "999999999999^6", "1e9 + 1", "", 5):
    assert not school.is_sum(bad), bad
print("PASS sums: exact, with %, ratios and brackets; length, depth, power and size limits hold")

# ---- Answers ----
for same in (("36", "36.0"), ("1/2", "2/4", "0.5", "1:2"), ("1 1/2", "3/2", "1.5"), ("3:4", "0.75")):
    assert len({school.read_answer(a) for a in same}) == 1, same
for bad in ("25%", "36 pesos", "1/0", "-1:2", "5/6\n", "", 36, "?"):
    assert not school.is_answer(bad), bad
five = [{"id": n, "words": "w", "sum": "1/4 + 1/4"} for n in (5, 3, 1, 2, 4)]
key = {"1": "1/2", "2": "2/4", "3": "2/8", "4": "0.5", "5": "1"}
assert school.wrong_answers(five, key) == [3, 5]
assert school.different_answers(key, {**key, "1": "0.5", "2": "?", "5": "2"}) == [2, 5]
print("PASS answers: compared by value, no units or line breaks, and \"?\" always differs")

# ---- Week limits ----
free = {"Mon": 60, "Tue": 30, "Wed": 0, "Thu": 90, "Fri": 40, "Sat": 20, "Sun": 75}
limit = 45


def week(*blocks):
    plan = [dict(zip(("day", "item", "minutes"), block)) for block in blocks]
    return school.week_problems(plan, 30, 30, free, limit)


assert week(("Mon", "lesson", 30), ("Thu", "worksheet", 30)) == []
assert week(("Mon", "lesson", 30), ("Mon", "worksheet", 15), ("Tue", "worksheet", 15)) == []
assert week(("Thu", "lesson", 30), ("Thu", "worksheet", 30)) == ["Thu has 60 minutes, but the most is 45 minutes"]
assert week(("Wed", "lesson", 30), ("Mon", "worksheet", 30)) == ["Wed has 30 minutes, but the most is 0 minutes"]
assert week(("Sat", "lesson", 30), ("Mon", "worksheet", 30)) == ["Sat has 30 minutes, but the most is 20 minutes"]
assert week(("Mon", "lesson", 30)) == ["The worksheet needs 30 minutes, but the plan has 0 minutes"]
assert week(("Mon", "lesson", 31), ("Thu", "worksheet", 29)) == [
    "The lesson needs 30 minutes, but the plan has 31 minutes",
    "The worksheet needs 30 minutes, but the plan has 29 minutes"]
assert school.week_problems([{"day": "Fri", "item": "lesson", "minutes": 30}], 30, 0, {}, 45) == [
    "Fri has 30 minutes, but the most is 0 minutes"]
assert school.week_has_room(free, limit) and school.week_has_room({"Mon": 60}, 60)
assert not school.week_has_room({"Mon": 600}, 45) and not school.week_has_room({"Mon": 59}, 90)
assert not school.week_has_room({}, 45)
print("PASS week: all minutes placed exactly, no day over its free time or the daily limit")

# ---- Search ----
reset.reset(folder)
conn = db.connect()


def change(sql, *values):
    with db.transaction(conn):
        return conn.execute(sql, values).lastrowid


def ids(skill, permission="work", job=None):
    return [agent["id"] for agent in search.find(conn, skill, permission, job)]


MAKE, CHECK = "make-math-worksheet", "check-math"
assert ids(MAKE) == ["quicksheets", "brightpage"]  # 80 before 70
assert set(search.find(conn, MAKE, "work")[0]) == {"id", "name", "owner", "skill", "score"}
change("UPDATE agents SET score = 70 WHERE id = 'quicksheets'")
assert ids(MAKE) == ["brightpage", "quicksheets"]  # a tie: by id, the same every time
change("UPDATE agents SET score = 80 WHERE id = 'quicksheets'")
assert ids("make-decimal-worksheet") == [] and ids(MAKE, "verdict") == [] and ids("praise") == []
assert ids(CHECK, "verdict") == ["answer-checker"]
assert ids(MAKE, job={"tried_makers": '["quicksheets"]', "maker": None}) == ["brightpage"]
assert ids(MAKE, job={"tried_makers": None, "maker": None}) == ["quicksheets", "brightpage"]
print("PASS search: running agents with the skill and permission, highest score first")

# ---- Hire limits, through the router ----
keys = {row["id"]: signing.load_key(row["id"]) for row in conn.execute("SELECT id FROM agents")}
QUESTIONS = [{"id": n, "words": "What is one half plus one third?"} for n in range(1, 6)]
MINUTES = {"lesson_minutes": 30, "worksheet_minutes": 30, "free_minutes": free, "daily_limit": 45}
TASKS = {"worksheet": {"kind": "worksheet", "lesson": "Lesson.", "grade": "4", "count": 5, "notes": ""},
         "check": {"kind": "check", "lesson": "Lesson.", "grade": "4", "questions": QUESTIONS},
         "week": {"kind": "week", **MINUTES}}


def new_job(**columns):
    columns = {"family": "Your family", "goal": "A goal", "status": "working", "waiting_for": "mayor:task", **columns}
    return change(f"INSERT INTO jobs ({', '.join(columns)})"
                  f" VALUES ({', '.join('?' * len(columns))})", *columns.values())


def hire(job, receiver, task, kind="task"):
    content = TASKS[task] if kind == "task" else {**TASKS[task], "problems": ["Mon is over"]}
    if kind == "redo":
        change("UPDATE jobs SET waiting_for = 'mayor:redo' WHERE id = ?", job)
    message = {"sender": "mayor", "receiver": receiver, "job": job, "type": kind,
               "content": content, "reason": "Best fit.", "time": db.utc_now(),
               "nonce": secrets.token_hex(16)}
    return router.receive(conn, json.dumps(signing.sign(message, keys["mayor"])).encode())


def job_row(job):
    return conn.execute("SELECT * FROM jobs WHERE id = ?", (job,)).fetchone()


def refused(job, receiver, task, why, kind="task"):
    before = dict(job_row(job))
    result = hire(job, receiver, task, kind)
    assert result["status"] == "refused" and why in result["refusal"], result
    after = dict(job_row(job))
    if kind == "redo":
        before["waiting_for"] = after["waiting_for"]
    assert after == before, after  # nothing saved, still the Mayor's turn


def accepted(job, receiver, task, column, kind="task"):
    result = hire(job, receiver, task, kind)
    assert result["status"] == "queued", result
    assert job_row(job)[column] == receiver, dict(job_row(job))


job = new_job()
refused(job, "times-tables", "worksheet", "wrong receiver")  # profile only
refused(job, "decimals", "worksheet", "wrong receiver")
refused(job, "answer-checker", "worksheet", "wrong content")  # wrong skill
change("""UPDATE agents SET can_send = '["accept"]' WHERE id = 'brightpage'""")
refused(job, "brightpage", "worksheet", "cannot be hired")  # no permission to send work
change("""UPDATE agents SET can_send = '["accept", "work", "review"]' WHERE id = 'brightpage'""")
accepted(job, "quicksheets", "worksheet", "maker")
print("PASS hire: profile only, wrong skill and missing permission refused; the maker is saved")

job = new_job(tried_makers='["quicksheets"]')
refused(job, "quicksheets", "worksheet", "cannot be hired")
accepted(job, "brightpage", "worksheet", "maker")
print("PASS hire: a maker that already failed this job is refused")

change("UPDATE agents SET owner = 'QuickSheets Studio' WHERE id = 'answer-checker'")
refused(new_job(maker="quicksheets"), "answer-checker", "check", "cannot be hired")
accepted(new_job(maker="brightpage"), "answer-checker", "check", "checker")
print("PASS hire: a checker with the maker's owner is refused")

other = signing.new_key()
change("INSERT INTO agents VALUES ('other-balancer', 'Other Balancer', 'Someone', 'balance-week',"
       " '[\"work\"]', ?, 50, 'runs')", signing.public_text(other))
job = new_job()
accepted(job, "workload-balancer", "week", "balancer")
refused(job, "other-balancer", "week", "only to the balancer already hired", "redo")
accepted(job, "workload-balancer", "week", "balancer", "redo")
print("PASS hire: a redo goes only to the balancer already hired")

conn.close()
shutil.rmtree(folder)
print("PASS check_school")
