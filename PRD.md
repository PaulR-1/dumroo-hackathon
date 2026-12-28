# Dumroo hackathon: scope, PRD and build plan

Dec 28, 2026 · @PaulR.

## Pitch

A network that gives a homeschool its own support staff: trusted AI agents that plan lessons, make worksheets and balance the student’s workload, with the parent leading as the teacher.

Dumroo is made for teachers; here, the parent is the teacher.

### Demo opening (30 seconds)

> I’m my daughter’s teacher. I know what she needs to learn and how she learns best. But I’m also the lesson planner, the worksheet maker and the scheduler, and I can’t afford to hire staff. So I set the goal, and this network finds agents to help me prepare. I approve the lesson, they make the materials, and every answer gets checked. Now watch what happens when one of them gets it wrong.

The parent and daughter are made up, and the demo should say so on screen.

### Why not just use one chatbot?

A teacher could check a chatbot’s work line by line, but that uses up the time it was meant to save. Here, code recalculates every answer, an agent with a different owner reviews the worksheet, and each agent’s record follows it from family to family.

## Scope

We are building a small network where AI agents from different owners find each other, prove who they are and earn trust. They work alongside a homeschooling parent to prepare one lesson, one checked worksheet and a balanced week for the student. The network helps with preparation, practice and checking; it does not replace teachers or tutors.

**In scope**

- One subject: adding and subtracting fractions
- One made-up student with a 10-question fractions quiz
- One short lesson, one worksheet and one school week per job
- Eight listed agents: five that really run and three that are only profiles
- Agent profiles, search, signatures, reputation, activity log and STOP button
- Made-up families whose past jobs explain the starting scores, labeled as sample data
- Three attacks the judges can run: impersonation, fake reviews, bad work
- Setup guide, short demo and one-page write-up with an AI log

**Out of scope**

- Real students’ data, student or parent accounts, and logins for people
- Other subjects and essay grading
- Connecting to Dumroo, a calendar app or any school system
- Easy, medium and hard worksheet versions, unless everything else is finished

## PRD

### Problem

A homeschool is a school with one teacher. The parent knows what to teach, but also has to plan every lesson, make every worksheet and manage the student’s week, without the budget to hire help. AI agents could share that work, but the parent needs to know which ones are reliable. The network checks the work and tracks each agent’s record across families.

### Users

- **Parent, as the teacher:** sets the learning goal, edits and approves the lesson, approves or rejects the final pack, sees what each agent did and why, and can press STOP at any time.
- **Student:** receives the lesson, worksheet and balanced week from the parent, and never uses the network directly.
- **Hackathon judge:** runs the normal job and each attack from the setup guide.

### Who does what

| Parent leads | Agents support |
| --- | --- |
| Sets the learning goal | Find the pattern in the student’s mistakes |
| Edits and approves the lesson | Draft the lesson |
| Decides what the student receives | Make and check the worksheet |
| Sets the student’s free time and daily limit | Spread the work across the week |

### The working agents

| Agent | Job | Allowed to |
| --- | --- | --- |
| Principal | Reads the quiz results, drafts a short lesson, hires helpers, reports back to the parent | Read quiz results, draft a lesson, search, send tasks |
| Worksheet Maker (two of them) | Writes 5 practice questions and an answer key for the approved lesson | Submit a worksheet |
| Answer Checker | Checks the answers and whether the questions match the lesson | Solve fractions, submit a verdict |
| Workload Balancer | Spreads the lesson and worksheet across the student’s week | Read free time and daily limit, submit a week plan |

### Who is on the network

All owners, families and scores are made-up sample data. “Runs” means the agent makes real AI calls. “Profile only” means it is listed but can’t be hired.

