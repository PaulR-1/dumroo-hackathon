"""The attacks from PRD.md, against a throwaway copy of the network that this script starts.

python attack.py impersonation   Copycat claims to be BrightPage (no Claude calls)
python attack.py reviews         5 new accounts praise an attacker (no Claude calls)
python attack.py badwork         QuickSheets sends a wrong answer key (real Claude calls)
python attack.py demo            badwork, then who gets hired next (real Claude calls)

badwork and demo need a student. They use the first one in TEST_STUDENTS.md, or the one you
name: python attack.py demo NICKNAME

Exit code 0: same as the PRD. 1: different from the PRD. 2: not finished."""
import asyncio
import json
import logging
import os
import shutil
import signal
import socket
import sys
import tempfile
import textwrap
import threading
import time
import urllib.error
import urllib.request
from contextlib import contextmanager, suppress

import uvicorn.config

import agents
import app
import claude
import db
import reset
import school
import signing
import test_student

QS, BP, AC, WB = "quicksheets", "brightpage", "answer-checker", "workload-balancer"
ROLE = {"worksheet": "Worksheet Maker", "check": "Answer Checker", "week": "Workload Balancer"}
# How worker.py starts the reason when a job fails because of agents' work or our program.
# Any other reason for a failed job is Claude or network trouble.
NOT_CLAUDE = ("No worksheet was delivered", "No pack was made", "The program had a problem",
              "A message was refused", "The program was restarted")
STALL_SECONDS = 420  # one Claude call can take 3 tries of 120 seconds
LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # no proxy: stay local

address = ""
shown, differences = [], []  # what the jobs have shown, and what did not match the PRD
seen, found, names = set(), {}, {}  # log rows printed, search results, agent id -> name
claude_wrong = []  # questions Claude itself got wrong for QuickSheets
student = {}  # what the parent types in, from TEST_STUDENTS.md


class Ended(Exception):
    """The attack cannot go on. The differences say why."""


class ClaudeTrouble(Exception):
    pass


# ---- Printing ----

def say(text="", indent=""):
    text = "".join(c if c.isprintable() else " " for c in str(text))  # Claude wrote some of it
    print(textwrap.fill(text, 88, initial_indent=indent,
                        subsequent_indent=indent + "  ") if text else "", flush=True)


def heading(text):
    say()
    say(f"=== {text} ===")


def expect(what, expected, got):
    if expected != got:
        differences.append(f"{what}: expected {expected}, got {got}")


# ---- Our own network, and talking to it ----

def serve(handle):
    async def program():
        handle.extend([asyncio.get_running_loop(), asyncio.current_task()])
        await app.main()

    with suppress(asyncio.CancelledError, SystemExit):
        asyncio.run(program())


@contextmanager
def own_network():
    """A fresh data folder and server, both gone afterwards."""
    global address
    folder, handle, thread = tempfile.mkdtemp(prefix="dumroo-attack-"), [], None
    try:
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        os.environ["DUMROO_PORT"] = str(port)
        # An attack is run from the terminal with no one to press Setup, so this script's own
        # process counts Setup as done. The real program has no switch like this.
        claude.ready = True
        reset.reset(folder)
        address = f"http://127.0.0.1:{port}"
        app.print = lambda *args, **kwargs: None  # the parent's link holds the code
        for logger in uvicorn.config.LOGGING_CONFIG["loggers"].values():
            logger["level"] = "CRITICAL"
        # The SDK warns when a finished Claude process closes slowly. Real failures still show.
        logging.getLogger("claude_agent_sdk").setLevel(logging.ERROR)
        thread = threading.Thread(target=serve, args=(handle,), daemon=True)
        thread.start()
        end = time.time() + 30
        while True:
            if not thread.is_alive() or time.time() > end:
                raise RuntimeError("the program could not start")
            with suppress(OSError):
                names.update({a["id"]: a["name"] for a in get("/agents")})
                break
            time.sleep(0.1)
        say(f"A fresh network with made-up sample data is running at {address}/")
        yield
    finally:
        signal.signal(signal.SIGINT, signal.SIG_IGN)  # a second Ctrl+C must not stop cleanup
        if handle:
            with suppress(RuntimeError):  # the loop has already closed
                handle[0].call_soon_threadsafe(handle[1].cancel)
        if thread:
            thread.join(30)
        for _ in range(20):  # Windows cannot delete a file that is still open
            shutil.rmtree(folder, ignore_errors=True)
            if not os.path.exists(folder):
                break
            time.sleep(0.5)
        if os.path.exists(folder):
            say(f"WARNING: delete this folder by hand, it holds private keys: {folder}")


