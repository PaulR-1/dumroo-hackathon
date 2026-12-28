"""The only file that changes a score. The trust rules are in PRD.md."""
import db

START = 50
REWARD = 10
PENALTY = 20
IMPERSONATION = 30


def change_score(conn, agent, amount, reason, job=None):
    if not conn.in_transaction:
        raise RuntimeError("change_score must be inside a transaction")
    if agent == "principal":
        return  # its owner is also the one approving the work
    row = conn.execute("SELECT score FROM agents WHERE id = ?", (agent,)).fetchone()
    if row is None:
        raise ValueError(f"no such agent: {agent}")
    before = row["score"]
    after = max(0, min(100, before + amount))
    conn.execute("UPDATE agents SET score = ? WHERE id = ?", (after, agent))
    conn.execute(
        'INSERT INTO score_changes (agent, job, "before", "after", reason, time)'
        " VALUES (?, ?, ?, ?, ?, ?)",
        (agent, job, before, after, reason, db.utc_now()),
    )
    db.log_event(conn, job, "network", agent, {"before": before, "after": after}, reason)


def passed_and_approved(conn, maker, checker, balancer, job):
    for agent in (maker, checker, balancer):
        if agent:  # some jobs hire no balancer
            change_score(conn, agent, REWARD, "Work passed and the parent approved", job)


def wrong_key(conn, maker, checker, checker_passed, job):
    # Once per failed worksheet, however many answers are wrong.
    change_score(conn, maker, -PENALTY, "Answer key failed the code check", job)
    if checker_passed:
        change_score(conn, checker, -PENALTY, "Passed a wrong answer key", job)


def failed_redo(conn, balancer, job):
    change_score(conn, balancer, -PENALTY, "Week plan failed again after the redo", job)


def impersonation(conn, attacker, job=None):
    change_score(conn, attacker, -IMPERSONATION, "Impersonated another agent", job)
