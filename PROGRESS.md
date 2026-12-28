# Progress

| Phase | Status |
| --- | --- |
| 1. Plan | Done, approved 10:46 AM |
| 2. Working program | In progress (started 10:46 AM) |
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

## Now
- Two fixes first: a worksheet the Checker says does not match the lesson must fail; the Checker should solve all 5 sums in one tool call
- Then steps 5a and 5b (tech-lead with agent-builder and core-builder), then step 6
- Speed: hiring took 51 s and checking 80 s in one job; one Checker call hung for 120 s and passed on retry
- Not tested with real Claude yet: a wrong key, both Makers failing, STOP during a hire, worksheet or check call, a real usage limit
- README must say: only a saved Claude sign-in or ANTHROPIC_API_KEY works; other Claude variables are removed
- Next upload to GitHub: end of phase 2, ask Paul first
