"""python -m checks.check_hiring: The Mayor's real hire, twice. Two Opus calls.
It fails only on errors. Which Maker the Mayor picks is reported, not enforced."""
import asyncio
import os
import shutil
import sys
import tempfile
import time

# Set first, so this can never touch the real data folder.
folder = tempfile.mkdtemp()
os.environ["DUMROO_DATA_DIR"] = folder

import agents, claude, db, reset, search, test_student  # noqa: E401, E402

# No one presses Setup in a check, so this process counts it as done. check_setup.py tests Setup.
claude.ready = True
GOAL = test_student.load()["goal"]
NEEDS = ["maker", "checker", "balancer"]
attempts = []


async def one_hire(quicksheets, brightpage):
    reset.reset(folder)
    conn = db.connect()
    with db.transaction(conn):
        for agent, score in (("quicksheets", quicksheets), ("brightpage", brightpage)):
            conn.execute("UPDATE agents SET score = ? WHERE id = ?", (score, agent))
    offered = {}

    def find(skill, can_send):
        found = search.find(conn, skill, can_send)
        offered[skill] = found
        print(f"  search {skill} / {can_send}: "
              + (", ".join(f"{a['id']} ({a['score']})" for a in found) or "nobody"))
        return found

    print(f"\nQuickSheets {quicksheets}, BrightPage {brightpage}")
    start = time.time()
    picks = await agents.hire(GOAL, NEEDS, find, on_attempt=lambda: attempts.append(1))
    seconds = time.time() - start
    for role in NEEDS:
        print(f"  {role}: {picks[role]['agent']} - {picks[role]['reason']}")
        skill = agents.ROLES[role][1]
        assert picks[role]["agent"] in [a["id"] for a in offered.get(skill, [])], \
            f"{picks[role]['agent']} was not offered for {role}"
    scores = {"quicksheets": quicksheets, "brightpage": brightpage}
    maker = picks["maker"]["agent"]
    higher = scores[maker] == max(scores.values())
    print(f"  Maker picked: {maker}, {'the higher score' if higher else 'NOT the higher score'}")
    print(f"  time: {seconds:.1f} s")
    print("PASS hired only agents that the search offered")
    conn.close()


async def main():
    await one_hire(80, 70)
    await one_hire(60, 70)


sys.stdout.reconfigure(encoding="utf-8")
try:
    asyncio.run(main())
finally:
    print(f"\nClaude calls (Opus): {len(attempts)}")
    shutil.rmtree(folder, ignore_errors=True)
print("PASS check_hiring")
