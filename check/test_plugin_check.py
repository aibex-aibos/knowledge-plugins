"""Tests für plugin_check.py. Aufruf: python3 -I check/test_plugin_check.py"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import plugin_check  # noqa: E402

VALID = {
    "id": "folder-list",
    "api": 1,
    "version": "0.1.0",
    "title": "Ordnerliste",
    "contributes": {
        "views": [{"id": "main", "title": "Ordnerliste", "entry": "index.html",
                   "targets": ["workspace", "project", "folder"]}],
        "commands": [{"id": "open", "title": "Ordnerliste", "opens": "main"}],
    },
    "permissions": ["fs.read", "viewer.open"],
}
APP_JS = (
    "const { entries } = await aibos.call('fs.list', { path: '' });\n"
    "aibos.call(\"viewer.open\", { path: entries[0].name });\n"
    "const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');\n"
)
INDEX = '<!doctype html>\n<script type="module" src="./app.js"></script>\n'


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def make(self, desc=None, files=None, raw=None):
        if raw is not None:
            (self.root / "plugin.json").write_text(raw, encoding="utf-8")
        elif desc is not None:
            (self.root / "plugin.json").write_text(json.dumps(desc), encoding="utf-8")
        for name, text in (files if files is not None else {"index.html": INDEX, "app.js": APP_JS}).items():
            p = self.root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        return plugin_check.check(self.root)

    def desc(self, **changes):
        d = json.loads(json.dumps(VALID))
        d.update(changes)
        return d


class Description(Case):
    def test_valid(self):
        self.assertEqual(self.make(VALID), [])

    def test_missing_file(self):
        self.assertEqual(self.make(files={}), ["plugin.json: fehlt"])

    def test_invalid_json(self):
        out = self.make(raw="{ id: 1 }")
        self.assertEqual(len(out), 1)
        self.assertTrue(out[0].startswith("plugin.json: kein gültiges JSON ("))

    def test_missing_title(self):
        d = self.desc()
        del d["title"]
        self.assertEqual(self.make(d), ["plugin.json: title: fehlt"])

    def test_wrong_api_and_version_and_id(self):
        out = self.make(self.desc(api=2, version="0.1", id="Folder_List"))
        self.assertIn("plugin.json: api: muss 1 sein", out)
        self.assertIn("plugin.json: version: keine Version der Form MAJOR.MINOR.PATCH", out)
        self.assertIn("plugin.json: id: nur Kleinbuchstaben, Ziffern und -, höchstens 64 Zeichen", out)

    def test_api_true_is_not_one(self):
        self.assertIn("plugin.json: api: muss 1 sein", self.make(self.desc(api=True)))

    def test_no_views(self):
        out = self.make(self.desc(contributes={"views": []}))
        self.assertIn("plugin.json: contributes.views: fehlt oder leer", out)

    def test_entry_missing_outside_absolute(self):
        for entry, reason in (("nix.html", "existiert nicht"),
                              ("../x.html", "führt aus dem Ordner hinaus"),
                              ("https://example.org/a.html", "ist keine relative Adresse"),
                              ("app.js", "ist keine HTML-Datei")):
            d = self.desc()
            d["contributes"]["views"][0]["entry"] = entry
            out = self.make(d)
            self.assertIn(f"views[0]: entry: {entry} {reason}", out, entry)

    def test_slot_and_targets(self):
        d = self.desc()
        d["contributes"]["views"][0]["slot"] = "bottom"
        d["contributes"]["views"][0]["targets"] = ["folder", "drive"]
        out = self.make(d)
        self.assertIn("views[0].slot: unbekannter Wert bottom", out)
        self.assertIn("views[0].targets: unbekannter Wert drive", out)

    def test_command_opens_unknown_view(self):
        d = self.desc()
        d["contributes"]["commands"] = [{"id": "open", "title": "X", "opens": "side"}, {"title": "Y", "opens": "main"}]
        out = self.make(d)
        self.assertIn("commands[0]: opens: side ist keine Ansicht des Plugins", out)
        self.assertIn("commands[1]: id: fehlt", out)

    def test_unknown_right(self):
        out = self.make(self.desc(permissions=["fs.read", "viewer.open", "fs.write"]))
        self.assertEqual(out, ["permissions: unbekanntes Recht fs.write"])

    def test_network_origin(self):
        out = self.make(self.desc(network=["https://example.org", "http://example.org", "https://example.org/path"]))
        self.assertIn("network: http://example.org ist kein Ursprung", out)
        self.assertIn("network: https://example.org/path ist kein Ursprung", out)
        self.assertNotIn("network: https://example.org ist kein Ursprung", out)


class Files(Case):
    def test_missing_right(self):
        out = self.make(self.desc(permissions=["viewer.open"]))
        self.assertEqual(out, ["app.js:1: fs.list braucht das Recht fs.read"])

    def test_thumbnail_needs_fs_read(self):
        files = {"index.html": INDEX,
                 "app.js": "const { url } = await aibos.call('fs.thumbnail', { path: 'a.png', size: 128 });\n"}
        self.assertEqual(self.make(self.desc(permissions=["viewer.open"]), files),
                         ["app.js:1: fs.thumbnail braucht das Recht fs.read"])
        self.assertEqual(self.make(VALID, files), [])

    def test_data_url_is_not_an_address(self):
        files = {"index.html": INDEX, "app.js": APP_JS + "img.src = 'data:image/png;base64,iVBORw0KGgo=';\n"}
        self.assertEqual(self.make(VALID, files), [])

    def test_absolute_address(self):
        files = {"index.html": INDEX + '<script src="https://cdn.example.com/lib.js"></script>\n', "app.js": APP_JS}
        out = self.make(VALID, files)
        self.assertEqual(out, ["index.html:3: Adresse https://cdn.example.com/lib.js ist nicht in network"])

    def test_address_allowed_by_network(self):
        files = {"index.html": INDEX, "app.js": APP_JS + "fetch('https://api.example.org/v1?q=1');\n"}
        self.assertEqual(self.make(self.desc(network=["https://api.example.org"]), files), [])

    def test_origin_prefix_is_not_enough(self):
        files = {"index.html": INDEX, "app.js": APP_JS + "fetch('https://api.example.org.evil.net/');\n"}
        out = self.make(self.desc(network=["https://api.example.org"]), files)
        self.assertEqual(out, ["app.js:4: Adresse https://api.example.org.evil.net/ ist nicht in network"])

    def test_hidden_files_skipped(self):
        files = {"index.html": INDEX, "app.js": APP_JS, ".cache/x.js": "fetch('https://x.org')\n"}
        self.assertEqual(self.make(VALID, files), [])

    def test_css_and_mjs_scanned(self):
        files = {"index.html": INDEX, "app.js": APP_JS,
                 "style.css": "@import url(https://fonts.example.com/a.css);\n",
                 "lib/m.mjs": "await aibos.call('storage.get', { key: 'a' });\n"}
        out = self.make(VALID, files)
        self.assertIn("style.css:1: Adresse https://fonts.example.com/a.css ist nicht in network", out)
        self.assertIn("lib/m.mjs:1: storage.get braucht das Recht storage", out)


class Cli(Case):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-I", str(HERE / "plugin_check.py"), *args],
                              capture_output=True, text=True)

    def test_exit_0(self):
        self.make(VALID)
        r = self.run_cli(str(self.root))
        self.assertEqual((r.returncode, r.stdout), (0, "plugin-check: ohne Meldung\n"))

    def test_exit_1(self):
        d = self.desc()
        del d["title"]
        self.make(d)
        r = self.run_cli(str(self.root))
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stdout, "plugin.json: title: fehlt\nplugin-check: 1 Meldungen\n")

    def test_exit_2(self):
        self.assertEqual(self.run_cli().returncode, 2)
        self.assertEqual(self.run_cli(str(self.root / "nix")).returncode, 2)

    def test_wrapper(self):
        self.make(VALID)
        r = subprocess.run(["bash", str(HERE.parent / "commands" / "plugin-check"), str(self.root)],
                           capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout), (0, "plugin-check: ohne Meldung\n"))


if __name__ == "__main__":
    unittest.main(verbosity=1)
