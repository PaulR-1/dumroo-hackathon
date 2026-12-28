// ---- story.js: reads the program's data and says what is going on. Draws nothing. ----

// What the page knows about our own eight agents. Anyone else gets PLAIN. A Map, because
// strangers choose their own ids and one could be "constructor".
const LOOK = new Map(Object.entries({
  mayor: {short: "Mayor", color: "#c9b3f7"},
  quicksheets: {short: "QuickSheets", sign: "QuickSheets Studio", color: "#5b7cf5"},
  brightpage: {short: "BrightPage", sign: "BrightPage", color: "#9a78f5"},
  "answer-checker": {short: "Answer Checker", sign: "Kapit Tutoring Co-op", color: "#2ccbbb"},
  "workload-balancer": {short: "Workload Balancer", sign: "Steady Week", color: "#ff9d4a"},
  "times-tables": {short: "Times Tables", color: "#ffb35c"},
  decimals: {short: "Decimals", color: "#ff7db4"},
  "number-checker": {short: "Number Checker", color: "#f4836f"}
}));
const PLAIN = {color: "#b9aed0"};
const SKILLS = new Map([
  ["plan-math", "Plans math lessons and runs the job"],
  ["make-math-worksheet", "Makes math worksheets"],
  ["check-math", "Checks math answers"],
  ["balance-week", "Balances a student's week"],
  ["make-multiplication-worksheet", "Makes multiplication worksheets"],
  ["make-decimal-worksheet", "Makes decimal worksheets"],
  ["check-decimals-multiplication", "Checks decimals and multiplication"]]);
const PERMISSIONS = new Map([
  ["task", "Send tasks"], ["redo", "Ask for a redo"], ["accept", "Accept a task"],
  ["work", "Send finished work"], ["verdict", "Send a verdict"], ["review", "Review a coworker"]]);
const OPEN_STATUSES = ["drafting", "lesson_review", "working", "pack_review"];
const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const SAMPLE_JOBS = 9; // jobs 1 to 9 are sample.py's made-up history
const START_SCORE = 50;
const HELPERS = ["quicksheets", "brightpage", "answer-checker", "workload-balancer"];

// A message's content is JSON text. It may be missing, cut short or odd.
function readContent(text) {
  try {
    const value = JSON.parse(text);
    return value && typeof value === "object" ? value : null;
  } catch {
    return null;
  }
}

// "90 minutes (1 hour 30 minutes)": a time always says its unit.
function minutesText(total) {
  const part = (n, unit) => `${n} ${unit}${n === 1 ? "" : "s"}`;
  const hours = Math.floor(total / 60), rest = total % 60;
  if (!hours) return part(total, "minute");
  return `${part(total, "minute")} (${part(hours, "hour")}${rest ? " " + part(rest, "minute") : ""})`;
}

const isMessage = m => m.status !== "event" && m.status !== "refused"; // passed the mailroom
const isEvent = m => m.status === "event"; // only code writes these
// Made-up history. A penalty for faking a message about an old job is real, not a sample.
const isSample = (job, reason) => Number.isInteger(job) && job <= SAMPLE_JOBS
  && reason !== "Impersonated another agent";

// {agent, job, before, after, reason, time, id} if this log line is a score change.
function scoreChange(m) {
  if (!isEvent(m) || m.sender !== "network") return null;
  const {before, after} = readContent(m.content) ?? {};
  if (!Number.isInteger(before) || !Number.isInteger(after)) return null;
  return {agent: m.receiver, job: m.job, before, after, reason: m.reason, time: m.time, id: m.id};
}

// The kind of a log line: a word for its tag and a class for its color.
function kindOf(m) {
  if (m.status === "refused") return ["Blocked", "bad"];
  if (isEvent(m) && isSample(m.job, m.reason)) return ["Sample", "sand"];
  if (scoreChange(m)) return ["Score", "sun"];
  if (isEvent(m) && m.sender === "parent") return ["You", "sun"];
  if (isEvent(m) && m.sender === "code") return ["Code", "good"];
  if (isEvent(m)) return ["Network", "sand"];
  return ["Message", "water"];
}

