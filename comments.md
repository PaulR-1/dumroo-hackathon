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

### D5. Private GitHub repository
- **Status:** replaced by D32 (accepted Dec 28, 10:49 AM)
- **Decision:** the code lives in a private repository, https://github.com/PaulR-1/dumroo-hackathon. Upload at the end of each phase, with Paul's OK each time. Give the judges access in phase 5.
- **Consequences:** the work is backed up off the laptop. Every commit is scanned for keys and private data before an upload. Paul still has to give judges access or make it public before submitting.

### D6. Defaults inside the technical plan
- **Status:** accepted, Dec 28, 10:46 AM, when Paul approved TECH_PLAN.md
- Hiring moved to D9.
- Both Makers failing moved to D10.
- 2/4 counts as correct for 1/2.
- A stopped job cannot resume; the parent starts a new one.
- Reviews are a sixth message type.
- A Checker that passes a wrong key loses 20, and can still earn 10 later in the same job.
- Models moved to D7.

### D7. Which Claude model each product agent uses
- **Status:** accepted, Dec 28, 10:30 AM
- **Context:** the plan used Haiku for all five. Paul said Principal can use Opus and the complicated agents can use Sonnet.
- **Decision:** Principal uses Opus. The two Worksheet Makers and the Answer Checker use Sonnet. The Planner kept the Workload Balancer on Haiku, because code fully checks its simple task and it gets one redo.
- **Consequences:** better lessons and checking, but more of the shared Claude limits per job. One small real call each passed on Opus (9.6 s) and Sonnet (8.4 s); full lessons and worksheets are not tested yet.

### D8. Principal suggests the team, the parent makes the final decision
- **Status:** replaced by D9 (accepted Dec 28, 10:36 AM)
- **Context:** the draft plan had code hire the top-ranked helper. Paul asked whether the agent should decide, then chose to add a human element.
- **Decision:** code lists the eligible agents by score. Principal's AI suggests a team with a reason. The parent approves it or swaps in another agent from the list. Nobody is hired before that. The same applies to a replacement after a failed worksheet.
- **Consequences:** a real agent suggestion and a real human decision, both in the log. One more parent click and one more Opus call per job (5 calls in a normal job), and 3 more calls for each replacement. PRD.md was updated in the main flow, requirement 2, the parent's role and the key demo moment. Requirement 2 used to say "no person choosing", so check this against the official hackathon rules.

### D9. Code sets the limits, Principal makes the hire
- **Status:** accepted, Dec 28, 10:42 AM. Replaces D8.
- **Context:** Paul said D8 was a mistake and chose "Use both: code sets the limits, and the agent makes the hire."
- **Decision:** code lists only agents that run, have the right skill and permission, have not already failed this job, and (for the Checker) have a different owner from the Maker. Principal chooses from that list and logs its reason. Code refuses any other choice.
- **Consequences:** a real agent decision with no person choosing, as PRD.md requirement 2 first said; its wording is restored. The parent still approves the lesson and the pack, and can press STOP. A normal job is 5 Claude calls, and each replacement adds 3. Principal could choose a lower score, which would change the key demo, so we must test its choices.

### D10. If both Worksheet Makers fail, the job stops
- **Status:** accepted, Dec 28, 10:42 AM
- **Context:** PRD.md allows 2 retries with a different Maker, but only two Makers run.
- **Decision:** stop the job and show the parent why. No worksheet is delivered. The parent can start a new job.
- **Consequences:** a failed agent is never rehired in the same job, and we don't build a third Maker.

### D11. Shorter time limit for quick Claude calls
- **Status:** accepted, Dec 28, 11:57 AM
- **Context:** the approved plan let every call run 120 seconds before a retry. One hire hung for that whole time.
- **Decision:** hiring, checking and the week plan get 45 seconds. The lesson and the worksheet keep 120. Still up to 2 retries.
- **Consequences:** a hung call costs 45 seconds of the demo, not 120. A slow but working call could be cut off and retried, which uses an extra Claude call.

### D12. Phase 2 is done; start the attacks
- **Status:** accepted, Dec 28, 11:57 AM
- **Decision:** Paul accepted phase 2, asked for it to be uploaded to GitHub, and moved the team to phase 3.

