# Web-Basis

Worauf sich eine Ansicht des AIBOS-Plugin-Interface (`api: 1`) in jedem Host verlassen darf, und was sie nicht voraussetzen soll.

## Basis

| Erlaubt | Nicht vorausgesetzt |
|---|---|
| ES-Module, Import-Maps mit relativen Adressen | WebGPU |
| WebGL 2, Canvas 2D, SVG | Service Worker |
| Web Worker, WebAssembly | Cookies |
| `localStorage` des eigenen Ursprungs | geteilter Speicher zwischen Plugins |
| CSS mit Variablen, Grid, Flexbox | Zugriff auf die Zwischenablage ohne Geste |

Dauerhaftes gehört nach `storage` (`03 Host-API.md`), nicht nach `localStorage`: Den Speicher der Seite darf ein Host leeren.

## Stand der Prüfung

Die Basis ist **vorläufig**. Bevor ein Host für Windows oder Linux entsteht, wird sie dort geprüft und diese Tabelle nachgeführt.

| Plattform | WebView | Stand |
|---|---|---|
| macOS 15 | WKWebView | geprüft: eine Seite mit WebGL und ES-Modulen läuft über ein eigenes URL-Schema, mit eigenem Ursprung, gesperrtem Netz und einer Brücke mit Antwort |
| Windows | WebView2 | nicht geprüft |
| Linux | WebKitGTK | nicht geprüft |
