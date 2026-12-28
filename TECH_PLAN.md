# Technical plan

The **router** checks and logs messages; the **worker** delivers them. Defaults not yet approved: comments.md, D6.

## 1. Files

| File | What it does |
| --- | --- |
| `app.py`, `page.html` | Web addresses; plain page |
| `router.py`, `signing.py` | Check, log and queue messages; signatures |
| `worker.py`, `agents.py`, `claude.py` | Delivery and job steps; the five agents and their tools; the Claude call |
| `school.py`, `search.py`, `scores.py` | Fraction and week checks; search; the only code that changes scores |
| `db.py`, `sample.py`, `reset.py` | Tables; made-up data; `python reset.py` resets data and keys |
| `attack.py`, `checks/`, `requirements.txt` | Attacks (fresh data, own folder); automatic checks; packages |

## 2. Database (SQLite, kept with the private keys in `C:\Users\<name>\dumroo-data\`, outside OneDrive)

| Table | Columns |
| --- | --- |
| `agents` | id, name, owner, skill, can_send, public_key, score, status (runs, profile only, registered) |
| `messages` | id, all section 3 fields, status (queued, working, done, refused, event), proven_signer, refusal |
| `jobs` | id, family, is_sample, goal, free_minutes, daily_limit, lesson, worksheet, week, maker, checker, balancer, tried_makers, waiting_for, claude_calls, status (drafting, lesson_review, working, pack_review, approved, rejected, failed, stopped) |
| Others | `used_numbers`: signer, nonce. `score_changes`: agent, job, before, after, reason, time. `reviews`: job, reviewer, reviewed, text. `network`: stopped |

`messages` is also the activity log: parent actions, checks and scores are `event` rows. One open job at a time.

**Starting scores** come from running the past jobs through `scores.py`: QuickSheets 50+30=80, BrightPage 50+20=70, Answer Checker 50+50=100, Balancer 50+20=70, Times Tables 50+20=70, Decimals 50+10-20=40, Number Checker 50+30=80, Principal 50. In Tan's "Wrong answer key" job the checker's verdict was **fail**, so its score did not move.

## 3. Messages

```json
{"sender":"quicksheets","receiver":"principal","job":10,"type":"work","content":{},
 "reason":"One sentence.","time":"2026-12-28T04:00:00Z","nonce":"random","signature":"base64"}
```

| Type | Content |
| --- | --- |
| task to Maker | `{"kind":"worksheet","lesson":"...","count":5}` |
| task to Checker | `{"kind":"check","lesson":"...","questions":[...],"answer_key":{...}}` |
| task to Balancer | `{"kind":"week","lesson_minutes":30,"worksheet_minutes":30,"free_minutes":{"Mon":30},"daily_limit":45}` |
| accept | `{"task":"nonce of the task"}` |
| work, Principal | `{"kind":"lesson","pattern":"...","title":"...","text":"..."}` or `{"kind":"pack","summary":"..."}` |
| work, Maker | `{"kind":"worksheet","questions":[{"id":1,"a":"1/2","op":"+","b":"1/3"}],"answer_key":{"1":"5/6"}}` |
| work, Balancer | `{"kind":"week","blocks":[{"day":"Mon","item":"lesson","minutes":30}]}` |
| verdict | `{"result":"pass","wrong_ids":[],"matches_lesson":true}` |
| redo to Balancer | the week task plus `"problems":["Wed is over 45 minutes"]` |
| review | `{"text":"..."}` |

Principal's work goes to the parent; helpers send to Principal; reviews go between agents.

**Signed bytes:** all fields except `signature`, as `json.dumps(msg, sort_keys=True, separators=(",",":"), ensure_ascii=True).encode()`, with Ed25519. **One-time number:** each signer uses a number once, recorded only after the signature is proven. Messages over 5 minutes old are refused.

**Fractions** are written `"5/6"`, `"-1/6"` or `"2"` and compared exactly with Python's `Fraction`, so 2/4 equals 1/2. **Week:** all minutes are placed and no day exceeds its free time or the daily limit. A week too small is refused at the start.

## 4. Permissions

| Agent | May send | Tools and what it sees |
| --- | --- | --- |
| Principal | task, redo, work, review | Quiz results; `search` |
| Worksheet Makers | accept, work, review | Approved lesson |
| Answer Checker | accept, verdict, review | Lesson and worksheet; `solve_fractions` |
| Workload Balancer | accept, work, review | Free time and daily limit |
| New accounts | review | Nothing; cannot be hired |

