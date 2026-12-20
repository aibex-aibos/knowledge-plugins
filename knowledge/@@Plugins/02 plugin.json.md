# plugin.json

Die Beschreibung eines Plugins im AIBOS-Plugin-Interface (`api: 1`): Felder, Gültigkeit, Befehle und Ziele. Die Datei heißt `plugin.json`, liegt an der Wurzel des Plugin-Ordners und ist JSON.

## Beispiel

```json
{
  "id": "disk-view",
  "api": 1,
  "version": "0.1.0",
  "title": "Disk-View",
  "description": "Zeigt, wie sich der Speicherplatz eines Ordners verteilt.",
  "contributes": {
    "views": [
      { "id": "main", "title": "Disk-View", "entry": "index.html",
        "slot": "center", "targets": ["workspace", "project", "folder"] }
    ],
    "commands": [
      { "id": "open", "title": "Disk-View", "opens": "main", "menu": true }
    ]
  },
  "permissions": ["fs.read", "viewer.open", "storage"],
  "network": []
}
```

## Felder

| Feld | Pflicht | Regel |
|---|---|---|
| `id` | ja | Kleinbuchstaben, Ziffern, `-`, höchstens 64 Zeichen; in einem Paket gleich dem Paketnamen ohne `plugin-` |
| `api` | ja | ganze Zahl, die Fassung des Interface; hier `1` |
| `version` | ja | SemVer `MAJOR.MINOR.PATCH`; in einem Paket gleich der Paketversion ohne Vorabkennung |
| `title` | ja | Name für Menschen, kurz |
| `description` | nein | ein Satz |
| `contributes.views` | ja | mindestens eine Ansicht |
| `views[].id` | ja | eindeutig im Plugin; Kleinbuchstaben, Ziffern, `-` |
| `views[].title` | ja | Beschriftung des Tabs; kurz, ohne den Namen des Ziels |
| `views[].entry` | ja | relative Adresse einer HTML-Datei im Plugin |
| `views[].slot` | nein | `center` (Standard) oder `side`; ein Host, der `side` nicht kennt, zeigt die Ansicht in `center` |
| `views[].targets` | nein | Arten von Zielen, für die sich die Ansicht öffnen lässt: `workspace`, `project`, `folder`, `file`; fehlt das Feld, braucht die Ansicht kein Ziel |
| `views[].single` | nein | `true` (Standard): höchstens eine offene Ansicht; ein weiteres Öffnen ersetzt das Ziel. `false`: je Öffnen eine Ansicht |
| `contributes.commands` | nein | Befehle; ohne Befehl ist eine Ansicht nur über den Host erreichbar |
| `commands[].id` | ja | eindeutig im Plugin |
| `commands[].title` | ja | Beschriftung des Menüeintrags |
| `commands[].opens` | ja | `id` einer Ansicht des Plugins |
| `commands[].menu` | nein | `true`: der Befehl steht im Menü des Hosts für Ansichten; Standard `false` |
| `commands[].context` | nein | `true` (Standard): der Befehl steht im Kontextmenü jedes Ziels, dessen Art `targets` der Ansicht nennt |
| `permissions` | nein | Rechte, die das Plugin braucht: `storage`, `fs.read`, `viewer.open`, `chat.new`, `chat.send` (`03 Host-API.md`, *Rechte*); Standard leer |
| `network` | nein | Ursprünge, die eine Ansicht erreichen darf, etwa `https://example.org`; Standard leer, also kein Netz |

## Gültigkeit

- **Unbekannte Felder** übergeht der Host. Ein Plugin darf eigene Angaben unter `x-…` ablegen.
- **Ungültig** ist eine Beschreibung, der ein Pflichtfeld fehlt, deren `api` der Host nicht kennt, deren `entry` nicht existiert oder aus dem Ordner hinausführt, oder die ein Recht nennt, das es in ihrer `api` nicht gibt. Ein ungültiges Plugin lädt der Host nicht und nennt den Grund.
- **Reservierte Namen** (`03 Host-API.md`, *Reserviert*) belegt kein Plugin selbst, etwa `contributes.viewers` oder das Recht `fs.write`.

## Befehle und Ziele

- **Menü:** Ein Befehl mit `menu: true` steht im Menü des Hosts für Ansichten. Braucht seine Ansicht ein Ziel, lässt der Host den Anwender eines wählen.
- **Kontextmenü:** Ein Befehl mit `context: true` steht im Kontextmenü jedes Ziels passender Art, überall, wo der Host solche Ziele zeigt. Das Ziel ist dann das angeklickte.
- **Arten:** `workspace` ist die Wurzel eines AIBOS-Workspace, `project` ein Ordner mit `@/`, `folder` jeder andere Ordner, `file` eine Datei. Ein Workspace ist zugleich ein Projekt; für ihn gilt `workspace`.
- **Der Host entscheidet**, wie Menü, Dialog und Tab aussehen. Ein Plugin zeichnet nur den Inhalt seiner Ansicht.

## Prüfen

`<aibos> --run plugin-check <plugin-ordner>` prüft die Beschreibung und die Dateien gegen diese Regeln und meldet jeden Verstoß in einer Zeile; ohne Verstoß endet die Ausgabe mit `plugin-check: ohne Meldung` (Exit 0), sonst mit `plugin-check: <n> Meldungen` (Exit 1). Die Suche nach absoluten Adressen und nach Aufrufen ohne Recht arbeitet im Text und findet nicht jede Stelle; sie ersetzt die Prüfung des Hosts nicht.
