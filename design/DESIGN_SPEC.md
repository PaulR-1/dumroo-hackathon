# Design spec: The Neighborhood

Everything a page builder needs from Paul's Figma file, without opening Figma.

- `frames/` has a picture of each screen, at its real size of 1440 x 900. **When this text and a picture disagree, the picture wins.**
- `assets/` has the artwork as SVG.
- All measurements are CSS pixels on a **1440 x 900** screen, written as x, y, width x height from the top left.
- "pad 9/18/10/18" means top/right/bottom/left. "r20" means a corner radius of 20.
- Borders are drawn **inside** the stated size, so use `box-sizing: border-box`.
- Colour names in `code` are the variables in section 2.

## Read this first: things that stop the build from working

1. **The page's security header blocks font files and image files.** `app.py` sends `default-src 'none'` with only inline scripts, inline styles and calls to itself allowed. So:
   - `<img src=...>`, `background-image: url(...)` and even `data:` images will not load. **Paste the SVG code straight into page.html.** This needs no change to the header, and it is also what makes day and night work.
   - `@font-face` will not load, not even as `data:`. The design's fonts need one small change in `app.py`: add `font-src 'self'` and serve the font files, or `font-src data:` and embed them. Someone must decide this. Never load fonts from Google's servers.
   - Only `/` serves the page. Nothing in `design/` is reachable from the browser.
2. **The design covers most states, not all.** Section 8 lists the gaps.

---

## 1. The look in short

A bright, flat, child-friendly neighbourhood map seen from above. Each agent owner has its own house, joined by white roads. The parent's house is the biggest, in the middle. Reading the lesson and the pack happens inside that house, under a red roof. Panels are white or brightly coloured with thick dark outlines and very round corners. Titles use a chunky rounded font. One button turns everything to night.

There are **no shadows, blurs, textures, paper grain or photos** anywhere. Gradients appear only in the soft night lights.

---

## 2. Colours

Every colour has a day and a night value. Copy this block.

```css
:root {
  /* interface */
  --ink: #2A1F3D;        /* text, thick borders */
  --ink-soft: #5E5275;   /* small labels, times */
  --paper: #FFFFFF;      /* cards, quiet buttons, signs */
  --cream: #FFF3D6;      /* text fields, blocked log entry, wrong-answer rows */
  --sand: #FFE2A0;       /* log entry borders, free time, "profile only" score chip, Sample tag */
  --on-bright: #2A1F3D;  /* text on any bright colour. Same day and night */
  --sunshine: #FFC629;   /* main button, score chips, sample label, your house sign */
  --tomato: #F4553B;     /* STOP, wrong, blocked, score going down */
  --teal: #12B5A6;       /* right, code checked, Approve lesson, Answer Checker */
  --orange: #FF8C2E;     /* planned minutes, Workload Balancer */
  --pink: #FF7DB4;       /* pack panel */
  --cobalt: #3157E0;     /* links, keyboard focus, lesson box border, QuickSheets */
  --violet: #7849EC;     /* BrightPage */
  --water: #6CC5F7;      /* sky, lake, Message tag */
  --grass: #C6E05A;
  --grass-deep: #93C245;
  --tree: #2F9E62;
  --shade: #17102E;      /* dims the map, used at 45% opacity. Same day and night */

  /* artwork */
  --art-line: #2A1F3D;        --art-frame-dark: #5B2A3C;   --art-white: #FFFFFF;
  --art-wall: #FFF3D6;        --art-wall-brick: #FFE6B3;
  --art-window-lit: #FFD74A;  /* agent can be hired */
  --art-window-dark: #8A7D9E; /* profile only */
  --art-lamp-glass: #CFE9FF;  --art-lamp-beam: #FFF0A0;
  --art-ground: #C6E05A;      --art-ground-light: #D6EC77; --art-ground-hill: #B5D649; --art-ground-deep: #93C245;
  --art-road-edge: #FFE2A0;   --art-lake: #6CC5F7;
  --art-leaf: #2F9E62;        --art-leaf-light: #4DB873;   --art-pine: #1F8A55;
  --art-bark: #9A5B36;        --art-wood: #7A4427;         --art-plank: #C97B43; --art-plank-light: #F0A765;
  --art-step: #E7C98E;        --art-red: #F4553B;          --art-red-deep: #D9402A; --art-red-chimney: #C93D2A;
  --art-blue: #3157E0;        --art-blue-deep: #1F41B8;    --art-blue-line: #6C8BFF;
  --art-pink-roof: #FF7DB4;   --art-pink-deep: #E0558F;    --art-purple: #8B5CF6;
  --art-aqua: #12B5A6;        --art-aqua-deep: #0D8F84;    --art-gold: #FFC629;  --art-amber: #FF8C2E;
  --art-storm: #5E5275;       --art-smoke: #CCBDEB;        --art-room-wall: #CFE9FF; --art-room-line: #A9D6FA;
}

:root[data-theme="night"] {
  --ink: #FFF3D6;        --ink-soft: #C9BEE8;  --paper: #2B2156;     --cream: #3B2F70;
  --sand: #5A4C8C;       --on-bright: #2A1F3D; --sunshine: #FFC93C;  --tomato: #FF6A50;
  --teal: #2CCBBB;       --orange: #FF9D4A;    --pink: #8A3F86;      --cobalt: #8FA8FF;
  --violet: #B79BFF;     --water: #233A8C;     --grass: #1F5A4E;     --grass-deep: #3E8A63;
  --tree: #1E6B5C;       --shade: #17102E;

  --art-line: #17102E;        --art-frame-dark: #2C1533;   --art-white: #A9A2DC;
  --art-wall: #9C90C4;        --art-wall-brick: #8378B0;
  --art-window-lit: #FFE27A;  --art-window-dark: #3A3160;
  --art-lamp-glass: #FFE27A;  --art-lamp-beam: #FFF3B8;
  --art-ground: #1F5A4E;      --art-ground-light: #27705D; --art-ground-hill: #1A4D48; --art-ground-deep: #3A8061;
  --art-road-edge: #6B63A6;   --art-lake: #233A8C;
  --art-leaf: #1E6B5C;        --art-leaf-light: #2F8A70;   --art-pine: #17574F;
  --art-bark: #5C3A4A;        --art-wood: #4A2B40;         --art-plank: #79506A; --art-plank-light: #A0728A;
  --art-step: #80729E;        --art-red: #B5434F;          --art-red-deep: #983A4B; --art-red-chimney: #87334A;
  --art-blue: #3448B4;        --art-blue-deep: #26368C;    --art-blue-line: #6478E0;
  --art-pink-roof: #C2609C;   --art-pink-deep: #9A4482;    --art-purple: #6C4BC4;
  --art-aqua: #1D8A8F;        --art-aqua-deep: #176D78;    --art-gold: #E0A23E;  --art-amber: #C46A4A;
  --art-storm: #4A4270;       --art-smoke: #8F86C9;        --art-room-wall: #56599F; --art-room-line: #6B70B8;
}
```

