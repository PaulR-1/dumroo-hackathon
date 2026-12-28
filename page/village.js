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

// Living things: [drawing, x, y, size]. x and y are the top left corner. Sheep and ducks also
// have the number of their script in ANIMALS.
const LIFE = [
  ["tree-pine", 4, 114.56, 1.2], ["tree-pine", 56, 144.67, 0.9], ["tree-round", 20, 216.3, 1],
  ["tree-fruit", 505, 34, 0.95], ["tree-fruit", 710, 46.3, 1],
  ["tree-round", 761, 83.04, 0.8], ["tree-pine", 1215, 165, 1], ["tree-round", 1294, 149.56, 1.2],
  ["tree-fruit", 1365, 216.3, 1], ["tree-pine", 1123, 254.67, 0.9], ["tree-round", 30, 516.3, 1],
  ["tree-fruit", 372, 575, 1], ["tree-pine", 616, 776.3, 1], ["tree-pine", 675, 806, 0.8],
  ["tree-round", 306, 673.04, 0.8], ["tree-fruit", 1365, 476.3, 1],
  ["tree-round", 1056, 623.04, 0.8], ["tree-fruit", 872, 350, 0.75],
  ["sailboat", 1273.25, 678.74, 1.15], ["duck", 1150, 768, 1, 0],
  ["duck", 1230, 787, 0.8, 1], ["sheep", 801, 152, 1, 0], ["sheep", 1052, 451, 0.9, 1],
  ["sheep", 560, 841, 0.9, 2]];
const SIZES = new Map([["tree-pine", [60, 90]], ["tree-round", [60, 90]],
  ["tree-fruit", [60, 90]], ["sailboat", [90, 90]], ["duck", [46, 34]], ["sheep", [52, 42]]]);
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
// a sheep's leg can move while the rest stays still.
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

// ---- Sheep and ducks. Each animal has a script, and film() turns it into movement. ----
// Everything moves with transform and opacity only. A sheep's legs are worked out from how far it
// has walked, not from the clock, so a foot on the ground stays where it is.

const STEP = 6.4;     // how far a sheep goes in one step
const LEG = 11;       // from hip to ground
const WAKE = 15;      // how far apart a duck's ripples are

// One loop per animal: [what, how long in seconds], or for walk: [what, how many steps].
const SHEEP_SCRIPTS = [
  [["graze", 5.4], ["look", 1.1], ["walk", 4], ["look", 1.7], ["graze", 3.3], ["look", .6],
   ["turn"], ["look", .9], ["walk", 2], ["graze", 6.1], ["walk", 2], ["look", 2.2], ["turn"]],
  [["look", 1.6], ["walk", 3], ["graze", 4.5], ["look", 2.4], ["graze", 2.7], ["look", .5],
   ["turn"], ["graze", 5.2], ["look", 1], ["walk", 3], ["look", .8], ["turn"], ["graze", 3.6]],
  [["graze", 7.2], ["look", .7], ["walk", 2], ["look", 1.3], ["walk", 2], ["turn"], ["graze", 4.1],
   ["look", 1.9], ["graze", 2.6], ["look", .5], ["walk", 4], ["graze", 3], ["look", .8], ["turn"]]];
// For swim: [what, how far, how long in seconds].
const DUCK_SCRIPTS = [
  [["float", 2.1], ["swim", 34, 5.2], ["float", 1], ["turn"], ["float", 3.4], ["swim", 14, 2.8],
   ["float", 1.8], ["swim", 20, 3.6], ["float", .7], ["turn"]],
  [["swim", 18, 3.3], ["float", 2.7], ["swim", 12, 2.5], ["float", .8], ["turn"], ["float", 1.5],
   ["swim", 30, 4.6], ["float", 4.2], ["turn"], ["float", 1.2]]];

// Which script each animal follows, and how many seconds into it it starts.
const ANIMALS = {sheep: [[SHEEP_SCRIPTS[0], 0], [SHEEP_SCRIPTS[1], 9], [SHEEP_SCRIPTS[2], 17]],
                 duck: [[DUCK_SCRIPTS[0], 0], [DUCK_SCRIPTS[1], 5]]};

