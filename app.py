"""The web addresses. Only this computer can connect. Run: python app.py"""
import asyncio
import base64
import contextlib
import json
import os
import re
import secrets
import sys
from pathlib import Path

import uvicorn
from fastapi import APIRouter, Depends, FastAPI, Header, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from starlette.middleware.trustedhost import TrustedHostMiddleware

import chat
import claude
import db
import materials
import pdf
import reset
import router
import sample
import school
import scores
import search
import worker

LIMIT = 64 * 1024  # bytes
FILE_LIMIT = 3 * 1024 * 1024  # only for /parent/material: a 2 MB file in base64 fits
SAMPLE_IDS = {agent[0] for agent in sample.AGENTS}
OPEN = "('drafting', 'lesson_review', 'working', 'pack_review')"  # job statuses not finished
# The parent's secret link (comments.md D2). In memory only: never save, log or return it.
PARENT_CODE = secrets.token_urlsafe(32)
CHAT_NOTE = "The parent asked the Mayor something"  # logged instead of the words
NOTES_NOTE = "The parent showed the Mayor some notes"  # never the file or its text
PAGE = Path(__file__).with_name("page.html")
INCLUDE = re.compile(r"<!-- include ([a-z-]+(?:/[a-z-]+)?\.(?:css|js|svg)) -->")  # a file in page/
FONTS = {name: Path(__file__).with_name("fonts") / name  # the only files the page can load
         for name in ("Grandstander.ttf", "PatrickHand.ttf")}
WRONG_KEY = "Answer key failed the code check"  # the reason scores.py gives
# The student's profile, and the longest text allowed in each. notes may be empty.
TEXTS = {"nickname": 40, "grade": 30, "goal": 500, "mistakes": 4000, "notes": 4000}
PROFILE = (*TEXTS, "free_minutes", "daily_limit")
FORGOTTEN = "Deleted with the student's information."
# The page may run its own script, load our fonts and talk to us, and nothing else. It cannot be
# framed.
PAGE_HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": "default-src 'none'; script-src 'unsafe-inline';"
                               " style-src 'unsafe-inline'; connect-src 'self'; font-src 'self';"
                               " base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
}

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
# Stops a web page elsewhere from reaching us through its own domain name.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


async def read_up_to(request, limit):
    """The raw bytes, or None once they pass the limit. Stops before reading it all."""
    body = b""
    async for chunk in request.stream():
        body += chunk
        if len(body) > limit:
            return None
    return body


async def read_body(request: Request):
    return await read_up_to(request, LIMIT)


def run(work, *args):
    """A new connection for one request, always closed."""
    conn = db.connect()
    try:
        return work(conn, *args)
    finally:
        conn.close()


def answer(handler, body):
    result = run(router.refuse_too_big) if body is None else run(handler, body)
    return JSONResponse(result, status_code=403 if result["status"] == "refused" else 200)


# Plain "def" endpoints run in a thread, so waiting on SQLite never freezes the server.
@app.post("/messages")
def post_message(body=Depends(read_body)):
    return answer(router.receive, body)


@app.post("/agents")
def post_agent(body=Depends(read_body)):
    return answer(router.register, body)


def profiles(conn):
    # Columns are named one by one, so nothing extra leaks out.
    found = []
    for row in conn.execute("SELECT id, name, owner, skill, can_send, score, status"
                            " FROM agents ORDER BY rowid").fetchall():
        reviews = conn.execute("SELECT job, reviewer, text FROM reviews WHERE reviewed = ?",
                               (row["id"],)).fetchall()
        found.append({**dict(row), "can_send": json.loads(row["can_send"]),
                      "reviews": [dict(review) for review in reviews],
                      "sample": "SAMPLE DATA (made up)" if row["id"] in SAMPLE_IDS else None})
    return found


def state(conn):
    # No nonce or signature: nobody needs them, and they could help replay a message.
    log = conn.execute("SELECT id, sender, receiver, job, type, content, reason, time, status,"
                       " proven_signer, refusal FROM messages ORDER BY id DESC LIMIT 200")
    return {"stopped": router.is_stopped(conn), "job": newest_job(conn), "ready": claude.ready,
            "village": village(conn), "login": claude.login_type(), "log": [dict(row) for row in log.fetchall()]}


