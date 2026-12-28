"""The parent's trusted notes: code reads the file and checks its sums. No database, no AI.
Run as a program (only by read) it takes one PDF from stdin and prints its text as JSON."""
import io
import json
import os
import re
import subprocess
import sys
from fractions import Fraction

import school

MOST_BYTES, MOST_PAGES, MOST_LETTERS = 2 * 1024 * 1024, 20, 20_000
PDF_SECONDS = 10  # then the PDF reader is stopped

NOT_A_FILE = "Please choose a PDF or a text file."
TOO_BIG = "That file is over 2 MB. Please choose a smaller one."
TOO_LONG = "That is over 20,000 characters. Please choose a shorter one."
EMPTY = "There is no text in it."
# What the PDF reader can report.
PDF_PROBLEMS = {
    "locked": "That PDF is locked with a password. Please choose one without a password.",
    "pages": "That PDF has more than 20 pages. Please choose a shorter one.",
    "long": TOO_LONG,
    "scanned": "That PDF has no text I can read. It may be a scan or a photo.",
    "damaged": "That PDF is damaged, so I could not read it.",
    "slow": "That PDF took too long to read. Please choose another one.",
}


def read(data, seconds=PDF_SECONDS):
    """The text in a file's bytes. The type goes by what is inside, not by the name.
    ValueError holds a plain sentence for the parent."""
    if len(data) > MOST_BYTES:
        raise ValueError(TOO_BIG)
    if data.startswith(b"%PDF-"):
        return _read_pdf(data, seconds)
    two_bytes = data.startswith((b"\xff\xfe", b"\xfe\xff"))  # the mark of UTF-16
    try:
        text = data.decode("utf-16" if two_bytes else "utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError(NOT_A_FILE) from None
    text = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    controls = sum(c < " " and c not in "\t\n\f" for c in text)
    if "\x00" in text or controls > len(text) // 100:
        raise ValueError(NOT_A_FILE)
    if not text:
        raise ValueError(EMPTY)
    if len(text) > MOST_LETTERS:
        raise ValueError(TOO_LONG)
    return text


def _read_pdf(data, seconds, program=__file__):
    """A hostile PDF can loop or eat memory, so another process reads it and can be stopped."""
    # It needs none of our secrets.
    env = {name: value for name, value in os.environ.items() if name != "ANTHROPIC_API_KEY"}
    try:
        done = subprocess.run([sys.executable, program], input=data, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, timeout=seconds, env=env,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        got = json.loads(done.stdout)
    except subprocess.TimeoutExpired:
        raise ValueError(PDF_PROBLEMS["slow"]) from None
    except ValueError:  # it died without an answer
        raise ValueError(PDF_PROBLEMS["damaged"]) from None
    if "problem" in got:
        raise ValueError(PDF_PROBLEMS[got["problem"]])
    return got["text"]


def _pdf_text(data):
    """Runs in the other process."""
    from pypdf import PdfReader
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            try:
                opened = reader.decrypt("")  # some PDFs only limit printing
            except Exception:
                opened = 0
            if not opened:
                return {"problem": "locked"}
        if len(reader.pages) > MOST_PAGES:
            return {"problem": "pages"}
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
            if len(text.strip()) > MOST_LETTERS:
                return {"problem": "long"}
    except Exception:
        return {"problem": "damaged"}
    text = text.replace("\x00", "").strip()
    return {"text": text} if re.search(r"[^\W_]", text) else {"problem": "scanned"}


# ---- Sums written as "a op b = c" ----

# One pass over a line. (?<![0-9.,]) means a number is only read from its start.
TOKEN = re.compile(
    r"(?<![0-9.,])(?:(?P<mixed>[0-9]+ [0-9]+/[0-9]+)|(?P<fraction>[0-9]+/[0-9]+)"
    r"|(?P<number>[0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?))"
    r"|(?P<op>[-+*/^%\u00d7\u00f7\u2212\u00b7]|(?<![a-z])x(?![a-z])|(?<![a-z])of(?![a-z]))"
    r"|(?P<bracket>[()])|(?P<money>[$\u20b1])|(?P<equals>=)|(?P<word>[^\W\d_]+)|(?P<other>\S)",
    re.IGNORECASE)
PART = ("mixed", "fraction", "number", "op", "bracket", "money")  # what a sum is made of
SIGNS = {"\u00d7": "*", "\u00f7": "/", "\u2212": "-", "\u00b7": "*", "x": "*", "of": "*"}
BEFORE = set(".,;:!?\"'\u201c\u201d")  # punctuation a sum may follow
AFTER = set(".,;:!?\"'\u201c\u201d")
# A wrong answer is only reported before these words: "12 x 5 = 6 tens" is not wrong.
PLAIN_WORDS = {"and", "so", "but", "then", "or", "because", "peso", "pesos", "dollars"}
CHANGERS = {"half", "double", "twice", "triple", "third", "quarter"}


def check_sums(text):
    """(how many sums code checked, sentences for the wrong ones). What it can't work out
    for sure is skipped, never called wrong."""
    checked, wrong, unfinished = 0, [], False
    for line in text.split("\n"):
        # A long sum may go on to the next line, so what starts that line is only half of it.
        carried, unfinished = unfinished, bool(re.search(r"[-+*/\u00d7\u00f7\u2212(=]\s*$", line))
        line = re.sub(r"^\s*(?:[0-9]{1,3}[.)]|[-*\u2022])\s+", "", line)  # a list number or bullet
        tokens = list(TOKEN.finditer(line))
        for at, token in enumerate(tokens):
            if token.lastgroup != "equals":
                continue
            start = at
            while start and tokens[start - 1].lastgroup in PART:
                start -= 1
            end = at + 1
            while end < len(tokens) and tokens[end].lastgroup in PART:
                end += 1
            left, right = tokens[start:at], tokens[at + 1:end]
            before = tokens[start - 1] if start else None
            after = tokens[end] if end < len(tokens) else None
            if carried and not before:
                continue
            found = _judge(line, left, right, before, after)
            if found is None:
                continue
            checked += 1
            if found:
                wrong.append(found)
    return checked, wrong[:20]


def _judge(line, left, right, before, after):
    """"" if the sum is right, a sentence if it is wrong, None if code is not sure."""
    if not left or not right or left[0].lastgroup == "op" and not (
            left[0][0] == "-" and before is None):
        return None
    if not any(t.lastgroup in ("op", "fraction", "mixed") for t in left):
        return None  # nothing to work out
    if before and before.lastgroup not in ("word",) and before[0] not in BEFORE:
        return None  # a chain, or a sign code does not know
    if before and before[0] == ":" and re.search(r"[0-9]:$", line[:before.end()]) \
            and before.end() == left[0].start():
        return None  # a ratio
    if after and (after.lastgroup == "equals" or after.lastgroup != "word" and after[0] not in AFTER):
        return None
    rest = line[right[-1].end():]
    if rest.startswith(("..", "\u2026")) or re.match(r":[0-9]", rest):
        return None
    signs = [SIGNS.get(t[0].lower(), t[0]) for t in left]
    if "%" in signs and ("+" in signs or "-" in signs):
        return None  # "50 - 20%" is meant in more than one way
    try:
        value, answer = _value(left), _value(right)
    except ValueError:
        return None
    if value == answer:
        return ""
    written = line[right[0].start():right[-1].end()]
    places = re.search(r"\.([0-9]+)", written)
    if places and abs(value - answer) * 10 ** len(places[1]) <= Fraction(1, 2):
        return None  # rounded
    if "%" in written and "%" not in signs and value == answer * 100:
        return None  # "15 / 60 x 100 = 25%"
    if after and after.lastgroup == "word" and after[0].lower() not in PLAIN_WORDS:
        return None  # a unit, a remainder or something else code can't read
    if before and before[0].lower() in CHANGERS:
        return None
    sum_written = line[left[0].start():left[-1].end()]
    return f"{sum_written} is {_show(value, line)}, not {written}"


def _value(tokens):
    parts = []
    for token in tokens:
        kind, found = token.lastgroup, token[0]
        if kind == "mixed":
            parts.append("({}+({}))".format(*found.split()))
        elif kind == "fraction":
            parts.append(f"({found})")
        elif kind == "number":
            parts.append(found.replace(",", ""))
        elif kind != "money":
            parts.append(SIGNS.get(found.lower(), found))
    return school.calculate(f"({' '.join(parts)})*1")


def _show(value, line):
    if value.denominator != 1 and re.search(r"[0-9]\.[0-9]|%", line):
        for places in range(1, 7):
            if (value * 10 ** places).denominator == 1:
                return f"{float(value):.{places}f}"
    return str(value)


if __name__ == "__main__":
    print(json.dumps(_pdf_text(sys.stdin.buffer.read())))
