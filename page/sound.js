// ---- sound.js: every sound of the Village, made by code. No sound files. ----
// It has its own <script>, only listens, and nothing else calls it: without it the page works
// the same. The first part makes the sounds, the second part decides when they play.

const sound = (() => {
  let ctx = null, out = null, noise = null;
  const buses = {};          // loudness of each group
  let wall = null;           // nature and animals go through it: softer and duller indoors
  let lastAnimal = -9;       // so two animals never call at once
  const loops = new Map();   // name -> how to stop it
  // Nature is the quietest, then animals, then buttons, then things that pop up.
  const LOUD = {nature: 0.5, animals: 0.4, buttons: 0.6, popups: 0.7};

  const between = (low, high) => low + Math.random() * (high - low);
  const oneOf = list => list[Math.floor(Math.random() * list.length)];

  function start() {
    if (ctx) return;
    ctx = new AudioContext();
    const limit = ctx.createDynamicsCompressor(); // many sounds at once never get loud
    limit.threshold.value = -14;
    limit.ratio.value = 12;
    limit.attack.value = 0.003;
    out = ctx.createGain();
    out.connect(limit).connect(ctx.destination);
    wall = {filter: ctx.createBiquadFilter(), gain: ctx.createGain()};
    wall.filter.type = "lowpass";
    wall.filter.frequency.value = 18000; // outdoors: nothing changes
    wall.filter.connect(wall.gain).connect(out);
    for (const [name, loud] of Object.entries(LOUD)) {
      buses[name] = ctx.createGain();
      buses[name].gain.value = loud;
      buses[name].connect(name === "nature" || name === "animals" ? wall.filter : out);
    }
    noise = softNoise(6);
  }

  // Noise with less high hiss, which is what wind, water and paper are made of.
  function softNoise(seconds) {
    const buffer = ctx.createBuffer(1, ctx.sampleRate * seconds, ctx.sampleRate);
    const data = buffer.getChannelData(0);
    let a = 0, b = 0, c = 0;
    for (let i = 0; i < data.length; i++) {
      const white = Math.random() * 2 - 1;
      a = 0.997 * a + 0.03 * white;
      b = 0.963 * b + 0.075 * white;
      c = 0.57 * c + 0.25 * white;
      data[i] = (a + b + c + white * 0.05) * 0.9;
    }
    const join = Math.floor(ctx.sampleRate * 0.25); // the end melts into the start: no click
    for (let i = 0; i < join; i++) {
      const mix = i / join, end = data.length - join + i;
      data[end] = data[end] * (1 - mix) + data[i] * mix;
    }
    return buffer;
  }

  // ---- The two building blocks: a note and a breath of noise ----

  function shape(t, attack, dur, loud) {
    const gain = ctx.createGain();
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.linearRampToValueAtTime(loud, t + attack);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    return gain;
  }

  function note(bus, {f, to = f, type = "sine", at = 0, dur = 0.2, attack = 0.005, loud = 0.3}) {
    const t = ctx.currentTime + 0.01 + at, osc = ctx.createOscillator();
    osc.type = type;
    osc.frequency.setValueAtTime(f, t);
    osc.frequency.exponentialRampToValueAtTime(to, t + dur * 0.8);
    osc.connect(shape(t, attack, dur, loud)).connect(buses[bus]);
    osc.start(t);
    osc.stop(t + dur + 0.05);
  }

  function breath(bus, {f, to = f, type = "bandpass", q = 0.8, at = 0, dur = 0.2, attack = 0.01,
                        loud = 0.3}) {
    const t = ctx.currentTime + 0.01 + at, source = ctx.createBufferSource();
    const filter = ctx.createBiquadFilter();
    source.buffer = noise;
    filter.type = type;
    filter.Q.value = q;
    filter.frequency.setValueAtTime(f, t);
    filter.frequency.exponentialRampToValueAtTime(to, t + dur);
    source.connect(filter).connect(shape(t, attack, dur, loud)).connect(buses[bus]);
    source.start(t, between(0, 4));
    source.stop(t + dur + 0.05);
  }

  // A soft wooden bar, like a marimba. All the little tunes use it.
  function bar(bus, f, at = 0, loud = 0.3, dur = 0.5) {
    note(bus, {f, at, dur, loud});
    note(bus, {f: f * 3.95, at, dur: dur * 0.25, loud: loud * 0.22});
  }

  // ---- Buttons ----

  function tock(f = oneOf([410, 465, 520, 585]), loud = 1) {
    f *= between(0.97, 1.03);
    loud *= between(0.85, 1);
    note("buttons", {f, to: f * 0.86, dur: 0.09, attack: 0.002, loud});
    note("buttons", {f: f * 2.7, dur: 0.035, attack: 0.001, loud: loud * 0.35});
    breath("buttons", {f: 1900, dur: 0.02, attack: 0.001, loud: loud * 0.6});
  }

  // ---- Animals ----

  // A buzzing voice through a mouth: three filters make the "aa" or the "wack".
  function voice({f, to, dur, attack, mouth, shake = 0, speed = 9, at = 0, loud}) {
    const t = ctx.currentTime + 0.01 + at, osc = ctx.createOscillator();
    osc.type = "sawtooth";
    osc.frequency.setValueAtTime(f, t);
    osc.frequency.linearRampToValueAtTime(to, t + dur);
    const all = ctx.createGain();
    all.gain.setValueAtTime(0.0001, t);
    all.gain.linearRampToValueAtTime(loud, t + attack);
    all.gain.setValueAtTime(loud, t + dur * 0.65);
    all.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    const tremble = ctx.createGain();
    if (shake) {
      const wobble = ctx.createOscillator(), pitch = ctx.createGain(), level = ctx.createGain();
      wobble.frequency.value = speed;
      pitch.gain.value = f * shake * 0.12;
      level.gain.value = shake * 0.5;
      wobble.connect(pitch).connect(osc.frequency);
      wobble.connect(level).connect(tremble.gain);
      wobble.start(t);
      wobble.stop(t + dur + 0.05);
    }
    for (const [middle, q, part] of mouth) {
      const filter = ctx.createBiquadFilter(), gain = ctx.createGain();
      filter.type = "bandpass";
      filter.frequency.value = middle;
      filter.Q.value = q;
      gain.gain.value = part;
      osc.connect(filter).connect(gain).connect(tremble);
    }
    tremble.connect(all).connect(buses.animals);
    osc.start(t);
    osc.stop(t + dur + 0.05);
  }

  function sheep() {
    const [f, dur] = oneOf([[128, 1.05], [152, 0.9], [185, 0.75]]); // three grown sheep, all deep
    const pitch = f * between(0.95, 1.05);
    voice({f: pitch * 1.05, to: pitch * 0.9, dur: dur * between(0.9, 1.15), attack: 0.07, shake: 0.7,
      speed: between(6.5, 8.5), loud: 0.6, mouth: [[480, 3, 1], [880, 4, 0.7], [2000, 6, 0.15]]});
  }

  function duck() {
    const f = between(205, 260), times = oneOf([1, 2, 3]);
    for (let i = 0; i < times; i++) {
      voice({f: f * (1 - i * 0.04), to: f * 0.74, dur: 0.17, attack: 0.015, at: i * 0.23,
        loud: 0.95 * (1 - i * 0.18), mouth: [[950, 3, 1], [1600, 4, 0.9], [2900, 5, 0.3]]});
    }
  }

  // ---- Birds and crickets ----

  function bird() {
    const f = between(2300, 3300), loud = between(0.09, 0.15);
    oneOf([
      () => { for (let i = 0; i < 3; i++) // tweet tweet tweet
        note("nature", {f: f * 1.25, to: f * 0.95, at: i * 0.16, dur: 0.11, attack: 0.02, loud}); },
      () => { for (let i = 0; i < 7; i++) // a fast trill
        note("nature", {f: f * (i % 2 ? 1.18 : 1), at: i * 0.065, dur: 0.06, attack: 0.015, loud}); },
      () => { note("nature", {f: f * 0.9, to: f * 1.1, dur: 0.2, attack: 0.04, loud}); // two notes
        note("nature", {f: f * 0.8, to: f * 0.74, at: 0.26, dur: 0.3, attack: 0.04, loud}); }
    ])();
  }

  function cricket() {
    const f = between(3900, 4400), loud = between(0.07, 0.11);
    for (let i = 0; i < 4; i++) note("nature", {f, at: i * 0.045, dur: 0.035, attack: 0.012, loud});
  }

  // ---- Every single sound, by name ----

  const SOUNDS = {
    tock: () => tock(),
    approve: () => { tock(440, 0.7); bar("buttons", 523, 0.05, 0.3); bar("buttons", 784, 0.15, 0.32, 0.7); },
    reject: () => { tock(300, 0.9); note("buttons", {f: 262, to: 208, at: 0.05, dur: 0.3, attack: 0.02, loud: 0.3}); },
    stop: () => { // two firm wooden knocks
      for (const at of [0, 0.15]) {
        note("buttons", {f: 215, to: 150, at, dur: 0.13, attack: 0.002, loud: 0.5});
        note("buttons", {f: 560, at, dur: 0.05, attack: 0.001, loud: 0.19});
        breath("buttons", {f: 1100, at, dur: 0.03, attack: 0.001, loud: 0.5});
      }
      duckNature();
    },
    door: () => {
      tock(700, 0.5);
      breath("buttons", {f: 420, to: 760, q: 3, at: 0.05, dur: 0.24, attack: 0.09, loud: 0.5});
      note("buttons", {f: 120, to: 78, at: 0.27, dur: 0.17, attack: 0.004, loud: 0.55});
    },
    night: () => [1047, 880, 698, 523].forEach((f, i) => bar("buttons", f, i * 0.08, 0.17, 0.8)),
    day: () => [523, 698, 880, 1047].forEach((f, i) => bar("buttons", f, i * 0.08, 0.17, 0.8)),

    message: () => {
      const f = between(300, 370);
      note("popups", {f, to: f * 2.6, dur: 0.11, attack: 0.006, loud: 0.65});
    },
    card: () => {
      breath("popups", {f: 1500, to: 3400, dur: 0.22, attack: 0.09, loud: 1});
      breath("popups", {f: 900, at: 0.2, dur: 0.05, attack: 0.002, loud: 0.9});
    },
    news: () => { bar("popups", 660, 0, 0.36, 0.3); },
    letter: () => { for (let i = 0; i < 5; i++) // a flutter
      breath("popups", {f: between(1800, 3000), at: i * 0.07, dur: 0.065, attack: 0.02, loud: 1 - i * 0.12}); },
    arrive: () => { breath("popups", {f: 1300, dur: 0.05, attack: 0.002, loud: 0.9}); bar("popups", 880, 0.02, 0.3, 0.25); },
    movein: () => {
      breath("popups", {type: "lowpass", f: 1500, to: 220, dur: 0.55, attack: 0.04, loud: 0.75});
      bar("popups", 523, 0.3, 0.26);
      bar("popups", 784, 0.44, 0.28, 0.8);
    },
    evicted: () => {
      breath("popups", {type: "lowpass", f: 800, to: 110, dur: 0.75, attack: 0.03, loud: 0.95});
      bar("popups", 392, 0.34, 0.28);
      bar("popups", 294, 0.52, 0.3, 0.9);
    },
    up: () => [523, 659, 784].forEach((f, i) => bar("popups", f, i * 0.09, 0.24, 0.45)),
    down: () => [440, 330].forEach((f, i) => bar("popups", f, i * 0.14, 0.26, 0.5)),
    bell: () => [[1, 0.26, 2.4], [2.01, 0.13, 1.7], [2.76, 0.09, 1.2], [5.4, 0.04, 0.6]].forEach(
      ([part, loud, dur]) => note("popups", {f: 587 * part, dur, attack: 0.004, loud})),
    alert: () => { note("popups", {f: 262, dur: 0.55, attack: 0.03, loud: 0.3});
      note("popups", {f: 393, dur: 0.4, attack: 0.03, loud: 0.1}); },

    sheep, duck, bird, cricket
  };

  function play(name) {
    if (ctx && SOUNDS[name]) SOUNDS[name]();
  }

  // ---- Sounds that go on ----

  // Noise that never ends. change(gain, filter) runs again and again to keep it alive.
  function flowing({type, f, q, loud, change, every}) {
    const source = ctx.createBufferSource(), filter = ctx.createBiquadFilter(), gain = ctx.createGain();
    source.buffer = noise;
    source.loop = true;
    filter.type = type;
    filter.frequency.value = f;
    filter.Q.value = q;
    gain.gain.value = 0;
    gain.gain.setTargetAtTime(loud, ctx.currentTime, 1); // fades in
    source.connect(filter).connect(gain).connect(buses.nature);
    source.start(0, between(0, 4));
    let timer = 0;
    const next = () => { change(gain, filter); timer = setTimeout(next, between(...every) * 1000); };
    timer = setTimeout(next, 3500);
    return () => {
      clearTimeout(timer);
      gain.gain.cancelScheduledValues(ctx.currentTime);
      gain.gain.setTargetAtTime(0, ctx.currentTime, 1); // fades to nothing, then ends
      source.stop(ctx.currentTime + 7);
    };
  }

  function nowAndThen(work, low, high, first = 0) {
    let timer = 0;
    const next = () => { work(); timer = setTimeout(next, between(low, high) * 1000); };
    timer = setTimeout(next, first * 1000);
    return () => clearTimeout(timer);
  }

  function alone(animal) {
    if (ctx.currentTime - lastAnimal < 3) return;
    lastAnimal = ctx.currentTime;
    animal();
  }

  const WIND = 0.5, WATER = 0.5; // Paul found them too loud at 1. Change these two numbers.
  const LOOPS = {
    wind: () => flowing({type: "lowpass", f: 420, q: 0.6, loud: 0.09 * WIND, every: [1.8, 4.5],
      change: (gain, filter) => { // a gust: louder and brighter together
        const gust = between(0, 1), now = ctx.currentTime;
        gain.gain.setTargetAtTime((0.05 + gust * 0.15) * WIND, now, 1.1);
        filter.frequency.setTargetAtTime(280 + gust * 520, now, 1.1);
      }}),
    water: () => {
      const stream = flowing({type: "bandpass", f: 1050, q: 0.5, loud: 0.2 * WATER, every: [0.25, 0.7],
        change: (gain, filter) => {
          gain.gain.setTargetAtTime(between(0.14, 0.25) * WATER, ctx.currentTime, 0.2);
          filter.frequency.setTargetAtTime(between(850, 1300), ctx.currentTime, 0.25);
        }});
      const drops = nowAndThen(() => {
        const f = between(420, 980);
        note("nature", {f, to: f * between(1.25, 1.7), dur: between(0.04, 0.09), attack: 0.01,
          loud: between(0.02, 0.07) * WATER});
      }, 0.05, 0.28, 0.4);
      return () => { stream(); drops(); };
    },
    birds: () => nowAndThen(bird, 8, 20, 0.5),
    crickets: () => nowAndThen(cricket, 0.55, 1.1, 0.2),
    sheep: () => nowAndThen(() => alone(sheep), 25, 60, between(8, 25)),
    ducks: () => nowAndThen(() => alone(duck), 30, 70, between(15, 45))
  };

  function loop(name, on) {
    if (!ctx || on === loops.has(name)) return;
    if (on) {
      loops.set(name, LOOPS[name]());
    } else {
      loops.get(name)();
      loops.delete(name);
    }
  }

  // ---- Loudness ----

  function duckNature() { // STOP: nature holds its breath
    const gain = buses.nature.gain, now = ctx.currentTime;
    gain.setTargetAtTime(0.05, now, 0.05);
    gain.setTargetAtTime(LOUD.nature, now + 1.2, 0.6);
  }

  function inside(yes) { // in the Town Hall or a house
    if (!ctx) return;
    wall.filter.frequency.setTargetAtTime(yes ? 500 : 18000, ctx.currentTime, 0.15);
    wall.gain.gain.setTargetAtTime(yes ? 0.45 : 1, ctx.currentTime, 0.15);
  }

  function hush() { // everything that goes on stops, and so do its timers
    for (const name of [...loops.keys()]) loop(name, false);
  }

  function pause() {
    hush();
    ctx?.suspend();
  }

  function off() { // closing it silences every sound at once
    if (!ctx) return;
    hush();
    ctx.close();
    ctx = null;
    lastAnimal = -9;
  }

  return {start, play, loop, inside, pause, off, resume: () => ctx?.resume(),
          loops: Object.keys(LOOPS), playing: () => [...loops.keys()], isOn: () => ctx !== null};
})();

