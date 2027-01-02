---
type: State
title: Project State
description: Current status of the opencode-helpers skills and helpers.
tags: [helpers, state]
generated: { by: opencode/knowledge-persistence, at: 2027-01-02T04:45:00Z }
verified: { by: opencode/knowledge-persistence, at: 2027-01-02T04:45:00Z }
status: stable
---
# Project State

Current status as of 2027-01-02.

## Current Focus
**`sessions`-MCP-Füllung: unterbrochene Schritte und stillgelegte Modelle (#185, 2027-01-02) — CLOSING:** `latest_step()` weitet die Schritt-Suche 5 → 50 → 200 Nachrichten aus, wenn die jüngsten 5 keinen Assistant-Schritt mit `tokens` enthalten (unterbrochener/failed Schritt trägt keine `tokens`; `ses_d3c7c80…` auf elite meldete sonst 0,0 % statt 13,5 %). `model_limits()` füllt fehlende Limits aus OpenCode's models.dev-Cache `~/.cache/opencode/models.json` (`OPENCODE_MODELS_FILE` für Tests), `/api/model` behält Vorrang; 69 von 241 elite-Sessions auf stillgelegten Modellen hatten zuvor `percent: null`, 66 davon werden jetzt aufgelöst (3 × `cortecs/deepseek-v4-flash` bleiben `null`). Der Fix ist live verifiziert (`ses_d3c7c80…` 13,5 %, `ses_06a258dd…` 4,4 %) — der MCP-Prozess einer laufenden Session sieht ihn erst nach einem MCP-Reconnect. Drei neue Tests in `tests/test_session_context_mcp.py` (hermetisch über `OPENCODE_MODELS_FILE`), Gesamt-Suite 367 Tests OK. Code-Commit `225715b`; der Issue schließt mit diesem Persistenz-Commit. Die offenen #185-Folgearbeiten (HANDOFF-Tasks 16–20) bleiben unberührt.

**`sessions`-MCP: Telemetrie plus genau eine Aktion (`compact`) — überlimitierte Rollen-Sessions werden kompaktiert, bevor sie ersetzt werden (#185, 2026-12-31) — CLOSING:** Das `sessions`-MCP (`skills/session-context/scripts/opencode-session-context`, Skill `session-context`) behält die drei Telemetrie-Tools `status`/`list`/`find` und hat das Schreib-Tool `compact` bekommen: Es verweigert beschäftigte Sessions, ruft `POST /api/session/{id}/compact` auf und liefert `before`, `compaction`, `after` (Schätzung der Füllung nach der Kompaktierung; der behaltene Rest wird mit `RECENT_CONTEXT_BUDGET_TOKENS = 20000` gekappt) und `after_unavailable`. Die Policy steht in `skills/issue-pipeline/SKILL.md` („Session reuse limits“) und `skills/orchestration/SKILL.md`: Über der Grenze (30 % im Loop, 15 % am Hand-off, unverändert) wird die Session zuerst kompaktiert und fortgesetzt, wenn `after.percent` die Grenze der Rolle erfüllt — sonst startet eine frische Session mit dem vollen Brief; `failed`, `timeout` und `completed` ohne Schätzung führen ebenfalls zur frischen Session. Bewusst frisch bleiben: Frage-Sieb → Plan-Review, Reviewer B nach einem überlimitierten Reviewer A, eine tote oder verlorene Session. Guards: hermetische Tests für alle fünf Status und die Schätzung (`tests/test_session_context_mcp.py`), Text-pinnende Tests für die Policy (`tests/test_issue_pipeline.py`), dateiübergreifender Guard, dass jedes `tools.sessions.<name>` in Skills, Commands und Agenten vom Server angeboten wird. Commits in Reihenfolge `0545ee4`, `301e42b`, `a0e16f3`, `3c116da`, `298939a`, `3d8dcd9`, `3f3611c`, `59355ef`, `d556edb`. Verifikation gegen den gepushten Stand `d556edb`: `python3 -m unittest discover -s tests` 364 Tests OK (Baseline vor dem Issue: 316; im Persistenz-Lauf gegen `d556edb` erneut ausgeführt). Reviews: Plan-Review und zweiachsiges Code-Review `approved`; Delta-Re-Review `3d8dcd9`..`59355ef` `approved` (drei nicht blockierende Wortlaut-Befunde, behoben in `d556edb`). Nicht von einem Reviewer verifiziert: ein Live-Aufruf der finalen Tool-Version und der `<recent-context>`-Renderer selbst. Offene Folgearbeiten (Rollout von `compact` nach dem MCP-Reconnect, `SESSION_FETCH_LIMIT`, Nachmessen des Budgets, Cross-Parent-Resume, Testdatei ohne `discover`) stehen in HANDOFF. Der Issue schließt mit diesem Persistenz-Commit.

**GitHub ticket status as second axis (#184, 2026-12-30) — CLOSING (real sync applied on `polished-recognition`; the issue closes with the knowledge commit):** The stdlib script `skills/issue-workflow/scripts/issue-status.py` is the single writer for GitHub's native issue status (`show`, `set <N> <status>` explicit transition that may go backwards, `sync [<N>] [--dry-run]` forward-only catch-up repository-wide or for one issue — closed issue exits 2; every write is read back, `IGNORED` → exit 3; non-object JSON from `gh api` exits 4 without traceback). The mapping and rules live only in `skills/issue-workflow/SKILL.md` ("Ticket Status (second axis)"): `owner-verdict`/`reporter-verdict` → `In review`, `in progress` → `In progress`, `ready to ride on` → `Todo`, anything else → `Backlog`. Pointers in `issue-pipeline` (`STATUS=`), `issue-triage` (§g / Done-when naming `issue-status.py sync <N>`), `orchestration` (Constraints naming the runnable command), `agents/issue-labeler.md` (rule 4 naming the `sync <N>` command; shell permission anchored to the two fixed-path rules `python3 $HOME/.config/opencode/skills/issue-workflow/scripts/issue-status.py sync *` and `python3 ~/.config/...` — no `*` inside the path, so `..` cannot reach the writable `/tmp/opencode-*` tree; no `set`, no `show`, no repository-wide `sync`, no expanded absolute path), `AGENTS.md`. Guard `scripts/issue-triage-guard.sh` runs `issue-status.py sync --repo "$REPO"` before the clone checks (also on a dirty clone; failure names the exit code, triage continues). Verification: 316 tests OK (including `sync <N>` tests, non-object response tests and `GuardExecutionTest` with failing sync), `bash -n` silent; live read-only on `polished-recognition`: `show` 9 open / 0 would move, `sync --dry-run` 9 open, 0 would set, 9 unchanged, `sync 129 --dry-run` 1 open, 1 unchanged, nothing written. Code commits `4667f24` (wave 1), `24d27f9` (wave 2) and `cfe34f1` (the `/home/*` form removed after a `..` traversal proof against the repo's own matcher). **Applied:** the orchestrator ran the real repository-wide sync on `polished-recognition` under `polished-recognition#372` (closed, `d49c7c3`) — #129, #343, #345, #356 → `In review`, #130 → `Backlog`, read back twice (script `show`, raw REST). From now on the daily triage guard on think catches drift once it runs the pulled guard; nothing is left for a next session on #184.

**GLM-/DeepSeek-Agenten auf Reasoning-Effort `#high` gepinnt (#183, 2026-12-30) — CLOSING:** Alle Agent-Pins mit GLM- oder DeepSeek-Modell tragen jetzt explizit `#high`: `deepseek/deepseek-flash#high` in `agents/issue-janitor.md`, `issue-labeler.md`, `issue-planner.md`, `issue-worker.md`, `zai-coding-plan/glm-5.4#high` in `agents/issue-reviewer.md`; `agents/lehrplan-annotator.md` stand bereits auf `cortecs/glm-5.3#high`. Konsistent nachgezogen in `dotfiles/opencode/fleet.jsonc` (`plan`/`build`), `scripts/issue-triage-guard.sh` (Default `TRIAGE_MODEL`), `skills/issue-triage/SKILL.md`, README/ARCHITECTURE und Tests. Grund: Anbieter-Defaults unterscheiden sich (DeepSeek `high`, Z.ai-GLM `max`), `#high` pinnt dieselbe mittlere Stufe. Verifikation: `python3 -m unittest discover -s tests` 280 Tests OK; `okf-check --root docs/ai` Exit 0. Code-Commit `d687404`; kein offener Punkt, der Issue schließt mit diesem Persistenz-Commit.

**`/issue` per Nummer oder Beschreibung, Command ohne Skill-Regel, `$HOME` im STATE-Snippet, `init` nennt den Triage-Check (#182, 2026-12-30) — CLOSING:** `commands/issue.md` ist neu geschrieben. Kandidaten sind die offenen Issues des aktuellen Repos (`gh issue list --state open --limit 100 --json number,title,labels,updatedAt`); `$ARGUMENTS` löst zu genau einem auf: **Zahl** (`/issue 57`, auch `owner/repo#57` für dieses Repo) = Ticket-Nummer, **alles andere** (`/issue the flaky audio-focus test`) = Beschreibung, gematcht gegen Titel und Labels (Body nur, wo das die Wahl offen lässt), **leer** = jeder Kandidat. Ein Treffer startet die Pipeline im aktuellen Repo; mehrere → die zehn zuletzt aktualisierten samt Gesamtzahl zeigen, per `question`-Tool fragen, Antwort gleich auflösen; keiner → melden (bei einer Zahl: kein offenes Issue des aktuellen Repos) und die zehn anbieten. Der veraltete Session-Satz („reused per level — Frage-Sieb plus plan review in one“, von #163 `1b00136` geschrieben, seit #176 `2c69c82` falsch) ist durch den Zeiger „The skill owns the sub-agent sessions, the rounds and the briefs.“ ersetzt — ein Command ist Argument-Schicht plus Zeiger. `skills/issue-pipeline/SKILL.md:160` nutzt `$HOME` statt `~` (ein `~` in der doppelgequoteten `STATE=`-Zuweisung blieb literal, `$STATE` scheiterte mit `can't open file '<cwd>/~/.config/…'`). `AGENTS.md` (Absatz „Issue Pipeline“) und `README.md` (Z. 107, 132, 373, 398) beschreiben die neue Nutzung. Neue Guards: `tests/test_commands.py::IssueCommandTest.test_argument_is_a_number_or_a_description`, `ReviewerHygieneTest.test_command_leaves_the_sessions_to_the_skill`, `PipelineStateTest.test_documented_snippet_runs_verbatim`. Verifikation nach `be6b77a`: `python3 -m unittest tests.test_issue_pipeline tests.test_commands` 39 Tests OK; `python3 -m unittest discover -s tests` 280 Tests OK; roter Beleg gegen den Vorgänger-Commit `319610d`: alle drei neuen Guards rot, altes Snippet Exit 2. **Nachtrag `f7f041b`** (das in `a7e4d4a` noch als offen geführte, bewusst sequenzierte Item): `pipeline-state.py init` druckt für einen frischen State `NEW planning (no local state — check the ticket for a triage plan first)` (`RESUME <phase>` unverändert); der Docstring-Eintrag zu `init` sagt, dass ein neuer State in `planning` startet, ohne das Ticket anzusehen — das Skript **nennt** den Triage-Check, es führt ihn nicht aus (stdlib-only, hermetisch, kein `gh`). Der `init`-Satz in `SKILL.md` lautet jetzt „`init` prints `NEW planning` (a fresh state file — the ticket may already carry a plan) or `RESUME <phase>`“; die fünf exakten Test-Assertions vergleichen über die neue Konstante `NEW_STATE`, der Snippet-Test weiter per `startswith("NEW planning")`. Verifikation nach `f7f041b`: wieder 39 bzw. 280 Tests OK; im Wegwerf-Tmpdir druckt der erste `init` die neue Zeile, der zweite `RESUME planning`; roter Beleg gegen `a7e4d4a` (altes Skript, neue Testdatei): `test_init_is_idempotent` rot. Der Nachtrag wartete, bis keine Session mehr eine Pipeline trieb (eine laufende Pipeline führt das Skript live über den `~/.config/opencode/skills`-Symlink aus): am 2026-12-30 18:16 CET wurde der State `polished-recognition#330` archiviert, für die übrigen State-Files (`#361` `planning`, `#343` `closing`) fand `sessions.find` keine Session. Commits `be6b77a` (Code), `a7e4d4a` (Wissen), `f7f041b` (`init`-Hinweis) plus dieser Persistenz-Commit. Kein offener Punkt. Der Issue schließt mit diesem Persistenz-Commit.

**Flottenweite OpenCode-Config `fleet.jsonc` (#181, 2026-12-30) — ROLLOUT DONE, dell/swift open:** Eine Config für alle Hosts: `dotfiles/opencode/fleet.jsonc` (Permissions allow-all, `update: disable`, MCP `deepseek`+`sessions` mit `{env:HOME}`-Pfaden, Fleet-Modell-Policy deepseek-flash) als Symlink `~/.config/opencode/opencode.jsonc`, Cutover per `dotfiles/opencode/link.sh`. Fünf Hosts geschnitten und verifiziert (`opencode mcp list` → deepseek + sessions connected): elite (E2E `tools.sessions.list`), think, claw, gregor (2.5.1→2.7.0), kik (2.4.6→2.7.0, via gregor-Sprung, Credentials per SSH-stdin, SHA256-geprüft). Guard `tests/test_fleet_config.py` (10 Tests). Keine Secrets in der Fleet-Datei; gregors Inline-Keys in `.bak` entsorgt. Offen: dell (offline, HANDOFF-Task 1), swift (Windows-Pfad). Quirk: erster `opencode mcp list` nach Cutover stale/leer, zweiter korrekt.

**Triage-Auswahl Meilenstein-frei/label-frei + Guard-Skip (#180, 2026-12-29) — CLOSING:** Der tägliche Triage-Lauf triagiert neue Tickets nur noch **ohne Milestone und ohne jegliches Label** (alte Ausschluss-Liste entfällt; Milestone/Label = verplant, Epics laufen über Tage); der Rückweg aus `open questions` bleibt vom Filter ausgenommen (Owner-Entscheid). Neu `scripts/issue-triage-guard.sh`: der Automation-Eintrag ist eine **Shell-Aktion**, der Guard prüft den Klon (fetch, porcelain, rev-list) **vor dem Agent-Start** und skippt bei Befund mit `Klon schmutzig — übersprungen` ohne Agent-Session; Clean-Pfad dispatcht `opencode run --agent issue-labeler --model deepseek/deepseek-flash --archived`. Agent-Baseline für manuelle Läufe in drei Einzelaufrufen (kein `cd`/`&&`); Freigaben um `git -C * fetch*` + `whoami` erweitert. Timer auf think ersetzt: `aut_2c393621a0011XGh4o8tVggYTq` (Cron `0 4 * * *` Europe/Vienna, Eltern-Session `ses_d3c6cd484ffeYE9FT8e3M2rDYM`), alt `aut_2af0cb3b6001zgI7GK6SWR567j` gelöscht. Befund: die Runtime verlangt `sessionID` auch für Shell-Aktionen („A shell action needs a session“), das OpenAPI-Schema listet es nur optional. Verifikation: 19 Triage-Tests + Suite 267 grün; Guard-Skip-Pfade live auf think geprüft; Smoke-Run des neuen Eintrags endete korrekt „Nichts zu tun“ (alle offenen Tickets getragt Labels, Rückweg #129/#130 ohne neue Owner-Kommentare). Commits `a6f56c6`, `64e2012`, `a3d308d` plus dieser Persistenz-Commit. Der Issue schließt mit diesem Persistenz-Commit.

**Triage-Plan-Übernahme in der Issue-Pipeline (#179, 2026-12-27) — CLOSING:** `/issue <N>` erkennt einen vorhandenen Triage-Plan (Marker-Kommentar `<!-- issue-triage-plan -->` + Label `open questions`/`ready to ride on`) und übernimmt ihn per neuem State-Subkommando `pipeline-state.py adopt --comment <id> --label "<label>"`, statt Planner und Frage-Sieb neu zu starten: bei `open questions` geht es direkt in die Owner-Runde mit den „Verbleibende Owner-Fragen“ aus dem Triage-Ergebnis (Transparenzzeilen aus „Bereits geklärt“), ein frischer Planner faltet die Antworten ein, der Marker-Kommentar wird in place aktualisiert (Marker bleibt erste Zeile), das Label wechselt auf `ready to ride on`, dann normaler Plan-Review-Loop; bei `ready to ride on` direkt Phase 3 (Implementierung). Ohne Marker/Label normaler Ablauf. Guards: vier `adopt`-State-Tests + `TriageHandoffTest` in `tests/test_issue_pipeline.py`, Querverweis in `skills/issue-triage/SKILL.md`. Verifikation: 50 Pipeline-/Triage-Tests grün, Gesamt-Suite grün, `okf-check --root docs/ai` Exit 0. Der Issue schließt mit diesem Persistenz-Commit.

**Täglicher Issue-Triage-Lauf (#336, 2026-12-25) — CLOSING:** Neuer beworbener Skill
`skills/issue-triage/SKILL.md` und Subagent `agents/issue-labeler.md`
(`deepseek/deepseek-flash`) führen für offene GitHub-Tickets Phase 1 der
Issue-Pipeline aus (Planner, Frage-Sieb, Plan-Review-Loop mit frischer Session,
Delta-Briefs, max. 5 Runden), posten genau einen Marker-Kommentar
(`<!-- issue-triage-plan -->`, in place aktualisiert) und setzen genau ein Label:
`ready to ride on` oder `open questions` (Deckel `MAX_NEW_ISSUES_PER_RUN = 5`,
älteste zuerst; Fremd-Autoren- und `epic`-Tickets immer `open questions`;
Owner-only-Rückweg mit voller Sieb+Plan-Review-Kette; End-of-Run-Integritätscheck).
Kein Code, kein Commit, kein Close, kein `issue-worker`; Test-Guard
`tests/test_issue_triage.py` pinnt Permissions, Labels, Marker, Rückweg und
Automation-Payload. Host-lokal auf think (nicht in Git): Labels im Tracker
`polished-recognition` und Automation `aut_2af0cb3b6001zgI7GK6SWR567j`
(`cron 0 4 * * *`, Europe/Vienna, `subagent: issue-labeler`,
`model: deepseek/deepseek-flash`, Eltern-Session `ses_d50f35593ffeN3gQJ2FUvRoLFP`)
— nur für `polished-recognition`, keine Automation für `opencode-helpers`.
Verifikation: 16 Triage-Tests + Gesamt-Suite 258 grün; Smoke-Run (runCount 1)
erfasste #129/#130/#332 `open questions` und #330/#336 `ready to ride on`
(Integritätszeilen leer, kein Close); Idempotenz-Run (runCount 2) „Nichts zu tun";
#336 vor dem Close von Triage-Kommentar und -Label bereinigt. Implementation
`71e5fe6`, Doku `3134be5`, Review-Fix `7880b38`; Pipeline Plan-Review approved
(Runde 2), Code-Review approved (Runde 2), Post-Flight 258 Tests + okf-check grün.
Folgearbeit (Stufe 2, nicht gebaut): HANDOFF-Tasks 13/14. Der Issue schließt mit
diesem Persistenz-Commit.

**Neuer Skill `lernplattform` (#178, 2026-12-22) — CLOSING:** Das Webauftritt-Muster der Unterrichts-Repos lebt jetzt als eigener Skill `skills/lernplattform/SKILL.md` (Wozu/wann, Das Muster, Herkunfts-Regel, Ist-Aufnahme, Rollout in Schritten, Stellschrauben je Repo, Verifikation, Fallstricke, Done when) statt nur im Code von GRG-PMM. Referenz bleibt GRG-PMM; keine Zweitkopie von `nav.js`/CSS, `nav.js` ab `(function () {` byte-identisch. `create-lesson` verweist im Lernplattform-Abschnitt auf den Skill (ein Repo ohne Manifest wird beim Lesson-Bau nicht migriert, der Navigator-Weg gilt weiter); README DE/EN Skill-Tabellen um `lernplattform` ergänzt. **Nachtrag `5e7fe04` nach dem Ausrollen (GRG-SWP #16, GRG-INFI #29/#30, GRG-WMC #21/#22, GRG-PMM #67):** Ausrollstand im Skill auf „ausgerollt“ korrigiert; Verifikationszeile „Landing“ prüft jetzt den **Klick** auf `#site-nav-toggle` (`#site-nav.open`, `:modal`, Linkzahl = Lesson-Zahl, keine Ausnahme), weil die Toggle-Existenz allein den fehlenden Null-Schutz für das zweite Panel (`{ dialog: null }`) nicht erkannte; Überlauf-Erwartung auf `scrollWidth <= clientWidth` korrigiert (`=== innerWidth` gilt nur ohne sichtbare Scrollleiste, bei offenem Panel reserviert `scrollbar-gutter: stable` den Gutter); zwei Fallstricke (Landing Page mit nur einem Panel, Scrollleisten-Messung) mit Verweisen auf GRG-PMM `docs/ai/PITFALLS.md` (#67) und GRG-WMC `docs/ai/PITFALLS.md` (#21, #22). Verifikation: 242 Tests grün (inkl. `test_skill_frontmatter`/`test_skill_links`), `okf-check` Exit 0. Implementation `a0e56f3`, Persistenz `f47b96a`, Nachtrag `5e7fe04` plus dieser Persistenz-Commit. Der Issue schließt mit diesem Commit.

**Reviewer-Kontext klein halten (#176, 2026-12-19) — CLOSING:** `agents/issue-reviewer.md` trägt eine Lesedisziplin (gezielte `rg`/`sed`-Belegstellen, gedeckelte Outputs, gebündelte Shell-Prüfungen, Delta-Folgerunden, Onboarding nur bei Belegbedarf, Code-Review über `git diff --stat` + `-U2`-Hunks). `issue-pipeline`-Skill: Plan-Review startet immer frisch nach dem Frage-Sieb, Briefs nennen Plan-Anker bzw. `base`/`--stat`/berührte Testdateien, Delta-Briefs nur Item-IDs + Antworten. Guard `ReviewerHygieneTest` in `tests/test_issue_pipeline.py`; Suite grün (28 Pipeline-Tests, 240 gesamt). Implementation `2c69c82` plus dieser Persistenz-Commit. Mechanisches Vorprüfskript bewusst separat verschoben. Der Issue schließt mit diesem Commit.

**Migration der restlichen Skills auf das per-User-Temp-Verzeichnis (#147, 2026-12-18) — CLOSING:** `skills/orchestration`, `skills/repograde`, `skills/grading-shared`, `skills/knowledge-assessment` und `skills/knowledge-persistence` nennen nicht mehr `/tmp/opencode/...`, sondern `/tmp/opencode-<username>/`; `docs/ai/PITFALLS.md:262` (`roster.tsv`) nachgezogen; der veraltete Übergangssatz in `AGENTS.global.md` entfernt. Neuer hermetischer Guard `tests/test_tmpdir_paths.py` verbietet `/tmp/opencode/` in `skills/**/*.md`, `docs/ai/PITFALLS.md` und `AGENTS.global.md` (16 Fundstellen vor, 0 nach der Migration). Vom Issue abgedeckt: Scope-Kommentar zu `PITFALLS.md`. Pipeline: Plan-Review approved (Runde 1), Code-Review approved (Runde 1), Frage-Sieb ohne Owner-Fragen (ride-on). Verifikation: Suite 240 Tests grün, `okf-check` Exit 0. Implementation `00658e9` plus dieser Persistenz-Commit. Offene Folgearbeiten (HANDOFF 10/11): Verzeichnis-Anlage in den Skill-Snippets, `matura-diplom-koll`-Altpfad. Der Issue schließt mit diesem Commit.

**Praxisabgabe-Modus für Net.FX-Praxistests + Ersatz-Gate (#160, 2026-12-18) — CLOSING:** `knowledge-assessment` hat jetzt zwei Modi: Knowledge-Check (Checkbox, `verify-knowledge-points.py` vor Aggregation) und **Praxisabgabe** (Ordner-Abgabe gegen Lösungsdatei, z. B. Net.FX-Export; Gate `verify-practice-points.py --max <MAX>` nach `aggregate-emails.py` und `emit-grade-tsv.py --write` vor dem Commit; nie `verify-knowledge-points.py`). Das neue stdlib-Gate prüft Sidecar (`kind: homework` + `title`), `GRADINGS.md`-Spaltensumme/`Gesamt`, E-Mail-Satz `insgesamt X von Y Punkten`, `EMAIL.json`-Objektmenge und `noten.tsv` (deutsche Komma-Notation, `Decimal` exakt; `noten.tsv` kaufmännisch gerundet). Die Adressregel-Ausnahme (Lauf-Ordner → früherer Kohorten-Lauf-Ordner read-only → LDAP → STOP) gilt nur für Praxisabgabe; WÜ behält `vacuum.db` im CWD beim Start. Drift behoben: `commands/knowledge-assess.md`, README DE/EN, `CONVENTIONS.md` Z. 43/49/64/68/69 (Prozent-/0-100-Pflicht nur `repograde`), `ARCHITECTURE.md`; Skills mit Praxisabgabe-Regeln (Beweis-Punkt-Regel, Code-Ausführung unter `/tmp/opencode-<username>/`, E-Mail-Regeln, kein Klassenvergleich). Verifikation: 27 neue Gate-Tests + Gesamt-Suite 239 grün; echter Lauf-Ordner read-only `--max 40` Exit 0 (17/17/17/20); `-T`-Repo sauber. Commits `b0643b2`, `4b76d9f`, `fc88802` plus dieser Persistenz-Commit. Code-Review-Runde 1: Done-when-/Step-4-Inputs modusabhängig präzisiert, Mode-B-Commit-Scope (nur Bewertungsartefakte, keine Abgabeordner/Zwischendateien/Binärdateien) fixiert, anonyme Nichtabgeber-Zählung in `CLASS.md` ergänzt. #147 bleibt offen. Der Issue schließt mit diesem Commit.

**README: Inspiration & Credits, vollständige Feature-Liste, Installationsanleitung (#173, 2026-12-17) — CLOSING:** README bleibt laut Nutzerentscheidung **zweisprachig** (DE zuerst, EN gespiegelt) und wurde um einen Inspiration-&-Credits-Abschnitt (Matt Pocock https://www.mattpocock.com/, Lauren Tan/Poteto https://www.no.lol/, Better Stack https://www.youtube.com/@BetterStack) erweitert. Die Installationsanleitung deckt jetzt zwei getrennte Wege ab — globales `~/.config/opencode`-Symlink-Setup (skills, agents, commands, scripts, `AGENTS.md` → `AGENTS.global.md`, optional `~/bin/oc-models-report`) und Projekt-Setup (skills/commands/agents-Symlinks, `docs/ai`, `AGENTS.template.md`, `/init`) — plus optionale Hooks (`.git/opencode`-Opt-in). Command-, Skill- und Agent-Tabellen sind vollständig (9/31/5 Einträge, je 2–3 Sätze, Modellspalte bei Agents, versteckte Skills markiert). Größenklasse trivial → Issue-Pipeline endete im Bypass (keine Reviewer/Worker-Subagenten). Implementation `975fe5c` in diesem Repo; die Links stehen zusätzlich auf der Homepage `georgernstgraf.github.io` (`b22cefd`, dortiges Issue #1). Verifikation: 212 Tests grün, Inventar-Check der 45 Namen ohne Ausgabe, drei neue Links HTTP 200. Der Issue schließt mit diesem Commit.

**`sessions` MCP + Session-Wiederverwendung in der Issue-Pipeline (#172, 2026-12-17) — CLOSING:** Neuer MCP-Server `sessions` (`skills/session-context/scripts/opencode-session-context`, Tools `status`/`list`/`find`) liefert Kontextfüllung (`context.tokens/limit/percent/headroom`) und Last-Step-/kumulative Tokens/Cost je OpenCode-Session; keine Schwellen oder Verdikte im MCP. `pipeline-state.py` speichert pro Rolle (`planner`, `reviewer_a`, `reviewer_b`, `worker`) die Session-ID im State (`session --role R --id SES`). Der `issue-pipeline`-Skill nutzt die MCP-Daten und entscheidet: Wiederverwendung bei `context.percent <= 30` (Worker-Start übernimmt Planner- und Reviewer-B übernimmt Reviewer-A-Session bei `< 15 %`; seit #176 startet das Plan-Review immer frisch), Rotation nur an Phasen-/Rundengrenzen mit Cost Guard; Ablauf wird per State + `sessions.find` nach Resume wiederhergestellt. Verifikation: `subagent(sessionID=..., agent=...)` schaltet den Session-Agenten um (Wegwerf-Test, gelöscht); 212 Tests grün; `sessions` in think `~/.config/opencode/opencode.json` registriert und live verbunden. Implementation `211f4cc`. Cross-Parent-Resume bleibt als operativer Fallback (frischer Start) offen. Der Issue schließt mit diesem Commit.

**Issue-Pipeline-State explizit adressierbar + `archive` (#158, 2026-12-15) — CLOSING:** `pipeline-state.py` verlangt/akzeptiert an allen State-Subkommandos `--repo OWNER/REPO --issue N` und adressiert damit genau seine Datei im geteilten per-User-`tmpdir` — parallele oder fremde State-Files sind unschädlich; ohne Selektor bleibt der Einzeldatei-Fallback (bei Mehrdeutigkeit nennt die Fehlermeldung den Selektor). Neues Subkommando `archive` verschiebt nur eine State-Datei in Phase `closing` atomar nach `issue-pipeline/archive/`; `SKILL.md` trägt `$TARGET` an allen `$STATE`-Aufrufstellen und archiviert in Phase 5 nach dem autonomen Close (bei „User action needed“ bleibt der State in `closing`). Fix 2 (Unterverzeichnis pro Pipeline) verworfen. Implementation: `defdfa0` (Pin-Erwartung der Suite nachgezogen) + `7b3b919` (#158-Kern) + `b847706` (Doku-Nachlauf, Pre-Close-Persistenz). 188 Tests grün, Code-Review approved (Runde 1), Plan-Review approved (Runde 2). Meta-Befund des Laufs: die Pipeline für #158 selbst traf den Bug live (fremder State `polished-recognition-290` im geteilten Tmpdir) und lief auf dem dokumentierten Workaround-Verzeichnis — mit diesem Fix erledigt. Der Issue schließt mit diesem Commit.

**Pre-close-Wissensmuster in `issue-workflow` (#157, 2026-12-13):** Der Post-Close-Pattern ist ersetzt: Knowledge-Persistence läuft **einmal, vor dem Close** — nach dem letzten Code-Commit, ihr eigener Commit ist der **letzte Commit vor dem Issue-Close**. `STATE.md` zeichnet das Issue als **"closing"** (Arbeit fertig, der Issue schließt mit diesem Commit); die Sub-Issues-Prüfung wandert vor den Persistence-Lauf, sodass keine Doku geschrieben wird, wenn der Close blockiert ist. Bewusst **kein** Close-Failure-Fix-up: die allgemeine Regel („nicht schließen, wenn der Schritt fehlschlägt“) genügt, „closing“ bleibt auch bei offenem Issue wahr. Checkpoint-Modus unverändert, knowledge-persistence schließt weiterhin nie selbst. Geändert: `finish`-Modus + Issue Completion + Done-when in `skills/issue-workflow/SKILL.md`, Schritt-8-Notiz in `skills/knowledge-persistence/SKILL.md`, Phase 5 in `skills/issue-pipeline/SKILL.md`, CONVENTIONS.md + ARCHITECTURE.md. Implementation: `d9cda64`. 180 Tests grün, `okf-check` grün, kein „post-close“-Restfund.

**Audit-Lauf `/issue autoclose` (#155, 2026-12-13):** Der Prototyp-Lauf hat die sechs offenen Tickets auditiert statt implementiert. #149, #146 und #142 sind mit Implementierungs-SHA-Kommentar als `completed` geschlossen; #147 (`not-implemented` — 14 Fundstellen in 5 Skills, plus die eine PITFALLS-Zeile per Scope-Kommentar), #140 und #138 (`partially-implemented` — dell/elite offline) bleiben offen. Learnings und der dabei gefundene Doku-Drift liegen im selben Doku-Commit: DECISIONS-Eintrag „`/issue autoclose`“, komplettierte Agententabelle (`issue-janitor`) mit den echten Modell-Pins, PITFALLS-Eintrag zu fremden State-Files im geteilten per-User-`tmpdir`. Folgearbeiten: die zwei Testlücken (Agent-Frontmatter-Duplikat-Check, Leer-Katalog-Validierung) und die Skript-Robustheit (`--repo/--issue` bzw. Auto-Archivierung) — beide als HANDOFF-Task, kein Code-Change in diesem Lauf; die Skript-Robustheit ist mit #158 erledigt (`7b3b919`).
**Suchtool-Rangordnung in den globalen Anweisungen (#145, 2026-12-07):** `AGENTS.global.md` hat eine Sektion „Web Search“: Eine Websuche läuft durch das Haussuch-Tool, das erste vorhandene gewinnt — `deepseek_search` (Skill `deepseek-search`, Code Mode `tools.deepseek.search`), dann `searxng_search`; das eingebaute `websearch` dient nur einer Session ohne beide. Die Skill-Beschreibung nennt den Vorrang jetzt selbst. Anlass: Agenten griffen am verfügbaren `deepseek_search` vorbei zum eingebauten Tool. In drei frischen Sessions griff danach jede zum Haussuch-Tool. Guard: `tests/test_search_precedence.py`. Offen (Georgs Entscheidung): das eingebaute Tool per `"websearch": false` hart abschalten.
**Repository Freshness in den globalen Anweisungen (#144, 2026-12-06):** `AGENTS.global.md` verlangt jetzt, dass eine Sitzung jedes Repo, das nicht dem Stand von GitHub entspricht, vor jeder Arbeit aktualisiert — `git fetch`, dann `git pull --ff-only`, aber nur ohne offene Änderungen und ohne ungepushte Commits. Mit lokalen Inhalten bleibt das Repo unverändert, und der Stand wird gemeldet. Umgesetzt in `73dab76`.

**Frontmatter-Pflicht geklärt (#143, 2026-12-06):** Eine Datei ohne
OKF-Vorspann ist nicht konform (OKF-SPEC.md §11), `okf-check` meldet sie als
Fehler. Der Skill `knowledge-persistence` migriert solche Dateien zu Beginn
jedes Laufs (Schritt 1 „Envelope migration“, nur voranstellen, Verlustfreiheit
per `--preserve-from`); damit ist die Regel aus #128 aufgehoben, unberührte
Dateien nie zu migrieren. Die Wissensdateien dieses Repos tragen seit
`191ddc2` den Vorspann, `okf-check --root docs/ai` läuft mit Exit 0. Ein
zweiter Fund: `--preserve-from` mit nicht vorhandenem Verzeichnis war falsch
grün (Exit 0, „0/0 preserved“) und ist jetzt ein Nutzungsfehler (Exit 2).

**OKF-Bundle-Checker konsolidiert (#141, 2026-11-26):** Der generische
Bundle-Checker lebt als Skill-Script
`skills/knowledge-persistence/scripts/okf-check` (stdlib-only, `python3 -I`,
generischer Host-Lint aus `hosts/*/`, `--rules <datei.json>` für
Projekt-Pflichtfelder, `--allow-missing` für gitignored LOCAL-Dateien,
Selbsttest `scripts/test_okf_check.sh`, 17 Fälle ~1 s). Die SVN-Kopie
(`EDV/Toolset/okf-check`, Herkunft r7781) ist in r7924 entfernt;
Sub-Issues: webuntis-cli#30 (OKF-Migration) und GRG-POSTHEORIE-T#28
(Fork ersetzt) — beide geschlossen.

**Knowledge-Check-Format (#135, 2026-11-17):** MC-Aussagen sind jetzt
editierbare Klammerzeilen `[ ] <Aussage>` (eine Aussage pro physischer Zeile,
keine Buchstaben/Labels), beantwortet durch `[x]` / `[-]`; die Lösungsdatei
antwortet rein positionell (`Richtig: ☑ ☑ ☐ ☑` + vier Kurzbegründungen) und
wiederholt die Aussagen nicht. Der Quality Gate ruft
`skills/knowledge-exam/scripts/check-exam-format.sh` auf (Format-Lint, keine
Bewertung); `knowledge-assessment` parst beide Antwortformen (Klammern und
ältere Buchstaben-Abgaben). Der KC 3ahwii 2026-11-09 bleibt als Archiv in der
alten Form.

**create-lesson Quiz-Format 2.0 (#122, 2026-11-02):** Der Skill verlangt
Checkbox-Lernquizzes (0–4 richtig, Überprüfen-Button je Quiz, Färbung,
Infokugeln, Nochmal versuchen, Show-Modal), drei Übungsbeispiele pro Lesson
(`Übungsbeispiele.md`) und keine Tages-README-Vorlage mehr; Lehrplan/KM
stehen als `<details>`-Block in der Lesson, der Abschlussbericht liefert
die Kopierzeile. Referenz-Umsetzung: GRG-PMM#40 (KM7-02). Offen: die
übrigen Fächer-Repos ziehen bei ihrer nächsten Lesson nach (bewusst
zurückgestellt).


Grading liefert jetzt eine **Noten-Tabelle für das Google Doc**: beide
E-Mail-Skills (`repograde`, `knowledge-assessment`) schreiben zusätzlich
`<name>_points.json`-Sidecars, und `skills/grading-shared/emit-grade-tsv.py`
baut daraus `noten.tsv` (Spalte A Vollname, B leer, ab C je Abgabe/Prüfung eine
Spalte; Zeile 1 `Abgabe <von>–<bis>` bzw. `WÜ <Datum>`, Zeile 2 Maximalpunkte,
Zeile 3 leer, ab Zeile 4 Punkte ganzzahlig gerundet, fehlend = 0; Zeilen aus
`wu … roster`). Das Skript ist **read-only per Default** — der Probelauf ist
Pflicht, erst `--write` legt die Datei an. Ablage: `-T`-Repo,
`<kohorte>/<YYYY-MM-DD>_<slug>/`; `repograde` committet den Lauf-Ordner dort
jetzt selbst (`AGENTS.global.md`-Ausnahme erweitert). Neu ist außerdem das
**harte Anrede-Gate**: `skills/grading-shared/read-anrede.sh` liest
`<subject>-T/<kohorte>/anrede.txt` (`Sie`/`Du`); fehlt oder ungültig → Stopp
vor jedem Schreibzugriff (gilt für `repograde`, `knowledge-assessment`,
`knowledge-exam`, `projectgrade`). Terminologie: die bewertete Einheit heißt in
allen Ausgaben **Abgabe** (`Aufgabe.md` bleibt der Dateiname der Aufgabe).
Rollout offen: `anrede.txt` existiert noch in keiner Kohorte — vor dem nächsten
Grading-Lauf anlegen.

Aufgaben-Index und WebUntis sind jetzt getrennt: der `homework`-Skill verlangt
den **Repo-Termin** (Tag, an dem gearbeitet und die Aufgabe gestellt wurde)
und nutzt `wu lesson <KLASSE/FACH> termine --mit-lehrstoff` nur für das
**„bis"** (nächster Termin, 00:00; Ferien/entfallene Stunden via `wu`). Die
`## Aufgaben`-Liste läuft **immer** neueste zuerst; WebUntis-„Stoff" gilt
nicht als HÜ-Beleg; Prüfung/Lösung sind nach der Auswertung bewusst öffentlich
(`knowledge-exam` angepasst). Anlass: Retrofit der Kohorten-READMEs in
`GRG-INFI`, `GRG-SWP`, `GRG-PMM`, `GRG-WMC` (#119) — 8 Kohorten, 3baif
bewusst ausgelassen; die README-/Link-Änderungen liegen dort uncommitted
(homework-Skill ist read-only).

Issue-Duplikate werden jetzt strukturell verhindert: `issue-workflow` hat ein
**Duplicate-Check-Gate** vor jedem `gh issue create` (Repo-lokale Suche über
`gh issue list --search`, `gh search issues "in:title,body"`, `gh search prs`;
Entscheidungsmatrix inkl. „≥2 plausible Kandidaten → immer fragen"; Trace-Zeile
`Duplicate check (YYYY-MM-DD): …` im neuen Issue-Body). Dieselbe Prüfung gilt
per Verweis in `commands/tmpissue.md`, `knowledge-persistence`,
`codebase-audit` und `stundenwiederholung` (#118).

Suche hat jetzt ein **Rückgrat**: neuer Skill `deepseek-search` (MCP-Server
`skills/deepseek-search/scripts/opencode-deepseek-search`, Server-ID
`deepseek`, Tool `deepseek_search`) mit der **DeepSeek Search API** als
Primär-Provider und der unveränderten SearXNG-Engine-Kette als Fallback.
Fallback bei 402/408/429/5xx/Netzwerk/leerem `results`, kein Retry bei
400/401/403/404; `engines`/`category`/`pageno>1`/`safesearch` routen direkt zu
SearXNG. Ohne DeepSeek-Key (Schul-Hosts) läuft die Kette rein über SearXNG —
strukturell, weil es nur eine Credential-Quelle (Host-Overlay) gibt.
`skills/searxng` ist dadurch **Backend-Handbuch** und nicht mehr beworben
(`metadata.opencode/autoinvoke: false`); die bisher wirkungslosen
`slash: true`-Felder in `grill-me`, `grill-with-docs`, `teach`,
`codebase-audit` sind auf dasselbe Feld umgestellt, Guard
`tests/test_skill_frontmatter.py`. Tests: `tests/deepseek_search_mock.py` +
`tests/test_deepseek_search_mcp.py` (15 Fälle, hermetisch); Suite 107 Tests
grün. Nebenbei repariert: `tests/test_oc_models_report.py` zeigte noch auf die
retirierte Cache-Datei `models-verbose.txt` (3 rote Tests seit `fb0b767`).
**Host-Rollout:** think umgestellt (Key-Datei + `mcp.deepseek`, `mcp.searxng`
 dort entfernt, echte Suche und erzwungener 402-Fallback verifiziert);
 **claw** ebenfalls umgestellt (Key aus der eigenen `auth.json`, `SEARXNG_PRIMARY=
 http://127.0.0.1:8888` — die lokale Instanz ohne Basic-Auth — und
 `SEARXNG_CHAIN=default`, damit die Brave-Token-Stufe `braveapi` greift;
 `braveapi` live mit 20 Treffern geprüft, Fallback-Kette liefert `yahoo`,
 `engines=braveapi` liefert 20; Config in SVN **r7669** von claw selbst
 committet, `deepseek.key` bleibt durch `svn:ignore *` außen vor);
 gregor/kik auf `ad64a50` gezogen und geprüft — bestehende `searxng_search`
 funktioniert unverändert (gregor: bing/10, kik: bing/10), der neue Server
 läuft dort keylos als `provider: searxng` mit
 `providers_unavailable: ["deepseek"]`. Auf kik entfernt: das ungenutzte
 `~/.config/opencode/searxng.cred` (User `searxng` = private claw-Credential,
 von keiner Config referenziert) — Schul-Hosts tragen damit keine privaten
 Credentials mehr. **elite erledigt (2026-10-27):** MCP-Server `deepseek`
statt `searxng`, `SEARXNG_PRIMARY=https://searx.graf.priv.at` (+cred),
Key-Datei mode 600 host-lokal, `deepseek_search` im laufenden Server aktiv,
SVN r7694. **dell erledigt (2026-10-28):** gleiches Overlay (Key aus der
eigenen auth-DB, `searxng.cred` von think, beide mode 600), Server restart,
DeepSeek-Pfad und SearXNG-Fallback verifiziert. Rollout damit auf allen
Privat-Hosts abgeschlossen.

Host-Domain (2026-10-25): Die öffentliche claw-Instanz heißt jetzt
**`https://searx.graf.priv.at`** (Basic-Auth unverändert, User `searxng`).
Der alte Name `searxng.claw.graf.priv.at` ist **ohne Redirect** stillgelegt —
Vhost, `sites-enabled`-Symlink und Zertifikats-Lineage gelöscht, neues
Zertifikat nur mit dem neuen SAN. Migriert: claw (catchlogx-Overlay,
bench3d jetzt gegen `http://127.0.0.1:8888` statt gegen den öffentlichen
Vhost) und think (`SEARXNG_PRIMARY`). **elite erledigt (2026-10-27, SVN
r7694)** — dort wurde im selben Zug auf `deepseek-search` umgestellt, die
SearXNG-Instanz hängt jetzt als `SEARXNG_PRIMARY` an der neuen Domain.
**dell erledigt (2026-10-28)** — gleiches Overlay; der alte Name ist damit
auf keinem Host mehr in Betrieb (offen nur noch der DNS-Record beim Provider).

Davor: **Bot-Modelle (2026-10-28)** — die ganze Flotte stand auf der
verschwundenen ID `zai-coding-plan/glm-5.1` (Plan zusaetzlich ohne Guthaben),
gregor/kik auf einem abgelaufenen `opencode-go`-Key. Alle Bots laufen jetzt auf
`deepseek` / `deepseek-flash` (DeepSeek V4.1 Flash, DeepSeek-API gehostet);
kik bekam den Key als dokumentierte Ausnahme (Schulhost). Vorlage-Kopf in
`dotfiles/systemd/user/oc-tg-bot.service` traegt jetzt den Standard, den
Dead-Model-Hinweis und die „nie parallel restarten"-Regel.

Davor: SearXNG-Skill ist **instanz-neutral** (#112, Commit 6596871): `searxng-search.sh` verlangt `SEARXNG_PRIMARY` (Pflicht) / `SEARXNG_FALLBACK` (optional) + `_AUTH`/`_CRED_FILE` je Instanz, kein Built-in-Endpoint und kein Shared-Cred-Default mehr; Profil `SEARXNG_CHAIN=strict` (Legacy-Alias `gregor` bis zur Host-Migration). Damit trägt die Instanz-Trennung Privat=claw / Schule=gregor (KI-Kustodiat #36): think/claw(georg+catchlogx) → claw, gregor/dell/kik → `http://10.50.11.10`, kein Cross-Fallback.

Davor (#111): Host-Services sind seit 2026-10-17 versioniert und auf `kik` umgesetzt:
`dotfiles/systemd/user/{opencode,oc-tg-bot}.service` als Vorlagen für den
OpenCode-V2-Server (nur `127.0.0.1`, Basic-Auth-Passwort aus
`~/.config/opencode/service.json`) und je Host einen eigenen Telegram-Bot.
kik läuft jetzt mit `opencode.service` (V2-Default-Port `49374`) +
`oc-tg-bot-kik.service` (`@schurlix_kik_bot`), Linger aktiviert; gregor bleibt
Referenz (Port-Pin `4096`). STT ist auf beiden Hosts `whisper-large-v3`
(non-turbo, quality-first). Offen (optional): Units + STT-Wert auf die übrigen
Bot-Hosts (think/dell/claw) nachziehen.

`codebase-audit` (#107) ist neu: user-invoked Skill
(`skills/codebase-audit/{SKILL,AXES,TOOLS}.md`) für eine **einmalige
Ganz-Repo-Bewertung über vier Achsen** (Security in-depth,
Struktur/saubere Schichten, Kopplung/Verschränkung, Architektur/Deep
Modules). **Werkzeuge zuerst** (Graph/SAST/CVE/Co-Change;
Selbst-Installation bei Netz, sonst graceful degradation), **interaktive
Steuerung** per `grilling` + interaktives Ranken, Report **nur im Chat**,
Ergebnis **Epic + formal verlinkte Sub-Issues** (Sub-Issues-API aus
`issue-workflow`). Große Repos: hierarchisches Fan-out. Der alte
`/security`-Command ist entfernt.

`full-sync` (ehemals `repo-sync`, #106) holt jetzt echtes Nachziehen: pro
Git-Repo erst **alle** Remotes fetchen, **dann** `ahead`/`behind` messen, **dann**
clean ausgecheckte Branches per `--ff-only` bzw. `rebase` an den Upstream
anpassen (dirty/conflict unangetastet und gemeldet). Commit/Push bleiben
Agentensache. Tote **Sekundär**-Remotes werden entfernt
(`fetch.remove_dead_remotes`), nie der Upstream und nie der einzige Remote.
Neue Report-Keys `diverged`/`fetched`/`pruned`/`pull`. Selbsttest
`skills/full-sync/scripts/test-full-sync.sh` (23) + `tests/test_full_sync.py`
(16). SVN bleibt `svn up`. Neu (2026-10-15): Host-Schritte sind fixer Teil des
Laufs — `apt update/upgrade`, Restart von `opencode.service` + `oc-tg-bot-*`
(die upgraden sich beim Restart selbst via `ExecStartPre`/`npx@latest`, kein
manueller `opencode upgrade` mehr), Reboot wenn `/var/run/reboot-required`
gesetzt ist — als separater Aufruf `full-sync.sh --host-steps` NACH dem
Commit/Push-Judgment, gategt auf sauberen Sync-Report.

`create-lesson` (#102) kennt jetzt die **Lernplattform-Regel**: GitHub Pages
veröffentlicht/verlinkt **nur `unterricht/`** (+ zentrales `assets/` +
Navigator `index.html`); Kohorten- und `lehrplan/`-Ordner sind nicht Teil der
Lernplattform. Neue Lessons werden im selben Commit im Root-`index.html`
verlinkt (neuer Bauablauf-Schritt 10, Präludium-8, Verifikation-12).
Repo-Umsetzung folgt: GRG-PMM, GRG-WMC, GRG-SWP.

`orchestration` (#95) hat Delegation auf die Drei-Phasen-Routine umgestellt
(**Pre-flight** pull + Discovery-Scan zum Dispatch-Zeitpunkt / **Brief-Bausteine**
Schritt-0-Pull, Selbst-Discovery, atomarer Abschluss, Prozess-Aufräumung /
**Post-flight Sweep** unabhängig vom Task-Status) — Vorkehrung nach dem
Quiz-Malheur (#94: stale base, vergröderte Dateiliste, „cancelled" mit
unpushten Commits, stray-Testserver). Template:
`skills/orchestration/delegation-brief.md`.

`create-lesson` (#94) hat das Quiz auf **Begründung pro Option** umgestellt:
kanonisches `data-grund`-Modell, Sofort-Feedback beim Radio-`change` ohne
Prüf-Button, `.feedback` zeigt die Begründung der gewählten Option. Die
Repo-Migration ist durch (PMM 9 Dateien/33 Fragen, WMC 10/47, INFI 6/36,
SWP 3/6; 122 Fragen/427 Optionen verifiziert). Offen: stichprobenartiges
Gegenlesen der redaktionell formulierten Begründungen.

`lehrplan` (#92) trennt Fach-Ebene und Zweig-Ebene sauber: `kompetenzmodule/`
+ KM-keyed Ressourcen am `lehrplan/`-Root (Fach), Extrakt/Klassen-Extrakte/
Planung in `lehrplan/<fach>-<zweig>/` (Zweig), `unterricht/` nur noch flache
`KM<#>/SA`-Einheiten. Die Zweig-Fach-Ebene `unterricht/<ZWEIG>-<FACH>/` entfällt;
`create-lesson` bezieht den Plan aus `lehrplan/<fach>-<zweig>/`.

`create-lesson` (#90) wurde umgebaut: KM-Anforderung statt Unterlagen-Obergrenze,
Arbeitsort `unterricht/` mit `prepared-lessons/NN-slug.html`, kein Nachfragen,
Doppelstunden-Umfang, KM-Vollständigkeit und Beamer-taugliche Code-Boxen.
Erste Anwendung: GRG-WMC auf zentrales `assets/` + selbst-geführte
prepared-lessons umstellen.

- [x] 2026-11-11 — writing-for-agents-Audit abgeschlossen: P4 (`568215c`,
      #133) ergänzt `## Done when` (4–8 verifizierbare Punkte) und
      Trigger-Branches in 17 Skills (issue-workflow, full-sync, orchestration,
      handoff, sync-upstream-skills, create-lesson, lehrplan, homework,
      knowledge-exam, repograde, projectgrade, knowledge-assessment,
      knowledge-persistence, deepseek-search, writing-for-agents, wait-what,
      fork-policy); #131 (`b32d0f2`) bringt „2b. Observed Drift" in
      `knowledge-persistence` plus die Pflicht-Ebene in `AGENTS.global.md`.
      Außer Scope: 6 transplantierte Skills, `grading-shared`/`searxng`.
      Nebenbefund: `codebase-audit` hatte ungültiges YAML im `description`
      (unquoted `": "`) — gequotet, YAML-Sweep jetzt für alle 28 Skills grün.
- [x] 2026-11-11 — Claude-Ära-Frontmatter repariert (`47fd1f9`):
      `disable-model-invocation` in `handoff`, `wait-what`, `protokoll` und
      `to-questionnaire` auf `metadata.opencode/autoinvoke: false` umgestellt,
      `argument-hint` entfernt, `HIDDEN_SKILLS` erweitert; neuer Guard
      `test_no_claude_era_inert_fields` (Suite 125).
- [x] 2026-11-11 — Quiz-Begründungen inhaltlich gegengelesen (#94-Nachlauf):
      53 Dateien/1784 Optionen in PMM/WMC/INFI/SWP, 55 Begründungen korrigiert,
      21 kaputte `data-grund`-Attribute (ASCII-Quote) und eine fehlende
      `data-richtig`-Markierung repariert; maschineller Vollcheck (Präfixe vs.
      `data-richtig`/`data-loesung`) über alle vier Repos grün. Commits in den
      Fach-Repos (`6c233ee`, `a1da493`, `5274752`, `5e3e274`), Reviews dort
      geschlossen, Folge-Issue GRG-PMM#49 für Antwortschlüssel/Prosa-Reste.

## Completed (this cycle)

- [x] 2026-11-22 — Commands dateibasiert, `/tmpissue` auf den vollen
      `issue-workflow` gezogen (#138): `commands/tmpissue.md` verweist jetzt auf
      das Skill (dreistufiges Duplicate-Check-Gate, Entscheidungsmatrix inkl.
      Rückfrage, Trace-Zeile, Sub-Issue-Link, Ansage der Issue-Nummer,
      Löschen nur nach Erfolg). Der Inline-Block `commands.tmpissue` ist aus
      `~/.config/opencode/opencode.json` und dem think-SVN-Template entfernt;
      global geladen wird über den neuen Symlink
      `~/.config/opencode/commands` → `opencode-helpers/commands` (Verifikation:
      `opencode api GET /api/command` listet `tmpissue` mit neuer Description).
      SVN r7903 (think-Template + `topics/svn-config-tracking.md`).
      **Flotten-Rollout 2026-11-22:** `commands`-Symlink auf claw, elite,
      gregor, kik angelegt (elite hatte ihn schon), gregor-Inline-Block live
      entfernt, Repos überall auf `38b89e7`, anschließend per
      `opencode api GET '/api/command?location[directory]=/home/georg'`
      verifiziert — alle fünf Hosts listen die 7 Repo-Commands mit der neuen
      `tmpissue`-Description. gregor und elite dabei per Restart von
      2.2.0/2.2.5 auf 2.3.2 gezogen; kik listet auch auf 2.0.32. murl fährt
      kein opencode. SVN r7904 (`topics/opencode-fleet.md`, inkl. Befund
      „`/api/command` ohne `location[directory]` liefert je nach Server-cwd
      `[]`" und „Restart nach Symlink-Anlage nötig"). **Offen: dell**
      (2026-11-22 nicht erreichbar) — HANDOFF Task 1.

- [x] 2026-11-11 — Flotten-Nachzug (#116, #111, #46, #110, #115, #114):
      dell per SSH von claw erreichbar (Pubkey dauerhaft in
      `dell:~georg/.ssh/authorized_keys`, über think eingetragen); dell auf
      `5627852` gezogen (die `lehrplan`-Fachgruppen-Variante war längst in
      `main`), Unit `Type=oneshot`/2.2.6 aktiv, `Linger=yes`, Symlinks +
      `mcp.deepseek`-Overlay geprüft. STT flottenweit auf `whisper-large-v3`
      (claw beide Bots, think, dell — gregor war korrekt), Bots neu gestartet.
      claw-Orphan-Befund aus 2026-10-17 erledigt (Unit läuft unter systemd).
      `docs/ai/ARCHITECTURE.md` auf `opencode service start`/`cortecs`
      korrigiert. Siehe PITFALLS: npx-Cache-Race beim Bot-Upgrade, gefailter
      Unit-Start bei laufendem Orphan (think, offen)

- [x] #120 2026-11-01 — Noten-TSV + Anrede-Gate: `emit-grade-tsv.py`
      (read-only Probelauf, `--write`), `read-anrede.sh` (Stopp bei fehlender/
      ungültiger `anrede.txt`), Punkte-Sidecars in `repograde`/
      `knowledge-assessment`, `-T`-Lauf-Ordner + Commit für `repograde`,
      Terminologie „Abgabe", `~`/`gits`-Laufumgebung dokumentiert; Tests
      `tests/test_emit_grade_tsv.py` + `tests/test_read_anrede.py`
- [x] #118 2026-10-31 — issue-workflow: Duplicate-Check-Gate vor jeder
      Issue-Erzeugung (3-Schritt-Suche im aktuellen Repo inkl. offener PRs,
      Entscheidungsmatrix mit Pflicht-Rückfrage bei ≥2 Kandidaten,
      Trace-Zeile im Issue-Body); Verweise in `commands/tmpissue.md`,
      `knowledge-persistence`, `codebase-audit`, `stundenwiederholung`
- [x] #111 2026-10-17 — Host-Services: `dotfiles/systemd/user/` (Vorlagen
      `opencode.service` mit `%h`, `oc-tg-bot.service` mit `<HOST>`/
      `<NODE_BIN_DIR>`-Platzhaltern, README) + Host-Abschnitt in
      `ARCHITECTURE.md`; auf `kik` installiert (Linger, `opencode.service` auf
      dem V2-Default `49374`, `oc-tg-bot-kik.service`/`@schurlix_kik_bot`,
      `.env` Mode 600, Übergabe vom ad-hoc-Server); gregor-STT auf
      `whisper-large-v3` gezogen; DECISIONS (Units, STT quality-first)
- [x] #107 CLOSED 2026-10-07 — codebase-audit: neues user-invoked Skill für
      Ganz-Repo-Audit über vier Achsen (Security in-depth, Struktur/Schichten,
      Kopplung/Verschränkung, Architektur/Deep Modules); deterministische
      Werkzeuge zuerst (Selbst-Installation bei Netz, sonst graceful
      degradation), interaktive Steuerung per `grilling`, Report nur im Chat,
      Epic + formal verlinkte Sub-Issues; `commands/security.md` entfernt;
      README (DE+EN) + `docs/ai/ARCHITECTURE.md` angeglichen; Suite grün (83)
      (`15fdd41`)
- [x] #106 CLOSED 2026-10-06 — repo-sync: Remote-Stand am Ende des Laufs sauber
      nachziehen (fetch aller Remotes vor der Messung, ff/rebase-Pull, dirty/
      conflict unangetastet); tote Sekundär-Remotes werden entfernt (nie der
      Upstream, nie der einzige); Report-Keys `diverged`/`fetched`/`pruned`/
      `pull`; Selbsttest (23) + Python-Suite (83) grün; zwei Commits
      (`8c81b9c`, `ddaa29d`)

- [x] #102 CLOSED 2026-10-05 — create-lesson: GitHub Pages als Lernplattform
      (nur `unterricht/` deployt/verlinkt; neuer Bauablauf-Schritt 10 +
      Präludium-8 + Verifikation-12 „index.html-Pflicht")
- [x] #95 CLOSED 2026-09-29 — orchestration: Delegations-Disziplin als
      Drei-Phasen-Routine (Pre-flight/Brief-Bausteine/Post-flight Sweep) +
      Fill-In-Template `delegation-brief.md` + PITFALLS-Cluster
      (cancelled ≠ no-op, stray-Testserver); Vorkehrung nach dem
      Quiz-Malheur (#94)
- [x] #94 CLOSED 2026-09-29 — create-lesson: Quiz-Begründung pro Option
      (`data-grund`), Sofort-Feedback beim Radio-`change`, kein Prüf-Button;
      Skill-Schritt 6 + Verifikation 4; kanonische `assets/quiz.js` (byte-
      identisch) + Markup in PMM/WMC/INFI/SWP migriert; 122 Fragen/427
      Optionen semantisch geprüft (richtige Option „Richtig", übrige „Falsch")
- [x] #92 CLOSED 2026-09-29 — lehrplan: Fach-Ebene (`kompetenzmodule/` +
      KM-keyed Ressourcen am Root) vs. Zweig-Ebene (`<fach>-<zweig>/` mit
      Extrakt + Planung); `unterricht/` ohne Zweig-Fach-Ordner; Kollisions-
      Behauptung entfernt, Restfall-Regel für Mehr-Fächer-Repos
      (`kompetenzmodule/<fach>/`); WMC-Ausnahme um Planungsdateien erweitert;
      Retrofit-Klausel invertiert; `create-lesson`-Planquelle angepasst;
      Test-Suite grün (70)
- [x] #89 CLOSED 2026-09-28 — knowledge-persistence endet mit eigenem Commit + Push: Skill um
      Pflichtschritt „Commit and Push" + Constraint erweitert; `issue-workflow`
      (`commit`, `finish`, Continuous-Issue-Completion, Output Expectations)
      und `commands/knowledge-persist.md` angeglichen; `docs/ai/`-Doku
      aktualisiert; Test-Suite grün (70)
- [x] #90 CLOSED 2026-09-28 — create-lesson: Anforderung ist das
      **KM/Teil-KM**; `Unterlagen/` als kritisch geprüfte *gelebte Praxis*
      (borgen/kopieren erlaubt, keine Obergrenze); Arbeitsort **`unterricht/`**
      mit `prepared-lessons/NN-slug.html` + Tages-README-Vorlage; Klassenordner
      nur per Hand; **kein Nachfragen** (außer Bestellformat);
      Doppelstunden-Umfang, KM-Vollständigkeit und Beamer-taugliche helle
      Code-Boxen als Pflicht + Verifikationspunkte
- [x] create-lesson Aufgabe als erster `## Aufgabe`-Abschnitt (#84):
      Layout-Template, Verifikation, Nachziehen im Skill und die
      Classroom-Material-Konvention in `docs/ai/CONVENTIONS.md`
      angeglichen; Link-Test grün
- [x] Grading-Skill-Konfiguration (#85): `grading-shared` Adresstabelle
      um `4ahwit`/`5ahwit` (Informal) ergänzt; `knowledge-assessment`
      läuft nun auch in einem Git-Working-Tree, ohne Git-Operationen;
      `docs/ai/CONVENTIONS.md` (Grading-Kontext) gespalten
- [x] create-lesson Ablage/Aufgabe/Quiz (#83): Lektionen liegen **immer**
      im Datums-Ordner `<klasse>/YYYY-MM-DD__thema/` (`lesson.html` +
      Tages-README), kein `lessons/`-Ordner mehr; Aufgaben-Referenz im
      Tages-README ist Pflicht; Quiz 1–5 statt 3–5. `SKILL.md`,
      `docs/ai/CONVENTIONS.md` und `docs/ai/DECISIONS.md` angeglichen;
      Suite grün (42, inkl. `test_skill_links`)
- [x] `oc-models-report` Filter matcht „free"-Kosten (#82): `matches()`
      durchsucht zusätzlich den gerenderten Kostenwert (`fmt_cost`), damit
      `--provider groq free` die 0/0-Modelle findet; nur Kosten, keine
      Kontext-/Keyword-Erweiterung; 2 neue Tests, Suite grün (42)
- [x] issue-workflow Auto-Close (#81): erledigte Issues werden autonom
      geschlossen, sobald die vier Sicherheitskriterien erfüllt sind (kein
      Nachfragen mehr); der Vollzug samt Issue-Nummer muss in der finalen
      Nachricht genannt werden; `AGENTS.global.md`, Skill (Purpose, Issue
      Completion, Output Expectations) und README angeglichen
- [x] `oc-models-report --provider <ID>` (#80): exakter, case-insensitive
      providerID-Filter, kombinierbar mit Substring-Filtern
      (`--provider openrouter opus`), provider-only listet alle Modelle des
      Providers; unbekannter Provider → stderr + exit 2; ohne Filter und ohne
      `--provider` → argparse-Fehler; 8 neue hermetic Tests, Suite grün
- [x] create-lesson Quiz-Regel (#78, `6049e7f`): 3–5 Fragen je Lesson
      passungsabhängig, Richtige-Positionen rotieren, je Frage genau eine
      Richtige; Präludium/Verifikation/Nachziehen angeglichen; Tests grün
- [x] create-lesson output rules (#77, `3183819`): shared light/dark toggle
      asset, `## Housekeeping` (Lehrplan · KM-Bezug · Runtime) at the bottom of
      the Tages-README, student-facing "Aufgabe" (= Mitarbeit) instead of
      "Hausübung"; tests green
- [x] `oc-models-report` in-repo (#79): `scripts/oc-models-report` caches the
      verbose model dump under `~/.local/share/oc-models-report/` with 12 h
      auto-refresh (`--refresh`, `--file`); table output byte-identical to
      the old script; hermetic tests added; `~/bin` copy replaced by a repo
      symlink (SVN)
- [x] SearXNG-MCP auf Think mit Gregor als Primary, Claw als Fallback (#74):
      `mcp.searxng.environment` im Repo-Template (`opencode.json`, secret-frei)
      und in der Think-Live-Config; `env.sample`-Primary auf `http://10.8.0.16`
      korrigiert; End-to-End verifiziert (`instance: http://10.8.0.16`).
      Gregor als agentische Schul-Suchinstanz festgehalten (DECISIONS.md
      2026-09-17: think → dell → Schüler-Agents)
- [x] Continuous issue-awareness workflow: `AGENTS.global.md` linked as
      `~/.config/opencode/AGENTS.md`; `issue-workflow` rewritten to proactive
      issue-linked commit/push (green commits only) with modes as manual
      overrides; `orchestration`, `AGENTS.md`, `AGENTS.template.md`,
      README and knowledge files aligned
- [x] P1 fixes: `orchestration` slimmed to a scope-gated policy (367→63
      lines), `telegram-send` skill removed, `projectgrade` follows the
      `grading-shared` missing-email protocol, `AGENTS.md` bootstrap list
      adds `HISTORY.md` (`c4cff84`)
- [x] P2 SSOT consolidation: shared German blocks reference `grading-shared`,
      address table removed from `projectgrade`, class list from
      `knowledge-exam`, point totals only in `knowledge-exam`, `searxng`
      duplicate API table removed (`dbc9bde`)
- [x] P3a progressive disclosure: 8 sibling reference files extracted;
      normative rules stayed inline; `tests/test_skill_links.py` link guard
      added (`070961a`)
- [x] Upstream-skill sync check: no content changes on the 6 transplanted
      skills
- [x] Repo-managed `agents/` directory with `lehrplan-annotator`, symlinked
      via `~/.config/opencode/agents` (prior cycle; still current)
- [x] SearXNG engine chain rework: `brave → google → mwmbl,searchmysite →
      braveapi` (token-gated `< 3` free hits); new envelope fields, per-engine
      mock, rewritten tests
- [x] SearXNG access control: nginx Basic-Auth (shared secret) for UI+API,
      `8888` bound to `127.0.0.1`, `limit_req`; wrapper authenticates from
      `~/.config/opencode/searxng.cred`; local perms locked
- [x] SearXNG skill doc clarified: `brave` is the only default result engine;
      `google` (and the free tier / `braveapi`) are fallback-only; the `< 3`
      gate protects the Brave API token (`039e96d`, `a8dae74`, `f44b905`)
- [x] SearXNG vhost: per-vhost logging (`searxng.access.log`/`.error.log`,
      custom `searxng` format with `rt=`); public `robots.txt` (`Disallow: /`)
      with server-level `X-Robots-Tag` and `proxy_hide_header` to avoid the
      duplicate
- [x] Corrected a misdiagnosis: `systemctl reload nginx` works here; the
      earlier "no effect" observation was a draining old worker answering the
      test request
- [x] SVN `EDV/Deployed` searxng nginx config synced 1:1 incl. backfill
      (`r7424`); `conf.d/{searxng-limits,searxng-logformat}.conf` added
- [ ] **Open**: SVN deployment mirror leaks secrets incl. infra private keys
      (CA/host/SSH/VPN keys, bot `.env`, `EDV/api-keys.txt`); history purge on
      `murl` pending decision (`~/svn/georg/docs/ai/HANDOFF.md` Task 5)

## Pending

- [x] dell replication (2026-10-28): repo sync (`069c332` → `6f01376`),
      `~/.config/opencode/{agents,skills,commands}`-Symlinks auf den Clone
      vorhanden, Such-Overlay auf `mcp.deepseek` (DeepSeek primär, privates
      SearXNG als Fallback) umgestellt — rollout step 2 after think done.

## Blockers

None

## Next Session Suggestion

Der Skill-Audit (P1–P4 + Observed Drift) und der #94-Nachlauf sind abgeschlossen.
Offen ist nur GRG-PMM#49 (Antwortschlüssel `KM7-03/q10`, drei Fragen ohne
richtige Option, zwei Prosa-Widersprüche) — inhaltliche Entscheidungen am
Lektionstext, kein Skill-Thema. Dazu die drei HANDOFF-Punkte ohne Termin:
#92-Folge-Migration in den Fach-Repos, PMM-Ablagemodell angleichen, SVN-Task 5
(Credentials/History-Rewrite).