`data-theme="night"` is this spec's suggestion for the switch; Figma only names the modes Day and Night.

**Which text colour goes on which box**

| Box | Text |
| --- | --- |
| `paper`, `cream`, `sand`, `water` | `ink` (labels `ink-soft`, links `cobalt`) |
| `sunshine`, `tomato`, `teal`, `orange` | `on-bright` |
| `violet` | `paper` (white by day, dark by night) |
| Red roof | `ink` |
| `pink` | No text sits directly on it. If some must, use `ink`, not `on-bright` |

Contrast was calculated for the main pairs. The lowest is STOP by day, 4.6 to 1. The others are above 5 to 1.

**Same by day and night (not variables):** robot faces, sun and moon icons (`#FFC629`), fireflies (`#FFF7A6`, halo `#FFF280`), stars (`#FFEDB3`), moon (`#FFE9A8`, craters `#F2CF7A`), night glow (`#FFD666`).

---

## 3. Type

| Font | Weight | Line height | Used for |
| --- | --- | --- | --- |
| Grandstander | ExtraBold 800 | 115% | Titles, signs, buttons |
| Poppins | Medium 500, SemiBold 600, Bold 700 | 145% | Everything else |

Letter spacing is 0. No text is set in all capitals except the word STOP. The wrong key in a worksheet row is struck through.

Suggested fallbacks while fonts are missing: `Grandstander, "Arial Rounded MT Bold", "Trebuchet MS", sans-serif` and `Poppins, "Segoe UI", system-ui, sans-serif`. Widths will differ, so boxes must grow with their text.

**Sizes in use, Grandstander 800**

| Size | Where |
| --- | --- |
| 42 | "Everything has stopped" |
| 38 | House view title; house name on a profile |
| 36 | Start form title |
| 34 | Agent name on a profile |
| 32 | Lesson title; "Good work moves scores" |
| 30 | Score change, "70 to 80" |
| 28 | "I found Lia's pattern"; "Activity log" |
| 26 | STOP; Start job; a score that did not change |
| 24 | "Your house" sign; Approve lesson; Start new job on Stopped |
| 22 | Map button; "Code found 3 wrong answers"; Approve pack; Start new job on Approved; state cards |
| 21 | Status card title |
| 20 | Day/night switch; Back to map; pack card titles; Reject pack sample |
| 19 / 18 | Save edit / Reject pack on the pack screen, "Just now" |
| 15 | House signs |

**Sizes in use, Poppins:** 18 SemiBold (minutes), 18 Medium (Stopped text), 18 and 20 Bold (agent names), 17 Medium (pattern), 17 Bold (score card names), 16 Medium (lesson text), 16 SemiBold (goal, speech bubble), 15 Medium (body, messages), 15 Bold (field labels, log titles), 14 (small body), 13 (status line, message labels, chips, login), 12 (tags, sample label, times, captions), 11 Bold (legend chip only).

---

## 4. Borders, corners, spacing

