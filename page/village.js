// ---- village.js: the map ----
// startVillage() puts down what never changes. drawVillage(story) runs every second and only
// touches what is different from last time.

// ---- Where things are. All numbers are on a map 1440 wide and 900 high. ----

// lot: the middle of the empty lot. art: top left corner of the building, and its size there.
// sign: the middle of its name sign. roof: where smoke comes out, and dots: where the waiting
// dots go (both counted from the building's corner).
const HOMES = new Map(Object.entries({
  quicksheets: {lot: [192, 306], art: [87, 91.45, 1.05], size: [200, 232], sign: [192, 340],
    house: "house-quicksheets", roof: [147, 40], dots: [190, 90]},
  brightpage: {lot: [1000, 226], art: [902, 18.56, 0.98], size: [200, 232], sign: [1000, 254],
    house: "house-brightpage", roof: [150, 118], dots: [-40, 90]},
  "answer-checker": {lot: [1235, 488], art: [1120, 239.88, 1.15], size: [200, 232],
    sign: [1235, 512], house: "house-kapit", roof: [58, 92], dots: [-30, 80]},
  "workload-balancer": {lot: [174.52, 682], art: [76.52, 496.61, 0.98], size: [200, 210],
    sign: [174.52, 712], house: "house-steadyweek", roof: [146, 94], dots: [184, 60]}
}));
const SPARE_LOTS = [[612, 176], [470, 776], [848, 782]]; // nobody ever moves in here
const HALL = {anchor: [720, 400], art: [567, 240, 0.9], size: [340, 366], sign: [720, 612],
  roof: [170, 44], dots: [262, 40]};
const ROADS = new Map([["quicksheets", "route-quicksheets"], ["brightpage", "route-brightpage"],
  ["answer-checker", "route-kapit"], ["workload-balancer", "route-steadyweek"]]);

// Living things: [drawing, x, y, size]. x and y are the top left corner.
const LIFE = [
  ["tree-pine", 4, 114.56, 1.2], ["tree-pine", 56, 144.67, 0.9], ["tree-round", 20, 216.3, 1],
  ["tree-fruit", 505, 34, 0.95], ["tree-fruit", 710, 46.3, 1],
  ["tree-round", 761, 83.04, 0.8], ["tree-pine", 1215, 165, 1], ["tree-round", 1294, 149.56, 1.2],
  ["tree-fruit", 1365, 216.3, 1], ["tree-pine", 1123, 254.67, 0.9], ["tree-round", 30, 516.3, 1],
  ["tree-fruit", 372, 575, 1], ["tree-pine", 616, 776.3, 1], ["tree-pine", 675, 806, 0.8],
  ["tree-round", 306, 673.04, 0.8], ["tree-fruit", 1365, 476.3, 1],
  ["tree-round", 1056, 623.04, 0.8], ["tree-fruit", 872, 350, 0.75],
  ["sailboat", 1273.25, 678.74, 1.15], ["duck", 1150, 772.1, 1], ["duck", 1199, 797.68, 0.8],
  ["sheep", 808, 158.38, 1], ["sheep", 1066, 478, 0.9], ["sheep", 566, 846, 0.9]];
const SIZES = new Map([["tree-pine", [60, 90]], ["tree-round", [60, 90]],
  ["tree-fruit", [60, 90]], ["sailboat", [90, 90]], ["duck", [42, 30]], ["sheep", [44, 34]]]);
// Short white lines that drift on the river and the lake.
const GLINTS = [[436, 66], [428, 190], [430, 262], [290, 432], [110, 440], [24, 458],
  [1388, 672], [1330, 850], [1224, 868], [1402, 796]];
const FIREFLIES = [[60, 440], [330, 30], [430, 560], [820, 250], [640, 790], [1080, 540],
  [560, 560], [1330, 560]];
// The smoke puff: circles as [x, y, size] around its middle, and it sits this far above a lot.
const PUFF = [[-95, 20, 34], [-60, -18, 38], [-18, -46, 40], [32, -44, 42], [72, -14, 38],
  [98, 22, 34], [-70, 50, 36], [-24, 58, 38], [26, 58, 40], [72, 52, 34]];
const PUFF_UP = 85;

const lots = new Map();   // agent id -> {spot, kind} and, for a building, its sign parts
let known = null;         // agent id -> lives there? (null until the first drawVillage)
let seenLetters = null;   // ids of messages already there
const roads = new Map();  // agent id -> {flying, waiting}
let hall = null;          // the Town Hall's parts
let busyAt = "";          // who has the waiting dots now
let busyThings = [];      // the dots and roof smoke, so they can be taken away

