"""python -m checks.check_page: the plain page and how it is served. Makes no Claude calls."""
import http.client
import os
import re
import shutil
import socket
import tempfile
import threading
import time
from html.parser import HTMLParser
from pathlib import Path

# Set first, so this can never touch the real data folder.
folder = tempfile.mkdtemp()
os.environ["DUMROO_DATA_DIR"] = folder

import uvicorn  # noqa: E402

import app, reset, sample  # noqa: E401, E402

PAGE = (Path(__file__).resolve().parent.parent / "page.html").read_text(encoding="utf-8")
reset.reset(folder)

with socket.socket() as probe:
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
server = uvicorn.Server(uvicorn.Config(app.app, host="127.0.0.1", port=port, log_level="critical"))
threading.Thread(target=server.run, daemon=True).start()
while not server.started:
    time.sleep(0.02)


def get(headers):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    connection.request("GET", "/", headers=headers)
    reply = connection.getresponse()
    result = reply.status, reply.headers, reply.read().decode()
    connection.close()
    return result


status, headers, served = get({})
assert status == 200 and headers["Content-Type"].startswith("text/html"), (status, headers)
assert served.splitlines() == PAGE.splitlines()
wanted = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": "default-src 'none'; script-src 'unsafe-inline'; "
    "style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'none'; "
    "frame-ancestors 'none'",
}
for name, value in wanted.items():
    assert headers.get_all(name) == [value], (name, headers.get_all(name))
print("PASS GET / gives the page with the four safety headers")

assert app.PARENT_CODE not in served and app.PARENT_CODE not in str(headers)
print("PASS the parent's code is not in the page or its headers")

status, _, refused = get({"Host": "evil.example"})
assert status == 400 and "<script>" not in refused, (status, refused)
print("PASS GET / with a wrong Host is refused")


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.values, self.labels, self.bad = {}, set(), []

    def handle_starttag(self, tag, attrs):
        found = dict(attrs)
        self.bad += [name for name in found if name.startswith("on") or name in ("href", "src")]
        if tag == "input":
            self.values[found["id"]] = found.get("value")
        if tag == "label":
            self.labels.add(found.get("for"))


page = Page()
page.feed(PAGE)
forbidden = ["innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "setAttribute",
             "localStorage", "sessionStorage", "indexedDB", "cookie", "console.", "eval(",
             "new Function", ".href", ".src", "window.open", "DOMParser",
             "createContextualFragment"]
used = [word for word in forbidden if word in PAGE]
used += re.findall(r"\.on[a-z]+\s*=", PAGE) + page.bad
assert not used, used
print("PASS page.html has no HTML-building, storage, console, inline handler or link calls")

# The code is used in one request header, only for /parent/ addresses.
assert PAGE.count('"X-Parent-Code": parentCode') == 1 and PAGE.count('redirect: "error"') == 1
paths = re.findall(r"sendAsParent\(\"\w+\", [\"`]([^\"`]*)", PAGE)
assert len(paths) == 4 and all(path.startswith("/parent/") for path in paths), paths
print("PASS the code goes only in X-Parent-Code, to /parent/ addresses, with no redirects")

prefilled = {"goal": "Add and subtract fractions with unlike bottoms",
             "limit": str(sample.DAILY_LIMIT),
             **{f"free-{day}": str(minutes) for day, minutes in sample.FREE_MINUTES.items()}}
assert page.values == prefilled, page.values
assert set(prefilled) <= page.labels, page.labels
print("PASS the form is prefilled from sample.py and every input has a label")

server.should_exit = True
shutil.rmtree(folder, ignore_errors=True)
print("PASS check_page")