def newest_job(conn):
    row = conn.execute("SELECT id, student, goal, free_minutes, daily_limit, lesson, worksheet,"
                       " week, maker, checker, balancer, tried_makers, waiting_for, claude_calls, status"
                       " FROM jobs WHERE is_sample = 0 ORDER BY id DESC LIMIT 1").fetchone()
    if row is None or row["goal"] is None:  # none yet, or forgotten
        return None
    stored_as_json = ("student", "free_minutes", "lesson", "worksheet", "week", "tried_makers")
    job = {name: json.loads(row[name]) if name in stored_as_json and row[name] else row[name]
           for name in row.keys()}
    if job["student"]:  # never the mistakes or notes
        job["student"] = {name: job["student"][name] for name in ("nickname", "grade")}
    return job


def village(conn):
    """Who has moved in and who was evicted (CONCEPT.md). Only for show: no rule reads it."""
    lots = {}
    for job in conn.execute("SELECT id, maker, checker, balancer, tried_makers FROM jobs"
                            " WHERE is_sample = 0 ORDER BY id").fetchall():
        evicted = {row["agent"] for row in conn.execute(
            "SELECT agent FROM score_changes WHERE job = ? AND reason = ?", (job["id"], WRONG_KEY))}
        hired = [*json.loads(job["tried_makers"] or "[]"), job["maker"], job["checker"],
                 job["balancer"]]
        for agent in filter(None, hired):  # a later job overwrites, so a new hire moves back in
            lots[agent] = {"home": agent not in evicted, "job": job["id"]}
    return lots


def build_page():
    """page.html with the files it names from page/ put in. One page, no build step."""
    return INCLUDE.sub(lambda found: (PAGE.with_suffix("") / found[1]).read_text(encoding="utf-8"),
                       PAGE.read_text(encoding="utf-8"))


@app.get("/")
def get_page():
    return HTMLResponse(build_page(), headers=PAGE_HEADERS)


@app.get("/fonts/{name}")
def get_font(name: str):
    if name not in FONTS:
        return JSONResponse({"detail": "Not Found"}, status_code=404)
    return FileResponse(FONTS[name], media_type="font/ttf",
                        headers={"X-Content-Type-Options": "nosniff"})


@app.get("/agents")
def get_agents():
    return run(profiles)


@app.get("/state")
def get_state():
    return run(state)


@app.get("/agents/search")
def get_search(skill: str = "", can_send: str = ""):
    return run(search.find, skill, can_send)


# ---- The parent's buttons ----

def parent_only(x_parent_code: str = Header(default="")):
    if not secrets.compare_digest(x_parent_code.encode(), PARENT_CODE.encode()):
        raise router.Refused("only the parent's private link can do this")


@app.exception_handler(router.Refused)
def refused(request, why):
    return JSONResponse({"status": "refused", "refusal": str(why)}, status_code=403)


def read_fields(body, *names):
    if body is None:
        raise router.Refused("too big")
    data = router.read_json(body)
    if set(data) != set(names):
        raise router.Refused(f"send exactly these fields: {', '.join(names)}")
    return data


def setup_done():
    """Nothing that needs Claude may begin before the Setup page is finished."""
    if not claude.ready:
        raise router.Refused("finish Setup first")


def open_job_exists(conn):
    return conn.execute(f"SELECT 1 FROM jobs WHERE is_sample = 0 AND status IN {OPEN}"
                        ).fetchone() is not None


def job_is_running(conn):
    return conn.execute("SELECT 1 FROM jobs WHERE is_sample = 0 AND status IN"
                        " ('drafting', 'working')").fetchone() is not None


def start_job(conn, data):
    """data holds the 7 profile fields. They are also remembered for next time."""
    setup_done()
    for name, limit in TEXTS.items():
        value = data[name]
        if not (name == "notes" and value == ""):
            if not (router.is_text(value, limit) and value.strip()):
                raise router.Refused(f"the {name} must be text of up to {limit} characters")
    team = profiles(conn)
    for name in TEXTS:  # The Mayor hires, not the parent's texts (comments.md D9)
        if chat.steers(data[name], team):
            raise router.Refused(f"the {name} can't name a helper or say who to hire")
    goal, free, limit = data["goal"], data["free_minutes"], data["daily_limit"]
    if not (router.is_free_minutes(free) and router.is_minutes(limit)):
        raise router.Refused("free time and the daily limit must be whole minutes, from 0 to 1440")
    if not school.week_has_room(free, limit):
        raise router.Refused("the week has no room for a 30 minute lesson and a 30 minute worksheet")
    student = {name: data[name] for name in ("nickname", "grade", "mistakes", "notes")}
    with db.transaction(conn):
        if open_job_exists(conn):
            raise router.Refused("a job is already open")
        job = conn.execute("INSERT INTO jobs (family, student, goal, free_minutes, daily_limit,"
                           " status, waiting_for) VALUES ('Your family', ?, ?, ?, ?, 'drafting',"
                           " 'mayor:work')",
                           (json.dumps(student), goal, json.dumps(free), limit)).lastrowid
        saved = {**{name: data[name] for name in PROFILE}, "free_minutes": json.dumps(free)}
        conn.execute(f"INSERT OR REPLACE INTO student (id, {', '.join(PROFILE)})"
                     f" VALUES (1, {', '.join('?' * len(PROFILE))})", list(saved.values()))
        conn.execute("UPDATE network SET stopped = 0")  # a new job lifts STOP
        db.log_event(conn, job, "parent", "mayor", {"goal": goal}, "The parent started a job")
    return {"status": "started", "job": job}


