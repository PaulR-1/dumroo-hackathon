// ---- chat.js: the Mayor's chat window (CHAT_PLAN.md) ----

const STATUS_WORDS = { // the Mayor is speaking
  drafting: "I'm drafting the lesson.",
  lesson_review: "The lesson is waiting for your approval.",
  working: "I'm getting the helpers to work.",
  pack_review: "The pack is waiting for your decision.",
  approved: "Finished: you approved the pack.",
  rejected: "Finished: you rejected the pack.",
  failed: "This job failed. The Town Hall has the reason.",
  stopped: "Everything has stopped."
};
const QUESTIONS = { // the start questions: field -> [question, short repeat]
  goal: ["What should Lia learn?", "So, what should Lia learn?"],
  free_minutes: ["How much free time does Lia have each day? For example: Mon 60, Tue 30",
                 "So, how much free time each day?"],
  daily_limit: ["What is the most minutes in one day?", "So, the most minutes in one day?"]
};
let seenJob = null;         // "id:status" the chat has already reacted to
let asking = null;          // the start question on screen
const answered = new Set(); // start questions already answered
let chatRequest = null;     // the running chat request
let chatCount = 0;          // raised by every send and by STOP, so late answers are dropped

function say(text, who = "Mayor") {
  const list = byId("chat-log");
  list.append(box("p", who === "You" ? "bubble mine" : "bubble", null,
                  box("strong", "unseen", who + ": "), text));
  if (byId("chat-body").hidden) byId("chat-new").hidden = false;
  list.scrollTop = list.scrollHeight; // scrolls the messages only, not the page
}

// The only things a chat answer can make the page do.
function act(action, value) {
  if (action === "open") openView(value);
  if (action === "theme" && (value === "day" || value === "night")) {
    setTheme(value);
  }
  if (action === "fill") applyFill(value);
}

function removeCard() {
  const card = byId("chat-card");
  if (card.contains(document.activeElement)) byId("chat-text").focus();
  card.replaceChildren();
}

// A new card never takes focus, so someone who is typing cannot press it by accident.
function showCard(label, lines, buttons) {
  removeCard();
  const card = el("div", null, el("p", label), ...lines, el("p", null, ...buttons));
  card.role = "group";
  card.ariaLabel = label;
  byId("chat-card").append(card);
  // The card takes room from the messages, so show the newest one again.
  byId("chat-log").scrollTop = byId("chat-log").scrollHeight;
}

// A choice that sends something. A refusal leaves the card there.
function choice(label, action, work, className) {
  return parentButton(label, action, async () => {
    const card = byId("chat-card").firstChild;
    byId("chat-text").focus();
    const result = await work();
    if (!result) return;
    say(result.message);
    if (result.ok && card === byId("chat-card").firstChild) removeCard();
  }, className);
}

// A choice that only looks or asks, then goes back to the box.
function look(label, action, work) {
  return parentButton(label, action, () => {
    byId("chat-text").focus();
    work();
  });
}

// What the form now holds, in words.
function understood(field) {
  if (field === "goal") return `Goal: ${byId("goal").value}`;
  if (field === "daily_limit") return `At most ${byId("limit").value || "?"} minutes a day`;
  const days = DAYS.map(day => `${day} ${byId("free-" + day).value || "?"}`);
  return `Free minutes: ${days.join(", ")}`;
}

function showStartCard() {
  asking = null;
  showCard("Start this job?", Object.keys(QUESTIONS).map(field => el("p", understood(field))), [
    choice("Start job", "start", startJob, "good"), " ",
    look("Change something", "start", showChangeCard)]);
  byId("chat-card").dataset.kind = "start";
  updateButtons();
}

function showChangeCard() {
  const names = {goal: "Goal", free_minutes: "Free time", daily_limit: "Daily limit"};
  showCard("What do you want to change?", [], Object.keys(names).map(field =>
    look(names[field], "start", () => {
      removeCard();
      asking = field;
      say(QUESTIONS[field][0]);
    })));
  byId("chat-card").dataset.kind = "change";
  updateButtons();
}

// The form was edited by hand: the card must not show old values.
function refreshStartCard() {
  if (byId("chat-card").dataset.kind === "start" && byId("chat-card").firstChild) showStartCard();
}

function nextQuestion() {
  const next = Object.keys(QUESTIONS).find(field => !answered.has(field));
  if (!next) {
    const wasUp = byId("chat-card").dataset.kind === "start" && byId("chat-card").firstChild;
    showStartCard();
    if (!wasUp) say("Check the summary below, then choose Start job or Change something.");
    return;
  }
  removeCard();
  asking = next;
  say(QUESTIONS[next][0]);
}

