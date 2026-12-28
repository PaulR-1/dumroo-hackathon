# Technical plan (approved by Paul, Dec 28, 10:46 AM)

## 1. Files

| File | What it does |
| --- | --- |
| `app.py`, `page.html` | Web addresses; plain page |
| `router.py`, `signing.py` | Check, log and queue messages; signatures |
| `worker.py`, `agents.py`, `claude.py` | Delivery and job steps; the five agents and their tools; the Claude call |
| `chat.py` | The Mayor's chat window: plain reading, one guarded Claude call, no database (CHAT_PLAN.md) |
| `school.py`, `search.py`, `scores.py` | Exact sums, answers and week checks; search; the only code that changes scores |
| `db.py`, `sample.py`, `reset.py` | Tables; made-up data; `python reset.py` resets data and keys |
| `attack.py`, `test_student.py`, `checks/`, `requirements.txt` | Attacks (fresh data, own folder); reads a student from TEST_STUDENTS.md for attacks and checks only; automatic checks; packages |

## 2. Database (SQLite, kept with the private keys in `C:\Users\<name>\dumroo-data\`, outside OneDrive)

| Table | Columns |
| --- | --- |
| `agents` | id, name, owner, skill, can_send, public_key, score, status (runs, profile only, registered) |
| `messages` | id, all section 3 fields, status (queued, working, done, refused, event), proven_signer, refusal |
| `jobs` | id, family, is_sample, student, goal, free_minutes, daily_limit, lesson, worksheet, week, maker, checker, balancer, tried_makers, waiting_for, claude_calls, status (drafting, lesson_review, working, pack_review, approved, rejected, failed, stopped) |
| Others | `used_numbers`: signer, nonce. `score_changes`: agent, job, before, after, reason, time. `reviews`: job, reviewer, reviewed, text. `network`: stopped. `student`: the one remembered profile |

`messages` is also the activity log: parent actions, checks and scores are `event` rows. One open job at a time.

**Starting scores** come from running the past jobs through `scores.py`; all 8 match the PRD. In Tan's "Wrong answer key" job the checker's verdict was **fail**, so its score did not move.

## 3. Messages

```json
{"sender":"quicksheets","receiver":"mayor","job":10,"type":"work","content":{},
 "reason":"One sentence.","time":"2026-12-28T04:00:00Z","nonce":"random","signature":"base64"}
```

