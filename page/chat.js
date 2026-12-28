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
// The start questions, in order. X is the nickname. A new question is one new line here.
const QUESTIONS = [
  ["nickname", "What should I call your student? A nickname is best."],
  ["grade", "What grade is X in?"],
  ["goal", "What should X learn?"],
  ["mistakes", "What does X get wrong? Describe it or paste a quiz."],
  ["notes", "Do you have notes you trust? Adding them helps me make this fit X better."
            + " You can skip this."],
  ["free_minutes", "When is X free this week? For example: Mon 45 minutes, Tue 1 hour."],
  ["daily_limit", "What is the most X should do in one day?"]
];
let seenJob = null;         // "id:status" the chat has already reacted to
let asking = null;          // the start question on screen, or "confirm" for the grade
let gradeSure = false;      // the parent has said the grade is right
let student = null;         // the remembered student, as /parent/student gave it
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
  if (action === "forget") askForget();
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

// ---- The questions, and the start card that sums them up ----

const FORM = {nickname: ["nickname"], grade: ["grade"], goal: ["goal"], mistakes: ["mistakes"],
              notes: ["notes"],
              free_minutes: DAYS.map(day => "free-" + day), daily_limit: ["limit"]};
const MISSING = {nickname: "the nickname", grade: "the grade", goal: "what to learn",
                 mistakes: "what goes wrong now", free_minutes: "the free time",
                 daily_limit: "the most work in one day"};

const called = () => byId("nickname").value.trim() || "your student";
const question = field => QUESTIONS.find(([name]) => name === field)[1].replaceAll("X", called);

// What the parent's answer was understood as. "" when their own words say it already.
function understood(field) {
  if (field === "goal") return `Goal: ${byId("goal").value}`;
  if (field === "mistakes") return "I have noted that.";
  if (field === "daily_limit") return `At most ${minutesText(Number(byId("limit").value))} a day.`;
  if (field !== "free_minutes") return "";
  const free = DAYS.map(day => [day, Number(byId("free-" + day).value)]);
  const some = free.filter(([, n]) => n).map(([day, n]) => `${day} ${minutesText(n)}`);
  const none = free.filter(([, n]) => !n).map(([day]) => day);
  return `Free time: ${some.join(", ") || "none"}.`
    + (some.length && none.length ? ` No free time on ${none.join(", ")}.` : "");
}

function clearForm() {
  Object.values(FORM).flat().forEach(id => { byId(id).value = ""; });
  answered.clear();
  gradeSure = false;
  asking = null;
  byId("start-form").hidden = true;
  show("start-from", "");
}

function showForm(from = "Nothing starts until you press Start job.") {
  asking = null;
  byId("start-form").hidden = false;
  byId("forget").hidden = !student;
  show("start-from", from);
  updateButtons();
}

function nextQuestion() {
  if (answered.has("grade") && !gradeSure) return askGrade();
  const next = QUESTIONS.find(([field]) => !answered.has(field));
  if (next) {
    asking = next[0];
    say(question(asking));
    if (asking === "notes") showNotesCard();
  } else {
    showForm();
    say("Please check the card below, then press Start job.");
  }
}

function askGrade() {
  asking = "confirm";
  const grade = byId("grade").value;
  const words = `${/^([0-9]|K$)/.test(grade) ? "Grade " + grade : grade}, right?`;
  say(words);
  showCard("Is the grade right?", [], [look("Yes", "start", () => gradeIs(true)), " ",
                                       look("No", "start", () => gradeIs(false))]);
  updateButtons();
}

function gradeIs(right) {
  removeCard();
  gradeSure = right;
  if (!right) {
    answered.delete("grade");
    byId("grade").value = "";
  }
  nextQuestion();
}

// ---- The parent's trusted notes (optional) ----

const NOTES_FILE_LIMIT = 2 * 1024 * 1024; // bytes

function showNotesCard() {
  const input = el("input");
  input.type = "file";
  input.id = "notes-file";
  input.className = "unseen";
  input.accept = ".pdf,.txt,application/pdf,text/plain";
  input.addEventListener("change", () => chooseFile(input));
  const label = box("label", "button box main file", "Choose a file", input);
  label.htmlFor = input.id;
  showCard("A PDF or a text file, or paste your notes below.", [], [
    label, " ", look("Skip", "start", () => useNotes(""))]);
  updateButtons();
}

async function chooseFile(input) {
  const file = input.files[0];
  input.value = ""; // the same file can be chosen again
  if (!file) return;
  if (file.size > NOTES_FILE_LIMIT) return say("That file is over 2 MB. Please choose a smaller one.");
  const url = await new Promise(done => {
    const reader = new FileReader();
    reader.addEventListener("load", () => done(reader.result));
    reader.readAsDataURL(file);
  });
  readNotes(null, url.slice(url.indexOf(",") + 1)); // the part after "base64,"
}

// The parent has the last word: these notes, or none. Then the next question.
function useNotes(text) {
  dropChatAnswer(); // notes still being read are thrown away
  removeCard();
  byId("notes").value = text;
  answered.add("notes");
  nextQuestion();
}