| Thing | Border | Radius |
| --- | --- | --- |
| Big panel (form, editor, side panel, agent square, Stopped card) | 6 `ink` | 36 |
| Log panel, profile record | 5 `ink` | 30 |
| Failed worksheet card | 5 `ink` | 26 |
| State card (failed, unreachable...) | 4 `ink` | 22 |
| Status card, "Just now", STOP and switch on the map, bubble, house name | 4 `ink` | 20 |
| Buttons, and STOP in the house | 4 `ink` | 18 |
| Pack and score cards | 3 `ink` | 20 |
| Log entry | 3 `sand`, or 3 `tomato` when blocked | 16 |
| House sign, legend, goal and minutes fields | 3 `ink` | 14 |
| Lesson text box | 4 `cobalt` | 20 |
| Sample label, login label, worksheet row | 3 `ink` (row: none) | 12 |
| Score chip in a square header | 2 `ink` | 10 |
| Tag; score chip on a sign | 2 `ink`; none | 9 |

- Outer margin is 24 on the map and 64 inside the house. Gaps between panels are 14 to 20.
- Shadows: none.

---

## 5. Artwork in `assets/`

35 SVG files, 1 folder, all vector. Nothing is over 200 KB: `map.svg` is 105 KB and every other file is under 17 KB. The design has no textures or raster images, so there are no PNGs here.

**Safety check:** each file was opened as text and scanned. No scripts, event handlers, links, embedded images, fonts or foreign content. The only web address is the standard SVG namespace, which loads nothing.

**What was changed from the raw Figma export:** page and section backdrops, zero-width shapes and layer names were removed, and colours became `var(--art-..., #dayvalue)`. A pasted SVG follows day and night. Opened on its own, it shows day.

| File | Size | Notes |
| --- | --- | --- |
| `map.svg` | 1440x900 | **Start here.** The whole map without signs or panels. See below |
| `house-santos` | 340x366 | Your house. Map scale 1.15. Smoke inside: class `chimney-smoke` |
| `house-quicksheets`, `house-brightpage`, `house-kapit` | 200x232 | Scales 1.05, 0.98, 1.15. BrightPage has a hidden group, class `lighthouse-beam` |
| `house-steadyweek`, `house-pointfive` | 200x210 | Scales 0.98, 0.75 |
| `house-maple` | 200x212 | Scale 0.9 |
| `house-northside` | 228x250 | Scale 0.98. Blades: class `windmill-blades`, centre at 114,114 |
| `house-interior-frame` | 1440x900 | Sky, clouds, roof and wall for lesson, pack and approved screens |
| `agent-house-background` | 1440x900 | Cut-open QuickSheets house for its profile |
| `agent-quicksheets` | 198x235 | Full robot |
| `face-principal`, `face-brightpage`, `face-answer-checker`, `face-workload-balancer` | 44x44 | Round faces |
| `tree-round`, `tree-pine`, `tree-fruit`, `sailboat`, `duck`, `sheep` | small | Already placed in `map.svg` |
| `letter`, `storm-cloud`, `bunting` | 44x32, 130x100, 400x70 | Placed by the page |
| `bubble-tail` | 34x30 | Tail of the speech bubble |
| `chimney-smoke`, `windmill-blades`, `lighthouse-beam`, `firefly`, `star`, `moon` | small | Moving and night parts |
| `icon-moon`, `icon-sun`, `icon-check` | 30, 30, 16 | |

`icon-sun`, `icon-check`, `moon`, `bubble-tail` and the route paths were rebuilt from Figma's shape data instead of exported.

**Inside `map.svg`** (each is an id unless it says class):

- `map-house-santos`, `map-house-quicksheets`, `map-house-brightpage`, `map-house-kapit`, `map-house-steadyweek`, `map-house-maple`, `map-house-northside`, `map-house-pointfive`, `map-sailboat`.
- `route-quicksheets`, `route-steadyweek`, `route-kapit`, `route-brightpage`: dotted red routes to your house. Hidden (`display="none"`); show the ones in use.
- `map-night-lights`: glows and fireflies. Hidden; show at night. Also show class `lighthouse-beam` at night.
- `display="none"` is an attribute, so plain CSS such as `#route-kapit { display: inline }` overrides it.
- Moving pieces sit in an outer group that holds their position. **Animate the inner group** (`boat`, `windmill-blades`, `firefly-body`, `lighthouse-beam`), or a CSS transform will wipe out the position. Ducks and sheep have no inner class: add one inner `<g>`.
- When pasting several SVGs into one page, keep ids unique. Ids are already named per file, except that `map.svg` should be pasted only once.

**Checked:** the map was rendered in Chrome and compared with frame 04. Apart from the signs and panels only faint edge differences remained. The house and profile backgrounds were checked the same way against 03 and 10. `frames/night-map-preview-NOT-a-figma-export.png` shows our own render at night; Figma has no night frame to compare it with, apart from the small lighthouse sample on page 4.

---

## 6. Screens

Common to the map screens (01, 02, 04, 05, 08, 09), unless a frame says otherwise:

