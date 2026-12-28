# Progress

| Phase | Status |
| --- | --- |
| 1. Plan | Done, approved 10:46 AM |
| 2. Working program | Done, accepted 11:57 AM |
| 3. Attacks | Done, accepted 12:28 PM, uploaded |
| 4. Design | In progress (started 12:28 PM) |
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

- 12:15 PM: D11 and steps 7 and 8 committed (attack.py)
- 12:18 PM: Planner ran all four commands: impersonation, reviews, badwork (5 Claude calls) and demo (10 Claude calls, 63 s). All "same as the PRD", exit 0. The 9 checks that don't call Claude PASS

## Now
- Phase 4 steps: (1) Planner reads the Figma file and saves screenshots and exact values for the team, (2) design-lead writes a short DESIGN_PLAN.md, (3) page-builder on Sonnet styles page.html, (4) Planner tests a real job, STOP and the page checks in the browser, (5) commit and upload
- Phase 5 steps: README.md (setup and attack steps), WRITEUP.md (one page with the AI log), DEMO_SCRIPT.md, then a last full test, commit and upload
- Not tested with real Claude yet: an off-lesson worksheet, a week redo, a real usage limit. Not tested in attack.py: a real Ctrl+C, a network drop
- Before recording the demo: run python reset.py so the normal program's scores start fresh. attack.py always starts fresh by itself
- README must say: only a saved Claude sign-in or ANTHROPIC_API_KEY works; other Claude variables are removed. Attacks run as .venv\Scripts\python.exe attack.py <name>
- Learn for the live part: router.py and the short attack functions in attack.py
- The normal program may still be running on port 8000 from the app's preview (launch.json name "dumroo")

## For Paul when he is back
- Check the design and the write-up
- Record the video, give the judges access, and submit (cutoffs: 8 PM record, 9 PM submit, 9:30 PM deadline)
