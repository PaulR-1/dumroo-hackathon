// ---- chat.js: the Mayor's chat window (CHAT_PLAN.md) ----

const STATUS_WORDS = { // the Mayor is speaking
  drafting: "I'm drafting the lesson.",
  lesson_review: "The lesson is waiting for your approval.",
  working: "I'm getting the helpers to work.",
  pack_review: "The pack is waiting for your decision.",
  approved: "Finished: you approved the pack.",
  rejected: "Finished: you rejected the pack.",
  failed: "This job could not be finished. The Town Hall has the reason.",
  stopped: "Everything has stopped."
};
const QUESTIONS = { // the start questions: field -> [question, short repeat]
  goal: ["What should Lia learn? Answer here, or change the card below.", "So, what should Lia learn?"],
  free_minutes: ["How many minutes is Lia free each day? For example: Mon 60 minutes, Tue 30 minutes."
                 + " You can also say hours.", "So, how many minutes is Lia free each day?"],
  daily_limit: ["What is the most work for one day? For example: 45 minutes, or 1 hour.",
                "So, what is the most work for one day, in minutes or hours?"]
};
let seenJob = null;         // "id:status" the chat has already reacted to
let asking = null;          // the start question on screen
const answered = new Set(); // start questions the parent answered, here or on the card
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
  if (action === "card") applyCard(value);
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

// ---- The start card: the one start form, in the chat ----

const FORM = {goal: ["goal"], free_minutes: DAYS.map(day => "free-" + day), daily_limit: ["limit"]};

// What the form now holds, in words.
function understood(field) {
  if (field === "goal") return `Goal: ${byId("goal").value}`;
  if (field === "daily_limit") return `At most ${minutesText(Number(byId("limit").value))} a day.`;
  const free = DAYS.map(day => [day, Number(byId("free-" + day).value)]);
  const some = free.filter(([, n]) => n).map(([day, n]) => `${day} ${minutesText(n)}`);
  const none = free.filter(([, n]) => !n).map(([day]) => day);
  return `Free time: ${some.join(", ") || "none"}.`
    + (some.length && none.length ? ` No free time on ${none.join(", ")}.` : "");
}

// What the parent did not say comes from the last job, or else from the sample values.
function prepareForm() {
  const old = id => !job ? byId(id).defaultValue : id === "goal" ? job.goal
    : id === "limit" ? job.daily_limit : job.free_minutes?.[id.slice("free-".length)] ?? 0;
  for (const [field, ids] of Object.entries(FORM)) {
    if (!answered.has(field)) ids.forEach(id => { byId(id).value = old(id); });
  }
  showSource();
}

function showSource() {
  const names = {goal: "goal", free_minutes: "free time", daily_limit: "daily limit"};
  const list = mine => Object.keys(names).filter(field => answered.has(field) === mine)
    .map(field => names[field]).join(", ");
  const from = job ? "From your last job" : "Sample values";
  show("start-from", !answered.size
    ? `${job ? "Values from your last job" : "Sample values"}. You can change them.`
    : [list(true) && `From you: ${list(true)}.`,
                      list(false) && `${from}: ${list(false)}.`].filter(Boolean).join(" "));
}

function nextQuestion() {
  asking = Object.keys(QUESTIONS).find(field => !answered.has(field)) ?? null;
  say(asking ? QUESTIONS[asking][0] : "Please check the card below, then press Start job.");
}

// Puts what the Mayor understood into the form. Returns the fields it filled.
function putInForm(value) {
  const minutes = n => Number.isInteger(n) && n >= 0 && n <= 1440;
  const got = [];
  if (typeof value.goal === "string" && value.goal.trim() && value.goal.length <= 500) {
    byId("goal").value = value.goal;
    got.push("goal");
  }
  const days = DAYS.filter(day => minutes(value.free_minutes?.[day]));
  if (days.length) {
    // The form starts with old values, so the first answer clears the days not named.
    if (!answered.has("free_minutes")) DAYS.forEach(day => { byId("free-" + day).value = 0; });
    days.forEach(day => { byId("free-" + day).value = value.free_minutes[day]; });
    got.push("free_minutes");
  }
  if (minutes(value.daily_limit)) {
    byId("limit").value = value.daily_limit;
    got.push("daily_limit");
  }
  for (const field of got) {
    answered.add(field);
    say(understood(field));
  }
  showSource();
  return got;
}

