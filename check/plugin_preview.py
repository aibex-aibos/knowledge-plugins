"""plugin-preview: zeigt ein Plugin im Browser mit der Attrappe der Host-API.

Aufruf: plugin_preview.py <plugin-ordner> [--target <ordner>] [--port <n>] [--open]

Startet einen Webserver nur auf 127.0.0.1. Er liefert die Dateien des Plugins,
fügt in jede HTML-Datei die Attrappe `aibos-mock.js` ein und beantwortet deren
Anfragen unter /__aibos/ mit echten Daten des Ziels (Standard: das aktuelle
Verzeichnis), nur lesend, ohne Punktdateien und ohne @Secret/.
Python 3.9 oder neuer, nur Standardbibliothek. Exit 2 bei falschem Aufruf.
"""

import argparse
import json
import mimetypes
import os
import re
import sys
import urllib.parse
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOCK = HERE.parent / "mock" / "aibos-mock.js"
MAX_TEXT = 1048576
MAX_TREE = 50000
TYPES = {
    ".html": "text/html; charset=utf-8", ".htm": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8", ".json": "application/json; charset=utf-8",
    ".wasm": "application/wasm", ".svg": "image/svg+xml", ".png": "image/png",
    ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp",
    ".mp4": "video/mp4", ".m4v": "video/mp4", ".mov": "video/quicktime",
}
MEDIA = re.compile(r"\.(png|jpe?g|gif|webp|mp4|m4v|mov)$", re.I)
CAPABILITIES = ["fs", "fs.thumbnail", "fs.thumbnail.video", "viewer", "chat"]
INJECT = b'<script src="/__aibos/aibos-mock.js"></script>\n'


class ApiError(Exception):
    def __init__(self, code, message, status=HTTPStatus.BAD_REQUEST):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def hidden(name):
    return name.startswith(".") or name == "@Secret"


def kind_of(path):
    if (path / ".aibos" / "workspace.yaml").is_file():
        return "workspace"
    if (path / "@").is_dir():
        return "project"
    return "folder" if path.is_dir() else "file"


def resolve(target, rel):
    """Pfad im Ziel; Fehler bei Ausbruch, Punktdateien und @Secret/."""
    parts = [p for p in (rel or "").split("/") if p not in ("", ".")]
    stack = []
    for p in parts:
        if p == "..":
            if not stack:
                raise ApiError("outside-target", rel)
            stack.pop()
            continue
        if hidden(p):
            raise ApiError("not-found", rel, HTTPStatus.NOT_FOUND)
        stack.append(p)
    path = target.joinpath(*stack)
    try:
        real = path.resolve()
        real.relative_to(target)
    except (ValueError, OSError):
        raise ApiError("outside-target", rel)
    if not path.exists():
        raise ApiError("not-found", rel, HTTPStatus.NOT_FOUND)
    return path


def entry(path):
    st = path.stat()
    is_dir = path.is_dir()
    return {"name": path.name, "kind": "folder" if is_dir else "file",
            "size": folder_size(path) if is_dir else st.st_size, "modified": int(st.st_mtime),
            "project": is_dir and (path / "@").is_dir(), "drawer": path.name.startswith("@")}


def folder_size(path, budget=None):
    budget = budget if budget is not None else [MAX_TREE]
    total = 0
    try:
        children = list(path.iterdir())
    except OSError:
        return 0
    for c in children:
        if hidden(c.name) or c.is_symlink():
            continue
        budget[0] -= 1
        if budget[0] < 0:
            break
        total += folder_size(c, budget) if c.is_dir() else c.stat().st_size
    return total


def list_dir(target, rel):
    path = resolve(target, rel)
    if not path.is_dir():
        raise ApiError("invalid-params", "kein Ordner")
    kids = sorted((c for c in path.iterdir() if not hidden(c.name) and not c.is_symlink()), key=lambda c: c.name)
    return {"entries": [entry(c) for c in kids]}


def tree(target, rel, depth):
    if not 0 <= depth <= 8:
        raise ApiError("invalid-params", "depth 0 bis 8")
    budget = [MAX_TREE]

    def walk(path, d):
        if path.is_file():
            return {"name": path.name, "kind": "file", "size": path.stat().st_size}
        node = {"name": path.name, "kind": "folder", "children": [], "truncated": False}
        try:
            kids = sorted((c for c in path.iterdir() if not hidden(c.name) and not c.is_symlink()), key=lambda c: c.name)
        except OSError:
            kids = []
        if d <= 0:
            node["truncated"] = bool(kids)
            node["size"] = folder_size(path)
            return node
        for c in kids:
            budget[0] -= 1
            if budget[0] < 0:
                node["truncated"] = True
                break
            node["children"].append(walk(c, d - 1))
        node["size"] = sum(c["size"] for c in node["children"])
        return node

    return walk(resolve(target, rel), depth)


def read_text(target, rel, max_bytes):
    if not 1 <= max_bytes <= MAX_TEXT:
        raise ApiError("invalid-params", "maxBytes 1 bis 1 MiB")
    path = resolve(target, rel)
    if not path.is_file():
        raise ApiError("unsupported", "keine Datei")
    with open(path, "rb") as f:
        data = f.read(max_bytes + 1)
    head = data[:max_bytes]
    for cut in range(4):  # ein am Ende zerschnittenes UTF-8-Zeichen weglassen
        try:
            text = head[:len(head) - cut].decode("utf-8")
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ApiError("unsupported", "keine Textdatei")
    if "\x00" in text:
        raise ApiError("unsupported", "keine Textdatei")
    return {"text": text, "truncated": len(data) > max_bytes}


