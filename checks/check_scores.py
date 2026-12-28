"""python -m checks.check_scores"""
import os
import shutil
import tempfile
from fractions import Fraction

# Set first, so this can never touch the real data folder.
folder = tempfile.mkdtemp()
os.environ["DUMROO_DATA_DIR"] = folder

import db, reset, sample, scores  # noqa: E401, E402

reset.reset(folder)
conn = db.connect()


def score(agent):
    return conn.execute("SELECT score FROM agents WHERE id = ?", (agent,)).fetchone()[0]


def all_scores():
    return dict(conn.execute("SELECT id, score FROM agents").fetchall())


expected = {"principal": 50, "quicksheets": 80, "brightpage": 70, "answer-checker": 100,
            "workload-balancer": 70, "times-tables": 70, "decimals": 40, "number-checker": 80}
assert all_scores() == expected, all_scores()
print("the 8 starting scores match PRD.md")

for agent, final in expected.items():
    total = scores.START
    for row in conn.execute("SELECT * FROM score_changes WHERE agent = ? ORDER BY id", (agent,)):
        assert row["before"] == total
        total = row["after"]
    assert total == final, agent
print("score_changes rows add up from 50 to every score")

with db.transaction(conn):
    scores.change_score(conn, "brightpage", 500, "test")
    assert score("brightpage") == 100
    scores.change_score(conn, "brightpage", -500, "test")
    assert score("brightpage") == 0
print("scores stay between 0 and 100")

with db.transaction(conn):
    scores.change_score(conn, "principal", 10, "test")
    scores.change_score(conn, "principal", -30, "test")
assert score("principal") == 50
print("Principal's score never moves")

reset.reset(folder)
with db.transaction(conn):
    scores.wrong_key(conn, "quicksheets", "answer-checker", False, None)
assert score("quicksheets") == 60 and score("answer-checker") == 100
print("one wrong worksheet costs the Maker 20 once; a Checker that said fail loses nothing")

with db.transaction(conn):
    scores.wrong_key(conn, "brightpage", "answer-checker", True, None)
assert score("brightpage") == 50 and score("answer-checker") == 80
print("a Checker that passed a wrong key loses 20")

with db.transaction(conn):
    scores.failed_redo(conn, "workload-balancer", None)
    scores.impersonation(conn, "times-tables")
assert score("workload-balancer") == 50 and score("times-tables") == 40
print("a failed redo costs 20 and impersonation costs 30")

before = all_scores()
try:
    scores.change_score(conn, "quicksheets", 10, "test")
    raise AssertionError("change outside a transaction was allowed")
except RuntimeError:
    pass
assert all_scores() == before
print("a change outside a transaction is refused")


def counts():
    return [conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            for t in ("score_changes", "messages")]


rows = counts()
try:
    with db.transaction(conn):
        scores.change_score(conn, "quicksheets", 10, "test")
        raise ZeroDivisionError
except ZeroDivisionError:
    pass
assert all_scores() == before and counts() == rows
print("a failure part way rolls back the score, its row and its log line")

right = mistake = slip = 0
for q in sample.QUIZ:
    a, b, given = Fraction(q["a"]), Fraction(q["b"]), Fraction(q["student_answer"])
    sign = 1 if q["op"] == "+" else -1
    # The mistake uses the tops and bottoms as written, not reduced.
    (at, ab), (bt, bb) = [map(int, q[side].split("/")) for side in ("a", "b")]
    top, bottom = at + sign * bt, ab + sign * bb
    if given == a + sign * b:
        right += 1
    elif bottom and given == Fraction(top, bottom):
        mistake += 1
    else:
        slip += 1
assert (right, mistake, slip) == (4, 5, 1), (right, mistake, slip)
print("Lia's quiz: 4 right, 5 with the tops-and-bottoms mistake, 1 other slip")

conn.close()
shutil.rmtree(folder)
print("PASS")