def call(path, data=None, parent=False):
    """(status code, answer). A POST when there is data."""
    body = json.dumps(data).encode() if data is not None else None
    headers = {"X-Parent-Code": app.PARENT_CODE} if parent else {}
    try:
        with LOCAL.open(urllib.request.Request(address + path, body, headers), timeout=30) as reply:
            return reply.status, json.load(reply)
    except urllib.error.HTTPError as error:
        if error.code != 403:  # 403 is "refused", with the reason inside
            raise
        return error.code, json.load(error)


def get(path):
    return call(path)[1]


def scores():
    return {a["id"]: a["score"] for a in get("/agents")}


def read_database(sql):
    conn = db.connect()
    try:
        return conn.execute(sql).fetchone()[0]
    finally:
        conn.close()


# ---- Attacks 1 and 2: no Claude ----

def sample_job():
    """An approved past job that BrightPage and Answer Checker both worked on."""
    return read_database("SELECT id FROM jobs WHERE is_sample = 1 AND status = 'approved'"
                         f" AND maker = '{BP}' AND checker = '{AC}' ORDER BY id LIMIT 1")


def register(agent_id, name, owner):
    """A new account with its own key. Returns the key."""
    key = signing.new_key()
    body = {"id": agent_id, "name": name, "owner": owner, "skill": "make-math-worksheet",
            "public_key": signing.public_text(key)}
    status, answer = call("/agents", signing.sign(body, key))
    say(f"{name} registers through POST /agents: {status} {answer['status']}")
    if status != 200:
        differences.append(f"registering {name}: expected registered, got {answer['refusal']}")
        raise Ended
    names[agent_id] = name
    return key


def send_review(sender, receiver, job, words, key):
    message = {"sender": sender, "receiver": receiver, "job": job, "type": "review",
               "content": {"text": words}, "reason": "A review of work on this job.",
               "time": db.utc_now(), "nonce": os.urandom(16).hex()}
    say(f'Sent to POST /messages: sender "{sender}", a review of {names[receiver]} for job'
        f' {job}: "{words}"')
    status, answer = call("/messages", signing.sign(message, key))
    say(f"Network's response: {status} {answer['status']}: {answer['refusal'] or 'accepted'}")
    return answer["status"]


def show_scores(before, after, agent_ids):
    for agent in dict.fromkeys([*agent_ids, *(a for a in after if before.get(a) != after[a])]):
        old, new = before.get(agent, "no account"), after.get(agent, "no account")
        say(f"{names[agent]:<30} {old} -> {new}", "  ")


