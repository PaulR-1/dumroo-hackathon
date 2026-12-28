// ---- main.js: helpers, the parent's buttons, changing screens, new data every second ----

let parentCode = "";       // from the private link; kept only here
const busy = new Set();    // parent actions whose request is still running
const drawn = {};          // what each section was last drawn from
let job;                   // the newest job from /state (undefined until the first answer)
let story = null;          // the last readStory() result
let ready = false;         // Setup is finished (state.ready)
const place = {now: "map", tab: "work", agent: null}; // the screen the parent is on

// ---- Small helpers: text only ever goes in as plain text ----

function byId(id) {
  return document.getElementById(id);
}

function el(tag, text, ...children) {
  const node = document.createElement(tag);
  if (text !== undefined && text !== null) node.textContent = String(text);
  node.append(...children);
  return node;
}

// el() with a class name first: box("p", "small", "Hello")
function box(tag, className, text, ...children) {
  const node = el(tag, text, ...children);
  node.className = className;
  return node;
}

// A copy of one of our own drawings. Never call it with a name that came from data.
function art(name) {
  return byId("art-" + name).content.querySelector("svg").cloneNode(true);
}

function face(id) {
  const node = box("span", "face", null, art("face"));
  node.style.setProperty("--agent", (LOOK.get(id) ?? PLAIN).color);
  node.ariaHidden = "true";
  return node;
}

function paragraphs(text) {
  return String(text ?? "").split("\n").filter(line => line).map(line => el("p", line));
}

function localTime(time) {
  const date = new Date(time);
  return time && !isNaN(date)
    ? date.toLocaleTimeString([], {hour: "numeric", minute: "2-digit"}) : "";
}

function show(id, text) {
  if (byId(id).textContent !== text) byId(id).textContent = text;
  if (["message", "connection", "no-code"].includes(id)) byId(id).hidden = !text;
}

// Redraw a section only when its data changed, so typing, scrolling and focus are not lost.
function redraw(id, data, build) {
  const key = JSON.stringify(data) ?? "none";
  if (drawn[id] === key) return;
  try {
    byId(id).replaceChildren(...build());
    drawn[id] = key;
  } catch {
    byId(id).replaceChildren(el("p", "This part could not be shown."));
    delete drawn[id];
  }
}

// ---- The parent's private code and buttons ----

function readCode() {
  if (!location.hash.startsWith("#code=")) return;
  parentCode = location.hash.slice("#code=".length).replace(/[^\w-]/g, "");
  history.replaceState(null, "", location.pathname); // keep it off the screen
  show("message", "");
  updateButtons();
  if (job !== undefined) drawSetup(); // the code may arrive after the first /state
  syncChat();
}

function updateButtons() {
  for (const button of document.querySelectorAll("button[data-action]")) {
    button.disabled = !parentCode || busy.has(button.dataset.action);
  }
  byId("chat-text").disabled = byId("chat-send").disabled = !parentCode;
  show("chat-locked", parentCode ? "" : "Open the private link to chat with the Mayor.");
  show("no-code", parentCode ? "" : "View only: open the private link to use the buttons");
}

function parentButton(label, action, onClick, className = "") {
  const button = box("button", `box button ${className}`, label);
  button.type = "button";
  button.dataset.action = action;
  button.addEventListener("click", onClick);
  return button;
}

// A button that only changes what is on screen. It works without the private link.
function plainButton(label, onClick, className = "") {
  const button = box("button", `box button ${className}`, label);
  button.type = "button";
  button.addEventListener("click", onClick);
  return button;
}

// The only place the private code is sent from.
function postAsParent(path, body, signal) {
  return fetch(path, {
    method: "POST",
    headers: {"X-Parent-Code": parentCode},
    body: body ? JSON.stringify(body) : undefined,
    redirect: "error",
    signal
  });
}

// Returns {ok, message}, or nothing if it was not sent.
async function sendAsParent(action, path, body, done) {
  if (!parentCode || busy.has(action)) return;
  busy.add(action);
  updateButtons();
  notify("Sending...");
  let ok = false;
  let message = "The program did not answer. Please check that it is running, then look at the full log.";
  try {
    const reply = await postAsParent(path, body, AbortSignal.timeout(30000));
    const answer = await reply.json();
    ok = reply.ok;
    message = ok ? done : `That did not work: ${answer.refusal ?? "error " + reply.status}.`;
  } catch {
    // keep the "no answer" message
  } finally {
    busy.delete(action);
    updateButtons();
  }
  notify(message, ok ? 5000 : 15000);
  return {ok, message};
}

let noticeTimer;
function notify(message, forMs) {
  clearTimeout(noticeTimer);
  show("message", message);
  if (forMs) noticeTimer = setTimeout(() => show("message", ""), forMs);
}

