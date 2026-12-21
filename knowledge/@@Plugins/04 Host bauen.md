# Host bauen

Was eine native App einhalten muss, damit jedes Plugin des AIBOS-Plugin-Interface (`api: 1`) in ihr läuft, gleich in welcher Sprache und auf welcher Plattform. Die Methoden, die der Host anbietet, stehen in `03 Host-API.md`.

## Fundorte und Vorrang

Der Host sucht Plugins in dieser Reihenfolge; hat ein späterer Fundort ein Plugin mit derselben `id`, ersetzt es das frühere:

1. mitgelieferte Plugins im Bündel des Hosts
2. entlang der Masterspace-Kette des gewählten Projekts, von der Workspace-Wurzel zum Projekt: `<projekt>/@/@!Package/plugin-<name>/plugin/plugin.json`

Das nächstgelegene Plugin gewinnt, wie bei jedem Element in AIBOS. Ein Host ohne Bezug zu einem Projekt nimmt die Kette der Workspace-Wurzel. Ein ungültiges Plugin (`02 plugin.json.md`, *Gültigkeit*) lädt der Host nicht und nennt den Grund.

## Laden

- **Eigener Ursprung:** Jede Ansicht läuft unter einem Ursprung, der nur ihrem Plugin gehört. Zwei Plugins teilen weder Speicher noch Skripte.
- **Dateien nur aus dem Plugin:** Der Host liefert auf Anfragen der Ansicht nur Dateien aus dem Ordner des Plugins; eine Adresse, die hinausführt, beantwortet er mit einem Fehler.
- **Typen:** Der Host sendet mindestens diese Typen: `.html` `text/html`, `.js` und `.mjs` `text/javascript`, `.css` `text/css`, `.json` `application/json`, `.wasm` `application/wasm`, `.svg` `image/svg+xml`, `.png` `image/png`, `.jpg` `image/jpeg`. Ohne `text/javascript` lädt ein Browser keine Module.
- **Netz:** Der Host sperrt jeden Abruf außerhalb des eigenen Ursprungs, außer zu den Ursprüngen aus `network`.
- **Data-URLs:** Bilder aus `data:`-Adressen (etwa das Ergebnis von `fs.thumbnail`) lässt der Host in `<img>`, CSS und Canvas zu; sie sind kein Abruf aus dem Netz.
- **Kein Zugriff auf Dateien:** Eine Ansicht liest keine Datei des Rechners über `file://` oder einen anderen Weg; Daten kommen nur über die Host-API.
- **Träge:** Der Host liest beim Start nur die Beschreibungen; eine Ansicht lädt er erst, wenn sie geöffnet wird.
- **Fragment:** Der Host darf beim Öffnen ein Fragment anhängen (`#…`); die Ansicht darf es als Vorwahl lesen.
- **Adresse:** Das Interface schreibt kein URL-Schema vor. Welches Schema oder welchen Hostnamen der Host für den eigenen Ursprung je Plugin nutzt, ist seine Sache; ein Plugin kennt seine Adresse nicht.

## Brücke

Bevor ein Skript der Ansicht läuft, stellt der Host `window.aibos` mit `api`, `ready`, `call` und `on` bereit (`03 Host-API.md`, *Brücke*). Wie er die Aufrufe zwischen WebView und nativem Teil überträgt, ist seine Sache. Bei jedem Aufruf prüft er das Recht der Methode gegen `permissions` des Plugins und antwortet bei einem fehlenden Recht mit `permission-denied`, bei einer fehlenden Fähigkeit mit `unsupported`.

## Befehle und Ziele

Der Host zeigt jeden Befehl mit `menu: true` im Menü für Ansichten und jeden Befehl mit `context: true` im Kontextmenü jedes Ziels passender Art (`02 plugin.json.md`, *Befehle und Ziele*). Wie Menü, Dialog und Tab aussehen, entscheidet er. Ein Tab heißt wie `views[].title`.

## Aussehen

