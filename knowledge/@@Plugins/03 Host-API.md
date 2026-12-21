# Host-API

Die Methoden, Ereignisse, Fehler und Rechte des AIBOS-Plugin-Interface (`api: 1`), über die eine Ansicht mit ihrem Host spricht.

## Brücke

Bevor ein Skript der Ansicht läuft, stellt der Host das Objekt `window.aibos` bereit:

```js
const info = await aibos.ready;             // wie host.info
const tree = await aibos.call('fs.tree', { path: '', depth: 3 });
const off  = aibos.on('view.target', t => { … });   // off() meldet ab
```

| Teil | Bedeutung |
|---|---|
| `aibos.api` | die Fassung des Interface, die der Host für diese Ansicht spricht |
| `aibos.ready` | Promise mit dem Ergebnis von `host.info` |
| `aibos.call(method, params)` | Promise mit dem Ergebnis; bei einem Fehler eine Ausnahme mit `code` und `message` |
| `aibos.on(event, handler)` | meldet einen Empfänger an und gibt eine Funktion zum Abmelden zurück |

Ein Plugin spricht nie die Brücke des WebViews direkt an.

## Modell

Die API folgt dem Modell von JSON-RPC 2.0: Ein Aufruf hat `method` und `params` (ein Objekt), die Antwort ist ein Ergebnis oder ein Fehler; Ereignisse sind Mitteilungen ohne Antwort. Das Modell ist unabhängig vom Weg der Übertragung.

## Methoden

Pfade in `params` sind relativ zum Ziel der Ansicht; `""` ist das Ziel selbst. Ein Pfad, der aus dem Ziel hinausführt, ergibt `outside-target`.

| Methode | Recht | Fähigkeit | Ergebnis |
|---|---|---|---|
| `host.info` | — | Kern | `{ name, version, api, capabilities, platform, locale, scheme }`; `capabilities` ist die Liste der Fähigkeiten, `platform` `macos`, `windows` oder `linux`, `scheme` `light` oder `dark` |
| `view.context` | — | Kern | `{ plugin, view, target, fragment }`; `target` ist `{ kind, name, path }` oder `null`, `path` der volle Pfad zur Anzeige |
| `view.close` | — | Kern | schließt die Ansicht |
| `storage.get` `{ key }` | `storage` | Kern | `{ value }`; `null`, wenn nichts gespeichert ist |
| `storage.set` `{ key, value }` | `storage` | Kern | speichert einen JSON-Wert für dieses Plugin; mit `scope: "target"` getrennt je Ziel |
| `storage.remove` `{ key }` | `storage` | Kern | entfernt den Wert |
| `fs.list` `{ path }` | `fs.read` | `fs` | `{ entries }`, je Eintrag `{ name, kind, size, modified, project, drawer }`; `kind` ist `file` oder `folder` |
| `fs.tree` `{ path, depth }` | `fs.read` | `fs` | der Baum bis zur Tiefe `depth` (Standard 3, höchstens 8): `{ name, kind, size, children, truncated }`; die Größe eines Ordners ist die Summe seines Inhalts |
| `fs.readText` `{ path, maxBytes }` | `fs.read` | `fs` | `{ text, truncated }`; Standard und Obergrenze von `maxBytes` ist 1 MiB; keine Textdatei ergibt `unsupported` |
| `fs.thumbnail` `{ path, size, at }` | `fs.read` | `fs.thumbnail`, für Videos `fs.thumbnail.video` | `{ url, width, height }`: ein verkleinertes Vorschaubild der Bilddatei als Data-URL (`data:image/png;base64,…` oder `data:image/jpeg;base64,…`), Seitenverhältnis erhalten, längste Kante höchstens `size` Pixel; `size` Standard 256, höchstens 1024, sonst `invalid-params`. Ein kleineres Bild wird nicht vergrößert. Mindestens PNG und JPEG; eine andere Datei, auch SVG, ergibt `unsupported`, ein Video nur ohne `fs.thumbnail.video` (*Vorschau aus Videos*) |
| `viewer.open` `{ path }` | `viewer.open` | `viewer` | öffnet die Datei im Betrachter des Hosts |
| `chat.new` `{ path }` | `chat.new` | `chat` | beginnt einen neuen Chat im Projekt des Pfads |
| `chat.send` `{ text }` | `chat.send` | `chat` | sendet den Text in den aktiven Chat, als hätte der Anwender ihn getippt; der Host darf vorher fragen |

