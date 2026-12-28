"""python -m checks.check_sound: when the sounds play, in a real browser. No Claude calls.

It feeds the page made-up answers one after the other and writes down what sound.js plays.
How it sounds is for a person to judge."""
import html
import json
import re
import subprocess
import tempfile
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import app
from checks import screens
from checks.states import AGENTS, STATES

# Runs right after the page's own scripts, before any answer of the program.
EARS = """<script>
const heard = [], made = [], errors = [];
let starts = 0;
addEventListener("error", event => errors.push(event.message));
if (typeof AudioContext !== "undefined") {
  const Real = AudioContext, real = AudioScheduledSourceNode.prototype.start;
  window.AudioContext = class extends Real { constructor() { super(); made.push(this); } };
  for (const kind of [OscillatorNode, AudioBufferSourceNode]) {
    const start = kind.prototype.start;
    kind.prototype.start = function (...given) { starts += 1; return start.apply(this, given); };
  }
}
const play = sound.play;
sound.play = name => { if (name && sound.isOn()) heard.push(name); return play(name); };
const wait = ms => new Promise(done => setTimeout(done, ms));
const take = () => heard.splice(0);
const press = id => byId(id).click();
(async () => {
  const result = {};
  await wait(3500);
  %s
  result.errors = errors;
  const out = document.createElement("pre");
  out.id = "result";
  out.textContent = JSON.stringify(result);
  document.body.append(out);
})();
</script>"""


class Changing(screens.Fake):
    """Gives a new made-up answer each time the page says it is ready for the next one."""
    names, at, steps, silent = [], 0, "", False

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/next":
            Changing.at += 1
            return self.reply(b"{}")
        shot = STATES[self.names[min(self.at, len(self.names) - 1)]]
        if path == "/":
            no_audio = "<script>delete window.AudioContext;</script>" if self.silent else ""
            return self.reply((no_audio + app.build_page() + EARS % self.steps).encode(), "text/html")
        if path == "/state":
            return self.reply(json.dumps(shot["state"]).encode())
        if path == "/agents":
            return self.reply(json.dumps(shot.get("agents", AGENTS)).encode())
        screens.Fake.shot = shot
        return super().do_GET()

    def do_POST(self):
        screens.Fake.shot = STATES[self.names[0]]
        super().do_POST()

    def reply(self, body, kind="application/json"):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        for header, value in app.PAGE_HEADERS.items():
            self.send_header(header, value)
        self.end_headers()
        self.wfile.write(body)


# The moment just before the pack is ready: the Workload Balancer has moved in.
packed = STATES["06-pack-ready"]
STATES["planning"] = {**packed, "state": {**packed["state"], "job": {
    **packed["state"]["job"], "status": "working", "waiting_for": "workload-balancer:work"}}}

server = ThreadingHTTPServer(("127.0.0.1", 0), Changing)
threading.Thread(target=server.serve_forever, daemon=True).start()
browser = next(path for path in screens.BROWSERS if Path(path).exists())


