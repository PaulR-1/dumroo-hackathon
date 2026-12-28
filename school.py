"""The school sums, done by code: exact answers and the week's limits. No database, no AI."""
import re
from fractions import Fraction

LESSON_MINUTES = 30
WORKSHEET_MINUTES = 30

# Limits, so that no sum an agent writes can slow the program down.
LONGEST_SUM = 200   # characters
DEEPEST = 10        # brackets or minus signs inside each other
BIGGEST_POWER = 6
BIGGEST = 10 ** 30  # for the top and the bottom of every number on the way
NUMBER = r"[0-9]{1,12}(?:\.[0-9]{1,6})?"
UNSURE = "?"  # the Answer Checker's answer to a question it can't solve


# ---- A sum, for example "45 - 20% * 45" ----

def calculate(sum_text):
    """The exact value of a sum. ValueError if it is not written in the strict form:
    numbers, + - * / ^ ( ), % (divided by 100) and : (a ratio, the same as dividing)."""
    if not isinstance(sum_text, str) or not 0 < len(sum_text) <= LONGEST_SUM:
        raise ValueError(f"a sum has 1 to {LONGEST_SUM} characters")
    parts = re.findall(rf"{NUMBER}|[-+*/:^%()]|\S", sum_text, re.ASCII)
    if not re.search(r"[0-9)%]\s*[-+*/:^%]", sum_text):
        raise ValueError("a sum needs something to work out")
    value, rest = _add(parts, 0)
    if rest:
        raise ValueError(f'"{rest[0][:10]}" is not expected there')
    return value


# Each step takes the parts that are left and gives back (its value, the parts still left).
def _add(parts, depth):
    value, parts = _multiply(parts, depth)
    while parts and parts[0] in "+-":
        sign, (right, parts) = parts[0], _multiply(parts[1:], depth)
        value = _safe(value + right if sign == "+" else value - right)
    return value, parts


def _multiply(parts, depth):
    value, parts = _power(parts, depth)
    while parts and parts[0] in "*/:":
        sign, (right, parts) = parts[0], _power(parts[1:], depth)
        if sign != "*" and right == 0:
            raise ValueError("a sum can't divide by 0")
        value = _safe(value * right if sign == "*" else value / right)
    return value, parts


def _power(parts, depth):
    if depth > DEEPEST:
        raise ValueError("too many brackets")
    if parts and parts[0] == "-":  # as in school, -2^2 is -4
        value, parts = _power(parts[1:], depth + 1)
        return -value, parts
    value, parts = _number(parts, depth)
    if parts and parts[0] == "^":
        power = parts[1] if len(parts) > 1 else ""
        if not re.fullmatch("[0-9]", power) or int(power) > BIGGEST_POWER:
            raise ValueError(f"a power must be a whole number from 0 to {BIGGEST_POWER}")
        value, parts = _safe(value ** int(power)), parts[2:]
    return value, parts


def _number(parts, depth):
    if parts and parts[0] == "(":
        value, parts = _add(parts[1:], depth + 1)
        if not parts or parts[0] != ")":
            raise ValueError("a bracket is not closed")
    elif parts and re.fullmatch(NUMBER, parts[0], re.ASCII):
        value = Fraction(parts[0])
    else:
        raise ValueError("a number is missing")
    parts = parts[1:]
    if parts and parts[0] == "%":
        value, parts = _safe(value / 100), parts[1:]
    return value, parts


def _safe(value):
    if max(abs(value.numerator), value.denominator) > BIGGEST:
        raise ValueError("the numbers are too big")
    return value


def solve(sum_text):
    """The answer as text: "33.75" if the sum uses decimals or percents, otherwise "135/4"."""
    value = calculate(sum_text)
    if re.search("[.%]", sum_text):
        for places in range(1, 13):
            if (value * 10 ** places).denominator == 1:
                return f"{value:.{places}f}" if value.denominator != 1 else str(value)
    return str(value)


# ---- An answer: "36", "-2.5", "3/4", "1 1/2" or the ratio "3:4" ----

def read_answer(text):
    """The exact value of an answer, so 2/4, 0.5 and 1:2 all equal 1/2. No units, no % sign."""
    if isinstance(text, str) and len(text) <= 40:
        if re.fullmatch(rf"-?{NUMBER}", text, re.ASCII):
            return Fraction(text)
        found = re.fullmatch(r"(-?)(?:([0-9]{1,12}) )?([0-9]{1,12})[/:]([0-9]{1,12})", text, re.ASCII)
        if found and int(found[4]) and not (":" in text and (found[1] or found[2])):
            value = int(found[2] or 0) + Fraction(int(found[3]), int(found[4]))
            return -value if found[1] else value
    raise ValueError("write an answer like 36, 2.5, 3/4, 1 1/2 or 3:4")


def is_sum(text):
    return _works(calculate, text)


def is_answer(text):
    return _works(read_answer, text)


def _works(read, text):
    try:
        read(text)
        return True
    except ValueError:
        return False


def wrong_answers(questions, answer_key):
    """The ids whose answer in the key is not what the sum gives."""
    return sorted(q["id"] for q in questions
                  if read_answer(answer_key[str(q["id"])]) != calculate(q["sum"]))


def different_answers(answer_key, answers):
    """The ids where the Answer Checker's own answer is not the key's. "?" always differs."""
    return sorted(int(n) for n, key in answer_key.items()
                  if answers[n] == UNSURE or read_answer(answers[n]) != read_answer(key))


# ---- The week ----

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
