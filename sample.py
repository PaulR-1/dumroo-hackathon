"""Made-up sample data. No real family, student or agent owner is in here."""
import json

import scores

MAKER = ["accept", "work", "review"]
CHECKER = ["accept", "verdict", "review"]

# id, name, owner, skill, status, can_send
AGENTS = [
    ("principal", "Principal", "The Santos family", "plan-fractions", "runs",
     ["task", "redo", "work", "review"]),
    ("quicksheets", "QuickSheets", "QuickSheets Studio", "make-fraction-worksheet", "runs", MAKER),
    ("brightpage", "BrightPage Worksheet Maker", "BrightPage, a small publisher",
     "make-fraction-worksheet", "runs", MAKER),
    ("answer-checker", "Answer Checker", "Kapit Tutoring Co-op", "check-fractions", "runs", CHECKER),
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

STUDENT = "Lia is a made-up student in the made-up Santos family."

QUIZ = [
    {"id": 1, "a": "1/2", "op": "+", "b": "1/3", "student_answer": "2/5"},
    {"id": 2, "a": "1/5", "op": "+", "b": "2/5", "student_answer": "3/5"},
    {"id": 3, "a": "3/4", "op": "-", "b": "1/2", "student_answer": "2/2"},
    {"id": 4, "a": "5/7", "op": "-", "b": "2/7", "student_answer": "3/7"},
    {"id": 5, "a": "2/3", "op": "+", "b": "1/4", "student_answer": "3/7"},
    {"id": 6, "a": "4/9", "op": "+", "b": "1/9", "student_answer": "5/9"},
    {"id": 7, "a": "5/6", "op": "-", "b": "1/4", "student_answer": "4/2"},
    {"id": 8, "a": "7/8", "op": "-", "b": "3/8", "student_answer": "4/8"},
    {"id": 9, "a": "1/4", "op": "+", "b": "2/5", "student_answer": "3/9"},
    {"id": 10, "a": "3/10", "op": "+", "b": "4/10", "student_answer": "8/10"},
]

FREE_MINUTES = {"Mon": 60, "Tue": 30, "Wed": 0, "Thu": 90, "Fri": 40, "Sat": 20, "Sun": 75}
DAILY_LIMIT = 45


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