// The student's nickname, for a sentence. A job can be gone, or hold no student.
const studentName = job => job?.student?.nickname || "your student";
const capital = text => String(text).charAt(0).toUpperCase() + String(text).slice(1);

// One question's result, from a row of code's "sums" line: the Checker first, then code.
function checkWords(row, found) {
  if (found.wrong_ids?.includes(row.id)) {
    return `Checker: ${row.checker}. Wrong key: ${row.sum} is ${row.right}, but the key said ${row.key}.`;
  }
  if (found.differ_ids?.includes(row.id)) {
    return `Checker: ${row.checker}, key: ${row.key}. Code gets ${row.right} from the sum ${row.sum}, but`
      + " nobody is proven wrong: no score change.";
  }
  return `Checker: ${row.checker}. Code confirmed it.`;
}

// The lines to show for one of code's checks: every question when all is right, and otherwise
// only the ones with a problem, so they are not lost in a long list.
function checkLines(found) {
  const rows = found?.sums ?? [];
  const bad = rows.filter(row => found.wrong_ids?.includes(row.id) || found.differ_ids?.includes(row.id));
  const lines = (bad.length ? bad : rows).map(row => `${row.id}. ${checkWords(row, found)}`);
  if (bad.length && bad.length < rows.length) lines.push("Code confirmed the other answers.");
  return lines;
}

// The wrong answers code found in this job's failed worksheet, from code's own log line.
function wrongAnswers(job, log) {
  for (const m of log) {
    const found = m.job === job.id && isEvent(m) && m.sender === "code" && readContent(m.content);
    if (!found || !found.wrong_ids?.length || !Array.isArray(found.sums)) continue;
    const rows = found.sums.filter(row => found.wrong_ids.includes(row.id));
    return rows.length ? {rows, id: m.id} : null;
  }
  return null;
}

// Why a worksheet without a wrong key was thrown away, from code's log line.
function thrownWhy(found) {
  if (found?.fits === false) return "Its questions did not fit the lesson or grade.";
  if (found?.differ_ids?.length) {
    return "The Checker's answers differed. Nobody is proven wrong.";
  }
  return "";
}

// A message the mailroom refused because it was fake or not allowed. Messages dropped because
// the job ended were genuine, so they are not attacks.
function isAttack(m, log) {
  if (m.status !== "refused") return false;
  return !log.some(e => isEvent(e) && e.sender === "code" && e.job === m.job
                        && e.reason === m.refusal);
}

function readAttack(log, name, scores) {
  const newest = log.findIndex(m => isAttack(m, log));
  if (newest < 0) return null;
  const m = log[newest];
  const fake = log.filter(one => isAttack(one, log));
  const news = {place: newest, rows: fake.slice(0, 6), count: fake.length};
  const claimed = /^claimed /.test(m.refusal ?? "") || m.refusal === "unknown sender";
  if (claimed && scores.has(m.sender)) {
    const hurt = log.slice(0, newest).some(e => scoreChange(e)?.agent === m.sender);
    news.title = "A fake message was blocked";
    news.line = `${name(m.sender)} did nothing wrong.`
      + (hurt ? "" : ` Its score stays at ${scores.get(m.sender)}.`);
  } else if (m.type === "review") {
    const count = fake.filter(one => one.type === "review").length;
    news.title = count > 1 ? `${count} reviews were refused` : "A review was refused";
    news.line = scores.has(m.receiver)
      ? `${name(m.receiver)} got nothing from it. Its score is ${scores.get(m.receiver)}.`
      : "No score came from it.";
  } else {
    news.title = "A message was refused";
    news.line = "The mailroom did not deliver it.";
  }
  return news;
}

