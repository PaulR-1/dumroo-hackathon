# Design handoff: Dumroo hackathon page

For the agent designing this page in Figma. Snapshot of the system on Dec 28, 2026, 11:30 AM Philippine time.

**What this file is:** what the page must show, what the person can do, and every state it can be in.
**What this file is not:** a look. Colors, type, layout, mood and logo are Paul's choices. Ask him; don't assume.

Labels used below:
- **Built**: in the code and checked.
- **Being built**: in the approved plan, in progress today. Names could still shift slightly.
- **Example**: made up here to show the shape. Everything else in quotes comes from the real program.

---

## 1. The product in one minute

A homeschooling parent is the teacher, but also the lesson planner, worksheet maker and scheduler. This is a small network of AI agents that acts as their support staff. The agents have different owners, prove who they are, and earn trust through checked work.

One job produces one **pack**: a short fractions lesson, a checked 5-question worksheet, and a balanced week for the student.

**The idea the design must get across:** trust is earned by checked work, and it changes who gets hired. Code redoes every sum. Agents can never change a score themselves. The parent stays in charge.

**Who looks at this page**
1. **The parent**, who runs the job. The only person who presses buttons.
2. **Hackathon judges**, who watch a short video and may run it themselves. They need to understand it within seconds.

The student never uses this page. There are no logins, student accounts or settings.

## 2. Hard limits

- **One page.** It is a single `page.html` with plain CSS and JavaScript, served by a small Python program. No React, no build step.
- **One open job at a time.** No job list, inbox or multi-family dashboard.
- **One subject:** adding and subtracting fractions.
- **It must say on screen** that the family, the student and the past jobs are made-up sample data.
- **It must show** which Claude login is in use: `Claude sign-in` or `API key`.
- **STOP must always be reachable** while a job is open, without scrolling or opening a menu.
- **Never show the secret link or its code.** The page will be on video.
- **Don't add features.** If an idea needs data that isn't in section 6, list it as a question for Paul.
- Keep it simple to build. Page styling is a small, late task tonight: new features stop at 8:00 PM, and design is skipped if the attacks don't work by 7:00 PM.

## 3. The cast

| Agent | Owner | Job | Starting score | Status |
| --- | --- | --- | --- | --- |
| Principal | The Santos family | Finds the mistake pattern, drafts the lesson, hires helpers | 50, never moves | Runs |
| QuickSheets | QuickSheets Studio | Makes fraction worksheets | 80 | Runs |
| BrightPage Worksheet Maker | BrightPage, a small publisher | Makes fraction worksheets | 70 | Runs |
| Answer Checker | Kapit Tutoring Co-op | Checks answers and whether questions match the lesson | 100 | Runs |
| Workload Balancer | Steady Week | Spreads the work across the week | 70 | Runs |
| Times Tables Worksheet Maker | Maple Learning | Multiplication worksheets | 70 | Profile only |
| Decimals Worksheet Maker | Point Five Press | Decimal worksheets | 40 | Profile only |
| Number Checker | Northside Math Club | Checks decimals and multiplication | 80 | Profile only |

