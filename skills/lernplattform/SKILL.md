---
name: lernplattform
description: "Setzt die Lernplattform eines Unterrichts-Repos auf und rollt die
  Docs-Seitenleisten aus: Lesson-Manifest assets/lessons.js, Klapppanels für
  Lesson-Navigation und In-Page-TOC (assets/nav.js), Landing Page mit
  #lesson-index, Deploy über pages.yml. Use when der Nutzer die Lernplattform
  eines Unterrichts-Repos aufsetzen/einrichten will, ein Lesson-Manifest
  anlegen will, die Docs-Seitenleisten (Sidebars) in ein weiteres Fach-Repo
  ausrollen will oder die Root-index.html zur Landing Page umbauen will. Do
  not use for Lesson-Inhalte (create-lesson), Semesterpläne (lehrplan),
  Aufgaben (homework) oder Wissensüberprüfungen (knowledge-exam)."
license: MIT
compatibility: opencode
metadata:
  category: education
  scope: web-platform
  output: platform-rollout
---

# Lernplattform-Skill

Setzt den **Webauftritt** eines Unterrichts-Repos („Lernplattform“) auf oder
rollt das Docs-Sidebar-Muster in ein weiteres Repo aus: Lesson-Manifest,
Navigations- und TOC-Panels, Landing Page, GitHub-Pages-Deploy.

**Abgrenzung:** Lesson-**Inhalte** baut `create-lesson`; dieser Skill ist die
**Infrastruktur** des Repos und wird einmalig bzw. beim Musterwechsel
angefasst. Ein Repo ohne Manifest wird beim Lesson-Bau **nicht** migriert —
der Rollout ist ein eigener Auftrag über diesen Skill.

## Referenz-Implementierung

Kanonische Referenz ist **GRG-PMM**:
`/home/georg/repos/georgernstgraf/GRG-PMM`. Dort liegen die Dateien, an denen
jede Aussage dieses Skills nachzulesen ist:

| Datei in GRG-PMM | Bedeutung |
|---|---|
| `assets/lessons.js` | Lesson-Manifest (Daten) |
| `assets/nav.js` | Klapppanels: Navigation links, TOC rechts, Scrollspy, Gating (Logik) |
| `assets/loader.js` | Asset-Injektion und Ladereihenfolge |
| `assets/lesson.css` | CSS-Block ab dem Kommentar `Docs-Panels (#65)` bis Dateiende |
| `index.html` | Landing Page mit `<div id="lesson-index">` |
| `.github/workflows/pages.yml` | Deploy: `index.html`, `assets/`, `unterricht/` |
| `Unterlagen/check-links.sh` | Vorlage für die Manifest-Probe (Skript nicht kopieren) |
| `docs/ai/DECISIONS.md`, `docs/ai/PITFALLS.md` | ADR „2026-12-16: Docs-Sidebars aus Lesson-Manifest“ und die #65-/#67-Einträge |

