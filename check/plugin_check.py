"""plugin-check: prüft einen Plugin-Ordner gegen das AIBOS-Plugin-Interface (api: 1).

Aufruf: plugin_check.py <plugin-ordner>
Liest nur, schreibt nichts. Python 3.9 oder neuer, nur Standardbibliothek.
Exit: 0 ohne Meldung, 1 mit Meldungen, 2 bei falschem Aufruf.
"""

import json
import re
import sys
from pathlib import Path

API = 1
SLOTS = {"center", "side"}
TARGETS = {"workspace", "project", "folder", "file"}
RIGHT_OF = {
    "storage.get": "storage",
    "storage.set": "storage",
    "storage.remove": "storage",
    "fs.list": "fs.read",
    "fs.tree": "fs.read",
    "fs.readText": "fs.read",
    "fs.thumbnail": "fs.read",
    "viewer.open": "viewer.open",
    "chat.new": "chat.new",
    "chat.send": "chat.send",
}
RIGHTS = set(RIGHT_OF.values())
SCANNED = {".html", ".htm", ".js", ".mjs", ".css"}

ID_RE = re.compile(r"^[a-z0-9-]{1,64}$")
VIEW_ID_RE = re.compile(r"^[a-z0-9-]+$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
ORIGIN_RE = re.compile(r"^https://[A-Za-z0-9.-]+(:\d+)?$")
URL_RE = re.compile(r"""\b((?:https?|wss?|file)://[^\s"'`()<>]*)""")
CALL_RE = re.compile(r"""aibos\.call\(\s*['"`]([A-Za-z0-9_.]+)['"`]""")
# Namensräume von SVG, MathML und XLink sind Kennungen, keine Abrufe.
NAMESPACE_PREFIXES = ("http://www.w3.org/",)


def is_str(v):
    return isinstance(v, str) and v.strip() != ""


def check_entry(root, entry):
    """Grund, warum entry ungültig ist, oder None."""
    if not is_str(entry):
        return "entry: fehlt"
    if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", entry) or entry.startswith("/"):
        return f"entry: {entry} ist keine relative Adresse"
    target = (root / entry.split("#")[0].split("?")[0]).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        return f"entry: {entry} führt aus dem Ordner hinaus"
    if not target.is_file():
        return f"entry: {entry} existiert nicht"
    if target.suffix.lower() not in (".html", ".htm"):
        return f"entry: {entry} ist keine HTML-Datei"
    return None


def check_description(root, data, out):
    if not isinstance(data, dict):
        out.append("plugin.json: kein JSON-Objekt")
        return set(), []

    pid = data.get("id")
    if pid is None:
        out.append("plugin.json: id: fehlt")
    elif not (isinstance(pid, str) and ID_RE.match(pid)):
        out.append("plugin.json: id: nur Kleinbuchstaben, Ziffern und -, höchstens 64 Zeichen")

    api = data.get("api")
    if api is None:
        out.append("plugin.json: api: fehlt")
    elif isinstance(api, bool) or api != API:
        out.append(f"plugin.json: api: muss {API} sein")

    ver = data.get("version")
    if ver is None:
        out.append("plugin.json: version: fehlt")
    elif not (isinstance(ver, str) and SEMVER_RE.match(ver)):
        out.append("plugin.json: version: keine Version der Form MAJOR.MINOR.PATCH")

    if not is_str(data.get("title")):
        out.append("plugin.json: title: fehlt")

    contributes = data.get("contributes")
    views = contributes.get("views") if isinstance(contributes, dict) else None
    view_ids = set()
    if not isinstance(views, list) or not views:
        out.append("plugin.json: contributes.views: fehlt oder leer")
        views = []
    for n, view in enumerate(views):
        if not isinstance(view, dict):
            out.append(f"views[{n}]: kein Objekt")
            continue
        vid = view.get("id")
        if vid is None:
            out.append(f"views[{n}]: id: fehlt")
        elif not (isinstance(vid, str) and VIEW_ID_RE.match(vid)):
            out.append(f"views[{n}]: id: nur Kleinbuchstaben, Ziffern und -")
        elif vid in view_ids:
            out.append(f"views[{n}]: id: {vid} doppelt")
        else:
            view_ids.add(vid)
        if not is_str(view.get("title")):
            out.append(f"views[{n}]: title: fehlt")
        reason = check_entry(root, view.get("entry"))
        if reason:
            out.append(f"views[{n}]: {reason}")
        if "slot" in view and view["slot"] not in SLOTS:
            out.append(f"views[{n}].slot: unbekannter Wert {view['slot']}")
        if "targets" in view:
            targets = view["targets"]
            if not isinstance(targets, list):
                out.append(f"views[{n}].targets: unbekannter Wert {targets}")
            else:
                for t in targets:
                    if t not in TARGETS:
                        out.append(f"views[{n}].targets: unbekannter Wert {t}")

    commands = contributes.get("commands", []) if isinstance(contributes, dict) else []
    if not isinstance(commands, list):
        out.append("plugin.json: contributes.commands: keine Liste")
        commands = []
    command_ids = set()
    for n, cmd in enumerate(commands):
        if not isinstance(cmd, dict):
            out.append(f"commands[{n}]: kein Objekt")
            continue
        cid = cmd.get("id")
        if not is_str(cid):
            out.append(f"commands[{n}]: id: fehlt")
        elif cid in command_ids:
            out.append(f"commands[{n}]: id: {cid} doppelt")
        else:
            command_ids.add(cid)
        if not is_str(cmd.get("title")):
            out.append(f"commands[{n}]: title: fehlt")
        opens = cmd.get("opens")
        if not is_str(opens):
            out.append(f"commands[{n}]: opens: fehlt")
        elif opens not in view_ids:
            out.append(f"commands[{n}]: opens: {opens} ist keine Ansicht des Plugins")

    perms = data.get("permissions", [])
    granted = set()
    if not isinstance(perms, list):
        out.append("plugin.json: permissions: keine Liste")
    else:
        for p in perms:
            if p in RIGHTS:
                granted.add(p)
            else:
                out.append(f"permissions: unbekanntes Recht {p}")

    network = data.get("network", [])
    origins = []
    if not isinstance(network, list):
        out.append("plugin.json: network: keine Liste")
    else:
        for o in network:
            if isinstance(o, str) and ORIGIN_RE.match(o):
                origins.append(o.lower())
            else:
                out.append(f"network: {o} ist kein Ursprung")
    return granted, origins


def allowed_url(url, origins):
    if url.startswith(NAMESPACE_PREFIXES):
        return True
    low = url.lower()
    for o in origins:
        if low == o or low.startswith(o + "/") or low.startswith(o + "?") or low.startswith(o + "#"):
            return True
    return False


def check_files(root, granted, origins, out):
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if any(part.startswith(".") for part in rel.parts):
            continue
        if not path.is_file() or path.suffix.lower() not in SCANNED:
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError) as exc:
            out.append(f"{rel.as_posix()}: nicht lesbar ({exc.__class__.__name__})")
            continue
        for no, line in enumerate(lines, 1):
            for url in URL_RE.findall(line):
                if not allowed_url(url, origins):
                    out.append(f"{rel.as_posix()}:{no}: Adresse {url} ist nicht in network")
            for method in CALL_RE.findall(line):
                right = RIGHT_OF.get(method)
                if right and right not in granted:
                    out.append(f"{rel.as_posix()}:{no}: {method} braucht das Recht {right}")


def check(folder):
    """Liste der Meldungen für einen Plugin-Ordner."""
    root = Path(folder).resolve()
    out = []
    desc = root / "plugin.json"
    if not desc.is_file():
        return ["plugin.json: fehlt"]
    try:
        data = json.loads(desc.read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        return [f"plugin.json: kein gültiges JSON ({exc})"]
    granted, origins = check_description(root, data, out)
    check_files(root, granted, origins, out)
    return out


def main(argv):
    if len(argv) != 1 or argv[0] in ("-h", "--help"):
        print("plugin-check: Aufruf: plugin-check <plugin-ordner>", file=sys.stderr)
        return 2
    folder = Path(argv[0])
    if not folder.is_dir():
        print(f"plugin-check: {argv[0]} ist kein Ordner", file=sys.stderr)
        return 2
    messages = check(folder)
    for m in messages:
        print(m)
    if messages:
        print(f"plugin-check: {len(messages)} Meldungen")
        return 1
    print("plugin-check: ohne Meldung")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