// From 0 to 1 with a soft start and a soft stop, and an even pace between them.
function glide(t, soft) {
  const top = 1 / (1 - soft);
  if (t < soft) return top * t * t / (2 * soft);
  if (t > 1 - soft) return 1 - top * (1 - t) ** 2 / (2 * soft);
  return top * (t - soft / 2);
}

function film(script, start, size) {
  const long = n => `${(n * size).toFixed(2)}px`; // the drawing's lengths, at this animal's size
  const parts = {};
  const put = (part, time, transform, more) =>
    (parts[part] ??= []).push({time, transform, ...more});
  let now = 0;
  let x = 0;
  let turned = 0;     // 0 faces the way it is drawn, 180 the other way
  const place = (time, more, lean = 0) => put("all", time,
    `translateX(${long(x)}) perspective(${long(260)}) rotateY(${turned}deg) rotate(${lean}deg)`, more);
  const ahead = () => turned % 360 ? -start : start; // which way is forward: -1 left, 1 right

  const acts = {
    look(seconds) { now += seconds; },
    float(seconds) { now += seconds; },
    turn() { // like a piece of paper: over, a little too far, and back
      place(now, {easing: "cubic-bezier(.45, 0, .3, 1)"});
      turned += 190;
      place(now + .85, {easing: "ease-in-out"});
      turned -= 10;
      place(now += 1.25);
    },
    graze(seconds) {
      const up = `translate(${long(0)}, ${long(0)}) rotate(0deg)`;
      const down = (dy, angle) => `translate(${long(-2)}, ${long(8 + dy)}) rotate(${-56 + angle}deg)`;
      const end = now + seconds;
      const soft = {easing: "ease-in-out"};
      put("head", now, up, soft);
      put("head", now += .9, down(0, 0), soft);
      for (let bite = 0; now < end - 1.3; bite++) { // chews: a few bites, then a short rest
        put("head", now += .2, down(-.9, 5), soft);
        put("head", now += .2, down(0, 0), soft);
        if (bite % 4 === 3) put("head", now += .55, down(0, 0), soft);
      }
      put("head", now, down(0, 0), soft);
      put("head", now = Math.max(end, now + .7), up, soft);
    },
    walk(steps) {
      const seconds = steps * .52 + .35;
      const from = x;
      const frames = Math.round(seconds / .05);
      for (let i = 0; i <= frames; i++) {
        const time = now + seconds * i / frames;
        const done = steps * glide(i / frames, .2);      // steps so far
        x = from + ahead() * done * STEP;
        place(time);
        const swell = Math.min(1, 2 * done, 2 * (steps - done));
        for (const [pair, shift] of [["pair1", 0], ["pair2", 1]]) {
          const beat = (done + shift + .5) % 2;           // 0 to 1 on the ground, 1 to 2 in the air
          const back = beat < 1 ? beat - .5 : 1.5 - beat;
          const angle = Math.asin(back * STEP / LEG);
          const lift = beat < 1 ? 0 : 1.9 * swell * Math.sin(Math.PI * (beat - 1));
          put(pair, time, `translateY(${long(LEG * (1 - Math.cos(angle)) - lift)}) `
            + `rotate(${(-angle * 57.3).toFixed(1)}deg)`);
        }
        const hop = Math.sin(Math.PI * done) ** 2;
        put("body", time, `translateY(${long(-1.5 * hop)})`);
      }
      now += seconds;
    },
    swim(far, seconds) {
      const from = x;
      const frames = Math.round(seconds / .1);
      for (let i = 0; i <= frames; i++) {
        const t = i / frames;
        const time = now + seconds * t;
        const done = far * glide(t, .45);
        const speed = Math.min(1, t / .45, (1 - t) / .45);
        x = from + ahead() * done;
        place(time, {}, (-2.5 * Math.sin(2 * Math.PI * t)).toFixed(2)); // chest up, then down
        [0, .5].forEach((shift, n) => { // a ripple stays where it was made, grows and fades
          const age = (done / WAKE + shift) % 1;
          put("ripple" + (n + 1), time, `translateX(${long(-age * WAKE)}) `
            + `scale(${(.7 + age * .7).toFixed(2)})`,
            {opacity: (speed * Math.sin(Math.PI * age) * .9).toFixed(2)});
        });
      }
      now += seconds;
    }
  };
  place(0);
  for (const [act, ...how] of script) acts[act](...how);
  if (Math.abs(x) > .01 || turned % 360) throw new Error("this script does not end where it starts");
  place(now);
  for (const frames of Object.values(parts)) { // hold the first and last pose to the ends
    const {time, ...first} = frames[0];
    if (time > 0) frames.unshift({time: 0, ...first});
    const {time: end, easing, ...last} = frames.at(-1);
    if (end < now) frames.push({time: now, ...last});
  }
  return {seconds: now, parts};
}