// ---- When the sounds play ----

(() => {
  const app = byId("app"), button = byId("sound"), root = document.documentElement;
  const KEY = "village-sound"; // the only thing the page remembers in the browser
  // The most important first. Of the things that pop up together, only the first one plays.
  const POPUPS = ["evicted", "movein", "down", "up", "bell", "alert", "letter", "news", "card", "message"];
  let wanted = true;    // the button says Sound on
  let before = null;    // what the last answer of the program held
  let waiting = [];     // things that popped up just now
  let stopPressed = 0;  // when STOP was pressed

  // An error in a sound must never reach the page.
  const safely = work => (...given) => {
    try {
      return work(...given);
    } catch {
      return undefined;
    }
  };

  const remembered = safely(() => localStorage.getItem(KEY));
  const remember = safely(value => localStorage.setItem(KEY, value));

  function showButton() {
    button.textContent = wanted ? "Sound on" : "Sound off";
    button.ariaPressed = String(wanted);
  }

  // Starts and stops what goes on. Wind, water and birds are for the day, crickets for the night,
  // and the sheep and ducks for both.
  const tune = safely(() => {
    if (!sound.isOn() || document.hidden) return;
    const night = root.dataset.theme === "night";
    for (const name of sound.loops) {
      sound.loop(name, name === "crickets" ? night : ["wind", "water", "birds"].includes(name) ? !night : true);
    }
    sound.inside(app.dataset.place !== "map");
  });

  const begin = safely(() => { // only ever called from a click
    if (!wanted || sound.isOn() || typeof AudioContext === "undefined") return;
    sound.start();
    tune();
  });

  const playMostImportant = safely(() => {
    const now = waiting;
    waiting = [];
    sound.play(POPUPS.find(name => now.includes(name)));
  });

  const popUp = safely(name => {
    if (!sound.isOn() || !before || document.hidden) return;
    if (!waiting.length) setTimeout(playMostImportant, 60);
    waiting.push(name);
  });

  // ---- Buttons ----

  function soundOf(pressed) {
    const words = pressed.textContent.trim();
    if (pressed.id === "stop") return "stop";
    if (pressed.id === "theme") return root.dataset.theme === "night" ? "day" : "night";
    if (pressed.matches(".building, .agentcard")) return "door";
    if (/^(approve|start job|use |yes, use)/i.test(words)) return "approve";
    if (/^(reject|forget|yes, forget|leave it out)/i.test(words)) return "reject";
    return "tock";
  }

  // Runs before the button does its own work, so this still sees what was pressed.
  const clicked = safely(event => {
    const pressed = event.target.closest?.("button, label.button");
    if (pressed === button) return;
    begin();
    if (!pressed || pressed.disabled) return;
    const name = soundOf(pressed);
    if (name === "stop") stopPressed = Date.now();
    sound.play(name);
  });

  const switched = safely(() => {
    wanted = !wanted;
    remember(wanted ? "on" : "off");
    showButton();
    if (!wanted) return sound.off();
    begin();
    sound.play("tock");
  });

  // ---- What changed since the last answer of the program ----

  function snapshot() {
    const {job, village, log} = story;
    return {status: job && `${job.id}:${job.status}`, newest: log[0]?.id ?? 0,
            homes: new Map([...village].map(([id, lot]) => [id, lot.home]))};
  }

  const compare = safely(() => {
    const old = before, now = snapshot();
    before = now;
    if (!old) return; // the first answer is not news
    for (const [id, home] of now.homes) {
      if (home !== old.homes.get(id)) popUp(home ? "movein" : "evicted");
    }
    for (const line of story.log) {
      if (line.id <= old.newest) break; // newest first
      const change = scoreChange(line);
      if (change && change.after !== change.before) popUp(change.after > change.before ? "up" : "down");
    }
    if (now.status !== old.status) {
      const status = story.job?.status;
      if (status === "pack_review") popUp("bell");
      if (status === "lesson_review") popUp("alert");
      if (status === "failed" && Date.now() - stopPressed > 5000) popUp("alert");
    }
  });

  const watch = (id, options, work) => new MutationObserver(safely(work)).observe(byId(id), options);
  const added = changes => changes.flatMap(change => [...change.addedNodes]);
  const removed = changes => changes.flatMap(change => [...change.removedNodes]);
  const isLetter = node => node.classList?.contains("letter");

  function listen() {
    wanted = remembered() !== "off";
    showButton();
    button.addEventListener("click", switched);
    document.addEventListener("click", clicked, true);
    document.addEventListener("drawn", compare); // main.js: a new answer is on the page
    document.addEventListener("visibilitychange", safely(() => {
      if (document.hidden) return sound.pause();
      sound.resume();
      tune();
    }));
    new MutationObserver(tune).observe(root, {attributeFilter: ["data-theme"]});
    watch("app", {attributeFilter: ["data-place"]}, tune);
    watch("chat-log", {childList: true}, changes => {
      if (added(changes).some(node => !node.classList.contains("mine"))) popUp("message");
    });
    watch("chat-card", {childList: true}, changes => {
      if (added(changes).length) popUp("card");
    });
    watch("start-form", {attributeFilter: ["hidden"]}, () => {
      if (!byId("start-form").hidden) popUp("card");
    });
    watch("news", {childList: true}, changes => {
      if (added(changes).length) popUp("news");
    });
    watch("connection", {attributeFilter: ["hidden"]}, () => {
      if (!byId("connection").hidden) popUp("alert");
    });
    watch("life", {childList: true}, changes => { // village.js puts the letters on the road
      if (added(changes).some(isLetter)) popUp("letter");
      const landed = removed(changes).some(isLetter);
      if (landed && app.dataset.place === "map" && !document.hidden) sound.play("arrive");
    });
  }

  safely(listen)();
})();