// ---- Small helpers ----

const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

function percent(node, x, y) {
  node.style.left = `${x / 14.4}%`;
  node.style.top = `${y / 9}%`;
  return node;
}

function px(node, x, y, width, height) {
  node.style.left = `${x}px`;
  node.style.top = `${y}px`;
  if (width !== undefined) node.style.width = `${width}px`;
  if (height !== undefined) node.style.height = `${height}px`;
  return node;
}

// One of our drawings, hand-drawn and standing still. Things that move go around this.
function drawing(svg, size) {
  const node = box("div", "map-piece", null, svg);
  node.style.transform = `scale(${size})`;
  return node;
}

// A copy of a drawing keeping only what matches, or everything except it. This is how a flag or
// a sheep's head can move while the rest stays still.
function only(name, selector) {
  const svg = art(name);
  const wanted = svg.querySelector(selector);
  for (const part of [...svg.querySelectorAll("path, rect, ellipse, circle")]) {
    if (part !== wanted && !wanted.contains(part)) part.remove();
  }
  return svg;
}

function without(name, selector) {
  const svg = art(name);
  svg.querySelector(selector).remove();
  return svg;
}

// ---- Trees, animals, water and fireflies: put down once ----

// A tree is a still shadow, a trunk, a crown and, for a pine, a tip. Each part hangs in the one
// below it, so the bending adds up towards the top. The numbers are the joints in the drawing.
function tree(name, x, size, number) {
  const joint = (node, height) => {
    node.style.transformOrigin = `${30 * size}px ${height * size}px`;
    return node;
  };
  const crown = joint(box("div", "crown-sway", null, drawing(only(name, ".crown"), size)), 60);
  if (name === "tree-pine") {
    crown.append(joint(box("div", "crown-sway tip-sway", null, drawing(only(name, ".tip"), size)), 32));
  }
  const mover = joint(box("div", "mover tree", null, drawing(only(name, ".trunk"), size), crown), 84);
  // The wind needs 3.5 seconds to cross the map; neighbours are slightly out of step.
  mover.style.setProperty("--late", `${(x / 1440 * 3.5 + number * 0.37 % 0.6).toFixed(2)}s`);
  mover.style.setProperty("--bend", (0.8 + number * 0.23 % 0.35).toFixed(2));
  return [drawing(only(name, ".shadow"), size), mover];
}

function living([name, x, y, size], number) {
  const [width, height] = SIZES.get(name);
  const node = percent(box("div", "life"), x, y);
  if (name.startsWith("tree")) {
    node.append(...tree(name, x, size, number));
    return node;
  }
  const mover = box("div", `mover ${name}`);
  px(mover, 0, 0, width * size, height * size);
  if (name === "sheep") { // the head is the 5th shape in the drawing
    const head = "path:nth-of-type(5)";
    const nod = box("div", "head", null, drawing(only(name, head), size));
    mover.append(drawing(without(name, head), size), nod);
  } else {
    mover.append(drawing(art(name), size));
  }
  // A different start and speed for each, so nothing moves in step.
  mover.style.setProperty("--delay", `${-(number * 1.7 % 13)}s`);
  mover.style.setProperty("--slow", String(1 + (number % 5) * 0.09));
  node.append(mover);
  return node;
}

function dot(className, x, y, number) {
  const node = percent(box("span", className), x, y);
  node.style.setProperty("--delay", `${-(number * 1.3)}s`);
  node.style.setProperty("--slow", String(1 + (number % 4) * 0.17));
  return node;
}

// ---- The Town Hall ----

function buildTownHall() {
  const [x, y, size] = HALL.art;
  const [width, height] = HALL.size;
  const spot = percent(box("div", "spot"), ...HALL.anchor);
  const button = px(box("button", "building"), x - HALL.anchor[0], y - HALL.anchor[1],
                    width * size, height * size);
  button.type = "button";
  button.ariaLabel = "Town Hall, records and controls. Go in";
  button.addEventListener("click", () => openView("house"));
  const flag = box("div", "pennant", null, drawing(only("town-hall", ".flag path:last-child"), size));
  flag.style.transformOrigin = `${171.5 * size}px ${26 * size}px`;
  const second = el("span", "Records and controls");
  const sign = box("span", "box sign sun townsign", null, box("b", "letters", "Town Hall"), second);
  px(sign, HALL.sign[0] - x, HALL.sign[1] - y);
  button.append(drawing(without("town-hall", ".flag path:last-child"), size), flag, sign);
  const glow = px(box("div", "glow big"), x - HALL.anchor[0] - 60, y - HALL.anchor[1] + 40,
                  width * size + 120, height * size);
  spot.append(glow, button);
  hall = {spot, sign, second};
  return spot;
}

