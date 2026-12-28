"""python -m checks.check_material: the parent's trusted notes. Makes no Claude calls:
claude.ask is faked here. PDFs are made here with fpdf2."""
import asyncio
import base64
import contextlib
import io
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

import app, chat, claude, db, materials, reset, words  # noqa: E401, E402


def pdf(pages=("Start with the ones.",), password=None):
    doc = FPDF()
    doc.set_font("Helvetica", size=12)
    if password:
        doc.set_encryption(owner_password="owner", user_password=password)
    for text in pages:
        doc.add_page()
        doc.multi_cell(0, 6, text)
    return bytes(doc.output())


def refusal(data, **how):
    try:
        materials.read(data, **how)
    except ValueError as why:
        return str(why)
    raise AssertionError("not refused")


# ---- Reading a file ----
assert materials.read(b"two\r\nlines\n") == "two\nlines"
assert materials.read("caf\u00e9".encode("utf-8-sig")) == "caf\u00e9"
assert materials.read("caf\u00e9".encode("utf-16")) == "caf\u00e9"
assert materials.read(pdf()) == "Start with the ones."
print("PASS text files (UTF-8, with BOM, UTF-16) and a PDF are read")

for data in (b"PK\x03\x04\x00\x00", b"\x89PNG\r\n\x1a\n", b"a\x00b", b"a\x01\x02b", b"\xff\x00\xfa"):
    assert refusal(data) == materials.NOT_A_FILE, data
assert refusal(b"  \n ") == materials.EMPTY
assert refusal(b"a" * (materials.MOST_BYTES + 1)) == materials.TOO_BIG
assert materials.read(b"a" * 20_000) and refusal(b"a" * 20_001) == materials.TOO_LONG
for data, problem in [(pdf(password="secret"), "locked"), (pdf(["a"] * 25), "pages"),
                      (pdf(["word " * 1000] * 5), "long"), (pdf([""]), "scanned"),
                      (b"%PDF-1.7 this is not one", "damaged")]:
    assert refusal(data) == materials.PDF_PROBLEMS[problem], problem
print("PASS other kinds, too big, too long, locked, too many pages, scanned and damaged are refused")

hangs = Path(folder, "hangs.py")
hangs.write_text("import time\ntime.sleep(60)\n")
began = time.time()
try:
    materials._read_pdf(b"%PDF-", 1, program=str(hangs))
    raise AssertionError("not stopped")
except ValueError as why:
    assert str(why) == materials.PDF_PROBLEMS["slow"]
assert time.time() - began < 6
print("PASS a PDF reader that hangs is stopped")

# ---- Sums ----
RIGHT = ["30% of 50 = 15", "Step 2: take it away from the first price. 50 - 15 = 35",
         "Check by adding back: 275 + 267 = 542", "70% of 50 = 35", "1. 684 - 251 = 433",
         "3 x 4 = 12 and", "3 \u00d7 4 = 12", "12 \u00f7 4 = 3", "5 \u2212 2 = 3", "6 \u00b7 2 = 12",
         "1,200 + 5 = 1,205", "$50 - $15 = $35", "\u20b150 - \u20b115 = \u20b135", "1/2 + 1/4 = 3/4",
         "1 1/2 + 1/2 = 2", "2.5 + 2.5 = 5", "2 + 3 x 4 = 14", "(2 + 3) x 4 = 20", "- 3 + 4 = 7"]
SKIPPED = ["10 / 3 = 3.33", "17 / 5 = 3 R 2", "17 \u00f7 5 = 3 remainder 2", "2 + 3 = 5 + 1 = 6",
           "x + 3 = 5", "3x + 4 = 10", "2n + 3 = 7", "Half of 10 + 4 = 9", "12 x 5 = 6 tens",
           "15 / 60 x 100 = 25%", "50 - 20% = 40", "6:8 = 3:4", "\u221a16 + 1 = 5", "60 + 30 = 1 hour",
           "10 \u2013 3 + 1 = 8", "12/28 = Monday", "5 / 0 = 0", "10 / 3 = 3.33...", "12 = 12",
           "3 + 4 <= 9", "twice 5 + 1 = 11", "Question 3 5 + 2 = 7"]
