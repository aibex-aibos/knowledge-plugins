# STATUS — knowledge-plugins 0.4.0

Rapid Prototyping, Lauf `rp-2026-12-21-02` im Konzeptprojekt `A-AIBOS/AP-Plugin-Rule`; Auftrag von iHux am 2026-12-21 („Lass uns das Mock bauen und ausrollen“).

| # | Teilziel | Stand | Ergebnis |
|---|---|---|---|
| T1 | Attrappe der Host-API `mock/aibos-mock.js` | ☑ | alle Methoden von `api: 1`, Rechte aus `plugin.json`, Fehlercodes, CSS-Variablen, `aibos.mock.emit/setScheme/setTarget`; Test in Node |
| T2 | Befehl `plugin-preview` | ☑ | `commands/plugin-preview`, `check/plugin_preview.py`: Server auf 127.0.0.1, Attrappe in HTML, echte Daten des Ziels nur lesend; `test_plugin_preview.py` 13 Tests OK; Probe in headless Chrome |
| T3 | Referenz, Index, README | ☑ | `01 Plugin schreiben.md`, *Entwickeln im Browser*; Index 16 Zeilen; README |