### D13. Phase 3 is done; start design from Paul's Figma file
- **Status:** accepted, Dec 28, 12:28 PM
- **Decision:** Paul accepted phase 3 and asked for it to be uploaded (done, de5d9d7). Design follows his Figma file: https://www.figma.com/design/fXgbpyBO0QuTXEXQ3f66s5 (file key fXgbpyBO0QuTXEXQ3f66s5).
- **His reference picture:** a hand-drawn browser window called "lildudemaker". Cream background; warm grey window with a darker grey title bar (back, forward, reload, address bar, star, window buttons); thick, slightly wobbly black outlines with a heavier bottom edge like a small shadow; rounded cream boxes; hand-lettered white capital labels with black outlines; score bars made of 8 blocks; small animal-face tiles; one flat red cartoon character with a grumpy face; light paper grain. Use the style only. The character and drawing belong to someone else: don't copy them.

### D14. Design builders use Sonnet, not Haiku
- **Status:** accepted, Dec 28, 12:28 PM
- **Decision:** page-builder runs on Sonnet. PRD.md's build team table still says Haiku.

### D15. Paul is away; the Planner finishes everything alone
- **Status:** replaced by D17 (accepted Dec 28, 12:28 PM)
- **Context:** Paul said: "I will leave and you have to finish everything and decide by yourself. I will be back in 4 hours to see everything. Leave me the finished work." He is back at about 4:30 PM.
- **Decision:** the Planner decides design, wording and fixes without asking, does phases 4 and 5 (styled page, README, one-page write-up, demo script), and records every choice here. Uploads to the private repository at the end of each phase are included.
- **Still Paul's alone:** recording the video, submitting, making the repository public or inviting judges, changing scope or trust rules, spending money.
- **Consequences:** nothing waits for an answer. If something needs one of Paul's own steps, leave it ready and list it in PROGRESS.md under "For Paul when he is back".

### D16. The look: Figma's map and layout, drawn like Paul's picture
- **Status:** accepted, Dec 28, 12:52 PM
- **Decision:** Paul chose "Figma, hand-drawn": keep the map, layout and colors from his Figma file (saved in design/), but redo the outlines and labels like his reference picture (D13): thick, slightly wobbly dark lines and hand-lettered labels.
- **Style sample:** design/style-sample/day.png, night.png and early.png, third version, 12:55 PM, waiting for Paul's OK. Paul asked for a bit less wobble and a light purple Principal (chat window and robot); BrightPage keeps its deeper violet. No artwork was redrawn: the same Figma drawings get a dark outline and one "wobble" filter, plus light paper grain. Titles are Grandstander in white capitals with a dark outline; other text is Patrick Hand (free, SIL Open Font License). Principal's chat window borrows the browser title bar idea from the picture. The sample is a drawing of the look, with example text, not the working page.
- **Bridges fixed, 12:58 PM:** both now sit exactly where the roads cross the river, by day and night (design/assets/map.svg).
- **Proposed, waiting for Paul:** only agents working on the current job are in full color. Everyone else is faded ("asleep") and wakes up when Principal hires them. In Figma all 8 houses are always in color.
- **Still the Planner's proposals:** show only true data where Figma shows something the program doesn't know; missing screens reuse the nearest Figma screen; night mode included, no phone version; attack.py waits for Enter before closing (done, not uploaded); free fonts kept in fonts/ with their licences and served by our own program.

### D17. Paul is staying; back to the normal workflow
- **Status:** accepted, Dec 28, 12:41 PM. Replaces D15.
- **Decision:** everything was stopped. Paul makes the decisions again: one question at a time with the Planner's pick, and his OK before each phase and each upload.

### D18. Principal becomes a floating chat window
- **Status:** accepted, Dec 28, 12:50 PM
- **What Paul asked for:** Principal acts like a terminal: a floating window that helps with everything. It asks the start questions (goal, free minutes, daily limit) one by one, and Paul answers by typing. He can check things with it, and it can take him around the page.
- **Fixed limits:** hiring stays with the agent (D9); the chat can't be used to choose or order a hire. The rest of the flow stays as it is.
- **Settled 12:44 PM, a mix:** code asks the start questions and handles simple commands such as "show the log" at once. Claude reads free answers and questions. Code checks what Claude understood before using it.
- **Settled 12:44 PM, guardrails:** the chat may only talk about and do things in scope. Paul left the timing to the Planner: the basic limits are built in from the start (a fixed list of actions, code checks every one, no access to scores, hiring or the database), and a separate round of trying to break it comes after the chat works and before the final test.
- **Settled 12:46 PM, sending:** like Claude. Enter sends the message, and an arrow button beside the box does the same. Shift+Enter makes a new line.
- **Settled 12:47 PM, approvals:** decisions (start, approve, reject) show as a small choice card in the chat, like Claude's own prompts. Click a choice, or pick it with the arrow keys and press Enter. Free text never approves anything. The page's normal buttons stay too.
- **Settled 12:50 PM, the rest:** Paul approved CHAT_PLAN.md: Sonnet, the fixed list of actions, the topics, no lesson editing, silent after STOP, and the limits. PRD.md has a new requirement 12 and a new step 1.

