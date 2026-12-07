"""Local server for task views: static files plus the answer channel back to the waiting session.

  view_server.py <port> <root> <answers-dir>

GET serves files under <root> with caching off, so a re-rendered view shows on reload; GET /__ping
answers "task-view". POST /__answer with JSON {"page": "<url path>", "reply": "<text>"} queues the reply
as <answers-dir>/<key>.<ns>, where <key> is the first 12 hex digits of the SHA-1 of the page's absolute
path; `serve.py wait <page>` takes it from there. Only a POST whose Origin is this server is accepted, so
no other site can answer for the user. Started and reused by serve.py, bound to 127.0.0.1.
"""
import hashlib
import json
import os
import sys
import time
import urllib.parse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

MAX_BODY = 16384


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, root, answers, **kwargs):
        self.root, self.answers = root, answers
        super().__init__(*args, directory=root, **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):
        pass

    def do_GET(self):
        if self.path == "/__ping":
            return self.reply(200, "task-view")
        return super().do_GET()

    def do_POST(self):
        if self.path != "/__answer":
            return self.reply(404, "not found")
        own = f"http://127.0.0.1:{self.server.server_address[1]}"
        if self.headers.get("Origin") != own:
            return self.reply(403, "answers come only from pages this server serves")
        size = int(self.headers.get("Content-Length") or 0)
        if not 0 < size <= MAX_BODY:
            return self.reply(413, "empty or too large")
        try:
            data = json.loads(self.rfile.read(size))
            page, text = str(data["page"]), str(data["reply"]).strip()
        except (ValueError, KeyError, TypeError):
            return self.reply(400, "expected JSON with page and reply")
        path = os.path.realpath(os.path.join(self.root, urllib.parse.unquote(page).lstrip("/")))
        if not (path.startswith(self.root + os.sep) and os.path.isfile(path)) or not text:
            return self.reply(400, "no such page, or an empty reply")
        os.makedirs(self.answers, exist_ok=True)
        key = hashlib.sha1(path.encode()).hexdigest()[:12]
        dst = os.path.join(self.answers, f"{key}.{time.time_ns()}")
        with open(dst + ".tmp", "w", encoding="utf-8") as f:
            f.write(text + "\n")
        os.replace(dst + ".tmp", dst)
        return self.reply(200, "sent")

    def reply(self, code, text):
        body = text.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main(argv):
    if len(argv) != 4:
        sys.exit(__doc__)
    port, root, answers = int(argv[1]), os.path.realpath(argv[2]), os.path.realpath(argv[3])
    handler = partial(Handler, root=root, answers=answers)
    ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever()


if __name__ == "__main__":
    main(sys.argv)
