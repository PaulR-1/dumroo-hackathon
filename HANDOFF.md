# Handoff to the next Planner session

Written Dec 28, 2026, 3:37 PM Philippine time. **Deadline 9:30 PM today** (8 PM stop features and record, 9 PM submit).

## Where we are

- **A working version is on GitHub**, private, marked `v1-village` (commit eebaa6b): https://github.com/PaulR-1/dumroo-hackathon. If the next version isn't solid by 7 PM, Paul submits this one.
- **Waiting for one thing: Paul's approval of `NEXT_PLAN.md`.** No building before that. He has seen a summary of it and has not answered yet.
- Nothing is running: no program, no builders. Subagents from the last session can't be reached; start new ones.
- Local commits after `v1-village` (the plan and this file) are not pushed.

## What works today, tested with real Claude

- Five agents: the Mayor (Opus; its chat uses Sonnet), QuickSheets and BrightPage (Sonnet), Answer Checker (Sonnet), Workload Balancer (Haiku)
- A full job: the Mayor asks, drafts a lesson, the parent approves, the Mayor hires, the worksheet is checked by the Checker and by code, the week is planned, the parent approves the pack, scores move. 5 Claude calls
- The Village page: Town Hall, empty lots, buildings that appear in smoke, eviction, night mode, the Mayor's chat with the start card
- `attack.py impersonation | reviews | badwork | demo`. On the final code, impersonation, reviews and demo gave "same as the PRD". `badwork` alone last ran at 12:17 PM; `demo` covers the same steps
- STOP, signatures, and the plain-words check (`words.py`)

**Not tested with real Claude:** an off-topic worksheet, a second try at the week plan, a real usage limit, an evicted agent hired again. Only Chrome and Edge were used.

## First steps for the next session

1. Check the clock and tell Paul how much time is left.
2. Read `CLAUDE.md`, `NEXT_PLAN.md`, `comments.md` (D17 to D25), `PROGRESS.md`, `CONCEPT.md`. `PRD.md` is the source of truth until Paul approves the changes listed in the plan.
3. Give Paul a short summary of the plan and ask for his approval. Don't reopen what is already settled.
4. After his yes: mark the plan approved, record it in `comments.md`, update `PRD.md` as the plan lists, move the target times to match the real clock, and start tech-lead on steps 1 and 2 with two builders.
5. While they build, write `TEST_STUDENTS.md`, `README.md`, `WRITEUP.md` and `DEMO_SCRIPT.md`.

## How Paul likes to work

- Simple words, short updates, and the time left. He may have to explain and change the code live.
- One question at a time, with your pick. `/grill-me` for specifics. He decides scope, trust rules, looks and cost.
- He reacts best to something he can see: make a sample picture before building a look.
- He numbers his answers to match your list, and often adds new ideas. Say how you understood them.
- Say honestly what was not tested and what AI got wrong. Log that in `AI_LOG.md`.
- Ask before each push. Record every decision in `comments.md`.
- If he says stop, stop everything, including builders.

## Practical notes

- **Run it:** `.venv\Scripts\python.exe reset.py`, then `app.py`. It prints the private Parent link. In the app's preview, the launch name is `dumroo` (port 8000) and the link is in its logs. The page works only through that link; a reload turns the buttons off.
- **Test without touching Paul's data:** set `DUMROO_DATA_DIR` to a temporary folder and `DUMROO_PORT` to another port, then delete the folder. Paul's own data is in `dumroo-data` in his user folder and holds one approved job.
- **Checks without Claude:** scores, signing, router, school, trust, chat, words, worker, parent, steps, page, run as `python -m checks.check_<name>`. Run them in two groups. **Never loop over all of `checks/`:** check_claude, check_hiring and check_job make real calls.
- **Pictures of every page state:** `python -m checks.screens <name>`, saved to `design/built/`. Names are in `checks/states.py`.
- **Claude sign-in:** Paul's Team plan, saved for the SDK's own Claude Code. The program removes other `CLAUDE...` and `ANTHROPIC...` settings. The build and the product share his limits.
- **Slow moments:** OneDrive syncs this folder and uses a lot of the laptop's power, and the network sometimes drops connections. Record the demo, don't run it live.
- **The map is in two files** that must match: `design/assets/map.svg` and `page/art/map.svg`. Building positions and roads are in `page/village.js`.
- **Before a push:** search all commits for keys, private links (`code=`), Paul's email and user name, and database or key files. Commits use the name "Paul" and a placeholder email.
- **Design builders use Sonnet** (D14). At most two builders at once, never on the same file.

## Still to do before submitting

- `README.md` is an old draft: it needs the Village, the chat, `words.py`, the `page/` folder and the new features
- `WRITEUP.md` (one page with the AI log), `DEMO_SCRIPT.md`, `TEST_STUDENTS.md`
- `PRD.md` still says Claude Pro and page-builder on Haiku; the real choices are Team and Sonnet
- Paul's design notes (D20): letters that disappear, paper sheep, sound, smushed cards, trees in the wind. He wants to add to them first
- In the Town Hall, the open chat covers part of the results
- In the video, say aloud that QuickSheets' owner changed the answers, not Claude; the page can't show that
- Paul himself: record the video, give the judges access to the repository, submit
