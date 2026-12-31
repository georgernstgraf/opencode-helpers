# opencode-helpers

Reusable AI agent configuration templates for [opencode](https://opencode.ai) projects.

---

## 🇩🇪 Deutsch

### Über dieses Projekt

**opencode-helpers** ist eine zentrale Sammlung von wiederverwendbaren Skills, Kommandos und Konfigurationen für KI-gestützte Entwicklung mit opencode.

Das Repository richtet sich an:
- **Lehrerkollegen der HTL Spengergasse** — für Notengebung, Hausübungsgenerierung, Schularbeitserstellung und Issue-basiertes Arbeiten
- **Schüler** — die opencode in Projekten einsetzen und von fertigen Workflows profitieren
- **die internationale opencode-Community** — die Standard-Workflows sucht

Alle Skills und Kommandos werden von anderen Projekten mittels **symbolischer Links** eingebunden — kein Fork, kein Copy-Paste.

### 💡 Inspiration & Credits

Dieses Repository steht auf den Schultern dieser Ideen und Kanäle:

- **[Matt Pocock](https://www.mattpocock.com/)** — sein „Home Repo“-Pattern ist das Vorbild für dieses Repository: ein zentrales Repo als Heimat für Skills, Steuerungsdateien, Doku und Werkzeuge, von dem aus Agenten in den Arbeits-Repos starten. Seine Skills liegen unter [github.com/mattpocock/skills](https://github.com/mattpocock/skills).
- **[Lauren Tan (Poteto)](https://www.no.lol/)** — ihre Ideen zu Verifikation/Checks und zu Skills als Prozess haben Teile dieses Setups inspiriert.
- **[Better Stack](https://www.youtube.com/@BetterStack)** — ein sehenswerter Tech-Kanal auf YouTube.

### 🔍 Websuche — DeepSeek Search API + eigener SearXNG-Server

Die Suche hat eine **Provider-Kette**, die pro Host konfiguriert wird:
- **DeepSeek Search API** (primär, wo ein Key liegt) — strukturierte Treffer mit modelllesbarem `summary`, Publikationsdatum und Authority-Stufe
- **Selbstgehosteter [SearXNG](https://searx.graf.priv.at/)-Metasuchserver** als Fallback — Metasearch über Brave, Wikipedia, GitHub, Hacker News, ArXiv u.v.m., datenschutzfreundlich, keine Weitergabe an Google/Bing
- **Skill `deepseek-search`** (das einzige beworbene Such-Skill) mit dem MCP-Server `skills/deepseek-search/scripts/opencode-deepseek-search` → Tool `deepseek_search`
- **Ohne DeepSeek-Key** (z. B. auf Schul-Hosts) läuft die Kette rein über SearXNG — strukturell, nicht per Zufall; Keys liegen ausschließlich in Host-Overlays
- **Der `searxng`-Skill** bleibt als Backend-Handbuch (Engine-Kette, Instanz-Vertrag, Diagnose) und ist per `@searxng` ladbar, aber nicht mehr beworben
- **Parameter**: Trefferzahl (1–50), `need_content`, Sprache, Zeitfilter (day/week/month/year), `site:`/`after:`/`before:`-Operatoren; SearXNG-only: Kategorie, Engine-Auswahl, Paginierung, Safe Search

### 🛠 Utility-Skripte

- **`scripts/oc-models-report`** — tabellarischer Modellvergleich (`opencode models`): Fähigkeiten, Modalitäten, Preise, Kontext. Der Dump wird unter `~/.local/share/oc-models-report/` gecacht und automatisch erneuert, sobald er älter als 12 Stunden ist (`--refresh` erzwingt, `--file` parst einen gegebenen Dump). Aufruf: `oc-models-report [--provider ID] [--sort KEY] [-r] <substring> …` — Substring-Filter matchen provider/id/name/family sowie den gerenderten Kostenwert (z. B. `free`); `--provider` schränkt exakt (case-insensitive) auf einen Provider ein und ist kombinierbar (`--provider openrouter opus`), unbekannte Provider sind ein Fehler. `--sort KEY` ordnet die Treffer (Standard `model`; sonst `provider`, `in`, `out`, `cost`/`$`/`mtok`, `ctx`, `params`/`param`/`size`) aufsteigend, `-r`/`--reverse` kehrt um. Die `PARAM`-Spalte zeigt die Parameterzahl (`70B`, `397B/17B`, `~275B` bei Schätzung, `–` unbekannt) aus der kuratierten `scripts/model-params.json` (Override `--params PATH` oder `$OC_MODELS_REPORT_PARAMS`); `--params-missing` listet Modelle ohne Eintrag, `--sort params` sortiert Unbekannte ans Ende. Pflege über den repo-lokalen Skill `model-params` (via Symlink in `~/bin`).

### 🧩 Shell-Funktionen (`dotfiles/`)

`dotfiles/bash_functions.sh` ist die **gemeinsame, hostneutrale Quelle** der Shell-Funktionen und -Aliase (`oc*`, `su-*`, `git-acp`). Jede `~/.bash_aliases` sourct sie mit Guard direkt aus dem Clone (Pfad via `$HOME`, damit er für `georg` und `grafg` passt):

```sh
[ -f "$HOME/repos/georgernstgraf/opencode-helpers/dotfiles/bash_functions.sh" ] && \
  . "$HOME/repos/georgernstgraf/opencode-helpers/dotfiles/bash_functions.sh"
```

Host-Spezifisches (lokale Aliase, abweichende Ports) bleibt in der jeweiligen `~/.bash_aliases`; **keine Secrets** (Server-Passwörter aus `service.json`/pass). Updates verteilen sich über `git pull` im Clone.

### Struktur

```
opencode-helpers/
├── agents/              # Globale OpenCode-Agents (flache <name>.md)
├── commands/            # Slash-Kommandos (thin wrappers)
├── skills/              # Workflow-Skills (die eigentliche Logik)
├── hooks/               # Repo-Hooks (core.hooksPath hooks): Unit-Sync nach git pull; pre-push/post-merge planen einen verzögerten opencode-Restart (Opt-in: .git/opencode-Symlink)
├── docs/ai/             # Knowledge-Persistence-Dateien (OKF-Bundle)
├── scripts/             # Utility-Skripte (z.B. MCP-Server)
├── dotfiles/            # Gemeinsame Shell-Funktionen und systemd-Unit-Vorlagen (alle Hosts)
├── tests/               # Hermetische Tests (stdlib unittest, lokaler Mock)
├── .opencode/skills/    # Projekt-lokale Skills (model-params)
├── AGENTS.md            # Agents-Konfiguration (dieses Projekt)
├── AGENTS.global.md     # Globale Agent-Instruktionen (verlinkt als ~/.config/opencode/AGENTS.md)
├── AGENTS.template.md   # Vorlage für andere Projekte
├── IAM.md               # Entwickler-Identität & Präferenzen
└── opencode.json        # MCP-Server-Konfiguration
```

### Agents

Globale Agents sind ebenfalls hier versioniert (`agents/`), verlinkt via
`~/.config/opencode/agents` — analog zur Skills-Symlink-Kette. Jede Agent-
Definition ist eine flache `agents/<name>.md` (Dateiname = Agent-Name).

| Agent | Beschreibung | Modell |
|-------|-------------|--------|
| `issue-janitor` | Wöchentlicher Issue-Hausmeister für `georgernstgraf/polished-recognition`: schließt owner-verdict- und reporter-verdict-Issues, die 30 Tage ohne Beschwerde stale sind, und tut sonst gar nichts. Außerhalb seines eigenen Gedächtnisses ist er read-only. | `deepseek/deepseek-flash#high` |
| `issue-labeler` | Täglicher Issue-Triage-Lauf für ein GitHub-Repo: triagiert nur Meilenstein-freie, label-freie Tickets (Skip bei schmutzigem Klon), führt Phase 1 der Issue-Pipeline (Planer, Frage-Sieb, ggf. Plan-Review) aus und vergibt die Labels `ready to ride on` oder `open questions`. Implementiert nicht, committet nicht, schließt nie. | `deepseek/deepseek-flash#high` |
| `issue-planner` | Issue-Pipeline Phase 1–2: liest Onboarding, Issue und Code und schreibt einen umsetzbaren Plan mit Checkliste, offenen Fragen und Abschlussbedingung. Schreibt nur die Plan-Datei, nie das Repository. | `deepseek/deepseek-flash#high` |
| `issue-reviewer` | Issue-Pipeline Phase 2 und 4: unabhängiger Plan- und Code-Review sowie Frage-Sieb mit festem JSON-Verdikt. Prüft jede Aussage selbst am Repository; nur belegte, wesentliche Mängel sind `blocking`; arbeitet read-only. | `zai-coding-plan/glm-5.4#high` |
| `issue-worker` | Issue-Pipeline Phase 3–4: setzt einen freigegebenen Plan in grünen, issue-verknüpften Commits um und beseitigt Einwände des Code-Reviews. Schließt das Issue nie selbst. | `deepseek/deepseek-flash#high` |
| `lehrplan-annotator` | Autorenschaft der Erläuterungs-Ebene (KM-Überblicke, Lernziel-/Lehrstoff-Erläuterungen als Blockquote-Annotationen) für österreichische HTL-Lehrplan-Extrakte nach den Qualitätskriterien des `lehrplan`-Skills. Der wörtliche Gesetzestext bleibt unangetastet. | `cortecs/glm-5.3#high` |

### Kommandos

Slash-Kommandos sind **dateibasiert** versioniert (`commands/<name>.md`) und
global via `~/.config/opencode/commands` verlinkt — dieselbe Symlink-Kette wie
`skills` und `agents`:

```bash
ln -s /pfad/zu/opencode-helpers/commands ~/.config/opencode/commands
```

Der Body der Datei ist der Prompt-Template, `description` steht im
Frontmatter. **Keine Inline-Templates in `opencode.json`** für Kommandos, die
hier versioniert sind: zwei Quellen driften garantiert auseinander (genau das
passierte mit `/tmpissue`, bis es in #138 entkoppelt wurde).

| Kommando | Beschreibung |
|----------|-------------|
| `/implement` | Setzt den soeben im Dialog ausgehandelten Plan per Subagenten-Wellen um — ohne ihn neu zu erfinden und ohne selbst Code zu schreiben. Die Session bleibt Orchestrator, prüft jede Welle und macht den Post-Flight-Sweep. Das Muster liefert der `orchestration`-Skill. |
| `/improve` | Analysiert `commands/` und `skills/*/SKILL.md` read-only auf Inkonsistenzen, Redundanzen, veraltete Referenzen und strukturelle Probleme. Gibt einen strukturierten Bericht aus und ändert keine Dateien. |
| `/issue [N]` | Führt GitHub-Issue N durch die `issue-pipeline` (Planung mit dem Nutzer, unabhängiger Plan-Review, Implementierung, Code-Review, Abschluss). Das Issue wird per Nummer oder Beschreibung benannt („the flaky audio test“); ohne Argument listet der Befehl die offenen Issues des Repos zur Auswahl. |
| `/knowledge-assess` | Bewertet Knowledge-Check-Abgaben (Ankreuzfelder) und Praxisabgaben (Ordner-Abgaben, z. B. Net.FX) im privaten `<subject>-T`-Repo und committet/pusht die Ausgaben dort. WÜ: `vacuum.db` im CWD Pflicht; Praxisabgabe: Lauf-Ordner → früherer Kohorten-Lauf-Ordner (read-only) → LDAP → STOP. Nutzt den `knowledge-assessment`-Skill; erzeugt `GRADINGS.md`, `CLASS.md`, `<name>_grading.md`, `<name>_points.json`, `EMAIL.json`, `noten.tsv`. |
| `/knowledge-exam <klasse> <wochen> <prüfungsdatum> [mc] [frei]` | Generiert eine deutsche Mini-Schularbeit samt Lösungen aus der Git-Historie der Klasse. Das Prüfungsdatum ist Pflicht; MC- und Freitext-Anzahl sind optional (Standard 10/3). Dateien landen im Klassenordner und werden nicht committet. |
| `/knowledge-persist` | Persistiert das Session-Wissen in die `docs/ai/`-Dateien als OKF-Bundle. Nutzt den `knowledge-persistence`-Skill und committet/pusht die Wissensdateien mit Issue-Referenz. |
| `/nextprompt` | Führt `aitranscribe -q` aus und behandelt die Ausgabe als nächste Anweisung. |
| `/stundenwiederholung` | Verwandelt das Audio-Transkript `/tmp/issue.md` nach einer Stunde in eine `README.md`-Zusammenfassung im Tagesordner. Archiviert das Transkript, legt ein Issue an und committet die Zusammenfassung. |
| `/tmpissue` | Erstellt ein GitHub-Issue aus `/tmp/issue.md` nach dem `issue-workflow`-Skill (Duplicate Check, Sub-Issue-Link) und löscht die Datei danach. |

### Skills im Überblick

| Skill | Beschreibung | Aufruf |
|-------|-------------|--------|
| `code-review` | Prüft Änderungen seit einem Fixpunkt entlang zwei Achsen: Standards (folgt der Code den dokumentierten Konventionen?) und Spec (deckt die Änderung das Issue/den Spec?). Läuft als parallele Sub-Agenten und berichtet beide Achsen nebeneinander. | Automatisch (model-invoked) |
| `codebase-audit` | Einmalige, interaktive Analyse eines ganzen Codebases über vier Achsen: Security in-depth, Struktur/Schichten, Kopplung/Verschränkung, Architektur/Deep Modules. Parallele Sub-Agenten, interaktive Steuerung, am Ende ein Epic mit formal verlinkten Sub-Issues. | Versteckt — Sprachmuster „audit the codebase“ / `@codebase-audit` |
| `create-lesson` | Richtet zu einem Kompetenzmodul oder Thema eine kohortenagnostische Lesson als self-contained HTML ein (Lektion und Präsentation in einem, Lernquizzes, drei Aufgaben, beamer-tauglich). Legt sie als Prepared Lesson in `unterricht/<PREFIX>-<NN>-<slug>/` ab und trägt sie im selben Commit ins Lesson-Manifest bzw. den Navigator ein. | Sprachsteuerung: „Lektion bauen/erstellen“, „Unterrichtseinheit ausarbeiten“ |
| `deepseek-search` | Haus-Websuche über die DeepSeek Search API mit Fallback auf die selbstgehostete SearXNG-Instanz; auf Hosts ohne DeepSeek-Key läuft sie rein über SearXNG. Liefert strukturierte Treffer mit `summary`, Datum und Authority-Stufe. | Automatisch via `available_skills` geladen (kein Befehl nötig) |
| `domain-modeling` | Baut und schärft das Domänenmodell eines Projekts: Glossar, `CONTEXT.md` und ADRs. Wird bei Gesprächen über Codebase-Terminologie oder Domänenentscheidungen aktiv. | Automatisch (model-invoked) |
| `fork-policy` | Erzwingt die Clean-Main-Branch-Policy auf Forks mit mehreren Remotes: Feature-Branch statt Commits auf `main`, Prüfung vor Commits und beim Start/Ende von Issue-Arbeit. Für Repos mit nur einem Remote gilt weiterhin trunk-based auf `main`. | On-Demand Skill-Aufruf |
| `full-sync` | Voll-Sync-Routine: pullt alle Arbeits-Repos, lässt den Agenten über uncommittete Änderungen und Pushes entscheiden und bringt danach den Host auf Stand — `apt update/upgrade`, Neustart von `opencode.service` und den Telegram-Bots, Reboot wenn nötig. Für ein einzelnes Repo genügt ein `git pull`. | Sprachsteuerung: „full sync“, „repo sync“, „morning sync“, „Tagesstart“ |
| `grading-shared` | Gemeinsame Konfiguration und Protokolle für alle Grading-Workflows: Adressstil, E-Mail-Formeln, DB-Lookup, Bulk-Konkurrenz, Noten-TSV sowie beide Verifikations-Gates (`verify-knowledge-points.py`/`verify-practice-points.py`). Wird von den Grading-Skills referenziert. | Referenziert von anderen Skills |
| `grill-me` | Rücksichtsloses, stateless Interview zum Schärfen eines Plans oder Designs. Der „grill“-Skill für einzelne Fragen und Entscheidungen ohne Doku-Schreibschritt. | Versteckt — Sprachmuster „grill me“, „grill this plan“ |
| `grill-with-docs` | Wie `grill-me`, baut während des Interviews zusätzlich `CONTEXT.md` und ADRs auf. Für Codebasen gedacht, deren Domain-Wissen mitwachsen soll. | Versteckt — Sprachsteuerung |
| `grilling` | Die wiederverwendbare Interview-Schleife hinter `grill-me` und `grill-with-docs`: stellt eine Frage nach der anderen und gräbt nach, bis der Plan trägt. | Automatisch (model-invoked) |
| `handoff` | Verdichtet die aktuelle Konversation in ein Handoff-Dokument für den nächsten Agenten. Für Wissenspersistenz in `docs/ai/` ist `knowledge-persistence` zuständig. | Versteckt — Sprachmuster „handoff“, „übergib das an die nächste Session“ |
| `homework` | Generiert pro Unterrichtsstunde eine `Aufgabe.md` aus der Git-Historie der Klasse und dem Unterrichtsmaterial und hält die Aufgabenliste im Kohorten-README aktuell. Für Bewertungen und Prüfungen gibt es eigene Skills. | Sprachsteuerung: „generate homework“, „Aufgabe generieren“ |
| `issue-pipeline` | Führt ein GitHub-Issue durch die volle Pipeline: Planung mit dem Nutzer, unabhängiger Plan-Review, Implementierung durch Sub-Agenten, Code-Review und Abschluss — ab dem gesetzten Plan autonom. Die Hauptsession bleibt Orchestrator; der Reviewer kommt aus einer anderen Modellfamilie. | `/issue <N|Beschreibung>` |
| `issue-triage` | Täglicher, unbeaufsichtigter Triage-Lauf: plant neue GitHub-Tickets — nur ohne Milestone und ohne Label; Skip bei schmutzigem Klon (Guard vor dem Agent-Start) — mit Planner, Frage-Sieb und autonomem Plan-Review, postet genau einen Marker-Plan-Kommentar und labelt `ready to ride on` oder `open questions`. Setzt nichts um und schließt nie. | Tages-Automation oder Sprachsteuerung: „issue triage“, „täglicher Triage-Lauf“, „Issues labeln“ |
| `issue-workflow` | Issue-Bewusstsein als Dauerzustand: proaktives Commit/Push grüner, issue-verknüpfter Änderungen auf den Trunk, Abschluss-Kriterien, Sub-Issue-Regeln und Pflicht-Duplicate-Check vor jeder Issue-Anlage. Die Sprachmuster sind manuelle Overrides. | Dauerzustand + Sprachsteuerung: „issue start/commit/finish“ |
| `knowledge-assessment` | Bewertet deutsche Knowledge-Check-Abgaben (Ankreuzfelder, `verify-knowledge-points.py`) und Praxisabgaben (Ordner-Abgaben, `verify-practice-points.py`, z. B. Net.FX-Praxistests) und erstellt Berichte sowie E-Mail-Payloads. Für das Schreiben der Prüfung selbst ist `knowledge-exam` zuständig. | `/knowledge-assess` / „bewerte die Wissensüberprüfung“ / „Praxistest bewerten“ |
| `knowledge-exam` | Generiert deutsche Knowledge-Check-Prüfungen und Lösungsdateien aus dem tatsächlich unterrichteten Stoff (Git-Historie + WebUntis Lehrstoff). LaTeX-PLFs aus dem Aufgabenpool baut `plf-bauen`. | `/knowledge-exam` / „Wissensüberprüfung erstellen“ |
| `knowledge-persistence` | Persistiert Session-Kontext in die strukturierten `docs/ai/`-Wissensdateien (OKF-Bundle) und committet/pusht sie am Ende. Läuft an Checkpoints oder wenn eine Beobachtung `docs/ai/` oder `AGENTS.md` widerspricht. | Sprachsteuerung: „remember“, „merk dir das“, „save context“ |
| `lehrplan` | Richtet österreichische HTL-Unterrichts-Repositorien ein und pflegt sie: RIS-Lehrplanmaterial inkl. Novellen-Check beschaffen, Lehrplan eines Gegenstands mit Erläuterung pro Lernziel extrahieren, Semesterpläne interaktiv entwerfen. | Sprachsteuerung: „Lehrplan“, „RIS sync“, „Lehrplan extrahieren“ |
| `lernplattform` | Setzt die Lernplattform eines Unterrichts-Repos auf und rollt die Docs-Seitenleisten aus: Lesson-Manifest `assets/lessons.js`, Klapppanels für Navigation und In-Page-TOC (`assets/nav.js`), Landing Page mit `#lesson-index`, Deploy über `pages.yml`. Referenz ist GRG-PMM; Lesson-Inhalte baut `create-lesson`. | Sprachsteuerung: „Lernplattform aufsetzen“, „Docs-Seitenleisten ausrollen“ |
| `orchestration` | Koordiniert große, sitzungsübergreifende Arbeit als reiner Orchestrator: Zerlegung in Sub-Issues, Delegation an Sub-Agenten hinter einem harten Verifikations-Gate. Für eine einzelne fokussierte Änderung nicht gedacht. | Sprachsteuerung: „orchestrate this“, „split this into sub-issues“ |
| `plf-bauen` | Baut eine schriftliche Leistungsüberprüfung (PLF) in LaTeX aus dem Aufgabenpool eines Lehrplan-Repos zusammen: Stoffabgrenzung, Variantenwahl, Gruppen A/B als Zwillinge derselben Variantenfamilie, Punktesatz, Lösungsschlüssel, Build und Prüfer. Für Markdown-Wissensüberprüfungen gibt es `knowledge-exam`. | Sprachsteuerung: „PLF bauen“, „Prüfung aus dem Aufgabenpool“ |
| `projectgrade` | Bewertet Schüler-Projekt-Repos ganzheitlich anhand von Git-Commits, GitHub-Issues und Pull Requests. Für einzelne Hausübungen ist `repograde` zuständig. | Sprachsteuerung: „projectgrade“, „bewerte das Projekt“ |
| `protokoll` | Bereinigt ein Whisper-Meeting-Transkript in-place zu einem Protokoll aus Extrakt und Verlauf. | Versteckt — Sprachmuster „protokoll“, „Protokoll erstellen“ |
| `repograde` | Benotet Schüler-Repos einzeln oder im Bulk, optional mit Datumsfilter. Für Projekt-Repos mit Issues und PRs gibt es `projectgrade`. | Sprachsteuerung: „repograde“, „bewerte die Abgaben“ |
| `searxng` | Backend-Handbuch der selbstgehosteten SearXNG-Engine-Kette: Instanz-Vertrag, Engine-Tiers, Envelope-Diagnose. Nicht beworben; dient der Diagnose von Engine- oder Instanzfehlern. | Versteckt — per `@searxng` ladbar |
| `session-context` | MCP-Server für OpenCode-Session-Telemetrie (`sessions`): Context-Fill (Tokens, Limit, Prozent, Headroom) und API-Nutzung/Kosten pro Session. Die Issue-Pipeline nutzt das zur Entscheidung, ob eine Subagenten-Session wiederverwendet oder neu gestartet wird. Einziges mutierendes Tool ist `compact`: Es kompaktiert eine idle Session, wartet das Ende ab und liefert eine gekennzeichnete Schätzung des neuen Fills. | Versteckt — MCP-Tools werden direkt aufgerufen |
| `sync-upstream-skills` | Transplantiert die eigenen Skills nach einem `git pull` erneut aus dem mattpocock-Upstream und übernimmt Content-Änderungen unter Erhalt des opencode-nativen Frontmatters. Prüft außerdem auf Duplikatnamen und dangling Cross-References. | Versteckt — Sprachmuster „sync skills“ |
| `teach` | Mehrsession-Lern-Workspace, der dem Nutzer ein neues Skill oder Konzept beibringt — mit Lektionen, Referenzen und Lernjournal. | Versteckt — Sprachmuster „teach me …“ |
| `to-questionnaire` | Verwandelt eine Entscheidung, die man nicht selbst beantworten kann, in einen Fragebogen, den jemand anderes ausfüllt. | Versteckt — Sprachsteuerung |
| `wait-what` | Stoppt, wenn die letzte Antwort nicht angekommen ist, und erklärt sie neu. Für Korrekturen von Fehlern ist es nicht gedacht — es geht um Verständnis. | Versteckt — Sprachmuster „wait what“, „nochmal“, „versteh ich nicht“ |
| `writing-for-agents` | Handwerk für Dokumente, die Agenten lesen: Skills, `AGENTS.md`/`CLAUDE.md`, Context-Pointer und Dokumente, die Agenten nicht zuverlässig befolgen. Nicht für menschenlesbare Prosa wie READMEs. | Sprachsteuerung |

### Transplantierte Skills & Single-Source-Regel

Sechs Skills (`grill-me`, `grilling`, `grill-with-docs`, `domain-modeling`, `teach`, `code-review`) wurden aus [mattpocock/skills](https://github.com/mattpocock/skills) transplantiert und mit opencode-nativem Frontmatter versehen (Claude-spezifisches `disable-model-invocation` wird zu `metadata.opencode/autoinvoke: false` oder weggelassen — `slash: true` ist in OpenCode 2 wirkungslos; `license: MIT` für Attribution). Upstream-Provenienz steht in `skills/sync-upstream-skills/mapping.json`.

**Single-Source-Regel:** Dieses Repo ist die einzige globale Skill-Quelle (verlinkt via `~/.config/opencode/skills`). Matts Repo (`~/repos/mattpocock/skills`) ist **pull-only** — nie live verlinkt, nie in der opencode-`skills`-Array-Konfiguration. Kein `~/.opencode/skills`-Symlink (cwd-abhängig und nicht v2-stabil). So gibt es pro Skill-Namen genau eine Quelle, Kollisionen sind strukturell ausgeschlossen.

**Sync-Ritual:** `git -C ~/repos/mattpocock/skills pull`, dann den `sync-upstream-skills`-Skill ausführen. Er übernimmt upstream Content-Änderungen, erhält das opencode-Frontmatter, prüft auf Duplikatnamen und dangling Cross-References.

### Identität & Präferenzen (`IAM.md`)

Die Datei [`IAM.md`](IAM.md) beschreibt die Entwickler-Identität (Name, Technologie-Stack, Lehrfächer) sowie Kommunikationspräferenzen. Sie wird vom opencode-Agenten automatisch beim Start eingelesen und hilft, Antworten konsistent an die Bedürfnisse des Entwicklers anzupassen.

### Natural Language Workflows (keine Slash-Kommandos)

Diese Workflows haben **keine eigenen Slash-Kommandos**. Der Agent erkennt sie an natürlichen Sprachmustern:

**Issue Workflow:**
- Gilt **dauerhaft**: Der Agent arbeitet stets unter einem Issue, committet und pusht proaktiv (grüne Commits, `(#N)`-Referenz) und schließt das Issue bei erfüllten Kriterien (siehe `AGENTS.global.md`).
- Die Sprachmuster sind **manuelle Overrides**:
- *"issue start"*, *"start issue"*, *"begin issue"*, *"neues issue"*, *"ich arbeite an"* → start
- *"issue commit"*, *"commit issue"*, *"speichere issue"*, *"checkpoint"* → commit
- *"issue commit and push"*, *"finish issue"*, *"issue done"*, *"issue fertig"*, *"schließe issue"* → finish

**Knowledge Persistence:**
- *"remember"*, *"merke dir"*, *"don't forget"*, *"behalte das im Kopf"*, *"merk dir das"* → persistieren
- *"save context"*, *"persist knowledge"* → persistieren

**Unterricht:**
- *"Unterricht"*, *"Vorbereitung prüfen"* → Task A: Gegenstand identifizieren
- *"Lehrplan auf Novellen prüfen"*, *"RIS sync"*, *"Gesetzesstand prüfen"* → Task B: RIS-Sync
- *"Lehrplan extrahieren"*, *"Jahrespläne neu ziehen"* → Task C: Extraktion

### Installation

#### Globales Home-Setup (`~/.config/opencode`)

Die empfohlene Installation für einen Arbeitsrechner verlinkt Skills, Agents,
Commands und Scripts aus dem Clone nach `~/.config/opencode` — dieselbe
Symlink-Kette, die auch dieses Repo auf seinen Hosts nutzt:

```bash
# Skills, Agents, Commands und Scripts global verlinken
ln -s /pfad/zu/opencode-helpers/skills   ~/.config/opencode/skills
ln -s /pfad/zu/opencode-helpers/agents   ~/.config/opencode/agents
ln -s /pfad/zu/opencode-helpers/commands ~/.config/opencode/commands
ln -s /pfad/zu/opencode-helpers/scripts  ~/.config/opencode/scripts

# Globale Agent-Instruktionen (AGENTS.global.md, nicht die Projekt-AGENTS.md)
ln -s /pfad/zu/opencode-helpers/AGENTS.global.md ~/.config/opencode/AGENTS.md

# Optional: Modellreport in den PATH
ln -s /pfad/zu/opencode-helpers/scripts/oc-models-report ~/bin/oc-models-report

# Optional: Shell-Funktionen in ~/.bash_aliases einbinden (siehe Abschnitt oben)
```

Hinweis zum `agents/`-Verzeichnis: Es darf nur flache `<name>.md`-Dateien
enthalten — jede zusätzliche `.md` (z. B. ein README) würde als Phantom-Agent
geladen.

#### Projekt-Setup

Für ein einzelnes Zielprojekt reicht ein Teil der Kette:

1. **opencode-helpers klonen oder als Submodul einbinden:**
   ```bash
   git clone https://github.com/georgernstgraf/opencode-helpers.git
   # oder als Submodul:
   git submodule add https://github.com/georgernstgraf/opencode-helpers.git .opencode-helpers
   ```

2. **Symbolische Links im Zielprojekt anlegen:**
   ```bash
   # Skills (alle Agenten-Workflows)
   ln -s /pfad/zu/opencode-helpers/skills skills

   # Kommandos (Slash-Befehle)
   ln -s /pfad/zu/opencode-helpers/commands commands

   # Optional: Globale Agents auch projektlokal bereitstellen
   ln -s /pfad/zu/opencode-helpers/agents agents

   # Knowledge Persistence (docs/ai/ Vorlage)
   cp -r /pfad/zu/opencode-helpers/docs/ai docs/ai

   # AGENTS.md (Onboarding-Template verwenden)
   cp /pfad/zu/opencode-helpers/AGENTS.template.md AGENTS.md
   ```

3. **`AGENTS.md` anpassen:** Platzhalter ausfüllen (`<PROJECT_NAME>`, `<OWNER>`, etc.)

4. **In opencode `/init` ausführen:** Der Agent liest `AGENTS.md`, erkennt die Skill-Trigger und richtet den Rest ein.

#### Optionale Extras

- **Repo-Hooks:** `git config core.hooksPath hooks` aktiviert den Unit-Sync nach
  `git pull` (Details in [`dotfiles/README.md`](dotfiles/README.md) und
  [`dotfiles/systemd/user/README.md`](dotfiles/systemd/user/README.md)). Ein
  Symlink `.git/opencode` → `~/.opencode/bin/opencode` aktiviert zusätzlich den
  verzögerten Neustart von `opencode.service` nach einem Pull mit Inkommenden.
  Beides ist clone-lokaler Zustand und nach einem Neuklonen neu zu setzen.
- **Shell-Funktionen:** `dotfiles/bash_functions.sh` wird wie oben beschrieben
  aus `~/.bash_aliases` gesourct.

### Knowledge Persistence (`docs/ai/`)

Das `docs/ai/`-Verzeichnis erhält Session-Kontext über mehrere KI-Sitzungen hinweg:

| Datei | Zweck | Änderungsmodus |
|-------|-------|---------------|
| `HANDOFF.md` | Offene Aufgaben für nächste Session | Überschreiben |
| `CONVENTIONS.md` | Laufende Regeln und Patterns | Anhängen |
| `DECISIONS.md` | Architekturentscheidungen mit Begründung | Anhängen |
| `ARCHITECTURE.md` | Strukturelle Karte des Systems | Überschreiben |
| `PITFALLS.md` | Gelernte Lektionen und Fallstricke | Anhängen |
| `DOMAIN.md` | Geschäftslogik und Domänenregeln | Anhängen |
| `STATE.md` | Aktueller Projektstatus | Überschreiben |

---

## 🇬🇧 English

### About

**opencode-helpers** is a central collection of reusable skills, commands, and configurations for AI-assisted development with [opencode](https://opencode.ai).

Target audience:
- **Teachers at HTL Spengergasse** — for grading, homework generation, exam creation, and issue-based workflows
- **Students** — using opencode in projects who benefit from ready-made workflows
- **The international opencode community** — looking for standardized agent workflows

All skills and commands are consumed by other projects via **symbolic links** — no forking, no copy-paste.

### 💡 Inspiration & Credits

This repository builds on these ideas and channels:

- **[Matt Pocock](https://www.mattpocock.com/)** — his "Home Repo" pattern is the model for this repository: a central repo as home for skills, control files, docs, and tools from which agents start in the working repos. His skills live at [github.com/mattpocock/skills](https://github.com/mattpocock/skills).
- **[Lauren Tan (Poteto)](https://www.no.lol/)** — her ideas about verification/checks and about skills as process inspired parts of this setup.
- **[Better Stack](https://www.youtube.com/@BetterStack)** — a tech channel on YouTube worth following.

### 🔍 Web Search — DeepSeek Search API + Self-Hosted SearXNG

Search is a **provider chain** configured per host:
- **DeepSeek Search API** (primary where a key is present) — structured hits with a model-readable `summary`, publication date and authority tier
- **Self-hosted [SearXNG](https://searx.graf.priv.at/) metasearch** as the fallback — Brave, Wikipedia, GitHub, Hacker News, ArXiv and more, privacy-friendly, nothing sent to Google/Bing
- **Skill `deepseek-search`** (the only advertised search skill) with the MCP server `skills/deepseek-search/scripts/opencode-deepseek-search` → tool `deepseek_search`
- **Without a DeepSeek key** (e.g. on school hosts) the chain runs on SearXNG only — structurally, not by accident; keys live exclusively in host overlays
- The **`searxng` skill** remains as the backend manual (engine chain, instance contract, diagnostics), loadable via `@searxng` but no longer advertised
- **Parameters**: result count (1–50), `need_content`, language, time filter (day/week/month/year), `site:`/`after:`/`before:` operators; SearXNG-only: category, engine selection, pagination, safe search

### 🛠 Utility Scripts

- **`scripts/oc-models-report`** — tabular model comparison (`opencode models`): capabilities, modalities, pricing, context. The dump is cached under `~/.local/share/oc-models-report/` and auto-regenerated when older than 12 hours (`--refresh` forces it, `--file` parses a given dump). Usage: `oc-models-report [--provider ID] [--sort KEY] [-r] <substring> …` — substrings match provider/id/name/family plus the rendered cost value (e.g. `free`); `--provider` restricts exactly (case-insensitive) to one provider and combines (`--provider openrouter opus`), unknown providers are an error. `--sort KEY` orders the hits (default `model`; also `provider`, `in`, `out`, `cost`/`$`/`mtok`, `ctx`, `params`/`param`/`size`) ascending, `-r`/`--reverse` flips that. The `PARAM` column shows the parameter count (`70B`, `397B/17B`, `~275B` when estimated, `–` unknown) from the curated `scripts/model-params.json` (override `--params PATH` or `$OC_MODELS_REPORT_PARAMS`); `--params-missing` lists models without an entry and `--sort params` sorts unknowns last. Maintained via the repo-local `model-params` skill (via symlink in `~/bin`).

### 🧩 Shell Functions (`dotfiles/`)

`dotfiles/bash_functions.sh` is the **shared, host-neutral source** of the shell functions and aliases (`oc*`, `su-*`, `git-acp`). Every `~/.bash_aliases` sources it with a guard straight from the clone (path via `$HOME`, so it fits both `georg` and `grafg`):

```sh
[ -f "$HOME/repos/georgernstgraf/opencode-helpers/dotfiles/bash_functions.sh" ] && \
  . "$HOME/repos/georgernstgraf/opencode-helpers/dotfiles/bash_functions.sh"
```

Host-specific bits (local aliases, different ports) stay in the respective `~/.bash_aliases`; **no secrets** (server passwords come from `service.json`/pass). Updates propagate via `git pull` in the clone.

### Structure

```
opencode-helpers/
├── agents/              # Global opencode agents (flat <name>.md)
├── commands/            # Slash commands (thin wrappers)
├── skills/              # Workflow skills (actual logic)
├── hooks/               # Repo hooks (core.hooksPath hooks): unit sync after git pull; pre-push/post-merge schedule a delayed opencode restart (opt-in: .git/opencode symlink)
├── docs/ai/             # Knowledge persistence files (OKF bundle)
├── scripts/             # Utility scripts (e.g., MCP server)
├── dotfiles/            # Shared shell functions and systemd unit templates (all hosts)
├── tests/               # Hermetic tests (stdlib unittest, local mock)
├── .opencode/skills/    # Project-local skills (model-params)
├── AGENTS.md            # Agent config (this project)
├── AGENTS.global.md     # Global agent instructions (linked as ~/.config/opencode/AGENTS.md)
├── AGENTS.template.md   # Template for other projects
├── IAM.md               # Developer identity & preferences
└── opencode.json        # MCP server configuration
```

### Agents

Global agents are versioned here (`agents/`), linked via
`~/.config/opencode/agents` — mirroring the skills symlink chain. Each agent
is a flat `agents/<name>.md` file (filename = agent name).

| Agent | Description | Model |
|-------|-------------|-------|
| `issue-janitor` | Weekly issue housekeeping for `georgernstgraf/polished-recognition`: closes owner-verdict and reporter-verdict issues that are stale for 30 days without a complaint, and does nothing else. It is read-only outside its own memory. | `deepseek/deepseek-flash#high` |
| `issue-labeler` | Daily issue triage run for a GitHub repo: triages only milestone-free, label-free tickets (skips on a dirty clone), runs phase 1 of the issue pipeline (planner, question sieve, optional plan review) and assigns the `ready to ride on` or `open questions` label. It never implements, commits or closes. | `deepseek/deepseek-flash#high` |
| `issue-planner` | Issue pipeline, phases 1–2: reads the onboarding files, the issue and the code and writes an actionable plan with a checklist, open questions and a closing condition. It writes only the plan file, never the repository. | `deepseek/deepseek-flash#high` |
| `issue-reviewer` | Issue pipeline, phases 2 and 4: independent plan and code review plus the question sieve, with a fixed JSON verdict. It checks every claim itself at the repository; only evidenced, essential findings are `blocking`; it works read-only. | `zai-coding-plan/glm-5.4#high` |
| `issue-worker` | Issue pipeline, phases 3–4: implements an approved plan in green, issue-linked commits and resolves code-review objections. It never closes the issue itself. | `deepseek/deepseek-flash#high` |
| `lehrplan-annotator` | Authors the Erläuterungs-Ebene (KM overviews, learning-objective and curriculum-text explanations as blockquote annotations) for Austrian HTL curriculum extracts per the `lehrplan` skill's quality criteria. The verbatim legal text stays untouched. | `cortecs/glm-5.3#high` |

### Commands

Slash commands are versioned as **files** (`commands/<name>.md`) and linked
globally via `~/.config/opencode/commands` — the same symlink chain as `skills`
and `agents`:

```bash
ln -s /path/to/opencode-helpers/commands ~/.config/opencode/commands
```

The file body is the prompt template, `description` lives in the frontmatter.
**No inline templates in `opencode.json`** for commands that are versioned
here: two sources always drift apart (exactly what happened to `/tmpissue`
until it was decoupled in #138).

| Command | Description |
|---------|-------------|
| `/implement` | Implements the plan just negotiated in this conversation in sub-agent waves — without reinventing it and without writing code itself. The session stays orchestrator, verifies every wave and runs the post-flight sweep. The `orchestration` skill provides the pattern. |
| `/improve` | Analyzes `commands/` and `skills/*/SKILL.md` read-only for inconsistencies, redundancies, stale references and structural problems. Prints a structured report and edits no files. |
| `/issue [N]` | Runs GitHub issue N through the `issue-pipeline` (planning with the user, independent plan review, implementation, code review, close). The issue is named by number or by description ("the flaky audio test"); without an argument it lists the open issues of the repo to pick from. |
| `/knowledge-assess` | Assesses knowledge-check (checkbox) and practical submissions (folder submissions, e.g. Net.FX Praxisabgabe) in the private `<subject>-T` repo and commits/pushes the outputs there. WÜ: `vacuum.db` required in the CWD; Praxisabgabe: run folder → earlier cohort run folder (read-only) → LDAP → STOP. Uses the `knowledge-assessment` skill; produces `GRADINGS.md`, `CLASS.md`, `<name>_grading.md`, `<name>_points.json`, `EMAIL.json`, `noten.tsv`. |
| `/knowledge-exam <class> <weeks> <exam-date> [mc] [free]` | Generates a German mini-exam plus solutions from the class Git history. The exam date is mandatory; MC and free-text counts are optional (default 10/3). Files land in the class folder and are not committed. |
| `/knowledge-persist` | Persists the session knowledge into the `docs/ai/` files as an OKF bundle. Uses the `knowledge-persistence` skill and commits/pushes the knowledge files with the issue reference. |
| `/nextprompt` | Runs `aitranscribe -q` and treats the output as the next instruction. |
| `/stundenwiederholung` | Turns the audio transcript `/tmp/issue.md` into a `README.md` recap in the lesson's day folder. Archives the transcript, files an issue and commits the recap. |
| `/tmpissue` | Creates a GitHub issue from `/tmp/issue.md` following the `issue-workflow` skill (duplicate check, sub-issue link) and deletes the file afterwards. |

### Skill Overview

| Skill | Description | Invocation |
|-------|-------------|------------|
| `code-review` | Reviews changes since a fixed point along two axes: Standards (does the code follow the documented conventions?) and Spec (does the change match the issue/spec?). Runs both reviews as parallel sub-agents and reports them side by side. | Automatic (model-invoked) |
| `codebase-audit` | One-shot, interactive whole-codebase assessment across four axes: security in depth, structure/layers, coupling/entanglement, architecture/deep modules. Parallel sub-agents, interactive steering, ending in one epic with formally linked sub-issues. | Hidden — natural language "audit the codebase" / `@codebase-audit` |
| `create-lesson` | Builds a cohort-agnostic lesson for a competence module or topic as self-contained HTML (lesson and presentation in one, learning quizzes, three tasks, beamer-ready). Stores it as a prepared lesson in `unterricht/<PREFIX>-<NN>-<slug>/` and registers it in the same commit in the lesson manifest or navigator. | Natural language: "Lektion bauen/erstellen", "Unterrichtseinheit ausarbeiten" |
| `deepseek-search` | House web search via the DeepSeek Search API with fallback to the self-hosted SearXNG instance; on hosts without a DeepSeek key it runs SearXNG only. Returns structured hits with `summary`, date and authority tier. | Loaded automatically via `available_skills` (no command needed) |
| `domain-modeling` | Builds and sharpens a project's domain model: glossary, `CONTEXT.md` and ADRs. Kicks in when discussing codebase terminology or domain decisions. | Automatic (model-invoked) |
| `fork-policy` | Enforces the clean-main branch policy on forks with more than one remote: feature branch instead of commits on `main`, checked before commits and when starting/finishing issue work. Single-remote repos still commit trunk-based on `main`. | On-demand skill invocation |
| `full-sync` | Full sync routine: pulls all working repos, lets the agent decide what uncommitted work to commit and push, then brings the host up to date — `apt update/upgrade`, restart of `opencode.service` and the Telegram bots, reboot when required. For a single repo a plain `git pull` is enough. | Natural language: "full sync", "repo sync", "morning sync", "Tagesstart" |
| `grading-shared` | Shared configuration and protocols for all grading workflows: address style, email formulas, DB lookup, bulk concurrency, Noten-TSV and both verification gates (`verify-knowledge-points.py`/`verify-practice-points.py`). Referenced by the grading skills. | Referenced by other skills |
| `grill-me` | Relentless, stateless interview to sharpen a plan or design. The "grill" skill for individual questions and decisions without the doc-writing step. | Hidden — natural language "grill me", "grill this plan" |
| `grill-with-docs` | Like `grill-me`, additionally builds `CONTEXT.md` and ADRs as we go. Intended for codebases whose domain knowledge should grow along. | Hidden — natural language |
| `grilling` | The reusable interview loop behind `grill-me` and `grill-with-docs`: asks one question at a time and digs until the plan holds. | Automatic (model-invoked) |
| `handoff` | Compacts the current conversation into a handoff document for the next agent. Knowledge persistence into `docs/ai/` is `knowledge-persistence`'s job. | Hidden — natural language "handoff", "übergib das an die nächste Session" |
| `homework` | Generates a per-lesson `Aufgabe.md` from the class Git history and teaching material, and keeps the canonical assignment list in the cohort README current. Grading and exams have their own skills. | Natural language: "generate homework", "Aufgabe generieren" |
| `issue-pipeline` | Runs a GitHub issue through the full pipeline: planning with the user, independent plan review, implementation by sub-agents, code review and close — autonomous from the settled plan. The main session stays orchestrator; the reviewer comes from another model family. | `/issue <N|description>` |
| `issue-triage` | Daily, unattended triage run: plans new GitHub tickets — only without a milestone and without any label; skips on a dirty clone (guard before the agent starts) — with planner, question sieve and autonomous plan review, posts exactly one marker plan comment and labels `ready to ride on` or `open questions`. It never implements or closes. | Daily automation or natural language: "issue triage", "täglicher Triage-Lauf", "Issues labeln" |
| `issue-workflow` | Continuous issue awareness: proactive commit/push of green, issue-linked changes to the trunk, completion criteria, sub-issue rules and a mandatory duplicate check before creating issues. The language patterns are manual overrides. | Continuous + natural language: "issue start/commit/finish" |
| `knowledge-assessment` | Assesses German knowledge-check (checkbox, `verify-knowledge-points.py`) and practical submissions (folder submissions, `verify-practice-points.py`, e.g. Net.FX Praxisabgabe) and produces reports and email payloads. Writing the exam itself is `knowledge-exam`'s job. | `/knowledge-assess` / "bewerte die Wissensüberprüfung" / "Praxisabgabe bewerten" |
| `knowledge-exam` | Generates German knowledge-check exams and solution files from what was actually taught (Git history + WebUntis Lehrstoff). LaTeX PLFs from a task pool are built by `plf-bauen`. | `/knowledge-exam` / "Wissensüberprüfung erstellen" |
| `knowledge-persistence` | Persists session context into the structured `docs/ai/` knowledge files (OKF bundle) and commits/pushes them at the end. Runs at checkpoints or when an observation contradicts `docs/ai/` or `AGENTS.md`. | Natural language: "remember", "merk dir das", "save context" |
| `lehrplan` | Sets up and maintains Austrian HTL teaching repositories: fetch RIS curriculum material including the amendment check, extract a subject's curriculum with an explanation per learning objective, and interactively design semester plans. | Natural language: "Lehrplan", "RIS sync", "Lehrplan extrahieren" |
| `lernplattform` | Sets up a teaching repo's learning platform and rolls out the docs sidebars: lesson manifest `assets/lessons.js`, collapsible navigation and in-page TOC panels (`assets/nav.js`), landing page with `#lesson-index`, deploy via `pages.yml`. Reference is GRG-PMM; lesson content is built by `create-lesson`. | Natural language: "set up the learning platform", "roll out the docs sidebars" |
| `orchestration` | Coordinates large, cross-session work as a pure orchestrator: decomposition into sub-issues and delegation to sub-agents behind a hard verification gate. Not intended for a single focused change. | Natural language: "orchestrate this", "split this into sub-issues" |
| `plf-bauen` | Builds a written performance assessment (PLF) in LaTeX from the task pool of a curriculum repo: scope, variant selection, groups A/B as twins of one variant family, point scheme, solution key, build and checker. For Markdown knowledge checks there is `knowledge-exam`. | Natural language: "PLF bauen", "Prüfung aus dem Aufgabenpool" |
| `projectgrade` | Grades student project repos holistically based on Git commits, GitHub issues and pull requests. Per-lesson assignments are `repograde`'s job. | Natural language: "projectgrade", "bewerte das Projekt" |
| `protokoll` | Cleans up a Whisper meeting transcript in place into minutes consisting of extract and history. | Hidden — natural language "protokoll", "Protokoll erstellen" |
| `repograde` | Grades student repos individually or in bulk, optionally with a date filter. Project repos with issues and PRs are `projectgrade`'s job. | Natural language: "repograde", "bewerte die Abgaben" |
| `searxng` | Backend manual for the self-hosted SearXNG engine chain: instance contract, engine tiers, envelope diagnostics. Not advertised; used to diagnose engine or instance failures. | Hidden — loadable via `@searxng` |
| `session-context` | MCP server for OpenCode session telemetry (`sessions`): context fill (tokens, limit, percent, headroom) and API usage/cost per session. The issue pipeline uses it to decide whether to reuse a sub-agent session or start a fresh one. Its only mutating tool is `compact`: it compacts an idle session, waits for the end and returns a labelled estimate of the new fill. | Hidden — MCP tools are called directly |
| `sync-upstream-skills` | Re-transplants the owned skills from the mattpocock upstream after a `git pull`, applying content changes while preserving opencode-native frontmatter. Also checks for duplicate names and dangling cross-references. | Hidden — natural language "sync skills" |
| `teach` | Multi-session learning workspace that teaches the user a new skill or concept — with lessons, references and a learning journal. | Hidden — natural language "teach me …" |
| `to-questionnaire` | Turns a decision you can't answer yourself into a questionnaire for someone else to fill in. | Hidden — natural language |
| `wait-what` | Stops when the last answer did not land and re-pitches it. Not meant for correcting errors — it is about comprehension. | Hidden — natural language "wait what", "nochmal", "versteh ich nicht" |
| `writing-for-agents` | Craft for documents agents read: skills, `AGENTS.md`/`CLAUDE.md`, context pointers, and documents agents do not reliably follow. Not for human-readable prose like READMEs. | Natural language |

### Transplanted Skills & Single-Source Rule

Six skills (`grill-me`, `grilling`, `grill-with-docs`, `domain-modeling`, `teach`, `code-review`) are transplanted from [mattpocock/skills](https://github.com/mattpocock/skills) and given opencode-native frontmatter (Claude-specific `disable-model-invocation` becomes `metadata.opencode/autoinvoke: false` or is dropped — `slash: true` is inert in OpenCode 2; `license: MIT` for attribution). Upstream provenance is recorded in `skills/sync-upstream-skills/mapping.json`.

**Single-source rule:** This repo is the only global skill source (linked via `~/.config/opencode/skills`). Matt's repo (`~/repos/mattpocock/skills`) is **pull-only** — never linked live, never listed in an opencode `skills` array. No `~/.opencode/skills` symlink (cwd-dependent and not v2-stable). One source per skill name means collisions are structurally impossible.

**Sync ritual:** `git -C ~/repos/mattpocock/skills pull`, then run the `sync-upstream-skills` skill. It applies upstream content changes while preserving opencode frontmatter, and checks for duplicate names and dangling cross-references.

### Identity & Preferences (`IAM.md`)

[`IAM.md`](IAM.md) describes the developer's identity (name, tech stack, teaching subjects) and communication preferences. It is read automatically by opencode on startup and helps tailor responses to the developer's needs.

### Natural Language Workflows (no slash commands)

These workflows have **no dedicated slash commands**. The agent recognizes them from natural language patterns:

**Issue Workflow:**
- Applies **continuously**: the agent always works under an issue, commits and pushes proactively (green commits, `(#N)` reference), and closes the issue autonomously once the criteria are met, reporting the closure in its final message (see `AGENTS.global.md`).
- The language patterns are **manual overrides**:
- *"issue start"*, *"start issue"*, *"begin issue"*, *"neues issue"*, *"ich arbeite an"* → start
- *"issue commit"*, *"commit issue"*, *"speichere issue"*, *"checkpoint"* → commit
- *"issue commit and push"*, *"finish issue"*, *"issue done"*, *"issue fertig"*, *"schließe issue"* → finish

**Knowledge Persistence:**
- *"remember"*, *"merke dir"*, *"don't forget"*, *"behalte das im Kopf"*, *"merk dir das"* → persist
- *"save context"*, *"persist knowledge"* → persist

**Unterricht:**
- *"Unterricht"*, *"Vorbereitung prüfen"* → Task A: identify subject
- *"Lehrplan auf Novellen prüfen"*, *"RIS sync"*, *"Gesetzesstand prüfen"* → Task B: RIS sync
- *"Lehrplan extrahieren"*, *"Jahrespläne neu ziehen"* → Task C: extraction

### Installation

#### Global Home Setup (`~/.config/opencode`)

The recommended installation on a work machine links skills, agents,
commands and scripts from the clone into `~/.config/opencode` — the same
symlink chain this repository uses on its own hosts:

```bash
# Link skills, agents, commands and scripts globally
ln -s /path/to/opencode-helpers/skills   ~/.config/opencode/skills
ln -s /path/to/opencode-helpers/agents   ~/.config/opencode/agents
ln -s /path/to/opencode-helpers/commands ~/.config/opencode/commands
ln -s /path/to/opencode-helpers/scripts  ~/.config/opencode/scripts

# Global agent instructions (AGENTS.global.md, not the project AGENTS.md)
ln -s /path/to/opencode-helpers/AGENTS.global.md ~/.config/opencode/AGENTS.md

# Optional: model report on the PATH
ln -s /path/to/opencode-helpers/scripts/oc-models-report ~/bin/oc-models-report

# Optional: source the shell functions from ~/.bash_aliases (see section above)
```

Note on the `agents/` directory: it must contain only flat `<name>.md` files —
any additional `.md` (e.g. a README) would be loaded as a phantom agent.

#### Per-Project Setup

For a single target project, part of the chain is enough:

1. **Clone or add opencode-helpers as a submodule:**
   ```bash
   git clone https://github.com/georgernstgraf/opencode-helpers.git
   # or as submodule:
   git submodule add https://github.com/georgernstgraf/opencode-helpers.git .opencode-helpers
   ```

2. **Create symbolic links in your target project:**
   ```bash
   # Skills (all agent workflows)
   ln -s /path/to/opencode-helpers/skills skills

   # Commands (slash commands)
   ln -s /path/to/opencode-helpers/commands commands

   # Optional: make the global agents available per project too
   ln -s /path/to/opencode-helpers/agents agents

   # Knowledge persistence (docs/ai/ template)
   cp -r /path/to/opencode-helpers/docs/ai docs/ai

   # AGENTS.md (use the onboarding template)
   cp /path/to/opencode-helpers/AGENTS.template.md AGENTS.md
   ```

3. **Customize `AGENTS.md`:** Fill in placeholders (`<PROJECT_NAME>`, `<OWNER>`, etc.)

4. **Run `/init` in opencode:** The agent reads `AGENTS.md`, recognizes the skill triggers, and sets up the rest.

#### Optional Extras

- **Repo hooks:** `git config core.hooksPath hooks` enables the unit sync after
  `git pull` (details in [`dotfiles/README.md`](dotfiles/README.md) and
  [`dotfiles/systemd/user/README.md`](dotfiles/systemd/user/README.md)). A
  `.git/opencode` → `~/.opencode/bin/opencode` symlink additionally enables the
  delayed restart of `opencode.service` after a pull with incoming changes.
  Both are clone-local state and must be set again after a fresh clone.
- **Shell functions:** `dotfiles/bash_functions.sh` is sourced from
  `~/.bash_aliases` as described above.

### Knowledge Persistence (`docs/ai/`)

The `docs/ai/` directory maintains context across AI sessions:

| File | Purpose | Update mode |
|------|---------|------------|
| `HANDOFF.md` | Open tasks for next session | Overwrite |
| `CONVENTIONS.md` | Ongoing rules and patterns | Append |
| `DECISIONS.md` | Architecture decisions with rationale | Append |
| `ARCHITECTURE.md` | Structural map of the system | Overwrite |
| `PITFALLS.md` | Hard-won lessons and pitfalls | Append |
| `DOMAIN.md` | Business logic and domain rules | Append |
| `STATE.md` | Current project status | Overwrite |

---

## License

MIT

## Contributing

Issues and PRs welcome at [github.com/georgernstgraf/opencode-helpers](https://github.com/georgernstgraf/opencode-helpers)
