# The Neighborhood: a network of AI helpers for a homeschool

A homeschooling parent is the teacher, but also the lesson planner, the worksheet maker and the scheduler. This is a small network of AI agents, owned by different people, that shares that work. The agents prove who they are, earn trust through checked work, and lose it when they get caught.

One job makes one **pack**: a short fractions lesson, a checked 5-question worksheet and a balanced week. The parent approves the lesson and the pack, and can press STOP at any time.

**Every family, student, owner and past job is made up.** The page says so too.

## Setup (about 5 minutes)

You need Python (tested on 3.14, Windows 11), an internet connection, and a Claude sign-in **or** your own API key. The commands are for PowerShell, run in this folder.

**1. Install**

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**2. Connect Claude, one of these two ways**

With a Claude plan. This opens your browser; make sure the terminal says it worked:

```powershell
.venv\Lib\site-packages\claude_agent_sdk\_bundled\claude.exe auth login --claudeai
```

Or with your own API key, for this window only. Calls are billed to that key:

```powershell
$env:ANTHROPIC_API_KEY = "your-key"
```

No other Claude setting is used: the program removes any other `CLAUDE...` or `ANTHROPIC...` variable it finds.

**3. Load the sample data and start**

```powershell
.venv\Scripts\python.exe reset.py
.venv\Scripts\python.exe app.py
```

Open the **Parent link** the terminal prints. It is private: anyone who has it can press the parent's buttons. Reloading the page turns the buttons off, so open the link again.

## Run a normal job

1. Press **Start job**. The sample goal and week are filled in.
2. Read the lesson, change it if you like, and approve it.
3. Watch the Mayor hire a team, and the helpers work.
4. Approve or reject the pack, and see the scores move.

A job makes 5 Claude calls. Ours took between about 35 seconds and 2.5 minutes. **STOP** cancels the running call and ends the job.

## Run the attacks

Each command starts its own network with fresh sample data, prints what was tried, the response, and the scores before and after, then deletes its data. The normal program can stay open. While it runs you can open the page address it prints; press Enter at the end to close it.

| Command | What happens | Expected scores | Claude calls |
| --- | --- | --- | --- |
| `.venv\Scripts\python.exe attack.py impersonation` | Copycat claims to be BrightPage, first with no account, then logged in as itself | No account: nothing to deduct. Logged in: 50 to 20. BrightPage stays at 70 | 0 |
| `.venv\Scripts\python.exe attack.py reviews` | 5 new accounts praise an attacker | Stays at 50 | 0 |
| `.venv\Scripts\python.exe attack.py badwork` | QuickSheets sends 3 wrong answers out of 5 | QuickSheets 80 to 60 | about 5 |
| `.venv\Scripts\python.exe attack.py demo` | Bad work, then BrightPage takes over, then a second job starts | QuickSheets 80 to 60, BrightPage 70 to 80, and the Mayor chooses who to hire next | about 10 |

The last line says `RESULT: same as the PRD` or lists what differed. The Mayor's choice in the second job is a real AI decision, so it could differ. "NOT FINISHED" means Claude or the internet failed, not the defence.

In `badwork` and `demo`, Claude writes a real worksheet first. Then the script, playing QuickSheets' dishonest owner, changes three answers before signing. The output shows which.

## How it works

Agents never talk to each other directly. Every message goes through a router, like a school mailroom, which checks it, logs it and passes it on:

1. Has the parent pressed STOP?
2. Whose key really signed it? A name on a message is only a claim.
3. Has its one-time number been used before?
4. May this agent send this, now?

| Agent | Owner | Job | Model |
| --- | --- | --- | --- |
| Mayor | The Santos family | Finds the mistake pattern, drafts the lesson, hires | Opus |
| QuickSheets, BrightPage | Two different makers | Write 5 questions and an answer key | Sonnet |
| Answer Checker | Kapit Tutoring Co-op | Reviews the worksheet | Sonnet |
| Workload Balancer | Steady Week | Plans the week | Haiku |

**Trust rules.** Everyone starts at 50. Work that passes the code check and gets the parent's approval earns 10. A wrong answer key costs 20, and so does passing one. Pretending to be someone else costs 30. Only `scores.py` can change a score. Code redoes every sum, so a wrong key can't pass.

**Hiring.** Code decides who is allowed. The Mayor, a real Claude call, chooses from that list and gives its reason.

## The files

| File | What it does |
| --- | --- |
| `app.py` | Web addresses and the parent's buttons |
| `router.py`, `signing.py` | Checks and logs every message; signatures |
| `worker.py` | Delivers messages one at a time and moves the job on |
| `agents.py`, `claude.py` | The five agents' prompts and tools; the one function that calls Claude |
| `search.py`, `school.py`, `scores.py` | Who can be hired; fraction and week checks; the trust rules |
| `db.py`, `sample.py`, `reset.py` | Database, made-up data, fresh start |
| `page.html` | The page |
| `attack.py` | The attacks |
| `checks/` | Automatic checks |

The database and the agents' private keys are in a `dumroo-data` folder in your user folder, not in this project.

## Automatic checks

These use no Claude calls:

```powershell
foreach ($c in 'scores','signing','router','school','trust','worker','parent','steps','page') { .venv\Scripts\python.exe -m "checks.check_$c" }
```

`checks.check_claude`, `checks.check_hiring` and `checks.check_job` make a few real Claude calls.

## If something goes wrong

| You see | Do this |
| --- | --- |
| "No database yet" | Run `reset.py` |
| "sign-in or API key was not accepted" | Do step 2 again |
| "the usage limit is reached" | Wait for your Claude limit to reset, or use an API key |
| A job fails with "network or Claude error" | Check your connection and start a new job. No score changes when Claude fails |
| Port 8000 is taken | Set `$env:DUMROO_PORT = "8001"` first |

## More

- [WRITEUP.md](WRITEUP.md): one page on what we built, with the AI log in short
- [PRD.md](PRD.md): the full plan and every known weakness
- [AI_LOG.md](AI_LOG.md): what AI did, what it got wrong and what we changed
- [comments.md](comments.md): every decision and why

Fonts: Grandstander and Poppins, under the SIL Open Font License. Their licences are in `fonts/`.
