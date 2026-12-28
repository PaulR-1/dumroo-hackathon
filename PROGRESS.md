# Progress

| Phase | Status |
| --- | --- |
| 1. Plan | Done, approved 10:46 AM |
| 2. Working program | Built and run for real at 11:52 AM; waiting for Paul's OK |
| 3. Attacks | Not started |
| 4. Design | Not started |
| 5. Submit | Not started |

## Done
- 9:49 AM: PRD read; ANTHROPIC_API_KEY confirmed not set (process, user, machine)
- Build team files, CLAUDE.md, AI_LOG.md created
- Claude Agent SDK 0.2.205 installed in .venv
- 10:04 AM: checks/claude_call.py passes (real call, JSON back, built-in tools off, no API key)
- 10:08 AM: TECH_PLAN.md drafted and reviewed; not approved
- 10:14 AM: Paul chose the secret link for the parent's buttons; comments.md created
- 10:17 AM: Paul chose three wrong answers for the bad work attack
- 10:46 AM: Paul approved TECH_PLAN.md
- 10:49 AM: private GitHub repository created, planning work uploaded (D5)
- 10:58 AM: steps 1a, 1b and 2 committed; Planner read the code and reran all four checks at 10:59 AM, all PASS

- 11:23 AM: steps 3a, 3b, 4a and 4b committed. A real job went from goal to a checked worksheet in 151 s. Planner read the code and reran the 8 checks that don't call Claude at 11:25 AM, all PASS

- 11:48 AM: both fixes and steps 5a and 5b committed. Planner read the code; all 9 checks that don't call Claude PASS
- 11:52 AM: step 6, run by the Planner in the browser. Job 10: goal to approved pack, 5 Claude calls, parent's lesson edit reached the Maker, QuickSheets 80 to 90, Balancer 70 to 80, Checker 100 (the cap). Job 11: STOP while QuickSheets was writing; nothing new in the log for 20 s and no Claude process left

## Now
- Waiting for Paul's OK on phase 2, then: upload to GitHub, start phase 3 (attacks)
- Proposed to Paul: cut the Claude time limit from 120 to 45 seconds, because one hire hung for 120 s
- Not tested with real Claude yet: a wrong key (comes with the bad work attack), an off-lesson worksheet, a week redo, a real usage limit
- Before recording the demo: run python reset.py so the scores start fresh
- README must say: only a saved Claude sign-in or ANTHROPIC_API_KEY works; other Claude variables are removed