// ---- The seven lots ----

function lotSpot([x, y]) {
  return percent(box("div", "spot"), x, y);
}

function emptyLot(evicted) {
  const node = px(box("div", "lot"), -85, -52);
  node.append(box("div", "map-piece", null, art("empty-lot")),
              box("b", evicted ? "plank evicted" : "plank", evicted ? "Evicted" : "Empty lot"));
  return node;
}

function building(id, home, entry) {
  const [x, y, size] = home.art;
  const [width, height] = home.size;
  const button = px(box("button", "building"), x - home.lot[0], y - home.lot[1],
                    width * size, height * size);
  button.type = "button";
  button.addEventListener("click", () => openView("agent:" + id));
  if (id === "brightpage") {
    const beam = ".lighthouse-beam";
    const light = box("div", "beam", null, drawing(only(home.house, beam), size));
    light.style.transformOrigin = `${81 * size}px ${26 * size}px`;
    button.append(light, drawing(without(home.house, beam), size));
  } else {
    button.append(drawing(art(home.house), size));
  }
  entry.name = LOOK.get(id).sign;
  entry.chip = el("i");
  entry.sign = box("span", "box sign", null, el("b", entry.name), entry.chip);
  px(entry.sign, home.sign[0] - x, home.sign[1] - y);
  button.append(entry.sign);
  entry.button = button;
  const glow = px(box("div", "glow"), x - home.lot[0] - 20, y - home.lot[1] + 60,
                  width * size + 40, height * size - 20);
  return [glow, button];
}

// ---- Smoke: someone moved in, or was evicted ----

function puff(spot, old) {
  const cloud = box("div", "cloud");
  PUFF.forEach(([x, y, r], number) => {
    const circle = px(box("span", number % 3 ? "" : "shade"), x - r, y - r, r * 2, r * 2);
    cloud.append(circle);
  });
  const node = px(box("div", old ? "puff old" : "puff", null, cloud), 0, -PUFF_UP);
  spot.append(node);
  const animation = node.animate([
    {transform: "scale(.35)", opacity: 0},
    {transform: "scale(1)", opacity: 1, offset: 0.12},
    {transform: "scale(1.08)", opacity: 1, offset: 0.65},
    {transform: "scale(1.3) translateY(-30px)", opacity: 0}
  ], {duration: 2800, easing: "ease-out", fill: "forwards"});
  animation.addEventListener("finish", () => node.remove());
}

function drawLots(story) {
  const first = known === null;
  if (first) known = new Map();
  for (const [id, home] of HOMES) {
    const lives = story.village.get(id)?.home; // true, false (evicted) or undefined
    const kind = lives === true ? "home" : lives === false ? "evicted" : "empty";
    const entry = lots.get(id);
    if (entry.kind !== kind) {
      for (const old of entry.spot.querySelectorAll(".lot, .glow, .building")) old.remove();
      if (kind === "home") entry.spot.prepend(...building(id, home, entry));
      else entry.spot.prepend(emptyLot(kind === "evicted"));
      entry.kind = kind;
    }
    // Smoke only for a change seen while the page is open and the map is on screen.
    const changed = !first && ((kind === "home" && known.get(id) !== "home")
                               || (kind === "evicted" && known.get(id) !== "evicted"));
    if (changed && !byId("map").hidden && !still()) puff(entry.spot, kind === "evicted");
    known.set(id, kind);
    if (kind === "home") drawSign(story, id, entry);
  }
}

function drawSign(story, id, entry) {
  const score = story.scores.get(id);
  const moved = movedInJob(story, id);
  const fell = Boolean(moved) && moved.to < moved.from;
  const text = fell ? moved.text : String(score ?? "?");
  if (entry.chip.textContent !== text) entry.chip.textContent = text;
  entry.chip.classList.toggle("fell", fell);
  entry.sign.classList.toggle("sun", story.working?.id === id);
  const label = `${entry.name}, score ${score ?? "unknown"}. Open its profile`;
  if (entry.button.ariaLabel !== label) entry.button.ariaLabel = label;
}