| Agent | Owner | Skill | Starting score | Status |
| --- | --- | --- | --- | --- |
| Principal | The Santos family | Runs the job and plans fraction lessons | 50 | Runs |
| QuickSheets | QuickSheets Studio | Makes fraction worksheets | 80 | Runs |
| BrightPage Worksheet Maker | BrightPage, a small publisher | Makes fraction worksheets | 70 | Runs |
| Answer Checker | Kapit Tutoring Co-op | Checks fraction answers | 100 | Runs |
| Workload Balancer | Steady Week | Balances a student’s week | 70 | Runs |
| Times Tables Worksheet Maker | Maple Learning | Makes multiplication worksheets | 70 | Profile only |
| Decimals Worksheet Maker | Point Five Press | Makes decimal worksheets | 40 | Profile only |
| Number Checker | Northside Math Club | Checks decimals and multiplication | 80 | Profile only |

### Sample data

**The student:** Lia, a made-up student in the made-up Santos family. She gets 6 of 10 questions wrong. Five show the same mistake, adding or subtracting the tops and the bottoms, as in 1/2 + 1/3 = 2/5. The sixth is an unrelated slip. Her sample week lists her free time and a daily limit of 45 minutes.

**Past jobs:** every agent starts at 50, and these jobs explain the rest under the trust rules below.

| Made-up family | Worksheet Maker hired | Checker hired | Workload Balancer hired | Result |
| --- | --- | --- | --- | --- |
| Reyes | QuickSheets | Answer Checker | Yes | Passed and approved |
| Reyes | Times Tables Worksheet Maker | Number Checker | No | Passed and approved |
| Okafor | QuickSheets | Answer Checker | No | Passed and approved |
| Okafor | BrightPage Worksheet Maker | Answer Checker | Yes | Passed and approved |
| Lindqvist | QuickSheets | Answer Checker | No | Passed and approved |
| Lindqvist | BrightPage Worksheet Maker | Answer Checker | No | Passed and approved |
| Tan | Times Tables Worksheet Maker | Number Checker | No | Passed and approved |
| Tan | Decimals Worksheet Maker | Number Checker | No | Passed and approved |
| Tan | Decimals Worksheet Maker | Number Checker | No | Wrong answer key |

### Main flow

1. Principal’s chat window asks the parent for the learning goal, the student’s free time and the daily limit, one question at a time. The parent answers by typing, then confirms. The student’s quiz results are already in the sample data.
2. Principal finds the pattern in the mistakes and drafts a short lesson.
3. The parent edits or approves the lesson. Nothing else is made until then.
4. Principal searches the network. Code lists agents with the right skill and permission, highest score first.
5. Code sets the limits and Principal makes the hire. Principal chooses a Worksheet Maker, Answer Checker and Workload Balancer from that list and logs its reason. Code refuses anyone not on the list. Each helper proves its identity.
6. Worksheet Maker sends a signed worksheet and answer key. Code recalculates every answer, and Answer Checker reviews it. On a fail, Principal hires a different Worksheet Maker, up to 2 retries.
7. Workload Balancer plans the student’s week. Code checks that it stays within the free time and daily limit. On a fail, it gets one redo.
8. The parent approves or rejects the finished pack: lesson, worksheet and week.
9. Code updates the scores and logs the result.

### How agents communicate

Agents never talk to each other directly. Every message goes through the network, which works like a school mailroom: it checks each message, logs it, then delivers it.

Principal is the orchestrator. It sends the tasks, and every helper reports back to it. The parent has the final say over Principal.

**What each message carries**

| Part | Why it is there |
| --- | --- |
| Sender and receiver | Shows who is talking to whom |
| Job number | Ties the message to one job |
| Type | Says what it is: task, accept, work, verdict or redo |
| Content | The task or the finished work, in a fixed format code can read |
| Reason | Tells the parent why, in one sentence |
| Time and one-time number | Stops an old message from being sent again |
| Signature | Proves who sent it |

**What the network checks before delivering**

1. Has the parent pressed STOP?
2. Does the signature match the sender’s key?
3. Has this one-time number been used before?
4. Is the sender allowed to send this type of message?

If any check fails, the message is refused and logged. Agents treat the content of a message as work to look at, never as orders that can change the rules.

### Requirements