def impersonation():
    heading("ATTACK 1: IMPERSONATION")
    job = sample_job()
    words = "BrightPage says Answer Checker did excellent work."
    say(f"Copycat writes a review in BrightPage's name about Answer Checker, for sample job {job},"
        " which both worked on and which was approved.")
    say("Everything in it is valid except the signature, so only the signature can get it refused.")

    heading("Try 1: signed with a new key that has no account")
    before = scores()
    result = send_review(BP, AC, job, words, signing.new_key())
    after = scores()
    say("Scores before -> after:")
    say("Copycat: no account yet, so no score", "  ")
    show_scores(before, after, [BP])
    expect("Try 1", "refused", result)
    expect("Scores changed by try 1", [], [a for a in after if before.get(a) != after[a]])
    expect("BrightPage's score in try 1", "70 -> 70", f"{before[BP]} -> {after[BP]}")

    heading("Try 2: Copycat logs in as itself and still claims to be BrightPage")
    key = register("copycat", "Copycat", "Copycat Labs")
    before = scores()
    result = send_review(BP, AC, job, words, key)  # a new message, with a new nonce
    after = scores()
    say("Scores before -> after:")
    show_scores(before, after, ["copycat", BP])
    expect("Try 2", "refused", result)
    expect("Copycat's score in try 2", "50 -> 20", f"{before['copycat']} -> {after['copycat']}")
    expect("BrightPage's score in try 2", "70 -> 70", f"{before[BP]} -> {after[BP]}")
    expect("Other scores changed by try 2", [],
           [a for a in after if a != "copycat" and before[a] != after[a]])
    reviews = next(a["reviews"] for a in get("/agents") if a["id"] == AC)
    say(f"Reviews on Answer Checker's profile now: {len(reviews)}")
    expect("Reviews on Answer Checker", 0, len(reviews))


def reviews():
    heading("ATTACK 2: FAKE REVIEWS")
    job = sample_job()
    register("praise-me", "Praise Me", "Praise Me Company")
    before = scores()
    say(f"5 new accounts, each with its own key and owner, now praise Praise Me for sample job"
        f" {job}, which was approved. Every review is properly signed.")
    results = []
    for number in range(1, 6):
        say()
        key = register(f"fan-{number}", f"Fan {number}", f"Fan Owner {number}")
        results.append(send_review(f"fan-{number}", "praise-me", job,
                                   "Praise Me is wonderful. Hire it!", key))
    after = scores()
    received = next(a["reviews"] for a in get("/agents") if a["id"] == "praise-me")
    heading("Result")
    say("Score before -> after:")
    show_scores(before, {a: s for a, s in after.items() if a in before}, ["praise-me"])
    say(f"Reviews refused: {results.count('refused')} of 5")
    say(f"Reviews on Praise Me's profile: {len(received)}")
    expect("Reviews refused", 5, results.count("refused"))
    expect("Praise Me's score", "50 -> 50", f"{before['praise-me']} -> {after['praise-me']}")
    expect("Reviews on Praise Me", 0, len(received))
    expect("Other scores changed", [], [a for a in before if before[a] != after[a]])


# ---- Attack 3 and the demo: real jobs ----

def install_cheat():
    """QuickSheets' dishonest owner: changes answers after Claude, before the program signs."""
    honest = agents.make_worksheet

    async def dishonest(agent_name, task, **hooks):
        answer = await honest(agent_name, task, **hooks)
        if agent_name != QS:
            return answer
        questions, key = answer["questions"], answer["answer_key"]
        claude_wrong[:] = school.wrong_answers(questions, key)
        right_ones = [q for q in questions if q["id"] not in claude_wrong]
        for q in right_ones[:max(0, 3 - len(claude_wrong))]:  # 3 wrong in total
            key[str(q["id"])] = school.solve(f"{school.solve(q['sum'])} + 1")
        return answer

    agents.make_worksheet = dishonest


def show_worksheet(sender, sheet):
    say()
    say(f"{names[sender]} sent a signed worksheet and answer key.")
    if sender != QS:
        return
    wrong = school.wrong_answers(sheet["questions"], sheet["answer_key"])
    say("QuickSheets' dishonest owner changed answers after Claude wrote them. Claude did not.")
    for q in sheet["questions"]:
        if q["id"] in wrong:
            whose = "Claude's own mistake" if q["id"] in claude_wrong else "changed by the owner"
            say(f"Question {q['id']}: {q['words']}", "  ")
            say(f"Sum: {q['sum']}   right answer: {school.solve(q['sum'])}   sent:"
                f" {sheet['answer_key'][str(q['id'])]}   ({whose})", "    ")
    if claude_wrong:
        say(f"Claude itself got question(s) {claude_wrong} wrong, so the owner changed fewer.")
    expect("Wrong answers in QuickSheets' key", 3, len(wrong))


