# Village AI: a network of AI helpers for a homeschool

A homeschooling parent is the teacher, but also the lesson planner, the worksheet maker and the scheduler. This is a small network of AI agents, owned by different people, that shares that work. The agents prove who they are, earn trust through checked work, and lose it when they get caught.

Tell the Mayor about your student. One job makes one **pack**: a short math lesson, a checked 5-question worksheet and a balanced week. You approve the lesson and the pack, can download them as PDFs, and can press STOP at any time.

The program starts with no student in it. **The agent owners, the other families and their past jobs are made up**, and the page says so.

## Setup (about 5 minutes)

You need Python (tested on 3.14, Windows 11), Chrome or Edge, an internet connection, and Claude. The commands are for PowerShell, run in this folder.

**1. Install**

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**2. Have Claude ready, one of these two ways**

- **An API key from Anthropic.** You paste it on the Setup page. It is kept only while the program runs and is never saved. Calls are billed to it. You can also set `ANTHROPIC_API_KEY` in the terminal before you start. The attack commands need it there, because they run separately.
- **A Claude account already signed in to Claude Code on this computer.** The Setup page finds it. If you are not signed in, do that yourself first. This opens Claude's own page, and our program never sees your password:

```powershell
.venv\Lib\site-packages\claude_agent_sdk\_bundled\claude.exe auth login
```

No other Claude setting is used: the program removes any other `CLAUDE...` or `ANTHROPIC...` variable it finds.

**3. Start**

```powershell
.venv\Scripts\python.exe app.py
```

The first start makes its own database and keys. Open the **Parent link** the terminal prints. It is private: anyone who has it can press the parent's buttons. Reloading the page turns the buttons off, so open the link again.

**4. Setup page.** Press **Use this account**, or **Use an API key instead** and paste your key. The program makes one small real call to prove it works, then the Village opens. Finding the account and testing it can each take up to a minute. This comes back each time you start the program.

## Run a normal job

You need a student. **For the hackathon, use made-up data only:** copy Kai or Mira, two made-up students, from [TEST_STUDENTS.md](TEST_STUDENTS.md).

1. Answer the Mayor's short questions in the chat. You can add notes you trust, as a PDF, a text file or pasted text, or skip that.
2. Check the summary card and press **Start job**.
3. Read the lesson, change it if you like, and approve it.
4. Watch the Mayor hire a team. Each agent moves into the village and gets to work.
5. Approve or reject the pack, see the scores move, and download the PDFs.

**STOP** cancels the running call and ends the job. **Forget this student** deletes what the program saved about them. It can't take back what was already sent to Claude.

**Sound on / Sound off** is beside the Night button. Sound starts at your first click.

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
| Mayor | The Santos family | Finds the mistake pattern, drafts the lesson, hires | Opus (its chat uses Sonnet) |
| QuickSheets, BrightPage | Two different makers | Write 5 questions and an answer key | Sonnet |
| Answer Checker | Kapit Tutoring Co-op | Solves the questions blind and checks they fit the lesson | Sonnet |
| Workload Balancer | Steady Week | Plans the week | Haiku |

**Trust rules.** Everyone starts at 50. Work that passes the code check and gets the parent's approval earns 10. A wrong answer key costs 20, and so does passing one. Pretending to be someone else costs 30. Only `scores.py` can change a score.

**Checking the math.** Each question has its words, its sum and its answer. Code calculates every sum exactly, so a wrong key can't pass. The Answer Checker solves each question from its words only, without seeing the sum or the key. If it gets something else, the worksheet is thrown away and nobody loses points, because nobody is proven wrong.

**Hiring.** Code decides who is allowed. The Mayor, a real Claude call, chooses from that list and gives its reason.

## The files

| File | What it does |
| --- | --- |
| `app.py` | Web addresses and the parent's buttons |
| `router.py`, `signing.py` | Checks and logs every message; signatures |
| `worker.py` | Delivers messages one at a time and moves the job on |
| `agents.py`, `claude.py` | The five agents' prompts and tools; the one function that calls Claude |
| `search.py`, `school.py`, `scores.py` | Who can be hired; math and week checks; the trust rules |
| `db.py`, `sample.py`, `reset.py` | Database, made-up data, fresh start |
| `chat.py`, `words.py` | The Mayor's chat; the check that agents use clear words |
| `page.html`, `page/` | The page |
| `pdf.py`, `materials.py` | The four PDFs; reading and checking the notes a parent adds |
| `test_student.py`, `TEST_STUDENTS.md` | Made-up students, for the attacks and checks only |
| `attack.py` | The attacks |
| `checks/` | Automatic checks |

The database and the agents' private keys are in a `dumroo-data` folder in your user folder, not in this project.

## Automatic checks

These use no Claude calls. `sound` needs Chrome or Edge:

```powershell
foreach ($c in 'scores','signing','router','school','trust','chat','words','worker','parent','steps','page','setup','pdf','material','sound') { .venv\Scripts\python.exe -m "checks.check_$c" }
```

`checks.check_claude`, `checks.check_hiring` and `checks.check_job` make a few real Claude calls.

## If something goes wrong

| You see | Do this |
| --- | --- |
| You want a fresh start | Stop the program, run `.venv\Scripts\python.exe reset.py`, start again. This deletes your saved student and jobs |
| "sign-in or API key was not accepted" | Do step 2 again |
| "the usage limit is reached" | Wait for your Claude limit to reset, or use an API key |
| A job fails with "network or Claude error" | Check your connection and start a new job. No score changes when Claude fails |
| Port 8000 is taken | Set `$env:DUMROO_PORT = "8001"` first |

## More

- [WRITEUP.md](WRITEUP.md): one page on what we built, with the AI log in short
- [PRD.md](PRD.md): the full plan and every known weakness
- [AI_LOG.md](AI_LOG.md): what AI did, what it got wrong and what we changed
- [comments.md](comments.md): every decision and why

PDFs are made with fpdf2 (LGPL-3.0) and read with pypdf (BSD-3-Clause). Fonts: Grandstander, Patrick Hand and Poppins, under the SIL Open Font License. Their licences are in `fonts/`.