const animalMoves = []; // every movement of the sheep and ducks

function animate(node, frames, seconds, begin, more) {
  animalMoves.push(node.animate(frames, {duration: seconds * 1000, iterations: Infinity,
                                         delay: -begin * 1000, ...more}));
}

// Reduced motion can be turned on or off while the page is open.
function stillOrMoving() {
  for (const move of animalMoves) still() ? move.cancel() : move.play();
}

// A box that moves, with its part of the drawing in it. joint: the point it turns around.
function joined(className, size, [x, y], ...inside) {
  const node = box("div", className, null, ...inside);
  node.style.transformOrigin = `${x * size}px ${y * size}px`;
  return node;
}

function animal(name, size, which) {
  const [script, begin] = ANIMALS[name][which];
  const part = (selector, className, joint, ...inside) =>
    joined(className, size, joint, drawing(only(name, selector), size), ...inside);
  let all;
  let parts;
  if (name === "sheep") {
    const legs = [25, 40, 18.5, 33.5].map((x, n) => part(`.leg-${n + 1}`, "moves", [x, 28]));
    const head = part(".head", "moves", [17, 15]);
    const body = part(".body", "moves", [29, 28], head);
    all = joined("moves", size, [29, 39], drawing(only(name, ".shade"), size), ...legs, body);
    parts = {all: [all], body: [body], head: [head], pair1: [legs[0], legs[3]],
             pair2: [legs[1], legs[2]]};
  } else {
    const wakes = [1, 2].map(() => part(".ripple", "moves wake", [5, 27]));
    const body = part(".body", "moves", [21, 27]);
    all = joined("moves", size, [21, 27], ...wakes, body, drawing(only(name, ".water"), size));
    parts = {all: [all], ripple1: [wakes[0]], ripple2: [wakes[1]]};
    animate(body, [{transform: `translateY(${-.8 * size}px) rotate(-1.8deg)`},
                   {transform: `translateY(${1.2 * size}px) rotate(1.8deg)`}],
            1.5 + begin * .04, begin * .3, {easing: "ease-in-out", direction: "alternate"});
  }
  const movie = film(script, name === "sheep" ? -1 : 1, size);
  for (const [key, nodes] of Object.entries(parts)) {
    const frames = movie.parts[key].map(({time, ...frame}) =>
      ({...frame, offset: Math.min(1, time / movie.seconds)}));
    for (const node of nodes) animate(node, frames, movie.seconds, begin);
  }
  return all;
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

function living([name, x, y, size, which], number) {
  const [width, height] = SIZES.get(name);
  const node = percent(box("div", "life"), x, y);
  if (name.startsWith("tree")) {
    node.append(...tree(name, x, size, number));
    return node;
  }
  if (ANIMALS[name]) {
    node.classList.add("animal");
    node.append(px(animal(name, size, which), 0, 0, width * size, height * size));
    return node;
  }
  const mover = box("div", `mover ${name}`);
  px(mover, 0, 0, width * size, height * size);
  mover.append(drawing(art(name), size));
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
  stillOrMoving();
  matchMedia("(prefers-reduced-motion: reduce)").addEventListener("change", stillOrMoving);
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