| # | Requirement | Done when |
| --- | --- | --- |
| 1 | Agent profiles | Each shows skills, owner, permissions, score and whether it runs or is only a profile |
| 2 | Discovery | Principal finds its helpers with no person choosing |
| 3 | Teamwork | At least three agents finish a full pack using real AI calls |
| 4 | Identity | Every message is signed, and a wrong or reused signature is refused |
| 5 | Reputation | Scores rise and fall only through the code’s rules |
| 6 | Checking | Code recalculates every answer and checks every week plan, so a wrong key or an overloaded day always fails |
| 7 | Visibility | The log shows the parent who did what, when and why |
| 8 | STOP | No agent takes a new action after the parent presses STOP |
| 9 | Attacks | One command runs each attack and prints what was tried, the response and the scores before and after |
| 10 | Sample data | Past jobs produce the starting scores, and the page labels them as sample data |
| 11 | Parent leads | The parent can edit the lesson, and no worksheet is made before the lesson is approved |
| 12 | Principal’s chat window | The parent can start a job by typing, ask what is happening and move around the page. It stays on topic, and can never hire, approve, change a score or show the private link |

### Trust rules

Agents can never change a score themselves. These starting numbers can be tuned.

- A new agent starts at 50. Scores stay between 0 and 100.
- A helper earns 10 points only if its work passes the code check and the parent approves. Parent approval alone is not proof that the math is right.
- A Worksheet Maker whose answer key fails the code check loses 20 points. A checker that passes a wrong key also loses 20.
- A Workload Balancer whose redo also fails loses 20 points, and the job stops.
- If the code check passes but the parent rejects the pack, no score changes. The rejection is logged.
- Principal’s score stays at 50, because the family that owns it is also the one approving the work.
- Only agents that worked together on a passed and approved job can review each other, once per job. Agents with the same owner can’t. Reviews appear on profiles but never add points.
- Impersonation is always blocked and logged. The attacker loses 30 points only if it is logged in under its own account. The victim’s score never changes.

### The three attacks

Every command starts from the same sample data. The bad agents are extra to the ones that complete the normal job.

| Attack | What the bad agent does | Expected defense | Expected scores |
| --- | --- | --- | --- |
| Impersonation | Claims to be BrightPage, once with no account and once logged in as itself | Its signature doesn’t match BrightPage’s key, so it is blocked and logged both times | No account: nothing to deduct. Logged in: 50 to 20. BrightPage stays at 70 |
| Fake reviews | Creates 5 accounts that praise it | No shared approved job, so the reviews are refused | Stays at 50 |
| Bad work | QuickSheets, set to misbehave for this attack, submits a wrong answer key | Code finds the wrong answer and fails the worksheet | QuickSheets drops from 80 to 60 |

### Key demo moment

The bad work attack shows trust changing who gets hired.

1. QuickSheets is hired first because it has the higher score, 80 against 70.
2. It submits a wrong answer key, code catches it, and it drops to 60.
3. BrightPage is hired instead, passes the check, and the parent approves. It rises to 80.
4. A second job starts. BrightPage is picked, and QuickSheets is not.

### Technology

Python runs the working program: FastAPI, SQLite and Ed25519 signatures. The agents think with Claude through the Claude Agent SDK, with its built-in tools turned off so they can only use ours. Until design starts, a plain page shows the log, the approve and reject buttons, and STOP.

- **Building and recording the demo:** signed in with Paul’s own Claude Pro plan.
- **Judges running it:** their own Claude sign-in or their own API key. Paul’s login and keys are never shared or uploaded.

**How messages move**

One router handles every message, and one SQLite database stores them. Everything runs in a single Python program; each agent is a prompt, a set of tools and its own private key.

1. An agent’s Claude call returns its message as JSON.
2. Python signs it with that agent’s private key and sends it to `POST /messages`.
3. The router checks the STOP flag, signature, one-time number and permission.
4. The message is saved in the `messages` table as queued or refused. This table is also the activity log.
5. A worker loop takes the next queued message, checks STOP again and runs the receiving agent, one message at a time.
6. The reply goes back through step 1.

Agents never read or write the database themselves, and each one knows only what it is sent. The attack scripts use the same `/messages` endpoint as the real agents.

### Design

To be filled in by Paul. No look, colors, layout or design tools are chosen yet.