Stand 2026-12-22 ist das Muster in GRG-SWP (#16), GRG-INFI (#29) und
GRG-WMC (#21) ausgerollt; die Null-Schutz-Korrektur für die Landing Page
(#67) ist in allen vier Repos identisch übernommen (GRG-INFI #30, GRG-WMC
#22). Für Repo-Details gilt jeweils GRG-PMM bzw. das jeweilige Repo selbst.

## Herkunfts-Regel

- `assets/nav.js` wird **aus GRG-PMM übernommen**: der Code ab der Zeile
  `(function () {` ist byte-identisch mit dem Referenz-Code; nur der
  Kopfkommentar trägt den Repo-Namen und nennt die Herkunft (GRG-PMM
  `assets/nav.js`, #65).
- Änderungen am Muster entstehen **zuerst in GRG-PMM** und werden danach in
  die übrigen Repos ausgerollt — nicht umgekehrt.
- Dieser Skill enthält **keine Zweitkopie** von `nav.js` oder CSS; er nennt
  Bausteine, Reihenfolge und Stellschrauben und verweist auf die Dateien.

## Das Muster

- **Lesson-Manifest `assets/lessons.js`** ist die Single Source of Truth für
  Landing-Liste und Navigation. Felder je Lesson: `path` (genau ein Pfad pro
  Zeile, in doppelten Anführungszeichen, relativ zum Repo-Root, Form
  `unterricht/<lesson>/lesson.html` — grep-freundlich für die Manifest-Probe),
  `title`, `blurb` (Ein-Zeiler „Worum geht’s“, Klartext — `nav.js` setzt
  `textContent`, HTML-Markup erscheint wörtlich), `group` (Kennung aus
  `window.SITE.lessonGroups`). Die Gruppenliste trägt `id` und `label`; ihre
  Reihenfolge ist die Anzeige-Reihenfolge. Beispiele bleiben draußen
  (`beispiele/<slug>` sind Zusatzprojekte, keine Lessons).
- **`assets/nav.js`** baut zwei klappbare Panels:
  - **links:** die Lernplattform-Navigation aus dem Manifest, gruppiert nach
    `lessonGroups`, die aktuelle Lesson mit `aria-current="page"` markiert;
  - **rechts:** das Inhaltsverzeichnis der aktuellen Seite aus `h2`/`h3`
    (Anker zur Laufzeit synthetisiert, `.quiz-badge`-Überschriften und
    Markup in Dialogen ausgeschlossen), mit Scrollspy
    (`aria-current="location"`, übergeordnetes `h2`-`li` mit `.eltern-aktiv`).
  - Beide Panels sind **native `<dialog>`** mit `showModal()`, **Standard zu**,
    immer sichtbare Toggles in `.site-chrome` (☰ links, ≡ rechts); Esc, ✕-Knopf
    und Klick auf den Backdrop schließen; nur ein Panel gleichzeitig offen;
    der Fokus kehrt zum Toggle zurück; `html.site-locked` sperrt den Scroll,
    solange ein Panel offen ist.
  - **Gating:** Panels bekommen nur die Root-Landing (`""`/`index.html`) und
    alle Seiten unter `unterricht/` (dekodierter Pfadvergleich gegen
    `window.__SITE_ROOT__`). Aktuell-Markierung und TOC gibt es nur bei
    **exaktem** Manifest-Treffer; Seiten unter `unterricht/.../beispiele/`
    bekommen die Navigation als Rückweg, aber kein TOC. Kohorten-,
    Selbststudium- und Referenzseiten bleiben unangetastet. Ohne
    `HTMLDialogElement` tut das Skript bewusst nichts.
- **`assets/loader.js`** injiziert `data-css`/`data-js` der Seite und danach
  in fester Reihenfolge `site.js`, `tables.js` (nur wenn das Repo es hat),
  `github-pages-link.js`, `lessons.js`, `nav.js` — **Daten vor Logik**.
  Eingebunden wird der Loader über die generische Inline-Probe im `<head>`
  jeder Seite (Ahnen-Verzeichnisse bis `assets/loader.js`).
- **CSS-Block in `assets/lesson.css`** ab dem Kommentar `Docs-Panels (#65)`
  bis Dateiende: `.site-chrome`, `.panel-toggle`, `.panel-schliessen`,
  `dialog.site-panel`, Breakpoint `992px` (Sticky-Topbar darunter, feste
  Seitenspalten ab `992px`), `.site-nav`/`.nav-liste`, `.toc-liste`,
  `html.site-locked` mit `scrollbar-gutter: stable`, `scroll-margin-top` für
  Anker und der `@media print`-Rücksetzer. Print-Regel und
  `scrollbar-gutter: stable` sind Pflicht.
- **Landing Page `index.html`** enthält `<div id="lesson-index">` (mit
  No-JS-Hinweis); `assets/nav.js` rendert daraus die Gruppen und Links. Der
  No-JS-Hinweis wird beim Rendern ersetzt; die übrigen Blöcke der Seite
  (Kopf, Hinweis-Box, Nicht-Lesson-Blöcke, Footer) bleiben stehen.
- **Deploy `.github/workflows/pages.yml`** veröffentlicht nur `index.html`,
  `assets` und `unterricht` per `rsync` in `_site/`; Kohorten-, `lehrplan/`-
  und sonstige Ordner bleiben außen vor.

## Ist-Aufnahme (vor dem Ausrollen)

Erst lesen, notieren, dann editieren — pro Punkt am Ziel-Repo prüfen:

- **Assets und Loader:** welche Dateien liegen in `assets/`, welche Skripte
  lädt `loader.js` heute (gibt es `tables.js`?), wie lautet seine Reihenfolge?
- **Layout-Werte:** Body-`padding` und `max-width`/Spaltenbreite — sie
  bestimmen den Negative-Margin von `.site-chrome`.
- **Schrift-Stacks:** Mono-Stack (Toggles, `.panel-toggle`-Zeichen) und
  Body-/Dialog-Schrift des Repos.
- **`.baustein`-Regel:** vorhanden? Fehlt sie, brauchen Landing und Panel die
  Gruppen-Überschriften aus GRG-PMM im angehängten Block.
- **Farb-Variablen:** `--ink`, `--paper`, `--accent`, `--muted`, `--line`,
  `--code-bg` vorhanden bzw. per Alias belegt?
- **Inline-Bootstrap:** trägt jede `lesson.html` die Inline-Probe auf
  `assets/loader.js`? Ausnahmen (Seiten mit direktem `<link>`/`<script>`,
  Standalone-Demos ohne Loader) notieren und entscheiden, ob nachgerüstet
  wird.
- **Bisheriger Navigator:** Blöcke, Reihenfolge, Gruppen-Titel, Titel und
  Ein-Zeiler jeder Lesson in `index.html`; welche Nicht-Lesson-Blöcke bleiben
  an ihrer Stelle?
- **Repo-Regeln:** Touch-Ziel-Regel (z. B. 44×44 px in `AGENTS.md`),
  Einrückung des Stylesheets (2 oder 4 Leerzeichen), `docs/ai/`-Doku und
  `AGENTS.md`/`CONVENTIONS.md` auf die alte Navigator-Regel prüfen.

## Rollout in Schritten

1. **Manifest anlegen:** `assets/lessons.js` nach dem Muster in GRG-PMM.
   Gruppen = die Blöcke des bisherigen Navigators in **gleicher Reihenfolge
   und mit gleichen Labels**; je Lesson eine Zeile mit `path` (ein Pfad pro
   Zeile, doppelte Anführungszeichen), `title`, `blurb` (Ein-Zeiler als
   Klartext, ohne HTML-Markup), `group`. Erwartete Zahlen (Gruppen, Lessons)
   vorher notieren. **Fertig**, wenn jede Lesson des bisherigen Navigators
   genau einmal vorkommt und jede `group`-ID in `lessonGroups` definiert ist.
2. **`assets/nav.js` übernehmen:** aus GRG-PMM kopieren, Kopfkommentar auf
   Repo-Namen und Herkunft anpassen; Code ab `(function () {` bleibt
   byte-identisch. **Fertig**, wenn der Diff ab `(function () {` leer ist.
3. **Loader:** `lessons.js` und `nav.js` ans Ende der `loader.js`-Sequenz
   hängen (Manifest vor Logik, nach `github-pages-link.js`); `tables.js` nur
   laden, wenn das Repo es hat; Kopfkommentar nachziehen. Lessons ohne
   Inline-Bootstrap, die Leisten bekommen sollen, auf die generische
   Inline-Probe umstellen (sonst keine Panels). **Fertig**, wenn jede
   Lesson-Seite den Loader genau einmal lädt und `lessons.js` vor `nav.js`
   steht.
4. **CSS-Block:** den Block ab `Docs-Panels (#65)` bis Dateiende aus GRG-PMM
   anhängen und nach der Stellschrauben-Tabelle anpassen (Negative-Margin,
   Schrift-Stacks, `.baustein`, Touch-Ziel, Einrückung). Print-Rücksetzer und
   `scrollbar-gutter: stable` bleiben enthalten. **Fertig**, wenn der Block
   vollständig ist und die Variablen des Repos greifen.
5. **Landing Page:** `index.html` zur Landing Page umbauen — die
   handgepflegte Lesson-Liste durch `<div id="lesson-index">` mit No-JS-Hinweis
   ersetzen; Kopf, Hinweis-Box, Nicht-Lesson-Blöcke und Footer bleiben; der
   Hinweistext nennt ☰ (Navigation) und ≡ (Inhalt der Seite, nur auf
   Lesson-Seiten). **Fertig**, wenn keine Lesson-Links mehr von Hand im HTML
   stehen und `nav.js` die Liste rendert.
6. **Repo-Besonderheiten** aus der Stellschrauben-Tabelle umsetzen (Sonderfall
   Lesson ohne Bootstrap, Farb-Aliase, Dunkelmodus, Einrückung).
7. **Verifikation** nach dem Abschnitt „Verifikation“ — jede Prüfung wird
   tatsächlich ausgeführt.
8. **Commit und Push** auf `main` (trunk-based), Commit-Nachricht im Stil des
   Repos mit `(#<N>)`. Kein roter Zustand: Manifest-Probe, `nav.js`-Identität
   und Browser-Prüfungen müssen vorher grün sein.
9. **Deploy prüfen:** `gh run watch` für den Pages-Workflow, danach die
   Live-URL prüfen.
10. **Doku:** `AGENTS.md`/`CONVENTIONS.md` (Manifest ersetzt die
    Navigator-Pflege; Asset-Liste um `lessons.js`/`nav.js`),
    `ARCHITECTURE.md` (`index.html` ist Landing Page, Loader-Reihenfolge),
    `DECISIONS.md` (ADR „Docs-Seitenleisten aus Lesson-Manifest“),
    `PITFALLS.md` (die beiden Muster-Fallstricke plus im Lauf beobachtete
    neue), `STATE.md`/`HANDOFF.md` über `knowledge-persistence`.

## Stellschrauben je Repo

| Stellschraube | Was anzupassen ist (GRG-PMM-Wert als Referenz) |
|---|---|
| Body-Padding und -Breite | Negative-Margin von `.site-chrome` muss zum Body-`padding` passen: GRG-PMM `padding: 2.5rem 1.25rem 5rem` → `margin: -2.5rem -1.25rem 1.5rem`; bei `padding: 2rem 1.25rem 5rem` entsprechend `-2rem …`. Die Spaltenbreite (`42rem` in GRG-PMM, anderswo `56rem`) bestimmt, ob die 992px-Panels nur den Rand überlagern. |
| Mono-Schrift-Stack | `.panel-toggle`, `.panel-schliessen`, `.baustein` tragen den Mono-Stack des Repos (GRG-PMM `"DejaVu Sans Mono", monospace`; andere Repos z. B. `ui-monospace, "Cascadia Code", Consolas, monospace`). |
| Body-/Dialog-Schrift | `dialog.site-panel` trägt die Body-Schrift des Repos (GRG-PMM `Georgia, "Times New Roman", serif`; ohne-Serif-Repos ihre eigene Stapelung). |
| `.baustein`-Regel | Fehlt die Regel im Repo, den `.baustein`-Block aus GRG-PMM `lesson.css` in den angehängten Block übernehmen (Landing- und Panel-Gruppenköpfe). |
| Touch-Ziel-Regel | Verlangt das Repo z. B. 44×44 px, `.panel-toggle` auf `2.75rem` setzen (GRG-PMM `2.25rem`) und bei 375 px prüfen, dass die Toggles nicht mit dem Theme-Toggle des Headers kollidieren. |
| Einrückung des Stylesheets | Den CSS-Block mit der Einrückung der Zieldatei einfügen (2 oder 4 Leerzeichen). |
| Farb-Variablen | Der Block nutzt `--ink`, `--paper`, `--accent`, `--muted`, `--line`, `--code-bg`; fehlende Aliase (`--text`/`--bg`) in der Zieldatei abbilden und Hell wie Dunkel prüfen. |
| Lessons ohne Bootstrap | Seiten mit direktem `<link>`/`<script>` auf die generische Inline-Probe umstellen (oder bewusst ohne Leisten lassen, z. B. Standalone-Demos ohne Loader). |

## Verifikation

### Statisch

- **Manifest-Probe:** jeder `path` existiert; jede getrackte
  `unterricht/*/lesson.html` steht genau einmal im Manifest; jeder `path`
  hat die Form `unterricht/<lesson>/lesson.html`; jede `group`-ID ist in
  `lessonGroups` definiert; die erwartete Gruppen-/Lesson-Zahl stimmt.
  GRG-PMM `Unterlagen/check-links.sh` zeigt die Probe (Existenz,
  Präfix-Bindung, Gegenprobe) als Vorlage.
- **`nav.js`-Identität:**
  `diff <(sed -n '/^(function () {/,$p' assets/nav.js) <(sed -n '/^(function () {/,$p' /home/georg/repos/georgernstgraf/GRG-PMM/assets/nav.js)`
  → leer.
- **Loader:** `grep -c 'assets/loader.js'` je `lesson.html` = 1; in
  `loader.js` steht `lessons.js` vor `nav.js`.
- **Deploy:** `pages.yml` veröffentlicht `index.html assets unterricht`.

### Im Browser (Headless-Chrome)

Pro Lauf ein frisches `--user-data-dir` (oder `Network.setCacheDisabled`),
sonst misst man alte Assets. Pro Seiten-URL dürfen weder
`consoleAPICalled`/`exceptionThrown` noch fehlgeschlagene Requests auftreten.
Pro Repo ein eigener Serverport (parallele Rollouts kollidieren sonst).

| # | Prüfung | Erwartung |
|---|---|---|
| 1 | Landing `/` | `#site-nav-toggle` vorhanden, `#page-toc-toggle` nicht vorhanden; Klick auf `#site-nav-toggle`: `#site-nav.open` wahr und `:modal`, die Navigation zeigt so viele Links wie Lessons, keine Ausnahme/Konsolenfehler |
| 2 | Landing-Liste | `#lesson-index` zeigt alle Gruppen in Manifest-Reihenfolge und genau so viele Links wie Lessons |
| 3 | Lesson-Seite | beide Toggles vorhanden; die Navigation zeigt genau ein `a[aria-current="page"]`, und zwar die aktuelle Lesson |
| 4 | Lesson-Seite, ≡ | `#page-toc` ist offen und `:modal`; die Anzahl der TOC-Einträge entspricht den `h2`/`h3` der Seite (ohne `.quiz-badge`) |
| 5 | Bedienung | Esc, ✕ und Klick neben das Panel schließen; nur ein Panel gleichzeitig offen; der Fokus kehrt zum Toggle zurück |
| 6 | TOC-Link | Klick springt zum Abschnitt und schließt das Panel; der Scrollspy setzt `aria-current="location"` |
| 7 | 375 px | Toggles als Sticky-Leiste oben, bedienbar; kein horizontaler Überlauf: `documentElement.scrollWidth <= clientWidth` (geschlossen `scrollWidth === clientWidth`) |
| 8 | 1440 px | Panels liegen als feste Spalten links und rechts; die Lesespalte bleibt bei zugeklappten Panels unverändert |
| 9 | Hell und Dunkel | Panels, Backdrop und Markierungen lesbar (System-Dunkelmodus und Toggle prüfen) |
| 10 | Seiten außerhalb | eine Lesson-Kopie im Kohortenordner (falls vorhanden) hat **keine** Toggles |
| 11 | Regression | Quiz, Theme-Toggle, Badge und Tabellen-Querscroll funktionieren weiter |
| 12 | Pages-Basis | dieselben Prüfungen 1–8 unter simulierter Basis `/<repo>/` (Document Root ist ein Temp-Ordner unter `/tmp/opencode-<username>/` mit Symlink `<repo>` → Repo-Root), keine Konsolenfehler/fehlgeschlagenen Requests |

Top-Layer-Aussagen am DOM prüfen (`:modal`, `document.activeElement`),
**nicht** am Screenshot: Headless-Screenshots malen fixe Elemente über einen
offenen Dialog.

Überlauf-Erwartung: `scrollWidth === innerWidth` gilt nur ohne sichtbare
Scrollleiste (`clientWidth === innerWidth`, z. B. `--hide-scrollbars`). Bei
einer klassischen Scrollleiste ist `clientWidth = innerWidth - 15px`, und bei
offenem Panel reserviert `scrollbar-gutter: stable` diesen Gutter weiter —
dann ist `scrollWidth` um die Scrollbreite kleiner als `innerWidth`, ohne
Überlauf. Kein Überlauf heißt `scrollWidth <= clientWidth` (weicher:
`<= innerWidth`) bzw. geschlossen `scrollWidth === clientWidth`.

### Live nach dem Deploy

`assets/nav.js`, `assets/lessons.js` und die Landing Page liefern von der
Live-URL HTTP 200; die Landing-Liste rendert; auf einer Lesson-Seite öffnen
☰ und ≡; `gh run watch` für den Pages-Lauf ist grün.

## Fallstricke

- **Landing Page mit nur einem Panel braucht den Null-Schutz im
  Klick-Handler:** Auf der Landing Page (und auf `beispiele/<slug>`) gibt es
  kein TOC-Panel; `panelVerdrahten` bekommt als „anderes“ Panel
  `{ dialog: null }`. Ohne die Prüfung `anderes && anderes.dialog &&
  anderes.dialog.open` wirft der Klick auf ☰ einen `TypeError` vor
  `showModal()` — Symptom: `#site-nav.open` bleibt `false`, das Menü öffnet
  nie (nur `IST_LANDING`-Seiten; Lesson-Seiten mit beiden Panels sind
  unauffällig). Ursache im ersten Skill-Stand: die Verifikation prüfte auf
  der Landing Page nur das Vorhandensein der Toggles, nicht den Klick — die
  Prüfung 1 der Tabelle klickt deshalb auf `#site-nav-toggle` und verlangt
  `#site-nav.open`, `:modal`, die Linkzahl = Lesson-Zahl und keine Ausnahme.
  Belege: GRG-PMM `docs/ai/PITFALLS.md` (#67) und GRG-WMC
  `docs/ai/PITFALLS.md` (#21, #22).
- **`scrollWidth === innerWidth` täuscht bei klassischer Scrollleiste und
  offenem Panel:** Headless-Chrome unter Linux reserviert 15 px Scrollbar
  (`clientWidth = innerWidth - 15`); mit `--hide-scrollbars` ist
  `innerWidth = clientWidth`, aber bei offenem Panel (`html.site-locked`,
  `scrollbar-gutter: stable`) bleibt der Gutter reserviert — `scrollWidth`
  misst dann 1425 statt 1440 (geschlossen 1440 = 1440), kein Überlauf.
  Korrekt ist `scrollWidth <= clientWidth` (geschlossen gleich
  `clientWidth`); Gleichheit mit `innerWidth` nicht bei offenem Panel
  verlangen. Beleg: GRG-WMC `docs/ai/PITFALLS.md` (#21).
- **Drucken mit offenem Panel schneidet nach Seite 1 ab:** Der Scroll-Lock
  setzt `overflow: hidden` am `<html>`; die `@media print`-Regel muss ihn
  zurücksetzen (`html.site-locked { overflow: visible; scrollbar-gutter: auto }`)
  und Panels/Toggles ausblenden.
- **`scrollbar-gutter: stable` ist Pflicht:** ohne ihn springt die Spalte um
  die Scrollbreite, und `tables.js` (misst nur bei `resize`/`fonts.ready`)
  wird nicht neu gemessen.
- **DOMContentLoaded-Guard:** `nav.js` wird asynchron über `loader.js`
  injiziert; Init muss bei `document.readyState !== "loading"` sofort starten,
  sonst erst auf `DOMContentLoaded` warten.
- **Headless-Screenshot als Top-Layer-Beleg täuscht:** Screenshots malen
  `.site-chrome` und Badge scheinbar über den offenen Dialog; `:modal` und
  `document.activeElement` sind der Beleg.
- **Fehlende Lesson im Manifest ist unsichtbar UND ohne Leiste:** die
  Manifest-Probe (Existenz + Gegenprobe) fängt das vor dem Commit.
- **Lessons ohne Bootstrap bekommen keine Leisten:** Seiten mit direktem
  `<link>`/`<script>` statt Inline-Probe bleiben unverändert; entweder
  nachrüsten oder bewusst ausnehmen.
- **Parallele Rollouts brauchen eigene Ports:** gleichzeitig laufende
  Server/Headless-Läufe in mehreren Repos kollidieren sonst.
- **`blurb` ist `textContent`:** HTML-Markup (`<code>`) erscheint wörtlich —
  Ein-Zeiler als Klartext übernehmen.

## Done when

- [ ] `assets/lessons.js` existiert; jede getrackte Lesson steht genau einmal
      darin, jeder `path` existiert und hat die Form
      `unterricht/<lesson>/lesson.html`, jede `group`-ID steht in
      `lessonGroups`.
- [ ] `assets/nav.js` ist ab `(function () {` byte-identisch mit GRG-PMM;
      der Kopfkommentar nennt Repo und Herkunft.
- [ ] `assets/loader.js` lädt `lessons.js` vor `nav.js` (plus `site.js`,
      `tables.js` falls vorhanden, `github-pages-link.js`); jede Lesson-Seite
      lädt den Loader genau einmal; `pages.yml` veröffentlicht nur
      `index.html`, `assets` und `unterricht`.
- [ ] `index.html` ist eine Landing Page mit `#lesson-index`; die
      handgepflegte Lesson-Liste ist weg, Nicht-Lesson-Blöcke stehen noch.
- [ ] Der CSS-Block ab `Docs-Panels (#65)` bis Dateiende ist angehängt,
      an die Stellschrauben des Repos angepasst und enthält Print-Rücksetzer
      sowie `scrollbar-gutter: stable`.
- [ ] Die Browser-Prüfungen 1–12 sind bei 375 px und 1440 px, hell und
      dunkel sowie unter der Pages-Basis grün (keine Konsolenfehler, keine
      fehlgeschlagenen Requests).
- [ ] Deploy-Lauf ist grün, die Live-URL liefert Landing, `nav.js` und
      `lessons.js` mit HTTP 200, und `docs/ai/` ist nachgezogen
      (`knowledge-persistence`).