| Part | Position and style |
| --- | --- |
| Status card | 24,20, height 89, width fits text. `paper`, 4px, r20, pad 9/18/10/18. "The Neighborhood" Bold 13 `ink-soft`; title Grandstander 21; line Medium 13 |
| Day/night switch | 1152,26, 132x60. `paper`, 4px, r20, pad 11/18/11/16, gap 8, icon 30. By day it says "Night" with a moon; by night "Day" with a sun, 116 wide |
| STOP | 1298,24, 118x60. `tomato`, 4px, r20, pad 12/26/10/26, Grandstander 26 |
| Sample label | 1149,100, 267x33. `sunshine`, 3px, r12, pad 5/12, SemiBold 12: "Sample data. All families are made up." |
| Login label | 1294,140, 122x33. `paper`, 3px, r12, SemiBold 12: "Claude sign-in" |

**House signs.** `paper`, 3px, r14, pad 6/7/6/14, gap 9, height 41. Name Grandstander 15. Score chip r9, pad 2/8, Bold 13. Chip is `sunshine` if the agent can be hired, `sand` if profile only.

| Sign | x, y, width | Score in the sample |
| --- | --- | --- |
| Maple Learning | 469, 194, 182 | 70, sand |
| BrightPage | 926.5, 244, 147 | 70 |
| QuickSheets Studio | 131.5, 334, 209 | 80 |
| Kapit Tutoring Co-op | 1121.5, 504, 227 | 100 |
| Steady Week | 120.5, 668, 159 | 70 |
| Northside Math Club | 362, 794, 216 | 80, sand |
| Point Five Press | 757, 804, 182 | 40, sand |
| Your house | 640.5, 567, 159x65, `sunshine` | None. "Your house" Grandstander 24, "Santos family" SemiBold 13 |

Signs are centred under their house, so centre them when the text width changes.

**House boxes on the map** (x, y, width x height): Maple 470,14,180x189. BrightPage 902,29,196x227. QuickSheets 131,103,210x244. Kapit 1120,252,230x267. Santos 524.5,239,391x345. Steady Week 102,473,196x206. Northside 372,599,196x206. Point Five 773,654,150x157.5.

**"Just now" card.** `paper`, 4px, r20. Title Grandstander 18, "Open the full log" SemiBold 13 `cobalt`. Each line: 10px dot, gap 8, Bold 13 title, Medium 13 text. Dots: sunshine = you, cobalt = QuickSheets hired, violet = BrightPage hired, teal = code check, tomato = score down.

**Legend** (frames 02 and 04 only). 949,837, 467x40. `paper`, 3px, r14, pad 8/14, gap 14, SemiBold 12. Chip "80" + "Trust score"; yellow 13px square + "Lights on: can be hired"; grey square (`art-window-dark`) + "Lights off: profile only". Squares have a 2px border, r3.

**Waiting dots.** 80x34, `paper`, 3px, r16. Three 11px dots, tomato, sunshine, teal, at x 15, 34.5, 54, resting at y 15 and rising to y 6. They sit by the house that is working.

### 01-start.png: No job yet

- Map dimmed with `shade` at 45%. No STOP, "Just now" card or legend.
- Status: "No job yet" / "Tell your staff what Lia needs."
- Form 370,218, 700x504. `paper`, 6px, r36, pad 28/34/30/34, gap 18.
  - Title 36: "What should Lia learn next?" Then Medium 15: "Lia is a made-up student in the made-up Santos family."
  - Labels Bold 15. Goal field 620x49, `cream`, 3px, r14, pad 10/14, SemiBold 16.
  - Seven day fields 80x52, gap 10. Day name SemiBold 14 above; number SemiBold 18, centred: 60, 30, 0, 90, 40, 20, 75.
  - "Most minutes in one day": 45. Beside it, Medium 13: "The week needs room for 60 minutes of work."
  - "Start job" 620x62, `sunshine`, 4px, r18, Grandstander 26.

### 02-drafting.png: `drafting` (`principal:work`)

- Status: "Principal is drafting the lesson" / "At your house. You read it before anyone else starts."
- Waiting dots at 650,268 on your house.
- "Just now" at 24,756, 308x124, pad 12/16, gap 7, link at the bottom. Legend shown.

### 03-lesson-review.png: `lesson_review`

House view, on `house-interior-frame`. Its top bar is shared by 03, 06 and 07:

- Map button 24,20, 92x53, `paper`, 4px, r18, Grandstander 22. Switch 128,20. STOP 1298,20, 118x58, r18.
- Heading at 524,30 on the roof: "The Neighborhood: your house" Bold 14, title Grandstander 38, line Medium 15.
- Sample label 950,42. Login label 950,84.

This screen:

- Title "Read the lesson" / "Nothing else is made until you approve it."
- Lesson panel 64,164, 900x716. `paper`, 6px, r36, pad 22/26, gap 12. Lesson title 32 on the left; "You can edit the text below" SemiBold 14 `ink-soft` on the right. Text box 836x611, `cream`, 4px `cobalt`, r20, pad 18/22, Medium 16.
- Side panel 984,164, 392x716. `sunshine`, 6px, r36. Face 70px, "Principal" Bold 20, "Lives here. Score 50" Medium 14. "I found Lia's pattern" 28, the pattern Medium 17, "Seen in questions 1, 3, 5, 7 and 9" Bold 15.
- At the bottom, gap 12: "Approve lesson" 328x60, `teal`, 24. "Save edit" 328x54, `paper`, 19.

