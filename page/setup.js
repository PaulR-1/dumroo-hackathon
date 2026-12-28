// ---- setup.js: the first screen, until Claude is set up ----
// Signing in happens in Claude's own window. This page only asks which account is there.

let found = null;        // the answer of /parent/setup
let looking = false;
let testing = false;     // the one small test call is running
let setupProblem = "";   // why the last try did not work

const NO_ANSWER = "The program did not answer. Please check that it is running.";

function drawSetup() {
  byId("setup").hidden = ready;
  byId("chat").hidden = byId("login").hidden = !ready;
  for (const id of ["map", "hall", "profile"]) byId(id).inert = !ready; // nothing behind it works
  if (ready) {
    found = null;
    testing = false;
    setupProblem = "";
    busy.delete("setup");
    return;
  }
  if (parentCode && !found && !looking && !setupProblem) lookForAccount();
  redraw("setup-card", [Boolean(parentCode), found, testing, setupProblem], setupCard);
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

async function useAccount() {
  busy.add("setup");
  testing = true;
  setupProblem = "";
  drawSetup();
  try {
    const reply = await postAsParent("/parent/setup/use", null, AbortSignal.timeout(60000));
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
  const through = found?.found === "key" ? "API key" : "account";
  return box("p", "small", "Everything is saved only on this computer. The nickname, grade, mistakes, free time"
    + ` and notes are sent to Claude through your own ${through}.`);
}

function setupCard() {
  const title = text => box("h2", "letters", text);
  if (!parentCode) {
    return [title("Open the private link"),
            el("p", "Setup needs the private link printed in the terminal where the program was started.")];
  }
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
            checkAgain(), privacy()];
  }
  if (found.found === "slow") {
    return [title("One more try"),
            el("p", "Checking your account took too long. Press Check again."), checkAgain(), privacy()];
  }
  if (found.found === "missing") {
    return [title("Claude Code is missing"),
            el("p", "Claude Code could not be found, or it gave no usable answer. Install the program's"
               + " requirements again, as the README says, then check again."),
            checkAgain(), privacy()];
  }
  const key = found.found === "key";
  const words = key ? "We found your API key."
    : `We found your Claude account${found.plan ? ` (${found.plan} plan)` : ""}.`;
  const use = setupProblem ? "Try again" : key ? "Use this key" : "Use this account";
  const button = parentButton(use, "setup", useAccount, "main");
  return [box("h2", "found", words), el("p", "The agents will use it to work."),
          ...(testing ? [box("p", "status", "Making one small test call. It can take up to a minute.")] : []),
          ...(setupProblem ? [box("p", "slip problem", setupProblem)] : []),
          button, privacy()];
}
