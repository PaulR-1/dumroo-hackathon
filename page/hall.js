// ---- hall.js: inside the Town Hall, and agent profiles ----
// All text from data goes in through el() and box(), so it is only ever plain text.
// Everything is inside one function so its helper names cannot clash with the other files.
const {startHall, drawHall, drawProfile, drawLesson} = (() => {
  const TABS = ["work", "lesson", "agents", "log"];
  const lists = new WeakMap(); // list on the page -> the rows it holds, by key

  // ---- Small helpers ----

  // Like redraw(), for long lists: rows are kept by key, so an opened row stays open,
  // focus stays and the list does not jump. items: [{key, data, build}]
  function syncRows(list, items) {
    if (!lists.has(list)) lists.set(list, new Map());
    const kept = lists.get(list);
    const wanted = new Set(items.map(item => item.key));
    for (const [key, row] of kept) {
      if (!wanted.has(key)) { row.node.remove(); kept.delete(key); }
    }
    items.forEach((item, at) => {
      const sig = JSON.stringify(item.data);
      let row = kept.get(item.key);
      if (!row || row.sig !== sig) {
        const wasOpen = row?.node.querySelector("details")?.open ?? false;
        let node;
        try { node = item.build(); } catch { node = el("p", "This row could not be shown."); }
        const details = node.querySelector("details");
        if (details) details.open = wasOpen;
        row?.node.remove();
        row = {sig, node};
        kept.set(item.key, row);
      }
      if (list.children[at] !== row.node) list.insertBefore(row.node, list.children[at] ?? null);
    });
  }

  // redraw() that also keeps the scroll position of the part's scrolling area.
  function redrawScrolled(id, data, build) {
    const at = byId(id).querySelector(".scroll")?.scrollTop ?? 0;
    const held = byId(id).contains(document.activeElement) ? document.activeElement : null;
    redraw(id, data, build);
    if (held && !held.isConnected) { // give the focus back to the new copy of the same button
      updateButtons();
      [...byId(id).querySelectorAll("button, summary")]
        .find(node => node.textContent === held.textContent)?.focus();
    }
    const scroller = byId(id).querySelector(".scroll");
    if (scroller && at && scroller.scrollTop !== at) scroller.scrollTop = at;
  }

  const nameIn = (story, id) => id === "mayor" ? "the Mayor"
    : id === "parent" ? "you" : id === "network" ? "the mailroom" : story.name(id);
  const agentOf = (story, id) => story.agents.find(agent => agent.id === id);
  const jobLines = (story, job) => story.log.filter(m => m.job === job && isEvent(m));
  const codeLines = story => jobLines(story, story.job.id).filter(m => m.sender === "code");
  const tint = (node, id) => node.style.setProperty("--agent", (LOOK.get(id) ?? PLAIN).color);

  // Code's newest comparison of the answers: {wrong_ids, differ_ids, fits, sums}, or undefined.
  const newestCheck = story => codeLines(story).map(m => readContent(m.content)).find(c => c?.sums);

  // True only when code's newest word on the worksheet is that all is right.
  function answersRight(story) {
    const found = newestCheck(story);
    return Boolean(found) && !found.wrong_ids?.length && !found.differ_ids?.length && found.fits !== false;
  }

  // ---- What was sent, in plain words where we know the shape ----

  function sentLines(story, m) {
    const content = readContent(m.content);
    try {
      if (content?.questions && content.answer_key) {
        return content.questions.map(q => `${q.words} Key: ${content.answer_key[q.id]}`);
      }
      if (content?.questions) {
        return ["Please solve these from the words only:", ...content.questions.map(q => q.words)];
      }
      if (content?.answers) {
        const answers = Array.isArray(content.answers) ? content.answers.map(a => [a.id, a.answer])
          : Object.entries(content.answers);
        return [...answers.map(([id, answer]) => `Question ${id}: ${answer}`),
          content.fits ? "The questions fit the lesson and grade." : "The questions do not fit."];
      }
      if (content?.blocks) return content.blocks.map(b => `${b.day}: ${b.item}, ${minutesText(b.minutes)}`);
      if (m.type === "verdict" && content?.result) return [content.result === "pass" ? "Result: it passed" : "Result: it did not pass"];
      if (content?.kind === "lesson" && content.title) return ["Lesson: " + content.title];
      if (content?.kind === "pack") return [content.summary];
      if (m.type === "accept") return ["Only a yes to the task."];
      if (content?.kind === "worksheet" && content.lesson) {
        return ["Please write 5 questions for this lesson:", content.lesson];
      }
      if (content?.kind === "week" && content.free_minutes) {
        return [`Lesson: ${minutesText(content.lesson_minutes)}. Worksheet: `
            + `${minutesText(content.worksheet_minutes)}.`,
          ...DAYS.map(day => `${day}: ${minutesText(content.free_minutes[day] ?? 0)} free`),
          `At most ${minutesText(content.daily_limit)} a day.`, ...content.problems ?? []];
      }
    } catch {
      // an odd shape: show it as it is
    }
    return [content ? JSON.stringify(content) : m.content ?? "no content"];
  }

  function sentDetails(lines) {
    return el("details", null, el("summary", "What was sent"),
      ...lines.map(line => el("p", line)));
  }

  // ---- The work: the four agent squares ----

  const TYPES = new Map([["task", "Task"], ["accept", "Accepted"], ["work", "Finished work"],
    ["verdict", "Result of the check"], ["redo", "Please do it again"], ["review", "Review"]]);

  function talkRow(story, m) {
    if (isEvent(m)) {
      const found = readContent(m.content);
      return box("div", "slip say code", null, el("p", "Code"), el("p", m.reason),
        ...checkLines(found).map(line => el("p", line)));
    }
    const head = `${capital(nameIn(story, m.sender))} to ${nameIn(story, m.receiver)}`;
    return box("div", "say", null,
      box("p", "who", `${head} · ${TYPES.get(m.type) ?? m.type} · ${localTime(m.time)}`),
      el("p", m.reason), sentDetails(sentLines(story, m)));
  }

  // Show the newest messages, starting at the top edge of one, so none is cut in half.
  function showNewest(talk) {
    const rows = [...talk.children];
    if (!rows.length) return;
    talk.style.paddingBottom = "0";
    const end = rows.at(-1).offsetTop + rows.at(-1).offsetHeight;
    const first = rows.find(row => end - row.offsetTop <= talk.clientHeight) ?? rows.at(-1);
    // Empty room at the end lets that message reach the top.
    talk.style.paddingBottom = Math.max(0, talk.clientHeight - (end - first.offsetTop)) + "px";
    talk.scrollTop = first.offsetTop;
    talk.dataset.at = talk.scrollTop;
  }

  // Which agent is each of code's lines about? Returns [{about, line}].
  function codeChecks(story) {
    let maker = null;
    const found = [];
    const all = [...story.messages, ...codeLines(story)].sort((a, b) => a.id - b.id);
    for (const m of all) {
      const content = readContent(m.content);
      if (!isEvent(m)) {
        if (m.type === "work" && content?.kind === "worksheet") maker = m.sender;
      } else if (content && !content.status) {
        const about = content.wrong_ids || content.sums || /worksheet/i.test(m.reason ?? "") ? maker
          : content.problems ? story.job.balancer : m.receiver;
        found.push({about, line: m});
      }
    }
    return found;
  }

  // The strip that says why an earlier Worksheet Maker is gone.
  function failedText(story, id, shown) {
    const moved = movedInJob(story, id);
    const who = id === shown ? "" : `${story.name(id)} was here first. `;
    if (moved && moved.to < moved.from) {
      const alone = story.wrong && story.tried.length === 1 ? story.wrong.rows.length : 0;
      const what = alone ? `${alone} wrong answer${alone === 1 ? "" : "s"}.` : "Wrong answer key.";
      const gone = story.village.get(id)?.home === false ? ", evicted" : "";
      return `${who}${what} Score ${moved.from} to ${moved.to}${gone}.`;
    }
    const thrown = codeChecks(story).find(c => c.about === id
      && /^The worksheet was thrown away/.test(c.line.reason ?? ""));
    const why = thrownWhy(thrown && readContent(thrown.line.content));
    return who + (why && story.wholeJob && !moved ? `${why} No points lost.` : "Its worksheet was thrown away.");
  }

  // A thin bar and "2 of 3 steps". Never a percentage: Claude reports none.
  function progressBar(story, id) {
    const found = progress(story, id);
    if (!found) return [];
    const words = `${found.done} of ${found.total} steps`;
    const bar = box("div", "bar", null, el("i"));
    bar.role = "progressbar";
    bar.ariaLabel = `${story.name(id)}: progress`;
    bar.ariaValueMin = 0;
    bar.ariaValueMax = found.total;
    bar.ariaValueNow = found.done;
    bar.ariaValueText = words;
    bar.style.setProperty("--done", found.done / found.total);
    const shown = box("span", "", words);
    shown.ariaHidden = "true"; // the bar already says it
    const row = box("div", "progress", null, bar, shown);
    tint(row, id);
    return [row];
  }

  function squareHead(story, id, role) {
    const agent = agentOf(story, id);
    if (!agent) return [box("p", "nobody", `${role}: not hired yet`)];
    const moved = movedInJob(story, id);
    const top = box("div", "head", null, face(id),
      box("div", "names", null, el("h3", story.name(id)), el("p", agent.owner)),
      box("span", `tag score${moved && moved.to < moved.from ? " bad" : ""}`,
        moved?.text ?? agent.score));
    top.title = "Trust score";
    tint(top, id);
    const now = box("p", "now", `Now: ${doingNow(story, id)}`);
    if (story.open && story.working?.id === id) {
      const dots = box("span", "dots", null, el("i"), el("i"), el("i"));
      dots.ariaHidden = "true";
      now.append(dots);
    }
    return [top, now, ...progressBar(story, id)];
  }

  function drawSquares(story) {
    const job = story.job;
    const roles = [["mayor", "Mayor"], [job?.maker, "Worksheet Maker"],
      [job?.checker, "Answer Checker"], [job?.balancer, "Workload Balancer"]];
    const checks = job ? codeChecks(story) : [];
    roles.forEach(([id, role], slot) => {
      redraw(`sq${slot}-head`, [agentOf(story, id) ?? role, id && movedInJob(story, id),
        id && doingNow(story, id), id && progress(story, id), story.working?.id === id],
        () => squareHead(story, id, role));
      const failed = slot === 1 ? story.tried : [];
      redraw(`sq${slot}-strip`, failed.map(one => failedText(story, one, id)),
        () => failed.map(one => box("p", "strip", failedText(story, one, id))));

      const mine = !id ? [] : story.messages.filter(m =>
        m.sender === id || (id !== "mayor" && m.receiver === id));
      // The strip above already says why a worksheet was thrown away.
      mine.push(...checks.filter(c => c.about === id && id
        && !/^The worksheet was thrown away/.test(c.line.reason ?? "")).map(c => c.line));
      mine.sort((a, b) => a.id - b.id);
      const talk = byId(`sq${slot}-talk`);
      syncRows(talk, mine.map(m => ({key: m.id, data: m, build: () => talkRow(story, m)})));
      // Keep the newest in view, unless the parent has scrolled up to read.
      const seen = mine.map(m => m.id).join();
      if (talk.clientHeight && talk.dataset.seen !== seen) {
        talk.dataset.seen = seen;
        if (talk.dataset.stay !== "yes") showNewest(talk);
      }
    });
  }

  // ---- The work: the side panel ----

  // The steps of an open job, each with a mark: Done, Now or Next.
  function steps(story) {
    const job = story.job;
    const sent = (from, type) => story.messages.some(m => m.sender === from && m.type === type);
    const why = id => {
      const m = story.messages.findLast(one => one.sender === "mayor" && one.receiver === id
        && one.type === "task");
      return m?.reason ? `Why: ${m.reason}` : "";
    };
    const hired = id => id ? story.name(id) : "Not hired yet";
    const right = answersRight(story);
    // A verdict counts only if it came after this Maker's worksheet, not an earlier one's.
    const made = story.messages.findLastIndex(m => m.sender === job.maker && m.type === "work");
    const solved = made >= 0 && !story.tried.includes(job.maker)
      && story.messages.slice(made).some(m => m.sender === job.checker && m.type === "verdict");
    const list = [
      ["Lesson drafted", "The Mayor", job.status !== "drafting" && Boolean(job.lesson)],
      ["You approve the lesson", "You", !["drafting", "lesson_review"].includes(job.status)],
      ...story.tried.map(id => [`${story.name(id)} was replaced`, "", false,
        failedText(story, id, null).replace(`${story.name(id)} was here first. `, ""), "failed"]),
      ["The Mayor hires a Worksheet Maker", hired(job.maker), Boolean(job.maker), why(job.maker)],
      ["Worksheet made", hired(job.maker),
        Boolean(job.maker) && !story.tried.includes(job.maker) && sent(job.maker, "work")],
      ["Answer Checker solves them", hired(job.checker), solved, why(job.checker)],
      ["Code checks every answer", "Code", right],
      ["Week planned", hired(job.balancer), Boolean(job.week), why(job.balancer)],
      ["You approve the pack", "You", false]];
    let now = true;
    return el("ol", null, ...list.map(([title, who, done, reason, failed]) => {
      let mark = failed ? "Failed" : done ? "Done" : "Next";
      if (mark === "Next" && now) { mark = "Now"; now = false; }
      return box("li", `slip step ${mark.toLowerCase()}`, null,
        box("span", "tag mark", mark), el("strong", title),
        ...(who ? [el("p", who)] : []), ...(reason ? [box("p", "why", reason)] : []));
    }));
  }

  function card(title, tag, ...children) {
    const head = box("div", "cardhead", null, el("h3", title));
    if (tag) head.append(box("span", "tag good", tag));
    return box("section", "slip card", null, head, ...children);
  }

  function lessonCard(job, approved) {
    const read = plainButton("Read it", () => openView("lesson"), "little");
    return card("Lesson", approved ? "You approved this" : "",
      box("p", "lessonname", job.lesson.title), read);
  }

  function sheetCard(story) {
    const sheet = story.job.worksheet;
    const found = newestCheck(story);
    const rows = sheet.questions.map(q => {
      const row = box("li", "sum", null, el("span", q.words), el("strong", sheet.answer_key[q.id]));
      const check = found?.sums.find(one => one.id === q.id);
      if (check) {
        const line = el("p", checkWords(check, found));
        if (!found.wrong_ids?.includes(q.id) && !found.differ_ids?.includes(q.id)) {
          line.prepend(box("span", "right", null, art("icon-check")), " ");
        }
        row.append(line);
      }
      return row;
    });
    return card("Worksheet", answersRight(story) ? "Code checked every answer" : "", el("ul", null, ...rows));
  }

  function weekCard(job) {
    const days = DAYS.map(day => ({day, free: Number(job.free_minutes?.[day]) || 0,
      plan: job.week.blocks.filter(b => b.day === day).reduce((sum, b) => sum + Number(b.minutes), 0)}));
    const limit = Number(job.daily_limit) || 0;
    const most = Math.max(limit, 1, ...days.map(d => Math.max(d.free, d.plan)));
    const high = minutes => Math.min(100, minutes / most * 100) + "%";
    const bars = days.map(d => {
      const free = box("div", "freebar"), plan = box("div", "planbar", d.plan ? `${d.plan} min` : "");
      const line = box("div", "limitline");
      free.style.height = high(d.free);
      plan.style.height = high(d.plan);
      line.style.bottom = high(limit);
      plan.hidden = !d.plan;
      return box("div", "day", null, box("div", "bars", null, free, plan, line), el("span", d.day));
    });
    const chart = box("div", "chart", null, ...bars);
    chart.ariaHidden = "true";
    const words = box("ul", "unseen", null, ...days.map(d =>
      el("li", `${d.day}: ${minutesText(d.plan)} planned, ${minutesText(d.free)} free`)));
    return card("Week", `At most ${minutesText(limit)} a day`, chart, words,
      box("p", "small", "Orange bar: planned minutes. Plain bar: free minutes. Line: the most for one day."));
  }

  // Whatever is finished of the pack, for after the job.
  function packCards(story) {
    const job = story.job;
    return [job.lesson && lessonCard(job, false), job.worksheet && sheetCard(story),
      job.week && weekCard(job)].filter(Boolean);
  }

  function scoreRow(name, words, score) {
    return box("li", "slip scorerow", null,
      box("div", "", null, el("strong", name), el("p", words)), box("b", "", score));
  }

  function scoreRows(story) {
    const rows = [...story.changes].reverse().map(c => {
      const moved = c.after - c.before;
      const words = moved > 0 ? `Up ${moved}` : moved < 0 ? `Down ${-moved}`
        : c.after === 100 ? "Already at the top" : "No change";
      return scoreRow(story.name(c.agent), words,
        moved ? `${c.before} to ${c.after}` : c.after);
    });
    if (!story.changes.some(c => c.agent === "mayor") && story.scores.has("mayor")) {
      rows.push(scoreRow("The Mayor", "Its score never changes", story.scores.get("mayor")));
    }
    return el("ul", null, ...rows);
  }

  function nextTime(story) {
    const makers = ["quicksheets", "brightpage"].map(id => agentOf(story, id))
      .filter(agent => agent?.status === "runs").sort((a, b) => b.score - a.score);
    if (makers.length < 2 || makers[0].score === makers[1].score) return [];
    const [first, second] = makers.map(a => `${story.name(a.id)} (${a.score})`);
    return [el("p", `Next time, ${first} ranks above ${second}.`)];
  }

  const newJobButton = () => plainButton("Start a new job", openStartCard); // in the chat

  // ---- Downloads: the PDFs of an approved pack ----

  const PDFS = [["Lesson", "lesson"], ["Worksheet", "worksheet"], ["Answer key", "answer-key"],
    ["Week plan", "week-plan"]];

  // "kai-worksheet.pdf": only safe characters of the nickname go into the name.
  function fileName(job, kind) {
    const safe = String(job.student?.nickname ?? "").normalize("NFKD")
      .replace(/[^A-Za-z0-9-]/g, "").replace(/^-+|-+$/g, "").toLowerCase();
    return `${safe ? safe + "-" : ""}${kind}.pdf`;
  }

  // The private code goes in the header only, never in an address, so this can't be a plain link.
  async function downloadPdf(job, kind) {
    if (!parentCode || busy.has("pdf")) return;
    busy.add("pdf");
    updateButtons();
    try {
      const reply = await postAsParent(`/parent/jobs/${job.id}/pdf/${kind}`, null,
        AbortSignal.timeout(30000));
      if (reply.ok) {
        const url = URL.createObjectURL(await reply.blob());
        const link = el("a");
        link.href = url; // our own copy of the file, never an address from data
        link.download = fileName(job, kind);
        document.body.append(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(url), 10000); // after the browser has the file
      } else {
        notify(`That did not work: ${(await reply.json()).refusal ?? "error " + reply.status}.`, 15000);
      }
    } catch {
      notify("The download did not work. Please check that the program is running.", 15000);
    }
    setTimeout(() => { busy.delete("pdf"); updateButtons(); }, 1000); // a double click gets one file
  }

  function downloadCard(job) {
    return card("Download", "", box("div", "downloads", null, ...PDFS.map(([label, kind]) =>
      parentButton(label, "pdf", () => downloadPdf(job, kind), "little"))));
  }

  function sidePanel(story) {
    const job = story.job;
    const title = text => box("h2", "letters", text);
    if (!job) {
      return [title("No results yet"), el("p", "Tell the Mayor about your student. The results"
        + " of each job will be shown here."), plainButton("Start the first job", openStartCard)];
    }
    const scroll = (...children) => box("div", "scroll", null, ...children);
    if (job.status === "pack_review") {
      const cards = [job.lesson && lessonCard(job, true), job.worksheet && sheetCard(story),
        job.week && weekCard(job)].filter(Boolean);
      return [scroll(...cards), box("div", "decide", null,
        parentButton("Approve pack", "decision", () => decidePack(job.id, true), "good"),
        parentButton("Reject pack", "decision", () => decidePack(job.id, false)))];
    }
    if (story.open) {
      const calls = `Job ${job.id}. Times the agents asked Claude: ${job.claude_calls}.`;
      const read = job.status === "lesson_review"
        ? [plainButton("Read the lesson", () => openView("lesson"), "good")] : [];
      return [title("How the work goes"), scroll(steps(story)), ...read, box("p", "small", calls)];
    }
    if (job.status === "approved") {
      return [scroll(title("Good work moves scores"), el("p", "The work passed the checks, and you approved it."),
        ...nextTime(story), scoreRows(story),
        el("details", null, el("summary", "See the finished pack"), ...packCards(story))),
        downloadCard(job), newJobButton()];
    }
    const heading = job.status === "rejected" ? "You rejected the pack"
      : job.status === "stopped" ? "This job was stopped" : "This job was not finished";
    const nothing = noScoreChanged(story);
    const scores = story.changes.length ? [scoreRows(story)] : nothing ? [el("p", nothing)] : [];
    const finished = packCards(story);
    return [scroll(title(heading), ...(story.endReason ? [box("p", "reason", story.endReason)] : []),
      ...scores, ...(finished.length
        ? [el("details", null, el("summary", "What was finished"), ...finished)] : [])),
      newJobButton()];
  }

  function drawSide(story) {
    const job = story.job;
    byId("side").classList.toggle("pink", job?.status === "pack_review");
    byId("side").classList.toggle("sun", job?.status !== "pack_review");
    redrawScrolled("side-now", [job, story.changes, story.endReason, story.wholeJob,
      story.tried, story.messages.length, job && answersRight(story),
      story.scores.get("quicksheets"), story.scores.get("brightpage")], () => sidePanel(story));
  }

  // ---- Lesson ----

  function lessonParts(story) {
    const job = story.job, lesson = job?.lesson;
    const main = box("div", "box lessonpage", null);
    if (!lesson) {
      main.append(box("p", "empty", "No lesson yet. The Mayor writes one when a job starts."));
      return [main];
    }
    const review = job.status === "lesson_review";
    const head = box("div", "lessonhead", null, box("h2", "letters", lesson.title));
    main.append(head);
    const side = box("aside", "box sun lessonside", null,
      box("div", "mayorline", null, face("mayor"), el("strong", "The Mayor")),
      box("h2", "letters", `I found ${studentName(job)}'s pattern`),
      box("div", "scroll", lesson.pattern));
    if (review) {
      const area = el("textarea");
      area.id = "lesson-text";
      area.value = lesson.text ?? "";
      const label = box("label", "small", "You can edit the text below");
      label.htmlFor = area.id;
      head.append(label);
      main.append(area);
      side.append(
        parentButton("Approve lesson", "lesson", () => sendLesson(job.id, area.value, true), "good"),
        parentButton("Save changes", "lesson", () => sendLesson(job.id, area.value, false)));
    } else {
      main.append(box("div", "scroll text", null, ...paragraphs(lesson.text)));
    }
    return [main, side];
  }

  // Cheap to call every second. While in review the key leaves the text out, so what the
  // parent is typing is never overwritten.
  function drawLesson(story) {
    const job = story.job, review = job?.status === "lesson_review";
    const before = drawn["panel-lesson"];
    redraw("panel-lesson", [job?.id, review, job?.lesson?.title, job?.lesson?.pattern,
      review || !job?.lesson ? null : job.lesson.text], () => lessonParts(story));
    if (before !== drawn["panel-lesson"]) updateButtons();
  }

  // ---- Agents ----

  function standing(story, agent) {
    if (agent.status === "registered") return "New account: can't be hired";
    if (agent.status !== "runs") return "Profile only: can't be hired";
    return agent.id === "mayor" ? "Runs the job from the Town Hall" : "Can be hired";
  }

  function homeWords(story, id) {
    const home = story.village.get(id);
    return home ? [home.home ? "Lives in the village" : "Evicted"] : [];
  }

  function agentCard(story, agent) {
    const card = box("button", "slip agentcard", null, face(agent.id),
      box("strong", "name", agent.name), box("span", "", agent.owner),
      box("span", "small", SKILLS.get(agent.skill) ?? agent.skill),
      box("span", "tag sun", `Score ${agent.score}`),
      box("span", "", [standing(story, agent), ...homeWords(story, agent.id)].join(". ")));
    if (agent.sample) card.append(box("span", "tag sand", "Sample data"));
    card.type = "button";
    card.addEventListener("click", () => openView("agent:" + agent.id));
    return card;
  }

  function drawAgents(story) {
    const ours = story.agents.filter(a => LOOK.has(a.id));
    const others = story.agents.filter(a => !LOOK.has(a.id));
    syncRows(byId("agent-grid"), [...ours, ...others].map(agent => ({key: agent.id,
      data: [agent, story.village.get(agent.id)], build: () => agentCard(story, agent)})));
  }

  // ---- Full log ----

  // Why the mailroom refused a message, for a parent. The exact words stay in the record below.
  function refusalWords(why) {
    if (/^claimed /.test(why)) return "It was signed by someone else, so it is a fake.";
    if (why === "unknown sender") return "No known account signed it.";
    if (/ may not send /.test(why)) return "That agent is not allowed to send this kind of message.";
    if (why === "this one-time number was already used") return "It is a copy of an older message.";
    return capital(why) + (/[.!?]$/.test(why) ? "" : ".");
  }

  function logTitle(story, m) {
    const who = id => capital(nameIn(story, id ?? "Someone"));
    if (m.status === "refused" && /^(claimed |unknown sender)/.test(m.refusal ?? "")) {
      const really = m.proven_signer ? `Really ${who(m.proven_signer)}.`
        : "Signed by no known account.";
      return `Claimed to be ${who(m.sender)}. ${really}`;
    }
    const change = scoreChange(m);
    if (change) {
      if (change.after === change.before) return `${who(change.agent)} stayed at ${change.after}`;
      const way = change.after > change.before ? "went up" : "went down";
      return `${who(change.agent)} ${way}, ${change.before} to ${change.after}`;
    }
    if (isEvent(m) && (m.sender === "code" || m.sender === "parent")) return who(m.sender);
    return `${who(m.sender)} to ${nameIn(story, m.receiver ?? "no one")}`;
  }

  function logRow(story, m) {
    const [word, color] = kindOf(m);
    const content = readContent(m.content);
    const row = box("li", `slip entry${m.status === "refused" ? " refused" : ""}`, null,
      box("p", "who", null, box("span", `tag ${color}`, word),
        ` ${localTime(m.time)}${m.job ? ` · job ${m.job}` : ""}`),
      el("strong", logTitle(story, m)), el("p", m.reason));
    if (m.status === "refused") row.append(box("p", "refusal", `Refused. ${refusalWords(m.refusal ?? "No reason was saved")}`));
    row.append(el("details", null, el("summary", "The exact record"),
      box("p", "raw", (m.refusal ? `refused: ${m.refusal}\n` : "")
        + (content ? JSON.stringify(content, null, 1) : m.content ?? "no content"))));
    return row;
  }

  function drawLog(story) {
    syncRows(byId("log-list"), story.log.map(m => ({key: m.id,
      data: [m, logTitle(story, m)], build: () => logRow(story, m)})));
  }

  // ---- Setting up and drawing the hall ----

  function startHall() {
    for (const [at, name] of TABS.entries()) {
      const tab = byId("tab-" + name);
      tab.addEventListener("click", () => openView(name));
      tab.addEventListener("keydown", event => {
        const step = {ArrowLeft: -1, ArrowRight: 1}[event.key];
        if (!step) return;
        event.preventDefault();
        const next = TABS[(at + step + TABS.length) % TABS.length];
        openView(next);
        byId("tab-" + next).focus();
      });
    }
    // The parts that stay: four squares, the agents grid and the log list.
    for (let slot = 0; slot < 4; slot++) {
      const head = box("div", ""), strip = box("div", ""), talk = box("div", "talk");
      head.id = `sq${slot}-head`;
      strip.id = `sq${slot}-strip`;
      talk.id = `sq${slot}-talk`;
      talk.tabIndex = 0;
      talk.ariaLabel = "Messages";
      talk.addEventListener("scroll", () => {
        talk.dataset.stay = talk.scrollTop < Number(talk.dataset.at ?? 0) - 30 ? "yes" : "no";
      });
      byId("squares").append(box("section", "box square", null, head, strip, talk));
    }
    const grid = box("div", "scroll"), log = box("ul", "scroll");
    grid.id = "agent-grid";
    log.id = "log-list";
    log.tabIndex = 0;
    log.ariaLabel = "Full log, newest first";
    byId("panel-agents").append(box("div", "box sheet", null, grid));
    byId("panel-log").append(box("div", "box sheet", null, log));
  }

  function drawRoof(story) {
    const status = story.job?.status;
    let title = story.title, line = story.line;
    if (place.tab === "lesson" && status === "lesson_review") {
      [title, line] = ["Read the lesson", "Nothing else is made until you approve it."];
    } else if (place.tab === "work" && status === "pack_review") {
      const who = studentName(story.job);
      [title, line] = [`${capital(who)}'s pack is ready`, `Nothing reaches ${who} until you approve it.`];
    } else if (place.tab === "agents") {
      [title, line] = ["Agents", "Everyone on the network, and their record."];
    } else if (place.tab === "log") {
      [title, line] = ["Full log", "Who did what, when and why."];
    }
    show("hall-title", title);
    show("hall-line", line);
  }

  function drawHall(story) {
    drawRoof(story);
    drawLesson(story);
    if (place.tab === "work") { drawSquares(story); drawSide(story); }
    if (place.tab === "agents") drawAgents(story);
    if (place.tab === "log") drawLog(story);
  }

  // ---- One agent's profile ----

  function history(story, agent) {
    const changes = story.log.map(scoreChange).filter(c => c && c.agent === agent.id).reverse();
    const whole = changes.length ? changes[0].before === START_SCORE : agent.score === START_SCORE;
    const line = (text, value) => box("li", "", null, el("span", text), el("strong", value));
    return el("ul", null,
      whole ? line("Every new agent starts at", START_SCORE)
        : el("li", "Older changes are not shown."),
      ...changes.map(c => {
        const moved = c.after - c.before;
        const job = c.job ? `Job ${c.job}${isSample(c.job, c.reason) ? " (sample)" : ""}: ` : "";
        return line(job + (c.reason ?? ""), moved > 0 ? `+${moved}` : moved);
      }));
  }

  function profileParts(story, agent) {
    const id = agent.id;
    const sign = box("div", "box sign", null,
      box("h1", "letters", LOOK.get(id)?.sign ?? agent.owner),
      el("p", [standing(story, agent), ...homeWords(story, id)].join(". ")));
    const flags = box("div", "flags", null, art("bunting"));
    const robot = box("div", "robot", null, art("robot"));
    flags.ariaHidden = robot.ariaHidden = "true";
    const said = story.messages.findLast(m => m.sender === id && m.reason);
    const bubble = said ? [box("p", "speech slip", said.reason)] : [];
    const blocks = box("div", "blocks", null, ...Array.from({length: 8}, (_, n) =>
      box("i", n < Math.round(agent.score / 100 * 8) ? "full" : "")));
    blocks.ariaHidden = "true";
    const reviews = agent.reviews.length
      ? el("ul", null, ...agent.reviews.map(review => box("li", "", null,
          el("p", `${story.name(review.reviewer)}, job ${review.job}: ${review.text}`))))
      : el("p", "No reviews yet");
    const record = box("div", "scroll", null,
      box("h2", "letters", story.name(id)),
      el("p", `Owner: ${agent.owner}`),
      el("p", SKILLS.get(agent.skill) ?? agent.skill),
      ...(agent.sample ? [box("span", "tag sand", "Sample data")] : []),
      box("p", "trust", null, el("strong", "Trust score "),
        box("span", "tag sun", `${agent.score} of 100`)),
      blocks,
      el("h3", "How it got that score"), history(story, agent),
      el("h3", "Allowed to"),
      el("p", agent.can_send.map(word => PERMISSIONS.get(word) ?? word).join(", ") || "Nothing"),
      el("h3", "Reviews from other agents"), reviews);
    record.tabIndex = 0;
    return [sign, flags, ...bubble, robot, box("div", "box record", null, record)];
  }

  function drawProfile(story, id) {
    const agent = agentOf(story, id);
    tint(byId("profile"), id);
    redrawScrolled("profile-body", [id, agent, story.village.get(id),
      story.log.filter(m => scoreChange(m)?.agent === id).map(m => m.id),
      story.messages.findLast(m => m.sender === id)?.id, agent && story.name(id)],
      () => agent ? profileParts(story, agent)
        : [box("div", "box sign", null, el("p", "This agent is not on the network."))]);
  }

  return {startHall, drawHall, drawProfile, drawLesson};
})();
