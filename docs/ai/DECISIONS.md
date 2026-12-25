---
type: Decisions
title: Architectural Decisions
description: Architectural and technical decisions still in force, with rationale.
tags: [helpers, decisions]
generated: { by: opencode/knowledge-persistence, at: 2026-12-25T21:43:17Z }
status: stable
---
# Architectural Decisions

Records architectural and technical decisions with rationale.
Each entry documents WHAT was decided and WHY.

## 2026-12-25: Täglicher Issue-Triage-Lauf — Skill `issue-triage` + Agent `issue-labeler` (#336)
- **Choice**: Neuer beworbener Skill `skills/issue-triage/SKILL.md` und flacher Subagent `agents/issue-labeler.md` (`mode: subagent`, Modell-Pin `deepseek/deepseek-flash`). Ein Tageslauf führt für die offenen GitHub-Tickets eines Repos Phase 1 der Issue-Pipeline aus — Planner (`issue-planner`), Frage-Sieb, für `ready to ride on`-Kandidaten zusätzlich der autonome Plan-Review-Loop (`issue-reviewer`, frische Reviewer-Session, Delta-Briefs, maximal 5 Runden, `ESCALATE` ⇒ Blocking-Items als Owner-Fragen) —, postet genau **einen** Plan-Kommentar mit Marker `<!-- issue-triage-plan -->` (Re-Run: per `gh api --method PATCH` in place) und setzt danach genau ein Label: `ready to ride on` oder `open questions`. Auswahl: Issues ohne beide Labels und ohne Ausschluss-Label (`owner-verdict`, `wontfix`, `duplicate`, `not now`), Deckel `MAX_NEW_ISSUES_PER_RUN = 5`, älteste zuerst; offene PRs nur im Bericht. Fremd-Autoren-Tickets (Autor != Repo-Owner) erhalten immer die Owner-Frage „Anfrage von @<author> annehmen?" ⇒ `open questions`; Größenklasse `epic` ⇒ `open questions`. Rückweg aus `open questions` nur bei einem Repo-Owner-Kommentar neuer als der Marker-Kommentar (Fremd-Kommentare zählen nie als Antworten): Planner faltet ein → Frage-Sieb über neue/geänderte Fragen → Plan-Review-Loop (frische Session, max. 5 Runden); nur `approved` wechselt auf `ready to ride on`, `objections`/`ESCALATE` bleibt `open questions`. Der Lauf implementiert nichts, committet/pusht nicht, legt keine Issues an, schließt keine Issues, startet keinen `issue-worker`. Schreibgrenze: Edit nur unter `/tmp/opencode-*/**`, Shell nur `gh *` (destruktive `gh`-Denies; N1 übernommen: `gh api *` deny, nur `gh api --method PATCH *` allow), `git` nur enge Les-/Sync-Muster; Subagenten nur `issue-planner`/`issue-reviewer`. End-of-Run-Integritätscheck (Basiszeile vor erstem Dispatch, am Ende `git -C <clone> status --porcelain` und `git -C <clone> log origin/<trunk>..HEAD` leer, im Bericht belegt; nicht leer ⇒ Fehler, keine Selbstreparatur, keine weiteren Labels). Host-lokal (nicht in Git) einmalig: Labels `ready to ride on`/`open questions` und eine OpenCode-Automation **nur für `polished-recognition`** (`cron 0 4 * * *`, `tz Europe/Vienna`, Aktion Prompt → `{subagent: "issue-labeler", model: "deepseek/deepseek-flash"}`); für `opencode-helpers` keine Automation. Test-Guard `tests/test_issue_triage.py` pinnt Frontmatter, Permission-Reihenfolge, Labels, Marker, Deckel, Rückweg-Kette, Integritätscheck und Automation-Payload. Stufe 2 (Umsetzung eines `ready to ride on`-Tickets durch Plan-Review **und** Code-Review) nur als Notiz: Owner-Entscheid Q5 „ohne Zeitspanne, einfach wenn der Owner findet, die Zeit ist reif" (keine Wartezeit-Frist, keine automatische Zeitschwelle); nicht in #336 gebaut, als HANDOFF-Task 13 notiert.
- **Reason**: Der Owner will offene Tickets täglich vorsortiert sehen: `ready to ride on` = Plan steht, gesiebt, plan-reviewed, keine Owner-Frage offen; `open questions` = der Owner muss entscheiden und bekommt Antwortvorschläge. Der Lauf ist die erste Hälfte der bewährten Pipeline (Planer + unabhängiger Reviewer aus anderer Modellfamilie), ohne Code zu schreiben oder Issues zu schließen; die Labels machen die Owner-Queue lesbar. Die Kostengrenze sind der Deckel von 5 neuen Tickets und das 5-Runden-Budget des Plan-Reviews.
- **Considered**: Ein Tag Karenz vor `ready to ride on` (verworfen — Owner-Entscheid Q5: keine Zeitspanne, der Owner signalisiert die Reife); offene PRs mitplanen/labeln (verworfen — Q3: nur berichten, PR-Behandlung ist eine spätere Phase); Fremd-Autoren-Tickets ignorieren oder automatisch `open questions` ohne Frage (verworfen — Q2: mitplanen, aber immer sichtbare Owner-Frage „annehmen?"); Plan-Review im Tageslauf weglassen (verworfen — Q1: ja, das Gate läuft autonom mit); Owner-Kommentare als jede beliebige Antwort werten (verworfen — Sieb Q4: nur Repo-Owner-Kommentare zählen, Fremd-Kommentare lösen nichts aus); `timeout` im Automation-Payload setzen (verworfen — laut OpenAPI-Schema gilt `Automation.CreatePayload.timeout` nur für Code-/Shell-Aktionen, „Max run duration for code and shell only"; für eine Prompt-Aktion kein harter Kosten-Deckel).
- **Tradeoff**: Bewusste Abweichung von #146: das 5-Runden-Budget des Plan-Review-Loops steht als Regel im Skill-Text statt in `scripts/pipeline-state.py`, weil der Tageslauf keinen Orchestrator-State hat (und `pipeline-state.py` nicht angefasst wird); ein Modellgedächtnis zählt nicht — die harte Regelzeile (frische Session, Delta-Briefs, max. 5, nur `approved` beendet, sonst `ESCALATE`) ist im Skill und im Guard gepinnt. Die Runtime verlangt für ein Prompt-Ziel mit `subagent` eine Eltern-Session: der Automation-Eintrag braucht eine `sessionID` (deren Session wird vorher im Zielverzeichnis angelegt; Plan §4.5 nannte sie nicht, die API lehnte ohne sie mit „A prompt to a subagent needs a session to be its parent" ab) — Skill-Befehl entsprechend korrigiert. `Automation.Info.lastOutput` enthält nur die Spawn-Zeile („Started subagent ses_…"), nicht den Abschlussbericht; der Bericht steht im Kind-Session-Verlauf. **Restrisiko:** `issue-planner`/`issue-reviewer` haben weiterhin Shell `*` allow; der Labeler ändert den Klon nicht selbst und der End-of-Run-Integritätscheck macht Abweichungen sichtbar (Detektion, keine technische Isolation). **Nebenbefund Smoke-Run (Security):** Der Planner las `~/.local/share/opencode/auth.json`; der öffentliche #332-Kommentar nennt Pfad und vorhandene Provider-Keys (keine Schlüsselwerte, Pattern-Scan leer). Planner/Reviewer dürfen keine Credential-Stores öffnen; die Regel steht jetzt in Skill/Agent, eine Deny-Regel für Credential-Store-Reads ist als HANDOFF-Task 14 notiert. Ein fehlgeschlagenes Issue bricht den Lauf nicht ab und wird am nächsten Tag erneut versucht; scheitert der Label-Aufruf nach dem Kommentar, bleibt das Issue ungelabelt und der Re-Run aktualisiert den Marker-Kommentar in place.
- **Verification**: `python3 -m unittest tests.test_issue_triage -v` 16 Tests grün; `python3 -m unittest discover -s tests -v` 258 Tests grün. Bootstrap: Labels `ready to ride on`/`open questions` in `georgernstgraf/polished-recognition` angelegt; Automation `aut_2af0cb3b6001zgI7GK6SWR567j` (`polished-recognition — daily issue triage`, `cron 0 4 * * *`, `tz Europe/Vienna`, `status active`, `to.subagent issue-labeler`, `to.model deepseek/deepseek-flash`, parent session `ses_d50f35593ffeN3gQJ2FUvRoLFP`). Smoke-Run (runCount 1): fünf Issues erfasst — #129/#130/#332 `open questions` (mit Antwortvorschlägen + Transparenzzeilen), #330/#336 `ready to ride on` (Plan-Review `approved`, #330 in Runde 2 nach 1 Blocking-Item, #336 in Runde 1), je genau ein Marker-Kommentar (IDs 8076738860, 8076738817, 8076738811, 8076812862, 8076738814), kein Issue geschlossen, Bericht mit `Integrität Status: leer`/`Integrität Log: leer`. Idempotenz-Run (runCount 2): „Nichts zu tun", Kommentarzahlen unverändert, keine neuen Labels, Integritätszeilen leer. Aufräumen #336 vor dem Close: Triage-Kommentar 8076738814 gelöscht, Label `ready to ride on` entfernt; #336 trägt wieder kein Triage-Artefakt, die vier übrigen Tickets behalten ihre Labels/Kommentare.
- **Issue**: #336 (`71e5fe6`)