// Puts what the Mayor understood into the normal form. The parent still has to confirm.
function applyFill(value) {
  if (!value || job === undefined || OPEN_STATUSES.includes(job?.status)) return;
  const minutes = n => Number.isInteger(n) && n >= 0 && n <= 1440;
  const got = [];
  if (typeof value.goal === "string" && value.goal.trim() && value.goal.length <= 500) {
    byId("goal").value = value.goal;
    got.push("goal");
  }
  const days = DAYS.filter(day => minutes(value.free_minutes?.[day]));
  if (days.length) {
    // The form starts with sample values, so the first answer clears the days not named.
    if (!answered.has("free_minutes")) DAYS.forEach(day => { byId("free-" + day).value = 0; });
    days.forEach(day => { byId("free-" + day).value = value.free_minutes[day]; });
    got.push("free_minutes");
  }
  if (minutes(value.daily_limit)) {
    byId("limit").value = value.daily_limit;
    got.push("daily_limit");
  }
  if (!got.length) return;
  for (const field of got) {
    answered.add(field);
    say(understood(field));
  }
  nextQuestion();
}

function showDecisionCard(id, status) {
  if (status === "lesson_review") {
    showCard("The lesson is ready.", [], [
      choice("Approve lesson", "lesson", () => {
        const edited = byId("lesson-text"); // the text on the page, unsaved edits included
        return edited ? sendLesson(id, edited.value, true) : undefined;
      }, "good"), " ",
      look("Read or edit it first", "lesson", lookInside)]);
  }
  if (status === "pack_review") {
    showCard("The pack is ready.", [], [
      choice("Approve pack", "decision", () => decidePack(id, true), "good"), " ",
      choice("Reject pack", "decision", () => decidePack(id, false)), " ",
      look("Look at it first", "decision", lookInside)]);
  }
  byId("chat-card").dataset.kind = "decision";
  updateButtons();
}

// Reacts once to each new job or status.
function syncChat() {
  if (!parentCode || job === undefined) return;
  const now = job ? `${job.id}:${job.status}` : "none";
  if (now === seenJob) return;
  const first = seenJob === null;
  seenJob = now;
  removeCard();
  const open = OPEN_STATUSES.includes(job?.status);
  if (job && (open || !first)) say(STATUS_WORDS[job.status] ?? job.status);
  if (open) {
    asking = null;
    showDecisionCard(job.id, job.status);
  } else {
    answered.clear();
    nextQuestion();
  }
}

async function sendChat() {
  const input = byId("chat-text");
  const text = input.value.trim();
  if (!parentCode || !text) return;
  show("chat-warn", "");
  if (/^stop[\s.,;:!?]*$/i.test(text)) { // the same as the STOP button, even while waiting
    input.value = "";
    say(text, "You");
    stopNetwork();
    return;
  }
  if ([...text].length > 500) {
    show("chat-warn", "That is over 500 characters. Please shorten it.");
    return;
  }
  if (chatRequest) {
    show("chat-warn", "The Mayor is still answering. Your text is kept.");
    return;
  }
  input.value = "";
  say(text, "You");
  const mine = ++chatCount;
  const sent = asking;
  const request = chatRequest = new AbortController();
  const timer = setTimeout(() => request.abort(), 100000); // the server may try 45 s twice
  show("chat-thinking", "Thinking...");
  let answer, ok;
  try {
    const reply = await postAsParent("/parent/chat", {text, asking: sent}, request.signal);
    ok = reply.ok;
    answer = await reply.json();
  } catch {
    answer = null;
  }
  clearTimeout(timer);
  if (mine !== chatCount) return; // STOP was pressed meanwhile
  chatRequest = null;
  show("chat-thinking", "");
  show("chat-warn", "");
  if (!ok && !input.value) input.value = text; // not answered: the parent can send it again
  if (!answer) {
    say("No answer from the program. Check that it is running, then try again.");
  } else if (!ok) {
    say("Refused: " + (answer.refusal ?? "no reason given"));
  } else {
    if (answer.reply) say(answer.reply);
    act(answer.action, answer.value);
    if (answer.action === "none" && sent && sent === asking) say(QUESTIONS[sent][1]);
  }
}

// Enter sends, Shift+Enter is a new line. Arrows go to the card only when the box is empty.
function boxKey(event) {
  if (event.isComposing) return;
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    if (!event.repeat) sendChat();
  } else if ((event.key === "ArrowUp" || event.key === "ArrowDown") && !event.target.value) {
    const buttons = byId("chat-card").querySelectorAll("button:not(:disabled)");
    const found = buttons[event.key === "ArrowUp" ? buttons.length - 1 : 0];
    if (found) {
      event.preventDefault();
      found.focus();
    }
  }
}

