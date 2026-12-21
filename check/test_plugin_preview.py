"""Tests für plugin_preview.py und aibos-mock.js. Aufruf: python3 -I check/test_plugin_preview.py"""

import json
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import plugin_preview as pp  # noqa: E402

PLUGIN_JSON = {"id": "probe", "api": 1, "version": "0.1.0", "title": "Probe",
               "contributes": {"views": [{"id": "main", "title": "Probe", "entry": "index.html"}]},
               "permissions": ["fs.read"]}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.target = (root / "ziel").resolve()
        (self.target / "@").mkdir(parents=True)
        (self.target / "@Memo").mkdir()
        (self.target / "@Memo" / "01 A.md").write_text("Hallo\n", encoding="utf-8")
        (self.target / "@Secret").mkdir()
        (self.target / "@Secret" / "key.txt").write_text("geheim", encoding="utf-8")
        (self.target / ".git").mkdir()
        (self.target / "bild.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 100)
        (self.target / "daten.bin").write_bytes(b"\x00\x01\x02")
        self.plugin = (root / "plugin").resolve()
        self.plugin.mkdir()
        (self.plugin / "plugin.json").write_text(json.dumps(PLUGIN_JSON), encoding="utf-8")
        (self.plugin / "index.html").write_text('<!doctype html>\n<html><head><meta charset="utf-8"></head>'
                                                '<body><script type="module" src="./app.js"></script></body></html>',
                                                encoding="utf-8")
        (self.plugin / "app.js").write_text("console.log(1)\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()


class Functions(Base):
    def test_resolve_blocks_outside_hidden_secret(self):
        for rel, code in (("..", "outside-target"), ("@Memo/../..", "outside-target"),
                          (".git", "not-found"), ("@Secret/key.txt", "not-found"), ("nix", "not-found")):
            with self.assertRaises(pp.ApiError) as cm:
                pp.resolve(self.target, rel)
            self.assertEqual(cm.exception.code, code, rel)

    def test_list_hides_dot_and_secret(self):
        names = [e["name"] for e in pp.list_dir(self.target, "")["entries"]]
        self.assertEqual(names, ["@", "@Memo", "bild.png", "daten.bin"])
        memo = [e for e in pp.list_dir(self.target, "")["entries"] if e["name"] == "@Memo"][0]
        self.assertTrue(memo["drawer"])
        self.assertEqual(memo["size"], 6)

    def test_tree_depth_and_sizes(self):
        t = pp.tree(self.target, "", 1)
        self.assertEqual(t["kind"], "folder")
        memo = [c for c in t["children"] if c["name"] == "@Memo"][0]
        self.assertEqual((memo["children"], memo["truncated"], memo["size"]), ([], True, 6))
        with self.assertRaises(pp.ApiError):
            pp.tree(self.target, "", 9)

    def test_read_text(self):
        self.assertEqual(pp.read_text(self.target, "@Memo/01 A.md", 3), {"text": "Hal", "truncated": True})
        with self.assertRaises(pp.ApiError) as cm:
            pp.read_text(self.target, "daten.bin", 100)
        self.assertEqual(cm.exception.code, "unsupported")

    def test_read_text_cut_inside_umlaut(self):
        (self.target / "u.md").write_text("aä", encoding="utf-8")  # a + 2 Bytes
        self.assertEqual(pp.read_text(self.target, "u.md", 2), {"text": "a", "truncated": True})

    def test_inject(self):
        self.assertIn(b'<head><script src="/__aibos/aibos-mock.js">', pp.inject(b"<head>x").replace(b"\n", b""))
        self.assertTrue(pp.inject(b"<p>x").startswith(pp.INJECT))

    def test_kind(self):
        self.assertEqual(pp.kind_of(self.target), "project")


class Server(Base):
    def setUp(self):
        super().setUp()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), pp.make_handler(self.plugin, self.target))
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        super().tearDown()

    def get(self, path, headers=None):
        req = urllib.request.Request(self.base + path, headers=headers or {})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, r.headers, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read()

    def test_html_gets_mock_before_scripts(self):
        status, headers, body = self.get("/index.html")
        self.assertEqual(status, 200)
        self.assertLess(body.index(b"/__aibos/aibos-mock.js"), body.index(b"./app.js"))

    def test_js_type(self):
        _, headers, _ = self.get("/app.js")
        self.assertTrue(headers["Content-Type"].startswith("text/javascript"))

    def test_plugin_traversal_blocked(self):
        status, _, _ = self.get("/../ziel/bild.png")
        self.assertIn(status, (403, 404))

    def test_api(self):
        status, _, body = self.get("/__aibos/context")
        ctx = json.loads(body)
        self.assertEqual((status, ctx["target"]["kind"]), (200, "project"))
        self.assertIn("fs.thumbnail.video", ctx["capabilities"])
        status, _, body = self.get("/__aibos/text?path=%40Memo%2F01%20A.md")
        self.assertEqual(json.loads(body)["text"], "Hallo\n")
        status, _, body = self.get("/__aibos/list?path=..")
        self.assertEqual((status, json.loads(body)["code"]), (400, "outside-target"))
        status, _, body = self.get("/__aibos/raw?path=%40Secret%2Fkey.txt")
        self.assertEqual(json.loads(body)["code"], "not-found")

    def test_raw_range(self):
        status, headers, body = self.get("/__aibos/raw?path=bild.png", {"Range": "bytes=0-7"})
        self.assertEqual((status, body), (206, b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(headers["Content-Range"], "bytes 0-7/108")
        status, _, body = self.get("/__aibos/raw?path=daten.bin")
        self.assertEqual(json.loads(body)["code"], "unsupported")


NODE_TEST = r"""
const store = {};
global.window = {}; global.location = { hash: '#x' }; global.navigator = { platform: 'MacIntel', language: 'de' };
global.matchMedia = () => ({ matches: false });
global.localStorage = { getItem: k => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = v; }, removeItem: k => { delete store[k]; } };
global.document = { documentElement: { style: { setProperty() {} } } };
global.fetch = url => Promise.resolve(url === './plugin.json'
  ? { ok: true, json: () => Promise.resolve({ id: 'probe', permissions: ['fs.read', 'storage'] }) }
  : { ok: false, json: () => Promise.resolve({}) });
require(process.argv[2]);
const a = window.aibos;
(async () => {
  const out = {};
  out.info = (await a.ready).name;
  out.list = (await a.call('fs.list', { path: '' })).entries.map(e => e.name);
  out.tree = (await a.call('fs.tree', { path: '', depth: 1 })).children.length;
  out.text = (await a.call('fs.readText', { path: '@Memo/01 Einstieg.md' })).text.slice(0, 9);
  await a.call('storage.set', { key: 'k', value: { n: 1 } });
  out.storage = (await a.call('storage.get', { key: 'k' })).value.n;
  for (const [m, p] of [['viewer.open', { path: 'README.md' }], ['fs.list', { path: '..' }],
                        ['fs.tree', { depth: 9 }], ['nope.x', {}], ['fs.readText', { path: '.git' }]]) {
    try { await a.call(m, p); out[m + JSON.stringify(p)] = 'ok'; } catch (e) { out[m + JSON.stringify(p)] = e.code; }
  }
  let got = null; const off = a.on('view.target', t => { got = t.name; }); a.mock.setTarget({ kind: 'folder', name: 'Neu', path: '/x' }); off();
  out.event = got;
  console.log(JSON.stringify(out));
})();
"""


@unittest.skipUnless(shutil.which("node"), "node fehlt")
class Mock(unittest.TestCase):
    def test_mock_in_node(self):
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
            f.write(NODE_TEST)
        try:
            r = subprocess.run(["node", f.name, str(HERE.parent / "mock" / "aibos-mock.js")],
                               capture_output=True, text=True, timeout=30)
        finally:
            Path(f.name).unlink()
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(out["info"], "aibos-mock")
        self.assertEqual(out["list"], ["@Memo", "@Image", "README.md"])
        self.assertEqual(out["tree"], 3)
        self.assertEqual(out["text"], "# Einstie")
        self.assertEqual(out["storage"], 1)
        self.assertEqual(out['viewer.open{"path":"README.md"}'], "permission-denied")
        self.assertEqual(out['fs.list{"path":".."}'], "outside-target")
        self.assertEqual(out['fs.tree{"depth":9}'], "invalid-params")
        self.assertEqual(out["nope.x{}"], "method-not-found")
        self.assertEqual(out['fs.readText{"path":".git"}'], "not-found")
        self.assertEqual(out["event"], "Neu")


if __name__ == "__main__":
    unittest.main(verbosity=1)
