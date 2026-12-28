# Progress

| Phase | Status |
| --- | --- |
| 1. Plan | Done, approved 10:46 AM |
| 2. Working program | Done, accepted 11:57 AM |
| 3. Attacks | Done, accepted 12:28 PM, uploaded |
| 4. Design | Done. Paul approved the animals and sounds; he saw the new map and has not commented on it |
| 5. Submit | README, write-up and demo script ready; video and submission left |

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
- 3:34 PM: Paul's fixes tested for real and pushed to GitHub, marked v1-village (eebaa6b). This is the version to come back to

## Now
- About 4:18 PM: Paul approved the updated NEXT_PLAN.md. PRD.md updated. tech-lead starts steps 1 and 2
- Safety net: if the next version is not solid by 7 PM, submit v1-village
- 4:50 PM: steps 1 and 2 done (44b7631). Kai: full real job, 5 calls, QuickSheets 80 to 90, forget works. `attack.py demo`: 11 calls, "same as the PRD". 11 checks PASS. Steps 3 and 4 in progress
- 5:20 PM: steps 3 and 4 done (974c8ca). Mira: Setup to four PDFs with real Claude, all correct. One hire hung 45 s and retried by itself. Steps 5 and 6 in progress; uploads dropped if not working by 6:20
- 5:52 PM: steps 5 and 6 tested by the Planner on b4adf61 with real Claude. Kai: PDF notes, lesson, 5 right answers, live progress bars, pack, 4 downloads by button, STOP in a second job (0 new log rows in 12 s), no page errors. `attack.py demo`: "same as the PRD", 11 calls. Map fixes done and checked at 5:55 PM (ed96266, 7dbea74, 50cb266)
- 6:20 PM: sounds approved by Paul and locked; sheep and ducks in (fe20b72); all 14 checks without Claude PASS on fe20b72. Final test on hold until Paul's questions are done. tech-lead adds an API key option to Setup (D29)
- **6:38 PM: FINAL TEST PASSED on 49ac128** (only documents and one check's time limit changed after it). 15 checks without Claude PASS. Kai: Setup, PDF notes, 5 right answers, bars, 4 downloads, STOP. Mira: pasted notes, 5 right answers, 4 downloads, forgotten with nothing left in the data files. impersonation, reviews, badwork (5 calls) and demo (11 calls): all "same as the PRD"
- Not tested: a real API key, a computer with no Claude account, printing on paper, the Checker disagreeing with real Claude, browsers other than Chrome
- 6:40 PM: fresh install from nothing works (install, start, page opens). Paul said to upload after the final test; marked v2-village
- Next: record the video, give judges access, submit
- README.md, WRITEUP.md and DEMO_SCRIPT.md are drafts for the new version; check every line in step 7. If we submit v1-village, its README is the old one (see commit 0a86b17)
- Design notes (D20) wait. Before recording: python reset.py, and pause OneDrive
- Cutoffs: 8 PM stop features and record, 9 PM submit, 9:30 PM deadline
