"""python -m checks.check_page: the page, how it is served, and who lives in the Village.
Makes no Claude calls."""
import http.client
import json
import os
import re
import shutil
import socket
import tempfile
import threading
import time
from html.parser import HTMLParser

# Set first, so this can never touch the real data folder.
folder = tempfile.mkdtemp()
os.environ["DUMROO_DATA_DIR"] = folder

import uvicorn  # noqa: E402

import app, db, reset, router, scores  # noqa: E401, E402

PAGE = app.build_page()  # with style, script and drawings in it, so every rule covers them all
reset.reset(folder)

with socket.socket() as probe:
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
server = uvicorn.Server(uvicorn.Config(app.app, host="127.0.0.1", port=port, log_level="critical"))
threading.Thread(target=server.run, daemon=True).start()
while not server.started:
    time.sleep(0.02)


def get(headers, path="/"):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    connection.request("GET", path, headers=headers)
    reply = connection.getresponse()
    result = reply.status, reply.headers, reply.read().decode(errors="replace")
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
    "style-src 'unsafe-inline'; connect-src 'self'; font-src 'self'; base-uri 'none'; "
    "form-action 'none'; frame-ancestors 'none'",
}
for name, value in wanted.items():
    assert headers.get_all(name) == [value], (name, headers.get_all(name))
print("PASS GET / gives the page with the four safety headers")

assert app.PARENT_CODE not in served and app.PARENT_CODE not in str(headers)
print("PASS the parent's code is not in the page or its headers")

assert "include" not in re.sub("(?s)<style>.*?</style>|<script>.*?</script>", "", PAGE).replace(
    'place of its "include" line', ""), "a file was not put in"
links = re.findall(r"url\(([^)]*)\)", PAGE) + re.findall(r"@import.*", PAGE)
assert all(re.fullmatch(r"#[\w-]+|/fonts/(Grandstander|PatrickHand)\.ttf", link) for link in links), links
assert set(re.findall(r"https?://[^\"' )]+", PAGE)) <= {"http://www.w3.org/2000/svg"}
print("PASS every file is in the page, and it asks for nothing but our two fonts")

for name in ("Grandstander.ttf", "PatrickHand.ttf"):
    status, headers, _ = get({}, "/fonts/" + name)
    assert status == 200 and headers["Content-Type"] == "font/ttf", (name, status)
for name in ("PatrickHand-OFL.txt", "Poppins-Bold.ttf", "..%2Fapp.py", "..%5Capp.py", "%2E%2E/app.py",
             "C:%5CWindows%5Cwin.ini", ""):
    assert get({}, "/fonts/" + name)[0] in (404, 307), name
print("PASS only the two listed fonts are served")

status, _, refused = get({"Host": "evil.example"})
assert status == 400 and "<script>" not in refused, (status, refused)
print("PASS GET / with a wrong Host is refused")


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.values, self.labels, self.bad = {}, set(), []
        self.textareas, self.chat_log = set(), None

    def handle_starttag(self, tag, attrs):
        found = dict(attrs)
        self.bad += [name for name in found if name.startswith("on") or name in ("href", "src")]
        if tag == "input":
            self.values[found["id"]] = found.get("value")
        if tag == "textarea":
            self.textareas.add(found.get("id"))
        if found.get("id") == "chat-log":
            self.chat_log = found
        if tag == "label":
            self.labels.add(found.get("for"))


page = Page()
page.feed(PAGE)
forbidden = ["innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "setAttribute",
             "localStorage", "sessionStorage", "indexedDB", "cookie", "console.", "eval(",
             "new Function", ".href", ".src", "window.open", "DOMParser",
             "createContextualFragment"]
# The one link the page makes: a download of a PDF it already holds, never an address from data.
download = "const url = URL.createObjectURL(await reply.blob());\n        const link = el(\"a\");\n        link.href = url;"
assert PAGE.count(download) == 1
own_links = PAGE.replace(download, "")
# The browser remembers one thing: Sound on or Sound off.
for memory in ('localStorage.getItem(KEY)', 'localStorage.setItem(KEY, value)'):
    assert own_links.count(memory) == 1
    own_links = own_links.replace(memory, "")
assert 'const KEY = "village-sound"' in PAGE and 'remember(wanted ? "on" : "off")' in PAGE
used = [word for word in forbidden if word in own_links]
used += re.findall(r"\.on[a-z]+\s*=", PAGE) + page.bad
assert not used, used
print("PASS page.html has no HTML-building, storage, console, inline handler or link calls")

# The code is used in one request header, only for /parent/ addresses.
assert PAGE.count('"X-Parent-Code": parentCode') == 1 and PAGE.count('redirect: "error"') == 1
paths = re.findall(r"sendAsParent\(\"\w+\", [\"`]([^\"`]*)", PAGE)
paths += re.findall(r"postAsParent\([\"`]([^\"`]*)", PAGE)  # chat, Setup and PDFs call it themselves
assert len(set(paths)) == len(paths) == 12, paths
assert all(path.startswith("/parent/") for path in paths), paths
# No other way to post: the definition, sendAsParent, the chat, the remembered student, the notes,
# the three Setup addresses and the PDF download; the other fetch only reads.
assert PAGE.count("postAsParent(") == 9 and PAGE.count("fetch(") == 2 and PAGE.count('"POST"') == 1
print("PASS the code goes only in X-Parent-Code, to /parent/ addresses, with no redirects")

fields = {"nickname", "grade", "limit", *(f"free-{day}" for day in router.DAYS)}
assert page.values == dict.fromkeys(fields), page.values  # nothing is filled in for the parent
assert fields | {"goal", "mistakes", "notes"} <= page.labels, page.labels
print("PASS every field of the form starts empty and has a label")

assert page.textareas and page.textareas <= page.labels, (page.textareas, page.labels)
log = page.chat_log or {}
assert log.get("role") == "log" and log.get("aria-live") == "polite" and log.get("aria-label"), log
print("PASS every textarea has a label and the chat messages are a labelled live region")

# The Village: worked out from saved jobs and score changes.
conn = db.connect()


def new_job(maker, checker=None, tried=()):
    return conn.execute("INSERT INTO jobs (maker, checker, tried_makers, status) VALUES (?, ?, ?,"
                        " 'failed')", (maker, checker, json.dumps(tried))).lastrowid


assert app.village(conn) == {}, "sample jobs must not fill the lots"
first = new_job("quicksheets", "answer-checker", ["quicksheets"])
assert app.village(conn)["quicksheets"] == {"home": True, "job": first}  # off-topic: no eviction
with db.transaction(conn):
    scores.wrong_key(conn, "quicksheets", "answer-checker", True, first)
assert app.village(conn) == {"quicksheets": {"home": False, "job": first},
                             "answer-checker": {"home": True, "job": first}}
conn.execute("UPDATE jobs SET maker = 'brightpage' WHERE id = ?", (first,))
assert {k: v["home"] for k, v in app.village(conn).items()} == {
    "quicksheets": False, "brightpage": True, "answer-checker": True}
again = new_job("quicksheets")
assert app.village(conn)["quicksheets"] == {"home": True, "job": again}
conn.close()
print("PASS the Village: empty at first, hired moves in, a wrong key evicts, a new hire moves back")

server.should_exit = True
shutil.rmtree(folder, ignore_errors=True)
print("PASS check_page")
