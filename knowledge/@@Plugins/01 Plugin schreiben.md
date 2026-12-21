# Plugin schreiben

Wie ein Plugin für das AIBOS-Plugin-Interface (`api: 1`) entsteht: Aufbau, Schritte, ein vollständiges Beispiel. Die Felder von `plugin.json` stehen in `02 plugin.json.md`, die Methoden in `03 Host-API.md`.

## Aufbau

```
<plugin>/
├── plugin.json        Pflicht: die Beschreibung
├── index.html         Einstieg einer Ansicht (Name frei, steht in plugin.json)
└── …                  weitere Dateien: JS, CSS, Bilder, WebAssembly
```

- **Nur Dateien:** Ein Plugin enthält keinen nativen Code und kein Programm, das der Host startet.
- **Nur relative Adressen:** Ein Plugin verweist auf seine eigenen Dateien nur relativ (`./app.js`). Unter welcher Adresse der Host es lädt, weiß es nicht und setzt es nicht voraus.
- **In sich geschlossen:** Bibliotheken liegen im Ordner; aus dem Netz lädt eine Ansicht nur, was `network` erlaubt.
- **Als Paket** liegt der Ordner als `plugin/` in einem AIBOS-Paket `plugin-<name>` mit `type: plugin`; `id` ist dann der Paketname ohne `plugin-`, `version` die Paketversion ohne Vorabkennung. Der Host darf Plugins auch in seinem eigenen Bündel mitliefern.

## Schritte

1. **Zweck und Ziel klären:** Was zeigt die Ansicht, und für welche Art von Ziel (`workspace`, `project`, `folder`, `file`) lässt sie sich öffnen?
2. **Rechte bestimmen:** Welche Methoden braucht die Ansicht (`03 Host-API.md`)? Ihre Rechte kommen nach `permissions`, nur diese.
3. **`plugin.json` schreiben** mit `id`, `api: 1`, `version`, `title`, einer Ansicht und meist einem Befehl, der sie öffnet.
4. **Ansicht schreiben:** HTML mit relativen Adressen; Daten nur über `window.aibos`; Farben und Schrift über die CSS-Variablen `--aibos-*`.
5. **Prüfen:** `<aibos> --run plugin-check <plugin-ordner>` mit dem absoluten Pfad des Weiterleiters; jede Meldung beheben, bis der Befehl mit `plugin-check: ohne Meldung` endet.
6. **Ausprobieren** im Browser mit `plugin-preview` (*Entwickeln im Browser*), danach in einem Host.

## Beispiel — Ordnerliste

Ein Plugin, das den Inhalt des Ziels auflistet und eine Datei beim Klick im Betrachter des Hosts öffnet.

`plugin.json`:

```json
{
  "id": "folder-list",
  "api": 1,
  "version": "0.1.0",
  "title": "Ordnerliste",
  "description": "Listet den Inhalt eines Ordners und öffnet Dateien im Betrachter.",
  "contributes": {
    "views": [
      { "id": "main", "title": "Ordnerliste", "entry": "index.html",
        "targets": ["workspace", "project", "folder"] }
    ],
    "commands": [
      { "id": "open", "title": "Ordnerliste", "opens": "main" }
    ]
  },
  "permissions": ["fs.read", "viewer.open"]
}
```

`index.html`:

```html
<!doctype html>
<meta charset="utf-8">
<link rel="stylesheet" href="./style.css">
<ul id="list"></ul>
<script type="module" src="./app.js"></script>
```

`style.css`:

```css
body { background: var(--aibos-bg); color: var(--aibos-fg);
       font: var(--aibos-font-size) var(--aibos-font); }
li.file { cursor: pointer; color: var(--aibos-accent); }
li.folder { color: var(--aibos-muted); }
```

`app.js`:

```js
const list = document.getElementById('list');

async function show() {
  const { entries } = await aibos.call('fs.list', { path: '' });
  list.replaceChildren(...entries.map(e => {
    const li = document.createElement('li');
    li.textContent = e.name;
    li.className = e.kind;
    if (e.kind === 'file') li.onclick = () => aibos.call('viewer.open', { path: e.name });
    return li;
  }));
}

await aibos.ready;
await show();
aibos.on('view.target', show);
```

Der Befehl steht ohne weitere Angabe im Kontextmenü jedes Workspace, Projekts und Ordners (`context` ist standardmäßig `true`), weil die Ansicht diese Arten in `targets` nennt.

## Entwickeln im Browser

Eine Ansicht ist eine gewöhnliche Webseite. Ohne Host fehlt ihr `window.aibos`; dafür bringt dieses Paket eine **Attrappe der Host-API** mit (`mock/aibos-mock.js`) und den Befehl **`plugin-preview`**, der sie einsetzt.

```bash
<aibos> --run plugin-preview <plugin-ordner> [--target <ordner>] [--port <n>] [--open]
```

- **Was er tut:** Er startet einen Webserver nur auf `127.0.0.1`, liefert die Dateien des Plugins, setzt die Attrappe in jede HTML-Datei vor das erste Skript und nennt die Adresse (`plugin-preview: http://127.0.0.1:<port>/<entry>`). `--open` öffnet sie im Standardbrowser. Beenden mit Ctrl-C.
- **Daten:** Das Ziel ist `--target`, sonst das Arbeitsverzeichnis. `fs.list`, `fs.tree`, `fs.readText` und `fs.thumbnail` (auch für Videos, im Browser verkleinert) lesen echte Dateien des Ziels, nur lesend, ohne Punktdateien und ohne `@Secret/`; ein Pfad aus dem Ziel hinaus ergibt `outside-target`.
- **Wie ein Host:** Die Attrappe prüft jedes Recht gegen `permissions` aus `plugin.json` (`permission-denied`), setzt die CSS-Variablen `--aibos-*` und `color-scheme` und meldet Fehler mit denselben Codes wie ein Host. `viewer.open`, `chat.new` und `chat.send` schreiben nur in die Konsole des Browsers; `storage.*` nutzt den Speicher der Seite.
- **Ereignisse ausprobieren:** in der Konsole `aibos.mock.emit('<ereignis>', {…})`, `aibos.mock.setScheme('dark')` oder `aibos.mock.setTarget({ kind, name, path })`.
- **Ohne Server:** Wer die Ansicht anders ausliefert, bindet `aibos-mock.js` selbst vor dem ersten Skript ein; dann arbeitet sie mit `window.AIBOS_MOCK` (etwa `{ tree, target, capabilities }`) oder mit einem eingebauten Beispielbaum, und `fs.thumbnail` liefert einen Platzhalter.
- **Grenze:** Die Attrappe ist kein Host und kein Teil des Interface. Ob ein Plugin in einem Host läuft (eigener Ursprung, Netzsperre, WebView), zeigt erst der Host.