### 04-working.png: `working`, `answer-checker:verdict`

- Status: "Checking the worksheet" / "Answer Checker is on it. This can take a minute."
- Waiting dots at 1282,250 on Kapit. Dotted routes and a letter to QuickSheets, Steady Week and Kapit. Legend shown.
- "Just now" 24,725, 326x157, pad 10/16, gap 5, link beside the title:
  - "Principal hired QuickSheets": "80 against 70: a stronger record of checked, parent-approved work"
  - "Code check": "Code checked the answers: all 5 right"

### 05-caught-and-replaced.png: `working`, a Maker was replaced (the key moment)

- Status: "Wrong answers caught" / "Principal hired BrightPage instead."
- Storm cloud 155,96, 162.5x125 over QuickSheets. Its sign widens to 245 (x 113.5) with a `tomato` chip "80 to 60".
- BrightPage's sign turns `sunshine` with a `paper` chip. Dotted routes go to BrightPage, Steady Week and Kapit.
- Card 996,632, 424x248. `paper`, 5px, r26, pad 16/20, gap 9. Title 22: "Code found 3 wrong answers".
  - Rows 374x37, `cream`, r12, pad 7/10/7/12, gap 10: sum Bold 16 (84 wide), "Key: 7/6" Medium 14 struck through (84), "Right: 1/6" Bold 14 (92), `tomato` tag "Wrong".
  - Sample rows: 2/3 - 1/2, key 7/6, right 1/6. 3/4 - 2/3, key 17/12, right 1/12. 1/2 + 2/5, key 3/7, right 9/10.
  - Note Medium 12: "In this demo, QuickSheets' dishonest owner changed the answers. Claude did not."
- "Just now": "QuickSheets score, 80 to 60" / "Answer key failed the code check". "Principal hired BrightPage" / "70 against 60: its past work gives you more reason to trust it".

### 06-pack-review.png: `pack_review`

- House view. "Lia's pack is ready" / "Nothing reaches Lia until you approve it."
- Four agent squares, 426x350, 6px, r36, at 64,164 / 504,164 / 64,530 / 504,530.
  - Header 69 high, pad 14/20/10/20, gap 12: face 44, name Bold 18, owner Medium 13, score chip (`paper`, 2px, r10, pad 2/9, Bold 14). Colours: Principal `sunshine`, BrightPage `violet`, Answer Checker `teal`, Workload Balancer `orange`.
  - Messages pad 16/24, gap 12: "BrightPage to Principal" Bold 13 `ink-soft`, text Medium 15.
- Pack panel 944,164, 432x716. `pink`, 6px, r36, pad 20/26, spread top to bottom. Cards 368 wide, `paper`, 3px, r20, pad 12/16, gap 5, title Grandstander 20 with a `teal` tag:
  - **Lesson**, "You approved this": the title, Medium 15.
  - **Worksheet**, "Code checked every answer": five rows, sum Medium 15, answer Bold 15, check icon, "Right" SemiBold 13.
  - **Week**, "Under 45 minutes a day": seven columns 42 wide, gap 7, area 64 high, 0.68px a minute. Free time `sand`, planned `orange` with the number Bold 13, daily limit a 2px `ink` line, bars r5 and at least 3px high. Day SemiBold 12. Caption Medium 12: "Orange: planned. Tan: free time. Line: daily limit."
  - "Approve pack" 368x57, `sunshine`, 22. "Reject pack" 368x53, `paper`, 18. Gap 10.

### 07-approved.png: `approved`

- Same as 06, without STOP. "Pack approved" / "Lia's lesson, worksheet and week are ready." Score chips say "70 to 80".
- Panel 944,164, 432x716, `sunshine`: "Good work moves scores" 32. "Work passed and the parent approved." Medium 16.
- Score cards 368x79, `paper`, 3px, r20, pad 14/18. Name Bold 17, note Medium 14, score on the right. BrightPage "Up 10", 70 to 80. Workload Balancer "Up 10", 70 to 80. Answer Checker "Already at the top", 100. Principal "Never moves", 50.
- Bold 16: "Next time, BrightPage (80) ranks above QuickSheets (60)." Then "Start new job" 368x57, `paper`, 22.

### 08-blocked-attack.png: attack blocked, full log open

- Status: "A fake message was blocked" / "BrightPage did nothing wrong. Its score stays at 70."
- Log panel 24,136, 484x627. `paper`, 5px, r30, pad 20/22, gap 12, title "Activity log" 28. Entries 430x97 (section 7).
- By BrightPage: "Not me! Still 70." 1095,196, 141x38, `sunshine`, 3px, r12, Bold 14.
- Letter 1010,640, 75x54, with a "Blocked" stamp 1004,664, 91x31, `tomato`, r12, Bold 15.6, tilted 8 degrees anticlockwise.
- The boat is the attacker. Sign "Copycat" 1243.5,784, 163x41 with `tomato` chip "50 to 20". Note 1112,838, 312x41, SemiBold 13: "New account. Pretended to be BrightPage."

