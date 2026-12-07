#!/usr/bin/env python3
"""Loopback-only, read-only web server of one project's office.

`office_server.py <project>` serves the page and `/state`, and exits when nobody needs it: no page and no
event for 30 minutes, every known session ended and no page, or a newer server took over. It then deletes
the project's office folder. Standard library only.
"""
import json
import os
import secrets
import shutil
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import office_state
import office_store

IDLE_SECONDS = 30 * 60
ENDED_GRACE_SECONDS = 60
WATCH_SECONDS = 5
WEB = Path(__file__).resolve().parent.parent / "web"
TYPES = {".html": "text/html", ".css": "text/css", ".mjs": "text/javascript"}
CSP = "default-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'"


class OfficeServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, project):
        super().__init__(("127.0.0.1", 0), Handler)
        self.project = Path(project)
        self.folder = office_store.office_dir(project)
        self.token = secrets.token_urlsafe(24)
        self.office = office_state.Office(office_state.staff_names())
        self.tail = office_store.EventTail(self.folder)
        self.lock = threading.Lock()
        self.last_view = self.last_event = time.time()

    @property
    def hosts(self):
        return {f"127.0.0.1:{self.server_address[1]}", f"localhost:{self.server_address[1]}"}

    def refresh(self):
        with self.lock:
            events = self.tail.read()
            for event in events:
                self.office.apply(event)
            if events:
                self.last_event = time.time()

    def state(self):
        self.last_view = time.time()
        self.refresh()
        with self.lock:
            return {"project": self.project.name, **self.office.snapshot(time.time())}

    def expired(self, now):
        if self.office.all_sessions_ended() and now - self.last_view > ENDED_GRACE_SECONDS:
            return True
        return now - max(self.last_view, self.last_event) > IDLE_SECONDS

    def owns_record(self):
        record = office_store.read_server(self.folder)
        return bool(record) and record.get("token") == self.token

    def cleanup(self):
        if self.owns_record():
            shutil.rmtree(self.folder, ignore_errors=True)

    def tick(self, now):
        """One watch cycle: the heartbeat that keeps hooks recording. False when it is time to stop."""
        if not self.owns_record():
            return False
        os.utime(self.folder / office_store.SERVER_FILE)
        self.refresh()
        return not self.expired(now)

    def watch(self):
        while self.tick(time.time()):
            time.sleep(WATCH_SECONDS)
        self.shutdown()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        url = urlsplit(self.path)
        if self.headers.get("Host") not in self.server.hosts:
            return self.send_error(403)
        if url.path.startswith("/static/"):
            return self.send_asset(url.path.removeprefix("/static/"))
        if url.path not in ("/", "/state"):
            return self.send_error(404)
        token = parse_qs(url.query).get("token", [""])[0]
        if not secrets.compare_digest(token.encode(), self.server.token.encode()):
            return self.send_error(403)
        if url.path == "/":
            return self.send_asset("index.html")
        return self.send_body(json.dumps(self.server.state()).encode(), "application/json")

    def send_asset(self, name):
        path = WEB / name
        if Path(name).name != name or path.suffix not in TYPES or not path.is_file():
            return self.send_error(404)
        return self.send_body(path.read_bytes(), TYPES[path.suffix])

    def send_body(self, body, content_type):
        self.send_response(200)
        for header, value in (("Content-Type", f"{content_type}; charset=utf-8"), ("Content-Length", len(body)),
                              ("Cache-Control", "no-store"), ("Content-Security-Policy", CSP),
                              ("Referrer-Policy", "no-referrer"), ("X-Content-Type-Options", "nosniff")):
            self.send_header(header, str(value))
        self.end_headers()
        self.wfile.write(body)


def create(project):
    """A bound server with a fresh event log, published so that hooks and the launcher can find it."""
    server = OfficeServer(project)
    server.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    (server.folder / office_store.EVENTS_FILE).unlink(missing_ok=True)
    office_store.write_server(server.folder, {"port": server.server_address[1], "token": server.token,
                                              "pid": os.getpid(), "project": str(server.project)})
    return server


def main(argv):
    server = create(argv[1])
    threading.Thread(target=server.watch, daemon=True).start()
    try:
        server.serve_forever()
    finally:
        server.cleanup()
        server.server_close()


if __name__ == "__main__":
    main(sys.argv)