// Everything the drawing code needs, worked out once for each new answer from the program.
function readStory(state, agents) {
  const {job, log} = state;
  const names = new Map(agents.map(a => [a.id, LOOK.get(a.id)?.short ?? a.name]));
  const scores = new Map(agents.map(a => [a.id, a.score]));
  const name = id => id === "parent" ? "You" : id === "code" ? "Code"
    : id === "network" ? "The mailroom" : names.get(id) ?? id ?? "Someone";
  const open = OPEN_STATUSES.includes(job?.status);
  const [workerId, step] = open && job.waiting_for ? String(job.waiting_for).split(":") : [];
  const changes = job ? log.map(scoreChange).filter(c => c && c.job === job.id) : [];
  const tried = job?.tried_makers ?? [];
  const story = {
    state, agents, job, log, name, scores, open, changes, tried,
    village: new Map(Object.entries(state.village ?? {})),
    working: workerId ? {id: workerId, step} : null,
    wrong: job ? wrongAnswers(job, log) : null,
    attack: readAttack(log, name, scores),
    // Oldest first: what the agents really sent in this job.
    messages: job ? log.filter(m => m.job === job.id && isMessage(m)).reverse() : [],
    // The log holds the newest 200 lines; only a whole job can prove that no score moved.
    wholeJob: Boolean(job) && log.some(m => m.job === job.id && isEvent(m)
                                            && m.reason === "The parent started a job"),
    endReason: job && !open ? log.find(m => m.job === job.id && isEvent(m) && m.sender === "code"
                                            && readContent(m.content)?.status)?.reason : undefined
  };
  // An attack is news until a real job writes the next line in the log.
  story.attackNow = story.attack && !log.slice(0, story.attack.place).some(m => m.job > SAMPLE_JOBS)
    ? story.attack : null;
  Object.assign(story, titles(story));
  return story;
}

// "80 to 60" if the agent's score moved in this job, otherwise null.
function movedInJob(story, id) {
  const mine = story.changes.filter(c => c.agent === id);
  if (!mine.length) return null;
  const from = mine.at(-1).before, to = mine[0].after; // newest first
  return {from, to, text: from === to ? String(to) : `${from} to ${to}`};
}

// The words for "nothing moved", only when the log proves it.
function noScoreChanged(story) {
  return story.wholeJob && !story.changes.length ? "No score changed." : "";
}

function titles(story) {
  const {job, state, name, working, wrong, tried, attackNow} = story;
  const say = (title, line) => ({title, line});
  if (attackNow && !story.open) return say(attackNow.title, attackNow.line);
  if (state.stopped) return say("Everything has stopped", "No agent acts until a new job starts.");
  if (!job) return say("A quiet village", story.village.size ? "No job is open." : "Only the Town Hall is here so far.");
  if (job.status === "drafting") return say("The Mayor is writing",
    "You read the lesson before anyone else starts.");
  if (job.status === "lesson_review") return say("The lesson is ready", "Read it in the Town Hall.");
  if (job.status === "pack_review") return say("The pack is ready", "Read it in the Town Hall.");
  if (job.status === "approved") return say("Pack approved", `${capital(studentName(job))}'s lesson, worksheet and week are ready.`);
  if (job.status === "rejected") return say("You rejected the pack", noScoreChanged(story));
  if (job.status === "failed") return say("This job failed", "The Town Hall has the reason.");
  if (job.status === "stopped") return say("Everything has stopped", "This job can't go on.");

  const failed = tried.at(-1);
  if (failed && (job.maker === failed || working?.id === job.maker)) { // until the new Maker is done
    const moved = movedInJob(story, failed);
    if (wrong && moved) {
      const count = wrong.rows.length;
      return say(`${name(failed)} is evicted`,
        `It sent ${count} wrong answer${count === 1 ? "" : "s"}. Score ${moved.text}.`);
    }
    const line = story.log.find(m => m.job === job.id && isEvent(m) && m.sender === "code"
      && /^The worksheet was thrown away/.test(m.reason ?? ""));
    return say("The worksheet was thrown away",
      thrownWhy(line && readContent(line.content)) || `It came from ${name(failed)}.`);
  }
  if (!working) return say("The agents are working", "The next letter is on its way.");
  if (working.id === "mayor") {
    if (!job.maker) return say("The Mayor is hiring", "It picks from the helpers our rules allow.");
    if (job.week) return say("The Mayor packs it up", "Almost ready for you.");
    return say("The Mayor is choosing", "The next helper gets a letter.");
  }
  if (working.step === "accept") return say(`${name(working.id)} moves in`, "The Mayor just hired it.");
  if (working.id === job.maker) return say(`${name(working.id)} moves in`,
    "It is writing five questions.");
  if (working.id === job.checker) return say("Checking the answers", `${name(working.id)} reads the worksheet.`);
  if (working.id === job.balancer) return say("Planning the week", `${name(working.id)} fits it into ${studentName(job)}'s week.`);
  return say("The agents are working", `${name(working.id)} is on it.`);
}