function drawHallSign(story) {
  const yours = ["lesson_review", "pack_review"].includes(story.job?.status);
  const text = yours ? "Your turn: come in" : "Records and controls";
  if (hall.second.textContent !== text) hall.second.textContent = text;
  hall.sign.classList.toggle("yours", yours);
}

// ---- Who is working: three dots and smoke from the roof ----

function drawWorking(story) {
  const id = story.working?.id ?? "";
  const kind = id === "mayor" ? "hall" : lots.get(id)?.kind ?? "none";
  const key = `${id} ${kind}`;
  if (key === busyAt) return;
  busyAt = key;
  for (const node of busyThings) node.remove();
  busyThings = [];
  const place = id === "mayor" ? HALL : kind === "home" ? HOMES.get(id) : null;
  if (!place) return;
  const spot = id === "mayor" ? hall.spot : lots.get(id).spot;
  const middle = place.anchor ?? place.lot;
  const [x, y, size] = place.art;
  const at = ([dx, dy]) => [x - middle[0] + dx * size, y - middle[1] + dy * size];
  const dots = px(box("div", "box dots", null, el("span"), el("span"), el("span")),
                  ...at(place.dots));
  dots.role = "img";
  dots.ariaLabel = "Working";
  const smoke = px(box("div", "chimney", null, el("span"), el("span"), el("span")),
                   ...at(place.roof));
  busyThings = [smoke, dots];
  spot.append(...busyThings);
}

// ---- Letters: one envelope for each new message between the Mayor and a helper ----

// The road from the Town Hall to a building, as points in % of the map, so a letter stays on
// the road when the window changes size.
function roadPoints(id) {
  const path = byId(ROADS.get(id));
  const length = path.getTotalLength();
  return Array.from({length: 25}, (_, step) => {
    const point = path.getPointAtLength(length * step / 24);
    return [point.x / 14.4, point.y / 9];
  });
}

function fly(id) {
  const road = roads.get(id);
  if (road.flying || !road.waiting.length) return;
  const back = road.waiting.shift();
  if (byId("map").hidden) return fly(id);
  const points = roadPoints(id);
  if (back) points.reverse();
  const letter = box("div", "letter", null, box("div", "map-piece", null, art("letter")));
  byId("life").append(letter);
  road.flying = true;
  const animation = letter.animate(points.map(([x, y]) => ({transform: `translate(${x}%, ${y}%)`})),
                                   {duration: 3500, easing: "ease-in-out", fill: "both"});
  animation.addEventListener("finish", () => {
    letter.remove();
    road.flying = false;
    fly(id);
  });
}

function drawLetters(story) {
  const first = seenLetters === null;
  if (first) seenLetters = new Set();
  for (const message of story.messages) {
    if (seenLetters.has(message.id)) continue;
    seenLetters.add(message.id);
    if (first || still() || byId("map").hidden) continue;
    const back = message.receiver === "mayor";
    if (!back && message.sender !== "mayor") continue;
    const id = back ? message.sender : message.receiver;
    const road = roads.get(id);
    if (!road) continue;
    road.waiting.push(back);
    road.waiting.splice(0, road.waiting.length - 3); // at most 3 waiting
    fly(id);
  }
}

// ---- The news card. newsFor() picks the words, newsNodes() draws them. ----

const changeText = (story, c) => `${story.name(c.agent)} score, ${c.before} to ${c.after}`;

function attackNews(story) {
  const rows = [];
  const scored = new Set();
  for (const m of story.attackNow.rows.slice(0, 2)) {
    const signer = m.proven_signer;
    const row = {tag: "Blocked", color: "bad",
      title: signer === m.sender ? `Sent and signed by ${story.name(signer)}.`
        : `Claimed to be ${story.name(m.sender)}. `
          + (signer ? `Really signed by ${story.name(signer)}.` : "The signer has no account."),
      text: String(m.refusal ?? "")};
    // What faking a message cost the one who signed it, shown once.
    const change = story.log.map(scoreChange).find(c => c && c.agent === signer
                                                        && c.reason === "Impersonated another agent");
    if (change && !scored.has(signer)) {
      scored.add(signer);
      row.score = `${story.name(signer)}: ${change.before} to ${change.after}`;
    }
    rows.push(row);
  }
  const more = story.attackNow.count - rows.length;
  return {title: story.attackNow.title, rows, more, button: ["Open the full log", "log"]};
}

function endNews(story, title, reason) {
  const words = noScoreChanged(story)
    || story.changes.map(c => changeText(story, c)).join(". ");
  return {title, lines: [reason, words].filter(Boolean), button: ["Start a new job", "start"]};
}