- **Runs** means it makes real AI calls and can be hired. **Profile only** means it is listed but can't be hired.
- A third status, **registered**, is for new accounts anyone creates, including attackers. They start at 50 and can't be hired.
- Three more names appear in the activity log and are not agents: **parent** (the person), **code** (the program's own checks) and **network** (the mailroom that checks every message).

Scores go from 0 to 100. What moves them:

| Event | Change |
| --- | --- |
| Work passed the code check **and** the parent approved the pack | +10 each to Maker, Checker, Balancer |
| Maker's answer key was wrong | -20, once per worksheet |
| Checker passed a wrong key | -20 |
| Balancer's second try also failed | -20, and the job stops |
| Logged-in agent pretended to be another | -30 |
| Parent rejected the pack | No change |

## 4. The main flow

| # | What happens | Who acts | Real time |
| --- | --- | --- | --- |
| 1 | Set the goal, the week's free minutes and the daily limit | **Parent** | - |
| 2 | Finds the mistake pattern and drafts a lesson | Principal | About 13 s |
| 3 | Edits and approves the lesson. Nothing else is made until then | **Parent** | - |
| 4 | Searches the network, picks a team and gives reasons | Principal | About 50 s, being sped up |
| 5 | Writes 5 questions and an answer key | Worksheet Maker | About 7 s |
| 6 | Redoes all 5 sums exactly | Code | Instant |
| 7 | Reviews the worksheet, without being told what code found | Answer Checker | About 80 s, being sped up |
| 8 | If it failed: hires the other Maker and repeats 5 to 7 | Principal | |
| 9 | Plans the week. Code checks it; one redo allowed | Workload Balancer | Being built |
| 10 | Approves or rejects the finished pack | **Parent** | - |
| 11 | Scores change and are logged | Code | Instant |

**Two things this means for the design**
- The parent acts at three moments: start, lesson, pack. Between them they **wait, sometimes for over a minute**. Waiting is a main state, so it must show who is working and on what. There is no percentage to show.
- There is no live text streaming. Results appear all at once when an agent finishes.

## 5. Every state the page must handle

The job has a `status`, plus `waiting_for`, which says whose turn it is.

| Status | What the parent sees | Buttons |
| --- | --- | --- |
| No job yet | Start form, agent profiles, sample history in the log | Start job |
| `drafting` | "Principal is drafting the lesson" | STOP |
| `lesson_review` | The mistake pattern, lesson title and editable lesson text | Save edit, Approve lesson, STOP |
| `working` | Who is working now, the hired team and reasons so far, the worksheet once it exists | STOP |
| `pack_review` (being built) | The full pack: lesson, worksheet with checked answers, week | Approve pack, Reject pack, STOP |
| `approved` | The finished pack and the score changes | Start new job |
| `rejected` | The pack was rejected and no score changed | Start new job |
| `failed` | A plain reason, and that no score changed because of a Claude problem, or which penalty applied | Start new job |
| `stopped` | Everything has stopped. This job can't resume | Start new job |

**Inside `working`, `waiting_for` tells you the step**

| `waiting_for` | Meaning |
| --- | --- |
| `principal:work` | Principal is drafting (status `drafting`) |
| `principal:task` | Principal is choosing or briefing a helper |
| `quicksheets:accept` | A helper is accepting its task (very short) |
| `quicksheets:work` | A Maker is writing the worksheet |
| `answer-checker:verdict` | The Checker is reviewing |
| `workload-balancer:work` | The Balancer is planning (being built) |
| empty | Between steps, or waiting for the parent |

**Other states to design**
- **View only.** Without the parent's secret link, everything is visible but no button works. Message: "only the parent's private link can do this".
- **A Maker was replaced.** The failed worksheet is thrown away, its Maker loses 20 if answers were wrong, and another Maker is hired. This is the most important moment in the demo.
- **The Checker says the questions don't match the lesson.** The worksheet fails and another Maker is hired, with no score loss. (Being built.)
- **Both Makers failed.** The job stops, the parent sees why, and no worksheet is delivered.
- **Attack blocked.** A refused message appears in the log (section 8).
- **The program isn't reachable.** The page can't load new data.
- **Start refused.** Real messages: "the week has no room for the lesson and the worksheet", "a job is already open", "the goal must be text of up to 500 characters".
- **Common failure reasons:** "no answer within 120 seconds", "the usage limit is reached", "sign-in or API key was not accepted", "The program was restarted".

## 6. The data the page really has

The page reads two addresses again and again. Design only with these fields.

### Job and log: `GET /state`

| Field | What it holds |
| --- | --- |
| `stopped` | True after STOP |
| `login` | `Claude sign-in` or `API key` |
| `job.id`, `job.goal`, `job.status`, `job.waiting_for` | See section 5 |
| `job.free_minutes` | Minutes per day, Mon to Sun |
| `job.daily_limit` | Minutes |
| `job.lesson` | `pattern`, `title`, `text` |
| `job.worksheet` | 5 questions and the answer key |
| `job.week` | Blocks: day, item (`lesson` or `worksheet`), minutes. A piece may be split across days |
| `job.maker`, `job.checker`, `job.balancer` | Who was hired (an agent id) |
| `job.tried_makers` | Makers that already failed this job |
| `job.claude_calls` | How many Claude calls this job has used |
| `log` | The newest 200 entries, newest first |

### One log entry

| Field | Meaning |
| --- | --- |
| `sender`, `receiver` | Who to whom |
| `job` | Job number; jobs 1 to 9 are sample history |
| `type` | `task`, `accept`, `work`, `verdict`, `redo`, `review`, or `event` for something code or the parent did |
| `reason` | **One plain sentence. The most useful text on the page** |
| `time` | UTC; show local time |
| `status` | `queued`, `working`, `done`, `refused` or `event` |
| `refusal` | Why it was refused |
| `proven_signer` | Who really signed it, which can differ from `sender` |
| `content` | The full message. Detail, not for the main view |

Score changes are log entries whose content is `{"before": 60, "after": 40}`.

### Agent profiles: `GET /agents`

`name`, `owner`, `skill`, `can_send` (its permissions), `score`, `status`, `reviews` (job, reviewer, text) and `sample` ("SAMPLE DATA (made up)", or empty for new accounts).

Skills arrive as codes such as `make-fraction-worksheet` and need friendly wording. Reviews are usually empty, so design the empty case first.

### Not available today
- The student's quiz results (Principal gets them, the page doesn't)
- A score-history chart (single changes are in the log)
- Agent pictures or logos
- Progress percentages or time remaining