def get_student(conn):
    row = conn.execute(f"SELECT {', '.join(PROFILE)} FROM student").fetchone()
    student = dict(row) if row else None
    if student:
        student["free_minutes"] = json.loads(student["free_minutes"])
    return {"status": "ok", "student": student}


def forget_student(conn):
    """Delete everything typed about the student. Scores, evictions, used numbers, sample jobs
    and who worked on each job stay."""
    with db.transaction(conn):
        if open_job_exists(conn):
            raise router.Refused("stop or finish the open job first")
        conn.execute("DELETE FROM student")
        for row in conn.execute("SELECT id FROM jobs WHERE is_sample = 0").fetchall():
            job = row["id"]
            conn.execute("UPDATE jobs SET student = NULL, goal = NULL, free_minutes = NULL,"
                         " daily_limit = NULL, lesson = NULL, worksheet = NULL, week = NULL"
                         " WHERE id = ?", (job,))
            # A message dropped by code carries code's own sentence, which may name the student.
            conn.execute("UPDATE messages SET refusal = ? WHERE job = ? AND status = 'refused'"
                         " AND refusal IN (SELECT reason FROM messages WHERE job = ?"
                         " AND sender = 'code' AND status = 'event')", (FORGOTTEN, job, job))
            # Score events hold no student text and stay whole.
            conn.execute("UPDATE messages SET content = NULL, reason = ?, signature = NULL"
                         " WHERE job = ? AND NOT (status = 'event' AND sender IS 'network')",
                         (FORGOTTEN, job))
            conn.execute("UPDATE reviews SET text = NULL WHERE job = ?", (job,))
        db.log_event(conn, None, "parent", "network", {},
                     "The parent deleted the student's information")
    worker.team.clear()  # after the save
    chat.cancel_current()
    return {"status": "forgotten"}


def stop_all(conn):
    with db.transaction(conn):
        conn.execute("UPDATE network SET stopped = 1")
        for job in conn.execute(f"SELECT id FROM jobs WHERE is_sample = 0 AND status IN {OPEN}"
                                ).fetchall():
            worker.end_job(conn, job["id"], "stopped", "The parent pressed STOP")
        db.log_event(conn, None, "parent", "network", {}, "The parent pressed STOP")
    worker.cancel_current()  # after the save, so a late result already finds STOP
    chat.cancel_current()
    return {"status": "stopped"}


def save_lesson(conn, job_id, data):
    if data["approve"] is True:  # approving starts the helpers; editing does not
        setup_done()
    if not router.is_text(data["text"], 8000) or type(data["approve"]) is not bool:
        raise router.Refused("text must be up to 8000 characters and approve true or false")
    with db.transaction(conn):
        job = conn.execute("SELECT lesson, status FROM jobs WHERE id = ? AND is_sample = 0",
                           (job_id,)).fetchone() if router.is_int(job_id, 1, 2**31) else None
        if job is None or job["status"] != "lesson_review":
            raise router.Refused("this job has no lesson waiting for you")
        lesson = {**json.loads(job["lesson"] or "{}"), "text": data["text"]}
        conn.execute("UPDATE jobs SET lesson = ? WHERE id = ?", (json.dumps(lesson), job_id))
        if data["approve"]:
            conn.execute("UPDATE jobs SET status = 'working', waiting_for = 'mayor:task'"
                         " WHERE id = ?", (job_id,))
        did = "approved" if data["approve"] else "edited"
        db.log_event(conn, job_id, "parent", "mayor", {"text": data["text"]},
                     f"The parent {did} the lesson")
    return {"status": did}


