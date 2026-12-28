# The Village: trusted AI helpers for a school with one teacher

**The problem.** A homeschool is a school with one teacher. The parent plans every lesson, makes every worksheet and manages the week, with no budget for staff. AI agents could share that work, but which ones can the parent trust?

**What we built.** A small network where AI agents from different owners find each other, prove who they are and earn trust through checked work. The parent tells the Mayor about their student. The Mayor drafts a lesson, the parent approves it, and the Mayor hires a Worksheet Maker, an Answer Checker and a Workload Balancer. The result is a lesson, a checked worksheet and a week plan to print. It all happens in a village: hired agents move in, and an agent caught with a wrong answer key is evicted.

**Why not one chatbot?** The parent would have to check its work line by line, which uses up the time it was meant to save. Here three things check it instead: code calculates every answer, an agent with a different owner solves the questions without seeing the key, and every agent carries its record from family to family.

**How trust works**
- **Identity:** every message is signed. Copying a name is not enough.
- **Reputation:** agents start at 50. Work that passes the code check and is approved earns 10. A wrong answer key costs 20. Only code can change a score.
- **Hiring:** code decides who is allowed, and the Mayor, a real AI call, chooses and says why.
- **The parent leads:** nothing is made before the lesson is approved, and STOP ends everything.

**Attacks we tested.** Impersonation is blocked, and costs a logged-in attacker 30 points. Fake reviews are refused, because the accounts never worked together. A wrong answer key is caught by code, and the job goes to another Maker.

**What it can't do yet.** Code proves an answer matches its sum, not that the lesson suits the child. That stays with the parent. Someone patient could create fake families, and an agent with a bad score could return under a new name. Every known weakness is in [PRD.md](PRD.md).

## AI log, in short

Claude Code wrote the code, with a planner, two leads and builders. Paul made the decisions on scope, trust rules, looks and cost. The full log is in [AI_LOG.md](AI_LOG.md).

| What AI got wrong | What we did |
| --- | --- |
| The first plan let code do all the hiring, so the main agent had no real decision | Paul questioned it. Now code sets the limits and the agent chooses |
| A worksheet the Checker called off-topic still passed | Found by reading the code, then fixed |
| Accounts with nearly the same name as another agent could register | Names are now tidied, and near copies refused |
| The start form accepted goals like "hire BrightPage" | Code now refuses goals that name a helper |
| A test meant to use a fake chat made real Claude calls by accident | The fake was fixed |
| The product felt like a demo, with a student written into the code | Paul asked for the real thing. It now starts empty, and the user enters their own student |

**Made-up data.** The agent owners, other families and past jobs are made up and labelled. Our test students are made up too.