// Sends pasted text or a file to be read and judged. A late answer is dropped, like chat answers.
async function readNotes(text, file) {
  if (chatRequest) {
    show("chat-warn", "The Mayor is still answering. Please try again in a moment.");
    return;
  }
  const mine = ++chatCount;
  const request = chatRequest = new AbortController();
  const timer = setTimeout(() => request.abort(), 150000); // a PDF, then up to two 60 s tries
  show("chat-thinking", "Reading your notes...");
  const typed = id => byId(id).value.trim();
  let answer, ok;
  try {
    const reply = await postAsParent("/parent/material", {goal: typed("goal"), grade: typed("grade"),
      mistakes: typed("mistakes"), text, file}, request.signal);
    ok = reply.ok;
    answer = await reply.json();
  } catch {
    answer = null;
  }
  clearTimeout(timer);
  if (mine !== chatCount) return; // STOP, Skip or a new job
  chatRequest = null;
  show("chat-thinking", "");
  show("chat-warn", "");
  if (!ok && text && !byId("chat-text").value) byId("chat-text").value = text;
  if (!answer) return say("The program did not answer. Please check that it is running, then try again.");
  if (!ok) return say(answer.refusal ?? "I could not read that.");
  showJudgement(answer);
}

function showJudgement({checked, wrong, warning, advice, reason, notes}) {
  const sums = checked === 1 ? "1 sum" : `${checked} sums`;
  if (checked) {
    say(wrong.length ? `Code checked ${sums}. Wrong: ${wrong.join("; ")}.`
      : `Code checked ${sums} and ${checked === 1 ? "it is" : "they are"} right.`);
  }
  if (warning) say(warning);
  say(`${advice === "use" ? "I would use it." : "I would not use it."} ${reason}`);
  const shown = el("p", notes);
  shown.className = "notes";
  shown.tabIndex = 0; // long notes scroll, also with the keyboard
  showCard("Notes for the helpers:", [shown], [
    look("Use it", "start", () => useNotes(notes)), " ",
    look("Leave it out", "start", () => useNotes(""))]);
  updateButtons();
  byId("chat-log").scrollTop = byId("chat-log").scrollHeight; // the card took room
}

// Puts what the Mayor understood into the form. Returns the fields it filled.
function putInForm(value) {
  const minutes = n => Number.isInteger(n) && n >= 0 && n <= 1440;
  const got = [];
  for (const field of ["nickname", "grade", "goal", "mistakes", "notes"]) {
    const text = value[field];
    if (typeof text !== "string" || !text.trim() || text.length > byId(field).maxLength) continue;
    if (field === "grade" && text !== byId(field).value) gradeSure = false;
    byId(field).value = text;
    got.push(field);
  }
  const days = DAYS.filter(day => minutes(value.free_minutes?.[day]));
  if (days.length) {
    // The first answer sets the days not named to 0.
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
    if (understood(field)) say(understood(field));
  }
  return got;
}

const canStart = () => job !== undefined && !OPEN_STATUSES.includes(job?.status);

// An answer to a start question.
function applyFill(value) {
  if (!value || !canStart()) return;
  const onScreen = asking; // the question before this answer
  if (!putInForm(value).length) return;
  removeCard();
  if (!byId("start-form").hidden) say("I changed the card below. Please check it.");
  else if (onScreen) nextQuestion();
  else showForm();
}

// The parent wants to start: no more questions, the card is ready. Only its button starts a job.
function applyCard(value) {
  if (!canStart()) return;
  removeCard();
  if (value === "last" && student) return useStudent();
  if (value === "last") say("I have no student saved, so the card starts empty.");
  else if (value) putInForm(value);
  gradeSure = true; // it is on the card for the parent to check
  showForm();
}

function useStudent() {
  removeCard();
  clearForm();
  gradeSure = true;
  Object.values(FORM).flat().forEach(id => {
    byId(id).value = id === "limit" ? student.daily_limit
      : id.startsWith("free-") ? student.free_minutes?.[id.slice("free-".length)] ?? 0 : student[id] ?? "";
  });
  Object.keys(FORM).forEach(field => answered.add(field));
  showForm("Saved from last time. You can change anything.");
  say("Please check the card below, then press Start job.");
}

function startOver() {
  removeCard();
  clearForm();
  nextQuestion();
}

// No job is open: offer the remembered student, or ask from the start.
async function greet() {
  const mine = seenJob;
  let found = null;
  try {
    const reply = await postAsParent("/parent/student", null, AbortSignal.timeout(10000));
    if (reply.ok) found = (await reply.json()).student;
  } catch {
    // no answer is the same as no student
  }
  if (mine !== seenJob || asking || !byId("start-form").hidden) return; // the parent moved on
  student = found;
  if (!student) return nextQuestion();
  const name = student.nickname;
  say(`Welcome back. Is this for ${name} again?`);
  showCard("Your saved student", [], [
    look(`Yes, use ${name}`, "start", useStudent), " ",
    look("Someone else", "start", startOver), " ",
    look("Forget this student", "forget", askForget)]);
  updateButtons();
}

