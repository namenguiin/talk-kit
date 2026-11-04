"""Speaker-notes edit server, for rehearsal on this laptop. The talk itself does not need it.

Serves the single-file deck from dist/ over http, so its speaker window (P) can edit notes.md (E):
  GET /                  redirect to the deck file
  GET /<deck file>       dist/<deck file>, never cached
  GET /api/notes         {"notes": {sceneId: template}, "values": {name: [text, what it is]}}
  PUT /api/notes/<id>    body {"text": template}: checks it, rewrites that section of notes.md, rebuilds the deck
                         (python3 build/deck.py) and answers {"notes": the rendered note of the new build}.
                         A failed build puts notes.md back and rebuilds from it.
Listens on 127.0.0.1 only and answers only requests addressed to 127.0.0.1 or localhost. edit.command starts it.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, unquote, urlsplit

import speaker_notes

HERE = os.path.dirname(os.path.abspath(__file__))
DECK = os.path.dirname(HERE)
DIST = os.path.join(DECK, "dist")
DECK_PY = os.path.join(HERE, "deck.py")
PORTS = range(3140, 3160)
ISLAND = re.compile(r'<script type="application/hyperframes-slideshow\+json">(.*?)</script>', re.S)
LOCK = threading.Lock()  # one save at a time: write notes.md, build, read the result


def run_deck(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, DECK_PY, *args], cwd=DECK, capture_output=True, text=True, timeout=300)


def tail(r: subprocess.CompletedProcess, n: int = 12) -> str:
    return "\n".join((r.stdout + r.stderr).strip().splitlines()[-n:])


def note_values() -> dict:
    r = run_deck("--note-values")
    if r.returncode:
        raise RuntimeError("deck.py --note-values failed:\n" + tail(r))
    return json.loads(r.stdout)


def deck_file() -> str:
    names = sorted(f for f in os.listdir(DIST) if f.endswith(".html")) if os.path.isdir(DIST) else []
    if len(names) != 1:
        raise RuntimeError(f"dist/ should hold exactly one .html file, found {names}")
    return names[0]


def built_note(sid: str) -> str:
    with open(os.path.join(DIST, deck_file()), encoding="utf-8") as f:
        island = json.loads(ISLAND.search(f.read()).group(1))
    return next(s["notes"] for s in island["slides"] if s["sceneId"] == sid)


def write_notes(text: str) -> None:
    tmp = speaker_notes.PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, speaker_notes.PATH)


def save(sid: str, text: str) -> tuple[int, dict]:
    with LOCK:
        old = speaker_notes.read()
        tmpl = speaker_notes.parse(old)
        if sid not in tmpl:
            return HTTPStatus.NOT_FOUND, {"error": f"notes.md has no section '{sid}'"}
        text = text.replace("\r\n", "\n").strip()
        bad = speaker_notes.problems(text, note_values())
        if bad:
            return HTTPStatus.BAD_REQUEST, {"error": "; ".join(bad)}
        if text != tmpl[sid]:
            write_notes(speaker_notes.replace(old, sid, text))
            r = run_deck()
            if r.returncode:
                write_notes(old)
                run_deck()
                return HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "build failed, notes.md is back as it was:\n" + tail(r)}
            print(f"saved the notes of '{sid}' and rebuilt the deck", flush=True)
        return HTTPStatus.OK, {"notes": built_note(sid)}


class Handler(BaseHTTPRequestHandler):
    server_version = "deck-notes/1"

    def log_message(self, fmt, *args):  # saves are printed by save(); requests stay quiet
        pass

    def _send(self, code, data: bytes, ctype: str, headers=()):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        for k, v in headers:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _json(self, code, obj):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _local(self) -> bool:
        """Only pages served from this server may talk to it; a foreign site that resolves to 127.0.0.1 may not."""
        port = self.server.server_address[1]
        if self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}"):
            return True
        self._json(HTTPStatus.FORBIDDEN, {"error": "wrong host"})
        return False

    def do_GET(self):
        if not self._local():
            return
        path = unquote(urlsplit(self.path).path)
        try:
            name = deck_file()
            if path == "/":
                return self._send(HTTPStatus.FOUND, b"", "text/plain", [("Location", "/" + quote(name))])
            if path == "/" + name:
                with open(os.path.join(DIST, name), "rb") as f:
                    return self._send(HTTPStatus.OK, f.read(), "text/html; charset=utf-8")
            if path == "/api/notes":
                with LOCK:
                    tmpl = speaker_notes.parse(speaker_notes.read())
                return self._json(HTTPStatus.OK, {"notes": tmpl, "values": note_values()})
            self._send(HTTPStatus.NOT_FOUND, b"not found", "text/plain; charset=utf-8")
        except Exception as e:  # report to the page instead of dropping the connection
            self._json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(e)})

    def do_PUT(self):
        if not self._local():
            return
        m = re.fullmatch(r"/api/notes/([^/]+)", unquote(urlsplit(self.path).path))
        if not m:
            return self._send(HTTPStatus.NOT_FOUND, b"not found", "text/plain; charset=utf-8")
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8"))
            if not isinstance(body.get("text"), str):
                raise ValueError('expected {"text": "..."}')
        except Exception as e:
            return self._json(HTTPStatus.BAD_REQUEST, {"error": f"bad request: {e}"})
        try:
            self._json(*save(m.group(1), body["text"]))
        except Exception as e:
            self._json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(e)})


def main():
    r = run_deck()
    if r.returncode:
        sys.exit("the deck does not build:\n" + tail(r))
    deck_file()
    for port in PORTS:
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            continue
    else:
        sys.exit(f"no free port in {PORTS.start}-{PORTS.stop - 1}")
    print(f"http://127.0.0.1:{port}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
