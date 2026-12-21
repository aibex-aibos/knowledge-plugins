# knowledge-plugins

Die Plugin-Regel von AIbex AIBOS: das **AIBOS-Plugin-Interface** (`api: 1`) für native AIBOS-Apps auf macOS, Windows und Linux. Ein Plugin ist ein Ordner mit `plugin.json` und Web-Dateien, der eine native App, etwa das AIBOS-Studio, um Ansichten und Befehle erweitert; die App ist der Host und bietet dem Plugin über `window.aibos` die Host-API. Das Paket bringt die Regel für Assistenten, eine Referenz für den Bau von Plugins und Hosts, den Prüfbefehl `plugin-check` und mit `plugin-preview` eine Vorschau im Browser mit einer Attrappe der Host-API.

## Voraussetzung

AIBOS 0.8 oder neuer unter 1.0, Vault gebunden; `python3` ab 3.9 (nur Standardbibliothek) für `plugin-check` und `plugin-preview`; für die Vorschau ein Browser.

## Holen

```bash
~/.aibos/bin/aibos --fetch knowledge-plugins
```

Danach steht die Regel *Plugin-Interface* im Master-Kontext des Projekts und seiner Unterprojekte, als kurzer Index; die festen Regeln und die Referenz sind dort als verfügbares Wissen genannt und werden erst gelesen, wenn es um Plugins oder Hosts geht.

## Inhalt

| Teil | Zweck |
|---|---|
| `knowledge/@Rule/Plugins/Plugin-Interface.md` | geladener Index: wofür das Interface gilt, welches Dokument bei welcher Aufgabe zu lesen ist, Prüfung nach dem Bau |
| `knowledge/@@Plugins/00 Regeln.md` | Begriffe, feste Regeln für Plugin und Host, Handgriff mit `plugin-check` |
| `knowledge/@@Plugins/01 Plugin schreiben.md` | Aufbau, Schritte und ein vollständiges Beispiel |
| `knowledge/@@Plugins/02 plugin.json.md` | Felder und Gültigkeit der Beschreibung, Befehle und Ziele |
| `knowledge/@@Plugins/03 Host-API.md` | Brücke, Methoden (mit `fs.thumbnail` für Vorschaubilder aus Bildern und Videos), Ereignisse, Fehler, Rechte, Versionen |
| `knowledge/@@Plugins/04 Host bauen.md` | Pflichten eines Hosts, Hinweise je Plattform, Prüfliste |
| `knowledge/@@Plugins/05 Web-Basis.md` | Web-Techniken, auf die sich eine Ansicht verlassen darf, und Stand der Prüfung |
| `commands/plugin-check` | Befehl für `aibos --run plugin-check`; Bash-Hülle um `check/plugin_check.py` |
| `commands/plugin-preview` | Befehl für `aibos --run plugin-preview`; Bash-Hülle um `check/plugin_preview.py` |
| `mock/aibos-mock.js` | Attrappe der Host-API (`window.aibos`) für den Browser |

## Aufruf

```bash
~/.aibos/bin/aibos --run plugin-check <plugin-ordner>
```

Der Befehl liest nur. Er prüft `plugin.json` (Pflichtfelder, Ansichten, Befehle, Rechte, Netz) und sucht in HTML-, JS- und CSS-Dateien nach absoluten Adressen außerhalb von `network` und nach Aufrufen der Host-API ohne das nötige Recht. Je Verstoß eine Zeile, am Ende `plugin-check: ohne Meldung` bzw. `plugin-check: <n> Meldungen`. Exit 0 heißt ohne Meldung, 1 mit Meldungen, 2 Aufruf falsch. Die Suche in den Dateien arbeitet im Text und findet nicht jede Stelle; sie ersetzt die Prüfung des Hosts nicht.

```bash
~/.aibos/bin/aibos --run plugin-preview <plugin-ordner> [--target <ordner>] [--port <n>] [--open]
```

Startet einen Webserver nur auf `127.0.0.1` und nennt die Adresse der Ansicht. Er setzt die Attrappe `aibos-mock.js` in jede HTML-Datei des Plugins vor das erste Skript; die Methoden von `fs` lesen echte Dateien des Ziels (Standard: das Arbeitsverzeichnis), nur lesend, ohne Punktdateien und ohne `@Secret/`. Die Attrappe prüft die Rechte aus `plugin.json` wie ein Host. Beenden mit Ctrl-C. Einzelheiten: `knowledge/@@Plugins/01 Plugin schreiben.md`, *Entwickeln im Browser*.

## Plugins als Paket

Ein Plugin wird als Paket `plugin-<name>` mit `type: plugin` und dem Ordner `plugin/` ausgeliefert. Der Kernel von AIBOS kennt diesen Typ noch nicht; dieses Paket enthält selbst kein Plugin.

## Lizenz

Apache-2.0, siehe `LICENSE` und `NOTICE`.
