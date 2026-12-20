# Regeln

Die festen Regeln des AIBOS-Plugin-Interface (`api: 1`) für Plugins und Hosts. Lies dieses Dokument zuerst, bevor du ein Plugin baust oder änderst, einen Host baust oder prüfst oder eine Frage dazu beantwortest. Die Einzelheiten stehen in den übrigen Dokumenten von `@@Plugins/`.

## Begriffe

- **Host:** eine native App, die Plugins lädt und ihnen die Host-API bietet, etwa das AIBOS-Studio.
- **Plugin:** ein Ordner mit `plugin.json` und Web-Dateien, der einen Host um Ansichten und Befehle erweitert; als Paket `plugin-<name>` mit dem Ordner `plugin/`.
- **Ansicht:** eine Webseite des Plugins, die der Host in einem WebView zeigt.
- **Befehl:** ein Eintrag im Menü oder Kontextmenü des Hosts, der eine Ansicht öffnet.
- **Ziel:** der Workspace, das Projekt, der Ordner oder die Datei, für die eine Ansicht geöffnet wird.
- **Recht:** eine Gruppe von Methoden der Host-API, die ein Plugin nur nutzt, wenn `permissions` sie nennt.

Ein Plugin ist keine Mod: Eine Mod (`type: mod`) erweitert Claude Code, ein Plugin eine native AIBOS-App.

## Feste Regeln für ein Plugin

1. **Nur Dateien:** HTML, JS, CSS, Bilder, WebAssembly; kein nativer Code, kein Programm, das der Host startet.
2. **`plugin.json`** mit `id`, `api: 1`, `version`, `title` und mindestens einer Ansicht in `contributes.views`; JSON, nicht YAML.
3. **Nur relative Adressen** auf die eigenen Dateien (`./app.js`); die Adresse, unter der der Host das Plugin lädt, setzt es nicht voraus.
4. **Daten nur über `window.aibos`:** `await aibos.ready`, `aibos.call('<gruppe>.<verb>', {…})`, `aibos.on('<ereignis>', f)`; nie die Brücke des WebViews direkt, nie `file://`.
5. **Rechte nennen:** jede Methode mit Recht (`fs.read`, `viewer.open`, `chat.new`, `chat.send`, `storage`) nur, wenn es in `permissions` steht.
6. **Kein Netz** außer zu den Ursprüngen in `network`; Bibliotheken liegen im Ordner.
7. **Nur lesen:** `api: 1` schreibt keine Datei des Workspace; Dauerhaftes speichert das Plugin mit `storage.set`.
8. **Aussehen** über die CSS-Variablen `--aibos-bg`, `--aibos-fg`, `--aibos-accent` und die übrigen aus `04 Host bauen.md`.

## Feste Regeln für einen Host

1. **Eigener Ursprung je Plugin:** Zwei Plugins teilen weder Speicher noch Skripte.
2. **Dateien nur aus dem Plugin**, mit den richtigen Typen (`.js` als `text/javascript`); jede Adresse, die hinausführt, ist ein Fehler.
3. **`window.aibos` vor jedem Skript** der Ansicht bereitstellen.
4. **Rechte bei jedem Aufruf** gegen `permissions` prüfen; fehlt eine Fähigkeit, antwortet die Methode mit `unsupported`, und das Plugin lädt trotzdem.
5. **Netz sperren** außer zu den Ursprüngen aus `network`; Bilder aus `data:`-Adressen zulassen.
6. **Fundorte:** zuerst mitgelieferte Plugins, dann die Masterspace-Kette des Projekts von der Workspace-Wurzel abwärts (`@/@!Package/plugin-<name>/plugin/plugin.json`); das nächstgelegene Plugin mit derselben `id` gewinnt.
7. **Unabhängig von Sprache und Plattform:** Die Regel setzt weder Swift noch ein bestimmtes URL-Schema voraus.

Was in `@@Plugins/` nicht steht, ist in `api: 1` nicht festgelegt: Sag das, statt eine Methode, ein Feld oder ein Recht zu erfinden.

## Handgriff nach dem Bau

Ein Plugin ist erst fertig, wenn `plugin-check` es ohne Meldung durchlässt.

Nach dem Bau oder jeder Änderung eines Plugins rufst du `<aibos> --run plugin-check <plugin-ordner>` auf, mit dem absoluten Pfad des Weiterleiters aus dem Block `<aibos-kernel-skills>` statt `<aibos>` und dem absoluten Pfad des Ordners, der `plugin.json` enthält. Der Aufruf steht allein als ein Bash-Befehl, ohne `cd`, `;`, `&&`, `|` oder Umleitung, mit dem Projekt als Arbeitsverzeichnis, das das Paket `knowledge-plugins` geholt hat. Jede Meldung behebst du und rufst den Befehl erneut auf, bis er mit `plugin-check: ohne Meldung` endet. Erst dann meldest du das Plugin als fertig.
