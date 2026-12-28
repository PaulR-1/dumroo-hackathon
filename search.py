"""Who can be hired. This one list both offers a hire and enforces it (comments.md D9)."""
import json


def find(conn, skill, can_send, job=None):
    """Running agents with this skill and permission, highest score first (ties: by id)."""
    agents = conn.execute("SELECT id, name, owner, skill, score, can_send FROM agents"
                          " WHERE status = 'runs' AND skill = ? ORDER BY score DESC, id",
                          (skill,)).fetchall()
    tried, maker_owner = [], None
    if job is not None:
        tried = json.loads(job["tried_makers"] or "[]")  # already failed this job
        if skill == "check-fractions":  # nobody checks their own owner's worksheet
            maker = conn.execute("SELECT owner FROM agents WHERE id = ?", (job["maker"],)).fetchone()
            maker_owner = maker["owner"] if maker else None
    return [{key: agent[key] for key in ("id", "name", "owner", "skill", "score")}
            for agent in agents
            if can_send in json.loads(agent["can_send"])
            and agent["id"] not in tried and agent["owner"] != maker_owner]
