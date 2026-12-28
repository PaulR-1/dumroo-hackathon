# Sound plan for the Village (Paul chose the sounds, Dec 28, about 5:55 PM)

**Goal:** the village sounds alive, but quiet enough to read and talk over. Every sound means something, and one button turns it all off.

## The sound button

- **On the home screen**, next to the Night button: **Sound on / Sound off**. It shows on every screen, like Night.
- Browsers block sound until the first click, so sound starts when the person presses **Use this account** on the Setup page.
- The page remembers the choice on that computer.
- Sound pauses when the tab is hidden.
- Sound is an extra. Everything it says is also written on the page.

## What you hear

### 1. Nature, always there and very soft

| Sound | How it behaves |
| --- | --- |
| Wind | Day only; fades out at night. Slow gusts that rise and fall. The trees already sway to a wind, so the two should feel alike |
| River and lake | Day only; fades out at night. Soft running water, with small laps now and then |
| Air of the village | Day: a bird chirps every 8 to 20 seconds, never the same way twice. Night: crickets replace the birds |

Inside the Town Hall and the houses, nature gets quieter and duller, as if a door closed.

### 2. Animals, now and then

| Animal | When |
| --- | --- |
| Sheep | A deep, soft "baa" every 25 to 60 seconds |
| Ducks | One or two quacks every 30 to 70 seconds |

Only one animal at a time. Each has 3 variations.

### 3. Things that pop up

| What appears | Sound |
| --- | --- |
| A message from the Mayor | Small bubble "pop" |
| The start card, or a choice | Paper sliding in |
| News box | Light tap |
| Letter on the road | Paper flutter, and a tick when it arrives |
| An agent moves in | Soft "poof", then two rising notes |
| **Evicted** | Lower "poof", then two falling notes |
| Score goes up / goes down | Three rising notes / two falling notes |
| Pack ready | Small bell from the Town Hall |
| Something needs you, or an error | One gentle low note, never an alarm |

If many things pop up at once, only the most important one plays.

### 4. Buttons

| Button | Sound |
| --- | --- |
| Normal buttons and tabs | Wooden "tock", with 4 variations so it doesn't get boring |
| Approve, Start job | Warmer, with a happy second note |
| Reject, Forget | Softer and lower |
| STOP | Two firm wooden knocks. The nature sounds fade for a moment |
| Opening a building | Door |
| Night / Day | A short falling / rising shimmer |

Each play changes the pitch and loudness slightly, so no two clicks sound exactly the same. Typing makes no sound.

## Loudness

Nature is the quietest, then animals, then buttons, then pop-ups. Nothing is sudden, and a limiter stops sounds from adding up to something loud.

## How we make the sounds

**The Planner's pick: code makes every sound in the browser.**

| | Made by code | Recorded sounds |
| --- | --- | --- |
| Files and licences | None | Each file needs a free licence, a credit and your OK to download |
| Variations | Easy, endless | A file for each one |
| Wind, water, buttons, notes | Sound good | Sound good |
| Sheep and ducks | Cartoon-like, which may suit the drawings | More real |
| Security rules of the page | No change | Must be loosened a little |

If the sheep and ducks sound bad, we leave them out or use recordings for those two only.

## Build steps

The feature test passed at 5:52 PM, so this starts now. Target 7:00 PM. Stop at 8:00 PM, when recording starts.

| Step | What | About |
| --- | --- | --- |
| 1 | The button, loudness, and button sounds | first |
| 2 | Pop-ups | second |
| 3 | Wind, water, birds and crickets | third |
| 4 | Sheep and ducks | last, first to be dropped |

One new file, `page/sound.js`, holds all of it. If it isn't good, we leave out that one file and the button.

## Done when

- The button turns off every sound at once, and the choice is still there after a restart
- Nothing plays before the first click
- A full job runs with sound on, with no errors and no stutter
- **Paul has listened and likes it.** The Planner can check that sounds play, but can't hear them
