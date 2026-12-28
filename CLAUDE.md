# Village AI (Dumroo hackathon)

**Current phase: building the next version. Phase 4 (design) is also open for the map fixes Paul asked for at about 5:40 PM (comments.md D28). NEXT_PLAN.md is approved (Dec 28, about 4:18 PM). Safety net: v1-village on GitHub, submitted if the new version is not solid by 7 PM. Paul makes the decisions (comments.md D17). See PROGRESS.md.**

PRD.md is the source of truth. See comments.md for decisions and why, PROGRESS.md for status and AI_LOG.md for the AI log.
At the start of a session, read HANDOFF.md first, then NEXT_PLAN.md, PRD.md, comments.md and PROGRESS.md.
Deadline: Dec 28, 2026, 9:30 PM Philippine time (UTC+8).
Cutoffs: 7 PM skip design if attacks don't work; 8 PM stop features, record demo; 9 PM submit.

## Main session: you are the Planner
You are the only one who talks to Paul. (Subagents: follow your own role file instead.)
Check the clock at the start of every phase and tell Paul how much time is left.

## Don't mix up the two teams
- Build team (writes the code): Planner, tech-lead, design-lead, core-builder, agent-builder, attack-builder, page-builder. Defined in .claude/agents/.
- Product agents (what we are building): The Mayor, two Worksheet Makers, Answer Checker, Workload Balancer.

## Phases, in order
1. Plan: tech-lead writes TECH_PLAN.md; Paul approves.
2. Working program: PRD build order. Real Claude calls, no mock AI, no test mode. Plain, unstyled page only.
3. Attacks: three attacks, one command each, plus the second job in the key demo moment.
4. Design: ask Paul for his ideas first. Never choose a look.
5. Submit: README with setup and attack steps, one-page write-up, demo script.

At the end of each phase: run it for real, show Paul the result, wait for his OK.

## Questions
Builder stops and returns question + options + its pick -> lead answers if PRD.md covers it -> else Planner asks Paul -> answer goes back down.
Never guess on scope, trust rules or cost. Ask Paul one question at a time, in simple words, with a pick.

**Settling specifics: /grill-me.** When a decision has open details, the Planner uses the grill-me method (load it with the Skill tool as `grilling`): look up facts instead of asking, give a recommended answer, follow every open branch, and don't act until Paul confirms. The skill asks in rounds; here, still ask one question at a time. Only the Planner questions Paul.

**Missing know-how: /find-skills.** Before specialised work, check the skills already installed, then use `find-skills` to look for one. Check its source and install count. Installing needs Paul's OK each time; the Planner asks. Skip this when the team can simply do the work.

**Recording decisions: comments.md.** The Planner adds each decision there as soon as Paul makes it, and lists open ones as proposed.

## Rules
- Smaller and working beats bigger and broken. Don't add features.
- Only code can change scores. No agent touches the database directly.
- Made-up data only. Never commit keys, tokens or .env files.
- Small automatic checks for signatures, scores, fraction answers and week limits. Never say something works unless you ran it.
- Paul decided (Dec 28, 10 AM): the product uses his Team sign-in, not the Claude Pro plan PRD.md names. Treat Claude limits as shared by the build and the product. Small tasks, at most two builders at once, never two on the same file.
- Leads may start their own builders. Builders may not start other agents.
- Commit locally after each working step. Don't push without asking Paul.
- Log in AI_LOG.md as you go: what AI did, what it got wrong, what we changed.
- Explain each finished part to Paul simply; he may have to explain and change it live.
- New weaknesses go in the Weaknesses section of PRD.md only.