Want one of these? List it for Paul with the reason.

## 7. What the parent can do

| Action | Input | Rules |
| --- | --- | --- |
| **Start job** | Goal, free minutes for each day, daily limit | Goal up to 500 characters; whole minutes; the week must fit 60 minutes of work (30 lesson, 30 worksheet) |
| **Save lesson edit** | Lesson text | Up to 8,000 characters. Only the text is editable, not the title or pattern |
| **Approve lesson** | Lesson text | Approves whatever is in the box, edits included |
| **Approve pack** | - | Pays the helpers their points, once |
| **Reject pack** | - | Changes no score. There is no reason field |
| **STOP** | - | Works at once, cancels the running AI call, can't be undone |

The parent does **not** choose who gets hired. Code limits who is allowed, and Principal chooses. Show the reasons, but no hire button.

## 8. Content the page must make clear

Grouped by purpose. Where each goes on the page is a design decision.

**A. Always visible:** product name, sample-data notice, login in use, job status, STOP.

**B. The current step:** what is happening, who is doing it, and what the parent needs to do, if anything.

**C. The pack:** lesson, worksheet, week.
- Worksheet answers need a clear "code checked this" sign. When answers are wrong, show the wrong answer beside the right one.
- The week shows, for each day, minutes planned against free time and the daily limit.

**D. The team:** who was hired for each role, their score, and Principal's one-sentence reason.

**E. The network:** all 8 agents with skill, owner, permissions, score and status. New accounts and attackers also show up here.

**F. The activity log:** who did what, when and why. It must be readable by a parent and also work as proof for a judge. These kinds of entry should be easy to tell apart:
1. Agent messages
2. Things the parent did
3. Code checks
4. Score changes, up or down
5. **Refused messages**
6. Sample history (jobs 1 to 9)

**How a blocked attack reads**

| Case | `sender` | `proven_signer` | `refusal` |
| --- | --- | --- | --- |
| Attacker with no account | brightpage | empty | "unknown sender" |
| Logged-in attacker (its name is an example) | brightpage | copycat | "claimed brightpage, proven copycat" |

In the second case Copycat drops from 50 to 20 and BrightPage stays at 70. The page should make it obvious that BrightPage did nothing wrong. Attacks run on their own fresh copy of the data, so they won't mix with a normal job.

## 9. The moments that matter on video

1. **Opening:** a parent sets a goal, and it's clear within seconds what this is.
2. **The parent leads:** they edit one line of the lesson and approve it.
3. **Hiring by trust:** Principal picks QuickSheets (80) over BrightPage (70) and says why.
4. **Caught:** QuickSheets sends **three wrong answers out of five**. Code finds them, the worksheet fails, and the score drops **80 to 60**. The demo says openly that QuickSheets' dishonest owner changed the answers, not Claude.
5. **Trust changes the hire:** BrightPage (70) is hired instead, passes, the parent approves, and it rises to **80**.
6. **Second job:** Principal now picks BrightPage, not QuickSheets.
7. **STOP:** everything halts at once.

If only one thing gets extra design care, make it moments 4 and 5.

## 10. Real content to design with

**Student line:** "Lia is a made-up student in the made-up Santos family."

**Start form, sample values:** Mon 60, Tue 30, Wed 0, Thu 90, Fri 40, Sat 20, Sun 75. Daily limit 45 minutes.
**Goal (example):** "Add and subtract fractions with different bottoms"

**Lesson, from a real run**