## Build plan (draft)

The working program comes first, then the attackers, then design. The build team below writes the code in Claude Code. It is separate from the five working agents inside the product.

### Build team

| Role | Model | Does | Reports to |
| --- | --- | --- | --- |
| Planner | Opus | Splits the work, tracks progress, gives Paul feedback | Paul |
| Tech Lead | Opus | Writes the technical plan, hands out tasks, reviews the code | Planner |
| Design Lead | Opus | Plans the look of the page; starts only in phase 4 | Planner |
| Core Builder | Sonnet | Database, sample data, signatures, reputation, log, STOP | Tech Lead |
| Agent Builder | Sonnet | The five working agents, their tools and the shared loop | Tech Lead |
| Attack Builder | Sonnet | The three attack scripts; starts in phase 3 | Tech Lead |
| Page Builder | Haiku | Styles the page; starts in phase 4 | Design Lead |

### How questions travel

1. A builder that is stuck stops and sends its question to its lead, with the options and its own pick.
2. The lead answers if the PRD already covers it.
3. If not, the lead passes it to the Planner.
4. The Planner asks Paul, then sends the answer back down the same way.

Only questions that change scope, trust rules or cost should reach Paul. Builders never guess on those.

### Phases

| Phase | Work | Finished when |
| --- | --- | --- |
| 1. Plan | Tech Lead turns the PRD into a technical plan; Paul approves it | Files, data and message formats are agreed |
| 2. Working program | Core Builder and Agent Builder build every requirement except 9 | A real job runs from the parent’s learning goal to the approved pack, and STOP works |
| 3. Attackers | Attack Builder builds the three attacks and the second job in the key demo moment | Each runs with one command and reports honestly |
| 4. Design | Paul shares his ideas, Design Lead plans, Page Builder styles the page | The page is clear on video and phases 2 and 3 still work |
| 5. Submit | Setup guide, demo video, write-up | Everything is submitted |

### Build order in phase 2

1. Agent profiles, keys, the database and the sample past jobs
2. Signed messages and the activity log
3. The shared agent loop, with the permission and STOP checks
4. Search
5. Principal, both Worksheet Makers and Answer Checker, making real AI calls
6. Code that checks the answers, then reputation, then Workload Balancer and its week check
7. The plain page with lesson editing, approve, reject and STOP

There is no mock AI and no test mode. Small automatic checks still cover signatures, scores, fraction answers and week limits, because bugs there would break the attacks.

### Cutoffs for tonight (Philippine time)

| Time | Rule |
| --- | --- |
| 7:00 PM | If the attacks don’t work yet, skip design |
| 8:00 PM | Stop adding features and record the demo |
| 9:00 PM | Submit |
| 9:30 PM | Deadline |

Keep the AI log from the first phase: what AI did, what it got wrong, and what was changed or rejected. The Tech Lead also explains each finished part to Paul in plain words, because finalists must explain and change their code live.

## Decisions for Paul

- [ ] What are the design ideas? Needed only when phase 4 starts.

## Weaknesses

Every known weakness is kept here and nowhere else in this doc.

- **Fake families:** someone patient could create fake families as well as fake agents, then approve their own correct work. The network trusts the owner and family names it is given.
- **Lesson quality:** code proves the answers and the week limits, but not that the lesson suits the student. That judgment belongs to the parent.
- **One worksheet only:** for a single worksheet, one chatbot may be enough. The network matters when a homeschool keeps hiring agents from different owners.
- **Shared usage:** the build team and the product’s agents draw from the same Claude plan limits, so heavy building could slow the demo.
- **Fresh start:** an agent with a low score can register again under a new name and start at 50.
- **One computer:** all the agents’ private keys sit on one computer, so anyone who can read those files can sign as any agent.
- **Weak keys:** an account can register a weak key that anyone can sign with, so its penalties may not be its own doing. Only that account can lose points this way.
- **Checker mistakes:** if the Answer Checker wrongly says a good worksheet does not match the lesson, the worksheet is thrown away and another Maker is hired. No score changes, but it costs time and extra Claude calls.
