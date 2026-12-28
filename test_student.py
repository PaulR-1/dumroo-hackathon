"""Reads a made-up student from TEST_STUDENTS.md. Only attack.py and checks/ use this file:
the program itself never does, so it starts with no student in it."""
import re
from pathlib import Path

import chat

FILE = Path(__file__).with_name("TEST_STUDENTS.md")


def load(name=None):
    """What a parent would type in for this student (the first in the file if no name is given),
    in the fields that POST /parent/jobs takes."""
    parts = re.split(r"^## Student \d+: ", FILE.read_text(encoding="utf-8"), flags=re.M)[1:]
    for part in parts:
        def cell(label):
            return re.search(rf"^\| {label} \| `(.+?)` \|", part, re.M)[1]

        def block(label):
            return re.search(rf"^\*\*{label}[^\n]*\n+```text\n(.+?)\n```", part, re.M | re.S)[1]

        if name is None or cell("Nickname").lower() == name.lower():
            return {"nickname": cell("Nickname"), "grade": cell("Grade"),
                    "goal": cell("What to learn"), "mistakes": block("Mistakes"), "notes": "",
                    **chat.plain(block("Free time"), "free_minutes"),
                    **chat.plain(cell("Most work in one day"), "daily_limit")}
    raise SystemExit(f"TEST_STUDENTS.md has no student called {name}.")
