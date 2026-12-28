"""python -m checks.screens [name ...]: pictures of the page in every state. No Claude calls.

Made-up answers for /state and /agents are fed to the real page, and Chrome or Edge takes the
pictures. Add --serve name to look at one state in your own browser. Saves to design/built/."""
import json
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import app
from checks.states import AGENTS, STATES

OUT = Path(__file__).resolve().parent.parent / "design" / "built"
BROWSERS = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]
# Added to the page only here: waits for the first drawing, then clicks like a person would.
STEPS = """<script>setTimeout(async () => {
  const wait = ms => new Promise(done => setTimeout(done, ms));
  %s
}, 1500);</script>"""


class Fake(BaseHTTPRequestHandler):
    shot = None  # the state now being photographed

    def do_GET(self):
        name, kind = self.path.split("?")[0], "application/json"
        if name == "/":
            shot = Fake.shot
            page = app.build_page() + STEPS % shot.get("steps", "")
            if shot.get("night"):
                page = page.replace("startPage();", 'startPage(); setTheme("night");')
            if shot.get("before"):  # what the page saw first, so the change can be played
                Fake.polls = 0
            body, kind = page.encode(), "text/html"
        elif name == "/state":
            Fake.polls = getattr(Fake, "polls", 9) + 1
            early = Fake.polls <= 1 and Fake.shot.get("before")
            body = json.dumps(early or Fake.shot["state"]).encode()
        elif name == "/agents":
            body = json.dumps(Fake.shot.get("agents", AGENTS)).encode()
        elif name.removeprefix("/fonts/") in app.FONTS:
            body, kind = app.FONTS[name.removeprefix("/fonts/")].read_bytes(), "font/ttf"
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", kind)
        for header, value in app.PAGE_HEADERS.items():
            self.send_header(header, value)
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):  # the buttons do nothing here; only the student and Setup are answered
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        answers = {"/parent/student": {"status": "ok", "student": Fake.shot.get("student")},
                   "/parent/setup": Fake.shot.get("setup"),
                   "/parent/setup/use": Fake.shot.get("test"),
                   "/parent/setup/key": Fake.shot.get("test")}
        answer = answers.get(self.path)
        self.send_response(200 if answer else 403)
        self.end_headers()
        self.wfile.write(json.dumps(answer or {"refusal": "these are only pictures"}).encode())

    def log_message(self, *args):
        pass


def main():
    names = [name for name in sys.argv[1:] if not name.startswith("--")] or list(STATES)
    server = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    address = f"http://127.0.0.1:{server.server_port}/"
    if "--serve" in sys.argv:
        Fake.shot = STATES[names[0]]
        input(f"{names[0]} is at {address}#code=made-up  Press Enter to stop. ")
        return
    browser = next(path for path in BROWSERS if Path(path).exists())
    OUT.mkdir(exist_ok=True)
    for name in names:
        Fake.shot = shot = STATES[name]
        width, height = shot.get("size", (1440, 900))
        code = "" if shot.get("view_only") else "#code=made-up"
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
            subprocess.run([browser, "--headless=new", f"--user-data-dir={profile}",
                            "--hide-scrollbars", "--disable-gpu-sandbox", "--no-first-run",
                            f"--window-size={width},{height}",
                            f"--virtual-time-budget={shot.get('wait', 6000)}",
                            f"--screenshot={OUT / (name + '.jpg')}", address + code],
                           check=True, capture_output=True, timeout=90)
        print("saved", OUT / f"{name}.jpg", flush=True)


if __name__ == "__main__":
    main()