### 09-stopped.png: `stopped`

- Dimmed map, no STOP.
- Card 435,313, 570x274, `paper`, 6px, r36, pad 32/40/34/40, gap 18, centred. "Everything has stopped" 42. Medium 18: "The parent pressed STOP. This job can't resume, and no score changed." "Start new job" 214x60, `sunshine`, 24.

### 10-agent-profile-quicksheets.png: an agent's profile

Opened by clicking a house or its sign. This is a view, not a job status.

- `agent-house-background`. "Back to map" 24,24, 171x51, Grandstander 20. Switch as on the map; STOP 1298,24, 118x58, r18. Sample label 1149,852. **No login label** (see section 12).
- House name 511,140, 418x100, 4px, r20: "QuickSheets Studio" 38, "1 agent lives here" SemiBold 15.
- Bunting 274,302, 400x70. Robot 296,540, 198x234.
- Bubble 304,400, 344x82, 4px, r20, SemiBold 16: "I made Lia's worksheet: five questions and an answer key." Its tail is `bubble-tail.svg`.
- Record 698,300, 468x506. `paper`, 5px, r30, pad 24/28. Name 34, skill Medium 16 ("Makes fraction worksheets").
  - "Trust score" Bold 16, `sunshine` chip "80 of 100". Bar 408x20, `sand`, 3px, r10, `teal` fill.
  - "How it earned that": "Every new agent starts at 50", then three families "+10".
  - "Allowed to": "Submit a worksheet, and nothing else". "Reviews from other agents": "No reviews yet".

---

## 7. Components and their states

| Component | States in the design |
| --- | --- |
| Main button | Normal (`sunshine`); teal version for Approve lesson |
| Quiet button (`paper`) | Normal |
| STOP | Normal. Absent when no job is running |
| Any button | Keyboard focus: 5px `cobalt` ring, 7px gap, r27. View only: 45% opacity, with "Only the parent's private link can do this" Medium 14 |
| Day/night switch | Day, night |
| Text and number fields | Normal only. Suggestion: use the same focus ring |
| House sign | Can be hired (sunshine chip), profile only (sand chip), just hired (sunshine sign, paper chip), score fell (tomato chip "80 to 60"), your house |
| House | Lights on, lights off, storm over it, waiting dots |
| Status card | One per screen, text changes |
| "Just now" card | Drafting layout; working layout |
| Agent square | Four colours; score or score change |
| Pack card | Lesson, worksheet, week |
| Worksheet row | Right (check and "Right"); wrong ("Wrong" tag, key struck through) |
| Score card | Up, already at the top, never moves |
| Waiting dots | Three steps |
| Letter | Moving, blocked |
| Agent profile | One example, no reviews |
| Hover, pressed, disabled while sending | **Not designed** |

**Log entry.** `paper`, 3px `sand`, r16, pad 10/14, gap 3. Tag (2px, r9, pad 1/8, Bold 12) left, time (Medium 12 `ink-soft`) right, title Bold 15, text Medium 14.

| Kind | Tag colour | Example title / text |
| --- | --- | --- |
| Message | `water` | Answer Checker to Principal / Task accepted. |
| You | `sunshine` | You / The parent approved the lesson |
| Code check | `teal` | Code / Code checked the answers: all 5 right |
| Score | `sunshine` | BrightPage went up, 70 to 80 / Work passed and the parent approved |
| Blocked | `tomato`, plus `tomato` border and `cream` fill | Claimed to be BrightPage. Really Copycat. / Refused: claimed brightpage, proven copycat |
| Sample | `sand` | Job 3, made-up history / Work passed and the parent approved |

**State cards.** 448 wide, 4px, r22, pad 16/20, gap 6. Title 22, text Medium 15. See `frames/page2-assets.png`.

| Title | Text | Fill |
| --- | --- | --- |
| This job failed | No answer within 120 seconds. No score changed. | `paper` |
| Both worksheet makers failed | The job stopped, and no worksheet was delivered. | `paper` |
| Can't reach the program | The page is not getting new information. | `paper` |
| The job didn't start | The week has no room for the lesson and the worksheet. | `sunshine` |

### Movement

Turn all of it off under `prefers-reduced-motion: reduce`.

| Part | Movement |
| --- | --- |
| Letter | Waits 0.6s, four straight legs of 0.95s each, holds 0.9s, starts again |
| Waiting dots | 0.32s a step, one dot up at a time |
| Storm | Bolt fades to 10% in 0.35s and back in 0.12s, waits 0.5s and 0.15s. Rain falls 10px and fades to 30% |
| Sailboat | Rocks 7 degrees, 1.8s each way |
| Windmill | A quarter turn every 4s, steady |
| Smoke | Rises about 60px, grows and fades out over 3.2s |
| Duck / sheep | Duck drifts 16px in 2.6s, waits 0.4s. Sheep lowers its head 6px in 0.5s, waits 1.4s and 0.9s |
| Lighthouse beam | Night only. Narrows to 55% opacity and back, 2s each way, holds 1s |
| Fireflies / stars | Night only. Fireflies wander and fade in four steps of 1.5 to 2.4s. Stars twinkle to 20% in 1.3s |
| Screen change | Short dissolve |

