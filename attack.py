"""The attacks from PRD.md, against a throwaway copy of the network that this script starts.

python attack.py impersonation   Copycat claims to be BrightPage (no Claude calls)
python attack.py reviews         5 new accounts praise an attacker (no Claude calls)
Exit code 0: same as the PRD. 1: different from the PRD. 2: not finished."""
import asyncio
import json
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

import app
import db
import reset
import signing

BP, AC = "brightpage", "answer-checker"
LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # no proxy: stay local

address = ""
differences = []  # what did not match the PRD
names = {}  # agent id -> name


class Ended(Exception):
    """The attack cannot go on. The differences say why."""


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
        reset.reset(folder)
        address = f"http://127.0.0.1:{port}"
        app.print = lambda *args, **kwargs: None  # the parent's link holds the code
        for logger in uvicorn.config.LOGGING_CONFIG["loggers"].values():
            logger["level"] = "CRITICAL"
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
    body = {"id": agent_id, "name": name, "owner": owner, "skill": "make-fraction-worksheet",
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


# ---- Run one ----

def finish():
    say()
    if differences:
        say("RESULT: DIFFERENT FROM THE PRD")
        for line in differences:
            say(line, "  ")
        return 1
    say("RESULT: same as the PRD")
    return 0


def main(command):
    attacks = {"impersonation": impersonation, "reviews": reviews}
    if len(command) != 1 or command[0] not in attacks:
        say("Usage: python attack.py impersonation | reviews")
        return 2
    try:
        with own_network():
            try:
                attacks[command[0]]()
            except Ended:
                pass
            finally:
                calls = read_database("SELECT COALESCE(SUM(claude_calls), 0) FROM jobs")
                say()
                say(f"Claude calls started by this run: {calls}")
    except KeyboardInterrupt:
        say("NOT FINISHED: stopped with Ctrl+C.")
        return 2
    except Exception as error:  # no traceback: the parent's code must never be printed
        why = str(error).replace(app.PARENT_CODE, "[hidden]")
        say(f"NOT FINISHED: an error in this script or the program: {type(error).__name__}: {why}")
        return 2
    return finish()


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")  # a pipe may not take every character
    sys.exit(main(sys.argv[1:]))