// How far one hired agent is in this job: {done, total}, or null for no bar. Every step is
// something that really happened: a delivered message, what the job holds, or code's own line.
function progress(story, agentId) {
  const {job, messages, log} = story;
  if (!job || !agentId) return null;
  // The id of the newest delivered message that fits, or 0.
  const newest = fits => messages.findLast(fits)?.id ?? 0;
  const sent = (type, since = 0) => newest(m => m.sender === agentId && m.type === type) > since;
  let steps;
  if (agentId === "mayor") {
    steps = [
      Boolean(job.lesson), // lesson written
      Boolean(job.maker), // Worksheet Maker hired
      Boolean(job.checker), // Answer Checker hired
      Boolean(job.balancer), // Workload Balancer hired
      messages.some(m => m.sender === "mayor" && readContent(m.content)?.kind === "pack")]; // pack sent
  } else if (agentId === job.maker) {
    const work = newest(m => m.sender === agentId && m.type === "work");
    const passed = work > 0 && log.some(m => {
      if (m.job !== job.id || m.id < work || !isEvent(m) || m.sender !== "code") return false;
      const found = readContent(m.content);
      return Boolean(found?.sums) && !found.wrong_ids?.length && !found.differ_ids?.length
        && found.fits !== false;
    });
    steps = [sent("accept"), work > 0, passed]; // accepted, worksheet sent, passed the check
  } else if (agentId === job.checker) {
    // Only for the newest worksheet: it starts again when another Maker is asked for one.
    const since = newest(m => m.sender === "mayor" && m.type === "task"
      && readContent(m.content)?.kind === "worksheet");
    steps = [sent("accept", since), sent("verdict", since)]; // accepted, answers sent
  } else if (agentId === job.balancer) {
    const redo = newest(m => m.receiver === agentId && m.type === "redo");
    steps = [sent("accept"), sent("work", redo), Boolean(job.week)]; // accepted, week sent, passed
  } else {
    return null; // not hired in this job
  }
  return {done: steps.filter(Boolean).length, total: steps.length};
}

// What one agent is doing now, in a few words.
function doingNow(story, id) {
  const {job, working} = story;
  if (story.open && working?.id === id) {
    if (working.step === "accept") return "Opening its letter";
    if (id === "mayor") return job.status === "drafting" ? "Writing the lesson"
      : job.week ? "Putting the pack together" : "Choosing a helper";
    if (id === job.maker) return "Writing 5 questions";
    if (id === job.checker) return "Checking the worksheet";
    if (id === job.balancer) return "Planning the week";
    return "Working";
  }
  if (id === "mayor" && (job?.status === "lesson_review" || job?.status === "pack_review")) {
    return "Waiting for you";
  }
  if (story.tried.includes(id)) return story.village.get(id)?.home === false ? "Evicted" : "Replaced";
  if (!story.open) return "Resting";
  // The Checker is done only with the newest worksheet, the same as its progress bar.
  const spoke = id === job.checker ? progress(story, id).done === 2
    : story.messages.some(m => m.sender === id && (m.type === "work" || m.type === "verdict"));
  return spoke ? "Done for now" : "Waiting";
}