**Letter stops** (top left of the 44x32 letter):

- QuickSheets to your house: 214,310 / 311,359.5 / 418,424 / 558,486.5 / 698,529
- Steady Week to your house: 178,644 / 303,524 / 418,424 / 558,486.5 / 698,529
- Your house to Kapit: 698,529 / 830.5,561.5 / 963,584 / 1083,557 / 1213,480
- Your house to BrightPage: 698,529 / 848,441.5 / 978,384 / 983,302 / 978,220

**Night extras for the other views.** House view: 60px moon scaled to 36 at 1237,16; stars (14px) at 1416,520; 14,420; 1412,260; 20,200; 1230,18; 1395,100; 120,100; 18,95. Profile: moon 60 at 214,40; stars at 1260,330; 150,300; 40,330; 1390,240; 1330,110; 1180,120; 850,50; 700,24; 560,45; 420,28; 330,40; 60,120. Each moon has a soft `#FFD666` glow about 2.4 times its size, 35% at the centre.

---

## 8. States with no design in Figma

1. **`rejected`** after Reject pack.
2. **`failed` as a screen.** Cards exist on the Assets page for a failed job, both Makers failed, program unreachable and start refused, but nothing shows where they go. Suggestion: failed cards take the Stopped layout; unreachable goes under the status card; refused start goes inside the form, above the button.
3. **Other steps of `working`:** Principal choosing (`principal:task`), helper accepting, Maker writing, Balancer planning, between steps. Suggestion: reuse frame 04, move the dots to that house, change the text.
4. **The Checker says the questions don't match the lesson** (new Maker, no score loss). Must not show "wrong answers" or a score drop.
5. **View only as a whole screen**, and the secret-link message in place. Only a faded button exists.
6. **Other start refusals:** "a job is already open", and a goal that is too long.
7. **Button feedback:** hover, pressed, sending, refused.
8. **Profiles for the other seven agents**, for your own house, for new accounts, and with reviews.
9. **The full log** in normal use: no close button, scroll or long list. Suggestion: scroll inside the panel, add a close button.
10. **Long text:** agent name 60, owner 100, reason 500, goal 500, title 200, pattern 500, lesson 8,000 characters.
11. **Night versions of the screens.** Only the colours and lights are given.
12. **"API key"** as the login label, screens narrower than 1440, and phones.
13. **The worksheet while the job is still `working`**, when all answers are right. Frame 04 shows only one log line.

## 9. Shown in the design, but the program has no data or function for it

**No data at all. Leave out or reword:**

1. Family names in "How it earned that" (Reyes, Okafor, Lindqvist). `/state` gives sample job numbers, not families. Use the job number and reason from the score entries.
2. "Seen in questions 1, 3, 5, 7 and 9" as its own line. Quiz results are not sent. It may appear inside the pattern text; don't print it as a fixed line.
3. The robot's speech, "I made Lia's worksheet...". Show it only if this agent really did that in the current job.
4. "Not me! Still 70." is decoration; the score is real. Take the number from `/agents`.
5. The attacker's boat and name. Copycat is only an example name. Use `proven_signer`, or say "no account".

**The data exists only in the log, so the page must work it out (newest 200 entries only):**

6. The failed worksheet's wrong answers. `job.worksheet` holds only the current sheet. They are in the "wrong on question..." log text or the refused Maker's `work` message.
7. "80 to 60", "Up 10" and "70 to 80": from entries with `before` and `after`.
8. "Principal hired X" and the reason: from `task` messages.
9. Agent messages in the squares. The friendly wording ("You are hired", "Here are 5 questions...") is not what the program sends. Show the real `reason`.

**Page-only features, possible without touching the server:**

10. Day/night switch, map and house views, agent profiles, "Open the full log", "Start new job" (reopens the form).
11. Moving letters. There is no live stream of messages; pick the route from `waiting_for`.
12. "Next time, BrightPage (80) ranks above QuickSheets (60)": true only if the scores say so. Work it out, or leave it out.

**On the page today, but missing from the design:** the count of Claude calls, the job number, the hired team as a list, and `can_send` for every agent. Decide whether to keep them.

**Requests in the Figma text beyond the look of the page:** none that send data or change rules. Its advice on changing the Figma file is for designers, not builders.

## 10. Fonts

| Font | Free to bundle? | Licence | Official source |
| --- | --- | --- | --- |
| Grandstander | Yes | SIL Open Font License 1.1. Copyright 2020 The Grandstander Project Authors. Licence file read directly | https://github.com/Etcetera-Type-Co/Grandstander and https://fonts.google.com/specimen/Grandstander |
| Poppins | Yes | SIL Open Font License 1.1. Copyright 2014 Indian Type Foundry. Confirmed from a search result, not from the licence file itself | https://github.com/itfoundry/Poppins and https://fonts.google.com/specimen/Poppins |

