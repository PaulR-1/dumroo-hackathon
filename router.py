"""The mailroom: every message and new account is checked, logged and saved here."""
import base64
import hashlib
import json
import re
from datetime import datetime, timezone

import db
import school
import scores
import search
import signing

# The 9 message fields, and the longest text allowed in each. None means "not plain text".
FIELDS = {"sender": 40, "receiver": 40, "job": None, "type": 20, "content": None,
          "reason": 500, "time": 20, "nonce": 32, "signature": 100}
ACCOUNT = {"id": 40, "name": 60, "owner": 100, "skill": 100, "public_key": 44, "signature": 100}
RESERVED = {"parent", "network", "code", "mayor"}
MAX_AGE, MAX_AHEAD = 300, 60  # seconds
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


class Refused(Exception):
    pass


# ---- Reading what a stranger sent ----

def no_repeats(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("repeated key")
    return dict(pairs)


def no_constant(word):
    raise ValueError(f"{word} is not allowed")


def read_json(raw):
    """The JSON object, or {} if it can't be read safely."""
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=no_repeats,
                          parse_constant=no_constant)
    except (ValueError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}


def is_storable(text):
    try:
        text.encode("utf-8")  # half a surrogate pair ("\ud800") would break SQLite
        return True
    except UnicodeEncodeError:
        return False


def is_safe(value):
    """No decimals, broken text or deep nesting. A loop, so nesting can't crash it."""
    todo = [(value, 1)]
    while todo:
        item, depth = todo.pop()
        if depth > 10 or isinstance(item, float) or (
                isinstance(item, str) and not is_storable(item)):
            return False
        if isinstance(item, dict):
            item = list(item) + list(item.values())
        if isinstance(item, list):
            todo += [(child, depth + 1) for child in item]
    return True


def is_text(value, limit=10000):
    return isinstance(value, str) and 0 < len(value) <= limit and is_storable(value)


def is_int(value, low, high):
    return type(value) is int and low <= value <= high  # type(): True is not a number


