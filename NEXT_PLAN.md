# The next version: a real tool, not a demo (proposed, waiting for Paul)

**Goal:** a parent opens the Village, tells the Mayor about their own student, and gets a real lesson, worksheet and week plan to use and print. It covers math, for any grade the parent gives.

**Safety net:** the working version is saved on GitHub as `v1-village`. If the new version isn't solid by **7:00 PM**, we submit that one.

## What the parent does

1. **The Mayor asks, one question at a time:**
   - a nickname for the student ("please don't use a real full name")
   - the grade, then it checks: "So Kai is in grade 4. Is that right?"
   - what the student should learn
   - what they get wrong: paste a quiz, or describe it. The Mayor works out the pattern
   - "If you have materials you trust, add them. They help me make something better and more tailor-made for your child." This can be skipped
   - free time and the most work in one day
2. **A summary card** shows everything. The parent presses Start job.
3. The lesson, approval, hiring, checks and pack work as they do now.
4. **After approval:** download the PDFs.

The Mayor remembers the student for next time, and "Forget this student" deletes everything saved. **"Use the sample student"** starts Lia's job at once, for judges.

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

Everything is saved only on the parent's computer, outside this project. The page says plainly what is sent to Claude: the nickname, grade, mistakes, schedule and notes from materials.

## Build order

| Step | What | Target |
| --- | --- | --- |
| 1 | New math check and question format, and the student profile (program side) | 4:45 PM |
| 2 | The Mayor's questions, summary card and "sample student" (at the same time as 1) | 4:45 PM |
| 3 | PDFs | 5:30 PM |
| 4 | Uploads (at the same time as 3) | 5:45 PM |
| 5 | Progress bars, and the chat no longer covering results | 6:15 PM |
| 6 | Full test with both test students, and all attacks again | 7:00 PM |
| 7 | Only if there is time: design notes (D20: letters, sheep, trees, sound), slides, online search | 8:00 PM |

Meanwhile the Planner writes the README, write-up, demo script and **`TEST_STUDENTS.md`**: two made-up students in different grades, with everything Paul types in.

## What changes in the PRD

- Users may enter their own student's information, with a nickname
- Math in general, not only fractions
- Uploaded materials and PDFs
- The Answer Checker solves the questions blind
- One more made-up-data rule: the sample student and past jobs stay labelled as made up

**Not changing:** the scores, who hires, the three attacks, signatures, STOP, and that only the parent approves.