def run(profile, names, steps, silent=False, seconds=120):
    Changing.names, Changing.at, Changing.steps, Changing.silent = names, 0, steps, silent
    done = subprocess.run(
        [browser, "--headless=new", f"--user-data-dir={profile}", "--no-first-run", "--mute-audio",
         "--autoplay-policy=no-user-gesture-required", "--window-size=1440,900",
         f"--virtual-time-budget={seconds * 1000}", "--dump-dom",
         f"http://127.0.0.1:{server.server_port}/#code=made-up"],
        capture_output=True, timeout=180, check=True)
    found = re.search(r'<pre id="result">(.*?)</pre>', done.stdout.decode("utf-8"), re.S)
    assert found, "the page did not finish"
    result = json.loads(html.unescape(found[1]))
    assert result.pop("errors") == [], result
    return result


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
    got = run(profile, ["07-approved-map"], """
  result.before = [heard.length, made.length, byId("sound").textContent, byId("sound").ariaPressed];
  byId("map").click();
  await wait(4000);
  result.first = [take(), sound.playing()];
  press("theme"); result.night = [take(), (await wait(50), sound.playing())];
  press("theme"); await wait(50); result.day = [take(), sound.playing()];
  press("sound");
  const quiet = starts;
  result.off = [made.map(one => one.state), sound.playing(), byId("sound").textContent, byId("sound").ariaPressed];
  press("theme"); openView("house"); say("Hello"); await wait(30000);
  result.later = [take(), starts - quiet];""")
    assert got["before"] == [0, 0, "Sound on", "true"], got
    nature = ["wind", "water", "birds", "crickets", "sheep", "ducks"]
    day = [name for name in nature if name != "crickets"]
    assert got["first"][0] == [] and sorted(got["first"][1]) == sorted(day), got
    print("PASS nothing before the first click, and an old job makes no sound when the page opens")
    assert got["night"][0] == ["night"] and "crickets" in got["night"][1] and not {"birds", "wind", "water"} & set(got["night"][1]), got
    assert {"sheep", "ducks"} <= set(got["night"][1]), got
    assert got["day"][0] == ["day"] and sorted(got["day"][1]) == sorted(day), got
    print("PASS wind, water and birds by day; only crickets, sheep and ducks at night")
    assert got["off"] == [["closed"], [], "Sound off", "false"] and got["later"] == [[], 0], got
    print("PASS off closes the sound at once, and nothing starts in the next 30 seconds")

    got = run(profile, ["01-first-start"], """
  result.off = byId("sound").textContent;
  press("theme"); await wait(500);
  result.made = made.length;
  press("sound"); result.on = [byId("sound").textContent, take(), sound.isOn()];""")
    assert got == {"off": "Sound off", "made": 0, "on": ["Sound on", ["tock"], True]}, got
    print("PASS the choice is remembered after the page is opened again")

    story = [("02-drafting", None), ("03-lesson-ready", "alert"), ("04-first-hire", "movein"),
             ("05-evicted", "evicted"), ("05-caught-and-replaced", "movein"),
             ("planning", "movein"), ("06-pack-ready", "bell"), ("07-approved-map", "up")]
    got = run(profile, ["01-first-start"] + [name for name, _ in story], f"""
  byId("map").click();
  result.heard = [];
  for (let i = 0; i < {len(story)}; i++) {{
    take();
    await fetch("/next");
    await wait(9000);
    result.heard.push(take());
  }}""")
    small = {"message", "card", "news", "letter", "arrive"}
    for (name, expected), heard in zip(story, got["heard"]):
        assert [one for one in heard if one not in small] == ([expected] if expected else []), (name, heard)
        print(f"  {name}: {', '.join(heard) or 'nothing'}")
    print("PASS each thing that happens plays once, and only the most important of those together")

    # One new message and nothing else. village.js takes the letter off the road at the end.
    got = run(profile, ["04-first-hire", "04-working"], """
  byId("map").click();
  await fetch("/next");
  await wait(1500); result.letters = byId("life").querySelectorAll(".letter").length;
  for (const one of byId("life").querySelectorAll(".letter")) one.remove(); // no pictures are drawn here
  await wait(500); result.heard = take();""")
    assert got["letters"] == 1 and [one for one in got["heard"] if one != "news"] == ["letter", "arrive"], got
    print("PASS a letter flutters when it leaves and ticks when it arrives")

    got = run(profile, ["01-first-start", "08-fake-reviews"], """
  byId("map").click();
  await fetch("/next");
  await wait(20000);
  result.heard = take();""")
    assert got["heard"] == ["news"], got
    print("PASS an attack page stays quiet: five refused reviews make one light tap")

    got = run(profile, ["04-checking", "09-stopped", "09-stopped"], """
  press("stop");
  await fetch("/next");
  await wait(8000);
  result.stop = take();""")
    assert got["stop"][0] == "stop" and not {"alert", "evicted", "down"} & set(got["stop"]), got
    print("PASS STOP plays its two knocks and no failure sound:", ", ".join(got["stop"]))

    got = run(profile, ["01-first-start"], """
  press("theme"); press("sound"); press("sound"); openView("house"); await wait(1500);
  result.works = [document.documentElement.dataset.theme, place.now, heard.length];""", silent=True)
    assert got["works"] == ["night", "hall", 0], got
    print("PASS a browser without sound shows the same working page")
server.shutdown()
print("PASS check_sound")