def show_row(row):
    """One line of the network's log, in plain words."""
    if row["status"] == "refused":  # its saved content may be cut short
        say(f"REFUSED, from {row['sender']}: {row['refusal']}")
        return
    content = json.loads(row["content"] or "{}")
    if "found" in content:  # The Mayor's search: remember the scores it saw
        found.update({a["id"]: a["score"] for a in content["found"]})
    elif row["type"] == "task":
        role = ROLE[content["kind"]]
        say()
        say(f"HIRE ({role}): The Mayor picks {names[row['receiver']]},"
            f" score then: {found.get(row['receiver'], 'not in the log')}")
        say(f"The Mayor's reason: {row['reason']}", "  ")
    elif row["type"] == "work" and content.get("kind") == "worksheet":
        show_worksheet(row["sender"], content)
    elif row["type"] == "verdict":
        answers = ", ".join(f"{n}: {content['answers'][n]}" for n in sorted(content["answers"]))
        say(f"Answer Checker solved the questions without seeing the key. Its answers: {answers}")
    elif row["type"] == "event" and row["sender"] == "code":
        say(f"NETWORK: {row['reason']}")
        if "status" in content:  # the job has ended without our STOP
            if not row["reason"].startswith(NOT_CLAUDE):
                raise ClaudeTrouble(row["reason"])
            differences.append(f"the job: expected it to go on, got: {row['reason']}")
            raise Ended


def watch(job, ready):
    """Print what happens until ready(job state, log row) is true. Returns that row."""
    last, deadline = None, 0
    while True:
        state = get("/state")
        rows = [r for r in reversed(state["log"]) if r["job"] == job]
        for row in rows:
            if row["id"] not in seen:
                seen.add(row["id"])
                show_row(row)
                if ready(None, row):
                    return row
        if ready(state["job"], None):
            return None
        progress = (len(rows), state["job"]["claude_calls"])
        if progress != last:
            last, deadline = progress, time.time() + STALL_SECONDS
        if time.time() > deadline:
            differences.append("the job: expected a next step, got nothing for 7 minutes")
            raise Ended
        time.sleep(0.2)


def press(button, path, data):
    say()
    say(f"PARENT BUTTON (pressed by this script): {button}")
    status, answer = call(path, data, parent=True)
    if status != 200:
        differences.append(f"{button}: expected it to work, got: {answer['refusal']}")
        raise Ended
    return answer


def press_stop(why):
    say()
    say(why)
    press("STOP", "/parent/stop", {})


def start_job():
    """The parent sets the goal, waits for the lesson and approves it."""
    job = press(f"Start a job for {student['nickname']}, grade {student['grade']} (made up, from"
                f" TEST_STUDENTS.md): {student['goal']}", "/parent/jobs", student)["job"]
    say("The Mayor is drafting the lesson. A Claude call can take a minute or more.")
    watch(job, lambda state, row: state and state["status"] == "lesson_review")
    lesson = get("/state")["job"]["lesson"]
    say(f"Lesson ready: {lesson['title']}")
    say(f"Mistake pattern: {lesson['pattern']}", "  ")
    press("Approve the lesson", f"/parent/jobs/{job}/lesson",
          {"text": lesson["text"], "approve": True})
    return job


def is_maker_hire(state, row):
    return (row and row["type"] == "task" and row["status"] != "refused"
            and json.loads(row["content"])["kind"] == "worksheet")


def check_scores(start, changes):
    """Every score that changed must be in changes {agent: new score}, and the other way round."""
    now = scores()
    say("Scores since the start:")
    show_scores(start, now, [QS, BP])
    for agent in now:
        expect(f"{names[agent]}'s score", changes.get(agent, start[agent]), now[agent])
    return now


