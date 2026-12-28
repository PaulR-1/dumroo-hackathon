# Technical plan

One Python program. Agents write messages, a **router** (the mailroom) checks and logs them, a **worker** delivers them one at a time. Only network code touches the database or scores. `[Q1]` to `[Q8]` mark choices waiting for Paul's answer.

## 1. Files

| File | What it does |
| --- | --- |
| `app.py` | Web addresses (section 5); starts the worker |
| `router.py` | Checks every message, then saves it as queued or refused |
| `worker.py` | Takes the next queued message, runs that agent, moves the job forward |
| `agents.py` | The five agents' prompts, answer formats and tools |
| `claude.py` | The one function that calls Claude: timeout, retry, call count |
| `signing.py`, `search.py`, `scores.py` | Signatures; ranked search; the only code that changes a score |
| `school.py` | Fraction and week checks |
| `db.py`, `sample.py`, `reset.py` | Tables; made-up data; one-command reset |
| `page.html`, `attack.py`, `checks/`, `requirements.txt` | Plain page; attacks; automatic checks; pinned packages |

Database and private keys live outside OneDrive, in `C:\Users\<name>\dumroo-data\`. `python reset.py` empties the tables, makes new keys and reloads the sample data. Attacks use their own subfolder and port 8001, so each starts fresh without erasing a normal job.

## 2. Database (SQLite)

| Table | Columns |
| --- | --- |
| `agents` | id, name, owner, skill, can_send, public_key, score, status (runs / profile only / registered) |
| `messages` (also the activity log) | id, job, sender, receiver, type, content, reason, time, nonce, signature, status (queued / working / done / refused / event), **proven_signer**, refusal |
| `used_numbers` | signer, nonce (the pair is unique) |
| `jobs` | id, family, is_sample, goal, free_minutes, daily_limit, lesson, worksheet, week, maker, checker, balancer, tried_makers, status, **waiting_for**, claude_calls |
| `score_changes` | agent, job, before, after, reason, time |
| `reviews` | job, reviewer, reviewed, text (once per job) |
| `network` | stopped (yes/no) |

Job status: drafting, lesson_review, working, pack_review, then approved, rejected, failed or stopped. One open job at a time. Parent actions, code checks and score changes are `event` rows written by code; `/messages` cannot create them.

**Starting scores.** The past jobs run through the real `scores.py`. By hand: QuickSheets 50+30=**80**, BrightPage 50+20=**70**, Answer Checker 50+50=**100**, Balancer 50+20=**70**, Times Tables 50+20=**70**, Decimals 50+10-20=**40**, Number Checker 50+30=**80**, Principal **50**. In Tan's "Wrong answer key" job the checker's verdict was **fail**: it caught the error, so it lost nothing and earned nothing. Had it passed the key, it would be at 60.

## 3. Messages

```json
{"sender":"quicksheets","receiver":"principal","job":10,"type":"work","content":{},
 "reason":"One sentence.","time":"2026-12-28T04:00:00Z","nonce":"32 random hex","signature":"base64"}