// The last two things worth telling about this job, newest first.
function latestNews(story) {
  const found = [];
  for (const m of story.log) {
    if (found.length === 2) break;
    if (m.job !== story.job.id) continue;
    const change = scoreChange(m);
    let item = null;
    if (change && change.before === change.after) continue; // already at the top: no news
    if (change) item = {dot: "score", title: changeText(story, change)};
    else if (m.type === "task" && m.sender === "mayor" && isMessage(m)) {
      item = {dot: "hire", title: `The Mayor hired ${story.name(m.receiver)}`};
    } else if (isEvent(m) && m.sender === "code") item = {dot: "code", title: "Code check"};
    else if (isEvent(m) && m.sender === "parent") item = {dot: "you", title: "You"};
    if (item) found.push({...item, text: String(m.reason ?? "")});
  }
  return found.length
    ? {title: "Just now", items: found, button: ["Open the full log", "log"]} : null;
}

function newsFor(story) {
  const {job, wrong, tried, working} = story;
  if (story.attackNow) return attackNews(story);
  if (story.state.stopped || job?.status === "stopped") {
    const words = endNews(story, "Everything has stopped", "This job can't go on.");
    return job ? words : {...words, lines: ["This job can't go on."]};
  }
  if (job?.status === "failed") return endNews(story, "This job failed", story.endReason);
  if (wrong && story.open && tried.length
      && (tried.includes(job.maker) || working?.id === job.maker)) {
    const count = wrong.rows.length;
    return {title: `Code found ${count} wrong answer${count === 1 ? "" : "s"}`, sums: wrong.rows};
  }
  if (story.open || job?.status === "approved" || job?.status === "rejected") {
    return latestNews(story);
  }
  return null;
}

function newsNodes(news) {
  const body = box("div", "news-body");
  body.tabIndex = 0; // so it can be scrolled with the keyboard
  for (const line of news.lines ?? []) body.append(el("p", line));
  for (const row of news.rows ?? []) {
    const item = box("div", "news-item", null, box("span", "tag bad", row.tag), el("b", row.title));
    if (row.score) item.append(" ", box("span", "tag sun", row.score));
    item.append(el("p", "The network refused this message."));
    body.append(item);
  }
  if (news.more > 0) body.append(el("p", `${news.more} more in the full log.`));
  for (const sum of news.sums ?? []) {
    body.append(box("div", "slip sum", null, el("b", sum.sum), el("s", "Key: " + sum.key),
                    el("b", "Right: " + sum.right), box("span", "tag bad", "Wrong")));
  }
  for (const item of news.items ?? []) {
    body.append(box("div", `news-item dotted ${item.dot}`, null, el("b", item.title),
                    box("p", "clamp", item.text)));
  }
  const nodes = [box("h2", "letters", news.title), body];
  if (news.button) {
    const [label, view] = news.button;
    nodes.push(plainButton(label, () => view === "start" ? openStartCard() : openView(view)));
  }
  return nodes;
}

function drawNews(story) {
  const news = newsFor(story);
  const card = byId("news");
  const focused = card.contains(document.activeElement) ? document.activeElement : null;
  card.hidden = !news;
  card.classList.toggle("wide", Boolean(news?.rows));
  redraw("news", news, () => news ? newsNodes(news) : []);
  if (focused && !focused.isConnected) card.querySelector("button")?.focus();
}

// ---- The two functions main.js calls ----

function startVillage() {
  byId("status").classList.add("card");
  const life = byId("life");
  GLINTS.forEach(([x, y], number) => life.append(dot("glint", x, y, number)));
  LIFE.forEach((thing, number) => life.append(living(thing, number)));
  byId("lots").append(buildTownHall());
  for (const spare of SPARE_LOTS) {
    const spot = lotSpot(spare);
    spot.append(emptyLot(false));
    byId("lots").append(spot);
  }
  for (const [id, home] of HOMES) {
    const spot = lotSpot(home.lot);
    spot.append(emptyLot(false));
    lots.set(id, {spot, kind: "empty"});
    roads.set(id, {flying: false, waiting: []});
    byId("lots").append(spot);
  }
  FIREFLIES.forEach(([x, y], number) => byId("lots").append(dot("firefly", x, y, number)));
}

function drawVillage(story) {
  show("status-title", story.title);
  show("status-line", story.line);
  drawLots(story);
  drawHallSign(story);
  drawWorking(story);
  drawLetters(story);
  drawNews(story);
}