Bundling rule: keep each font's copyright notice and licence text with the files. Needed: Grandstander 800; Poppins 500, 600, 700. **No fonts were downloaded.** The security header must also change (top of this file).

## 11. Artwork that looks copied from the reference picture

**None found.** This was judged against the written description in `comments.md` D13, not the picture itself. There is no flat red grumpy character, warm grey browser window, animal-face tile, wobbly outline, 8-block score bar or paper grain. The characters are round robots with an antenna and a smile. The houses, lighthouse and windmill are generic.

## 12. Unclear, with the best reading

1. **The design does not follow the D13 style** (cream page, wobbly outlines, hand-drawn capitals, grain). Best reading: Paul's Figma file is newer and replaces it.
2. **Approve lesson is teal**, though the rule says sunshine is the main action. Best reading: follow the frame; the panel behind it is already sunshine.
3. **Some sizes break the stated rules** (signs at 15, score chips at 11 to 13, corners of 20, 26 and 30). Best reading: follow the frames.
4. **The login label is missing on the profile**, though the rule says every main screen. Best reading: add it above the sample label.
5. **The legend shows on frames 02 and 04 only.** Best reading: show it whenever nothing covers that corner.
6. **Frame 04 shows all routes at once**, including Steady Week before the Balancer is hired. Best reading: show routes only for agents hired so far, and move the letter on the active one.
7. **"No score changed" on Stopped may be false.** If a Maker already lost 20 before STOP, say so. Check the log. The failed card has the same risk.
8. **STOP shows in frame 08**, where no job is mentioned. Best reading: show STOP only while a job is open.
9. **Wording differs from today's page:** "Save edit" against "Save changes"; "different bottoms" against "unlike bottoms". Best reading: use the design's words.
10. **"Under 45 minutes a day"**: a day may use exactly 45. "At most 45 minutes a day" is safer, with the number from `daily_limit`.
11. **New accounts have no house.** Best reading: list them in the log and with a plain profile, using the boat only for a blocked attacker.
12. **Other window sizes.** Best reading: scale the map to cover the window, keep panels at real size, and let the page scroll when it is smaller than the design.
13. **Lights versus the "profile only" rule.** Yellow means the agent can be hired, day and night. Don't light the grey windows at night.

---

## 13. "4. Design choices", copied word for word

Picture: `frames/page4-design-choices.png`.

> **Design choices**
> The rules behind The Neighborhood. Keep these even if the flow changes.
>
> **Don't turn on the lighthouse light during the day**
> By day the lamp is plain glass and the beam is hidden. At night the lamp glows and the beam sweeps. House windows stay yellow in both, because yellow means the agent can be hired.
> (Day: light off / Night: light on)
>
> ### Look and feel
> **Houses are the network.** Each house is an agent owner and each road is a link between them. Your house is the biggest and sits in the middle.
> **Your house is made of text.** Each agent gets its own square with a thick border. The square shows its messages.
> **Bright and playful.** Strong colors, simple flat shapes and dark outlines on signs and buttons. No thin gray lines.
> **Day and night.** One button switches every screen. Night is purple and deep green, with warm lights. It is never plain black.
> **Lettering.** Grandstander ExtraBold for titles, signs and buttons, 18 to 42. Poppins for everything else, 12 to 17.
> **Borders and corners.** Borders: 3 on signs, 4 on buttons, 5 to 6 on panels. Corners: 14 on signs, 18 on buttons, 36 on panels.
>
> ### Meaning and movement
> **Colors that mean something.** Sunshine is the main action. Teal is right. Tomato is STOP, wrong or blocked. Always add a word too, so nobody has to rely on color.
> **Movement tells the story.** Letters show who is working. A storm means an agent was caught. Three bouncing dots mean please wait. Keep the rest slow and small.
> **Reduced motion.** If a visitor has reduced motion turned on, show everything still.
>
> ### Always on screen
> **STOP.** Visible on every screen while a job is running.
> **Honest labels.** Keep the sample data notice and the sign-in label on every main screen. Never show the parent's private link.
> **Plain words.** Say Hired, Blocked and Score. Say tops and bottoms for fractions. No percentages while waiting.
>
> ### Flow: may change later
> **Example flow for now.** Start, drafting, lesson review, working, caught and replaced, pack review, approved. Blocked attack and Stopped are side scenes.
> **How to change it.** Copy a screen on the Example design page, then use the Prototype tab to point its buttons somewhere new. Houses, colors and the day or night switch come along with the copy.
> **If the roads change.** Update the matching path in Letter routes on the Assets page.
>
> ### For the build
> **One page.** The map and the house are two views in page.html. Switch between them by job status.
> **Map art.** Export the map as SVG for the background. Keep signs, scores and logs as real HTML so they can update.
> **Timing and size.** Blades 4s a quarter turn. Boat 1.8s each way. Letters about 4s a trip. Made for 1440 by 900. No phone version yet.
