---
type: History Archive
title: History
description: Chronological archive of superseded decisions and pruned entries.
tags: [helpers, history]
generated: { by: opencode/knowledge-persistence, at: 2026-12-31T19:25:10Z }
status: stable
---
# History

Chronological archive of superseded decisions and pruned entries.
Entries here are no longer active truth. Never delete from this file.

## 2026-12-17 (SUPERSEDED 2026-12-31, origin: DECISIONS.md, reason: #185 — das `sessions`-MCP hat die Schreib-Aktion `compact`): #172 — Titelzusatz „Read-only“ und Klausel „keine Session-Mutation“

Überschrieben sind genau zwei Stellen des Eintrags „`sessions` MCP + Session-Wiederverwendung in der Issue-Pipeline (#172)“; alle übrigen Aussagen dieses Eintrags gelten weiter. Nachfolger: DECISIONS 2026-12-31 (#185).

- **Titel bis 2026-12-31:** `` ## 2026-12-17: Read-only `sessions` MCP + Session-Wiederverwendung in der Issue-Pipeline (#172) ``
- **Satz im Choice-Punkt bis 2026-12-31 (nach „`state` (active/idle), `outcome`.“):** „Keine Schwellen, kein `verdict`, keine Session-Mutation.“
- **Origin**: docs/ai/DECISIONS.md (#172, Titel und ein Satz im Choice-Punkt); Grund: #185 — das `sessions`-MCP ist seit 2026-12-31 Telemetrie plus genau eine Aktion (`compact`).

## 2026-12-30 (SUPERSEDED 2026-12-31, origin: ARCHITECTURE.md, reason: #185 — das `sessions`-MCP ist Telemetrie plus eine Aktion, nicht mehr read-only): `session-context`-Zeilen mit den Zusagen „Read-only“ und „no session mutation“

- **Skript-Zeile bis 2026-12-31 (Anfang):** „Read-only MCP server (Python 3, stdlib only), registered as `sessions` (tools `status`/`list`/`find`)“
- **`issue-pipeline`-Zeile bis 2026-12-31 (Ausschnitt):** „… live in the skill and consult the read-only `sessions` MCP …“
- **Skill-Zeile bis 2026-12-31:** „Read-only OpenCode session telemetry MCP server `sessions` (context fill, last-step/cumulative tokens and cost, active state); data only — no thresholds, no verdicts, no session mutation“
- **Origin**: docs/ai/ARCHITECTURE.md (Zeilen für das Skript `opencode-session-context`, den Skill `session-context` und `issue-pipeline`); Grund: #185 — vier Tools `status`/`list`/`find`/`compact`, die drei Telemetrie-Tools liefern weiterhin nur Daten.

## 2026-12-17 (SUPERSEDED 2026-12-31, origin: STATE.md, reason: #185 — das `sessions`-MCP ist Telemetrie plus eine Aktion, nicht mehr read-only): #172-Absatz — „Neuer read-only MCP-Server `sessions`“

- **Satz im Absatz „`sessions` MCP + Session-Wiederverwendung in der Issue-Pipeline (#172, 2026-12-17) — CLOSING“ bis 2026-12-31 (Anfang):** „Neuer read-only MCP-Server `sessions` (`skills/session-context/scripts/opencode-session-context`, Tools `status`/`list`/`find`)“
- **Origin**: docs/ai/STATE.md (#172-Absatz); Grund: #185 — das `sessions`-MCP hat seit 2026-12-31 zusätzlich die Aktion `compact`.

## 2026-12-30 (SUPERSEDED 2026-12-30, origin: HANDOFF.md, reason: erledigt in #182 — `init`-Hinweis gelandet in `f7f041b`): Task 16 — `pipeline-state.py init` nennt nach `NEW planning` den Triage-Check

16. [ ] #182 Folge (bewusst sequenziert, nicht in #182 gebaut; der Issue
        bleibt offen, bis das drin ist): `pipeline-state.py init` druckt
        `NEW planning` auch für ein Ticket, das schon einen Triage-Plan trägt
        (Marker-Kommentar + Label) — die Triage-Übernahme (#179) adoptiert ihn
        richtig, nur der Wortlaut liest sich, als starte die Planung. Ändern:
        - `skills/issue-pipeline/scripts/pipeline-state.py` (`cmd_init`,
          `print("NEW planning")`, Stand `be6b77a`: Z. 153): nach
          `NEW planning` einen Hinweis drucken, z. B.
          `NEW planning (no local state — check the ticket for a triage plan first)`
        - `skills/issue-pipeline/SKILL.md`: Satz „`init` prints `NEW planning`
          or `RESUME <phase>`“ (Stand `be6b77a`: Z. 169) nachziehen
        - `tests/test_issue_pipeline.py`: die fünf Assertions, die auf genau
          `"NEW planning"` vergleichen (`grep -n 'NEW planning'`; Stand
          `be6b77a`: Z. 266, 355, 357, 454, 535; die `startswith`-Zeile 262
          im Snippet-Test bleibt grün)
        - **Trigger: nur, wenn auf dem Host keine Pipeline läuft** — ein
          laufender Lauf führt das Skript live über den Symlink
          `~/.config/opencode/skills` aus. Vor dem Edit prüfen:
          `ls /tmp/opencode-<username>/issue-pipeline/*.json` (alles
          außerhalb `archive/`) und je Datei das Feld `phase` lesen. Stand
          2026-12-30 18:06 CET: `georgernstgraf-polished-recognition-330.json`
          (`code_review`, live), `georgernstgraf-polished-recognition-343.json`
          (`closing`), `georgernstgraf-polished-recognition-361.json`
          (`planning`). Ein `closing`-State, der nur auf den Owner wartet,
          ist kein laufender Lauf — entscheidend ist, ob eine Session den
          Lauf gerade treibt (`sessions` MCP: `state` aktiv vs. `idle`).
        - Danach: `python3 -m unittest discover -s tests` grün, `docs/ai` unter
          #182 nachziehen, Issue schließen.

- **Erledigt (2026-12-30, `f7f041b`)**: `cmd_init` druckt für einen frischen
  State `NEW planning (no local state — check the ticket for a triage plan
  first)`; der `init`-Satz in `SKILL.md` und die fünf exakten Assertions
  (Konstante `NEW_STATE`) sind nachgezogen. Gelandet, als keine Session mehr
  eine Pipeline trieb: Der State `polished-recognition#330` war um 18:16 CET
  archiviert, für `#361` und `#343` fand `sessions.find` keine Session.
  Das Skript nennt den Triage-Check nur (stdlib-only, hermetisch) —
  DECISIONS 2026-12-30 (#182); die Warteregel steht in PITFALLS.
- **Origin**: docs/ai/HANDOFF.md (Task 16); Grund: in #182 umgesetzt
  (`f7f041b`) — erledigte Aufgaben bleiben nicht in HANDOFF.md.

## 2026-12-15 (SUPERSEDED 2026-12-15, origin: PITFALLS.md, reason: behoben in #158 — Selektor + `archive` umgesetzt, `7b3b919`): Issue-Pipeline State im geteilten per-User-`tmpdir`

- **Fremde, fertige State-Files blockierten einen neuen Lauf.**
  Das per-User-`tmpdir` (`/tmp/opencode-<username>`) ist **über Sessions und
  Repositories geteilt**; ein beendeter Lauf aus einem anderen Repo hinterließ
  seinen State (`polished-recognition` #284, Phase `closing`), und
  `comment`/`enter` scheiterten mit `expected exactly one state file, found 2`.
- **Seit #158:** Alle State-Subkommandos (`show`, `comment`, `enter`, `base`,
  `verdict`, `budget`, `phase`) referenzieren ihren State explizit über
  `--repo OWNER/REPO --issue N` — andere Dateien im Ordner sind damit
  unschädlich. Ohne Selektor gilt nur noch der Einzeldatei-Fallback; bei 0
  oder ≥2 Dateien nennt der Fehler den Selektor (`--repo`/`--issue` sind nur
  gemeinsam gültig). Ein beendeter Lauf (`phase == closing`) wird mit
  `archive --repo … --issue …` atomar nach `<tmpdir>/issue-pipeline/archive/`
  verschoben; `archive` lehnt aktive Phasen ab. Der Skill ruft `archive` in
  Phase 5 nach dem Close (im Zweig „User action needed“ bleibt der State
  bewusst in `closing` liegen).
- **Historische Notiz:** Der frühere Workaround war manuelles
  `mv <tmpdir>/issue-pipeline/<state>.json <tmpdir>/issue-pipeline/archive/`
  vor dem ersten `init`/`comment`/`enter`; Löschen ist unnötig (die Datei ist
  der einzige Beleg des alten Laufs). Bei fremden Resten und einem Aufruf ohne
  Selektor hilft der Selektor, nicht das Verschieben.

- **Origin**: docs/ai/PITFALLS.md; Grund: Bug in #158 behoben und gepusht
  (`7b3b919`), das Verhalten ist jetzt DECISIONS/ARCHITECTURE-Stoff.

## 2026-09-06 (SUPERSEDED 2026-04-01, origin: DECISIONS.md, reason: unified homework decision): Add homework-improve as a standalone education skill
- **Choice**: Implement `/homework-improve` as a thin command wrapper around a dedicated `homework-improve` skill that writes `Hausübungen.md`
- **Reason**: The workflow needs reusable rules for class-folder history analysis, German homework expansion, newest-first ordering, and re-entrant updates
- **Considered**: Embedding the workflow directly into the command file, or overloading `knowledge-exam` with homework behavior
- **Tradeoff**: One more standalone skill to maintain, but the homework workflow stays explicit and reusable
- **Superseded by**: 2026-04-01 unified homework decision
- **Origin**: docs/ai/DECISIONS.md
- **Reason**: Pruned — carried a "Superseded by: 2026-04-01 unified homework decision" marker; superseded entries do not stay in active files.

## 2026-09-06 (SUPERSEDED 2026-04-01, origin: DECISIONS.md, reason: unified homework decision): Add /homework command as read-only homework suggestion generator
- **Choice**: Implement `/homework` as a thin command wrapper around a dedicated `homework` skill that outputs suggestions without modifying files
- **Reason**: Teachers need quick homework ideas from recent lesson commits; unlike `/homework-improve`, this should be read-only for easy copy-paste
- **Considered**: Combining with `/homework-improve`, or extending `/knowledge-exam`
- **Tradeoff**: Another standalone skill, but keeps the read-only output pattern explicit and separate from file-modifying workflows
- **Superseded by**: 2026-04-01 unified homework decision
- **Origin**: docs/ai/DECISIONS.md
- **Reason**: Pruned — carried a "Superseded by: 2026-04-01 unified homework decision" marker; superseded entries do not stay in active files.

## 2026-09-06 (SUPERSEDED 2026-09-06, origin: DECISIONS.md, reason: chat/build/plan agents no longer exist; SearXNG part covered by the 2026-09-06 single-source decision): Use dedicated chat agent and SearXNG MCP server
- **Choice**: Implement a dedicated `chat` agent and a Python-based SearXNG MCP server
- **Reason**: Users often ask non-project related questions; a dedicated agent avoids "context watering" from plan-mode restrictions. SearXNG provides up-to-date web research capabilities.
- **Considered**: Using the plan agent for chat, using built-in websearch tools
- **Tradeoff**: Requires a local SearXNG instance and a custom MCP wrapper, but provides superior search quality and privacy.
- **Origin**: docs/ai/DECISIONS.md
- **Reason**: The chat agent (and the `agents/` management it depended on) no longer exists; the still-valid SearXNG MCP server part is recorded in the 2026-09-06 "Single-source SearXNG stack" decision.

## 2026-09-06 (SUPERSEDED 2026-09-06, origin: DECISIONS.md, reason: no `agents/` directory and no `~/.config/opencode/agents` links remain): Manage global OpenCode agents via repository symlinks
- **Choice**: Store global agent definitions in `agents/` and link them to `~/.config/opencode/agents/`
- **Reason**: Centralizes configuration in the `opencode-helpers` repository for version control and easy updates across environments.
- **Considered**: Copying files manually, using a specialized configuration manager
- **Tradeoff**: Requires manual setup of symlinks (documented in README), but ensures single source of truth.
- **Origin**: docs/ai/DECISIONS.md
- **Reason**: The `agents/` directory was removed from the repo (verified 2026-09-06); global agents are no longer repo-managed.

## 2026-09-06 (SUPERSEDED 2026-09-06, origin: CONVENTIONS.md, reason: MCP servers now live inside their skill directory; ~/bin is the SVN toolset symlink): Custom MCP servers in scripts/ + ~/bin symlink
- Custom MCP servers are stored in `scripts/` and symlinked to `~/bin/`.
- **Origin**: docs/ai/CONVENTIONS.md (File Layout)
- **Reason**: The searxng MCP server lives in `skills/searxng/scripts/` and is referenced by absolute path in `opencode.json`; `~/bin` on every host is a symlink to the personal SVN toolset (`~/svn/georg/EDV/Toolset`), not a repo-script target.

## 2026-09-06 (SUPERSEDED 2026-09-06, origin: STATE.md, reason: skill runs on multiple hosts; public URL is primary): localhost:8888 as first SearXNG instance
- STATE.md bullet claimed `localhost:8888` first in the `searxng-search.sh` instance chain.
- **Origin**: docs/ai/STATE.md (2026-09-06 snapshot, same day)
- **Reason**: `localhost:8888` only resolves on the SearXNG host; the chain is now `https://searxng.claw.graf.priv.at` → `etsi.me` → `baresearch.org`.

## 2026-09-12 (SUPERSEDED 2026-09-01, origin: DECISIONS.md, reason: current bot version attaches files directly through its UI): Send Telegram files via raw Bot API instead of a plugin
- **Choice**: New `telegram-send` skill sends files with `curl` against the Telegram Bot API, reusing the running bot's token from `~/.config/oc-tg-bot*/.env`
- **Reason**: Works immediately in any session without config changes or opencode restarts; the plugin alternative (`opencode-telegram-send-file`) requires a plugin entry plus restart
- **Considered**: Installing the `opencode-telegram-send-file` plugin, telling the user to download via the bot's `/ls` file browser
- **Tradeoff**: Skill duplicates a small amount of delivery logic that a plugin would centralize; token handling is restricted to shell variables to avoid leaking secrets
- **Origin**: docs/ai/DECISIONS.md
- **Reason**: Removed — the current bot version attaches files directly through its UI, making the skill redundant.

## 2026-09-30 (SUPERSEDED 2026-10-06, origin: DECISIONS.md, reason: repo-sync now fetches all remotes and catches branches up — see #106): repo-sync — the script reports, the agent decides (#96)
- **Choice**: `repo-sync` ersetzte `morning-sync` (#93) und invertierte die Arbeitsteilung. `scripts/repo-sync.sh` war **fact collector only** — enumeriert die Roots aus einer versionierten `config.json`, läuft `git fetch` und `svn up`, meldet `owner`/`branch`/`upstream`/`ahead`/`behind`/`dirty` plus Porcelain-Status je Repo; committet/pusht nie. Der **Agent** urteilt (Phase B commit, Phase C push nach `push.allow_owners`/`deny_paths`/Upstream, Phase D Report). Die `~/bin`-Helfer wurden aus dem Sync entfernt: `allgits-pull` (fehlerfreies `awk | sh`, machte #93s Abbruch-Gate wirkungslos) und `svnkack.sh` (leere Commit-Message). `opencode upgrade`/`restart_service` wanderten hinter `host_steps` (beide default `false`).
- **Reason**: Die nützliche Routine ist „sync my repos“, nicht „restart dell“. Uncommittete Arbeit ist eine Ermessensfrage — ein Skript kann nur `git add -A`, was die halbfertigen Commits und Secret-Leaks erzeugt, die die Commit-Policy verhindern will. Collect vs. decide zu trennen hält das Deterministische deterministisch.
- **Considered**: `morning-sync` behalten und nur Pushen ergänzen (verworfen — Name/dell-Bindung irreführend); `morning-sync` als dünner Wrapper (verworfen); Skript committet alles per `git add -A` (verworfen); SSH/SVN-Hostprofil pro Host (verworfen).
- **Tradeoff**: Der Skill ist ein Protokoll, die Korrektheit hing an der Agenten-Befolgung; Commit/Push nicht skript-garantiert; `tests/test_repo_sync.py` pinnte das Collector-Verhalten.
- **Also**: Letzter `https://user:token@`-Remote (`cha-spg/pos-wmc-fachgruppe-inf-erw`) auf `git@github.com:` normalisiert. PDFs/CatchLog-Dateien bewusst **nicht** in `commit.never_commit_globs`.
- **Issue**: #96
- **Origin**: docs/ai/DECISIONS.md
- **Reason**: Superseded by #106 — das Skript ist nicht mehr „fact collector only“: es fetcht alle Remotes und zieht clean ausgecheckte Branches per ff/rebase nach (und räumt tote Sekundär-Remotes auf). Die Commit-/Push-Freiheit aus #96 gilt weiter und ist im #106-Eintrag restated.