Der Host setzt an der Wurzel der Seite diese CSS-Variablen und hält sie aktuell:

| Variable | Inhalt |
|---|---|
| `--aibos-bg`, `--aibos-fg` | Hintergrund und Text |
| `--aibos-muted` | zurückgenommener Text |
| `--aibos-accent` | Akzentfarbe |
| `--aibos-border` | Linien |
| `--aibos-font`, `--aibos-font-size` | Schrift und Größe des Fließtexts |

Dazu setzt er `color-scheme` auf `light` oder `dark` und meldet einen Wechsel mit dem Ereignis `host.scheme`.

## Hinweise je Plattform

Die Bausteine, mit denen sich die Pflichten auf den drei Plattformen erfüllen lassen. Sie sind Hinweise, keine Festlegung; geprüft ist bisher nur macOS (`05 Web-Basis.md`).

| Pflicht | macOS (WKWebView) | Windows (WebView2) | Linux (WebKitGTK) |
|---|---|---|---|
| eigener Ursprung, Dateien nur aus dem Plugin | eigenes URL-Schema mit `WKURLSchemeHandler`, je Plugin ein eigener Host-Teil der Adresse | `WebResourceRequested` mit einem Filter auf einen eigenen Hostnamen je Plugin | `webkit_web_context_register_uri_scheme` |
| `window.aibos` vor jedem Skript | `WKUserScript` zu `atDocumentStart` | `AddScriptToExecuteOnDocumentCreatedAsync` | `WebKitUserScript` zu `WEBKIT_USER_SCRIPT_INJECT_AT_DOCUMENT_START` |
| Aufruf mit Antwort | `WKScriptMessageHandlerWithReply` | `WebMessageReceived` und `PostWebMessageAsJson` | Script-Message-Handler des `WebKitUserContentManager` |
| Netz sperren | `WKContentRuleList` oder Abweisen im Navigations-Delegate | `WebResourceRequested` für alle Adressen außer den erlaubten | Abweisen in `decide-policy` bzw. beim Laden von Ressourcen |

## Prüfliste für einen Host

1. Plugins aus dem Bündel und aus der Kette gefunden, das nächstgelegene gewinnt; ungültige mit Grund abgewiesen.
2. Jede Ansicht unter eigenem Ursprung; zwei Plugins sehen den Speicher des anderen nicht.
3. Eine Adresse, die aus dem Plugin-Ordner hinausführt, ergibt einen Fehler.
4. `.js` und `.mjs` als `text/javascript`; ES-Module laden.
5. Abrufe außerhalb des Ursprungs gesperrt, außer zu `network`.
6. `window.aibos` steht vor dem ersten Skript bereit; `aibos.ready` liefert `host.info`.
7. Ein Aufruf ohne Recht ergibt `permission-denied`, eine fehlende Fähigkeit `unsupported`.
8. `fs.*` liefert nichts, was mit `.` beginnt, und nichts aus `@Secret/`; Pfade außerhalb des Ziels ergeben `outside-target`. Bietet der Host `fs.thumbnail`, nennt er die Fähigkeit in `host.info`, liefert für PNG und JPEG eine Data-URL mit längster Kante höchstens `size`, für andere Dateien `unsupported`, und lässt `data:`-Bilder in der Ansicht zu. Bietet er `fs.thumbnail.video`, nennt er auch diese Fähigkeit, liefert für MP4 und MOV mit H.264 ein JPEG-Standbild an der Stelle `at` (Standard 0,5) mit `duration`, für ein `at` außerhalb von 0 bis 1 `invalid-params` und für ein Video, das er nicht lesen kann, `unsupported`; Zwischenspeicher liegen außerhalb des Workspace und verfallen, wenn sich die Datei ändert.
9. Befehle stehen im Menü bzw. Kontextmenü passender Ziele; ein neues Ziel erreicht eine offene Ansicht als `view.target`.
10. Die CSS-Variablen `--aibos-*` und `color-scheme` sind gesetzt und folgen dem Wechsel zwischen hell und dunkel.