### D19. The Village and the Town Hall
- **Status:** the concept is accepted, Dec 28, 1:10 PM. It replaces "Your house" and the faded houses idea in D16. The map, colors and hand-drawn style from D16 stay.
- **What Paul decided:** it is a new story only; the system works as before. On the very first start only the Town Hall is there, with empty lots. It is the control panel and keeps the records (the lesson, pack and log screens from Figma). When the Mayor chooses an agent, its building appears on an empty lot in a puff of smoke. Clicking a building shows that agent's information. Written up in CONCEPT.md.
- **Samples:** design/village-sample/, approved by Paul at 1:21 PM. Paul asked for no glow around the Town Hall by day, a smaller hall, a dome that joins the roof, and better roads. Now: the pale circle is gone and the glow is night only; the hall is about a fifth smaller, with a square base under the dome; roads, river and lake have the same dark outline as everything else, and the roads meet at a square in front of the hall.
- **Specifics Paul settled, 1:21 PM:**
  - He loves the look. Roads must end at the bridges, not run under them (done).
  - **Windows:** blue glass by day, yellow only at night. This replaces Figma's "yellow means it can be hired".
  - **Inside the Town Hall:** the screens from Figma: the agents' transcripts, what each agent is doing now, and how they work together, plus the lesson, pack and log.
  - **An agent caught with a wrong answer key is evicted:** its building disappears in smoke and the lot shows "Evicted".
  - **Everything moves:** smoke, letters, water, trees, boat, windmill-style parts, and the animals. Still off for people who turn on reduced motion.
- **Eviction is not a ban** (Paul, 1:24 PM): in the same job the Mayor hires a different Maker, as before. In later jobs the evicted agent is on the list again with its lower score, so the Mayor has a real choice. If it is hired again, it moves back in. No trust rule changes.
- **Drawings:** New drawings: design/assets/town-hall.svg and empty-lot.svg.
- **The Mayor is Principal's new name** (Paul, 1:12 PM): same agent, model, key and rules. Renamed in the code, page, checks, PRD.md, TECH_PLAN.md, CHAT_PLAN.md and README.md. Older entries in this file, AI_LOG.md and DESIGN_HANDOFF.md still say Principal. Old saved data uses the old name, so `python reset.py` must be run once before the next start.
- **Planner's readings, not confirmed:** buildings stay for later jobs until the data is reset; the three profile-only agents never move in, so their lots stay empty and their profiles are listed in the Town Hall.

### D20. Design improvements Paul wants
- **Status:** noted, Dec 28, 2:13 PM. Not started: Paul said to keep these as notes for now, and that he will improve them further himself soon. Ask him for his additions before building.
- **Letters:** they just disappear. They need a proper ending.
- **Sheep:** should look like paper, with some animation.
- **Sound:** must be added. Which sounds is not decided.
- **Bridge:** improve it and line it up better.
- **Cards:** some are smushed together. Which ones is not decided.
- **Trees:** should move in the wind.

### D21. Fixes first, then a version to come back to
- **Status:** accepted, Dec 28, 2:58 PM. Paul tried the program himself and wants these fixed and pushed to GitHub before any big change.
- **New job in the chat:** after a job ends, the "Start a job" card shows inside the Mayor's chat, not in the Town Hall panel. He likes the card itself.
- **Start from the chat, somewhat:** when he typed "Give me the best working plan, and start a job", the Mayor refused. It should bring up the filled-in Start card instead. The Planner keeps the approved rule that only pressing the card starts a job (D18).
- **Units:** always say minutes or hours, never a bare number.
- **Clear words:** better grammar everywhere, and a check in code that the agents' words are easy to understand.
- **Bridges:** line them up properly.
- Seen in his screenshots too: the Mayor's window covers the sample-data label in the Town Hall, long replies are cut off at the bottom of the chat, and messages in the agent cards are sliced at the top. The Planner adds: the terminal fills with status lines, so the private link scrolls away.