def checker_earned(conn, job):
    """False if the Checker ever answered differently from a key that code says is right."""
    def delivered(kind, sender=None):  # refused messages never count
        rows = conn.execute("SELECT content FROM messages WHERE job = ? AND type = ? AND"
                            " sender = IFNULL(?, sender) AND status = 'done' ORDER BY id",
                            (job["id"], kind, sender))
        return [json.loads(row["content"]) for row in rows.fetchall()]

    # Each delivered worksheet gets exactly one verdict, so they pair in order.
    sheets = [work for work in delivered("work") if work["kind"] == "worksheet"]
    for sheet, verdict in zip(sheets, delivered("verdict", job["checker"])):
        wrong = school.wrong_answers(sheet["questions"], sheet["answer_key"])
        if set(school.different_answers(sheet["answer_key"], verdict["answers"])) - set(wrong):
            return False
    return True


def decide_pack(conn, job_id, data):
    if type(data["approve"]) is not bool:
        raise router.Refused("approve must be true or false")
    # One transaction: a second decision waits, then finds the job already decided.
    with db.transaction(conn):
        job = conn.execute("SELECT * FROM jobs WHERE id = ? AND is_sample = 0",
                           (job_id,)).fetchone() if router.is_int(job_id, 1, 2**31) else None
        if job is None or job["status"] != "pack_review":
            raise router.Refused("this job has no pack waiting for you")
        status = "approved" if data["approve"] else "rejected"
        conn.execute("UPDATE jobs SET status = ?, waiting_for = NULL WHERE id = ?",
                     (status, job_id))
        db.log_event(conn, job_id, "parent", "mayor", data, f"The parent {status} the pack")
        if data["approve"]:
            checker = job["checker"]
            if not checker_earned(conn, job):
                db.log_event(conn, job_id, "code", checker, {}, "The Answer Checker earned no"
                             " points, because it called a right answer wrong.")
                checker = None
            scores.passed_and_approved(conn, job["maker"], checker, job["balancer"], job_id)
    return {"status": status}


def approved_pack(conn, job_id):
    """What goes into the PDFs. Only a pack the parent approved, and has not forgotten, has any."""
    job = conn.execute("SELECT * FROM jobs WHERE id = ? AND is_sample = 0 AND status = 'approved'"
                       " AND goal IS NOT NULL",
                       (job_id,)).fetchone() if router.is_int(job_id, 1, 2**31) else None
    if job is None:
        raise router.Refused("there is no approved pack to download")
    student = json.loads(job["student"])
    return {"nickname": student["nickname"], "grade": student["grade"], "goal": job["goal"],
            "daily_limit": job["daily_limit"],
            **{name: json.loads(job[name]) for name in ("lesson", "worksheet", "week", "free_minutes")}}


def chat_facts(conn):
    """All the chat may know: no login type, keys, signatures or message content."""
    log = conn.execute("SELECT sender, receiver, job, type, reason, time, status, refusal"
                       " FROM messages WHERE reason IS NOT ? ORDER BY id DESC LIMIT 30", (CHAT_NOTE,))
    return {"stopped": router.is_stopped(conn), "job": newest_job(conn),
            "agents": profiles(conn), "log": [dict(row) for row in log.fetchall()]}


def note_chat(conn, job_id):  # that the parent asked, never the words
    with db.transaction(conn):
        db.log_event(conn, job_id, "parent", "mayor", {}, CHAT_NOTE)


def note_notes(conn, job_id):
    with db.transaction(conn):
        db.log_event(conn, job_id, "parent", "mayor", {}, NOTES_NOTE)


def notes_text(data):
    """The text the parent pasted, or the text in the file they chose. Nothing is saved."""
    text, file = data["text"], data["file"]
    if (text is None) == (file is None) or not isinstance(file if text is None else text, str):
        raise router.Refused("send either text or a file")
    try:
        if file is None:
            if not router.is_storable(text):
                raise ValueError(materials.NOT_A_FILE)
            return materials.read(text.encode())
        return materials.read(base64.b64decode(file, validate=True))
    except ValueError as why:
        raise router.Refused(str(why)) from None


# Every address under /parent gets the code check from here.
parent = APIRouter(prefix="/parent", dependencies=[Depends(parent_only)])


@parent.post("/setup")
def post_setup():
    return {"status": "ok", **claude.find_account(), "ready": claude.ready}


