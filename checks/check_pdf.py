"""python -m checks.check_pdf: the four PDFs and their address. Makes no Claude calls."""
import json
import os
import re
import shutil
import socket
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

# Set first, so this can never touch the real data folder.
folder = tempfile.mkdtemp()
os.environ["DUMROO_DATA_DIR"] = folder

import uvicorn  # noqa: E402
from fpdf import FPDF  # noqa: E402

import app, db, pdf, reset, school, test_student  # noqa: E401, E402

# Every piece of text that pdf.py draws goes through one of these two, so write it all down.
drawn = []


def writing_down(draw):
    def wrapped(self, w=None, h=None, text="", *args, **more):
        drawn.append(text)
        return draw(self, w, h, text, *args, **more)
    return wrapped


FPDF.cell, FPDF.multi_cell = writing_down(FPDF.cell), writing_down(FPDF.multi_cell)

STUDENT = test_student.load()
NAME = STUDENT["nickname"]
SUMS = ["1111 + 2222", "9000 - 1234", "77 * 77", "3/4 + 1/8", "45 - 20% * 45"]


def make_pack(words="How many are there in all?", text="First line.\n\nSecond line."):
    questions = [{"id": n, "words": f"{words} ({n})", "sum": one} for n, one in enumerate(SUMS, 1)]
    return {"nickname": NAME, "grade": STUDENT["grade"], "goal": STUDENT["goal"],
            "daily_limit": 60, "free_minutes": {"Mon": 45, "Thu": 30},
            "lesson": {"title": "A short lesson", "pattern": "A pattern.", "text": text},
            "worksheet": {"questions": questions[::-1],  # out of order on purpose
                          "answer_key": {str(n): school.solve(one) for n, one in enumerate(SUMS, 1)}},
            "week": {"blocks": [{"day": "Mon", "item": "lesson", "minutes": 30},
                                {"day": "Thu", "item": "worksheet", "minutes": 30}]}}


def text_of(kind, pack):
    drawn.clear()
    data = pdf.make(kind, pack)
    assert data.startswith(b"%PDF"), kind
    for name in (NAME.encode(), NAME.encode("utf-16-be")):
        assert name not in data, "the nickname is in the file's information"
    return data, "\n".join(drawn)


def pages(data):
    return len(re.findall(rb"/Type /Page\b", data))


pack = make_pack()
keys = list(pack["worksheet"]["answer_key"].values())
for kind in pdf.KINDS:
    data, text = text_of(kind, pack)
    print(f"{kind}: {len(data)} bytes, {pages(data)} page(s)")

_, sheet = text_of("worksheet", pack)
assert NAME in sheet and "Date:" in sheet
for hidden in SUMS + keys:
    assert hidden not in sheet, f"the worksheet shows {hidden}"
assert [sheet.index(f"({n})") for n in range(1, 6)] == sorted(sheet.index(f"({n})") for n in range(1, 6))
_, key = text_of("answer-key", pack)
assert all(f"Sum: {one}" in key for one in SUMS) and all(f"Answer: {one}" in key for one in keys)
_, week = text_of("week-plan", pack)
for words in ("Lesson, 30 minutes", "Worksheet, 30 minutes", "45 minutes", "No work this day",
              "At most 60 minutes", "Mon", "Sun"):
    assert words in week, words
print("the worksheet holds no sum and no answer; the key and the week plan hold what they should")

long = make_pack(words=("How many mangoes? " * 30)[:500], text=("A long lesson. " * 600)[:8000])
for kind in ("lesson", "worksheet", "answer-key"):
    data, text = text_of(kind, long)
    assert pages(data) > 1 and "Page 1" in text, kind
    print(f"long {kind}: {pages(data)} pages, numbered")

odd = make_pack(words="₱5 → ⅓ 2⅓ x⁴ 😀 \x00\x07 שלום مرحبا " + "W" * 300,
                text="**not bold** <b>not html</b>\r\nTab\there \u202e\ud800 ÷×−°²₱é ñ")
odd["nickname"], odd["grade"] = "😀 שלום", "Year 9"
odd["lesson"]["title"] = "T" * 200
for kind in pdf.KINDS:
    assert pdf.make(kind, odd).startswith(b"%PDF"), kind
assert pdf.plain("₱5 → 2⅓ x⁴ 😀\x07") == "PHP 5 -> 2 1/3 x^4 ?"
assert pdf.plain("÷×−°²½é ñ") == "÷×−°²½é ñ"
print("odd characters do not crash, and are written another way")

# Over real HTTP, on another port. No worker, so nothing calls Claude.
reset.reset(folder)
conn = db.connect()
with socket.socket() as probe:
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
server = uvicorn.Server(uvicorn.Config(app.app, host="127.0.0.1", port=port, log_level="critical"))
serving = threading.Thread(target=server.run, daemon=True)
serving.start()
while not server.started:
    time.sleep(0.02)


def post(path, code=app.PARENT_CODE):
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", method="POST",
                                     headers={"X-Parent-Code": code} if code else {})
    try:
        with urllib.request.urlopen(request, timeout=20) as reply:
            return reply.status, reply.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def refused(path, why, **more):
    status, reply = post(path, **more)
    assert status == 403 and why in json.loads(reply)["refusal"], (path, status, reply)


with db.transaction(conn):
    job = conn.execute(
        "INSERT INTO jobs (family, student, goal, free_minutes, daily_limit, lesson, worksheet,"
        " week, status) VALUES ('Your family', ?, ?, ?, ?, ?, ?, ?, 'pack_review')",
        (json.dumps({"nickname": NAME, "grade": STUDENT["grade"]}), pack["goal"],
         json.dumps(pack["free_minutes"]), pack["daily_limit"], json.dumps(pack["lesson"]),
         json.dumps(pack["worksheet"]), json.dumps(pack["week"]))).lastrowid

refused(f"/parent/jobs/{job}/pdf/lesson", "no approved pack")
with db.transaction(conn):
    conn.execute("UPDATE jobs SET status = 'approved' WHERE id = ?", (job,))
for kind in pdf.KINDS:
    status, reply = post(f"/parent/jobs/{job}/pdf/{kind}")
    assert status == 200 and reply.startswith(b"%PDF"), (kind, status, reply[:100])
    refused(f"/parent/jobs/{job}/pdf/{kind}", "private link", code=None)
    refused(f"/parent/jobs/{job}/pdf/{kind}", "private link", code="wrong")
refused(f"/parent/jobs/{job}/pdf/everything", "no such PDF")
refused("/parent/jobs/9999/pdf/lesson", "no approved pack")
assert post("/parent/student/forget")[0] == 200
for kind in pdf.KINDS:
    refused(f"/parent/jobs/{job}/pdf/{kind}", "no approved pack")
print("over HTTP: approved only, with the code only, known kinds only, nothing after forgetting")

assert not list(Path(folder).rglob("*.pdf")), "a PDF was saved on disk"
server.should_exit = True
serving.join(timeout=10)
conn.close()
shutil.rmtree(folder, ignore_errors=True)
print("check_pdf: all passed")
