# Plugin-Interface

Das Paket `knowledge-plugins` legt das **AIBOS-Plugin-Interface** (`api: 1`) fest: wie ein Plugin eine native AIBOS-App erweitert und was eine solche App jedem Plugin bieten muss, auf macOS, Windows und Linux. Diese Regel ist die Kurzfassung; die Einzelheiten stehen in der Referenz `@@Plugins/` dieses Pakets (in der Kette unter `@/@!Package/knowledge-plugins/knowledge/@@Plugins/`).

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
8. **Aussehen** über die CSS-Variablen `--aibos-bg`, `--aibos-fg`, `--aibos-accent` und die übrigen aus der Referenz.

## Feste Regeln für einen Host

1. **Eigener Ursprung je Plugin:** Zwei Plugins teilen weder Speicher noch Skripte.
2. **Dateien nur aus dem Plugin**, mit den richtigen Typen (`.js` als `text/javascript`); jede Adresse, die hinausführt, ist ein Fehler.
3. **`window.aibos` vor jedem Skript** der Ansicht bereitstellen.
4. **Rechte bei jedem Aufruf** gegen `permissions` prüfen; fehlt eine Fähigkeit, antwortet die Methode mit `unsupported`, und das Plugin lädt trotzdem.
5. **Netz sperren** außer zu den Ursprüngen aus `network`.
6. **Fundorte:** zuerst mitgelieferte Plugins, dann die Masterspace-Kette des Projekts von der Workspace-Wurzel abwärts (`@/@!Package/plugin-<name>/plugin/plugin.json`); das nächstgelegene Plugin mit derselben `id` gewinnt.
7. **Unabhängig von Sprache und Plattform:** Die Regel setzt weder Swift noch ein bestimmtes URL-Schema voraus.

## Lesen, wenn …

| Aufgabe | Dokument in `@@Plugins/` |
|---|---|
| ein Plugin bauen oder ändern | `01 Plugin schreiben.md`, dann `02 plugin.json.md` |
| ein Feld von `plugin.json` oder Befehle und Ziele klären | `02 plugin.json.md` |
| eine Methode, ein Ereignis, einen Fehler oder ein Recht nachsehen | `03 Host-API.md` |
| eine Host-App bauen oder prüfen, gleich für welche Plattform | `04 Host bauen.md` |
| wissen, welche Web-Techniken eine Ansicht nutzen darf | `05 Web-Basis.md` |

Was in der Referenz nicht steht, ist in `api: 1` nicht festgelegt: Sag das, statt eine Methode, ein Feld oder ein Recht zu erfinden.

## Handgriff nach dem Bau

Ein Plugin ist erst fertig, wenn `plugin-check` es ohne Meldung durchlässt.

Nach dem Bau oder jeder Änderung eines Plugins rufst du `<aibos> --run plugin-check <plugin-ordner>` auf, mit dem absoluten Pfad des Weiterleiters aus dem Block `<aibos-kernel-skills>` statt `<aibos>` und dem absoluten Pfad des Ordners, der `plugin.json` enthält. Der Aufruf steht allein als ein Bash-Befehl, ohne `cd`, `;`, `&&`, `|` oder Umleitung. Jede Meldung behebst du und rufst den Befehl erneut auf, bis er mit `plugin-check: ohne Meldung` endet. Erst dann meldest du das Plugin als fertig.
