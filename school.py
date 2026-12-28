"""The school sums, done by code: fraction answers and the week's limits. No database."""
from fractions import Fraction

LESSON_MINUTES = 30
WORKSHEET_MINUTES = 30


def solve(a, op, b):
    """solve("1/2", "+", "1/3") is "5/6". Exact: no decimals anywhere."""
    if op not in ("+", "-"):
        raise ValueError("only + and -")
    return str(Fraction(a) + Fraction(b) if op == "+" else Fraction(a) - Fraction(b))


def wrong_answers(questions, answer_key):
    """The ids whose answer in the key is wrong. 2/4 counts as 1/2."""
    return sorted(q["id"] for q in questions
                  if Fraction(answer_key[str(q["id"])]) != Fraction(solve(q["a"], q["op"], q["b"])))


def week_problems(blocks, lesson_minutes, worksheet_minutes, free_minutes, daily_limit):
    """Plain sentences saying what is wrong with a week plan. [] means it is fine."""
    problems = []
    for item, needed in (("lesson", lesson_minutes), ("worksheet", worksheet_minutes)):
        placed = sum(b["minutes"] for b in blocks if b["item"] == item)
        if placed != needed:
            problems.append(f"The {item} needs {needed} minutes, but the plan has {placed} minutes")
    for day in dict.fromkeys(b["day"] for b in blocks):  # each day once, in the plan's order
        used = sum(b["minutes"] for b in blocks if b["day"] == day)
        most = min(free_minutes.get(day, 0), daily_limit)
        if used > most:
            problems.append(f"{day} has {used} minutes, but the most is {most} minutes")
    return problems


def week_has_room(free_minutes, daily_limit):
    """Can the lesson and worksheet fit at all? Both may be split across days."""
    room = sum(min(minutes, daily_limit) for minutes in free_minutes.values())
    return room >= LESSON_MINUTES + WORKSHEET_MINUTES
