# The next version: a real tool, not a demo (approved by Paul, Dec 28, about 4:18 PM)

**Goal:** a parent opens the Village, tells the Mayor about their own student, and gets a real lesson, worksheet and week plan to use and print. It covers math, for any grade the parent gives.

**Safety net:** the working version is saved on GitHub as `v1-village`. If the new version isn't solid by **7:00 PM**, we submit that one.

## Only the product, no test content

- **Lia is removed completely** from the program, page, chat, attacks and checks. No sample student replaces her, and there is no "Use the sample student" button.
- The program starts with **no student in it**. Whoever uses it types in a student, and so does the Planner when testing.
- The two made-up students, Kai and Mira, are only in `TEST_STUDENTS.md`. Judges can copy from there. No product file contains them.
- **What stays (Paul confirmed):** the made-up past jobs, still labelled as made up, because they explain why QuickSheets starts at 80 and BrightPage at 70. The three attack commands stay too, separate from the product. The ones that need a student use the text in `TEST_STUDENTS.md`.

## The Setup page

It opens first, with one thing to do:

> **We found your Claude account.**
> The agents will use it to work. **[Use this account]**

- The program looks for the Claude account already signed in on that computer. When the person presses the button, all five agents run on **that person's** account.
- A small real call then proves it works, and the Village opens.
- **No account found:** the page says "Sign in to Claude first", shows the one command to copy, and has a "Check again" button. Signing in happens in Claude's own window. Our program never sees or saves a password.
- The page shows neither the plan nor the email address (Paul, 6:25 PM), so nothing private appears in the video.
- The program prepares its own data on the first start, so nobody has to run `reset.py` first.
- An API key set in the terminal still works. The page also offers "Use an API key instead" (Paul, about 6:20 PM, D29).

## What the parent does

1. **The Mayor asks short questions, one at a time:**

   | The Mayor says | Example answer |
   | --- | --- |
   | "What should I call your student? A nickname is best." | Kai |
   | "What grade is Kai in?" | 4 |
   | "Grade 4, right?" | Yes |
   | "What should Kai learn?" | Subtraction |
   | "What does Kai get wrong? Describe it or paste a quiz." | a pasted quiz |
   | "Do you have notes you trust? Adding them helps me make this fit Kai better. You can skip this." | Skip |
   | "When is Kai free this week?" | Mon 45 minutes, Tue 30 minutes |
   | "What is the most Kai should do in one day?" | 30 minutes |

2. **A summary card** shows everything. The parent presses Start job.
3. The lesson, approval, hiring, checks and pack work as they do now.
4. **After approval:** download the PDFs.

The Mayor remembers the student for next time, and "Forget this student" deletes everything saved.

## How math is checked

Each question has its words, its sum in a form code can calculate, and its answer.

| Check | Who | What happens if it fails |
| --- | --- | --- |
| Does the answer match the sum? | Code, exactly | The Maker loses 20 and is evicted, as now |
| Solve each question from its words only, **without seeing the sum or the answer** | Answer Checker | If its answer differs, the worksheet is thrown away and another Maker is hired. **No score changes**, because nobody is proven wrong |
| Do the questions fit the lesson and the grade? | Answer Checker | Thrown away, no score change, as now |

A Checker that gives the same wrong answer as a wrong key still loses 20. The page shows the Checker's result first, then "Code confirmed it".

Code can calculate whole numbers, fractions, decimals, percentages, ratios, area, volume, averages and units. Questions nobody can calculate, such as drawing or "explain why", are left out. No grade limit is written anywhere in the program.

## How the Mayor judges uploaded materials

Accepted: PDF files with real text, text files, or pasted text.

1. **Code checks first:** the type and size, that the text can be read, and that any sums it can calculate are right.
2. **The Mayor then judges:** does it fit the topic and grade, and is it clear? It answers "use it" or "don't use it" with a reason. The parent has the last word.
3. **The agents get short notes** on what to use from it, not the whole file. Text inside a file is never treated as an order.

## PDFs

Four pages or files, made by code: the lesson, the worksheet with space to write, the answer key, and the week plan. Slides only if there is time.

## Progress bars

Each agent's card shows how many of its steps are done, for example "2 of 3 steps". It counts real steps, because Claude doesn't report a true percentage.

## Privacy

Everything is saved only on the parent's computer, outside this project. The page says plainly what is sent to Claude, through the person's own account: the nickname, grade, mistakes, schedule and notes from materials.

## Build order

Approved about 4:18 PM. Targets moved to match the real clock at 4:20 PM.

| Step | What | Target |
| --- | --- | --- |
| 1 | New math check and question format, the student profile, and Lia removed (program side) | 5:15 PM |
| 2 | The Mayor's questions, the summary card, and Lia removed (page and chat, at the same time as 1) | 5:15 PM |
| 3 | PDFs | 5:50 PM |
| 4 | Setup page (at the same time as 3) | 5:50 PM |
| 5 | Uploads. Dropped if not working by 6:20 | 6:20 PM |
| 6 | Progress bars, and the chat no longer covering results (at the same time as 5) | 6:20 PM |
| 7 | Full test: the Planner types in both test students, and runs all attacks again | 7:00 PM |
| 8 | Only if there is time: design notes (D20: letters, sheep, trees, sound), slides, online search | 8:00 PM |
| Last | Let people use other AIs they already have. See below | Not tonight unless all else is done |

Meanwhile the Planner writes the README, write-up and demo script. `TEST_STUDENTS.md` is done.

## Last: use the AI you already have

Paul wants people to be able to use the AI they have, not only Claude. We work this out last. Today every agent is built on Claude, so another AI needs its own connection, sign-in and tests. Still to decide: which AIs, and whether one job can mix them.

## What changes in the PRD

- Users may enter their own student's information, with a nickname
- Math in general, not only fractions
- Uploaded materials and PDFs
- The Answer Checker solves the questions blind
- No sample student: Lia and her quiz are removed. The past jobs stay, labelled as made up
- A Setup page that uses the Claude account already on the computer

**Not changing:** the scores, who hires, the three attacks, signatures, STOP, and that only the parent approves.
