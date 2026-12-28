"""Made-up sample data. No real family, student or agent owner is in here."""
import json

import scores

MAKER = ["accept", "work", "review"]
CHECKER = ["accept", "verdict", "review"]

# id, name, owner, skill, status, can_send
AGENTS = [
    ("mayor", "Mayor", "The Santos family", "plan-math", "runs",
     ["task", "redo", "work", "review"]),
    ("quicksheets", "QuickSheets", "QuickSheets Studio", "make-math-worksheet", "runs", MAKER),
    ("brightpage", "BrightPage Worksheet Maker", "BrightPage, a small publisher",
     "make-math-worksheet", "runs", MAKER),
    ("answer-checker", "Answer Checker", "Kapit Tutoring Co-op", "check-math", "runs", CHECKER),
    ("workload-balancer", "Workload Balancer", "Steady Week", "balance-week", "runs", MAKER),
    ("times-tables", "Times Tables Worksheet Maker", "Maple Learning",
     "make-multiplication-worksheet", "profile only", MAKER),
    ("decimals", "Decimals Worksheet Maker", "Point Five Press",
     "make-decimal-worksheet", "profile only", MAKER),
    ("number-checker", "Number Checker", "Northside Math Club",
     "check-decimals-multiplication", "profile only", CHECKER),
]

QS, BP, AC, WB = "quicksheets", "brightpage", "answer-checker", "workload-balancer"
TT, DEC, NC = "times-tables", "decimals", "number-checker"

# family, goal, maker, checker, balancer, passed. In the PRD's order.
PAST_JOBS = [
    ("Reyes", "Add fractions with like bottoms", QS, AC, WB, True),
    ("Reyes", "Practise the 6 and 7 times tables", TT, NC, None, True),
    ("Okafor", "Subtract fractions", QS, AC, None, True),
    ("Okafor", "Add fractions with unlike bottoms", BP, AC, WB, True),
    ("Lindqvist", "Find equal fractions", QS, AC, None, True),
    ("Lindqvist", "Add and subtract eighths", BP, AC, None, True),
    ("Tan", "Practise the 8 times table", TT, NC, None, True),
    ("Tan", "Add decimals", DEC, NC, None, True),
    ("Tan", "Subtract decimals", DEC, NC, None, False),  # wrong answer key, checker said fail
]

def load(conn, public_keys):
    """Call inside a transaction, on empty tables. public_keys is {agent id: text}."""
    for agent_id, name, owner, skill, status, can_send in AGENTS:
        conn.execute(
            "INSERT INTO agents (id, name, owner, skill, can_send, public_key, score, status)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (agent_id, name, owner, skill, json.dumps(can_send), public_keys[agent_id],
             scores.START, status),
        )
    for family, goal, maker, checker, balancer, passed in PAST_JOBS:
        job = conn.execute(
            "INSERT INTO jobs (family, is_sample, goal, maker, checker, balancer, status)"
            " VALUES (?, 1, ?, ?, ?, ?, ?)",
            (family, goal, maker, checker, balancer, "approved" if passed else "failed"),
        ).lastrowid
        if passed:
            scores.passed_and_approved(conn, maker, checker, balancer, job)
        else:
            scores.wrong_key(conn, maker, checker, False, job)