## 2026-12-22: Lernplattform-Muster als eigener Skill `lernplattform` (#178)
- **Choice**: Das Webauftritt-Muster (Lesson-Manifest `assets/lessons.js`, Docs-Sidebars `assets/nav.js`, Loader-Reihenfolge, CSS-Block in `assets/lesson.css`, Landing Page `#lesson-index`, Pages-Deploy) und das Rollout-Rezept leben als Skill `skills/lernplattform/`; GRG-PMM bleibt Referenz-Implementierung, `nav.js` wird ab `(function () {` byte-identisch übernommen, Änderungen am Muster entstehen zuerst in GRG-PMM. Kein Code/CSS im Skill. `create-lesson` verweist im Abschnitt „Lernplattform“ auf den Skill; ein Repo ohne Manifest wird beim Lesson-Bau nicht migriert (Navigator-Weg bleibt), der Rollout ist ein eigener Auftrag. README DE/EN führen den Skill.
- **Reason**: Bisher lebte das Muster nur im Code von GRG-PMM; `create-lesson` nannte Manifest und Docs-Panels, beschrieb aber weder Aufbau noch Ausrollen. Der Skill macht das Muster auf weitere Unterrichts-Repos (Stand 2026-12-22: GRG-SWP #16, GRG-INFI #29, GRG-WMC #21) ausrollbar, ohne Code zu duplizieren.
- **Considered**: Muster in `create-lesson` integrieren (verworfen — Lesson-Inhalte und Repo-Infrastruktur sind getrennte Branches, `create-lesson` würde gesprawlt); Code-Kopie im Skill (verworfen — driftet gegen GRG-PMM, Single Source of Truth).
- **Tradeoff**: Der Skill beschreibt Stellschrauben je Repo (Negative-Margin, Schrift-Stacks, `.baustein`, Touch-Ziel, Einrückung, Bootstrap-Nachrüsten) und erwartete Browser-Werte; er muss wie alle Skills gepflegt werden. Die drei Rollout-Issues werden nur als Stand 2026-12-22 genannt, Details stehen in GRG-PMM.
- **Issue**: #178 (`a0e56f3`)

## 2026-12-18: Praxisabgabe-Modus für knowledge-assessment + Ersatz-Gate (#160)
- **Choice**: `knowledge-assessment` kennt jetzt zwei Modi: Modus A Knowledge-Check (Checkbox-Abgaben, Gate `verify-knowledge-points.py` vor der Aggregation) und Modus B **Praxisabgabe** (generisch: Ordner-Abgabe gegen eine Lösungsdatei mit Punkteschlüssel; Net.FX-Export als dokumentierte Ausprägung: Abgabeordner `pmm00XX (Vorname Nachname)`, `settings.ini`-Lehrpersonenkonto ausschließen, `.LOG/`/`vorbereitung/` nicht werten). Neues stdlib-Gate `skills/grading-shared/verify-practice-points.py` (read-only, Exit 0/1, `--max`, `--quiet`) prüft die Kette Sidecar (`kind: homework` + `title`) == `GRADINGS.md`-Spaltensumme/`Gesamt` == E-Mail-Satz `insgesamt X von Y Punkten` == `EMAIL.json`-Objektmenge == `noten.tsv` (kaufmännisch gerundet); **nie** `verify-knowledge-points.py` im Praxisabgabe-Modus. Gate läuft nach `aggregate-emails.py` und `emit-grade-tsv.py --write` vor dem Commit; nach jeder Artefakt-Korrektur zuerst Aggregation/TSV neu, dann Gate (B1).
- **Frage-Sieb (Q1–Q5)**: Q1 neues stdlib-Gate (Reihenfolge nach Aggregation, B1 `EMAIL.json`-Objektmenge); Q2 Adressregel `Lauf-Ordner → früherer Kohorten-Lauf-Ordner (read-only) → LDAP-Fallback → STOP` **nur** für Praxisabgabe, WÜ behält `vacuum.db` im CWD beim Start, Sidecar ohne `*_email.json` = Gate-Fehler (B2); Q3 neue Temp-Pfade `/tmp/opencode-<username>/`, #147 bleibt offen; Q4 Drift-Fixes in `commands/knowledge-assess.md`, README DE/EN, `CONVENTIONS.md` Z. 43/49/64/68/69 (B4: Prozent-/0-100-Pflicht nur `repograde`, `projectgrade`/`knowledge-assessment` ausgenommen), `ARCHITECTURE.md`; Q5 Modus generisch, Repo-Prüfungen (`__repos/`, `Endbewertung /100`) außerhalb. B3 Zahlen-Notation: Sidecar `26.5`, `GRADINGS.md`/E-Mail `26,5`, `noten.tsv` `27`; Gate parst `Decimal` mit Komma exakt.
- **Reason**: Der Dezember-Net.FX-Praxistest (`GRG-PMM-T/5ahwit/2026-12-09_plf/`) lief nur über eine dokumentierte Ausnahme am Checkbox-Gate vorbei; jetzt ein regulärer, dokumentierter Modus mit mechanischer Summenprobe statt Ausnahme-Doku.
- **Considered**: Checkbox-Gate auf Praxisordner erweitern (verworfen — strukturell unanwendbar); `emit-grade-tsv.py`/`aggregate-emails.py` ändern (verworfen — `kind: homework` + `title` liefert die Kopfzeile bereits); Adress-Ausnahme auf WÜ ausweiten (verworfen — Verhaltensänderung außerhalb #160); Beweis-Punkt-Regel/Code-Ausführung je Lauf neu erfinden (verworfen — im Skill festgehalten).
- **Tradeoff**: Das Gate bindet das Format (`GRADINGS.md`-Tabelle mit `Gesamt`, E-Mail-Satz, Komma-Notation) — Formatdrift schlägt laut fehl statt still grün; ein Sidecar ohne E-Mail stoppt jetzt statt „ohne E-Mail" durchzulaufen; #147 (alte `/tmp/opencode/`-Zeilen) bleibt offen.
- **Verification**: `python3 -m unittest tests.test_verify_practice_points -v` 27 Tests grün; Gesamt-Suite 239 Tests grün; V4 am echten Lauf-Ordner read-only: `verify-practice-points.py --max 40` Exit 0 (17 points.json, 17 GRADINGS.md-Zeilen, 17 E-Mail-Dateien, 20 noten.tsv-Zeilen — OK); `GRG-PMM-T` danach `git status --short` leer.
- **Issue**: #160

## 2026-12-17: README bleibt zweisprachig; Inspirations-Links und Homepage auf github.io (#173)
- **Choice**: README behält die bestehende zweisprachige Struktur (DE zuerst, EN als Spiegel), alle neuen Abschnitte erscheinen in beiden Hälften. Neu sind Inspiration & Credits (Matt Pocock, Lauren Tan/Poteto, Better Stack), eine vollständige Feature-Liste (9 Commands, 31 Skills, 5 Agents, je 2–3 Sätze, Modellspalte bei Agents, versteckte Skills markiert) und eine Installationsanleitung mit zwei Wegen (globales `~/.config/opencode`-Symlink-Setup inkl. `agents` und `AGENTS.md` → `AGENTS.global.md`; Projekt-Setup; optionale Hooks/Shell-Funktionen). Die Inspirations-Links stehen zusätzlich auf der Homepage im separaten Repo `georgernstgraf/georgernstgraf.github.io`.
- **Reason**: Nutzerentscheidung in der Frage-Runde zu #173 („Stay bilingual", „Github.io", „Both ways + hints"); die frühere DE-Priorität bleibt für die Zielgruppe (HTL-Lehrpersonen und Schüler) erhalten, das Repo bleibt öffentlich und englischsprachig.
- **Considered**: Englisch-only (vom Planner vorgeschlagen, vom Nutzer abgelehnt); Links nur im README statt auf der github.io-Homepage (abgelehnt); Feature-Beschreibungen als Einzelabschnitte (abgelehnt, Tabellen mit Modellspalte bleiben); Verweis aufs Profil-Repo statt github.io (abgelehnt).
- **Tradeoff**: Die Feature-Liste ist eine Momentaufnahme der Frontmatter; es gibt keinen Test, der README gegen `commands/`, `skills/`, `agents/` prüft (nur manueller Inventar-Check). Die Homepage-Änderung liegt in einem zweiten Repo mit eigenem Issue.
- **Verification**: `python3 -m unittest discover -s tests -v` 212 Tests grün; Inventar-Check über alle 45 Namen ohne Ausgabe; die drei neuen Links per curl HTTP 200; README-Commit `975fe5c`, Homepage-Commit `b22cefd`.
- **Issue**: #173

## 2026-12-19: Reviewer-Kontext klein halten — Lesedisziplin, Delta-Briefs, frisches Plan-Review (#176)
- **Choice**: `agents/issue-reviewer.md` hat eine Lesedisziplin (erst `rg -n`, dann `sed -n 'a,bp'` um die Belegstelle; Outputs deckeln mit `head`/`sed -n`/`git diff -U2`; unabhängige Prüfungen in einem Shell-Aufruf; keine Erkundung ohne Bezug; in Folgerunden nur offene Blocking-Items und geänderte Zeilen). Plan-Review startet immer eine frische Reviewer-Session; die Frage-Sieb-Session wird als `reviewer_a` protokolliert, aber nicht ins Plan-Review mitgenommen (ersetzt durch die frische Session). Innerhalb der Plan-Review- und Code-Review-Schleifen gelten die bestehenden 30-%-Reuse-Regeln, Code-Review übernimmt `reviewer_a` weiterhin nur unter 15 %. `skills/issue-pipeline/SKILL.md` beschreibt die Briefs: Plan-Review erster Brief mit zu prüfenden Plan-Ankern, Delta-Briefs nur Item-IDs + Antworten + geänderte Stellen, Code-Review-Brief mit `base`-SHA, `git diff --stat` und berührten Testdateien.
- **Reason**: Bei GLM Reviewer A waren ~170k Kontext bei 2,2M Cache-Reads zu beobachten (~13 Tool-Runden): jede Runde kostet den kompletten bisherigen Kontext erneut. Der größte Hebel ist weniger Runden und kleinerer Startkontext, nicht weniger Prüftiefe. Die Sieb-Session trug ihren Ballast sonst durch alle Plan-Review-Runden.
- **Considered**: Nur Lesedisziplin (zu wenig — Sieb-Ballast bleibt); Reuse-Schwelle pauschal auf 15 % (verworfen zugunsten der klaren Grenze „Plan-Review immer frisch", Code-Review behält 15 %); mechanisches Vorprüfskript (bewusst separat verschoben).
- **Verification**: `python3 -m unittest tests.test_issue_pipeline -v` 28 Tests grün (inkl. neuer `ReviewerHygieneTest`), Gesamt-Suite 240 Tests grün; Commit `2c69c82`.
- **Issue**: #176

## 2026-12-17: Read-only `sessions` MCP + Session-Wiederverwendung in der Issue-Pipeline (#172)
- **Choice**: Neuer versteckter Skill `session-context` mit dem stdlib-MCP-Server `skills/session-context/scripts/opencode-session-context` (registriert als `sessions`, Tools `status`/`list`/`find`); er liefert **nur Daten**: `context.tokens` (letzter fertiger Assistant-Schritt `input + cache.read + cache.write + output`), `context.limit`, `context.percent`, `context.headroom`, Last-Step-/kumulative Tokens und Cost, `state` (active/idle), `outcome`. Keine Schwellen, kein `verdict`, keine Session-Mutation. Die Policy steht allein im `issue-pipeline`-Skill als benannter Block: Planner/Worker-Folgerunden/Reviewer-A-Plan-Review/Reviewer B `context.percent <= 30` (seit #176 startet das Plan-Review immer frisch, die Frage-Sieb-Session wird nicht wiederverwendet); Worker-Start übernimmt die Planner-Session bei `< 15 %` (per `agent="issue-worker"`); Reviewer B übernimmt Reviewer A bei `< 15 %`, sonst frische Session B. Rotation nur an Phasen-/Rundengrenzen und nicht bei kleinem Rest bis Close (Cost Guard: frische Session zahlt Onboarding-Input und Denk-/Output-Tokens erneut). Session-IDs stehen im Pipeline-State (`"sessions": {planner, reviewer_a, reviewer_b, worker}`, Subkommando `session --role R --id SES`), damit sie Orchestrator-Neustart und Kompaktierung überleben; Wiederfindung über `sessions.find` mit Agent, Verzeichnis und `#<N>` im Titel. Ein absoluter 150K/200K-Cap wurde bewusst verworfen: reine Prozentwerte skalieren mit dem Modellfenster und vermeiden frühe, teure Neustarts.
- **Reason**: Zwei Optimierungsachsen — Context-Rot-Qualität (Evidenz: effektive Kontexte deutlich unter beworbenem Fenster, Querschnitts-Rot beginnt bei 1M-Modellen früh) und bezahlte Onboarding-Denkzeit jeder frischen Session (gemessen: ~45 % der Planner-Sessionkosten in den ersten 8 Schritten; Reviewer erreicht 60–75K Prompt-Tokens schon bei der ersten Prüfung). Der MCP trennt Messung von Policy; der Skill hält die Schwellen an einer Stelle änderbar für künftige Modelle (GLM-5.3 Flash, Kimi K3.1 Pro). Verifikation: `subagent(sessionID=..., agent=...)` schaltet den Agenten einer bestehenden Session um (Wegwerf-Test `issue-planner` → `issue-worker`, Session danach gelöscht).
- **Considered**: Schwellen/Defaults im MCP (verworfen — ein read-only Daten-Tool darf keine Policy tragen, sonst driften Tool und Skill); fester absoluter Token-Cap 150K/200K (verworfen — 200K-Modelle würden bei 150K = 75 % weiterverwendet, falls der Cap allein gilt; im AND mit Prozenten greift er nur bei 1M-Fenstern, wurde aber wegen Onboarding-Kosten ganz fallen gelassen); MCP mit Dispatch/Frische-Start (verworfen — `subagent`-Tool behält Child-Verknüpfung, Permissions, Interrupt und Background-Results); Schwellen nur in `pipeline-state.py` (verworfen — der State ist ein Zähler, keine Policy-Engine).
- **Tradeoff**: 30 % bei 1M-Fenstern sind 300K Tokens — qualitativ spät laut Context-Rot-Studien; wird bewusst gegen Onboarding-Kosten abgewogen und kann im Skill-Block gesenkt werden. Cross-Parent-Resume (neue Orchestrator-Session übernimmt alte Kind-Session) ist nicht eigens verifiziert; falls `subagent(sessionID=...)` dort scheitert, greift der dokumentierte Frischstart-Fallback mit vollem Brief und Verdict-Dateien. Der MCP ist auf die lokale API auf demselben Host begrenzt (`service.json`).
- **Verification**: Hermetische Suite `tests/test_session_context_mcp.py` (8 Fälle: Protokoll, Füllformel/Prozent/Headroom, fehlende Session/Modell-Limit, List/Find-Filter+Exclude, Active-Flag, Service-Datei-Auth/0.0.0.0-Normalisierung) + `tests/test_issue_pipeline.py` (`session`-Subkommando, Rollen-/ID-Validierung); Gesamt-Suite 212 Tests grün; Live-Check `opencode mcp list` (`sessions connected`) und `tools.sessions.status` gegen den laufenden Server. Host-Registrierung in think `~/.config/opencode/opencode.json`; andere Hosts ziehen den Eintrag beim nächsten Rollout nach.
- **Issue**: #172

## 2026-12-16: Restart-Timer auf 1h — nichts Aktives wird unterbrochen (#169)
- **Choice**: `hooks/schedule-restart.sh` plant den Restart mit `--on-active=1h` statt 10s; der Transient heißt jetzt `oc-sched-restart` (vorher `oc-post-push` — der Name war push-spezifisch, der Restart feuert seit #168 auch nach Pulls). Koaleszenz unverändert: erster Trigger plant, weitere Trigger im Fenster bekommen „already pending".
- **Reason**: Georg, 2026-12-16: „wir können den timer bitte unconditional 1h nach dem pull feuern lassen, dann wird nix unterbrochen". Bei 10s starb die Session, die ausgelöst hatte, quasi sofort; bei 1h ist das auslösende Ereignis (Session-Start-Pull, Push-Commit) längst abgearbeitet, und der Restart landet, während ohnehin nichtsSENSibles läuft. Ein Burst-Tag koalesziert auf genau einen Restart eine Stunde nach dem ersten Trigger.
- **Considered**: Timer bei jedem neuen Trigger verschieben (verworfen — dauerhaft aktive Tage schoben den Restart endlos auf; „unconditional" heißt: +1h ab dem ersten Trigger, Punkt); Restart-Window per Env konfigurierbar (verworfen — YAGNI, ein Wert trägt heute auf allen Hosts); alten Namen `oc-post-push` behalten (verworfen — irreführend im `systemctl --user list-timers`-Output, und die Umbenennung kostet nur den harmlosen Doppelschuss, falls genau im Liefer-Pull noch ein Alt-Transient pendet).
- **Tradeoff**: Das Transient ist volatil — ein Reboot im Fenster verliert den geplanten Restart, was nichts kostet (nach dem Reboot startet die enabled-Unit ohnehin frisch). Wer 1h nach dem Trigger noch in derselben Session arbeitet, wird trotzdem unterbrochen — das ist der „unconditional"-Anteil der Entscheidung.
- **Verification**: `tests/test_scheduled_restart.py` auf 1h + `oc-sched-restart` gezogen (Assertions `--on-active=1h`, `--unit=oc-sched-restart`, `reset-failed oc-sched-restart`); Gesamt-Suite grün vor dem Commit.
- **Issue**: #169

## 2026-12-16: Der verzögerte opencode-Restart feuert auch nach einem Pull mit Inkommenden (#168)
- **Choice**: Die Restart-Planung aus `hooks/pre-push` (#165) zieht in das gemeinsame `hooks/schedule-restart.sh` um (Muster wie `sync-units.sh`); `hooks/pre-push` wird dünner Wrapper (dräniert stdin, „nichts zu pushen" → still raus). `hooks/post-merge` macht nach einem Pull mit Inkommenden jetzt zwei Schritte: erst der Unit-Sync (`sync-units.sh` + `daemon-reload`), dann `schedule-restart.sh post-merge` — derselbe `systemd-run`-Transient `oc-post-push` (`--on-active=10s`, eigene Cgroup), dasselbe Opt-in per `.git/opencode`-Symlink, dieselben Guards, dieselbe Koaleszenz. `skills/full-sync/scripts/full-sync.sh` exportiert `OC_NO_SERVICE_RESTART=1` für seine Pulls.
- **Reason**: Georg wollte den Restart auch beim Pull („sollte eigentlich auch bei einem pull passieren, wo was reinkommt") — frisch gezogene Skills/Agents und das Binary-Upgrade werden erst mit einem Neustart wirksam. `post-merge` ist genau der richtige Haken: git ruft ihn nur bei echtem Merge/FF auf, ein „Already up to date"-Pull erreicht ihn nie — „wo was reinkommt" ist also git-seitig gelöst. Der `full-sync`-Schutz ist zwingend: Er pullt selbst in der Agent-Session; ohne Opt-out würde der geplante Restart den Lauf 10s nach dem ersten Inkommenden töten — sein eigener Restart bleibt in den `--host-steps`.
- **Considered**: Restart-Logik in `post-merge` duplizieren statt auszulagern (verworfen — zwei Kopien der Guards driften, das sync-units-Muster hat sich bewährt); auch `post-rewrite` anschließen (verworfen — Rebase/Amend bringt selten Fremdes rein, bei Bedarf nachziehen); full-sync-Interaktion dem Zufall überlassen (verworfen — ein mitten im Sync getöteter Lauf ist genau der Schaden, den #153 vermeiden wollte); Pull-Restart ohne Verzögerung direkt nach dem Sync (verworfen — der `daemon-reload` des Sync und der Checkout sollen fertig sein, und die 10s koaleszieren Burst-Pulls/Pulls auf ein einziges Restart-Ereignis).
- **Tradeoff**: Auch der pullende Host-Workflow stirbt jetzt 10s nach einem Inkommenden (Session-Ende ist gewollt; der Alltag ist `git pull` beim Session-Start, danach Neustart). Im Test-Repo `test_unit_sync.py` fehlt `schedule-restart.sh` im Seeding — der neue post-merge-Wrapper überspringt ihn still (Existenz-Guard) und der alte Sync-Test bleibt unverändert grün. Ein „Already up to date"-Pull feuert nicht (git-seitig) — gewollt, kein eigener Empty-Guard nötig.
- **Verification**: Hermetische Suite `tests/test_scheduled_restart.py` (15 Fälle: Guard-Set per pre-push, leeres stdin, Koaleszenz, post-merge-Planung mit Label, Sync+Planung in der Reihenfolge Reload→Schedule, Sync ohne Scheduler-Script, echter `git pull --ff-only` über `core.hooksPath hooks`, Exec-Bit je 4 Hook-Dateien); Gesamt-Suite 203 Tests grün vor dem Commit. Doku-Nachzug: PITFALLS (#153-Eintrag), CONVENTIONS, dotfiles/README.md, dotfiles/systemd/user/README.md, README-Baumzeile.
- **Issue**: #168

## 2026-12-15: pre-push-Hook — verzögerter opencode-Restart nach dem Push, Opt-in per .git-Symlink (#165)
- **Choice**: `hooks/pre-push` plant nach jedem Push mit Inhalt einen verzögerten, entkoppelten Restart des opencode-Daemons: `systemd-run --user --unit=oc-post-push --on-active=10s <opencode-binary> service restart`. Aktiv ist der Hook nur in Clones mit einem Symlink `.git/opencode` → absoluter Pfad auf das opencode-Binary; ohne den Symlink endet er still. Guards, immer Exit 0: leeres stdin (nichts zu pushen), `OC_NO_SERVICE_RESTART=1`, misslungene Symlink-Auflösung, fehlende `opencode.service`, kein User-Bus, kein `systemd-run` — je ein WARN. Burst-Pushes koaleszieren auf den festen transienten Namen (`systemctl --user reset-failed oc-post-push` räumt einen hängengebliebenen Failed-Unit weg).
- **Reason**: Git hat keinen post-push-Hook; `pre-push` ist der einzige client-seitige Push-Hook. Ein Restart reißt die aufrufende Agent-Session ab (PITFALLS), und ein Restart im `pre-push`-Durchlauf würde den laufenden Transfer töten — deshalb ausgerechnet im „pre“-Hook ein `systemd-run`-Transient: eigener Cgroup außerhalb von `opencode.service`, 10s Verzögerung, der Transfer läuft fertig, dann stirbt die Session (das Binary-Upgrade kommt über `ExecStartPre= opencode upgrade` beim Neustart). Der Symlink in `.git` ist das bewusste Opt-in pro Clone (versioniertes `hooks/` landet per Pull auf allen Hosts — nur wo Georg den Restart will, liegt der Symlink) und ersetzt zugleich die PATH-Suche: Hook-Umgebungen (IDE, cron, Agent) haben `~/.opencode/bin` selten im PATH, der Symlink liefert den absoluten Binary-Pfad ohne Lookup; zusätzlich prependet der Hook `$HOME/.opencode/bin` für Kindprozesse.
- **Considered**: Direktes `opencode service restart` im Hook (verworfen — läuft in der Cgroup des Service, tötet den laufenden Push und dann sich selbst); `sleep`-Hintergrundkind statt `systemd-run` (verworfen — bleibt in der Service-Cgroup und stirbt beim geplanten Stop); Restart in post-merge/post-rewrite nachziehen (verworfen — Restart bei `git pull` macht jeden Hintergrund-Pull zur Gefahr, genau die #153-Regel); Aktivierung über `git config` statt Symlink (verworfen — config ist unsichtbarer als ein physischer Symlink und trägt keinen Binary-Pfad); Binary nur über PATH suchen (verworfen — genau das unzuverlässige Lookup).
- **Tradeoff**: 10s sind eine Heuristik — ein außergewöhnlich langer Push könnte den Restart noch erleben und abgebrochen werden (lokales Repo bleibt intakt, erneuter Push holt nach); bei diesem Text-Repo ist der Transfer real in unter einer Sekunde. Ein fehlgeschlagener oder abgelehnter Push mit Ref-Zeilen löst trotzdem einen geplanten Restart aus (pre-push sieht das Ergebnis nicht). `core.hooksPath hooks` muss pro Clone gesetzt sein (bestehende Regel) — ohne sie läuft auch dieser Hook still.
- **Verification**: Hermetische Suite `tests/test_pre_push_restart.py` (12 Fälle: kein Symlink still, reguläre Datei zählt nicht, `OC_NO_SERVICE_RESTART`, leeres stdin, geplanter Restart mit `oc-post-push`/`--on-active=10s`/absolutem Binary-Pfad + `reset-failed`, dangling Symlink WARN, fehlende Unit WARN, kein User-Bus WARN, fehlendes `systemd-run` WARN, Koaleszieren, echter `git push` über `core.hooksPath hooks`, Exec-Bit); Gesamt-Suite 200 Tests grün vor dem Commit. Bootstrap think: `ln -s "$HOME/.opencode/bin/opencode" .git/opencode` nach dem Shipping-Push.
- **Issue**: #165

## 2026-12-15: Issue-Pipeline-State explizit selektieren + `archive` (#158)
- **Choice**: Jedes State-Subkommando von `skills/issue-pipeline/scripts/pipeline-state.py` (`show`, `comment`, `enter`, `base`, `verdict`, `budget`, `phase`) akzeptiert `--repo OWNER/REPO --issue N` und adressiert `<tmpdir>/issue-pipeline/<owner>-<repo>-<issue>.json` direkt; `--repo` und `--issue` sind nur gemeinsam gültig. Ohne Selektor bleibt die Enumeration als Einzeldatei-Fallback (bei 0 oder ≥2 Dateien Exit 1 mit Hinweis auf `--repo`/`--issue`). Neues Subkommando `archive` verschiebt eine State-Datei nur aus Phase `closing` atomar (`os.replace`) nach `<tmpdir>/issue-pipeline/archive/` und lehnt aktive Phasen ab. `SKILL.md` führt `TARGET="--repo <owner>/<repo> --issue <N>"` an allen `$STATE`-Aufrufen und ruft `archive` in Phase 5 nach dem autonomen Close. Die Pfadbildung `<owner>-<repo>-<N>.json` und die Verzeichnisstruktur bleiben unverändert.
- **Reason**: Das per-User-`tmpdir` ist über Sessions und Repositories geteilt; ein fertiger State eines anderen Repos blockierte `comment`/`enter` mit „expected exactly one state file, found 2“ (#288, #290, PITFALLS-Befund aus #155). Ein expliziter Selektor macht parallele Pipelines sicher, `archive` hält den Ordner sauber, ohne den Beleg des alten Laufs zu löschen.
- **Considered**: Fix 2 — per-Pipeline-Unterverzeichnis (verworfen: bricht bestehende State-Dateien und die Resume-/Pfadverträge von Skill und Tests); Auto-Archivierung abgeschlossener States (verworfen: stiller Datei-Verschiebeseffekt beim Befehl; explizit in Phase 5 ist nachvollziehbar); Selektor für alle Subkommandos Pflicht (verworfen: bricht vorhandene Aufrufe/Test-Helfer und Einzel-Pipeline-Nutzung).
- **Tradeoff**: `archive` ist ein expliziter Schritt — wird er in Phase 5 vergessen, bleibt die Datei liegen (harmlos, seit der Selektor greift). Ohne Selektor bleibt die alte Mehrdeutigkeitsmeldung als Fehlerfall sichtbar, jetzt mit Lösungshinweis. `archive` überschreibt eine gleichnamige Archivdatei (das Archiv ist ein Ablageordner, kein Versionierungsarchiv).
- **Verification**: `python3 -m unittest tests.test_issue_pipeline -v` 25 Tests grün; `python3 -m unittest discover -s tests -v` 188 Tests grün; manueller CLI-Nachweis im frischen Tempdir (zwei States, `show`/`comment` mit Selektor, `show` ohne Selektor Exit 1 mit `--repo`-Hinweis, `archive` → `ARCHIVED owner-repo-7.json`); geteiltes `/tmp/opencode-georg/issue-pipeline/` unberührt. Commits `defdfa0`, `7b3b919`.
- **Issue**: #158

## 2026-12-13: `/issue autoclose` — ein Audit-Lauf schließt nachweislich erledigte Tickets (#155)
- **Choice**: Ein `/issue`-Lauf darf als **Audit** laufen: kein Produktivcode, sondern je Ticket ein Verdict (`implemented` / `partially-implemented` / `not-implemented` / `upstream-external`) **plus eine Schließspalte pro Zeile** — die Schließentscheidung steht explizit im Plan und folgt nicht implizit aus dem Verdict. Geschlossen wird nur mit vier Belegen: Implementierungs-SHA ist Vorfahr von `main`, Zielzustand in Datei:Zeile sichtbar, Sub-Issue-Abfrage leer, kein Widerspruch in `HANDOFF.md`/`STATE.md`. Schließgrund ist immer `completed` mit SHA, nie „superseded by #<Anker>". Kommentar-Bodies kommen aus Dateien (`--body-file`, Backticks in Inline-Strings brechen die Shell), und jeder im Kommentar genannte Befehl wird **vor** dem Posten ausgeführt — was nicht läuft, wird gestrichen, nicht abgeschwächt. Phase 3 bekommt ausdrücklich gesagt, dass **genau ein** Commit erlaubt ist (die Learnings + der gefundene Doku-Drift in `docs/ai/`), sonst erfindet der Worker Arbeit.
- **Reason**: Der Ticketbestand enthielt sechs offene Tickets, von denen drei nachweislich erledigt waren — geschlossen wurden sie trotzdem nie, weil ein Ticket ohne Implementierungsbedarf keinen Anlass für einen `/issue`-Lauf gab. Georgs Mandat vom 2026-12-13 („find and close all already implemented issues") macht daraus einen regulären Lauf: die Implementierungsphase wird durch eine Verifikationsphase ersetzt, der Git-Diff durch GitHub-Zustandsänderungen. Der Audit ist zugleich der Probelauf, den `DECISIONS.md` beim #146-Eintrag noch als ausstehend führte.
- **Considered**: `git log --grep="#<N>"` als alleiniger Beleg (verworfen — #147 hat null Treffer und ist im Body von #146 genannt, #140 hat einen Treffer bei nur teilweise erreichtem Ziel); Verdict als Schließsignal ohne Schließspalte (verworfen — `partially-implemented` deckt „Repo-Teil fertig, Host-Rollout offen" und „Repo-Teil fertig, ein Host-Schritt offen" mit verschiedenen Konsequenzen); `superseded-by-this` als Standardbegründung (verworfen — ein Audit hat keinen Implementierungsumfang, die Aussage wäre für jedes Ticket falsch); Statuskommentare auf den offen bleibenden Tickets (verworfen — der offene Zustand stand bereits wörtlich in den Owner-Kommentaren; nur der eine Scope-Kommentar auf #147 blieb, weil er eine Fundstelle außerhalb der formulierten Acceptance nachträgt); Doku-Drift offen lassen (verworfen — ein Audit, der Tickets schließt und die Architekturkarte falsch lässt, wiederholt den Fehler, den er behebt).
- **Tradeoff**: Die Schließung bleibt eine Bewertung; der Schutz ist die doppelte Absicherung (Owner-Approbation der Schließliste in Phase 1, unabhängiger Plan- und Ergebnis-Review in Phase 2/4), nicht Zurückhaltung. Ein Audit erzeugt GitHub-Zustand, der nicht per `git revert` zurückzunehmen ist — die Reparatur ist Reopen plus erklärender Kommentar. Die Bootstrap-Kosten sind billig (je Ticket ein `gh`- und ein `git log`-Aufruf); teuer sind nur die Wissensdateien, weshalb für Audits `grep` auf die Ticket-Nummern plus gezieltes Lesen genügt. Und: ein Audit-Lauf muss fremde Reste im **geteilten** per-User-`tmpdir` erwarten — ein State-File eines beendeten Laufs aus einem anderen Repo blockierte in #155 die `comment`/`enter`-Kommandos (archiviert; Robustheit als HANDOFF-Task, kein Code-Change in diesem Lauf).
- **Verification**: Lauf #155 am 2026-12-13: #149, #146 und #142 mit Implementierungs-SHA-Kommentar als `completed` geschlossen (Nachkontrolle `state`/`state_reason` je Ticket), #147, #140 und #138 unverändert `OPEN`, #147 mit genau einem Scope-Kommentar (`docs/ai/PITFALLS.md:258`), genau ein Commit mit `(#155)`, Suite 180 Tests grün vor dem Commit.
- **Issue**: #155

## 2026-12-12: Supersession-Sweep — die Pipeline weist überholte Tickets aus und schließt sie mit (#154)

## 2026-12-12: `opencode.service` liest die Config nur via `service restart` + post-pull-Hook für den Unit-Sync (#153)
- **Choice**: Die Unit-Vorlage `dotfiles/systemd/user/opencode.service` startet den Daemon mit `ExecStart=… opencode service restart` statt `service start`. Ein versioniertes Hook-Paar `hooks/post-merge` + `hooks/post-rewrite` (Logik: `hooks/sync-units.sh`, aktiviert per `git config core.hooksPath hooks`) hält die **bereits installierten** Units aktuell: geänderte Vorlagen aus `dotfiles/systemd/user/` werden kopiert, die Vorgängergeneration wird unter `~/.local/state/opencode-helpers/unit-sync/<name>.prev` gesichert, jede abweichende Vorlage muss `systemd-analyze --user verify` passieren, danach genau ein `systemctl --user daemon-reload` und eine Notice („restart pending - no service was restarted"). Der Hook **startet, stoppt und restartet nie** einen Dienst; Vorlagen mit Platzhaltern in Nicht-Kommentarzeilen (`oc-tg-bot.service`) und Units, die im Ziel nicht existieren, werden übersprungen; `OC_NO_UNIT_SYNC=1` schaltet ihn still ab; er endet immer mit Exit 0.
- **Reason**: `opencode service start` ist gegen einen laufenden Daemon ein No-op — `service.json`, `opencode.json` und die MCP-Env werden erst von `restart` neu gelesen (2026-12-12 auf think mit v2.5.1 in einer Sandbox belegt: Portwechsel in `service.json` von `start` ignoriert, von `restart` übernommen). Gleichzeitig driftete die installierte Unit pro Host gegen die Vorlage (think fehlten alle Kopfzeilen, claw/gregor hatten den Stand 2026-11-03, kik war identisch), weil das Kopieren pro Host Handarbeit war. Ein Hook nach `git pull` schließt diese Lücke, ohne dass ein Host von Hand nachgezogen werden muss.
- **Considered**: Unit pro Host weiter von Hand kopieren (verworfen — genau der Drift, den #153 behebt); `service restart` in `ExecStartPre` bzw. ein Restart im Hook (verworfen — ein Restart im Hook tötet die aufrufende Agent-Session und macht jeden Hintergrund-Pull zur Gefahr, siehe full-sync-Host-Steps); Hook installiert fehlende Units mit (verworfen — Erstinstallation braucht Platzhalter-Ersetzung und `enable-linger`); `systemctl --user try-restart` hinter einem Flag (verworfen — Never-Restart ist die Regel, nicht die Ausnahme); `full-sync` prüft die Hook-Installation zusätzlich (verworfen, Q7 — `host_steps` bleiben unverändert).
- **Tradeoff**: `core.hooksPath hooks` verdrängt `.git/hooks` vollständig — künftige Hooks (z. B. `pre-commit`) müssen unter `hooks/` liegen, sonst laufen sie still nicht (als Regel in CONVENTIONS.md). `Type=oneshot` + `ExecStart=service restart` ist im laufenden systemd erst nach dem ersten Host-Restart erprobt. Der Hook ist per Host einmalig zu aktivieren (kein zentraler Verteiler). `daemon-reload` allein aktiviert die geänderte Unit nicht — bis zum nächsten Restart läuft die alte Definition, deshalb die ausdrückliche Notice.
- **Verification**: `systemd-analyze --user verify dotfiles/systemd/user/opencode.service` → Exit 0; Sandbox „restart auf gestopptem Service startet, `start` liest die Config nicht, `restart` schon" (think, v2.5.1); hermetische Suite `tests/test_unit_sync.py` (17 Fälle: Ziel fehlt, identisch, abweichend mit genau einem Reload und `.prev`, Platzhalter-Skip, zwei Units/ein Reload, Idempotenz, fehlendes `systemctl`, fehlender User-Bus (`XDG_RUNTIME_DIR`), fehlschlagendes Verify, `OC_NO_UNIT_SYNC`, Schreibfehler, kein `start`/`restart`/`stop`-Aufruf, `post-rewrite`-stdin, `post-merge`-Wrapper, echter `git pull` mit `core.hooksPath hooks`, Vorlagen-Guard, Hook-Exec-Bit).
- **Issue**: #153

- **Choice**: Bei jedem `/issue <N>` führt der Planer einen Sweep über alle offenen Tickets durch und klassifiziert jedes gegenüber dem aktuellen Issue: `superseded-by-this` / `overlaps` / `unrelated`, je mit Beleg; Sub-Issues des aktuellen Epics zählen nie als überholt. Der Plan trägt den Abschnitt „Superseded Issues"; unsichere Fälle laufen als `owner-decision`-Fragen in die bestehende Nutzerrunde. Der Plan-Reviewer prüft jede Supersession-Behauptung gegen das tatsächliche Ticket (`gh issue view`): falsche Behauptung = `blocking`, plausible übersehene = `non_blocking`. In Phase 5 schließt die Pipeline jedes in der approbierten Plan-Datei genannte `superseded-by-this`-Ticket autonom mit verweisendem Kommentar (`superseded by #<N>, implemented in <sha>`), sobald die Verifikation grün ist — und nur diese.
- **Reason**: Beim Umsetzen eines Issues veralten oft Geschwister-Tickets; bisher blieben sie offen und mussten von Hand gesichtet und geschlossen werden. Georg wollte die Klassifizierung in den Pipeline-Fluss verlagert wissen und entschied am 2026-12-12, die approbierten Tickets autonom schließen zu lassen — die Liste ist in Phase 1 owner-approbiert und in Phase 2 reviewer-geprüft. Zugleich bestätigt Georg (2026-12-12), dass die Pipeline-Arbeitsweise — unabhängiger Reviewer aus einer anderen Modellfamilie, Belegregel, blocking/non_blocking-Split, erzwungene Verifikation — die Codequalität spürbar verbessert; dieselbe Prüfschärfe soll damit auf den Ticketbestand wirken.
- **Considered**: Superseded-Tickets nur berichten (verworfen — manueller Nachlauf nach jedem Lauf); Hybrid aus autonomem Abschluss nur bei eindeutigen Duplikaten (verworfen — die Owner-Approbierung in Phase 1 deckt die Grenzfälle ab, ein zweites Kriterium würde die Phase-2-Schleife verkomplizieren); Sweep im Frage-Sieb statt beim Planer (verworfen — das Sieb sortiert Fragen, es klassifiziert keine Ticketbestände).
- **Tradeoff**: Ein falsch approbiertes Ticket wird mit geschlossen — der Schutz ist die doppelte Absicherung (Owner in Phase 1, Reviewer in Phase 2), nicht Zurückhaltung in Phase 5. Tickets außerhalb der approbierten Liste werden nie mitgeschlossen. Das Reviewer-Verdict-JSON bleibt unverändert; `location` trägt bei Ticket-Beanstandungen `issue #X`.
- **Verification**: Suite 180 Tests grün (Commit `32e0d04`). Skill- und Agent-Dateien sind live-gesymlinkt — wirksam ab dem nächsten `/issue`-Lauf; ein begleiteter Pipeline-Lauf mit Sweep steht noch aus.
- **Issue**: #154

## 2026-12-08: Issue-Pipeline — Flash plant und baut, ein Reviewer aus einer anderen Modellfamilie prüft, das Skript zählt (#146)
- **Choice**: `/issue <N>` (ohne Nummer: Auswahlliste der offenen Issues) startet den Skill `issue-pipeline`: Planer (`agents/issue-planner.md`, `cortecs/deepseek-v4.1-flash-1017`) plant mit dem Nutzer, der Plan steht als Issue-Kommentar und wird je Runde in place aktualisiert; der Reviewer (`agents/issue-reviewer.md`, `cortecs/glm-5.3-flash#high`) prüft den Plan in einer Schleife; ein frischer Worker (`agents/issue-worker.md`, `cortecs/deepseek-v4.1-flash-1017`) setzt ihn um; derselbe Reviewer prüft den Diff; dann Schließung. Nutzerinteraktion gibt es nur in Phase 1 und bei Eskalation. Das Rundenlimit (3) und die Phasenreihenfolge stehen in `skills/issue-pipeline/scripts/pipeline-state.py`; die Hauptsitzung ist Orchestrator und registriert jedes Urteil dort. Arbeitsdateien liegen im per-User-Verzeichnis `/tmp/opencode-<username>`.
- **Reason**: Georg will weg von der Tastatur arbeiten und die Arbeit zwischen Flash- und Nicht-Flash-Modellen aufteilen, ohne dass etwas verloren geht, wenn ein Modell beim Polieren Teile auslässt. Ein Modell, das Runden über eine lange autonome Sitzung mitzählt, ist die schwächste Stelle — deshalb zählt ein Skript. Gleiche Modellfamilien teilen blinde Stellen: Der Flash-Planer wird nicht von GLM-5.4 geprüft (Georgs erste Wahl), sondern auf seine Entscheidung hin von Kimi. Sonnet scheidet aus, weil kein Abo es abdeckt; Georg bleibt bei offenen Modellen.
- **Considered**: Reviewer `cortecs/glm-5.4#high` (Georgs erste Wahl, rund 1,27-fache Eingabepreise von Kimi, gleiche Familie wie der Planer — verworfen zugunsten der Familienunabhängigkeit); Z-Abo-Plan als erste Wahl mit Kimi als Rückfall (ob der Plan auf claw verbunden ist, war ungeprüft); nur den finalen Plan kommentieren (bei Sitzungsverlust in Phase 2 wäre der Plan verloren); Rundenlimit nur als Prompt-Regel.
- **Tradeoff**: Push vor Review: Flash-Code landet auf dem Trunk, bevor der Reviewer ihn gesehen hat (konform mit `orchestration`, Nachbesserungen als Folge-Commits). Der Reviewer darf Plan-Dateien nur lesen, nicht schreiben; sein Urteil kommt als JSON im Bericht und die Hauptsitzung speichert es. Die Berechtigungsregeln der Agenten (Read-only außerhalb der Plan-Datei) sind nicht erprobt — der Probelauf klärt, ob OpenCode Schreiben unter `/tmp/opencode-*/**` für den Planer erlaubt.
- **Verification**: Suite 163 Tests grün (`tests/test_issue_pipeline.py` neu). Der begleitete Probelauf auf einem Wegwerf-Ticket stand beim Schreiben dieses Eintrags noch aus; er fand am 2026-12-13 als Audit-Lauf #155 statt (drei Schließungen, zwei Review-Schleifen, genau ein Doku-Commit) — die dabei gelernten Phasen-Anpassungen stehen im Eintrag „`/issue autoclose`“ vom 2026-12-13.
- **Issue**: #146

## 2026-12-07: Suchtool-Rangordnung in immer geladenen Instructions (#145)
- **Choice**: `AGENTS.global.md` bekommt eine Sektion „Web Search“: Eine Websuche läuft durch das Haussuch-Tool, das erste vorhandene gewinnt — `deepseek_search` (Skill `deepseek-search`; Code Mode `tools.deepseek.search`), dann `searxng_search` (SearXNG-only-Hosts); das eingebaute `websearch` dient nur einer Session ohne beide. Die Beschreibung von `deepseek-search` nennt den Vorrang vor dem eingebauten Tool selbst und führt die Bedingung „only … available“ nicht mehr. Guard: `tests/test_search_precedence.py`.
- **Reason**: Agenten griffen wiederholt zum eingebauten `websearch`, obwohl `deepseek_search` verfügbar war (2026-12-07 auf think, zweimal in einer Session; Direktvergleich derselben Query: `deepseek_search` 5/5 präzise, `websearch` mit Rauschen). Die Regel stand nur in `docs/ai/CONVENTIONS.md` — gelesen nur bei Arbeit im Repo —, `AGENTS.global.md` hatte keine Such-Sektion, und das seit V2 eingebaute Tool war nirgends eingeordnet. Die eigene Suchkette (DeepSeek Search API → SearXNG → Brave-Tier) ist Georgs gewollter Suchpfad.
- **Considered**: Am Chat-Versprechen festhalten (wirkungslos über die Session hinaus); Regel nur im Repo-Wissen pflegen (unwirksam außerhalb des Repos); eingebautes Tool per `"websearch": false` hart abschalten (deterministisch, aber je Host-Config und ohne Rückfallebene, wenn der MCP nicht registriert ist — Georgs Entscheidung, offen).
- **Tradeoff**: Prompt-Level-Steuerung ist kein hartes Gate — ein Modell kann die Regel missachten, und der Guard-Test sichert nur den Wortlaut. Dafür bleibt `websearch` als Rückfallebene erhalten. Kosten: zwölf Zeilen immer geladener Kontext.
- **Verification**: Drei frische `opencode run`-Sessions (deepseek-flash mit „Schlage es im Web nach“; glm-5.4 und deepseek-flash mit Prompt ohne das Wort „suchen“) riefen `tools.deepseek.search` auf (`provider: deepseek`), das eingebaute `websearch` nie. Suite 146 Tests grün.
- **Issue**: #145

## 2026-12-06: Ohne Frontmatter nicht konform — Migration zu Beginn jedes Persistence-Laufs (#143)
- **Choice**: OKF-SPEC.md §11 gilt wörtlich: Jede nicht reservierte `.md`-Datei in `docs/ai/` trägt einen parsbaren YAML-Vorspann mit `type`, und `okf-check` meldet einen fehlenden Vorspann als Fehler (Exit 1). Der Skill `knowledge-persistence` versieht zu Beginn jedes Laufs jede Datei ohne Vorspann mit dem Envelope („Envelope migration“, Schritt 1): nur voranstellen, Body byte-identisch, kein `verified`, Verlustfreiheit per `okf-check --preserve-from`. Die Regel aus #128, unberührte Dateien nie zu migrieren, ist aufgehoben.
- **Reason**: SKILL.md und FILE-TEMPLATES.md nannten Dateien ohne Vorspann „tolerated“ und beriefen sich auf die „permissive“ Konformität in §11. Das war ein Lesefehler: Die Liste in §11 betrifft optionale Felder, unbekannte Typen und Keys, kaputte Links und fehlende `index.md`-Dateien, nicht den Vorspann selbst. Seit #141 den Checker in den Skill geholt hat, scheiterte der Bestätigungsschritt deshalb in jedem noch nicht migrierten Repo — am 2026-12-06 in 13 von 14 geprüften Repos unter `~/repos/georgernstgraf/`.
- **Considered**: Fehlenden Vorspann nur als Warnung melden, solange das Bündel kein `okf_version` deklariert (verworfen — der Checker wäre bei einem nicht konformen Bündel grün, und die Verschärfung hinge an einem optionalen Feld); den Check auf die berührten Dateien beschränken (verworfen — ein roter Lauf, dessen Fehler erwartet sind, überdeckt echte Fehler wie kaputte Links); die übrigen Repos per Sweep migrieren (verworfen — sie migrieren beim nächsten Lauf des Skills im jeweiligen Repo).
- **Tradeoff**: Der erste Lauf in einem noch nicht migrierten Repo ändert zusätzlich alle Dateien ohne Vorspann — ein größerer Diff, aber mechanisch und per `--preserve-from` geprüft. `generated.at` einer migrierten Datei nennt den Zeitpunkt der Migration, nicht die letzte inhaltliche Änderung.
- **Issue**: #143

## 2026-11-22: Commands dateibasiert + `/tmpissue` folgt dem `issue-workflow`-Skill (#138)
- **Choice**: Slash-Kommandos werden ausschließlich als Dateien unter `commands/<name>.md` gepflegt und global über den Symlink `~/.config/opencode/commands` → `opencode-helpers/commands` geladen (dieselbe Kette wie `skills`/`agents`). Inline-Definitionen in `opencode.json` (`commands.<name>.template`) entfallen; die Blöcke auf **think** (`~/.config/opencode/opencode.json` + SVN-Template) sind entfernt, auf **dell** steht das Entfernen noch aus (nur vom Host selbst). `commands/tmpissue.md` ist gleichzeitig auf den vollen Workflow gezogen: es **verweist** auf das Skill `issue-workflow` statt eine eigene Prozedur zu erfinden — Pre-flight inkl. `gh repo view`-Scope, Titel/Body-Parsing, das dreistufige **Duplicate-Check-Gate** (Issue-Suche, `in:title,body`, offene PRs; 2–4 unterscheidungskräftige Terme + breiteste-Nomen-Fallback; Treffer lesen), die Entscheidungsmatrix inkl. Pflicht-Rückfrage bei ≥2 Kandidaten, Trace-Zeile im Body, Sub-Issue-Link via Sub-Issues-API (`--input`, Datenbank-`id`), Ansage der Issue-Nummer und Löschen von `/tmp/issue.md` nur nach erfolgreicher Anlage.
- **Reason**: Die Datei `commands/tmpissue.md` war seit #118 aktuell, der **ausgeführte** Text aber der Inline-Block in `opencode.json` — der war vor #118 stehen geblieben. Ein realer `/tmpissue`-Lauf (2026-11-22, polished-recognition) legte deshalb ein Issue mit Ad-hoc-Dup-Check ohne Trace-Zeile, ohne Sub-Issue-Schritt und ohne Ansage an. Zwei Quellen für denselben Prompt sind kein Pflegeproblem, sondern ein Fehlermodus: die harmlosere Quelle wird ignoriert, ohne dass es auffällt.
- **Considered**: Inline-Template in beiden `opencode.json`-Dateien auf den neuen Text ziehen (verworfen — drei Kopien, dritter Drift garantiert); Template als Einzeiler-Zeiger auf die Repo-Datei (funktioniert, aber ein Lese-Umweg bei jedem Aufruf); JSON-Block behalten und Datei löschen (verworfen — Kommandos wären dann nicht mehr im Git-Repo reviewbar); neues `commands/`-Verzeichnis im Home (verworfen — ein Symlink, eine Quelle).
- **Tradeoff**: Der Symlink ist host-lokal und nicht im SVN-Deployed-Tree erfasst (`svn:ignore=*` im `opencode/`-Verzeichnis) — neue Hosts brauchen ihn als Setup-Schritt; geht er verloren, verschwinden alle Kommandos still (Verifikation: `opencode api GET /api/command`). think hat keinen `/`-Root-WC, die Live-`opencode.json` ist eine Kopie des Templates mit Host-Model-Overrides — Template- und Live-Änderung laufen dort getrennt.
- **Issue**: #138

## 2026-11-01: Noten-TSV für den Google-Doc-Import + hartes Anrede-Gate (#120)
- **Choice**: `grading-shared` bekommt zwei Skripte und zwei Pflicht-Protokolle. (1) **Noten-TSV**: jeder Lauf, der `EMAIL.json` erzeugt, schreibt zusätzlich `noten.tsv` — Spalte A Vollname, B leer, ab C je Abgabe/Prüfung eine Spalte; Zeile 1 `Abgabe <von>–<bis>` bzw. `WÜ <ISO-Datum>`, Zeile 2 Maximalpunkte, Zeile 3 leer, ab Zeile 4 Punkte. Die Zeilen kommen aus `wu lesson <KLASSE/FACH> roster`, die Punkte aus neuen `<name>_points.json`-Sidecars (Hausübung: `assignments[{from,to,label,max,points}]`, Knowledge-Check: `exam`/`max`/`points`), die jeder Subagent per `json.dump` schreibt. `emit-grade-tsv.py` ist **read-only per Default** (Probelauf nach stdout, Pflicht), erst `--write` schreibt; Rundung kaufmännisch ganzzahlig, fehlende Abgabe = `0`, Abgaben ohne Roster-Eintrag werden angehängt und gewarnt, gemischte Arten/widersprüchliche Maxima brechen ab. Jeder Lauf erzeugt eine **völlig neue** Datei (keine Fortschreibung). Ablage im `-T`-Repo, `<kohorte>/<YYYY-MM-DD>_<slug>/`; `repograde` committet den Lauf-Ordner dort künftig selbst (Ausnahme in `AGENTS.global.md` erweitert). (2) **Anrede-Gate**: die Du/Sie-Anrede kommt ausschließlich aus `<subject>-T/<kohorte>/anrede.txt` (`read-anrede.sh`); fehlt/leer/ungültig → Stopp vor dem ersten Schreibzugriff. Die alte Klassentabelle in `grading-shared` ist ersetzt, nicht ergänzt. Gilt für `repograde`, `knowledge-assessment`, `knowledge-exam`, `projectgrade`. Zusätzlich: die bewertete Einheit heißt in allen Ausgaben **Abgabe** (`Aufgabe`/`Aufgabe.md` bleibt der Name des Aufgaben-Dokuments), und die Laufumgebung `~/gits/<kohorte>-<fach>/` (kein Git-Repo, `_class` + Namens-Symlinks) ist jetzt in `grading-shared` dokumentiert.
- **Reason**: Der Lehrer pflegt die Noten in einem Google Doc; Punkte wurden bisher manuell aus E-Mails/Reports abgetippt (fehleranfällig, pro Abgabe eine Spalte). Ein read-only Probelauf vor dem Schreiben verhindert, dass eine falsche Roster-/Sidecar-Zuordnung still in die Noten wandert. Die Anrede gehört zur Kohorte, nicht zur Klasse: die Klassentabelle war dreimal nachzupflegen (4ahwit/5ahwit, Klassenwechsel im Jänner), und ein falsches „Du" geht direkt an alle Eltern/ Schüler:innen — eine fehlende Datei soll den Lauf stoppen, nicht raten.
- **Considered**: TSV kumulativ fortschreiben bzw. Google-Doc-API/Sheets-Export (verworfen — der Lehrer will pro Lauf einen frischen Copy-Paste-Block, das Doc bleibt die kumulative Quelle); Punkte aus den `*_grading.md`-Reports parsen (verworfen — Format-Drift, und „Programmatic output formatting is allowed" deckt den Sidecar sauber ab); Repo-URL-Spalte wie in der Beispiel-Tabelle (verworfen — für die Noten unnötig, Spalte B bleibt als Trenner); Punkte mit Dezimale (verworfen — ganze Zahlen sind in der Tabelle ruhiger, halbe Punkte werden kaufmännisch gerundet); Anrede weiter aus `klasse` + DB (verworfen — Quelle der Wahrheit ist die Kohorte); Fallback „Du" bei fehlender Datei (verworfen — stiller Fehler).
- **Tradeoff**: Drei Dateien pro Schüler:in statt zwei (Sidecar), und `noten.tsv` weicht durch die Rundung minimal von den Effective-Punkten im Report ab (52.5 → 53, in der Tabelle nicht mehr sichtbar). `anrede.txt` muss in jeder Kohorte existieren — fehlt sie, steht der Lauf (bewusst). Der Roster enthält auch Teilnehmer:innen fremder Klassen und alle Nicht-Abgeber:innen (0), was die Tabelle länger macht als die Abgabenliste.
- **Issue**: #120

## 2026-10-31: issue-workflow — Duplicate-Check-Gate vor jeder Issue-Erzeugung (#118)
- **Choice**: Neue Pflicht-Sektion „Duplicate Check" in `skills/issue-workflow/SKILL.md`, die **vor jedem `gh issue create`** greift (Continuous Awareness, `start`-Modus, `Issue Creation Guidance`, und per Verweis auch `commands/tmpissue.md`, `knowledge-persistence`, `codebase-audit`, `stundenwiederholung`). Drei Schritte: (1) Kandidatensuche ausschließlich im **aktuellen Repo** — `gh issue list --search`, `gh search issues "in:title,body"`, `gh search prs` (offene PRs zählen als laufende Arbeit), Suchbegriffe 2–4 unterscheidungskräftige Terme, bei Nulltreffern Wiederholung mit dem breitesten Nomen; (2) Entscheidungsmatrix: 0 Kandidaten → anlegen, 1 deckendes Issue → kein neues (Kommentar mit Scope), 1 teil-deckendes → darunter arbeiten, Sub-Issue nur bei echter getrennter Nachverfolgung, **≥2 plausible Kandidaten oder Unklarheit → immer den Nutzer fragen**, nur geschlossene Treffer → neu anlegen mit Verweis (Regression); (3) Trace-Zeile im Body (`Duplicate check (YYYY-MM-DD): no matching open issue. Checked: #12, #34, search "…"`), bei Wiederverwendung stattdessen ein Scope-Kommentar. Tie-Breaker: im Zweifel Kommentar statt Neuanlage. Die Autonomie-Klausel („create immediately and without user interaction") bleibt, gilt aber erst **nach** bestandenem Gate.
- **Reason**: Die alte Formulierung „search open issues first" war ohne Verfahren und Schwelle erfüllbar (ein `gh issue list` ohne Suchbegriff genügte formal) und stand unmittelbar vor „create … immediately and without user interaction" — der Reflex zum schnellen Anlegen war damit stärker als die Prüfregel. `Issue Creation Guidance` enthielt überhaupt keinen Dedup-Schritt, und es blieb keine Spur, welche Tickets geprüft wurden.
- **Considered**: Org-weite Suche (`--owner`) (verworfen — Tickets gehören ins Projekt-Repo, der Nutzer will lokale Reichweite); Prozent-Schwelle für die Rückfrage (verworfen — nicht objektiv messbar, „immer fragen" ist eindeutig); separates `issue-dedup`-Skill (verworfen — das Gate gehört genau an die Erzeugungsstelle, sonst wird es umgangen); nur `gh issue list --search` ohne `gh search issues`/`gh search prs` (verworfen — Titel-Suche verpasst Body-Treffer und laufende PRs).
- **Tradeoff**: Jede Neuanlage kostet 3 `gh`-Aufrufe plus Body-Lektüre der Treffer; bei mehreren Kandidaten kommt eine Rückfrage statt autonomer Anlage. Dafür sind Duplikate strukturell selten und die Prüfung im Ticket nachweisbar (Duplikatrate messbar).
- **Issue**: #118

## 2026-10-25: SearXNG-Domain — `searx.graf.priv.at` statt `searxng.claw.graf.priv.at` (#115)
- **Choice**: Die private claw-Instanz ist nur noch unter `https://searx.graf.priv.at` erreichbar. Vhost (`sites-available`/`sites-enabled`, per `svn mv` umbenannt), Zertifikats-Lineage und `SEARXNG_BASE_URL` folgen dem neuen Namen; Basic-Auth (User `searxng`), `limit_req`/`limit_conn`, robots-Regel, Logformat und Header bleiben unverändert. Das neue Let's-Encrypt-Zertifikat trägt **nur** das neue SAN; der alte Name ist **ohne 301-Redirect** stillgelegt.
- **Reason**: `searxng.claw.graf.priv.at` war der einzige dreiteilige Hostname im Setup; `searx.graf.priv.at` zeigt per CNAME auf claw und ist deutlich kürzer (Tippen, Configs, Credentials-Doku). Ein Redirect hätte den alten Namen samt SAN und Renewal-Lineage am Leben gehalten — für einen internen Dienst ohne Deep-Links unnötig.
- **Considered**: 301-Redirect + SAN für beide Namen (verworfen — hält die Altlast in Zertifikat und Doku); altes Zertifikat parallel weiterlaufen lassen (verworfen — nur Verwirrung, Rename ist trivial rückgängig zu machen); webroot-Authenticator (verworfen — der `nginx`-Authenticator ist auf claw schon für alle Linien im Einsatz).
- **Tradeoff**: Wer den alten Namen noch konfiguriert hat, bekommt einen TLS-Fehler statt eines Redirects. Auf claw und think migriert; **elite und dell** waren nicht erreichbar und bleiben bis zur Migration dort kaputt (HANDOFF). bench3d zeigt jetzt auf `http://127.0.0.1:8888` statt auf den öffentlichen Vhost (es sendet keine Basic-Auth-Credentials, die Suche war über den Vhost faktisch 401).
- **Issue**: #115

## 2026-10-25: Suche — DeepSeek Search API als Rückgrat, SearXNG als Fallback (`deepseek-search`)
- **Choice**: Neuer Skill `deepseek-search` (ein beworbenes Such-Skill, MCP-Server `skills/deepseek-search/scripts/opencode-deepseek-search`, Server-ID `deepseek`, Tool `deepseek_search`). Provider-Kette: **DeepSeek Search API** (`POST /v1/tools/search`) primär, **SearXNG-Engine-Kette** (`skills/searxng/searxng-search.sh`, unverändert) als Fallback. Fallback bei 402/408/429/5xx, Netzwerk/Timeout und leerem `results`; **kein** Retry bei 400/401/403/404 (Caller-Fehler). `engines`/`category`≠general/`pageno`>1/`safesearch` routen direkt zu SearXNG; `language`→`lang:`, `time_range`→`after:<Datum>` (strikt), `site`/`after`/`before` als Operatoren, Queries >128 Zeichen werden wortgrenzen-scharf gekürzt (`warnings`). Envelope behält `engine_used`/`tried`/`unresponsive_engines`/`instance`/`total_results`, ergänzt `provider`/`fallback_used`/`fallback_reason`/`providers_tried`/`providers_unavailable`; die Engine-Fallback-Flag heißt auf dem SearXNG-Pfad jetzt `engine_fallback_used`. Dazu: `searxng` wird per `metadata.opencode/autoinvoke: false` **nicht mehr beworben** (per `@searxng` ladbar), und die bis dahin wirkungslosen `slash: true`-Felder in `grill-me`, `grill-with-docs`, `teach`, `codebase-audit` werden auf dasselbe Feld umgestellt.
- **Reason**: Die Scraping-Kette ist der dokumentierte Schwachpunkt (PITFALLS: `bing` liefert still 0 Treffer, `yahoo` trägt alles, kein Cache, Kapazität bei Klassengröße ungemessen — dort stand „bezahlte Such-API als Rückgrat" schon als Gegenmittel-Kandidat). Die DeepSeek-Suche liefert pro Request kuratierte `summary`-Texte plus Publikationsdatum und Authority-Stufe, die die Scraper nicht liefern, und kostet $0,00075/Suche. Zwei beworbene Such-Skills hätten dagegen den Trigger doppelt belegt — deshalb genau ein beworbenes Such-Skill.
- **Considered**: Zweiter MCP-Server *neben* `searxng` (verworfen — zwei überlappende Such-Tools, das Modell wählt zufällig); `skills/searxng` in-place erweitern (verworfen — Schul-Hosts hängen an Pfad und Tool-Name); `fetch`-Tool der DeepSeek-API mitnehmen (verworfen — liefert stark backslash-escaped Markdown (`\#`, `\-`, `\|`) und braucht eine De-Escaping-Schicht, während `webfetch` das schon abdeckt); `need_content` statt eigenem Fetch-Tool (gewählt — eine Requests, ein Preis); Endpunkt-Variablen auch für den Vendor-URL (verworfen — CONVENTIONS erlaubt jetzt Vendor-Bases als Default, Host-Dienste bleiben overlay-pflichtig).
- **Tradeoff**: Suche kostet ab sofort Geld (bei 100 Suchen/Tag ~$2,25/Monat) und die DeepSeek-`after:`-Filterung greift nur bei Seiten mit Datum. Schul-Hosts bleiben ohne Key und damit ohne DeepSeek — strukturell garantiert (kein Shared-Credential), aber sie müssen den neuen Skill nicht registrieren; ihr Weg bleibt `searxng_search`.
- **Issue**: — (direkter Nutzerwunsch, 2026-10-25)

## 2026-10-15: full-sync — Skill-Rename + Host-Schritte als fixer Bestandteil (apt, Service-Restart, Reboot)
- **Choice**: `repo-sync` heißt jetzt `full-sync` (`skills/full-sync/`, `full-sync.sh`, `test-full-sync.sh`, `tests/test_full_sync.py`, Log-Dir `~/.local/state/full-sync`). Neu: Nach dem Commit/Push-Judgment läuft **immer** `full-sync.sh --host-steps` als eigener Aufruf: (1) `sudo apt-get update` + `apt-get -y upgrade` (non-interactive, `--force-confold`, passwordless sudo nötig), (2) Restart der User-Units aus `host_steps.services` (Globs erlaubt, z. B. `opencode.service` + `oc-tg-bot-*`; fehlende Unit auf einem Host = `WARN`), (3) Reboot, wenn `/var/run/reboot-required` existiert. Der separate `opencode upgrade`-Host-Step ist **entfallen**: `opencode.service` upgraded sich selbst via `ExecStartPre= opencode upgrade --method curl`, die Telegram-Bots laufen via `npx @grinev/opencode-telegram-bot@latest` — ein Restart allein zieht beide auf den neuesten Stand. `host_steps.*` sind in der versionierten Config auf `true` (Nutzerentscheidung „immer an").
- **Reason**: Manuelle `opencode upgrade`-Aufrufe waren redundant (das Service macht das beim Start) und verschleierten echte Restart-Probleme. Der Sync soll den ganzen Arbeitsplatz aktuell halten, nicht nur die Repos; Reboot-Pendenz wird sonst nie abgearbeitet. Alte `REPO_SYNC_*`-Env-Namen und der zwei-Schritte-Host-Block im Sync-Lauf selbst werten ab: Ein Restart **im** Sync-Lauf würde die Sitzung killen, bevor Phase B/C (Commit/Push-Judgment) laufen kann.
- **Considered**: Host-Schritte opt-in pro Lauf (verworfen — Nutzer will „immer an"); Restart im selben Skript-Lauf (verworfen — Sitzung stirbt vor dem Commit-Judgment); Upgrade-Step behalten und nur erweitern (verworfen — doppelt, weil ExecStartPre); Services hartkodieren statt Config-Liste (verworfen — andere Hosts haben andere Units, Globs + WARN-Verhalten machen die Liste hostübergreifend tragbar); `dist-upgrade` statt `upgrade` (verworfen — Nutzer sagt update/upgrade).
- **Tradeoff**: Jeder Full-Sync restartet jetzt `opencode.service` — die aufrufende Sitzung endet mid-run (Client reconnectet; der Report muss **vor** `--host-steps` gesendet werden, Log ist Fallback). Ein pending Reboot überspringt die Service-Restarts bewusst (kommen nach dem Reboot frisch hoch). Passwordless sudo ist harte Voraussetzung; ohne ihn ist der Apt-Schritt ein `ERROR`, kein stilles Auslassen. Der `--host-steps`-Gate prüft nur den letzten Sync-Report (`failures=0`) — er kann nicht sehen, ob der Agent dazwischen committet hat.
- **Also**: Der Umbau deckte einen **bereits vorhandenen Test-Bug** auf: Der module-level `git()`-Helper in `tests/test_full_sync.py` lief ohne Identity-Env (`GIT_CONFIG_GLOBAL` zeigt auf eine nicht existierende Datei) — `git commit` starb mit „Author identity unknown". Fix: Identität zusätzlich in `os.environ` setzen (mit `addCleanup`-Restaurierung); Suite jetzt 16 Tests grün.
- **Issue**: — (direkter Nutzerwunsch, 2026-10-15)

## 2026-10-07: codebase-audit — Ganz-Repo-Audit in einem Lauf, vier Achsen, Epic + Sub-Issues (#107)
- **Choice**: Neues user-invoked Skill `codebase-audit` (`skills/codebase-audit/{SKILL,AXES,TOOLS}.md`). Vier Achsen: Security (in-depth), Struktur/saubere Schichten, Kopplung/Verschränkung (Wartbarkeit), Architektur/Deep Modules (`codebase-design`-Vokabular). **Deterministische Werkzeuge zuerst** (Dependency-Graph, SAST, CVE, Git-Co-Change), der Agent synthetisiert; fehlende Scanner werden bei Netz **selbst installiert**, sonst graceful degradation. **Interaktive Steuerung** per `grilling` (Achsen, Gewichtung, Tier, Top-K, Epic, Dry-Run) plus interaktives Ranken der Befunde. Report **nur im Chat**. Ergebnis: **Epic + formal verlinkte Sub-Issues** über das Sub-Issues-API-Protokoll aus `issue-workflow`. Große Repos: hierarchisches Fan-out (Recon-Map → Auditor je Subsystem ≤ ~40–60 Dateien → Boundary-Agent), Findings in Dateien statt Transkripte, Dedupe gegen offene Issues. `commands/security.md` gelöscht (ersetzt).
- **Reason**: Es gab kein Skill für eine einmalige Ganz-Repo-Bewertung über Security **und** Struktur **und** Kopplung mit anschließender Ticket-Erzeugung. „Security“ kam in keiner `SKILL.md` vor; `commands/security.md` war ein projekt-spezifischer 6-Zeilen-Prompt (nur Report, nicht interaktiv, keine Tickets). Die bestehenden Skills decken je nur eine Achse ab (`improve-codebase-architecture` = Architektur-Report + Grilling, `code-review` = Diff, `to-tickets` = Plan→Issues).
- **Considered**: Eigenes Skill pro Achse (verworfen — ein interaktiver Einstieg mit gemeinsamer Steuerung und einem Epic ist gewünscht); die Achsen in `improve-codebase-architecture` einbauen (verworfen — dessen Output ist Report + Grilling, kein Ticket-Epic); `/security` behalten/erweitern (verworfen — ersetzt); `grilling` für das Audit anpassen (verworfen — Transplant, würde die `sync-upstream-skills`-Kette brechen; die Steuerung bleibt im Audit-Skill).
- **Tradeoff**: Bei „riesig“ sind Struktur/Kopplung graphbedingt **vollständig**, Security/Architektur aber nur **risikogewichtet** — keine per-Datei-Garantie (im Skill dokumentiert). Werkzeug-Installation braucht Netz. Das Skill ist schwergewichtiger als der alte `/security`-Command, schließt dessen Lücke aber ganz.
- **Issue**: #107

## 2026-10-06: repo-sync — Remote-Stand sauber nachziehen (fetch + ff/rebase) und tote Remotes aufräumen (#106)
- **Choice**: `repo-sync.sh` ist kein reiner Fact-Collector mehr, sondern zieht den Stand nach. Pro Git-Repo: erst **alle** Remotes fetchen (`GIT_TERMINAL_PROMPT=0`; `LC_ALL=C` nur auf den `git fetch`-Aufruf gescoped), **dann** `ahead`/`behind` messen, **dann** den ausgecheckten Branch sauber nachziehen — clean+behind → `git merge --ff-only @{u}`, clean+divergiert → `git rebase @{u}`, dirty/conflict → unangetastet und gemeldet. Commit und Push bleiben Agentenentscheidung (Phase B/C). Neue Report-Keys `diverged`/`fetched`/`pruned`/`pull`. Ein Fetch-Fehler des **Upstream**-Remotes ist ein `ERROR` (stale view); ein **toter Sekundär-Remote** („Repository not found“) wird entfernt (`git remote remove`, `pruned=`, `fetch.remove_dead_remotes`) — nie der Upstream-Remote, nie der einzige Remote. SVN bleibt `svn up`.
- **Reason**: Ziel des Skills ist „nach dem Lauf ist jedes Repo auf dem Stand seines Upstream“. Die alte Fassung fetche nur `origin` und nur `fetch` und maß `behind` **vor** dem Fetch — der Report untertrieb (ein Lauf meldete überall `behind=0`, nach dem Fetch waren 9 Repos hinter `origin`). Tote Remotes ließen jeden Lauf rot und blieben für immer stehen.
- **Considered**: Pull nur als Agenten-Phase (verworfen — Skript-garantiert, analog `svn up`); bei Divergenz nur melden statt rebasen (verworfen, Nutzerwunsch: automatisch rebasen); toten Remote nur melden (verworfen — Aufräumen gehört dazu); Fetch-Scope nur `origin` (verworfen — `fork`/`upstream` sollen aktuell sein).
- **Tradeoff**: Auto-Rebase überschreibt Hashes lokaler (unpushed) Commits — sicher, weil „divergiert“ nur „nicht auf dem Upstream“ heißt; bei Konflikt wird abgebrochen (`git rebase --abort`), kein Force. Die Batch-Prune ist destruktiv, aber klein und reversibel (URL steht rotgeschwärzt im Log); bei Unklarheit fragt der Agent den Nutzer. Der Skill wird dadurch zum Protokoll **und** zum Akteur — der Selbsttest `skills/repo-sync/scripts/test-repo-sync.sh` (23 Checks) plus `tests/test_repo_sync.py` pinnen das Verhalten.
- **Also**: `export LC_ALL=C` global brach `svn up` („Can't convert string from native encoding to 'UTF-8'“ bei Nicht-ASCII-Dateinamen) — daher nur pro `git fetch` gescoped. Diese Session entfernte außerdem auf Nutzerwunsch den Fork-Klon `~/repos/schurlix/fdroiddata` (inkl. unpushed MR-Branches).
- **Issue**: #106

## 2026-09-29: morning-sync — gated workstation routine (#93) — superseded by #96
- **Outcome**: Shipped as described below, then replaced three days later by `repo-sync` (#96) because the fixed four-step order was host-bound and could not make commit decisions. Kept here for the rationale that the gating was right but the scope was wrong.

## 2026-09-29: orchestration — Delegations-Disziplin: Pre-flight, Selbst-Discovery, atomarer Abschluss, Post-flight Sweep (#95)
- **Choice**: Delegation im `orchestration`-Skill ist eine Drei-Phasen-Routine. **Pre-flight** (Orchestrator, unmittelbar vor Dispatch): `git pull --ff-only` in jedem Ziel-Repo (Divergenz vorab auflösen, nie über den Subagenten) + Discovery-Scan zum Dispatch-Zeitpunkt (nie ältere Scans wiederverwenden). **Brief-Bausteine** (Pflicht je Prompt; Template `skills/orchestration/delegation-brief.md`, vom Link-Test bewacht): Schritt-0-Pull mit Abbruch bei Divergenz; Selbst-Discovery statt blinder Dateiliste (Suchmuster + erwartete Anzahl, Liste nur Kreuz-Check); atomarer Abschluss (commit **und** push oder Blocker); Beendigung selbst gestarteter Prozesse; exakte Rückmeldung (Dateien, Befehle, SHAs, pass/fail). **Post-flight Sweep** (nach der Welle, unabhängig vom Task-Status): je berührtem Repo `git status -sb` + `git log origin/main..HEAD` („Task cancelled" ≠ „nichts passiert"); Stray-Prozess-Sweep (`ps`); eigene unabhängige Gesamt-Verifikation **gegen den gepushten Stand**.
- **Reason**: Quiz-Migration (#94): Der WMC-Subagent arbeitete auf veraltetem Stand (kein Pull → divergenter Commit, Reset + Neumache nötig), die Dateiliste im Brief war vergrödert (concurrent Commits hatten neue Quiz-Dateien gebracht), zwei als „cancelled" gemeldete Tasks hatten bereits lokal committet ohne Push, und 4 Testserver-Prozesse liefen weiter.
- **Considered**: Pull-Prinzip nur im `issue-workflow`-Skill belassen (verworfen — es muss im Delegations-Prompt ankommen, der Subagent lädt das Skill nicht); fester Dateiliste bleiben (verworfen — sie vergrödert); Regel global in `AGENTS.global.md` (verworfen — Mechanik gehört in den Skill, Policy bleibt global).
- **Tradeoff**: Der Brief wird länger (mildert das Template); der Post-flight Sweep kostet je Welle einen Moment — billiger als ein Reset. Das Template ist Fill-in und kann trotzdem falsch gefüllt werden — der Sweep fängt das auf.
- **Issue**: #95

## 2026-09-29: create-lesson — Quiz-Begründung pro Option (`data-grund`), Sofort-Feedback ohne Prüf-Button (#94)
- **Choice**: Kanonisches Quiz-Markup ist `<div class="quiz" data-loesung="N">` + `<p class="frage">` + Radio-Optionen als `<label><input type="radio" name="qK" value="i" data-grund="…"></label>` + `<p class="feedback" aria-live="polite">`. **Jede Option trägt eine eigene Begründung** (`data-grund`, „Richtig, weil …"/„Falsch, weil …"), durch den Lesson-Text gedeckt. Auswertung **sofort beim Radio-`change`** — kein separater Prüf-Button, nicht gesperrt; `.feedback` zeigt den `data-grund` der **gewählten** Option, gefärbt `richtig`/`falsch`; die richtige Begründung erscheint erst bei richtiger Wahl (Fehlversuche bleiben begründet). `assets/quiz.js` ist überall dieselbe IIFE; `.erklaerung`/`.hinweis` und Options-Button-Systeme entfallen. Skill-Schritt 6 + Verifikation 4 schreiben das fest.
- **Reason**: Im GRG-WMC-Quiz zeigte der Radio-Klick kein Feedback (der alte Kurs hing an einem separaten „Antwort prüfen"-Button mit Inline-Skript), und es gab nur „Richtig/Falsch" ohne Begründung. Der Nutzer will **immer** eine Begründung, warum richtig bzw. falsch — bei Fehlversuchen die Begründung der jeweils gewählten Option, wiederholbar.
- **Considered**: kombinierte Begründung pro Frage statt pro Option (verworfen — die Begründung der gewählten Option ist gewünscht); Erklärung nur bei richtiger Antwort wie im alten PMM (verworfen — `data-grund` pro Option); separater Prüf-Button (verworfen).
- **Tradeoff**: Repo-Migration betraf PMM (9 Dateien/33 Fragen), WMC (10/47), INFI (6/36), SWP (3/6) — teils redaktionell (Begründungen pro Distraktor aus dem Lesson-Text). Die kanonischen `assets/quiz.js` sind byte-identisch; die Begründungen sollten stichprobenartig gegengelesen werden.
- **Issue**: #94

## 2026-09-29: lehrplan — Fach-Ebene vs. Zweig-Ebene; unterricht ohne Zweig-Fach-Ordner (#92)
- **Choice**: Der `lehrplan`-Skill trennt zwei Ebenen sauber. **Fach-Ebene** (`lehrplan/`-Root): `METADATA.md`, `RIS/`, `kompetenzmodule/` (KM-Steckbriefe, formunabhängig) und KM-keyed Ressourcen (`ressourcen-matrix.md`, `r4ds-abdeckung.md`, …). **Zweig-Ebene** (`lehrplan/<fach>-<zweig>/`): `LEHRPLAN.md`, `RIS.md`, `<FACH>_②.pdf`, Klassen-Extrakte und die Planung (`jg<N>-einheiten.md`, `jg<N>-semesterplan-{ws,ss}.md`). Die **Unterrichtsebene** (`unterricht/`) enthält nur noch vorbereitete Einheiten flach (`KM<#>-<NN>-<slug>/`, `SA-<NN>-<slug>/`); terminierte Lektionen liegen in den Kohorten-Ordnern am Repo-Root (`<klasse>/YYYY-MM-DD__thema/`). Die frühere Zweig-Fach-Ebene `unterricht/<ZWEIG>-<FACH>/` entfällt; die Retrofit-Klausel migriert Altbestände in die Gegenrichtung (`unterricht/<ZWEIG>-<FACH>/…` → `lehrplan/<fach>-<zweig>/…`). Die Behauptung „KM-Nummerierung kollidiert zwischen Zweigen" wurde gestrichen; in Mehr-Fächer-Repos liegen die Steckbrief-Reihen in `kompetenzmodule/<fach>/`. `create-lesson` bezieht den Plan aus `lehrplan/<fach>-<zweig>/`, die Lesson bleibt in `unterricht/`.
- **Reason**: Kompetenzmodule und KM-keyed Ressourcen beschreiben das **Fach** und sind von der Schulform unabhängig; die Planung dagegen ist zweigbezogen. Die alte Kollisions-Begründung war nicht belegt (GRG-INFI hält nur `infi-hwii/kompetenzmodule/`, `infi-hwit/` ist Skelett; GRG-WMC hält sie bereits form-übergreifend am Root). Die Unterrichtsebene braucht die Zweig-Fach-Ebene nicht — die KM-Präfixe (`KM5-01-…`) machen Herkunft und Reihenfolge bereits lesbar.
- **Considered**: `unterricht/HWIT-PMM/` → `unterricht/PMM-HWIT/` (nur umbenennen; verworfen — die Ebene wird ganz abgeschafft). KM-Steckbriefe pro Zweig belassen (verworfen — halluzinierte Kollision). `kompetenzmodule/` in `<fach>-<zweig>/` (verworfen — KM sind Fach-Ebene).
- **Tradeoff**: Die globale Skill-Änderung macht Repos mit `unterricht/<ZWEIG>-<FACH>/` (GRG-INFI `HWII-INFI/`, WMC) zu Migrationsbefunden; die Migration erfolgt separat. WMC behält eine dokumentierte Ausnahme für form-übergreifende Planungsdateien.
- **Issue**: #92

## 2026-09-28: create-lesson — KM-Anforderung, unterricht/-Arbeitsort, Prepared Lessons, Beamer-Boxen (#90)
- **Choice**: Der `create-lesson`-Skill (1) nimmt das **KM/Teil-KM** (die geplanten Einheiten) als Anforderung und behandelt `Unterlagen/`/bestehende Lektionen als **gelebte Praxis** — kritisch auf Abdeckung geprüft, borgen/kopieren erlaubt, aber **keine Obergrenze**; Lücken ergänzt der Skill eigenständig. (2) Arbeitsort ist **`unterricht/`**; Prepared Lessons liegen in `unterricht/prepared-lessons/NN-slug.html` (+ Tages-README-Vorlage `NN-slug.md`), die Klassenübernahme passiert **per Hand**. (3) Der Skill **fragt nie** (einzige Ausnahme: fehlendes Bestellformat). (4) Pflicht: **Doppelstunden-Umfang**, **KM-Vollständigkeit** (z. B. CSS: alle drei Einbindungsarten) und **Beamer-Tauglichkeit** (helle Code-Boxen, keine schwarzen). PMM bleibt kanonische Referenz.
- **Reason**: Eine erzeugte CSS-Basics-Lesson war inhaltlich dünn, zeigte nur eine der drei CSS-Einbindungsarten und hatte schwarze, am Beamer unlesbare Code-Boxen. Der alte Skill legte Lessons pro Klasse ab und ließ an mehreren Stellen `erfragen` zu.
- **Considered**: Unterlagen als Obergrenze/Stoffgrenze (verworfen — die KM-Anforderung ist maßgeblich); Ablage pro Klasse (verworfen — Arbeitsort `unterricht/`, Kopie manuell); Per-Lesson-Inline-Styles für Code-Boxen (verworfen — zentrale Assets werden zentral korrigiert).
- **Tradeoff**: Der Klassenordner wird nicht mehr automatisch beschrieben; die Lehrperson kopiert Lesson + README von Hand. Die Konvention berührt Repos, die noch `<klasse>/prepared-lessons/` nutzen (PMM) — PMM wird nicht migriert, bleibt Referenz.
- **Issue**: #90

## 2026-03-04: Use docs/ai/ for knowledge persistence
- **Choice**: Store knowledge files in `docs/ai/` directory
- **Reason**: Follows common docs structure, keeps AI context with other documentation
- **Considered**: `_agents/`, `.opencode/knowledge/`
- **Tradeoff**: Slightly longer path, but more discoverable

## 2026-03-06: Use OpenCode YAML frontmatter for skill discovery
- **Choice**: Add OpenCode skill metadata directly to each `skills/<name>/SKILL.md`
- **Reason**: OpenCode only exposes linked skills when `SKILL.md` starts with valid frontmatter containing `name` and `description`
- **Considered**: Separate metadata files, leaving linked skill directories without metadata
- **Tradeoff**: Skill docs must carry a small metadata header, but discovery works reliably

## 2026-03-10: Keep skills self-contained for runtime loading
- **Choice**: Avoid factoring runtime-critical skill instructions into adjacent shared Markdown helper files
- **Reason**: Skills are loaded via the `skill` tool from global OpenCode config, so standalone `SKILL.md` files are safer than sidecar references
- **Considered**: A shared `skills/_shared/` folder for cross-skill teaching context
- **Tradeoff**: Some content repetition remains, but runtime behavior is more reliable and portable

## 2026-03-14: Centralize issue commands behind a dedicated workflow skill
- **Choice**: Refactor `issue-start`, `issue-commit`, and `issue-finish` into thin command wrappers around a shared `issue-workflow` skill
- **Reason**: The issue lifecycle rules, GitHub interactions, and commit requirements should stay consistent across all issue-oriented commands
- **Considered**: Keeping separate embedded instructions in each command file
- **Tradeoff**: The skill becomes broader, but maintenance is simpler and behavior stays aligned

## 2026-03-18: Consolidate repo-report into repograde
- **Choice**: Absorb the former `repo-report` analysis workflow into `skills/repograde/SKILL.md`
- **Reason**: Repository grading should have one authoritative skill, while `/repograde` stays a thin command wrapper and both single-repo and bulk mode share the same logic
- **Considered**: Keeping a separate generic analysis skill, or preserving the older agent-plus-skill split
- **Tradeoff**: The repograde skill becomes broader, but the grading workflow is clearer and easier to maintain

## 2026-03-19: Repograde writes basename-derived artifact files only
- **Choice**: In `repograde`, generate only `<basename>_grading.md` and `<basename>_email.json` per repository, and reserve shared `EMAIL.json` for the bulk-mode master aggregation step
- **Reason**: Artifact-based outputs are clearer than mutating `INDIVIDUAL.md` or `CLASS.md`, and they make the subagent/master split explicit in bulk mode
- **Considered**: Continuing to write `INDIVIDUAL.md` or `CLASS.md`, or allowing subagents to append directly to shared `EMAIL.json`
- **Tradeoff**: Bulk mode needs an explicit fan-in aggregation step, but per-repository outputs are simpler and less error-prone

## 2026-03-18: Dynamic concurrency for RepoGrader sub-agents
- **Choice**: Execute RepoGrader agents with dynamic concurrency (default 4 concurrent), starting the next agent immediately after one completes (with ~3 second delay)
- **Reason**: Maintains maximum throughput while keeping concurrent agents at a safe limit; OpenCode has no built-in throttling
- **Considered**: Batched execution (wait for all to complete before next batch), fully parallel or fully sequential execution
- **Tradeoff**: More complex than simple batching, but maximizes throughput without overwhelming API limits

## 2026-03-18: Centralize grading configuration in grading-shared skill
- **Choice**: Create `skills/grading-shared/SKILL.md` as single source of truth for class-to-address-style mapping, email formulas, and database patterns
- **Reason**: Both `knowledge-assessment` and `repograde` were duplicating class lists, email greetings/closings, and database lookup patterns
- **Considered**: Keeping configuration duplicated in each skill, or using a JSON config file
- **Tradeoff**: One more skill file, but eliminates duplication and ensures consistency across grading workflows

## 2026-03-21: Require second-person address (Du/Sie) in all grading content
- **Choice**: All grading content (grading reports, INDIVIDUAL.md, email bodies) must address students directly in second person, matching the class-based email salutation style
- **Reason**: Third-person address ("the student has...") is inconsistent with email salutations and feels impersonal; students should be addressed directly
- **Considered**: Mixed third-person in reports with second-person in emails, or only second-person in emails
- **Tradeoff**: Requires careful grammar (Sie vs Du conjugation in German), but creates consistent student experience

## 2026-03-23: Replace INDIVIDUAL.md with per-student grading files
- **Choice**: All grading skills use `<name>_grading.md` pattern instead of a single `INDIVIDUAL.md` file
- **Reason**: Consistent output pattern across all grading skills (repograde, knowledge-assessment, projectgrade); per-student files are easier to manage and align with `<basename>_grading.md` convention
- **Considered**: Keeping `INDIVIDUAL.md` for knowledge-assessment only, or using a different naming scheme
- **Tradeoff**: More files to manage in knowledge-assessment, but consistency across all grading workflows
- **Affected skills**: `knowledge-assessment` (now outputs `<name>_grading.md` instead of `INDIVIDUAL.md`)
- **Retained outputs**: `GRADINGS.md` and `CLASS.md` remain mandatory for knowledge-assessment

## 2026-03-27: Add mandatory exam-date parameter to knowledge-exam skill
- **Choice**: Require teachers to specify the exam date when generating knowledge-check exams
- **Reason**: Exams are created ahead of time for a specific planned date; using today's date by default led to mismatches between filename dates and actual exam dates
- **Considered**: Keeping today's date as default, or making exam-date optional with a prompt
- **Tradeoff**: One more required parameter, but ensures exam files are correctly dated from the start
- **Accepted formats**: ISO date (YYYY-MM-DD), literal `today`, or literal `tomorrow`

## 2026-04-01: Separate issue lifecycle from knowledge-persistence
- **Choice**: Add an explicit Issue Safety constraint to `knowledge-persistence` prohibiting it from closing, reopening, or changing issue state; add a new "Comment on Active Issue" step for traceability without closure
- **Reason**: Standalone invocation of knowledge-persistence was closing active GitHub issues because the skill had no constraint against it and the purpose language implied finality
- **Considered**: Relying on agent judgment alone, or making knowledge-persistence completely silent on issues
- **Tradeoff**: Skill is slightly more complex, but issue lifecycle ownership is now unambiguous

## 2026-04-01: Unify homework skills into per-lesson homework generation
- **Choice**: Merge `/homework` and `/homework-improve` into a single `homework` skill with no command wrapper. The skill generates per-lesson `Hausübung.md` (singular) files inside `<YYYY-MM-DD>_<topic>` lesson directories, invoked directly from inside the class folder.
- **Reason**: Two commands with confusing names, different output modes (read-only vs file-writing), and similar but divergent logic were unintuitive. Per-lesson files give students a single focused document instead of a cumulative file.
- **Considered**: Keeping two commands with better names; making one smart command with a mode flag; keeping cumulative `Hausübungen.md` format
- **Tradeoff**: Legacy `Hausübungen.md` files continue to exist in older class folders; grading skills must now support both formats (dual-source discovery)
- **Removed**: `commands/homework.md`, `commands/homework-improve.md`, `skills/homework-improve/SKILL.md`
- **Affected skills**: `homework` (rewritten), `repograde` (dual-source homework), `repogradesince` (dual-source homework)

## 2026-04-02: Add /improve command for repository self-analysis
- **Choice**: Create a planning-only `/improve` command that scans all commands and skills for inconsistencies, redundancies, stale references, and structural issues. Display findings to user without editing files.
- **Reason**: Manual cross-file analysis is error-prone as the repository grows; a repeatable command ensures quality checks are on-demand
- **Considered**: A lint-style script, automated CI checks, or relying on manual review
- **Tradeoff**: Command depends on agent judgment rather than deterministic parsing, but catches semantic issues that scripts cannot

## 2026-04-02: Factor shared grading protocols into grading-shared
- **Choice**: Move repository analysis protocol, homework discovery protocol, bulk grading concurrency rules, German/UTF-8 constraints, and reporting examples from `repograde` and `repogradesince` into `grading-shared/SKILL.md`. Grading skills now reference `grading-shared` instead of duplicating ~120 lines each.
- **Reason**: The two grading skills contained near-identical blocks for homework discovery (~120 lines), repository analysis (~40 lines), email/database rules (~10 lines), second-person examples (~20 lines), and German/UTF-8 constraints. Changes to shared logic had to be applied in two places.
- **Considered**: Creating a separate `skills/homework-shared/` skill, or keeping duplication with clearer comments
- **Tradeoff**: `grading-shared` becomes larger, but maintenance is single-source and inconsistencies are prevented
- **Also fixed**: concurrency default standardized to 5 (was 4 vs 5), `repogradesince` duplicate Source 2 header renamed to Source 3, `knowledge-exam` command missing `exam-date` parameter, `/knowledge` usage examples corrected to `/knowledge-exam`

## 2026-04-10: Merge repograde and repogradesince into unified repograde skill
- **Choice**: Remove `/repograde` and `/repogradesince` commands and the `repogradesince` skill entirely. Merge all logic into a single `repograde` skill that handles both full-history and date-filtered grading. The skill parses the user's request to determine mode (single-repo/bulk, filtered/unfiltered) instead of relying on separate command wrappers.
- **Reason**: Two commands with similar but divergent logic, plus a separate skill duplicating ~80% of repograde, created maintenance burden. A single skill with clear mode dispatch is simpler and less error-prone.
- **Considered**: Keeping two skills with shared base; keeping commands as thin wrappers with unified skill
- **Tradeoff**: The `repograde` skill is now larger and handles more modes, but there is a single source of truth for repository grading
- **Removed**: `commands/repograde.md`, `commands/repogradesince.md`, `skills/repogradesince/SKILL.md`
- **Also added**: Plan presentation before grading starts (homework discovered, repos to grade, output files)
- **Also added**: Email body format rules in `grading-shared` — plain ASCII text with code blocks as only allowed Markdown; praise guidelines (subtle, understated); structured email templates for homework and knowledge-check emails

## 2026-04-12: Overhaul projectgrade with holistic grading, PR analysis, and deleted-branch recovery
- **Choice**: Remove `/projectgrade` command and absorb its content into the `projectgrade` skill. Replace rigid numeric weight tables with a holistic descriptive assessment. Add Pull Request analysis, deleted-branch recovery, and further-contributions detection (wiki, CI/CD, tests, docs, project management).
- **Reason**: The command was a thin wrapper delegating entirely to the skill (same pattern as repograde unification). Numeric weights were too rigid for collaborative projects where students contribute in different ways (code, issues, reviews, documentation). Deleted branches were being missed in branch analysis.
- **Considered**: Adding PR scoring as a separate numeric weight category; keeping rigid weights alongside new contributions; creating a separate PR-analysis skill
- **Tradeoff**: The holistic approach is more subjective but fairer and more transparent — the grading report lists all contributions factually to support individual student conversations
- **Removed**: `commands/projectgrade.md`
- **Added sections**: "Differences from repograde", "Deleted Branch Recovery", "Pull Request Analysis", "Further Contributions", "Holistic Grading Philosophy"
- **Replaced**: Numeric weight tables → qualitative descriptive assessment with diligence rating (high/medium/low)
- **Acknowledged limitations**: Pair programming, offline coordination are invisible to Git

## 2026-04-13: Secure configuration via variable substitution and internal store
- **Choice**: Remove API keys from `opencode.json` in the repository. Use internal provider store (`opencode providers add`) for provider keys and `{file:...}` substitution for custom tokens (like SearXNG).
- **Reason**: Prevents accidental leakage of secrets in the public repository while maintaining a shared configuration structure.
- **Considered**: Environment variables (vulnerable to process inspection), cleartext JSON (unsafe).
- **Tradeoff**: Requires one-time local setup of the internal store and a local secret file, but achieves a "secret-free" repository.

## 2026-04-13: Translate internal logic and documentation to English
- **Choice**: Translate all `docs/ai/`, `agents/`, `commands/`, and `skills/` files to English, while strictly preserving German for student-facing output.
- **Reason**: English reasoning improves LLM instruction following for complex logic. Preserving German for students ensures the localized educational experience remains unchanged.
- **Considered**: Remaining in German, full English (including students).
- **Tradeoff**: Requires explicit language safety anchors (`MANDATORY GERMAN`) in skills to prevent accidental English output to students.

## 2026-04-13: Enhance SearXNG with time filtering and explicit search conventions
- **Choice**: Add `time_range` parameter to `searxng_search` tool and update its MCP schema and description.
- **Reason**: Without time filtering, high-authority legacy documentation (like Firefox 4 or MDN articles) can drown out brand-new technology releases (like Gemma 4) in search results.
- **Considered**: Heuristic-based auto-filtering in the tool-wrapper.
- **Tradeoff**: Agent must now explicitly decide when to use a time filter, but the behavior is more predictable and less "magical" than a heuristic approach.
- **Also added**: Explicit "Search Strategy" section to `CONVENTIONS.md` to guide agents.

## 2026-04-16: Standardize repograde output structure
- **Choice**: Add a mandatory `repograde` grading-report template with fixed top-level sections, fixed section responsibilities, and tighter email structure guidance for homework grading outputs.
- **Reason**: Repograde subagents were producing noticeably inconsistent grading bodies, especially in assessment size and emphasis, which made outputs harder to compare across students.
- **Considered**: Keeping the current flexible reporting guidance, or moving the full template entirely into `grading-shared`.
- **Tradeoff**: The skill instructions are more prescriptive and longer, but bulk and single-repo grading outputs are now more consistent and auditable.

## 2026-04-24: Add fork-policy skill for clean-main enforcement on forks
- **Choice**: Create a standalone `skills/fork-policy/SKILL.md` that forbids commits to `main`/`master` on forked repositories, requiring feature branches with naming pattern `feat/issue-N-short-description`.
- **Reason**: Forked repositories need a clean main branch for upstream syncing and to support multiple concurrent feature branches. The policy is loaded on demand rather than enforced by default — projects opt in via AGENTS.md reference or skill invocation.
- **Considered**: Adding the rule to AGENTS.md (always enforced), extending the issue-workflow skill, creating a policy directory
- **Tradeoff**: The policy only applies when explicitly loaded, but this avoids imposing restrictions on non-fork projects
- **Fork detection**: A repository is treated as a fork if it has more than one remote (simple heuristic)

## 2026-05-21: Add automatic assessment disclaimer to all grading emails
- **Choice**: Insert an automatic assessment disclaimer paragraph directly below the email greeting in all grading workflows.
- **Reason**: Transparency for students that the assessment is generated automatically and may contain errors.
- **Wording**: Tailored to address style (Du vs Sie) and type of assessment (Leistungsfeststellung vs Knowledge-Check).
- **Tradeoff**: Adds minor boilerplate, but establishes proper expectations and handles potential auto-assessment mistakes gracefully.

## 2026-05-22: Replace issue slash commands with natural language triggers
- **Choice**: Remove `commands/issue-start.md`, `issue-commit.md`, `issue-finish.md` and trigger `issue-workflow` skill via natural language phrases ("issue start", "issue commit", "issue commit and push")
- **Reason**: The user prefers saying phrases like "issue commit and push" rather than remembering slash commands; NLW is more intuitive and the agent can parse intent reliably
- **Considered**: Keeping slash commands alongside NLW, training on slash commands only
- **Tradeoff**: No tab-completable commands, but the workflow is more accessible and matches user's natural communication style

## 2026-05-22: Create AGENTS.template.md for project onboarding
- **Choice**: Add `AGENTS.template.md` as a generic onboarding template with placeholders, Knowledge Bootstrap, and Skill Triggers blocks
- **Reason**: New projects need a ready-to-copy AGENTS.md that references knowledge-persistence and issue-workflow skills; the template reduces setup friction
- **Considered**: Documenting setup only in README, keeping AGENTS.md as the single source
- **Tradeoff**: Two AGENTS files to maintain (project-specific + template), but onboarding is self-service

## 2026-05-22: Bilingual README with DE priority
- **Choice**: Rewrite README.md with German section first, English section second; add SearXNG server documentation, symlink instructions, and NLW descriptions
- **Reason**: Primary audience is German-speaking teachers and students at HTL Spengergasse; English section serves international opencode community
- **Considered**: German-only README, English-only README, side-by-side translation
- **Tradeoff**: Longer README, but both audiences are served appropriately

## 2026-05-22: Adopt Trunk-Based Development on main
- **Choice**: Always commit and push directly to the `main` branch. Never create feature branches or Pull Requests for development in this repository.
- **Reason**: Simplifies development, reduces process overhead, and aligns with the repository's direct development style.
- **Tradeoff**: Bypasses PR code review, but ensures faster integration for this utility template repository.

## 2026-05-22: Orchestrate README improvements via sub-agents across 12 repos
- **Choice**: Used the `orchestration` skill pattern (epic + sub-issues + Task agents) to improve READMEs across 12 independent repos: zazentimer, opencode-helpers, aitranscribe, aitranscribe-android, GRG-SWP, GRG-WMC, GRG-CS, GRG-POSTHEORIE, GRG-INFI, GRG-JAVA, GRG-NVS, htl
- **Reason**: Each repo had an outdated or missing README; parallel Task agents improved efficiency while each agent independently analysed the source code for accurate, project-specific documentation
- **Considered**: Manual per-repo edits, a single scripted approach
- **Tradeoff**: 12 parallel agents consumed significant context, but all completed successfully with project-specific, non-template READMEs
- **Languages**: English for zazentimer, aitranscribe, aitranscribe-android; bilingual for opencode-helpers; German for all teaching repos

## 2026-09-12: Remove the `telegram-send` skill
- **Choice**: Deleted the `telegram-send` skill; file delivery now goes through the bot's built-in UI.
- **Reason**: The current bot version can attach more files directly through its interface, so the raw-Bot-API skill is redundant.
- **Considered**: Keeping the skill as a fallback; installing the `opencode-telegram-send-file` plugin.
- **Tradeoff**: Loses scripted/agent-initiated sending, acceptable because the bot UI covers the use case.

## 2026-09-12: Slim `orchestration` to a scope-gated coordination policy
- **Choice**: Reduced `skills/orchestration/SKILL.md` from 367 lines of generic decomposition/delegation guidance to a short, scope-gated policy (coordinate only for multi-session/multi-sub-issue work; hard test gate), with pointers to `issue-workflow`, `knowledge-persistence`, and `code-review`.
- **Reason**: Current models already decompose and delegate to sub-agents natively; the generic bulk was no-op, and the skill duplicated the bootstrap protocol (with a phantom `docs/ai/ONBOARDING.md` reference and a numbering bug).
- **Considered**: Retiring the skill outright; keeping and refactoring it in place.
- **Tradeoff**: The "pure orchestrator, never writes code" mode now applies only to large work instead of being an unconditional default.

## 2026-09-12: Consolidate shared grading/search facts into single sources (P2)
- **Choice**: Three identical German-language blocks (`knowledge-assessment`, `projectgrade`, `repograde`) now reference `grading-shared`; the address-style table was removed from `projectgrade` and the class list from `knowledge-exam`; per-question point totals now live only in `knowledge-exam`; `searxng`'s duplicate API-parameter table was removed. A "Single Source of Truth" rule was added to `docs/ai/CONVENTIONS.md`.
- **Reason**: The same facts were maintained in up to four places, so a change in one could silently diverge from the others (the P1 email conflict was one such instance).
- **Considered**: A neutral shared language-rule document; keeping tailored copies in `homework`/`knowledge-exam`.
- **Tradeoff**: `homework` and `knowledge-exam` keep their tailored German statements (they name their own artifact and are loaded standalone); only the verbatim duplicates were collapsed.

## 2026-09-12: Progressive disclosure for long reference material (P3a)
- **Choice**: Moved illustrative and format reference out of six skills into sibling files loaded on demand: `grading-shared/EMAIL-EXAMPLES.md`, `knowledge-persistence/FILE-TEMPLATES.md`, `lehrplan/{KLASSEN-ZUORDNUNG,SPENGERGASSE-KLASSEN,RIS-PRAXIS,ERLAEUTERUNGS-QUALITAET}.md`, `repograde/REPORT-FORMAT.md`, `projectgrade/REPORT-FORMAT.md`. Normative rules stayed inline. Added `tests/test_skill_links.py` as a link guard.
- **Reason**: Six SKILL.md files were 460-1026 lines; examples, templates and branch-specific domain detail are not needed on every run, and burying them dilutes attention (per the `writing-for-agents` information hierarchy).
- **Considered**: Extracting normative protocols too (P3b); a neutral shared doc.
- **Tradeoff**: Normative content (missing-email, methodology, scoring, output language, Repo-Konventionen, Ausbildungszweig-Konzept) stays inline to avoid a pointer behind a pointer, so files shrink less than possible. `KLASSEN-ZUORDNUNG.md` is now the user-editable table.

## 2026-05-22: Restructure GitHub profile README with current projects
- **Choice**: Rewrote `georgernstgraf/georgernstgraf/README.md` to show current projects (zazentimer, opencode-helpers, aitranscribe) prominently, teaching repos in a table, and past projects condensed
- **Reason**: The profile was outdated and didn't reflect the three actively developed projects
- **Considered**: Keeping the old flat list, creating a personal website
- **Tradeoff**: Profile is now longer but gives a complete picture of active work

## 2026-05-21: Enforce pure AI evaluation, prohibit grading scripts
- **Choice**: Mandate pure AI reasoning for all student grading. Explicitly forbid agents from writing or invoking scripts, programs, test runners, linters, or automated checkers to assess student work.
- **Reason**: Agents were writing evaluation scripts that produced machine-like, impersonal grades that failed to account for the unique individuality of each student's submission. Direct AI reasoning produces higher-quality, more nuanced assessments.
- **Considered**: Allowing scripts for partial automation, or relying on agent judgment alone.
- **Tradeoff**: Pure AI evaluation is slower per-student but produces more thoughtful, individualized results. Sub-agents are used for parallelism instead of scripts.

## 2026-09-10: Repo-managed global agents via `agents/` directory
- **Choice**: Add a top-level `agents/` directory as the single global agent source, linked via `~/.config/opencode/agents` (mirror of the skills symlink pattern). Agent definitions are flat `agents/<name>.md` files; the filename becomes the agent name. First agent: `lehrplan-annotator` (ported from WI-Fachgruppe-Informatik's `.opencode/agent/`, where the repo-local copy was removed afterwards).
- **Reason**: Keep `~/.config/opencode` portable — agents are versioned in this repo exactly like skills, available on all hosts, and trunk-based. Explanation authoring (Erläuterungs-Ebene) deliberately uses the non-flash model `opencode-go/glm-5.3`.
- **Considered**: Global agents directly in `~/.config/opencode/agent/` (not portable), per-agent subdirectories like `skills/<name>/SKILL.md` (unnecessary — loader scans `**/*.md`)
- **Tradeoff**: Every `.md` in the `agents/` tree becomes an agent (loader glob `{agent,agents}/**/*.md`, `symlink: true`), so no auxiliary Markdown files are allowed inside `agents/`.

## 2026-09-06: Single-source SearXNG stack with public service URL
- **Choice**: The stdlib-only MCP server in `skills/searxng/scripts/opencode-searxng` is the single search implementation; the legacy requests-based server moved to `scripts/archive/`. The primary search instance is `https://searxng.claw.graf.priv.at` (no localhost entry in the fallback chain).
- **Reason**: The skill runs on multiple hosts — a localhost endpoint only resolves on the SearXNG host itself; the public URL works everywhere (on the SearXNG host it goes through the local nginx). One skill owning its MCP server also guarantees exactly one search skill.
- **Considered**: Keeping the requests-based server in `scripts/`, keeping `localhost:8888` first with public fallback
- **Tradeoff**: Requests from the SearXNG host take the nginx/TLS hop; the archived legacy copy remains in the repo (inert, unregistered).
- **Also added**: Richer tool schema (`category`, `engines`, `time_range`, `safesearch`) ported into the stdlib server; empty result sets are valid answers instead of triggering instance fallbacks.

## 2026-09-12: Route SearXNG egress via the school network (tinyproxy on gregor)
- **Choice**: Send all outgoing SearXNG engine traffic through a tinyproxy on host gregor (`10.8.0.16:1080`, over VPN `tun0`), so requests leave via the HTL Spengergasse school IP (`192.189.51.211`) instead of claw's datacenter IP. Configured globally in the instance's `settings.yml` (`outgoing.proxies`).
- **Reason**: claw's datacenter IP (`85.215.162.182`) is bot-blocked or served random/spam results by most engines; the school IP is treated like normal user traffic. `google` — now the primary general engine — only works via the school IP.
- **Considered**: Staying on the datacenter IP with the reduced engine set (no google; only mwmbl/searchmysite/brave), using a commercial proxy/VPN egress.
- **Tradeoff**: Search quality now depends on gregor + the VPN being up; if the proxy is down, all engines return 0 results (recovery is automatic via systemd restart). tinyproxy is restricted to the VPN interface (`Listen 10.8.0.16`, `Allow 10.8.0.0/24`).
- **Kept out of the skill**: These host/IP/proxy specifics are deployment operations, not portable usage knowledge. They live in `ARCHITECTURE.md`/`PITFALLS.md`; `skills/searxng/SKILL.md` only notes the 0-results failure mode and points to the docs.

## 2026-09-12: Keep Brave Search API as the non-scraper fallback; consolidate the account to prepaid
- **Choice**: Keep the `braveapi` engine in SearXNG as a dormant fallback, and use a single prepaid Brave "Search" plan (`$5`/1,000 requests, `$5` free credit per month) with a `$0` prepay balance so the service simply pauses when the free credit is used up. Retire the postpaid plan.
- **Reason**: `google` is now primary, but every other general engine is an HTML scraper exposed to the same bot-blocking arms race that forced the school-IP egress. `braveapi` is the only API-based engine (independent index, immune to scraping blocks) and costs nothing while suspended, so it is valuable insurance.
- **Considered**: Removing `braveapi` entirely to simplify the engine set; keeping both the postpaid and prepaid plans (rejected — the `$5` free credit is per plan, not per billing model, so a second plan adds no free credit while postpaid can incur pay-as-you-go charges).
- **Tradeoff**: The engine is unavailable whenever the monthly credit is exhausted or the key/auth is wrong, and a plan change requires generating a new API key and updating `settings.yml`. Prepaid caps spend but gives no overage.
- **Verified 2026-09-12**: After topping up, a direct Brave call returned HTTP 200 and the instance `engines=braveapi` query returned results with an empty `unresponsive_engines` list — no restart required.

## 2026-09-12: Quality-gated Brave fallback in the wrapper (credit conservation)
- **Choice**: Keep `braveapi` `disabled: true` on the instance and implement a two-phase search in `skills/searxng/searxng-search.sh`: phase 1 queries the normal engines; phase 2 queries `engines=braveapi` only when a general search yields no reasonable result — 0 results, or no Google result and fewer than 3 results. Results are merged and deduplicated (primary first) and the answer carries `fallback_used`/`fallback_reason`. An explicit `engines=` argument bypasses the fallback.
- **Reason**: Brave was in the default engine pool, so every search consumed its small monthly quota. SearXNG has no native conditional fallback (`weight` only re-ranks), so the quality gate lives in our canonical search script, where it is portable and versioned.
- **Considered**: Leaving Brave enabled and relying on ranking weight (does not gate usage); a SearXNG plugin (heavier and instance-specific); agent-only manual escalation (no enforcement).
- **Tradeoff**: Brave fires only when results are weak — real failures still get a good answer while quota lasts far longer. The thresholds (0 / no-Google & <3, general only) are a heuristic, hardcoded in the script for portability.
- **Also fixed**: SearXNG ignores `engines=` whenever `categories=` is present (the MCP always sends `category=general`), so explicit engine selection had silently never worked — the wrapper now omits the category when engines are given.

## 2026-09-12: Repo-root tests/ with a hermetic stdlib unittest suite
- **Choice**: Add a root `tests/` directory covering the repo's executable code (currently the `searxng` skill). Tests use Python 3 `unittest` plus an in-process `http.server` mock and run with `python3 -m unittest discover -s tests -v`; no network and no external dependencies.
- **Reason**: Tests are development tooling for the repo, not part of the globally symlinked skills. A hermetic mock makes the fallback logic (triggers, merge/dedupe, explicit-engine bypass, instance chain) verifiable without spending Brave quota or depending on the live instance.
- **Considered**: Putting tests inside the skill (`skills/searxng/tests/` — pollutes the global symlink); pytest (extra dependency vs. the stdlib-only MCP); a CI workflow (repo has no CI and is trunk/SVN-oriented — deferred).
- **Tradeoff**: The suite patches a temp copy of the `INSTANCES=(...)` array in `searxng-search.sh` rather than adding a production seam, keeping the shipped script free of test-only environment variables or arguments — at the cost of coupling the tests to that literal.

## 2026-09-13: Prioritized engine chain with a token gate (supersedes the quality-gated fallback)
- **Choice**: Replace the two-phase quality gate in `skills/searxng/searxng-search.sh` with a strict prioritized chain for general searches: `brave` → `google` → `mwmbl,searchmysite` → `braveapi`. A tier fails on suspension (`unresponsive_engines`) or 0 results. `braveapi` is queried **only** when `brave` and `google` both failed and the free tier-3 result has fewer than 3 hits (`FALLBACK_MIN_RESULTS`); when it runs, its results are merged ahead of the free results (URL-deduplicated). The envelope now carries `engine_used`/`fallback_used`/`tried`/`unresponsive_engines`; `fallback_reason` is dropped. Explicit `engines=` and non-general categories bypass the chain.
- **Reason**: The user's overriding goal is good results while minimizing Brave-API spend. `brave` and `google` are both HTML scrapers and are frequently blocked *at the same time* on the shared school-IP egress, so a plain `brave → google → braveapi` chain would spend a Brave request on almost every search. Inserting the free `mwmbl,searchmysite` tier as a buffer and gating the paid API behind a `< 3` free-result threshold keeps the token usage low while still escalating to the independent Brave index when the free result is too thin. `brave` first (it is the scraper least blocked in practice) and `google` second keeps the chain free-first.
- **Considered**: The literal user chain `brave → google → braveapi` (rejected — token-heavy); "strict: braveapi only when every free engine returns 0" (rejected — accepts mwmbl noise too often); a parallel `brave,google` tier (rejected in favour of strict sequential so `google` is not queried when `brave` works); a local result cache with TTL (rejected — the SearXNG/Redis cache suffices).
- **Tradeoff**: Quality now depends on the free tier-3 bar (`< 3`): a query that returns exactly 3 mwmbl hits never escalates to Brave. The threshold is a hardcoded heuristic, kept in the script for portability. Worst-case latency is four sequential requests; per-request timeout is 20 s for tier 1 and 12 s thereafter, and the MCP subprocess timeout is raised to 90 s.
- **Also changed**: `run_query` now remembers the **first** responsive instance and reuses it for later tiers (instead of the last, which could be a dead mirror); chain tiers propagate `time_range`/`safesearch`/`language`/`pageno`; the mock and both test modules were rewritten for per-engine resolution and the new chain semantics.

## 2026-09-13: SearXNG access control (shared secret) + local hardening
- **Choice**: Close the public instance. nginx now enforces **HTTP Basic Auth** (shared secret, `/etc/nginx/searxng.htpasswd`) on the whole `searxng.claw.graf.priv.at` vhost for UI and API, plus `limit_req` (60 r/m, burst 20) and `limit_conn`; the SearXNG container port is published as `127.0.0.1:8888` only; `searxng-search.sh` authenticates from `$SEARXNG_AUTH` or `~/.config/opencode/searxng.cred`; intended clients are claw/think/dell. Local hygiene: `/home/georg` → `750`, `opencode.service` gets `UMask=0077`, secret files → `600`, key-bearing `settings.yml.bak*` deleted.
- **Reason**: On 2026-09-13 the instance was found publicly reachable and used by third parties — foreign-language queries in the container logs that never appeared in the nginx access log, i.e. requests hitting `8888` **directly**, bypassing the proxy; plus `TelegramBot`-UA API calls with explicit `engines=`. The leaked Brave key (`settings.yml` plaintext) was indirectly queryable by anyone via `engines=braveapi`, so an open instance risks the paid Brave quota.
- **Considered**: Leaving the instance open with only rate limiting (rejected — the goal is claw/think/dell-only); IP allowlist / Tailscale-only (rejected — 443 stays open and the hosts' addresses are not fixed); disabling the JSON API entirely (rejected — the MCP tool and bots depend on it).
- **Tradeoff**: A single shared credential must be deployed to claw/think/dell and rotated by hand; a credential leak reopens the instance. Public reachability was the real problem; `robots.txt`/noindex did **not** actually limit indexing before 2026-09-13 (`robots.txt` returned `401` and there was no `X-Robots-Tag`) — an explicit indexing policy was added afterwards (see the 2026-09-13 vhost indexing decision below).
- **Open item (not yet done)**: The SVN deployment mirror `svn+ssh://www@murl/home/www/svnrepos/georg` (`EDV/Deployed/`) contains secret material — SearXNG/Brave/GitHub tokens, bot `.env` files, the OpenCode password, and **private key material** (internal CA `ca.key` + host `*.key`/`.pem`, SSH host keys, a user `id_rsa`, OpenVPN keys, `EDV/api-keys.txt`). No rotation was performed (repo is access-protected). History purge (`svnadmin dump`/`svndumpfilter`, ~3.1 GB / 7420 revs) is pending a decision because the scope is far larger than the search secrets.

## 2026-09-13: SearXNG vhost indexing policy (public robots.txt + X-Robots-Tag) and per-vhost logging
- **Choice**: Serve `/robots.txt` on the SearXNG vhost **without** auth (`location = /robots.txt`) as `User-agent: *` / `Disallow: /`; add a server-level `add_header X-Robots-Tag "noindex, nofollow, noarchive" always;`; suppress the backend's own `X-Robots-Tag` with `proxy_hide_header`. Split the vhost logs into `/var/log/nginx/searxng.access.log` (custom `searxng` `log_format` incl. `rt=$request_time`) and `searxng.error.log`.
- **Reason**: With the whole vhost behind Basic Auth, `/robots.txt` returned `401`, so well-behaved crawlers (observed: `OAI-SearchBot/1.4` at 22:30 on 2026-09-13) never learned the site should not be indexed. A public `Disallow: /` plus `X-Robots-Tag` gives an explicit, machine-readable exclusion while access stays gated. Dedicated logs make Basic-Auth `401`s and rate-limit `429`s measurable instead of being buried in the shared `access.log`.
- **Considered**: Proxying the backend's own `robots.txt` (rejected — it is permissive, `Allow: /`); leaving the `401` as the only signal (rejected — invisible to robots parsers); a separate `map`/bot allow-list (deferred).
- **Tradeoff**: `robots.txt` is now reachable without a credential and confirms the host exists; it is a policy signal only (misbehaving bots ignore it) — Basic Auth remains the real gate. The custom `log_format` must live in the `http` context (`conf.d`).
- **Deployment**: mirrored 1:1 into the SVN `EDV/Deployed` snapshot (revision 7424), together with the earlier auth/limit/log backfill; `conf.d/searxng-limits.conf` and `conf.d/searxng-logformat.conf` added there.

## 2026-09-15: Continuous issue awareness + proactive commit/push (replaces wait-for-trigger policy)
- **Choice**: Make issue-linked work a continuous state instead of a user-invoked mode sequence. (1) The agent always knows which GitHub issue it works under; it searches open issues first, creates a new issue without user interaction when the task is clearly new, and asks only when the assignment is ambiguous. (2) After every completed, verified unit of work the agent commits (with `(#N)` issue reference) and pushes to trunk immediately — no waiting for a trigger. (3) Issue closure: normally ask the user; autonomous closing only when the goal is fully covered, verification is green, no open sub-issues, and nothing contradicts completion. (4) Implemented as a repo-root `AGENTS.global.md` linked to `~/.config/opencode/AGENTS.md` (same symlink pattern as skills/agents), plus a rewrite of `skills/issue-workflow/SKILL.md` (modes `start`/`commit`/`finish` are now manual overrides of the continuous behavior).
- **Reason**: Daily observations: completed issues stayed open too often, and uncommitted/unpushed work accumulated, causing unnecessary merge conflicts when resuming on another host. The old skill rule "do not commit in `start` mode unless the user explicitly asks" reinforced both.
- **Considered**: Only changing the skill (insufficient — opencode's built-in "never commit unless asked" default would still win); per-project overrides via `AGENTS.template.md` only (earlier projects would keep the wait-for-trigger behavior); asking before every commit (still too much friction).
- **Tradeoff**: Commits land more frequently on `main` — mitigated by the green-commit gate (tests/lint must pass first). The global override applies to all repos, so read-only/grading skills and student repos are explicitly excluded in `AGENTS.global.md`; those skills' own "never commit" rules always win. Requires an opencode session restart once to load the new global file.

## 2026-09-17: Gregor SearXNG instance is the school's agentic search instance (rollout: think → dell → student agents)
- **Choice**: Position the Gregor SearXNG instance (`http://10.8.0.16` — VPN `tun0`, port 80, no auth) as the search instance that empowers agents: live as MCP primary on think (#74, `SEARXNG_CHAIN=gregor`), dell replication next, then gradual onboarding of student agents (students empower their own agents with it — no browser-UI role for student use).
- **Reason**: One school-wide instance for agentic search keeps chain semantics and egress behavior uniform across agent hosts. Google-CAPTCHA suspensions on the shared school-IP egress are a browser-context phenomenon — agent-side they are absorbed by the engine chain (`google` → `brave` → `braveapi`), so students clicking "Verify I'm Human" on google.com is unrelated to instance health.
- **Considered**: Keeping claw primary everywhere (Gregor would stay an egress-proxy host only); offering the Gregor web UI as a student search portal (rejected — the instance's role is agentic, students search in the browser).
- **Tradeoff**: All agent hosts share Gregor's availability; when it is down, the claw fallback in each host's MCP environment carries the load.
## 2026-09-23: create-lesson output conventions — dark toggle, README housekeeping, Aufgabe framing
- **Choice**: (1) Every lesson HTML carries a shared light/dark toggle asset (`assets/`: CSS variables + toggle JS), OS default via `prefers-color-scheme`, persisted in `localStorage`, print light, no CDN. (2) The three housekeeping infos (Lehrplan · KM-Bezug · Runtime) live in a `## Housekeeping` block at the very bottom of the Tages-README, not in the HTML header. (3) Student-facing wording is always **Aufgabe**, never "Hausübung"; the Aufgabe **is** the Mitarbeit.
- **Reason**: Driver was the GRG-WMC 5akif async-await lesson (dark-only HTML; Tages-README led with KM-Bezug/Lehrplan/Runtime, burying the content). "Aufgabe = Mitarbeit" reframes the take-home task as graded participation so it reads as classwork, not optional homework.
- **Considered**: Inline per-lesson toggle code (rejected — duplicate, shared asset wins); housekeeping in the HTML footer (rejected — the README is the index); keeping "Hausübung" with an "Aufgabe" gloss (rejected — one term).
- **Tradeoff**: On-disk master files may still be named `hausaufgabe.md`/`Hausübung.md` (repo convention) while the student-facing term is Aufgabe; `homework`/grading skills keep their existing artifact names.
- **Issue**: #77 (`3183819`)

## 2026-09-23: Skills-Entkopplung von mattpocock — alles aus opencode-helpers
- **Choice**: Alle Skills werden in `opencode-helpers/skills/` gepflegt;
  OpenCode-Instanzen werden per Symlink (`~/.config/opencode/skills`)
  versorgt. Projekt-Repos führen kein `.opencode/`-Verzeichnis (in GRG-PMM
  entfernt). Übernommen: neuer globaler `create-lesson`-Skill (Bau von
  Klassen-Lektionen aus Semesterplänen, Abgrenzung zu `teach` als Referenz);
  Zweistelligkeits-Regel für Klassen-Lessons im `teach`-Skill (Selbststudium
  vierstellig ausgenommen); vier nur-projektlokale Skills aus dem alten
  Symlink-Bestand (`handoff`, `to-questionnaire`, `wait-what`,
  `writing-for-agents` inkl. SKILL-MECHANICS; Codex-`agents/` weggelassen).
  `grill-me`/`grilling`/`teach`-Deltas waren trivial (Frontmatter) —
  Helpers-Bestand gilt. Falscher lokaler Commit im mattpocock-Klon per Reset
  entfernt (Klon wieder sauber, kein Push ins Upstream).
- **Reason**: Host-Konfigurationsfehler — `GRG-PMM/.opencode/skills/
  productivity/` zeigte in den mattpocock-Klon statt in entkoppelte Skills;
  4 Skills existierten nur dort (nirgends versioniert unter eigener
  Kontrolle). Die Entkopplung war früher entschieden, aber nie vollzogen.
- **Tradeoff**: `sync-upstream-skills` muss die übernommenen Inhalte bei
  Upstream-Syncs erhalten (Prüfpunkt); `create-lesson` ist Eigenentwicklung
  ohne Upstream. Neustart von opencode nötig, damit neue/geänderte Skills
  laden.

## 2026-09-23: create-lesson Quiz 3–5 Fragen (passungsabhängig) mit Rotation
- **Choice**: Statt "genau 1 Frage pro Lesson" erzeugt `create-lesson` **3–5 Fragen** je nach Stoff; die Richtige-Positionen rotieren ausgewogen über die Fragen (A/B/C/D), je Frage genau eine Richtige. Die Lessons-Tabelle führt die Sequenz (z. B. `B·A·C·D·B`).
- **Reason**: Die GRG-WMC-Lektion async/await (siehe #77) brauchte für mehr Stoff mehr Prüf-Oberfläche; eine Frage deckt mehrstufige Konzepte nicht ab.
- **Considered**: Fest bei 5 (verworfen — Stoffmenge schwankt); bei 1 bleiben (verworfen — zu dünn für mehrstufige Lessons).
- **Tradeoff**: Die Rotation wird pro Lesson statt pro Frage dokumentiert (Sequenz in der Tabelle); Präludium/Skill verlangen das Ablesen der Start-Rotation.
- **Issue**: #78 (`6049e7f`)

## 2026-09-24: oc-models-report moves into the repo with a 12h auto-refresh cache (#79)
- **Choice**: `scripts/oc-models-report` (Python 3, stdlib only) replaces the old SVN `~/bin` script. It caches the `opencode models --verbose` dump at `~/.local/share/oc-models-report/models-verbose.txt` (`$XDG_DATA_HOME` respected) and regenerates it silently-but-visibly (prints `collected info of <N> models`) whenever the cache is missing or older than 12 h. CLI: `<substring> …` filters plus `--refresh` (force) and `--file PATH` (parse a given dump, bypass cache); the old `~/f` default and positional path arg are gone. Failed regeneration falls back to the existing (stale) cache with a stderr warning, or exits 2 when no cache exists. `~/bin/oc-models-report` becomes a symlink into the repo (committed in SVN); the script's table output is byte-identical to the old one. Hermetic tests (`tests/test_oc_models_report.py`, fake collect command + temp cache dir) cover generate/skip/stale/force/`--file`/fallback/no-match.
- **Reason**: The old script forced a manual `opencode models --verbose > ~/f` step before every use; the model list changes slowly, so a TTL cache removes the friction while staying fresh enough.
- **Considered**: `~/.cache/` per XDG (rejected — user chose `.local/share`); keeping the script source in SVN (rejected — helper scripts belong in the versioned project); a lock file for concurrent regenerations (deferred — atomic `os.replace` makes races harmless).
- **Tradeoff**: A stale cache is silently used (with warning) when regeneration fails; the 12 h TTL is fixed unless `OC_MODELS_REPORT_MAX_AGE` overrides it.

## 2026-09-24: oc-models-report --provider <ID> (exakt, case-insensitive) (#80)
- **Choice**: `--provider ID` schränkt die Ausgabe auf Modelle eines Providers ein; der Match ist exakte, case-insensitive Gleichheit gegen `providerID` (kein Substring). Unbekannter Provider → `error: unknown provider: <ID>` auf stderr, exit 2. Genau ein Provider pro Aufruf. `filters` ist jetzt `nargs="*"`, aber ohne Filter und ohne `--provider` bricht argparse ab (exit 2). Provider-Selektion und Substring-Filter sind additiv (`--provider openrouter opus`); ohne Filter listet `--provider` alle Modelle des Providers.
- **Reason**: Provider-Scoping war vorher nur über Substrings im gemeinsamen Haystack (provider/id/name/family) möglich, was Treffer anderer Provider nicht ausschließt.
- **Considered**: Substring-Match für Provider (verworfen — Tippfehler sollen auffallen); mehrere/kommagetrennte Provider (verworfen — YAGNI); unbekannter Provider als „no match“ mit exit 1 (verworfen — Nutzungsfehler, kein leeres Ergebnis).
- **Tradeoff**: Provider-Fehler wird erst nach einem evtl. Cache-Refresh geprüft (die „collected info“-Zeile kann davor erscheinen). Tests decken provider-only, provider+Filter, case-insensitive, exakter Match (Teilstring-Fehler), unbekannter Provider, provider+Filter ohne Treffer und „weder noch“ ab.
- **Issue**: #80

## 2026-09-24: issue-workflow schließt erledigte Issues autonom und nennt den Vollzug (#81)
- **Choice**: Der Agent schließt ein Issue, sobald er das Goal als vollständig umgesetzt ansieht und die vier Sicherheitskriterien erfüllt sind (Goal komplett, Tests/Lint grün, keine offenen Sub-Issues, kein User-Widerspruch) — **ohne vorher zu fragen**. Der Vollzug wird in der finalen Nachricht an den User genannt (Issue-Nummer + „closed“); bei einem nicht erfüllten Kriterium wird stattdessen berichtet und nachgefragt. Angeglichen in `skills/issue-workflow/SKILL.md` (Purpose, Issue Completion, Output Expectations) und `AGENTS.global.md`.
- **Reason**: Die bisherige Policy („normally asks the user before closing“) erzwang einen unnötigen Bestätigungs-Schritt am Ende jedes vollständig erledigten Arbeitsblocks; der Nutzer wünscht den Abschluss als Default, solange die Sicherheitskriterien greifen.
- **Considered**: „Immer schließen ohne Gate“ (verworfen — rote Tests oder offene Sub-Issues dürfen nicht stillschweigend zugehen); nur das Skill ohne `AGENTS.global.md` ändern (verworfen — die gespiegelte Policy wäre widersprüchlich geworden).
- **Tradeoff**: Autonome Closures sind weniger sichtbar kontrollierbar; die vier Kriterien und die Sub-Issue-Prüfung bleiben die Bremse, Read-only-/Grading-Skills bleiben ausgenommen.
- **Supersedes**: Teil (3) des Eintrags „2026-09-15: Continuous issue awareness + proactive commit/push“.
- **Issue**: #81

## 2026-09-24: oc-models-report Substring-Filter trifft auch „free"-Kosten (#82)
- **Choice**: `matches()` hängt den gerenderten Kostenwert (`fmt_cost`) an den Such-Haystack an. Damit findet `oc-models-report free` alle Modelle mit `cost` 0/0 (nicht mehr nur solche mit `:free` in der id), und `--provider groq free` listet die kostenlosen Groq-Modelle. Bewusst **nur** die Kosten-Zelle, keine Kontext- oder Capability-Keywords.
- **Reason**: Der Filter durchsuchte nur `provider id name family`; `free` matchte Zufallstreffer über `:free`-id-Suffixe, verfehlte aber echte 0/0-Modelle wie bei Groq (die Kosten-Spalte rendert „free", war aber nicht durchsuchbar).
- **Considered**: Kontextgrößen („128k"/„1m") mitdurchsuchen (verworfen — nicht angefragt, Rauschen); semantische Keywords für Capabilities/Modalitäten (verworfen — die Tabelle zeigt ✓/–, kein Text); dediziertes `--free`-Flag (verworfen — der bestehende Positions-Filter genügt).
- **Tradeoff**: Da `fmt_cost` fehlende Kosten als 0/0 behandelt, matchen auch Modelle ohne `cost`-Block auf `free`; der Kosten-String (z. B. `0.15/0.6`) wird zusätzlich durchsuchbar.
- **Issue**: #82

## 2026-09-25: create-lesson — Lektion immer im Datums-Ordner, Aufgaben-Referenz Pflicht, Quiz 1–5 (#83)
- **Choice**: `create-lesson` legt jede Lektion **immer direkt im Datums-Thema-Ordner** `<klasse>/YYYY-MM-DD__thema/` ab, als `lesson.html` plus Tages-README; ein separater `lessons/`-Ordner wird nicht mehr verwendet (bestehende sind Legacy, werden nicht migriert). Der Tages-README enthält **immer** eine Aufgaben-Referenz (Kurzbeschreibung + Abgabe) — im Skill-Abschnitt, in der Verifikation und im Nachziehen als Pflicht festgehalten. Quiz-Umfang von starr 3–5 auf **1–5, stoffabhängig** gelockert. Kohorten-spezifische Aufhol-/Recap-Lektionen dürfen direkt in der Zielkohorte entstehen.
- **Reason**: Der `lessons/`-Ordner widersprach dem Skill-eigenen Tages-README (`lesson.html` im Datums-Ordner) und verschleierte Datum/Thema; die Klassen-Lessons 01–03 nutzten real genau 1 Quiz, was die 3–5-Regel überstreng machte. Die Aufgabe ist die Mitarbeit und muss am Ablageort (README) auffindbar sein.
- **Considered**: `NN-thema-slug.html` im Datums-Ordner (verworfen — Nummer lebt in Kicker/Tabelle, Dateiname fest); einfacher Unterstrich `YYYY-MM-DD_thema` (verworfen — reale Ordner nutzen doppelt); 3–5 beibehalten (verworfen).
- **Tradeoff**: Nummerierung `NN` ist nur noch in Kicker + Lessons-Tabelle sichtbar, nicht im Dateinamen; Altbestand `lessons/` bleibt als tote Ablage liegen (bewusst).
- **Issue**: #83

## 2026-09-25: create-lesson — Aufgabe als erster `## Aufgabe`-Abschnitt (#84)
- **Choice**: Die Aufgabe im Tages-README ist ein **eigener `## Aufgabe`-Abschnitt (H2)** und steht **als erster H2** (direkt nach dem Inhaltsüberblick, vor Haushalts-/weiteren Abschnitten) — kein Listenpunkt. Das Layout-Template, die Verifikation und das Nachziehen im Skill sowie die Classroom-Material-Konvention in `docs/ai/CONVENTIONS.md` sind angeglichen.
- **Reason**: Ein Listenpunkt zwischen „Setup/Quiz" geht optisch unter; die Aufgabe ist die Mitarbeit und soll als eigener Abschnitt auffindbar sein.
- **Considered**: Listenpunkt mit Fettdruck (verworfen — zu unauffällig); Aufgabe erst nach weiteren Abschnitten (verworfen — Nutzer: erster H2).
- **Tradeoff**: Der Inhaltsüberblick bleibt eine reine Liste (Setup/Quiz), die Aufgabe wird strukturell gleichrangig mit Housekeeping.
- **Issue**: #84

## 2026-09-25: Grading — Klassen-Adressen + knowledge-assessment im Git-Working-Tree (#85)
- **Choice**: `grading-shared` führt `4ahwit` und `5ahwit` als **Informal**; `knowledge-assessment` darf aus einem normalen Ordner **oder** einem Git-Working-Tree laufen, führt aber selbst keine Git-Operationen aus und committet seine Ausgaben nie. `docs/ai/CONVENTIONS.md` unterscheidet jetzt: `repograde`/`projectgrade` brauchen Git-Kontext, `knowledge-assessment` nicht. **Superseded by #160:** the "no Git operations / never commits its outputs" part is superseded — `knowledge-assessment` runs in the private `<subject>-T` repository and commits and pushes its grading outputs there (the class addresses remain).
- **Reason**: Beide Änderungen waren lokal vorbereitet und uncommittet; die alte pauschale Git-Verbotsregel widersprach dem gewünschten Einsatz von `knowledge-assessment` in geklonten Repos.
- **Considered**: Git-Verbot beibehalten (verworfen — blockiert legitime Nutzung); ein `4ahwit`/`5ahwit`-Sonderfall in `knowledge-assessment` (verworfen — die Adresstabelle gehört in `grading-shared`).
- **Tradeoff**: Die Aussage „no Git" gilt nur noch für `knowledge-assessment`, nicht für alle Grading-Skills; die Konvention wurde entsprechend aufgespalten.
- **Issue**: #85

## 2026-09-27: teach/create-lesson — `prepared-lessons/` + zentraler `assets/` + Bootstrap/Badge (#86)

- **Choice**: Lektionsablage heißt `prepared-lessons/` (vorbereitete, noch nicht terminierte Lektionen); terminierte Lektionen liegen im Datums-Ordner. Es gibt genau **einen** repo-weiten `assets/`-Ordner (Repo-Root), den alle Seiten über einen generischen Inline-Bootstrap finden (Loader leitet den Root aus seiner eigenen URL ab — kein Repo-Name im Code). Jede erzeugte HTML-Seite trägt den Badge „Auf GitHub Pages ansehen". Nutzung über Live-Server/Pages, nicht `file://`.
- **Reason**: Lesson-Ordner sollen innerhalb des Repos beliebig (auch tief) verschiebbar sein, ohne dass CSS/JS-Links brechen; ein zentraler Asset-Ordner plus generischer Loader leistet das. Firefox' `file://`-Origin-Policy blockiert zentrale Assets aus Eltern-/Geschwisterverzeichnissen, daher Live-Server statt `file://`.
- **Tradeoff**: Seiten brauchen einen Server (kein Doppelklick auf die Datei); `file://` wird nicht mehr unterstützt.
- **Origin**: GRG-PMM #19.

## 2026-09-27: oc-models-report — `--sort KEY` + `--reverse` (#87)

- **Choice**: `scripts/oc-models-report` bekommt `--sort KEY` (Default `model`). Schlüssel: `model` (Aliase `id`, `name`), `provider`, `in`/`input`, `out`/`output`, `cost` (Aliase `$`, `mtok`, `price` = Summe input+output), `ctx`/`context`. **Alle** Schlüssel sortieren aufsteigend; `-r`/`--reverse` kehrt den aktiven Schlüssel um. Bei Gleichstand bleibt die Model-id aufsteigend als stabiler Sekundärschlüssel; ein unbekannter Schlüssel ist ein Fehler (Exit 2).
- **Reason**: Große Provider-Listen (z. B. `--provider groq`) ließen sich nur nach Model-id sortiert lesen; die natürliche Frage „billigstes/größtes Kontextfenster zuerst" brauchte manuelle Nacharbeit.
- **Considered**: Für `ctx` absteigend als natürliche Richtung (verworfen — Nutzer wollte überall aufsteigend plus `--reverse`); Richtung als Suffix im Schlüssel (`ctx:desc`, verworfen — ein Flag reicht); `$`/`mtok` nur auf den Output-Preis (verworfen — Summe input+output abgestimmt).
- **Tradeoff**: `cost` ist ein gemischter Skalar (Summe), keine der beiden angezeigten Spalten exakt; die Anzeige zeigt weiterhin getrennt `in/out`.
- **Issue**: #87

## 2026-09-27: oc-models-report — PARAM-Spalte + kuratierte model-params.json (#88)

- **Choice**: `scripts/oc-models-report` zeigt eine `PARAM`-Spalte (total/aktiv, in `B`/`m`/`T`, `~` bei Schätzung, `–` unbekannt) und sortiert per `--sort params` (Aliase `param`, `size`) aufsteigend nach `total`; Unbekannte landen **immer** am Ende (asc wie desc). Die Zahlen kommen aus `scripts/model-params.json` (Felder `total`, `active`, `estimated`, `source`, `note` plus top-level `aliases`). Lookup-Key = letzter Pfadabschnitt der Model-id, lowercase, `:free` abgestreift, dann Alias-Auflösung. Laden über `--params PATH`, `$OC_MODELS_REPORT_PARAMS` oder `model-params.json` neben dem Skript (`realpath(__file__)`, überlebt den `~/bin`-Symlink); fehlende Datei = still alle `–`, kaputte Datei = stderr-Warnung. `--params-missing` druckt die Arbeitsliste der noch nicht erfassten Keys. Pflege über den **repo-lokalen** Projekt-Skill `.opencode/skills/model-params/` (Trigger in `AGENTS.md`).
- **Reason**: Der `opencode models --verbose`-Dump enthält keine Parameterzahl, und die Quelle dahinter (`models.dev/api.json`) ebenfalls nicht — deren `size`-Keys sind Kontext-Tarifgrenzen (`{"type":"context","size":32000}`), `open_weights` ist das einzige Größen-nähe Signal. Eine eigene, versionierte Tabelle ist die einzige belastbare Quelle und über den Symlink auf allen Hosts identisch.
- **Considered**: Parameter aus dem Modellnamen parsen (verworfen — inkonsistent, MoE `aNb`/`xNb` und geschlossene Modelle ohne Größe); `models.dev` abfragen (verworfen — kein Feld); Skill global unter `skills/` statt repo-lokal unter `.opencode/skills/` (verworfen — Pflege-Skill gehört nur in dieses Repo, `customize-opencode` nennt `.opencode/skills/` als Projekt-Skill-Ort); fehlende Datei als Fehler (verworfen — Report soll ohne Tabelle nutzbar bleiben).
- **Tradeoff**: 212 der 524 Keys bleiben bei `note` statt Zahl (proprietäre/undisclosed Modelle, Router, Nicht-LLM-Tools); geschätzte Werte sind mit `~` und `estimated` markiert. Der Suchkey ignoriert Provider-Prefixe, daher teilen sich gleichnamige Modelle verschiedener Provider einen Eintrag (erwünscht); reine Schreibweisen-Varianten (`claude-opus-4-5` vs `-4.5` vs `opus4-5`) werden über `aliases` kanonisiert.
- **Origin**: Recherche einmalig über HF-API (`safetensors.total`), OpenRouter (`hugging_face_id`), Vendor-Docs und Artificial Analysis; Skill hält den Ablauf für neue Modelle reproduzierbar.
- **Issue**: #88

## 2026-10-19: SearXNG-Skill instanz-neutral (#112)
- **Choice**: `searxng-search.sh` ships no endpoints and no credentials: `SEARXNG_PRIMARY` is **required** (clear config-error envelope otherwise), `SEARXNG_FALLBACK` optional; auth per instance only (`_AUTH` direct value — set-but-empty = no auth — or `_CRED_FILE`). The built-in instance list (`claw` + dead public fallbacks `etsi.me`/`baresearch.org`) and the shared `$SEARXNG_AUTH`/`~/.config/opencode/searxng.cred` default are removed. Chain profile `gregor` renamed to `strict` (legacy alias accepted until host overlays migrate). SKILL.md and the MCP tool description carry no domain/URL; deployment specifics point at the instance host's repository. Tests now inject env assignments instead of patching the `INSTANCES` literal.
- **Reason**: The skill runs on private hosts (→ private claw instance) and school hosts (→ school gregor instance, owner repo `Die-Spengergasse/KI-Kustodiat` #36). A hardcoded private domain leaked into school agents; a shared credential default risked sending private credentials to any instance; cross-instance fallbacks were the very entanglement being removed.
- **Considered**: Keeping claw as built-in default (rejected — leaks the private domain into school contexts); per-skill profiles as example files (rejected — instance knowledge belongs to the host, not the portable skill); keeping the shared cred default (rejected — implicit credential spray).
- **Tradeoff**: Hosts without an overlay now fail loudly instead of silently using a default; per-instance auth is more config, but explicit. `SEARXNG_AUTH` env var and `searxng.cred` fallback semantics are gone — existing overlays using `_CRED_FILE` are unaffected.
- **Issue**: #112

## 2026-09-28: knowledge-persistence endet immer mit eigenem Commit + Push (#89)

- **Choice**: `knowledge-persistence` schreibt die `docs/ai/`-Dateien und **committet + pusht sie danach zwingend** in einem eigenen Commit mit Issue-Referenz (`docs: persist knowledge (#N)`; SVN: `svn ci`). `issue-workflow` wurde angeglichen: `commit`/`finish` erzeugen danach keinen leeren Commit mehr und erwarten einen **Post-Close-Follow-up-Commit**, weil `STATE.md`/`HANDOFF.md` den geschlossenen Zustand protokollieren. `commands/knowledge-persist.md` nennt den Commit+Push ebenfalls.
- **Reason**: Die Skill-Doku ließ offen, was mit den nach dem Code-Commit geschriebenen Knowledge-Dateien passiert — sie konnten uncommitted zurückbleiben und vom Trunk divergieren (in einer Session real beobachtet).
- **Considered**: Knowledge in den bestehenden Code-Commit falten (verworfen — STATE/HANDOFF entstehen zwangsläufig nach dem Close); nur im `finish`-Modus committen (verworfen — der Dauerzustand-Pfad persistiert ebenso).
- **Tradeoff**: Zwei Commits pro Finish (Code/Doku + Knowledge-Follow-up) sind normal; der Agent muss einen leeren Commit erkennen und unterlassen. `knowledge-persistence` schließt weiterhin **nie** Issues — nur `issue-workflow`.
- **Issue**: #89

## 2026-10-17: OpenCode-Server + Telegram-Bot als user systemd services (#111)

- **Choice**: Auf jedem Host laufen der OpenCode-V2-Server (`opencode.service`, `opencode serve --service`, nur `127.0.0.1`, Basic-Auth-Passwort aus `~/.config/opencode/service.json`) und je Host ein eigener Telegram-Bot (`oc-tg-bot-<host>.service`, `npx @grinev/opencode-telegram-bot@latest`, App-Home `~/.config/oc-tg-bot-<host>`) als **userbezogene** systemd-Units. Die Vorlagen liegen versioniert in `dotfiles/systemd/user/`; `sudo loginctl enable-linger "$USER"` ist Pflichtbestandteil der Installation. Umgesetzt für `kik` (V2-Default-Port `49374`) analog zum Referenz-Host `gregor` (Port-Pin `4096`).
- **Reason**: Bis dahin lief der kik-Server als ad-hoc-Prozess, der weder Reboot noch Logout überlebte; `dotfiles/bash_functions.sh` (`oc-restart`, `su-*`) adressierte eine `opencode.service`, die es auf kik noch gar nicht gab. Die Unit-Vorlagen im Repo verhindern, dass die Konfiguration nur auf dem jeweiligen Host existiert (bis dahin war sie nirgends versioniert).
- **Considered**: `/etc/systemd/system`-Units mit `User=`-Direktive (verworfen — user services brauchen kein root, laufen mit dem Nutzer-Home und sind über `systemctl --user`/`su-*` bedienbar); Upstream-Doc-Setup mit globalem npm-Install (verworfen — `npx` mit gepinntem `OPENCODE_TELEGRAM_HOME` genügt und folgt dem Bestand); `ExecStartPre=rm settings.json` von gregor mitkopieren (verworfen — verwirft Bot-Einstellungen, Pinned Message und Session-Cache bei jedem Restart); Port `4096` auch auf kik (verworfen — der V2-Default `49374` ist bereits registriert und der Bot-Default für V2 passt dazu).
- **Tradeoff**: `npx @latest` und `opencode upgrade` in `ExecStartPre` ziehen bei jedem Start Updates — bewusst (headless Hosts), birgt aber das Risiko, dass ein Restart eine neue Version aktiviert. Node-Pfade in `Environment=PATH` sind nvm-versionsspezifisch und bleiben damit hostspezifisch (Platzhalter in der Vorlage).
- **Issue**: #111

## 2026-10-17: STT quality-first — `whisper-large-v3` statt `-turbo` auf allen Bot-Hosts (#111)

- **Choice**: Die Telegram-Bots transkribieren Voice-Nachrichten über Groq mit `STT_MODEL=whisper-large-v3`; `whisper-large-v3-turbo` wird nicht mehr verwendet (gregor lief noch auf turbo und wurde mitgezogen).
- **Reason**: Quality-first — für Diktate in Schul- und Repo-Arbeit zählt die Erkennungsqualität mehr als die Latenz; die Latenz wird clientseitig gelöst (gleiche Linie wie KI-Kustodiat-intern#1). Beide Modelle sind bei Groq verfügbar (`/openai/v1/models`) und mit dem Bot-Key abrufbar (per API verifiziert), der Wechsel ist eine `.env`-Zeile plus Bot-Restart.
- **Considered**: turbo als Default behalten (verworfen — Qualität); Modell pro Host unterschiedlich (verworfen — Hosts sollen gleich sein); Modell zentral konfigurieren (verworfen — es gibt keinen zentralen Ort, die Bot-`.env` ist der einzige).
- **Tradeoff**: Etwas höhere Transkriptions-Latenz. Neue Hosts müssen den Wert bewusst setzen — der Unit-Template-Kommentar (`dotfiles/systemd/user/oc-tg-bot.service`) nennt ihn deshalb explizit.
- **Issue**: #111

## 2026-11-02: create-lesson — Quiz-Format 2.0 und Übungsbeispiele (#122)

- **Choice**: Lernquizzes im Skill sind Checkbox-Quizzes mit **0–4 richtigen
  Optionen** (Lösungsmenge je Frage), **einem Überprüfen-Button je Quiz**,
  Färbung, Infokugeln mit Lösungsmenge und Begründungen sowie
  „Nochmal versuchen". Quizze sind mit dem Stoff **verzahnt** (W3Schools-
  Muster, ~4 Fragen je Abschnitt), die Schwierigkeit steigt, die Gesamtzahl
  folgt dem LM-Urteil bei vollständiger Stoffabdeckung.
- **Reason**: Das Quiz ist ein Lernquiz, kein Punkttest; Mehrfach-richtig
  entspricht dem WÜ-Format und verhindert Rate-Erfolge; ein zentraler
  Prüf-Button macht die Auflösung zum gemeinsamen Klassengespräch.
- **Choice**: Jede Lesson erzeugt **drei abzugebende Übungsbeispiele**
  (`Übungsbeispiele.md`, Beispiel 1–3, je ≥ 2 Teilaufgaben); der letzte
  Lesson-Abschnitt heißt „Übungsbeispiele".
- **Choice**: Die **Tages-README-Vorlage entfällt**; der Abschlussbericht
  liefert eine Kopierzeile, Lehrplan/KM/Runtime stehen als
  `<details>`-Block in der Lesson.
- **Considered**: Alpine.js für die Quiz-Interaktion (verworfen — CDN-Verbot,
  Vanilla-JS im zentralen `assets/quiz.js` reicht); fixe 5×4-Quizstruktur
  (verworfen — Umfang folgt dem Stoff).
- **Tradeoff**: `assets/quiz.js` der Repos muss beide Modi können
  (Checkbox = neu, Radio = alt), sonst brechen bestehende Lessons.
- **Issue**: #122

## 2026-11-03: create-lesson — Schülerperspektive (Erklärungsempathie) (#123)

- **Choice**: Neuer Abschnitt „Schülerperspektive" zwischen Bauablauf und
  Prepared Lessons, verankert per Querverweis in Dramaturgie-Schritt 5:
  sparsam mit Abkürzungen/Fachjargon (beim ersten Auftreten einführen),
  nichts Unerklärtes in den Text werfen (Rechenzwischenschritte, keine vom
  Himmel fallenden Werte), Warnings als Konsequenz bereits eingeführter
  Konzepte erklären statt als isolierter „Was tun"-Absatz, Empathie vor
  Knappheit.
- **Reason**: Beim Überarbeiten der KM7-02-Chi-Quadrat-Lesson (GRG-PMM)
  fielen wiederkehrende Mängel auf: df/H₀/p ohne Einführung, übersprungene
  Rechenschritte (z. B. die M3-Zellbeitragsdivision), die
  „seltene-Zellen"-Formeleigenschaft stand unverbunden neben der
  Chi-Approximations-Warning. Die Lehrperson wünschte explizit eine
  allgemeine Regel („Empathie mit einem Schüler, der die Materie zum ersten
  Mal sieht") statt einer Liste fachspezifischer Anweisungen.
- **Considered**: Sechs konkrete Statistik-Didaktikmuster (Beitrags-Tabelle,
  Randsummen-Kontrolle, Frei/Fest-Gitter, H₀-Sprachhygiene,
  Formel-als-Konsequenz-Bindung, Plain-Text-Formeln) als eigene Regeln
  (verworfen — zu domainspezifisch für einen konventionsbasierten,
  fachunabhängigen Skill); die Muster bleiben als „Beispielhaft"-Zeile im
  Abschnitt erhalten.
- **Tradeoff**: Die Regel ist weicher und damit weniger mechanisch prüfbar
  als eine Punktliste; die Verifikation bleibt beim LM-Urteil.
- **Issue**: #123

## 2026-11-17: knowledge-exam — `[ ]`-Zeilen statt a)–d), Lösung per Position (#135)

- **Choice**: Jede MC-Aussage steht als eigene, nicht umbrochene Zeile
  `[ ] <Aussage>` — ohne Buchstaben-Label, ohne Bullet, eine Aussage pro
  physischer Zeile. Die Schülerin antwortet, indem sie die Klammer durch `[x]`
  (zutreffend) oder `[-]` (mehrdeutig) ersetzt und sie sonst leer lässt. Das
  Lösungsfile wiederholt die Aussagen nicht mehr: Kopfzeile
  `Richtig: ☑ ☑ ☐ ☑` plus vier nummerierte Kurzbegründungen, beides in der
  Reihenfolge der Angabe. Der Quality Gate ruft den neuen Format-Lint
  `skills/knowledge-exam/scripts/check-exam-format.sh` auf; die
  Rater-Sicherheitsregel spricht statt von „Option a)" von der „ersten
  Aussage".
- **Reason**: Der KC 3ahwii 2026-11-09 ließ sich nicht als MC-Test
  durchführen: `a)`–`d)`-Präfixe und über zwei Zeilen umbrochene Aussagen
  machten das Ankreuzen zur Handarbeit und jede Weiterverarbeitung der Abgabe
  fehleranfällig. Die Klammerform entspricht dem Lesson-Quiz-Format 2.1 und ist
  mechanisch ersetzbar.
- **Considered**: Buchstaben beibehalten und nur die Umbrüche entfernen
  (verworfen — das Ersetzen `a)` → `[x] a)` bleibt Handarbeit); Aussagen im
  Lösungsfile wiederholen (verworfen — doppelter Text driftet gegen die
  Angabe; die Positionsbegründung ist kurz und prüfbar).
- **Tradeoff**: Ohne Buchstaben ist die Zuordnung Angabe↔Lösung rein ordinal;
  eine verschobene Position fällt nicht durch Textvergleich auf. Deshalb prüft
  der Quality Gate Position für Position, und jede Begründung muss ihre Aussage
  paraphrasieren.
- **Tradeoff**: Der Format-Lint ist ein Struktur-Checker ohne Punktevergabe —
  die Regel aus #52 („pure AI evaluation, keine Bewertungsskripte") bleibt
  gewahrt.
- **Issue**: #135