@parent.post("/setup/use")
async def post_setup_use():
    reason = await claude.try_account()
    return {"status": "failed", "reason": reason} if reason else {"status": "ready"}


@parent.post("/setup/key")
async def post_setup_key(body=Depends(read_body)):
    """An API key pasted on the Setup page. It is only handed to claude.py: never saved, logged
    or sent back."""
    key = read_fields(body, "key")["key"]
    if claude.ready:
        raise router.Refused("Setup is already finished")
    if await asyncio.to_thread(run, job_is_running):
        raise router.Refused("a job is running")
    problem = claude.key_problem(key)
    reason = problem or await claude.try_account(key)
    return {"status": "failed", "reason": reason} if reason else {"status": "ready"}


@parent.post("/jobs")
def post_job(body=Depends(read_body)):
    return run(start_job, read_fields(body, *PROFILE))


@parent.post("/student")
def post_student():
    return run(get_student)


@parent.post("/student/forget")
def post_forget():
    return run(forget_student)


@parent.post("/stop")
def post_stop():
    return run(stop_all)


@parent.post("/jobs/{job_id}/lesson")
def post_lesson(job_id: int, body=Depends(read_body)):
    return run(save_lesson, job_id, read_fields(body, "text", "approve"))


@parent.post("/jobs/{job_id}/decision")
def post_decision(job_id: int, body=Depends(read_body)):
    return run(decide_pack, job_id, read_fields(body, "approve"))


@parent.post("/jobs/{job_id}/pdf/{kind}")
def post_pdf(job_id: int, kind: str):
    if kind not in pdf.KINDS:
        raise router.Refused("there is no such PDF")
    return Response(pdf.make(kind, run(approved_pack, job_id)), media_type="application/pdf",
                    headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
                             "Content-Disposition": f'attachment; filename="{kind}.pdf"'})


@parent.post("/material")
async def post_material(request: Request):
    setup_done()
    data = read_fields(await read_up_to(request, FILE_LIMIT),
                       "goal", "grade", "mistakes", "text", "file")
    for name in ("goal", "grade", "mistakes"):
        if not (router.is_text(data[name], TEXTS[name]) and data[name].strip()):
            raise router.Refused(f"the {name} must be text of up to {TEXTS[name]} characters")
    if await asyncio.to_thread(run, open_job_exists):
        raise router.Refused("a job is already open")
    text = await asyncio.to_thread(notes_text, data)  # in a thread: a PDF can take seconds
    return await chat.material(data["goal"], data["grade"], data["mistakes"], text,
                               lambda: asyncio.to_thread(run, chat_facts),
                               lambda job: asyncio.to_thread(run, note_notes, job))


# On the server's loop, so STOP can cancel it. The database work runs in threads.
@parent.post("/chat")
async def post_chat(body=Depends(read_body)):
    setup_done()
    data = read_fields(body, "text", "asking")
    return await chat.answer(data["text"], data["asking"],
                             lambda: asyncio.to_thread(run, chat_facts),
                             lambda job: asyncio.to_thread(run, note_chat, job))


app.include_router(parent)


# ---- Start ----

def prepare_data():
    """On the first start, make the database and keys. An old database is never touched."""
    conn = db.connect()
    try:
        # No table at all: a first start, or one that was cut off before anything was saved.
        empty = conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table'").fetchone() is None
        old = not empty and "student" not in [
            row["name"] for row in conn.execute("PRAGMA table_info(jobs)")]
    finally:
        conn.close()
    if old:
        sys.exit("Your database is from the old version: run python reset.py once.")
    if empty:
        reset.reset(db.data_dir())
        print("First start: made the program's database and keys.", flush=True)


async def main():
    port = int(os.environ.get("DUMROO_PORT", "8000"))
    address = f"http://127.0.0.1:{port}"
    # No line for each request, so the private link stays in view; errors are still printed.
    # A chat call still running can't hold up Ctrl+C.
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, access_log=False,
                                           timeout_graceful_shutdown=3))
    if not claude.ready:
        claude.look_early()  # so the Setup page rarely has to wait
    print(f"Parent link (keep it private): {address}/#code={PARENT_CODE}", flush=True)
    serving = asyncio.create_task(server.serve())
    while not server.started and not serving.done():
        await asyncio.sleep(0.05)
    # Only once the port is ours, so a second copy can't touch the first one's job.
    agent_loop = asyncio.create_task(worker.run(address))
    try:
        await serving
    finally:
        agent_loop.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await agent_loop


if __name__ == "__main__":
    prepare_data()
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(main())