- **Result, 3:32 PM:** all fixed and tested with a real job started from his own sentence. Left for the design round (D20): in the Town Hall the open chat covers part of the results.
- **OneDrive:** it uses a lot of the laptop's power and syncs this project folder. Pause syncing while running or recording the demo.

### D22. The big changes Paul wants next
- **Status:** proposed, Dec 28, 2:58 PM. Paul is asking his rule-checking agent whether the hackathon allows them. Nothing starts before he answers.
- **1.** A percentage bar for each agent, because it was hard to see what is going on.
- **2.** A real start: log in, enter your own data, then open and start the network. Today the data is already filled in, which makes it feel like a demo or a toy.
- **3.** Real materials as output: PDFs and slides.
- **4.** Something he can really use to make his own lessons.
- **Conflicts with PRD.md today:** logins for people, real students' data and other subjects are out of scope. The code check only knows fractions, so other subjects would have no proof that the answers are right.

## How far are we from real use? (3:01 PM, Dec 28)
**For fractions, on your own laptop: close.** The agents, checks and approvals are real. What's fake is the data going in.

| What you need | How big |
| --- | --- |
| Progress bar for each agent | Small. It would count finished steps, because Claude doesn't report a true percentage |
| Your own student, quiz and schedule | Medium. Lia's quiz is currently written into the code |
| PDF worksheet and lesson | Medium |
| Slides | Medium |
| A real login with passwords | Medium, but on one laptop it adds little. The Planner would use a simple "Set up your school" screen instead |
| **Subjects other than fractions** | **Large. This is the real gap** |

Code can prove a fraction answer is right. It can't do that for reading or science, and that proof is what the whole trust system rests on. Other kinds of math could come next, but not every subject tonight.

**Suggestion for tonight:** progress bars, your own data, and PDFs, for fractions only. That gets rid of the "toy" feeling and keeps what makes the project special. Slides come next if there's time.

### D23. Who decides if an answer is right?
- **Status:** open. Paul asked at 3:08 PM whether the agents should validate the fractions instead of code.
- **Today:** both check. The Answer Checker (an agent) reviews without being told what code found; code works out every sum itself and has the final say. No answers are stored in the code.
- **Planner's pick:** keep both. For subjects code can't calculate, two Checkers with different owners could each review and have to agree, and the page would say "checked by agents, not proven". That is an idea, not approved.