| Type | Content |
| --- | --- |
| task to Maker | `{"kind":"worksheet","lesson":"...","grade":"7","count":5}` |
| task to Checker | `{"kind":"check","lesson":"...","grade":"7","questions":[{"id":1,"words":"..."}]}`: no sum, no key |
| task to Balancer | `{"kind":"week","lesson_minutes":30,"worksheet_minutes":30,"free_minutes":{"Mon":30},"daily_limit":45}` |
| accept | `{"task":"nonce of the task"}` |
| work, the Mayor | `{"kind":"lesson","pattern":"...","title":"...","text":"..."}` or `{"kind":"pack","summary":"..."}` |
| work, Maker | `{"kind":"worksheet","questions":[{"id":1,"words":"A 45 peso shirt is 20% off. What is its price in pesos?","sum":"45 - 20% * 45"}],"answer_key":{"1":"36"}}` |
| work, Balancer | `{"kind":"week","blocks":[{"day":"Mon","item":"lesson","minutes":30}]}` |
| verdict | `{"answers":{"1":"36"},"fits":true}`: its own answers ("?" if it can't solve one), and whether the questions fit the lesson and grade |
| redo to Balancer | the week task plus `"problems":["Wed is over 45 minutes"]` |
| review | `{"text":"..."}` |

**Signed bytes:** all fields except `signature`, as `json.dumps(msg, sort_keys=True, separators=(",",":"), ensure_ascii=True).encode()`, with Ed25519. **One-time number:** each signer uses a number once, recorded only after the signature is proven. Messages over 5 minutes old are refused.

**Sums and answers:** section 9. **Week:** all minutes are placed and no day exceeds its free time or the daily limit. A week too small is refused at the start.

## 4. Permissions

| Agent | May send | Tools and what it sees |
| --- | --- | --- |
| Mayor | task, redo, work, review | The student's details; `search` |
| Worksheet Makers | accept, work, review | Approved lesson and grade; `calculate` |
| Answer Checker | accept, verdict, review | Lesson, grade and the questions' words; `calculate` |
| Workload Balancer | accept, work, review | Free time and daily limit |
| New accounts | review | Nothing; cannot be hired |

Only the agent in `waiting_for` may send the next job message. No task passes before the parent approves the lesson. Reviews follow the PRD's trust rules.

## 5. Web addresses

| Address | Use |
| --- | --- |
| `GET /`, `/state`, `/agents` | Page; job, log and login type; profiles |
| `GET /agents/search?skill=&can_send=` | Discovery: runnable agents, highest score first |
| `POST /agents`, `/messages` | Register at 50 (signed with a new key); all agent messages |
| `POST /parent/...` | `jobs`: start. `stop`: STOP. Then `jobs/{id}/` plus `lesson`: edit, approve. `decision`: approve or reject pack |
| `POST /parent/chat` | `{"text", "asking"}` in; `{"reply", "action", "value"}` out, checked by code. It can only open a view, switch day or night, or fill in the start form |

**Secret link:** each start prints a private link with a random code. `/parent/...` refuses requests without it. The code sits after `#` and travels in a header, so it is never logged. Only this computer can connect.

**STOP** marks the job stopped, refuses queued messages and cancels the running Claude call; a late result is refused. The router checks and saves in one database step. A stopped job cannot resume; a new job lifts STOP.

## 6. How a job runs

The Mayor drafts the lesson (call 1); the parent approves it. The Mayor searches, then chooses its three helpers with a reason (call 2), logged in each task. **Code sets the limits:** it refuses agents that don't run, lack the skill or permission, or already failed this job, and a Checker with the Maker's owner. The Maker writes the worksheet (call 3). The Checker solves the questions from their words (call 4), then code compares the key with its own result and with the Checker's. On a fail the Mayor hires another Maker; with none left, the job stops and the parent sees why. The Balancer plans the week (call 5), code checks it, and the parent decides on the pack. A new Maker adds 3 calls, a week redo 1.

**Scores** follow the PRD's trust rules: helpers lose 20 at once, and helpers whose work passed gain 10 when the parent approves the pack, once per job.

**Claude calls** (The Mayor: Opus; Makers and Checker: Sonnet; Balancer: Haiku): 120-second limit for the lesson and worksheet, 45 for the rest; 2 retries, then the job fails with no score change. The page shows sign-in or API key.

## 7. Logged-in attacker or no account?

"Logged in" means signing with a registered account's private key. `sender` is only a claim. After the STOP check:

1. Signature matches the **claimed** sender's public key? Genuine; go to step 4.
2. If not, refuse it and try **every registered public key**.
3. **None matches:** no account; log it, deduct nothing. **One matches,** say Copycat: only its private key could have signed this. Log it; Copycat goes from 50 to 20. BrightPage stays at 70 both times.
4. Check the one-time number, then permission, then queue it.

**Framing an innocent agent** needs its private key. Edited or resent messages are refused, with no penalty to it.

## 8. Build order (a and b run in parallel and share no files)

| # | Owner: files | Done when |
| --- | --- | --- |
| 1a | core: `db, sample, signing, scores, reset` | Packages install; reset prints 8 scores; edited message fails |
| 1b | agent: `claude` | Real call uses our tool, returns JSON; a timeout retries |
| 2 | core: `router, app` | Section 7 cases, reused number, wrong type: refused, logged |
| 3a | agent: `worker` | A message is delivered once; nothing runs after STOP |
| 3b | core: `search, school, app, router` | Ranking, answer, week, hire-limit checks pass; no code, no parent access |
| 4a | agent: `agents, worker` | The Mayor hires, worksheet is checked; unlisted agent refused |
| 4b | core: `scores, router, app` | Every trust rule passes; a double approval pays once |
| 5a | agent: `agents, worker` | Real job reaches pack_review with a valid week |
| 5b | core: `page.html` | All buttons work from the secret link; sample data labeled |
| 6 | tech-lead | Real job approved; a second, stopped mid-call, goes no further |
| 7 | attack: `attack.py` | `attack.py impersonation` and `reviews` print PRD scores |
| 8 | attack: `attack.py` | `badwork`: 3 wrong, 80 to 60. `demo`: BrightPage 80, rehired |

**Bad work:** after a real Claude call, `attack.py` acts as QuickSheets' dishonest owner: it makes exactly three of the five answers wrong, adding 1 to each, and signs. The output shows wrong beside right and who changed them. Attack scripts also press the parent's buttons.

## 9. The student and the math check (steps 1 and 2 of NEXT_PLAN.md)

**Profile**, seven flat fields, used by the form, `POST /parent/jobs` and the `student` table: `nickname` (1 to 40 characters), `grade` (1 to 30, text, no limit on which), `goal` (1 to 500), `mistakes` (1 to 4000, line breaks allowed), `notes` (0 to 4000; `""` until step 5), `free_minutes`, `daily_limit`. All five texts go through `chat.steers`. Starting a job also remembers the profile.

| Address (needs the private code) | Answer |
| --- | --- |
| `POST /parent/student`, no body | `{"status":"ok","student":{the 7 fields} or null}` |
| `POST /parent/student/forget`, no body | `{"status":"forgotten"}`; refused while a job is open |
| `POST /parent/chat` | as before; `asking` is null or one of the 7 field names, `text` up to 4000 characters |

In `/state`, `job` has `goal`, `student: {"nickname","grade"}`, `free_minutes` and `daily_limit`, never the mistakes or notes. A forgotten job is no longer sent as `job`.

**Sums:** digits, `+ - * / ^ ( )`, `%` (divided by 100) and `:` (a ratio, the same as dividing). `school.py` reads them itself, exactly, never with `eval`. Limits: 200 characters, 10 brackets deep, powers to 6, 12 digits, results to 30 digits.
**Answers** are bare numbers: `36`, `2.5`, `3/4`, `1 1/2` or `3:4`, compared by value. The question's words name the unit, and for a percent the answer is `25`, not `25%`.

**After the verdict, code logs** `"Code checked the answers: ..."` with `{"wrong_ids":[],"differ_ids":[],"fits":true,"sums":[{"id":1,"sum":"...","right":"36","key":"36","checker":"36"}]}`. `wrong_ids`: the key is not what the sum gives. `differ_ids`: the Checker's answer is not the key's. A thrown away worksheet adds `"The worksheet was thrown away: ..."` with the first three.

| Key | Checker | Result |
| --- | --- | --- |
| Wrong | agrees with the whole key | Maker -20 and evicted, Checker -20 |
| Wrong | differs anywhere | Maker -20 and evicted |
| Right | differs, or says it does not fit | Thrown away, another Maker, no score change |

**Forget this student** empties the `student` table and, in every job that is not a past job: the student, goal, times, lesson, worksheet and week, and the content, reason and signature of its messages. Kept: who worked on it, the job's result, every score and score change, refusals, proven signers and used one-time numbers. A signature is removed with the content it signed, because it could no longer be checked.

## 10. PDFs and Setup (steps 3 and 4 of NEXT_PLAN.md)

| Address (needs the private code) | Answer |
| --- | --- |
| `POST /parent/jobs/{id}/pdf/{kind}`, kind `lesson`, `worksheet`, `answer-key` or `week-plan` | the PDF; refused unless that job's pack is approved and not forgotten |
| `POST /parent/setup`, no body | `{"status":"ok","found":"account" or "key" or "none" or "slow" or "missing","command":"...","ready":false}` |
| `POST /parent/setup/use`, no body | `{"status":"ready"}` or `{"status":"failed","reason":"..."}` |
| `POST /parent/setup/key`, `{"key":"sk-ant-..."}` | the same; refused once Setup is finished or while a job runs |

`pdf.make(kind, pack)` builds each PDF in memory. `/state` has `ready`. `claude.ready` starts as False at every start, and only a passed test call sets it. Until then `claude.ask` refuses every call, and `app.py` refuses new jobs, lesson approvals and chat. `attack.py` and the checks set `claude.ready = True` inside their own process; the program has no switch, setting or address that does. Of `claude auth status` only `loggedIn` is read, and the rest is dropped at once. A pasted key lives only in `claude.py`'s memory: it is handed to the test call, kept only if that passes, and a call that would use the account instead counts as failed. Claude Code is told to keep no copy of our calls. On the first start `app.py` makes its own database and keys; an old one is never deleted.

## 11. Notes the parent trusts (step 5 of NEXT_PLAN.md)

`POST /parent/material` (private code, Setup done, no open job) takes `{"goal","grade","mistakes","text","file"}`: `text` is pasted text or null, `file` is a file in base64 or null, exactly one of them. Only this address takes a body of up to 3 MB. It answers:

`{"status":"ok","checked":2,"wrong":["542 - 267 is 275, not 325"],"warning":"..." or null,"advice":"use" or "dont","reason":"...","notes":"..."}`, or a refusal in plain words.

`materials.py` reads the file: the type goes by its first bytes, at most 2 MB, 20 pages and 20,000 characters. A PDF is read in a separate process that is stopped after 10 seconds. Code finds sums written as `a op b = c` and calculates them; what it can't calculate is skipped. Then the Mayor gets one call without tools, in the chat's single slot, so STOP cancels it. The file and its text are never saved or logged. Only `notes` (at most 1,500 characters), if the parent presses Use it, join the profile. They go to the Mayor's lesson call and, as `"notes"` in the worksheet task (`""` when there are none), to the Maker. The Checker's task does not change.
