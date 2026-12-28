# Design plan: the Village page

Look: Paul's decisions (comments.md D16, D19), then design/village-sample/, then Figma (design/DESIGN_SPEC.md, design/frames/).

## How the page is put together

`page.html` is the skeleton. Where it says `<!-- include look.css -->`, `app.py` puts in that file from `page/`. The browser gets one page: no libraries, no build step. Only the fonts come separately, from a fixed list at `/fonts/`.

| File | Job |
| --- | --- |
| `page.html` | The skeleton: every panel, empty |
| `page/look.css` | Colors for day and night, fonts, boxes, buttons, chat window |
| `page/village.css`, `village.js` | The map: lots, buildings, smoke, letters, animals |
| `page/hall.css`, `hall.js` | Inside the Town Hall (work, lesson, agents, log) and agent profiles |
| `page/story.js` | Reads the program's data and says what is going on. Draws nothing |
| `page/main.js` | Small helpers, the parent's buttons, asking for new data every second |
| `page/chat.js` | The Mayor's chat window. Same behavior as before |
| `page/art/` | The drawings (from design/assets/) |

## Screens

- **Map:** status card top left; day/night and STOP top right; sample and sign-in labels below them; Town Hall and seven lots; one news card bottom middle (just now, wrong answers, blocked, stopped, failed); chat bottom right.
- **Town Hall**, four tabs. *The work:* four agent squares with their real messages, and a side panel that follows the job (start form, steps, pack, scores, why it ended). *Lesson. Agents:* all eight and new accounts. *Full log.* The hall opens on the tab that needs the parent.
- **Profile:** one agent. Owner, skill, permissions, score, how it got it, reviews.

## Rules for the build

- All data goes in as plain text (`el(tag, text)`, never HTML). Ids and names from strangers can be anything: look them up with `Map`, never plain objects.
- Leave out what the program does not know. "No score changed" only when the log shows none.
- **Village field:** `/state` has `village: {agent id: {"home": true or false, "job": number}}`, worked out in `app.py` from saved jobs and score changes. Not listed: never hired. `home: false`: evicted. Smoke plays only when this changes while the page is open, never on a reload.
- **Letters** are real: one flies for each new message between the Mayor and a helper.
- **Smooth:** the wobble filter goes only on things that stay still. A moving thing is its own HTML box, moved with `transform` and `opacity`; its drawing inside is still.
- **Reduced motion:** everything still, nothing missing.
- **Size:** `#app` is drawn 900 high and at least 1440 wide, then scaled to the window. Positions on the map are % of 1440 x 900.
- Every color meaning has a word. Visible focus ring. Long text scrolls inside its panel.

## Order

1. Skeleton, data field, fonts, checks (design-lead). 2. Village and Town Hall (two page-builders, separate files). 3. Screenshots of every state, day and night, hostile text, speed. 4. Fix, compare with the samples, commit.
