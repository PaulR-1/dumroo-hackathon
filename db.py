import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

# Children come before the tables they point to, so reset can drop them in this order.
TABLES = {
    "reviews": """job INTEGER NOT NULL REFERENCES jobs(id),
        reviewer TEXT NOT NULL REFERENCES agents(id),
        reviewed TEXT NOT NULL REFERENCES agents(id),
        text TEXT, UNIQUE (job, reviewer, reviewed)""",
    "score_changes": """id INTEGER PRIMARY KEY, agent TEXT NOT NULL REFERENCES agents(id),
        job INTEGER REFERENCES jobs(id), "before" INTEGER NOT NULL, "after" INTEGER NOT NULL,
        reason TEXT NOT NULL, time TEXT NOT NULL""",
    # No rules on sender or type: a bad message must still be saved as refused.
    "messages": """id INTEGER PRIMARY KEY, sender TEXT, receiver TEXT, job INTEGER, type TEXT,
        content TEXT, reason TEXT, time TEXT, nonce TEXT, signature TEXT,
        status TEXT NOT NULL CHECK (status IN ('queued','working','done','refused','event')),
        proven_signer TEXT, refusal TEXT""",
    "used_numbers": "signer TEXT NOT NULL, nonce TEXT NOT NULL, UNIQUE (signer, nonce)",
    # The one student the parent typed in last, to fill the next job.
    "student": """id INTEGER PRIMARY KEY CHECK (id = 1), nickname TEXT, grade TEXT, goal TEXT,
        mistakes TEXT, notes TEXT, free_minutes TEXT, daily_limit INTEGER""",
    "network": "id INTEGER PRIMARY KEY CHECK (id = 1), stopped INTEGER NOT NULL CHECK (stopped IN (0,1))",
    "jobs": """id INTEGER PRIMARY KEY, family TEXT, is_sample INTEGER NOT NULL DEFAULT 0,
        student TEXT, goal TEXT, free_minutes TEXT, daily_limit INTEGER, lesson TEXT, worksheet TEXT,
        week TEXT, maker TEXT, checker TEXT, balancer TEXT, tried_makers TEXT, waiting_for TEXT,
        claude_calls INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL CHECK (status IN ('drafting','lesson_review','working',
            'pack_review','approved','rejected','failed','stopped'))""",
    "agents": """id TEXT PRIMARY KEY NOT NULL, name TEXT NOT NULL UNIQUE COLLATE NOCASE,
        owner TEXT NOT NULL, skill TEXT, can_send TEXT NOT NULL, public_key TEXT NOT NULL UNIQUE,
        score INTEGER NOT NULL CHECK (score BETWEEN 0 AND 100),
        status TEXT NOT NULL CHECK (status IN ('runs','profile only','registered'))""",
}


def data_dir():
    # Kept out of the project folder, so keys never reach OneDrive or git.
    return Path(os.environ.get("DUMROO_DATA_DIR") or Path.home() / "dumroo-data")


def connect():
    data_dir().mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(data_dir() / "network.db", timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA secure_delete = ON")  # deleted text is really overwritten
    return conn


@contextmanager
def transaction(conn):
    # IMMEDIATE locks out other writers, so checks and the save happen as one step.
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise


def create_tables(conn):
    for name, columns in TABLES.items():
        conn.execute(f"CREATE TABLE IF NOT EXISTS {name} ({columns})")
    conn.execute("INSERT OR IGNORE INTO network (id, stopped) VALUES (1, 0)")


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log_event(conn, job, sender, receiver, content, reason):
    if not conn.in_transaction:
        raise RuntimeError("log_event must be inside a transaction")
    conn.execute(
        "INSERT INTO messages (sender, receiver, job, type, content, reason, time, status)"
        " VALUES (?, ?, ?, 'event', ?, ?, ?, 'event')",
        (sender, receiver, job, json.dumps(content), reason, utc_now()),
    )