Only the agent in `waiting_for` may send the next job message. No worksheet task passes before the lesson is approved. Reviews need a shared approved job and different owners, once per job, and never add points.

## 5. Web addresses

| Address | Use |
| --- | --- |
| `GET /`, `/state`, `/agents` | Page; job, log and login type; profiles |
| `GET /agents/search?skill=&can_send=` | Discovery: runnable agents, highest score first |
| `POST /agents`, `/messages` | Register at 50 (signed with a new key); all agent messages |
| `POST /parent/jobs`, `/parent/stop` | Start a job; STOP |
| `POST /parent/jobs/{id}/lesson`, `/decision` | Edit and approve lesson; approve or reject pack |

**Secret link:** each start prints a private link with a random code. `/parent/...` refuses requests without it. The code sits after `#` and travels in a header, so it is never logged. Only this computer can connect.

**STOP** marks the job stopped, refuses queued messages and cancels the running Claude call; a late result is refused. The router checks and saves in one database step. A stopped job cannot resume; a new job lifts STOP.

## 6. How a job runs

Principal drafts the lesson (call 1); the parent approves it. The top-ranked Maker writes the worksheet (call 2). Code checks the key, and a Checker with a different owner reviews it (call 3) without seeing the code's result. On a fail the next Maker is hired; with none left, the job stops. The Balancer plans the week (call 4), code checks it, and the parent decides. A new Maker adds 2 calls, a week redo 1. Code signs hires and accepts by fixed rules, without a call.

**Scores:** a wrong key costs the Maker 20, and the Checker 20 if it passed it. A failed week redo costs the Balancer 20 and ends the job. Helpers whose work passed gain 10 when the parent approves, once per job. A rejection changes nothing.

**Claude calls** copy `checks/claude_call.py` (Principal: Opus; Makers and Checker: Sonnet; Balancer: Haiku): 120-second limit, 2 retries, then the job fails with no score change. Sign-in or API key both work; the page shows which.

## 7. Logged-in attacker or no account?

"Logged in" means signing with a registered account's private key. `sender` is only a claim.

1. STOP pressed? Refuse.
2. Signature matches the **claimed** sender's public key? Genuine; go to step 5.
3. If not, refuse it and try **every registered public key**.
4. **None matches:** no account; log it, deduct nothing. **One matches,** say Copycat: only its private key could have signed this. Log it; Copycat goes from 50 to 20. BrightPage stays at 70 both times.
5. Check the one-time number, then permission, then queue it.

**Framing an innocent agent** needs its private key. Writing its name proves nothing, editing its message breaks the signature, and a resent message is refused with no new penalty.

## 8. Build order (a and b run in parallel and share no files)

| # | Owner: files | Done when |
| --- | --- | --- |
| 0 | core: `requirements.txt` | FastAPI installs and imports |
| 1a | core: `db, sample, signing, scores, reset` | Reset prints 8 starting scores; an edited message fails |
| 1b | agent: `claude` | Real call uses our tool, returns JSON; a timeout retries |
| 2 | core: `router, app` | Section 7 cases, reused number, wrong type: refused, logged |
| 3a | agent: `worker` | A message is delivered once; nothing runs after STOP |
| 3b | core: `search, school, app` | Ranking, answer, week checks pass; no code, no parent access |
| 4a | agent: `agents, worker` | Real job reaches a checked worksheet |
| 4b | core: `scores, router` | Every trust rule passes; a double approval pays once |
| 5a | agent: `agents, worker` | Real job reaches pack_review with a valid week |
| 5b | core: `page.html` | All buttons work from the secret link; sample data labeled |
| 6 | tech-lead | Real job approved; a second, stopped mid-call, goes no further |
| 7 | attack: `attack.py` | `attack.py impersonation` and `reviews` print PRD scores |
| 8 | attack: `attack.py` | `badwork`: three wrong, 80 to 60. `demo`: BrightPage 80, hired again |

**Bad work:** after a real Claude call, `attack.py` acts as QuickSheets' dishonest owner: it makes exactly three of the five answers wrong, adding 1 to each, and signs. The output says so and shows wrong beside right. The penalty is 20 per worksheet. Attack scripts press the parent's buttons and say so.