const canStart = () => job !== undefined && !OPEN_STATUSES.includes(job?.status);

// An answer to a start question.
function applyFill(value) {
  if (!value || !canStart() || !putInForm(value).length) return;
  if (asking) nextQuestion();
  else say("Please check the card below, then press Start job.");
}

// The parent wants to start: no more questions, the card is ready. Only its button starts a job.
function applyCard(value) {
  if (!canStart()) return;
  asking = null;
  if (value === "last") answered.clear();
  else if (value) putInForm(value);
  prepareForm();
}

// For the Town Hall's button.
function openStartCard() {
  shrunkByPage = false;
  setChatOpen(true);
  byId(byId("start-form").hidden ? "chat-toggle" : "goal").focus();
}

function formEdited(event) {
  const field = Object.keys(FORM).find(name => FORM[name].includes(event.target.id));
  answered.add(field);
  showSource();
  if (event.type === "change" && asking === field) nextQuestion();
}

async function pressStart() {
  const result = await startJob();
  if (result) say(result.message);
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
  byId("start-form").hidden = open;
  if (job && (open || !first)) say(STATUS_WORDS[job.status] ?? job.status);
  if (open) {
    asking = null;
    showDecisionCard(job.id, job.status);
  } else {
    answered.clear();
    prepareForm();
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
    say("The program did not answer. Please check that it is running, then try again.");
  } else if (!ok) {
    say(`That did not work: ${answer.refusal ?? "the program gave no reason"}.`);
  } else {
    if (answer.reply) say(answer.reply);
    act(answer.action, answer.value);
    if (answer.action === "none" && sent && sent === asking) say(QUESTIONS[sent][1]);
  }
}

// The choices on screen now: a decision, or Start job.
function cardButtons() {
  return [...document.querySelectorAll("#chat-card button:not(:disabled),"
                                       + " #start-form:not([hidden]) button:not(:disabled)")];
}

// Enter sends, Shift+Enter is a new line. Arrows go to the card only when the box is empty.
function boxKey(event) {
  if (event.isComposing) return;
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    if (!event.repeat) sendChat();
  } else if ((event.key === "ArrowUp" || event.key === "ArrowDown") && !event.target.value) {
    const buttons = cardButtons();
    const found = buttons[event.key === "ArrowUp" ? buttons.length - 1 : 0];
    if (found) {
      event.preventDefault();
      found.focus();
    }
  }
}

function cardKey(event) {
  if (event.target.tagName !== "BUTTON") return; // typing in the start card's boxes
  const buttons = cardButtons();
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
  byId("chat").classList.remove("moved"); // back to its own corner on every new screen
  byId("chat").style.left = byId("chat").style.top = "";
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
  const roof = place.now === "hall" ? 140 : 8; // in the Town Hall, keep off the signs on the roof
  const fit = (value, most, least = 8) => Math.max(least, Math.min(value, most - 8));
  chat.classList.add("moved");
  chat.style.left = fit(left, app.offsetWidth - chat.offsetWidth) + "px";
  chat.style.top = fit(top, app.offsetHeight - chat.offsetHeight, roof) + "px";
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
  byId("start").addEventListener("click", pressStart);
  byId("start-form").addEventListener("keydown", cardKey);
  byId("start-form").addEventListener("input", formEdited);
  byId("start-form").addEventListener("change", formEdited);
  // Keep the newest message in view when a card or a new line takes room from the messages.
  const list = byId("chat-log");
  let atEnd = true;
  list.addEventListener("scroll", () => {
    atEnd = list.scrollHeight - list.scrollTop - list.clientHeight < 30;
  });
  new ResizeObserver(() => { if (atEnd) list.scrollTop = list.scrollHeight; }).observe(list);
}