### D24. The Mayor asks for everything it needs, so the demo is real
- **Status:** the goal is accepted, Dec 28, 3:17 PM: Paul wants an actual working demo, where the Mayor, on opening, asks the user for the information it needs. Details are being settled one question at a time. Building starts after the D21 fixes are pushed.
- **Planner's proposal:** the Mayor asks for (1) a nickname, never a real name, (2) grade or level, (3) what to learn, (4) what the student got wrong lately, (5) free time and daily limit. This replaces Lia's built-in quiz. The sample family stays as "try it with sample data", so judges can start at once. Fractions only for now.
- **Settled 3:23 PM, the student's mistakes:** paste or describe. The user pastes a quiz or describes the problem, and the Mayor works out the pattern.
- **Searching online for answers** (Paul's idea): not for sums, because code calculates them exactly and at once. It could suit facts, such as history or science, with the source shown. That needs web search turned on for the Checker, which PRD.md rules out today (only our own tools), costs more, and lets text from strangers' websites in. Noted for later.

### D25. From fractions to math up to grade 6, with real materials
- **Status:** the goal is Paul's, Dec 28, 3:23 PM. Details are being settled with /grill-me, one question at a time. Nothing is built yet. He has not said yet what his rule-checking agent answered (D22).
- **What Paul wants:** math in general up to grade 6. The Mayor also looks for materials online, or the user uploads materials. Logic or code helps the Mayor tell which materials are good to use. The agents then use that knowledge to make what is needed.
- **Planner's proposal for checking without the internet:** Claude already knows grade 1 to 6 math, so the internet is not needed to teach it. Each question carries its sum in a strict form, and code calculates it exactly. For word problems the Checker solves the question from its words alone, without seeing the sum or the answer key, and code compares the results. Questions nobody can calculate, such as drawings or "explain why", are left out.
- **Planner's concerns about online materials:** a page can be wrong, belong to someone else, or hide orders for the agent. PRD.md rules out web access today.
- **Settled 3:27 PM, the order for tonight:** (1) your own student information, asked by the Mayor; (2) math with the stronger checking; (3) uploads; (4) PDF worksheet and lesson; (5) online search only if there is time.
- **Settled 3:27 PM, grades:** the Mayor asks for the grade and makes sure of it. The code sets no grade limit and never says it is only for certain grades. Paul will mention grade 6 himself in the demo.
- **Settled 3:27 PM, uploads:** the Mayor says it helps to add materials the parent trusts, so the result is better and more tailor-made for their child. Uploading is optional.
- **Next step, in Paul's order:** once the fixes are tested and uploaded, the Planner writes one whole plan for all of this and works it out with him before anything is built.
- **Settled 3:32 PM, student information:** build it so users can enter their own student information. For testing, the Planner makes an MD file with two made-up student profiles in different grades, with everything Paul has to type in.
- **Still open:** what counts as good material; who reads online pages if we get to it.

### D26. Two test students, no Lia, and a Setup page
- **Status:** the goals are Paul's, Dec 28, after he saw the summary of NEXT_PLAN.md. He has not said yes to the whole plan yet, so nothing is built.
- **Two made-up profiles:** TEST_STUDENTS.md has Kai (grade 4, subtraction, pasted quiz) and Mira (grade 7, percent discounts, described mistakes).
- **Lia:** Paul wrote "clear Jia from the code completely". The Planner reads this as Lia, the old sample student. She is still in the code, page, checks and plans. Older entries here and in AI_LOG.md stay, because they are history.
- **Proposed, not confirmed:** "Use the sample student" and the attacks use Kai instead of Lia.
- **Setup page:** a simple page where people connect their own AI account and do whatever else is needed to get started. Details are being settled one question at a time.

### D27. Only the product, and Setup uses the account already there
- **Status:** accepted, Dec 28, about 4:18 PM. Paul approved the whole updated NEXT_PLAN.md and said to start building.
- **No test content in the product:** no sample student at all. To test, someone types in a student from TEST_STUDENTS.md. This replaces "Use the sample student" and the idea in D26 of Kai taking Lia's place.
- **Setup:** find the Claude account already on the computer and run the agents on it. This replaces the Planner's idea of an API key box.
- **Simpler questions:** Paul found the questions too complicated. Setup is now one button, and the Mayor's questions are one short sentence each.
- **Other AIs:** people should be able to use the AI they already have. Paul wants this worked out last.
- **Risk to know:** Anthropic's documents say other people's products can't offer a Claude account login without approval, and should use an API key. They also say people may sign in to Claude Code themselves. They don't clearly cover a program like ours using that sign-in. So the page has no login of its own, and an API key still works. Source: code.claude.com/docs/en/legal-and-compliance.md
- **Settled by Paul:** the made-up past jobs and the three attacks stay.
- **Old saved data (Paul's yes, 4:52 PM):** moved to `dumroo-data-backup-lia` in his user folder. Nothing was deleted. The old data only opens with v1-village: rename the folder back to `dumroo-data` first.

### D28. Map fixes now, sound plan next
- **Status:** accepted, Dec 28, about 5:40 PM. Paul's own words, for design-lead now:
  - **Trees:** sway in the wind with a little more motion, more fluid, and a better design. Simple is fine but it must be clean, with no sharp edges.
  - **Bridges:** still not aligned. Fix them.
  - **Roads:** they peek out while the empty lot is still there. Wrap the road around each lot, as at the Town Hall. Space the round places out a little more if needed.
- **Sound:** SOUND_PLAN.md. Paul heard the sample (design/sound-sample/village-sounds.html) and chose: wind, the deeper sheep and STOP 1 (two knocks) are kept. He left the others unmarked; the Planner told him it reads that as "use as it is" and he did not object. Code makes every sound. Going into the program from about 5:55 PM, because the feature test passed at 5:52.
- **Sound after listening (Paul, 6:13 and 6:15 PM):** wind and water were too loud, so they are at half. At night they fade to nothing, and only crickets, sheep and ducks are left.
- **Sheep and ducks (Paul, about 5:57 PM):** improve both: paper-look sheep and smoother movement for both, built after the sounds are in. Paul saw the moving sample (design/animals-sample/sample.html) at about 6:05 PM and approved both as they are. Hard stop 7:30 PM.
- **Still waiting from D20:** letters that disappear, and which cards are smushed.

### D29. An API key can also be used on the Setup page
- **Status:** accepted, Dec 28, about 6:20 PM. Paul: "would it be possible to sign in using an API key? If not, add the option."
- **Context:** a key only worked when set in the terminal before starting. D27 had left out a key box.
- **Decision:** the Setup page keeps "Use this account" and also offers "Use an API key instead".
- **Consequences:** this is also the way Anthropic's documents recommend for other people's products, so it suits judges. The key stays in memory while the program runs and is never saved or shown. It must be pasted again after each start. Without a real key, a successful call with one can't be tested by the team.
- **Sound:** Paul said the sound is all good. Locked.

### D30. The project is named Village AI
- **Status:** accepted, Dec 28, about 6:41 PM. Paul: "We will name the Project, Village AI."
- **Where:** the page title and the name on the map, README, write-up, demo script, PRD and concept note. The GitHub repository keeps its name and link, and the place in the story is still called the Village.

### D31. Checked against the official problem statement
- **Status:** done, Dec 28, about 6:55 PM. Source: Problem 2, Social Network for AI Agents, from dumroo.ai/hackathon. Deadline 7:00 PM IST = 9:30 PM Philippine time.
- **Found missing:** the write-up had no result per attack, no "left out and why", and no named feature of our own; the demo script showed only one of the three attacks. Both are fixed. WRITEUP.pdf is the same text on one page.
- **Rule to keep in mind:** made-up data only in anything we submit or record.
- **How to submit:** a form with a public GitHub link, a shareable video link, a proposal and a resume (PDF or DOCX, up to 5 MB each) and optional notes. The proposal is WRITEUP.pdf.

### D32. The repository is public
- **Status:** accepted, Dec 28, about 7 PM. Paul said "Make it public now" after the Planner listed what people will see.
- **Context:** the submission form asks for a public GitHub repository.
- **Also asked:** full step-by-step instructions for running and using the program, at the very top of the README.
- **Consequences:** anyone can read and copy the code and all working notes. All commits were searched first: no keys, private links, email address or user name.

## Good to know (end of phase 2)
- **Not tested with real Claude yet:** a wrong answer key (the bad work attack will cover it), an off-topic worksheet, a second try at the week plan, and hitting the usage limit. Code-only checks cover the first three.
- **Checker mistakes:** if the Checker wrongly calls a good worksheet off-topic, it is thrown away. No scores change, but it costs time and Claude calls. This is in PRD.md's Weaknesses.
- **Before recording:** stop the program, run `python reset.py`, start it again. Scores are then back to 80 and 70.
- **The private link:** reloading the page turns the buttons off. Open the link again. Restarting the program makes a new link.
- **STOP:** tested with real calls during a lesson and during a worksheet. Not tested during hiring, checking or the week plan.

## Other notes
- Network: connections to Claude from Paul's laptop sometimes drop. The same small call took 86 seconds once and 3 seconds the next time.
- The desktop app's sign-in does not carry over to our program. It needed its own sign-in, and judges will need one too (or an API key).
- Commits use the name "Paul" and a placeholder email, so his real address stays out of the history.
- When a worksheet fails (from PRD.md main flow step 6): a wrong answer found by code, or the Checker saying the questions don't match the lesson. Either way Principal hires another Maker. Only a wrong key costs the Maker 20. If the Checker calls right answers wrong, code's exact sums win, and the Checker earns nothing for that job.
- Principal's hiring, tested Dec 28 with real calls: QuickSheets (80) over BrightPage (70) 4 of 4 times, BrightPage (70) over QuickSheets (60) 2 of 2 times. The prompt explains scores but names no agent and never says to pick the highest. Six picks is a small sample.
- Our own agents don't write reviews, which saves Claude calls. The review rules exist and refuse fake ones.
- Speed on Dec 28: the full test job took about 62 s of agent time (lesson 46 s, everything after approval 16 s). A second lesson took 8 s. Earlier jobs took from 35 to 151 s, and one hire hung for 120 s, so record the demo instead of running it live.