- **Vorschau aus Videos:** Bietet der Host die Fähigkeit `fs.thumbnail.video`, nimmt `fs.thumbnail` auch Videodateien an, mindestens MP4 und MOV mit H.264. `at` ist die Stelle im Video als Anteil der Länge von 0 bis 1, Standard 0,5; ein Wert außerhalb ergibt `invalid-params`; bei Bilddateien hat `at` keine Wirkung. Das Ergebnis ist ein Standbild als JPEG-Data-URL, `{ url, width, height, duration }`, mit `duration` als Länge des Videos in Sekunden. Ein Video, das der Host nicht lesen kann, ergibt `unsupported`. Der Host darf Vorschauen zwischenspeichern, außerhalb des Workspace und nur, solange sich Pfad, Größe und Änderungszeit der Datei nicht ändern.
- **Verborgenes:** `fs.*` liefert keine Einträge, deren Name mit `.` beginnt, und nichts aus `@Secret/`.
- **Grenzen:** `fs.tree` bricht bei mehr als 50.000 Einträgen ab und setzt `truncated`.
- **Nur lesen:** `api: 1` hat keine Methode, die eine Datei des Workspace schreibt.

Beispiel: ein Vorschaubild, wenn der Host die Fähigkeit bietet.

```js
const info = await aibos.ready;
if (info.capabilities.includes('fs.thumbnail')) {
  const { url } = await aibos.call('fs.thumbnail', { path: 'bilder/foto.jpg', size: 128 });
  img.src = url;
}
if (info.capabilities.includes('fs.thumbnail.video')) {
  const { url, duration } = await aibos.call('fs.thumbnail', { path: 'filme/clip.mp4', size: 256, at: 0.37 });
  still.src = url;
}
```

## Ereignisse

| Ereignis | Daten | Wann |
|---|---|---|
| `view.target` | `{ kind, name, path }` | der Host hat einer offenen Ansicht ein neues Ziel gegeben |
| `view.visible` | `{ visible }` | die Ansicht wurde sichtbar oder verdeckt; verdeckt soll sie nicht weiter zeichnen |
| `host.scheme` | `{ scheme }` | der Host hat zwischen hell und dunkel gewechselt |
| `fs.changed` | `{ paths }` | unter dem Ziel hat sich etwas geändert; nur mit dem Recht `fs.read` und der Fähigkeit `fs.watch`, gesammelt, höchstens einmal je Sekunde |

## Fehler

| `code` | Bedeutung |
|---|---|
| `method-not-found` | der Host kennt die Methode nicht |
| `invalid-params` | ein Parameter fehlt oder ist falsch |
| `permission-denied` | das Recht steht nicht in `permissions` |
| `unsupported` | der Host bietet die Fähigkeit nicht, oder der Inhalt passt nicht zur Methode |
| `not-found` | der Pfad existiert nicht |
| `outside-target` | der Pfad führt aus dem Ziel hinaus |
| `too-large` | das Ergebnis wäre größer als die Grenze der Methode |
| `internal` | Fehler im Host |

## Rechte

| Recht | erlaubt |
|---|---|
| `storage` | `storage.*` |
| `fs.read` | `fs.list`, `fs.tree`, `fs.readText`, `fs.thumbnail`, Ereignis `fs.changed` |
| `viewer.open` | `viewer.open` |
| `chat.new` | `chat.new` |
| `chat.send` | `chat.send` |

`host.info`, `view.context` und `view.close` brauchen kein Recht. Der Host prüft jedes Recht bei jedem Aufruf gegen `permissions`. Bietet er die Fähigkeit eines verlangten Rechts nicht, lädt er das Plugin trotzdem; die Methode antwortet dann mit `unsupported`, und das Plugin entscheidet anhand von `host.info`, was es zeigt.

## Versionen

- **`api`** steigt nur bei einem Bruch. Ein Host nennt in `host.info` die höchste Fassung, die er spricht, und lädt ein Plugin mit jeder Fassung, die er kennt.
- **Innerhalb einer Fassung** kommen nur Methoden, Ereignisse, Fähigkeiten und optionale Felder dazu. Ein Plugin prüft Neues an `capabilities`, nicht an der Version des Hosts.
- **Unbekanntes übergehen:** Der Host übergeht unbekannte Felder der Beschreibung, das Plugin unbekannte Felder in Ergebnissen und unbekannte Ereignisse.

## Reserviert

Diese Namen sind für spätere Fassungen vorgemerkt; `api: 1` legt sie nicht fest, und kein Plugin darf sie selbst belegen:

| Name | Gedacht für |
|---|---|
| Fähigkeit `knowledge`, Methode `knowledge.graph` | der Wissensgraph eines Workspace (Projekte, Schubladen, Dateien, Verweise) |
| Fähigkeit `selection`, Ereignis `selection.changed` | eine gemeinsame Auswahl zwischen Ansichten und Host |
| `contributes.viewers` | Ansichten als Betrachter für Dateitypen |
| `fs.write` | Schreiben mit Rückfrage des Hosts |
| weitere Wege der Übertragung | dieselben Methoden für einen Assistenten über einen MCP-Server des Hosts oder für ein Plugin als eigener Prozess |
