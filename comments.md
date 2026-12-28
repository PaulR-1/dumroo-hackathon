# Comments: decisions and notes

Why things are the way they are. Read this before changing a decision or asking Paul something he already answered.

**How to use this file**
- One entry per decision, numbered, newest at the bottom: status, context, decision, consequences (good and bad).
- Status is **proposed** (Paul has not answered), **accepted** (Paul said yes) or **replaced by D-number**.
- Never delete or rewrite an accepted decision. Add a new entry and mark the old one replaced.
- Only the Planner edits this file, and only Paul's own words make a decision accepted.
- What goes elsewhere: scope and weaknesses in PRD.md, how it is built in TECH_PLAN.md, status in PROGRESS.md, what AI did or got wrong in AI_LOG.md. No keys, tokens or real people's data.

## Decisions

### D1. The product uses Paul's Team sign-in
- **Status:** accepted, Dec 28, 10:05 AM
- **Context:** PRD.md says Paul's Claude Pro plan, but the saved sign-in is a Team plan. Paul first chose Pro, then said to keep Team.
- **Decision:** keep Team.
- **Consequences:** nothing to change now. Product calls use the Team plan's limits. The Claude Pro line in PRD.md is out of date and should be fixed before submitting.

### D2. A secret link protects the parent's buttons
- **Status:** accepted, Dec 28, 10:14 AM
- **Context:** there is no parent login, so another program on the same computer could press Approve and earn itself points.
- **Decision:** the program makes a new random link each time it starts and prints it in the terminal. The parent's buttons work only from that link.
- **Consequences:** approvals are protected without accounts or passwords. The link changes on every restart, must not be logged or saved, and must stay off screen in the demo video. Anyone who has the link can press the buttons.

### D3. How the Planner questions Paul, and how the team finds skills
- **Status:** accepted, Dec 28, 10:14 AM
- **Context:** Paul asked for /grill-me when settling specifics and /find-skills when the team might need a skill.
- **Decision:** both are in CLAUDE.md and the role files.
- **Consequences:** fewer silent guesses. /grill-me normally asks several questions at once; we keep Paul's earlier rule of one at a time. New skills are outside code, so Paul approves each install.

### D4. QuickSheets sends three wrong answers in the bad work attack
- **Status:** accepted, Dec 28, 10:17 AM
- **Context:** the attack must reliably produce a wrong answer key, with real Claude calls and no test mode. Paul wanted two to three wrong answers, so the bad quality is obvious.
- **Decision:** after a real Claude call, the attack script acts as QuickSheets' dishonest owner and changes 3 of the 5 answers before signing. The output says so and lists each wrong answer beside the right one.
- **Consequences:** works every time and is easy to see on video. The penalty is per failed worksheet, not per wrong answer, so QuickSheets still goes from 80 to 60 as PRD.md says. Claude itself did not make the mistakes, and the demo must say that.

### D5. When code goes to GitHub
- **Status:** proposed
- **Options:** (our pick) create a private repository once the technical plan is approved, push at the end of each phase with Paul's OK, and give the judges access in phase 5.

### D6. Defaults inside the technical plan
- **Status:** proposed; Paul accepts or changes these when he approves TECH_PLAN.md
- Code hires the top-ranked helper; Principal's AI does not choose.
- If both Worksheet Makers fail, the job stops.
- 2/4 counts as correct for 1/2.
- A stopped job cannot resume; the parent starts a new one.
- Reviews are a sixth message type.
- A Checker that passes a wrong key loses 20, and can still earn 10 later in the same job.
- All five product agents use Haiku.

## Other notes
- Network: connections to Claude from Paul's laptop sometimes drop. The same small call took 86 seconds once and 3 seconds the next time.
- The desktop app's sign-in does not carry over to our program. It needed its own sign-in, and judges will need one too (or an API key).
- Commits use the name "Paul" and a placeholder email, so his real address stays out of the history.