```

| Type | From, to | Content |
| --- | --- | --- |
| task | Principal to Maker | `{"kind":"worksheet","lesson":"approved text","count":5}` |
| task | Principal to Checker | `{"kind":"check","lesson":"...","questions":[...],"answer_key":{...}}` |
| task | Principal to Balancer | `{"kind":"week","lesson_minutes":30,"worksheet_minutes":30,"free_minutes":{"Mon":30,"Tue":0},"daily_limit":45}` (all days) |
| accept | Helper to Principal | `{"task":"nonce of the task"}` |
| work | Principal to parent | `{"kind":"lesson","pattern":"...","title":"...","text":"..."}` or `{"kind":"pack","summary":"..."}` |
| work | Maker to Principal | `{"kind":"worksheet","questions":[{"id":1,"a":"1/2","op":"+","b":"1/3"}],"answer_key":{"1":"5/6"}}` (exactly 5) |
| work | Balancer to Principal | `{"kind":"week","blocks":[{"day":"Mon","item":"lesson","minutes":30}]}` |
| verdict | Checker to Principal | `{"result":"pass","wrong_ids":[],"matches_lesson":true}` |
| redo | Principal to Balancer | the week task plus `"problems":["Wed is over 45 minutes"]` |
| review `[Q4]` | Agent to agent | `{"text":"..."}` |

**Signed bytes:** every field except `signature`, as `json.dumps(msg, sort_keys=True, separators=(",",":"), ensure_ascii=True).encode()`, signed with Ed25519. Changing any field breaks the signature. Numbers are whole only.

**One-time number:** each signer may use a number once, ever. It is recorded only after the signature is proven, so a stranger cannot use up someone else's. Messages over 5 minutes old are also refused.

**Fractions:** `"5/6"`, `"-1/6"` or `"2"`; no decimals, mixed numbers or zero bottoms. Python's `Fraction` compares exactly. `"2/4"` equals `"1/2"`, so it passes `[Q6]`. The page draws questions from `a`, `op`, `b`, so the student sees exactly what was checked.

**Week:** lesson and worksheet minutes are fully placed, and no day exceeds its free time or the daily limit. A week that cannot hold them is refused at the start, so the Balancer is never blamed for it.

## 4. Permissions

| Agent | May send | Tools and what it is given |
| --- | --- | --- |
| Principal | task, redo, work (lesson, pack), review | Quiz results; `search` |
| Worksheet Makers | accept, work (worksheet), review | Approved lesson only |
| Answer Checker | accept, verdict, review | Worksheet; `solve_fractions` (all 5 in one go) |
| Workload Balancer | accept, work (week), review | Free time and daily limit |
| New accounts | review | None; not hireable |

The router also checks `waiting_for`: only the agent hired for this step of this job may send the expected message. No worksheet task passes before the lesson is approved. Agent code gets a message in and returns one out; it gets no database access.

## 5. Web addresses

| Address | Use |
| --- | --- |
| `GET /`, `GET /state` | Page; job, log, STOP, which Claude login is in use |
| `GET /agents`, `GET /agents/search?skill=&can_send=` | Profiles; discovery, highest score first, runnable only |
| `POST /agents` | Register an account at 50. Must be signed by its own key; used names and keys are refused |
| `POST /messages` | The only way in for agents and attackers |
| `POST /parent/jobs`, `/parent/jobs/{id}/lesson`, `/parent/jobs/{id}/decision`, `/parent/stop` | Start; edit and approve lesson; approve or reject pack; STOP |

`/messages` has no approve or STOP type, and agents have no web tool. The server listens only on this computer and refuses requests from other websites. **Secret link:** at each start the server makes a random parent code and prints a private link to the page. Every `/parent/...` address refuses requests without that code. It is never logged, saved to a file or returned by `/state`. `attack.py` starts its own server, so it knows that server's code only.

**STOP** sets the flag, marks the job stopped, refuses queued messages and cancels the running Claude call. Tools and retries check the flag too. If a result still arrives, the router refuses it because its job is stopped. Checking and saving happen in one database step, so nothing slips between. A stopped job cannot resume; the parent starting a new job lifts STOP `[Q7]`. Past score changes stay.

## 6. How a job runs, and Claude use

Lesson (call 1), parent approves, code searches and Principal hires the top Maker (call 2). Checker reviews (call 3), then code reveals its own result, so the Checker is not told it. Either one failing means a different Maker `[Q3]`. Then Balancer (call 4), code check, parent decision, scores. **A normal job is 4 Claude calls**; each new Maker adds 2, a week redo adds 1. Hiring and "accept" need no call: code follows the fixed rule and signs `[Q5]`. The Checker must have a different owner from the Maker.

Scores: a wrong key costs the Maker 20 at once, and the Checker 20 if it passed it. A failed week redo costs the Balancer 20 and ends the job. Helpers gain 10 only on parent approval, once per job; a rejection changes nothing. A Checker that passed a wrong key, then checked the approved worksheet correctly, gets both: -20, +10 `[Q8]`.

Claude calls copy `checks/claude_call.py` (haiku, built-in tools off, fixed JSON): 120-second limit, up to 2 retries for network, timeout or format errors. After that the job is `failed` and **no score changes**. Unlike that script, the product accepts an API key; the terminal and page show "Claude sign-in" or "API key", never the key.

## 7. Logged-in attacker or no account?

"Logged in" means signing with the private key of a registered account. `sender` is only a claim.

1. STOP pressed? Refuse and log.
2. Check the signature with the **claimed** sender's public key. It matches: genuine, go to step 5.
3. It does not match: refuse. Now try **every registered public key**.
4. **No match:** no account. Log "unknown sender", deduct nothing. **One matches,** say Copycat: only Copycat's private key could have made this. Log "claimed BrightPage, proven Copycat"; Copycat goes 50 to 20. BrightPage stays 70 in both cases.
5. One-time number, then permission, then save as queued.

**Framing an innocent agent fails.** To blame Alice you need Alice's signature on a message claiming to be someone else, and her code only signs her own name. Writing "Alice" anywhere proves nothing. Editing her real message breaks its signature, so it matches nobody. Resending it is refused as a reused number, with no penalty. Resending Copycat's fake does not charge Copycat twice.

A throwaway test of steps 2 to 4 (stranger, Copycat, real, edited) gave these results.

## 8. Build order

Tasks on the same row run in parallel and share no files. Checks run as `python -m checks.<name>`.

| # | Owner: files | Done when |
| --- | --- | --- |
| 0 | core: `requirements.txt` | FastAPI installs and imports (it is missing today) |
| 1a | core: `db, sample, signing, scores, reset`, `check_scores`, `check_signing` | Reset prints all 8 starting scores; an edited message fails |
| 1b | agent: `claude.py`, `check_claude` | Real call uses one of our tools, returns JSON, shows login type; a forced timeout retries |
| 2 | core: `router, app`, `check_router` | Section 7 cases, reused number and wrong type all refused and logged |
| 3a | agent: `worker.py`, `check_worker` | Queued message is delivered once; nothing runs after STOP |
| 3b | core: `search, school, app` (parent addresses), `check_school` | Ranking is right; wrong key, 2/4, overloaded day and quiz pattern checks pass |
| 4a | agent: `agents, worker` | Real job goes from goal to a checked worksheet |
| 4b | core: `scores, router` (job results, reviews), `check_scores` | Every trust rule passes; a double approval pays once |
| 5a | agent: `agents, worker` (Balancer, redo) | Real job reaches pack_review with a valid week |
| 5b | core: `page.html` | Edit, approve, reject and STOP work; sample data is labeled |
| 6 | tech-lead: none | Full real job approved; second job stopped mid-call leaves no later action |
| 7 | attack: `attack.py` | `python attack.py impersonation` and `reviews` print PRD scores (no Claude calls) |
| 8 | attack: `attack.py` | `badwork` (3 calls) prints 80 to 60; `demo` (7 calls) adds BrightPage 70 to 80 and its hiring in job two |

`scores.py` and the fraction solver come earlier than in the PRD order, because sample data and the Checker need them.

**Bad work:** QuickSheets makes a real Claude call; then `attack.py`, acting as its dishonest owner, adds 1 to 3 of the 5 answers before signing. The network is not told. The output says so and lists each wrong answer beside the right one. The penalty is 20 per failed worksheet, not per wrong answer. The product has no "misbehave" switch. Attack scripts press the parent's buttons and say so.

