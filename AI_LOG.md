# AI log

| When (PH time, Dec 28) | What AI did | What it got wrong | What we changed |
| --- | --- | --- | --- |
| 9:50 AM | Planner read the PRD and wrote the build team's role files | Nothing found yet | - |
| 9:52 AM | Planner wrote checks/claude_call.py, one real Agent SDK call | The call failed: "Not logged in". The desktop app's sign-in does not carry over to a program run on its own | Stopped before planning. Paul needs to sign in once with the SDK's own Claude Code |
| 10:00 AM | Planner retested after Paul's sign-in, then checked the network | Sign-in had not saved (ECONNRESET). Connections to Claude mostly reset on IPv6 and timed out on IPv4; Google and Cloudflare also reset at times on IPv6 | Asked Paul to try a phone hotspot, then sign in again |
| 10:04 AM | Planner reran the real Claude call after Paul signed in again | Passed twice, in 86 and 3 seconds; the network still drops connections. The sign-in reports a Team plan, while PRD.md says Claude Pro | Tech-lead told to plan timeouts and network retries. Asked Paul about the account |
| 10:08 AM | Tech-lead wrote TECH_PLAN.md; Planner reviewed it against PRD.md | Its first draft let attacks reset the main data, which would have erased a normal job. The PRD flow could also blame the Balancer for a week too small to fit the work. The plan is still longer than the two-page limit | Attacks get their own data folder; a week that cannot fit is refused at the start; trim the plan once Paul's answers are in |
| 10:28 AM | Tech-lead added Paul's answers and cut TECH_PLAN.md from about 1,800 to 1,330 words | The earlier draft never said how to keep the secret link's code out of the server log. The first page count was wrong because its renderer drew tables too large | The code sits after # in the link and travels in a header. Now two A4 pages at 19 mm margins |
| 10:32 AM | Planner tested Opus and Sonnet with one small real call each; both passed | The plan had code do all the hiring, which left Principal with no real decision. Paul questioned it | Models set per agent (D7); Paul is choosing who decides hiring (D8) |
| 10:36 AM | Planner updated PRD.md, TECH_PLAN.md and comments.md for hiring | The Planner suggested letting Principal's AI decide alone | Paul rejected that: Principal suggests, the parent makes the final decision (D8) |
| 10:42 AM | Planner changed hiring in PRD.md, TECH_PLAN.md and comments.md again | - | Paul corrected his earlier answer: code sets the limits, Principal makes the hire (D9) |
