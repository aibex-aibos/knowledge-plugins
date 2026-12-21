# Plugin-Interface

Das Paket `knowledge-plugins` legt das **AIBOS-Plugin-Interface** (`api: 1`) fest: wie ein Plugin (Ordner mit `plugin.json` und Web-Dateien) eine native AIBOS-App, den Host, erweitert. Es gilt, wenn du ein Plugin baust oder änderst, einen Host baust oder prüfst oder eine Frage dazu beantwortest; sonst brauchst du es nicht.

**Erst lesen:** Bei jeder solchen Aufgabe liest du zuerst `00 Regeln.md` in `@@Plugins/` dieses Pakets (in der Kette unter `@/@!Package/knowledge-plugins/knowledge/@@Plugins/`), bevor du antwortest oder schreibst; dann das Dokument zur Aufgabe:

| Aufgabe | Dokument in `@@Plugins/` |
|---|---|
| ein Plugin bauen oder ändern | `01 Plugin schreiben.md`, dann `02 plugin.json.md` |
| ein Plugin ohne Host im Browser ausprobieren (`plugin-preview`) | `01 Plugin schreiben.md`, *Entwickeln im Browser* |
| ein Feld von `plugin.json` oder Befehle und Ziele klären | `02 plugin.json.md` |
| eine Methode, ein Ereignis, einen Fehler oder ein Recht nachsehen | `03 Host-API.md` |
| eine Host-App bauen oder prüfen, gleich für welche Plattform | `04 Host bauen.md` |
| wissen, welche Web-Techniken eine Ansicht nutzen darf | `05 Web-Basis.md` |

Ein Plugin ist erst fertig, wenn `plugin-check` es ohne Meldung durchlässt.
