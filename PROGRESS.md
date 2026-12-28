# Progress

| Phase | Status |
| --- | --- |
| 1. Plan | Done, approved 10:46 AM |
| 2. Working program | Done, accepted 11:57 AM |
| 3. Attacks | Done, accepted 12:28 PM, uploaded |
| 4. Design | Built and run for real at 2:09 PM; waiting for Paul's OK |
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

- 12:39 PM: Figma design, fonts and a spec saved in design/ and fonts/; attack.py now waits for Enter before closing its page

- 1:05 PM: Principal's chat window built and committed. Planner read the code and reran 10 checks that don't call Claude, all PASS. The start form now also refuses goals that name a helper
- 1:06 PM: Paul stopped the Planner's own full test of the chat. No program is running

- 1:10 PM: Village concept accepted; CONCEPT.md, town hall drawing and samples made
- 1:12 PM: Principal renamed to the Mayor in code and plans; 10 checks and the two no-Claude attacks PASS. Not run with real Claude since the rename
- 1:28 PM: the Mayor's chat tested with real Claude on a separate copy: a job started by typing and keyboard only, 5 job calls, approved, QuickSheets 80 to 90, Balancer 70 to 80. 8 attempts to misuse it failed and nothing changed. After STOP it only follows simple commands. Without the private link it refuses
- 2:04 PM: the Village page built by design-lead with two page-builders on Sonnet (page.html and page/)
- 2:09 PM: Planner ran it for real in the browser: a job typed to the Mayor, lesson approved in the Town Hall, three agents moved in, pack approved (5 calls); and attack.py demo on its own page: QuickSheets evicted, BrightPage hired, then chosen again in job two (10 calls, "same as the PRD"). 10 checks PASS. Four small layout problems fixed

## Now
- 2:58 PM: Paul tried it. Fixing his list now (D21), then test, then push and tag a version to come back to
- After the push: write one whole plan for D22 to D25 and settle it with Paul, then build in the order in D25
- The plan includes an MD file with two made-up student profiles in different grades for Paul to type in
- Design improvements are noted in comments.md D20; not started, Paul will add to them
- After his OK on phase 4: upload to GitHub, start phase 5
- Phase 5: README.md (draft exists, needs the Village, the chat and new files), WRITEUP.md (one page with the AI log), DEMO_SCRIPT.md, a last full test
- Before recording: stop the program, run python reset.py, start it again, so the village starts empty and scores are 80 and 70
- PRD.md still says Claude Pro and page-builder on Haiku; fix before submitting
- Not tested with real Claude: an off-lesson worksheet, a week redo, a real usage limit, an evicted agent hired again. Not tested: browsers other than Chrome and Edge
- Cutoffs: 8 PM stop features and record, 9 PM submit, 9:30 PM deadline