def is_number_used_once(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{32}", value) is not None


def read_time(value):
    """The time, only if written exactly like db.utc_now(). Otherwise None."""
    if not re.fullmatch(r"[0-9]{4}(-[0-9]{2}){2}T[0-9]{2}(:[0-9]{2}){2}Z", value):
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:  # for example month 13
        return None


def check_shape(message):
    if set(message) != set(FIELDS):
        raise Refused("not a message with the 9 fields")
    for name, limit in FIELDS.items():
        if limit and not is_text(message[name], limit):
            raise Refused(f"bad {name}")
    if not is_int(message["job"], 1, 2**31):
        raise Refused("bad job")
    if not isinstance(message["content"], dict) or not is_safe(message["content"]):
        raise Refused("bad content")
    if not is_number_used_once(message["nonce"]):
        raise Refused("bad nonce")
    if not read_time(message["time"]):
        raise Refused("bad time")


# ---- The fixed content formats (TECH_PLAN.md section 3) ----

def is_grade(value):
    return is_text(value, 30)


def is_words(value):
    return is_text(value, 500)


def is_questions(value, parts):
    """Five questions numbered 1 to 5, each with an id and exactly these other parts."""
    return (isinstance(value, list) and len(value) == 5
            and all(isinstance(q, dict) and set(q) == {"id", *parts} and is_int(q["id"], 1, 5)
                    and all(ok(q[name]) for name, ok in parts.items()) for q in value)
            and len({q["id"] for q in value}) == 5)


def is_numbered(value, ok):
    return (isinstance(value, dict) and set(value) == {"1", "2", "3", "4", "5"}
            and all(ok(answer) for answer in value.values()))


def is_answer_key(value):
    return is_numbered(value, school.is_answer)


def is_checker_answers(value):  # "?" means it could not solve that one
    return is_numbered(value, lambda v: v == school.UNSURE or school.is_answer(v))


def is_minutes(value):
    return is_int(value, 0, 1440)


def is_free_minutes(value):
    return (isinstance(value, dict) and len(value) > 0
            and all(day in DAYS and is_minutes(n) for day, n in value.items()))


def is_blocks(value):
    return isinstance(value, list) and len(value) <= 50 and all(
        isinstance(b, dict) and set(b) == {"day", "item", "minutes"} and b["day"] in DAYS
        and b["item"] in ("lesson", "worksheet") and is_minutes(b["minutes"]) for b in value)


WEEK_TASK = {"lesson_minutes": is_minutes, "worksheet_minutes": is_minutes,
             "free_minutes": is_free_minutes, "daily_limit": is_minutes}
# Each format: its exact keys and how to check each one.
FORMATS = {
    "accept": {"task": is_number_used_once},
    "verdict": {"answers": is_checker_answers, "fits": lambda v: type(v) is bool},
    "work lesson": {"pattern": is_text, "title": is_text, "text": is_text},
    "work pack": {"summary": is_text},
    "work worksheet": {"questions": lambda v: is_questions(v, {"words": is_words,
                                                             "sum": school.is_sum}),
                       "answer_key": is_answer_key},
    "work week": {"blocks": is_blocks},
    "task worksheet": {"lesson": is_text, "grade": is_grade, "count": lambda v: is_int(v, 5, 5),
                       "notes": lambda v: v == "" or is_text(v, 4000)},  # the parent's material
    # The Checker must never see a sum or the key: these exact keys are all that fit.
    "task check": {"lesson": is_text, "grade": is_grade,
                   "questions": lambda v: is_questions(v, {"words": is_words})},
    "task week": WEEK_TASK,
    "redo week": {**WEEK_TASK,
                  "problems": lambda v: isinstance(v, list) and v != [] and all(map(is_text, v))},
}
# Which formats an agent may use, going by the skill stored in the database.
WORK_BY_SKILL = {"plan-math": ["work lesson", "work pack"],
                 "make-math-worksheet": ["work worksheet"], "balance-week": ["work week"]}
TASK_BY_SKILL = {"make-math-worksheet": ["task worksheet"],
                 "check-math": ["task check"], "balance-week": ["task week"]}


def fits(name, content):
    checks = dict(FORMATS[name])
    if " " in name:  # "work lesson" means type work, content kind lesson
        checks["kind"] = lambda v: v == name.split()[1]
    return set(content) == set(checks) and all(ok(content[key]) for key, ok in checks.items())


# ---- Who sent it, and may they? ----

def find_agent(conn, agent_id):
    return conn.execute("SELECT * FROM agents WHERE id = ?", (agent_id,)).fetchone()


def who_signed(conn, message):
    """The agent whose key made the signature: the claimed sender first, then everyone."""
    claimed = find_agent(conn, message["sender"])
    if claimed and signing.verify(message, claimed["public_key"]):
        return claimed["id"]
    for agent in conn.execute("SELECT id, public_key FROM agents").fetchall():
        if signing.verify(message, agent["public_key"]):
            return agent["id"]
    return None


def use_number(conn, signer, number):
    """False if this signer already used this number."""
    added = conn.execute("INSERT OR IGNORE INTO used_numbers (signer, nonce) VALUES (?, ?)",
                         (signer, number))
    return added.rowcount == 1


def charge_impersonation(conn, message, signer):
    # Remember the fake itself, not its number: a resend is free, a new fake is not.
    fake = "fake:" + hashlib.sha256(signing.signed_bytes(message)).hexdigest()
    if use_number(conn, signer, fake):
        job = conn.execute("SELECT id FROM jobs WHERE id = ?", (message["job"],)).fetchone()
        scores.impersonation(conn, signer, job["id"] if job else None)


def check_permission(conn, message):
    sender, receiver = find_agent(conn, message["sender"]), message["receiver"]
    kind, content = message["type"], message["content"]
    if kind not in json.loads(sender["can_send"]):
        raise Refused(f"{sender['id']} may not send {kind}")
    if kind == "review":
        return  # add_review checks the rest

    helper = find_agent(conn, receiver)
    if kind in ("task", "redo"):
        right = (sender["id"] == "mayor" and helper is not None
                 and helper["status"] == "runs" and receiver != "mayor")
    else:
        right = receiver == ("parent" if sender["id"] == "mayor" else "mayor")
    if not right:
        raise Refused(f"wrong receiver for {kind}")

    if kind == "work":
        allowed = WORK_BY_SKILL.get(sender["skill"], [])
    elif kind == "task":
        allowed = TASK_BY_SKILL.get(helper["skill"], [])
    elif kind == "redo":
        allowed = ["redo week"] if helper["skill"] == "balance-week" else []
    else:
        allowed = [kind]
    if not any(fits(name, content) for name in allowed):
        raise Refused(f"wrong content for {kind}")


def take_turn(conn, message):
    job = conn.execute("SELECT * FROM jobs WHERE id = ?", (message["job"],)).fetchone()
    if job is None or job["is_sample"]:
        raise Refused("no such open job")
    lesson = message["content"].get("kind") == "lesson"
    if job["status"] != ("drafting" if lesson else "working"):
        raise Refused("the job is not ready for this")
    if job["waiting_for"] != f"{message['sender']}:{message['type']}":
        raise Refused("not this agent's turn")
    if message["type"] in ("task", "redo"):
        # The Mayor chooses, code sets the limits (comments.md D9). Checked before saving.
        receiver = message["receiver"]
        skill = find_agent(conn, receiver)["skill"]
        role, permission = {"make-math-worksheet": ("maker", "work"),
                            "check-math": ("checker", "verdict"),
                            "balance-week": ("balancer", "work")}[skill]
        if receiver not in [agent["id"] for agent in search.find(conn, skill, permission, job)]:
            raise Refused(f"{receiver} cannot be hired for this job")
        if message["type"] == "redo" and receiver != job["balancer"]:
            raise Refused("a redo goes only to the balancer already hired")
        conn.execute(f"UPDATE jobs SET {role} = ? WHERE id = ?", (receiver, job["id"]))
    # Cleared now, so a second message can't slip in before the worker moves on.
    conn.execute("UPDATE jobs SET waiting_for = NULL WHERE id = ?", (job["id"],))


def add_review(conn, message):
    """PRD: only agents that worked together on a passed and approved job, once per job."""
    content, reviewer, reviewed = message["content"], message["sender"], message["receiver"]
    if set(content) != {"text"} or not is_text(content["text"], 500):
        raise Refused("a review is only text of up to 500 characters")
    job = conn.execute("SELECT * FROM jobs WHERE id = ?", (message["job"],)).fetchone()
    if job is None or job["status"] != "approved":
        raise Refused("reviews are only for approved jobs")
    if is_forgotten(job):
        raise Refused("this job's information was deleted")
    team = {job["maker"], job["checker"], job["balancer"]}
    if not job["is_sample"]:
        team.add("mayor")  # the sample jobs were other families': no Mayor recorded
    if reviewer not in team or reviewed not in team:
        raise Refused("both agents must have worked on this job")
    if reviewer == reviewed:
        raise Refused("an agent cannot review itself")
    if find_agent(conn, reviewer)["owner"] == find_agent(conn, reviewed)["owner"]:
        raise Refused("agents with the same owner cannot review each other")
    added = conn.execute("INSERT OR IGNORE INTO reviews (job, reviewer, reviewed, text)"
                         " VALUES (?, ?, ?, ?)", (job["id"], reviewer, reviewed, content["text"]))
    if added.rowcount != 1:
        raise Refused("this agent was already reviewed for this job")


# ---- Saving ----

def is_stopped(conn):
    return conn.execute("SELECT stopped FROM network").fetchone()["stopped"] == 1


def is_forgotten(job):
    """True for the parent's own job once "Forget this student" has emptied it."""
    return job is not None and not job["is_sample"] and job["goal"] is None


def save(conn, message, status, signer=None, refusal=None):
    row = {}
    for name, limit in FIELDS.items():
        value = message.get(name)
        if limit:  # keep what text we safely can, cut to size
            row[name] = value[:limit] if isinstance(value, str) and is_storable(value) else None
    row["job"] = message.get("job") if is_int(message.get("job"), 1, 2**31) else None
    content = message.get("content")
    row["content"] = None
    if isinstance(content, dict) and is_safe(content):
        row["content"] = json.dumps(content)[:2000] if status == "refused" else json.dumps(content)
    row.update(status=status, proven_signer=signer, refusal=refusal)
    # A late message must not bring a forgotten student's text back.
    if is_forgotten(conn.execute("SELECT is_sample, goal FROM jobs WHERE id = ?",
                                 (row["job"],)).fetchone()):
        row.update(content=None, reason=None, signature=None)
    marks = ", ".join("?" * len(row))
    saved = conn.execute(f"INSERT INTO messages ({', '.join(row)}) VALUES ({marks})",
                         list(row.values()))
    return {"status": status, "refusal": refusal, "id": saved.lastrowid}


def receive(conn, raw):
    message = read_json(raw)
    # One transaction: checks, used number, score and save happen together or not at all.
    with db.transaction(conn):
        signer = None
        try:
            if is_stopped(conn):
                raise Refused("the network is stopped")
            check_shape(message)
            signer = who_signed(conn, message)
            if signer is None:
                raise Refused("unknown sender")
            if signer != message["sender"]:
                charge_impersonation(conn, message, signer)
                raise Refused(f"claimed {message['sender']}, proven {signer}")
            age = (datetime.now(timezone.utc) - read_time(message["time"])).total_seconds()
            if age > MAX_AGE or age < -MAX_AHEAD:
                raise Refused("the message is too old or from the future")
            if not use_number(conn, signer, message["nonce"]):
                raise Refused("this one-time number was already used")
            check_permission(conn, message)
            if message["type"] == "review":
                add_review(conn, message)  # no job turn, and nothing for the worker to do
                return save(conn, message, "done", signer)
            take_turn(conn, message)
        except Refused as why:
            # Caught inside the transaction, so a refusal is saved, never rolled back.
            return save(conn, message, "refused", signer, str(why))
        return save(conn, message, "queued", signer)


def refuse_too_big(conn):
    with db.transaction(conn):
        return save(conn, {}, "refused", refusal="too big")


# ---- New accounts ----

def tidy(name):
    return " ".join(name.split())  # extra spaces must not make a "new" name


def check_account(conn, body):
    if set(body) != set(ACCOUNT):
        raise Refused(f"send exactly these fields: {', '.join(ACCOUNT)}")
    for name, limit in ACCOUNT.items():
        if not is_text(body[name], limit):
            raise Refused(f"bad {name}")
    if not re.fullmatch("[a-z0-9-]{3,40}", body["id"]) or body["id"] in RESERVED:
        raise Refused("that id is not allowed")
    name = tidy(body["name"])
    # Plain ASCII only, so look-alike letters from other alphabets can't copy a name.
    if not (name and name.isascii() and name.isprintable()) or name.lower() in RESERVED:
        raise Refused("bad name")
    try:
        key = base64.b64decode(body["public_key"], validate=True)
    except ValueError:
        raise Refused("bad public_key")
    if len(key) != 32 or base64.b64encode(key).decode() != body["public_key"]:
        raise Refused("bad public_key")
    for agent in conn.execute("SELECT id, name, public_key FROM agents").fetchall():
        if (agent["id"] == body["id"] or agent["name"].lower() == name.lower()
                or agent["public_key"] == body["public_key"]):
            raise Refused("that id, name or key is already used")
    if not signing.verify(body, body["public_key"]):
        raise Refused("the signature does not match the key")


def register(conn, raw):
    body = read_json(raw)
    with db.transaction(conn):
        try:
            if is_stopped(conn):
                raise Refused("the network is stopped")
            check_account(conn, body)
        except Refused as why:
            # No sender: a stranger's claimed id must not look like that agent acted.
            claimed = body.get("id")
            claimed = claimed[:40] if isinstance(claimed, str) and is_storable(claimed) else None
            db.log_event(conn, None, None, "network", {"claimed_id": claimed},
                         f"Registration refused: {why}")
            status, refusal = "refused", str(why)
        else:
            # Code, never the body, decides score, status and permissions.
            conn.execute(
                "INSERT INTO agents (id, name, owner, skill, can_send, public_key, score, status)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, 'registered')",
                (body["id"], tidy(body["name"]), body["owner"], body["skill"],
                 json.dumps(["review"]), body["public_key"], scores.START))
            db.log_event(conn, None, body["id"], "network", {"name": tidy(body["name"])},
                         "New account registered")
            status, refusal = "registered", None
        row = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    return {"status": status, "refusal": refusal, "id": row}
