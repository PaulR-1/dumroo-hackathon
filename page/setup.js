// ---- setup.js: the first screen, until Claude is set up ----
// Signing in happens in Claude's own window. This page only asks which account is there.

let found = null;        // the answer of /parent/setup
let looking = false;
let testing = false;     // the one small test call is running
let setupProblem = "";   // why the last try did not work
let keyOpen = false;     // the box for an API key is open. The key itself is never kept here

const NO_ANSWER = "The program did not answer. Please check that it is running.";

function drawSetup() {
  byId("setup").hidden = ready;
  byId("chat").hidden = byId("login").hidden = !ready;
  for (const id of ["map", "hall", "profile"]) byId(id).inert = !ready; // nothing behind it works
  if (ready) {
    found = null;
    testing = false;
    setupProblem = "";
    keyOpen = false;
    busy.delete("setup");
    return;
  }
  if (parentCode && !found && !looking && !setupProblem) lookForAccount();
  redraw("setup-card", [Boolean(parentCode), found, testing, setupProblem, keyOpen], setupCard);
  updateButtons();
}

async function lookForAccount() {
  looking = true;
  found = null;
  setupProblem = "";
  try {
    const reply = await postAsParent("/parent/setup", null, AbortSignal.timeout(90000));
    const answer = await reply.json();
    if (reply.ok) found = answer;
    else setupProblem = `That did not work: ${answer.refusal}. Open the private link from the terminal.`;
  } catch {
    setupProblem = NO_ANSWER;
  }
  looking = false;
  drawSetup();
}

// Tests the account that was found, or a key the person pasted.
async function useAccount(key) {
  busy.add("setup");
  testing = true;
  setupProblem = "";
  drawSetup();
  try {
    const limit = AbortSignal.timeout(60000);
    const reply = key ? await postAsParent("/parent/setup/key", {key}, limit)
      : await postAsParent("/parent/setup/use", null, limit);
    const answer = await reply.json();
    // It passed: the next /state says so and the Village opens. Until then, keep waiting.
    if (answer.status === "ready") return;
    setupProblem = answer.reason ?? `That did not work: ${answer.refusal}.`;
  } catch {
    setupProblem = NO_ANSWER;
  }
  busy.delete("setup");
  testing = false;
  drawSetup();
}

// Opens or closes the box for a key. Either way what went wrong before is cleared.
function showKeyBox(open) {
  keyOpen = open;
  setupProblem = "";
  drawSetup();
  byId("api-key")?.focus();
}

const keyChoice = () => parentButton("Use an API key instead", "setup",
  () => showKeyBox(true), "little");

function keyBox() {
  const input = el("input");
  input.id = "api-key";
  input.type = "password";
  input.autocomplete = "off";
  input.spellcheck = false;
  input.disabled = testing;
  const label = el("label", "Paste your Anthropic API key");
  label.htmlFor = input.id;
  const send = () => {
    const key = input.value.trim();
    input.value = ""; // cleared the moment it is sent
    if (key && !testing) useAccount(key);
  };
  input.addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.repeat) send();
  });
  return [box("h2", "found", "Use an API key"), label, input,
          ...progressLines(),
          box("div", "choices", null, parentButton("Use this key", "setup", send, "main"),
              parentButton("Back", "setup", () => showKeyBox(false))),
          box("p", "small", "It is kept only while this program runs, and never saved. Calls are billed to"
              + " this key."), privacy()];
}

// The test that is running, or what went wrong.
function progressLines() {
  return [...(testing ? [box("p", "status", "Making one small test call. It can take up to a minute.")] : []),
          ...(setupProblem ? [box("p", "slip problem", setupProblem)] : [])];
}

async function copyCommand() {
  try {
    await navigator.clipboard.writeText(found.command);
    notify("Copied.", 3000);
  } catch {
    notify("Could not copy. Please select the command and copy it.", 5000);
  }
}

const checkAgain = () => parentButton("Check again", "setup", () => {
  lookForAccount();
  drawSetup();
}, "main");

function privacy() {
  const through = keyOpen || found?.found === "key" ? "API key" : "account";
  return box("p", "small", "Everything is saved only on this computer. The nickname, grade, mistakes, free time"
    + ` and notes are sent to Claude through your own ${through}.`);
}

function setupCard() {
  const title = text => box("h2", "letters", text);
  if (!parentCode) {
    return [title("Open the private link"),
            el("p", "Setup needs the private link printed in the terminal where the program was started.")];
  }
  if (keyOpen) return keyBox();
  if (!found) {
    return setupProblem ? [title("Setup"), el("p", setupProblem), checkAgain()]
      : [title("One moment"), el("p", "Looking for your Claude account. It can take up to a minute.")];
  }
  if (found.found === "none") {
    return [title("Sign in to Claude first"),
            el("p", "Open a terminal in the project folder and run this:"),
            box("code", "slip command", found.command),
            parentButton("Copy", "copy", copyCommand),
            el("p", "Signing in happens in Claude's own window. This program never sees the password."),
            box("div", "choices", null, checkAgain(), keyChoice()), privacy()];
  }
  if (found.found === "slow") {
    return [title("One more try"),
            el("p", "Checking your account took too long. Press Check again."),
            box("div", "choices", null, checkAgain(), keyChoice()), privacy()];
  }
  if (found.found === "missing") {
    return [title("Claude Code is missing"),
            el("p", "Claude Code could not be found, or it gave no usable answer. Install the program's"
               + " requirements again, as the README says, then check again."),
            box("div", "choices", null, checkAgain(), keyChoice()), privacy()];
  }
  const key = found.found === "key";
  const words = key ? "We found your API key." : "We found your Claude account.";
  const use = setupProblem ? "Try again" : key ? "Use this key" : "Use this account";
  const button = parentButton(use, "setup", () => useAccount(), "main");
  return [box("h2", "found", words), el("p", "The agents will use it to work."),
          ...progressLines(), button, ...(key ? [] : [keyChoice()]), privacy()];
}
