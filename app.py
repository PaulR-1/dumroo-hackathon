"""The web addresses. Only this computer can connect. Run: python app.py"""
import json
import os
import sys

import uvicorn
from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

import db
import router
import sample

LIMIT = 64 * 1024  # bytes
SAMPLE_IDS = {agent[0] for agent in sample.AGENTS}

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
# Stops a web page elsewhere from reaching us through its own domain name.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


async def read_body(request: Request):
    """The raw bytes, or None once they pass the limit. Stops before reading it all."""
    body = b""
    async for chunk in request.stream():
        body += chunk
        if len(body) > LIMIT:
            return None
    return body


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
    return {"stopped": router.is_stopped(conn), "log": [dict(row) for row in log.fetchall()]}


@app.get("/agents")
def get_agents():
    return run(profiles)


@app.get("/state")
def get_state():
    return run(state)


if __name__ == "__main__":
    if not (db.data_dir() / "network.db").exists():
        sys.exit("No database yet: run python reset.py first")
    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("DUMROO_PORT", "8000")))