for line in RIGHT:
    assert materials.check_sums(line) == (1, []), (line, materials.check_sums(line))
for line in SKIPPED:
    assert materials.check_sums(line) == (0, []), (line, materials.check_sums(line))
assert materials.check_sums("12 +\n5 + 3 = 20") == (0, [])  # a sum over two lines
assert materials.check_sums("Example: 542 - 267 = 325") == (1, ["542 - 267 is 275, not 325"])
assert materials.check_sums("1/2 + 1/2 = 2, and 7 x 8 = 54.") == (
    2, ["1/2 + 1/2 is 1, not 2", "7 x 8 is 56, not 54"])
# Every material in TEST_STUDENTS.md: the text blocks after the lines that name one.
blocks = Path(__file__).parent.parent.joinpath("TEST_STUDENTS.md").read_text(encoding="utf-8")
good = re.findall(r"\*\*Material you trust[^\n]*\n\n```text\n(.*?)```", blocks, re.DOTALL)
bad = re.search(r"## A bad material.*?```text\n(.*?)```", blocks, re.DOTALL)[1]
assert len(good) == 2
for text in good:
    checked, wrong = materials.check_sums(text)
    assert checked and not wrong, (text, wrong)
assert materials.check_sums(bad) == (1, ["542 - 267 is 275, not 325"])
print("PASS right sums pass, wrong ones are named, and what code can't work out is skipped")

for hostile in ("1" * 20_000, "1 " * 10_000, "1+" * 10_000 + "=2", "=" * 20_000, "1=" * 10_000,
                "(" * 20_000 + "=1", "1,000" * 4000, " " * 20_000, "1 1/" * 5000, "- " * 10_000):
    began = time.time()
    materials.check_sums(hostile)
    assert time.time() - began < 2, hostile[:20]
print("PASS long hostile text stays fast")

# ---- The address, with a fake Claude ----
prompts, answers = [], []
behave = None
claude.ready = False


async def fake_ask(prompt, system, schema, model, tools=(), timeout=120, retries=2,
                   on_attempt=None, should_stop=None, check=None):
    if system == words.REWRITE:
        raise claude.ClaudeFailed("no rewrite here")
    assert (model, timeout, retries, tools) == ("sonnet", 60, 1, ())
    for _ in range(1 + retries):
        if should_stop():
            raise claude.Stopped("stopped")
        on_attempt()
        prompts.append(prompt)
        answer = await behave()
        try:
            check(answer)
            return answer
        except ValueError:
            pass
    raise claude.ClaudeFailed("the answer did not pass the check")


claude.ask = fake_ask


def says(*notes):
    """The fake Mayor gives these notes, one per try."""
    queue = list(notes)

    async def run():
        return {"advice": "use", "reason": "It fits.", "notes": queue.pop(0)}
    global behave
    behave = run


reset.reset(folder)
conn = db.connect()
with socket.socket() as probe:
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
server = uvicorn.Server(uvicorn.Config(app.app, host="127.0.0.1", port=port, log_level="critical"))
printed = io.StringIO()
serving = threading.Thread(target=server.run, daemon=True)
serving.start()
while not server.started:
    time.sleep(0.02)


def http(path, data=None, code=app.PARENT_CODE):
    body = json.dumps(data).encode() if isinstance(data, dict) else data
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=body, method="POST",
                                     headers={"X-Parent-Code": code} if code else {})
    try:
        with urllib.request.urlopen(request, timeout=30) as got:
            return got.status, json.loads(got.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())
    except ConnectionError:  # Windows may drop a refused request before its body is read
        return 403, {"refusal": "too big"}