// What the start card holds, as POST /parent/jobs takes it. notes: chat.js keeps them.
function formProfile(notes) {
  const minutes = id => byId(id).value === "" ? null : Number(byId(id).value);
  const free = DAYS.map(day => [day, minutes("free-" + day)]);
  const some = free.some(([, n]) => n !== null); // a day left empty is 0, once any day is filled in
  const text = id => byId(id).value.trim();
  return {nickname: text("nickname"), grade: text("grade"), goal: text("goal"), mistakes: text("mistakes"),
          notes, free_minutes: some ? Object.fromEntries(free.map(([day, n]) => [day, n ?? 0])) : null,
          daily_limit: minutes("limit")};
}

async function stopNetwork() {
  dropChatAnswer(); // any chat answer still on its way is thrown away
  const result = await sendAsParent("stop", "/parent/stop", null, "You pressed STOP.");
  if (result) say(result.message);
}

function sendLesson(jobId, text, approve) {
  return sendAsParent("lesson", `/parent/jobs/${jobId}/lesson`, {text, approve},
                      approve ? "Lesson approved." : "Changes saved.");
}

function decidePack(jobId, approve) {
  return sendAsParent("decision", `/parent/jobs/${jobId}/decision`, {approve},
                      approve ? "Pack approved." : "Pack rejected.");
}

// ---- Changing screens ----

// The one place that changes what the parent is looking at. It leaves focus alone.
// view: "map", "house" (the Town Hall, on the tab that matters now), "work", "lesson",
// "agents", "log" or "agent:<id>".
function openView(view) {
  const text = String(view);
  if (text.startsWith("agent:")) {
    const id = text.slice("agent:".length);
    if (!story?.scores.has(id)) return;
    place.now = "profile";
    place.agent = id;
  } else if (text === "map") {
    place.now = "map";
  } else {
    place.now = "hall";
    place.tab = text !== "house" ? text : job?.status === "lesson_review" ? "lesson" : "work";
  }
  showPlace();
}

function showPlace() {
  const app = byId("app");
  const moved = app.dataset.place !== place.now;
  app.dataset.place = place.now;
  byId("map").hidden = place.now !== "map";
  byId("hall").hidden = place.now !== "hall";
  byId("profile").hidden = place.now !== "profile";
  byId("to-map").hidden = place.now === "map";
  for (const tab of ["work", "lesson", "agents", "log"]) {
    byId("panel-" + tab).hidden = place.tab !== tab;
    byId("tab-" + tab).ariaSelected = String(place.tab === tab);
    byId("tab-" + tab).tabIndex = place.tab === tab ? 0 : -1;
  }
  if (moved) chatFollows(place.now);
  if (story) drawPlace();
}

function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  const next = theme === "night" ? "Day" : "Night";
  byId("theme").replaceChildren(art(next === "Day" ? "icon-sun" : "icon-moon"), next);
}

// The page is drawn 900 high and at least 1440 wide, then scaled to fit the window.
function fitWindow() {
  const scale = Math.max(0.45, Math.min(innerWidth / 1440, innerHeight / 900));
  const app = byId("app");
  app.style.width = Math.max(1440, innerWidth / scale) + "px";
  app.style.height = Math.max(900, innerHeight / scale) + "px";
  app.style.transform = scale === 1 ? "none" : `scale(${scale})`;
  app.dataset.scale = scale;
}

// ---- Keeping the page up to date ----

function draw(state, agents) {
  job = state.job;
  ready = state.ready === true;
  story = readStory(state, agents);
  show("login", `Using your ${state.login}`);
  byId("stop").hidden = !story.open;
  drawPlace();
  drawLesson(story); // on every screen: the chat can approve the text in the box from the map
  updateButtons();
  drawSetup();
  syncChat();
  document.dispatchEvent(new Event("drawn")); // sound.js listens
}

function drawPlace() {
  drawVillage(story); // always, so nothing that happened is missed
  if (place.now === "hall") drawHall(story);
  if (place.now === "profile") drawProfile(story, place.agent);
  updateButtons(); // new buttons start switched off without the private link
}

async function getJson(path) {
  const reply = await fetch(path, {signal: AbortSignal.timeout(10000)});
  if (!reply.ok) throw new Error("bad reply");
  return reply.json();
}

// The next round is only booked when this one is over, so requests never overlap.
async function poll() {
  try {
    const state = await getJson("/state");
    const agents = await getJson("/agents");
    draw(state, agents);
    show("connection", "");
  } catch {
    show("connection", "Can't reach the program. This page may be out of date. Trying again.");
  }
  setTimeout(poll, 1000);
}

function startPage() {
  byId("stop").addEventListener("click", stopNetwork);
  byId("to-map").addEventListener("click", () => openView("map"));
  byId("theme").addEventListener("click", () =>
    setTheme(document.documentElement.dataset.theme === "night" ? "day" : "night"));
  byId("start-form").addEventListener("submit", event => event.preventDefault());
  window.addEventListener("hashchange", readCode);
  window.addEventListener("resize", fitWindow);
  fitWindow();
  setTheme("day");
  startVillage();
  startHall();
  startChat();
  readCode();
  showPlace();
  updateButtons();
  poll();
}