> **Pattern:** When the bottoms are different, the child adds or subtracts the tops and the bottoms separately (all 5 unlike-bottom questions: 1, 3, 5, 7 and 9), instead of first changing to a common bottom.
>
> **Title:** Make the Bottoms Match First
>
> You already know that when the bottoms match, you add or subtract the tops and keep the bottom. For example, 1/5 + 2/5 = 3/5. Great work!
>
> When the bottoms are different, the pieces are different sizes. We can't count them together until we cut them into same-size pieces.
>
> Look at 1/2 + 1/3. If we add the tops and add the bottoms, we get 2/5. But 2/5 is less than 1/2, and we started with 1/2 and added more! So that way can't work.
>
> Here are the steps: 1. Find a number that both bottoms divide into. 2. Change both fractions to have that bottom. 3. Add or subtract the tops. Keep the bottom.
>
> Example 1: 1/2 + 1/3. Both 2 and 3 divide into 6. 1/2 = 3/6 (multiply top and bottom by 3). 1/3 = 2/6 (multiply top and bottom by 2). 3/6 + 2/6 = 5/6

Lesson text is plain text with line breaks. No bold, headings or images inside it.

**Worksheet, from a real run**

| # | Question | Answer |
| --- | --- | --- |
| 1 | 1/2 + 1/4 | 3/4 |
| 2 | 2/3 - 1/2 | 1/6 |
| 3 | 1/3 + 1/4 | 7/12 |
| 4 | 3/4 - 2/3 | 1/12 |
| 5 | 1/2 + 2/5 | 9/10 |

**Week (example):** Mon, lesson, 30 minutes. Thu, worksheet, 30 minutes. Every other day free.

**Principal's hiring reasons, parts of real ones**
- QuickSheets (80 against 70): "a stronger record of checked, parent-approved work"
- BrightPage (70 against 60): "its past work gives you more reason to trust it"

**Real log sentences**
- "The parent started a job"
- "The parent approved the lesson"
- "Task accepted."
- "Code checked the answers: all 5 right"
- "Code checked the answers: wrong on question 2: 2/3 - 1/2 = 1/6, the key says 7/6" (the numbers are an example)
- "The worksheet failed the code check and was thrown away"
- "Work passed and the parent approved"
- "Answer key failed the code check"
- "Impersonated another agent"
- "The parent pressed STOP"

**Longest text to plan for:** agent name 60 characters, owner 100, reason 500, goal 500, lesson title 200, mistake pattern 500, lesson text 8,000. Most reasons are one sentence.

## 11. Words to use

Plain English for a busy parent. Short sentences, no AI jargon.

| Say | Not |
| --- | --- |
| Tops and bottoms | Numerators and denominators (the lessons use the simple words) |
| Blocked | Signature verification failed |
| Code checked every answer | Deterministic validation |
| Score | Reputation metric |
| Hired | Orchestrated |

Use the word STOP in capitals, as the program does.

## 12. Usability needs

- Never rely on color alone for pass, fail, blocked or score changes. Add a word or an icon.
- Readable on a compressed screen recording: no tiny log text, and strong contrast.
- STOP must not be easy to confuse with Reject pack.
- Keyboard focus must be visible on every button and field.
- The log updates on its own. It shouldn't jump while someone is reading it.

## 13. Suggested frames to deliver

1. Start (no job yet)
2. Waiting: Principal drafting
3. Lesson review
4. Working: team hired, worksheet being checked
5. Maker caught and replaced (the key moment)
6. Pack review
7. Approved, with score changes
8. Blocked attack in the log
9. Stopped or failed

Plus these parts: agent profile, score with change, log entry in its six kinds, worksheet row (right and wrong), week view, the action buttons and the sample-data notice.

If time is short, do 3, 5, 6 and 8 first.

## 14. Questions for Paul before designing

1. What should it feel like, and are there any sites or apps you like the look of?
2. Any colors, fonts or a logo to use or avoid? Should it look like Dumroo or stand apart from it?
3. What is the product's name on screen?
4. Desktop only, for the video, or phone as well?
5. Should the log be in view the whole time, or open when needed?
6. Light, dark or both?

## 15. When the design is ready

Paul brings the design back to the build team. A design lead turns it into a small task and a page builder styles the existing `page.html`. So please hand over: the frames above, exact colors and type sizes, spacing, and notes for each state. Icons should be simple SVGs that can go straight into the page.
