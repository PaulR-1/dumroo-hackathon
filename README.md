# Village AI: a network of AI helpers for a homeschool

**How to run and use it, step by step.** What it is and how it works comes after this guide.

- [Part 1: Install it](#part-1-install-it-once-about-5-minutes)
- [Part 2: Start it](#part-2-start-it)
- [Part 3: Connect Claude](#part-3-connect-claude-the-setup-page)
- [Part 4: Make your first lesson](#part-4-make-your-first-lesson)
- [Part 5: Everything else you can do](#part-5-everything-else-you-can-do)
- [Part 6: Stop, start again, start over](#part-6-stop-start-again-start-over)
- [Run the three attacks](#run-the-attacks)
- [If something goes wrong](#if-something-goes-wrong)

## Part 1: Install it (once, about 5 minutes)

**You need**

- Windows 10 or 11. We tested on Windows 11 only
- Python 3.11 or newer, from [python.org](https://www.python.org/downloads/). We tested on 3.14. In the installer, tick **Add python.exe to PATH**
- Chrome or Edge
- An internet connection
- Claude: **either** an Anthropic API key, **or** a Claude account you can use with Claude Code

No Claude yet? You can still run two of the three attacks. They need no account.

**1. Get the code.** With Git, open PowerShell and run:

```powershell
git clone https://github.com/PaulR-1/dumroo-hackathon.git
```

Without Git: press the green **Code** button on this page, choose **Download ZIP**, and unzip it.

**2. Go into the folder.** If you used the ZIP, the folder is called `dumroo-hackathon-main`, so use that name.

```powershell
cd dumroo-hackathon
```

**3. Make a private Python folder for the program.** Nothing else on your computer changes.

```powershell
python -m venv .venv
```

**4. Install what it needs.** This can take a few minutes.

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

You are ready when the last line says `Successfully installed`. A notice about a new pip version is fine.

## Part 2: Start it

**1. Start the program,** in the same folder:

```powershell
.venv\Scripts\python.exe app.py
```

**2. Find the Parent link.** The terminal prints a line like this:

```text
Parent link (keep it private): http://127.0.0.1:8000/#code=...
```

**3. Open the whole link in Chrome or Edge,** including everything after `#code=`. Without that part you can look, but no button works.

**4. Leave the terminal open.** Closing it stops the program.

Good to know:

- The link is private. Anyone on this computer who has it can press your buttons.
- **If you reload the page, the buttons stop working.** Open the full link again.
- You get a new link each time you start the program.

## Part 3: Connect Claude (the Setup page)

The Setup page opens first and looks for a Claude account on your computer. This can take up to a minute. Then choose one:

**A. "We found your Claude account."** Press **Use this account**.

**B. You have an API key.** Press **Use an API key instead**, paste the key (it starts with `sk-ant-`) and press **Use this key**. It is kept only while the program runs and is never saved, so you paste it again next time. Calls are billed to that key.

**C. "Sign in to Claude first."** Open a second PowerShell window in the same folder and run the command below. It opens Claude's own page, and our program never sees your password. When you have signed in, go back and press **Check again**.

```powershell
.venv\Lib\site-packages\claude_agent_sdk\_bundled\claude.exe auth login
```

The program then makes one small test call. This can also take up to a minute. When it works, the village opens.

## Part 4: Make your first lesson

**Please use made-up data only.** Copy the answers for Kai or Mira, two made-up students, from [TEST_STUDENTS.md](TEST_STUDENTS.md).

**1. Answer the Mayor.** The chat window at the bottom right asks short questions, one at a time. Type your answer and press **Enter**. Press **Shift + Enter** for a new line.

| The Mayor asks | Example for Kai |
| --- | --- |
| What should I call your student? | `Kai` |
| What grade is Kai in? | `4`, then press **Yes** |
| What should Kai learn? | `Subtract three-digit numbers with regrouping` |
| What does Kai get wrong? | Paste the quiz from TEST_STUDENTS.md |
| Do you have notes you trust? | Press **Skip**, or see Part 5 |
| When is Kai free this week? | `Mon 45 minutes, Tue 30 minutes, Thu 1 hour` |
| What is the most Kai should do in one day? | `30 minutes` |

The lesson and the worksheet take 30 minutes each, so the week needs room for 60 minutes.

**2. Check the yellow card.** It shows everything you typed, and you can still change it. Press **Start job**. Nothing starts before that.

**3. Wait for the lesson.** The Mayor looks for the pattern in the mistakes and writes a short lesson. This usually takes under a minute.

**4. Read and approve the lesson.** Click the **Town Hall** in the middle of the map. The lesson opens, and you can edit the text right there. **Save changes** keeps your edits. **Approve lesson** lets the work go on. No worksheet is made before you approve.

**5. Watch the agents work.**

- On the **Map**, each hired agent moves into an empty lot. Letters travel along the roads.
- In the Town Hall, under **The work**, each agent has a card with its score, its progress and its messages. **What was sent** shows the full message.
- The Checker solves every question without seeing the answers. Then code calculates them too.

**6. Approve the pack.** When it is ready, the right side of the Town Hall shows the lesson, the worksheet with answers, and the week. Press **Approve pack** or **Reject pack**.

**7. Download the PDFs.** After you approve, press **Lesson**, **Worksheet**, **Answer key** or **Week plan** under **Download**. The scores of the agents that did good work go up.

A whole job usually takes 1 to 3 minutes. Claude is sometimes slow; the program then tries again by itself.

## Part 5: Everything else you can do

| To do this | Do this |
| --- | --- |
| **Stop everything** | Press the red **STOP** button. It shows while a job is running. The job ends, and you start a new one when you are ready |
| **Add notes you trust** | At the Mayor's notes question, paste text or press **Choose a file**: a PDF or text file, up to 2 MB, 20 pages and 20,000 characters. Scanned pages can't be read. Code checks the sums, the Mayor gives an opinion, and you choose **Use it** or **Leave it out** |
| **See who an agent is** | Click its building on the map, or open **Agents** in the Town Hall: owner, skill, permissions, score and reviews |
| **See everything that happened** | Open **Full log** in the Town Hall |
| **Ask a question** | Type it in the Mayor's chat, for example "What is happening now?". The Mayor can't hire, approve or change scores for you |
| **Start another job** | Press **Start a new job**, or answer the Mayor. It remembers your last student: press **Yes, use Kai** or **Someone else** |
| **Delete a student** | Press **Forget this student**, then confirm. This deletes what the program saved about them. The scores stay. It can't take back what was already sent to Claude |
| **Turn the sound off or on** | Press **Sound on** or **Sound off**. Sound starts at your first click |
| **Change day or night** | Press **Night** or **Day** |
| **Move or fold the chat** | Drag its purple bar, or press **Hide** |

## Part 6: Stop, start again, start over

**Stop the program:** click the terminal and press **Ctrl + C**.

**Start it again:** do Part 2 and Part 3 again. Your student, jobs and scores are still there.

**Start over with a clean village:** stop the program, then run the command below and start it again. This deletes your saved student, jobs and scores, and it can't be undone.

```powershell
.venv\Scripts\python.exe reset.py
```

**Remove it completely:** delete the project folder, and the `dumroo-data` folder in your user folder.

---

# What Village AI is

A homeschooling parent is the teacher, but also the lesson planner, the worksheet maker and the scheduler. This is a small network of AI agents, owned by different people, that shares that work. The agents prove who they are, earn trust through checked work, and lose it when they get caught.

Tell the Mayor about your student. One job makes one **pack**: a short math lesson, a checked 5-question worksheet and a balanced week. You approve the lesson and the pack, can download them as PDFs, and can press STOP at any time.

The program starts with no student in it. **The agent owners, the other families and their past jobs are made up**, and the page says so.

## Run the attacks

Run these in PowerShell, in the project folder, after Part 1. You don't need to start the program first. `impersonation` and `reviews` need no Claude. `badwork` and `demo` need it: they use the Claude account on this computer, or a key you set in the same window first with `$env:ANTHROPIC_API_KEY = "your-key"`. A key pasted on the Setup page does not reach them.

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
| `python` is not recognized, or the Microsoft Store opens | Install Python from python.org with **Add python.exe to PATH** ticked, then open a new PowerShell window |
| The page opens but no button works | Open the full Parent link again, with everything after `#code=` |
| The page does not open | Check that the terminal is still open and running |
| "Your database is from the old version" | Run `reset.py`. It deletes the saved student and jobs |
| "That did not work" or the test call fails on the Setup page | Press **Try again**. If it still fails, check your internet, or sign in again (Part 3, C) |
| "sign-in or API key was not accepted" | Do Part 3 again |
| "The week has no room" | Give at least 60 minutes in the week, within the daily limit |
| "the usage limit is reached" | Wait for your Claude limit to reset, or use an API key |
| A job fails with "network or Claude error" | Check your connection and start a new job. No score changes when Claude fails |
| Port 8000 is taken | Run `$env:DUMROO_PORT = "8001"` first, in the same window, then start the program |

## More

- [WRITEUP.md](WRITEUP.md): one page on what we built, with the AI log in short
- [PRD.md](PRD.md): the full plan and every known weakness
- [AI_LOG.md](AI_LOG.md): what AI did, what it got wrong and what we changed
- [comments.md](comments.md): every decision and why

PDFs are made with fpdf2 (LGPL-3.0) and read with pypdf (BSD-3-Clause). Fonts: Grandstander, Patrick Hand and Poppins, under the SIL Open Font License. Their licences are in `fonts/`.