// The confirm step. Nothing is deleted until "Yes, forget" is pressed.
function askForget() {
  const name = student?.nickname ?? "this student";
  const card = byId("chat-card"), form = byId("start-form");
  const before = [...card.children], formWas = form.hidden;
  form.hidden = true;
  showCard(`Forget ${name}?`, [el("p", "This deletes everything saved here about the student, including"
      + " the lessons, worksheets and week plans of every job. Scores stay. It can't be undone.")], [
    parentButton(`Yes, forget ${name}`, "forget", forget, "danger"), " ",
    look(`Keep ${name}`, "forget", () => {
      card.replaceChildren(...before);
      form.hidden = formWas;
    })]);
  updateButtons();
}

async function forget() {
  byId("chat-text").focus();
  const result = await sendAsParent("forget", "/parent/student/forget", null,
                                    "I have forgotten that student.");
  if (!result) return;
  if (!result.ok) return say(result.message);
  student = null;
  byId("chat-log").replaceChildren();
  byId("chat-text").value = "";
  removeCard();
  clearForm();
  say(result.message);
  job = null; // the next /state says the same
  seenJob = "none";
  nextQuestion();
}

// For the Town Hall's button.
function openStartCard() {
  shrunkByPage = false;
  setChatOpen(true);
  byId(byId("start-form").hidden ? "chat-toggle" : "nickname").focus();
}

function formEdited(event) {
  const field = Object.keys(FORM).find(name => FORM[name].includes(event.target.id));
  answered.add(field);
  if (field === "grade") gradeSure = true;
}

async function pressStart() {
  const profile = formProfile(byId("notes").value.trim());
  const missing = Object.keys(MISSING).filter(field => [null, ""].includes(profile[field]));
  if (missing.length) {
    say(`Please fill in ${missing.map(field => MISSING[field]).join(", ")}.`);
    byId(FORM[missing[0]][0]).focus();
    return;
  }
  const result = await sendAsParent("start", "/parent/jobs", profile, "The job has started.");
  if (!result) return;
  if (result.ok) student = profile;
  say(result.message);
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
  if (!ready || !parentCode || job === undefined) return; // no questions before Setup
  const now = job ? `${job.id}:${job.status}` : "none";
  if (now === seenJob) return;
  const first = seenJob === null;
  seenJob = now;
  removeCard();
  const open = OPEN_STATUSES.includes(job?.status);
  if (asking === "notes") dropChatAnswer(); // a new job drops notes still being read
  clearForm();
  if (job && (open || !first)) say(STATUS_WORDS[job.status] ?? job.status);
  if (open) showDecisionCard(job.id, job.status);
  else greet();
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
  if ([...text].length > 4000) {
    show("chat-warn", asking === "notes" ? "That is over 4000 characters. Please choose a .txt file."
      : "That is over 4000 characters. Please shorten it.");
    return;
  }
  if (chatRequest) {
    show("chat-warn", "The Mayor is still answering. Your text is kept.");
    return;
  }
  input.value = "";
  say(text, "You");
  if (asking === "notes") { // all but a short question or a command is the notes
    if (/^(skip|no)[\s.!]*$/i.test(text)) return useNotes("");
    const question = text.endsWith("?") && !text.includes("\n") && text.length <= 80;
    const command = !text.includes("\n")
      && /^(please )?(show|open|go|take me|switch|start a|forget (this|the|my) student)\b/i.test(text);
    if (!question && !command) return readNotes(text, null);
  }
  if (asking === "confirm") { // yes or no is read here; anything else may correct the grade
    if (/^(yes|y|yep|yeah|right|correct)[\s.!]*$/i.test(text)) return gradeIs(true);
    if (/^(no|n|nope|wrong)[\s.!]*$/i.test(text)) return gradeIs(false);
  }
  const mine = ++chatCount;
  const sent = asking === "confirm" ? "grade" : asking;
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
    if (answer.action === "none" && sent && sent === asking) say(question(sent));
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

// Inside a house the window shrinks to its title bar, so it covers nothing. It opens again on the
// map, unless the parent hid it.
function chatFollows(where) {
  byId("chat").classList.remove("moved"); // back to its own corner on every new screen
  byId("chat").style.left = byId("chat").style.top = "";
  const isOpen = !byId("chat-body").hidden;
  if (where !== "map" && isOpen) {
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
  byId("forget").addEventListener("click", askForget);
  byId("start-form").addEventListener("keydown", cardKey);
  byId("start-form").addEventListener("input", formEdited);
  // Keep the newest message in view when a card or a new line takes room from the messages.
  const list = byId("chat-log");
  let atEnd = true;
  list.addEventListener("scroll", () => {
    atEnd = list.scrollHeight - list.scrollTop - list.clientHeight < 30;
  });
  new ResizeObserver(() => { if (atEnd) list.scrollTop = list.scrollHeight; }).observe(list);
}