function cardKey(event) {
  const buttons = [...byId("chat-card").querySelectorAll("button:not(:disabled)")];
  const at = buttons.indexOf(event.target);
  const step = {ArrowUp: -1, ArrowLeft: -1, ArrowDown: 1, ArrowRight: 1}[event.key];
  if (step) {
    event.preventDefault();
    buttons[(at + step + buttons.length) % buttons.length]?.focus();
  } else if (event.key === "Escape") {
    byId("chat-text").focus();
  } else if (event.key === "Enter" || event.key === " ") {
    // A held key never presses; with text in the box nothing is chosen.
    if (event.repeat) {
      event.preventDefault();
    } else if (byId("chat-text").value) {
      event.preventDefault();
      byId("chat-text").focus();
    }
  }
}

// ---- The window itself: hide, open, move ----

let shrunkByPage = false; // hidden because the parent went inside, not because they asked

function setChatOpen(open) {
  byId("chat-body").hidden = !open;
  byId("chat").classList.toggle("shrunk", !open);
  byId("chat-toggle").textContent = open ? "Hide" : "Open";
  byId("chat-toggle").ariaExpanded = String(open);
  if (open) {
    byId("chat-new").hidden = true;
    byId("chat-log").scrollTop = byId("chat-log").scrollHeight;
  }
  keepChatOnScreen();
}

function lookInside() {
  openView("house");
  shrinkChat(); // the parent wants to read, so get out of the way
}

function shrinkChat() {
  const hadFocus = byId("chat-body").contains(document.activeElement);
  shrunkByPage = true;
  setChatOpen(false);
  if (hadFocus) byId("chat-toggle").focus();
}

// Inside a house the window shrinks to its title bar, so it covers nothing, unless the parent
// is typing in it. It opens again on the map, unless the parent hid it.
function chatFollows(where) {
  const isOpen = !byId("chat-body").hidden;
  if (where !== "map" && isOpen && !byId("chat").contains(document.activeElement)) {
    shrinkChat();
  } else if (where === "map" && !isOpen && shrunkByPage) {
    shrunkByPage = false;
    setChatOpen(true);
  } else {
    keepChatOnScreen();
  }
}

function moveChat(left, top) {
  const chat = byId("chat"), app = byId("app");
  const fit = (value, most) => Math.max(8, Math.min(value, most - 8));
  chat.classList.add("moved");
  chat.style.left = fit(left, app.offsetWidth - chat.offsetWidth) + "px";
  chat.style.top = fit(top, app.offsetHeight - chat.offsetHeight) + "px";
}

function keepChatOnScreen() {
  const chat = byId("chat");
  if (chat.classList.contains("moved")) moveChat(chat.offsetLeft, chat.offsetTop);
}

function dragChat(down) {
  if (down.button !== 0 || down.target.closest("button")) return;
  const chat = byId("chat"), bar = byId("chat-bar");
  const scale = Number(byId("app").dataset.scale);
  const left = chat.offsetLeft, top = chat.offsetTop;
  const move = event => moveChat(left + (event.clientX - down.clientX) / scale,
                                 top + (event.clientY - down.clientY) / scale);
  const end = () => {
    bar.removeEventListener("pointermove", move);
    bar.removeEventListener("lostpointercapture", end);
  };
  bar.setPointerCapture(down.pointerId);
  bar.addEventListener("pointermove", move);
  bar.addEventListener("lostpointercapture", end);
}

// The same with the keyboard: arrow keys while the title bar has focus.
function nudgeChat(event) {
  const step = {ArrowLeft: [-30, 0], ArrowRight: [30, 0],
                ArrowUp: [0, -30], ArrowDown: [0, 30]}[event.key];
  if (!step || event.target !== byId("chat-bar")) return;
  event.preventDefault();
  moveChat(byId("chat").offsetLeft + step[0], byId("chat").offsetTop + step[1]);
}

// STOP drops an answer that is still on its way.
function dropChatAnswer() {
  chatCount += 1;
  chatRequest?.abort();
  chatRequest = null;
  show("chat-thinking", "");
}

function startChat() {
  byId("chat-send").addEventListener("click", () => { sendChat(); byId("chat-text").focus(); });
  byId("chat-text").addEventListener("keydown", boxKey);
  byId("chat-card").addEventListener("keydown", cardKey);
  byId("chat-toggle").addEventListener("click", () => {
    shrunkByPage = false;
    setChatOpen(byId("chat-body").hidden);
  });
  byId("chat-bar").addEventListener("pointerdown", dragChat);
  byId("chat-bar").addEventListener("keydown", nudgeChat);
  window.addEventListener("resize", keepChatOnScreen);
  for (const id of ["goal", "limit", ...DAYS.map(day => "free-" + day)]) {
    byId(id).addEventListener("input", refreshStartCard);
  }
}