def inject(html):
    """Die Attrappe vor das erste Skript setzen: nach <head …> oder ganz an den Anfang."""
    m = re.search(rb"<head[^>]*>", html, re.I)
    if m:
        return html[:m.end()] + b"\n" + INJECT + html[m.end():]
    m = re.search(rb"<!doctype[^>]*>", html, re.I)
    if m:
        return html[:m.end()] + b"\n" + INJECT + html[m.end():]
    return INJECT + html


def make_handler(plugin, target):
    class Handler(BaseHTTPRequestHandler):
        server_version = "aibos-plugin-preview"

        def log_message(self, fmt, *args):
            sys.stderr.write("[plugin-preview] " + fmt % args + "\n")

        def send(self, status, body, ctype, extra=None):
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def json(self, obj, status=HTTPStatus.OK):
            self.send(status, json.dumps(obj, ensure_ascii=False).encode("utf-8"), TYPES[".json"])

        def do_HEAD(self):
            self.do_GET()

        def do_GET(self):
            url = urllib.parse.urlsplit(self.path)
            q = {k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()}
            try:
                if url.path.startswith("/__aibos/"):
                    return self.api(url.path[len("/__aibos/"):], q)
                return self.plugin_file(urllib.parse.unquote(url.path))
            except ApiError as e:
                return self.json({"code": e.code, "message": e.message}, e.status)
            except Exception as e:  # noqa: BLE001
                return self.json({"code": "internal", "message": str(e)}, HTTPStatus.INTERNAL_SERVER_ERROR)

        def api(self, name, q):
            if name == "aibos-mock.js":
                return self.send(HTTPStatus.OK, MOCK.read_bytes(), TYPES[".js"])
            if name == "context":
                return self.json({"target": {"kind": kind_of(target), "name": target.name, "path": str(target)},
                                  "capabilities": CAPABILITIES})
            if name == "list":
                return self.json(list_dir(target, q.get("path", "")))
            if name == "tree":
                return self.json(tree(target, q.get("path", ""), int(q.get("depth", "3"))))
            if name == "text":
                return self.json(read_text(target, q.get("path", ""), int(q.get("max", str(MAX_TEXT)))))
            if name == "raw":
                return self.raw(resolve(target, q.get("path", "")))
            raise ApiError("method-not-found", name, HTTPStatus.NOT_FOUND)

        def raw(self, path):
            if not path.is_file() or not MEDIA.search(path.name):
                raise ApiError("unsupported", "kein Bild und kein Video")
            size = path.stat().st_size
            ctype = TYPES.get(path.suffix.lower(), "application/octet-stream")
            rng = re.match(r"bytes=(\d*)-(\d*)$", self.headers.get("Range", ""))
            start, end = 0, size - 1
            if rng and (rng.group(1) or rng.group(2)):
                if rng.group(1):
                    start = int(rng.group(1))
                    end = int(rng.group(2)) if rng.group(2) else size - 1
                else:
                    start = max(0, size - int(rng.group(2)))
                end = min(end, size - 1)
            with open(path, "rb") as f:
                f.seek(start)
                body = f.read(end - start + 1)
            if rng:
                return self.send(HTTPStatus.PARTIAL_CONTENT, body, ctype,
                                 {"Content-Range": f"bytes {start}-{end}/{size}", "Accept-Ranges": "bytes"})
            return self.send(HTTPStatus.OK, body, ctype, {"Accept-Ranges": "bytes"})

        def plugin_file(self, rel):
            path = (plugin / rel.lstrip("/")).resolve()
            try:
                path.relative_to(plugin)
            except ValueError:
                return self.send(HTTPStatus.FORBIDDEN, b"outside plugin", "text/plain")
            if path.is_dir():
                path = path / "index.html"
            if not path.is_file():
                return self.send(HTTPStatus.NOT_FOUND, b"not found", "text/plain")
            body = path.read_bytes()
            suffix = path.suffix.lower()
            if suffix in (".html", ".htm"):
                body = inject(body)
            ctype = TYPES.get(suffix) or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            return self.send(HTTPStatus.OK, body, ctype)

    return Handler


def main(argv):
    ap = argparse.ArgumentParser(prog="plugin-preview", add_help=True)
    ap.add_argument("plugin")
    ap.add_argument("--target", default=".")
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--open", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 2
    plugin, target = Path(a.plugin).resolve(), Path(a.target).resolve()
    if not (plugin / "plugin.json").is_file():
        print(f"plugin-preview: {a.plugin}: plugin.json fehlt", file=sys.stderr)
        return 2
    if not target.is_dir():
        print(f"plugin-preview: {a.target} ist kein Ordner", file=sys.stderr)
        return 2
    try:
        desc = json.loads((plugin / "plugin.json").read_text(encoding="utf-8"))
        entry_file = desc["contributes"]["views"][0]["entry"]
    except (ValueError, KeyError, IndexError, TypeError):
        entry_file = "index.html"
    server = ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(plugin, target))
    url = f"http://127.0.0.1:{server.server_address[1]}/{entry_file}"
    print(f"plugin-preview: {url}", flush=True)
    print(f"plugin-preview: Ziel {target} ({kind_of(target)}); beenden mit Ctrl-C", flush=True)
    if a.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
