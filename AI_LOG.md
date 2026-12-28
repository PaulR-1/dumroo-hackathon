# AI log

| When (PH time, Dec 28) | What AI did | What it got wrong | What we changed |
| --- | --- | --- | --- |
| 9:50 AM | Planner read the PRD and wrote the build team's role files | Nothing found yet | - |
| 9:52 AM | Planner wrote checks/claude_call.py, one real Agent SDK call | The call failed: "Not logged in". The desktop app's sign-in does not carry over to a program run on its own | Stopped before planning. Paul needs to sign in once with the SDK's own Claude Code |
| 10:00 AM | Planner retested after Paul's sign-in, then checked the network | Sign-in had not saved (ECONNRESET). Connections to Claude mostly reset on IPv6 and timed out on IPv4; Google and Cloudflare also reset at times on IPv6 | Asked Paul to try a phone hotspot, then sign in again |