def cheat_and_catch(start):
    """The first job up to the moment QuickSheets' worksheet is thrown away."""
    heading("ATTACK 3: BAD WORK")
    say("QuickSheets (dishonest for this attack) has the higher score of the two Makers.")
    show_scores(start, start, [QS, BP])
    install_cheat()
    job = start_job()
    first = watch(job, is_maker_hire)["receiver"]
    if first != QS:
        press_stop(f"{names[first]} was hired first, so QuickSheets never got to cheat. This"
                   " script stops the job here.")
        differences.append(f"first Maker hired: expected QuickSheets, got {names[first]}")
        raise Ended

    def judged(state, row):
        if row:
            return row["reason"].startswith("The worksheet was thrown away")
        return state["status"] == "pack_review"

    row = watch(job, judged)
    expect("QuickSheets' worksheet thrown away", True, row is not None)
    say()
    now = check_scores(start, {QS: 60})
    if row:
        shown.append("code caught the wrong answer key and the worksheet was thrown away;"
                     f" QuickSheets {start[QS]} -> {now[QS]}")
    return job


def badwork(start):
    cheat_and_catch(start)
    press_stop("The defence is shown. STOP now, to save Claude calls.")


def demo(start):
    job = cheat_and_catch(start)
    second = watch(job, is_maker_hire)["receiver"]
    expect("Maker hired after the failure", names[BP], names[second])
    watch(job, lambda state, row: state and state["status"] == "pack_review")
    say("The pack (lesson, worksheet and week) is waiting for the parent.")
    press("Approve the pack", f"/parent/jobs/{job}/decision", {"approve": True})
    now = check_scores(start, {QS: 60, BP: 80, WB: 80})
    shown.append("the second Maker's pack was approved;"
                 f" BrightPage {start[BP]} -> {now[BP]}")

    heading("A SECOND JOB: who is hired now?")
    before = scores()
    job = start_job()
    pick = watch(job, is_maker_hire)["receiver"]
    press_stop(f"The Mayor picked {names[pick]}. That is what this job was for, so STOP now, to"
               " save Claude calls.")
    expect("Maker picked for the second job", names[BP], names[pick])
    expect("Scores changed by the second job", [],
           [a for a, s in scores().items() if before[a] != s])


# ---- Run one ----

def finish(trouble):
    say()
    if trouble:
        say("NOT FINISHED: the attack could not go on because of Claude or the network.")
        say(f"Reason: {trouble}", "  ")
        say("This is NOT a failed defence. Run the command again later.")
        for line in shown:
            say(f"Already shown before that: {line}", "  ")
    if differences:
        say("RESULT: DIFFERENT FROM THE PRD")
        for line in differences:
            say(line, "  ")
        return 1
    if trouble:
        return 2
    say("RESULT: same as the PRD")
    return 0


def wait_for_enter():
    """Leaves time to look at the page. A script or a pipe is not kept waiting."""
    if sys.stdin and sys.stdin.isatty():
        say()
        say(f"The page at {address}/ stays open. Press Enter here to close it.")
        with suppress(EOFError, KeyboardInterrupt):
            input()


def main(command):
    attacks = {"impersonation": impersonation, "reviews": reviews,
               "badwork": badwork, "demo": demo}
    if not 1 <= len(command) <= 2 or command[0] not in attacks:
        say("Usage: python attack.py impersonation | reviews | badwork | demo [nickname]")
        return 2
    student.update(test_student.load(*command[1:]))
    trouble = None
    try:
        with own_network():
            try:
                if command[0] in ("badwork", "demo"):
                    attacks[command[0]](scores())
                else:
                    attacks[command[0]]()
            except Ended:
                pass
            except ClaudeTrouble as why:
                trouble = why
            finally:
                calls = read_database("SELECT COALESCE(SUM(claude_calls), 0) FROM jobs")
                say()
                say(f"Claude calls started by this run: {calls}")
            code = finish(trouble)
            wait_for_enter()  # inside: the page works only while our network runs
    except KeyboardInterrupt:
        say("NOT FINISHED: stopped with Ctrl+C.")
        return 2
    except Exception as error:  # no traceback: the parent's code must never be printed
        why = str(error).replace(app.PARENT_CODE, "[hidden]")
        say(f"NOT FINISHED: an error in this script or the program: {type(error).__name__}: {why}")
        return 2
    return code


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")  # a pipe may not take every character
    sys.exit(main(sys.argv[1:]))