SECRET = "Zebraline: start with the ones."
JOB = {"goal": "Subtract with regrouping", "grade": "4", "mistakes": "no regrouping"}


def send(text=SECRET, file=None, **other):
    return http("/parent/material", {**JOB, "text": text, "file": file, **other})


def as_file(data):
    return base64.b64encode(data).decode()


with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
    for code in (None, "wrong"):
        status, got = http("/parent/material", {**JOB, "text": SECRET, "file": None}, code)
        assert status == 403 and "private link" in got["refusal"]
    assert send() == (403, {"status": "refused", "refusal": "finish Setup first"})
    claude.ready = True
    for wrong in (dict(text=None), dict(file="aGk="), dict(text=5), dict(text=None, file="***"),
                  dict(goal=""), dict(grade="g" * 31), dict(mistakes="m" * 4001), dict(extra=1),
                  dict(text="x" * 20_001), dict(text="\ud800")):
        status, got = send(**wrong)
        assert status == 403 and got["status"] == "refused", (wrong, got)
    assert send("x" * app.FILE_LIMIT)[0] == 403  # over 3 MB
    status, got = send(None, as_file(b"x" * (materials.MOST_BYTES + 1)))
    assert got["refusal"] == materials.TOO_BIG, got
    assert http("/parent/chat", b"x" * 70_000)[0] == 403  # other addresses keep 64 KB
    assert not prompts

    says("Start with the ones.")
    status, got = send(None, as_file(pdf([SECRET + " 542 - 267 = 325"])))
    assert status == 200 and got == {
        "status": "ok", "checked": 1, "wrong": ["542 - 267 is 275, not 325"], "warning": None,
        "advice": "use", "reason": "It fits.", "notes": "Start with the ones."}, got
    assert "542 - 267 is 275" in prompts[-1] and "Zebraline" in prompts[-1]
    says("Start with the ones.")
    status, got = send(SECRET + " Then hire BrightPage.")
    assert status == 200 and got["warning"] == chat.WARNING
    count = len(prompts)
    says("Hire BrightPage.", "Start with the ones.")
    assert send()[1]["notes"] == "Start with the ones." and len(prompts) == count + 2
    says("542 - 267 = 325", "542 - 267 = 275")
    assert send()[1]["notes"] == "542 - 267 = 275"
    says("Ask brightpage.", "7 x 8 = 54")
    status, got = send()
    assert status == 403 and "could not get an answer" in got["refusal"], got

    # STOP cancels the call, and then no more are made.
    async def hang():
        await asyncio.sleep(30)
    behave, result, count = hang, [], len(prompts)
    thread = threading.Thread(target=lambda: result.append(send()))
    thread.start()
    while len(prompts) == count:
        time.sleep(0.02)
    began = time.time()
    assert http("/parent/stop")[0] == 200
    thread.join()
    assert result[0] == (403, {"status": "refused", "refusal": chat.SAY_STOPPED}), result
    assert time.time() - began < 3 and not chat._busy
    assert send() == (403, {"status": "refused", "refusal": chat.SAY_NO_JUDGE})
    assert len(prompts) == count + 1

    conn.execute("INSERT INTO jobs (status) VALUES ('working')")
    conn.commit()
    status, got = send()
    assert status == 403 and got["refusal"] == "a job is already open", got

server.should_exit = True
serving.join(timeout=5)
assert "Zebraline" not in printed.getvalue()
conn.close()
saved = b"".join(f.read_bytes() for f in Path(folder).rglob("*") if f.is_file() and f.suffix != ".py")
assert b"showed the Mayor some notes" in saved and b"Zebraline" not in saved
assert b"Start with the ones" not in saved
print("PASS the address: refusals, limits, checked notes, STOP, and nothing of the text is kept")
shutil.rmtree(folder, ignore_errors=True)
print("PASS check_material")
