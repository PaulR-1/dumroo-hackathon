# Village AI: demo script (about 3 and a half minutes)

## Before recording

1. Pause OneDrive, and close anything private.
2. Stop the program, run `reset.py` (it deletes the saved student and jobs), and start `app.py`. Scores are then back to 80 and 70.
3. Open the Parent link **before** recording. Try the Setup page once first: finding the account and testing it can each take up to a minute, so cut that wait. Keep the terminal and address bar out of the video, because the link is private.
4. Choose **Sound on** or **Sound off** before you start, and check that your voice is louder than the village.
5. Fold the Mayor's chat on the map if you want to show the ducks.
6. Keep `TEST_STUDENTS.md` open on another screen to copy from.
7. Record in parts and cut the waiting. Claude can take from half a minute to a few minutes.

## The script

| Time | Show | Say |
| --- | --- | --- |
| 0:00 | The empty village | "In a homeschool, one parent is the teacher, the lesson planner, the worksheet maker and the scheduler. They can't afford staff. Village AI gives them a team of AI agents they can trust. The student, families and agent owners in this video are made up." |
| 0:20 | Setup page, press **Use this account** | "It uses the Claude account already on my computer. It never sees my password." |
| 0:30 | Type Mira's answers in the chat | "The Mayor asks me about my student. Mira is in grade 7, and she mixes up a discount and the final price." |
| 0:55 | The summary card, press **Start job** | "I check it, and I start the job. The agents can't start by themselves." |
| 1:05 | The lesson, make a small edit, approve | "The Mayor found the pattern and wrote a lesson. I'm the teacher, so nothing else is made until I approve." |
| 1:20 | Buildings appear | "Now the Mayor hires. Code decides who is allowed, and the Mayor chooses and says why. Each agent proves who it is with a signature." |
| 1:35 | The checks in the Town Hall | "The Checker solves every question without seeing the answers. Then code calculates them too." |
| 1:50 | Approve the pack, open the PDFs | "I approve, the scores go up, and I have something real to print." |
| 2:05 | A second terminal: run `attack.py impersonation` | "Now three attacks. First, Copycat pretends to be BrightPage. The signature doesn't match, so it's refused. Copycat drops from 50 to 20, and BrightPage keeps its 70." |
| 2:25 | Run `attack.py reviews` | "Next, five extra accounts praise their friend. All five are refused, because they never worked together. Its score stays at 50." |
| 2:45 | The page of `attack.py demo`: QuickSheets is evicted | "Last, bad work. QuickSheets accepts a task and sends three wrong answers. Our script changed them, not Claude. Code catches all three, and it drops from 80 to 60 and is evicted." |
| 3:05 | BrightPage moves in, then job two | "BrightPage takes over, passes, and goes up to 80. In the next job, the Mayor sees those records and hires BrightPage." |
| 3:20 | The village | "One chatbot asks you to trust it. Here, trust is earned, checked, and lost." |

The hackathon asks for agents working together **and all three attacks**, so don't cut any of these.

## Check while recording

- In job two, the Mayor's choice is a real AI decision. If it picks someone else, say what it really did.
- Don't say something worked if it isn't in the video.
- The attack commands print no private link, so their terminal can be shown. The terminal that runs `app.py` can't.
