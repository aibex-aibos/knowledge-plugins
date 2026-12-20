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
6. **Ausprobieren** in einem Host.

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

Eine Ansicht ist eine gewöhnliche Webseite und lässt sich im Browser ansehen, etwa über einen lokalen Webserver im Plugin-Ordner. Dort fehlt `window.aibos`: Methoden der Host-API laufen erst in einem Host. Eine Attrappe der Host-API für den Browser ist für die Version 0.2 dieses Pakets vorgesehen; bis dahin probiert man Aufrufe der Host-API in einem Host aus.
