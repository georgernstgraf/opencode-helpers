---
type: Architecture
title: Architecture
description: Living structural map of the system.
tags: [helpers, architecture]
generated: { by: opencode/knowledge-persistence, at: 2027-01-02T04:45:00Z }
verified: { by: opencode/knowledge-persistence, at: 2027-01-02T04:45:00Z }
status: stable
---
# Architecture

Living structural map of the system as of 2027-01-02.
Overwritten when structural changes occur during a session.

## Overview

opencode-helpers is a template repository providing standardized skills,
agents, commands, scripts, and knowledge persistence patterns for AI-assisted
development workflows in opencode. Skills in `skills/` contain all workflow
logic (and, for the search skills and session-context, their own MCP servers); the thin command layer in
`commands/` delegates to skills. Global agents live in `agents/` as flat
`<name>.md` files (linked via `~/.config/opencode/agents`). Utility scripts
live in `scripts/` (retired ones in `scripts/archive/`). Executable code is
covered by a hermetic `unittest` suite in `tests/`. Session context is
persisted to a structured set of knowledge files in `docs/ai/`.

## Agents (`agents/`)

| Agent | Purpose | Model |
|-------|---------|-------|
| `lehrplan-annotator` | Authors the Erläuterungs-Ebene (KM-Überblicke, Lernziel- und Lehrstoff-Erläuterungen as blockquote annotations) for HTL curriculum extracts per the `lehrplan` skill's quality criteria; law text stays untouched | `cortecs/glm-5.3#high` (non-flash — explanation authoring needs the strongest language model) |
| `issue-janitor` | Weekly issue housekeeping for `georgernstgraf/polished-recognition`: closes owner-verdict and reporter-verdict issues that are stale for 30 days without a complaint, and does nothing else; read-only outside its own memory | `deepseek/deepseek-flash#high` |
| `issue-labeler` | Daily issue triage run for a GitHub repo: triages only milestone-free, label-free tickets (claimed tickets stay untouched), runs phase 1 of the issue pipeline (planner, question sieve, optional plan review before `ready to ride on`), posts the marker plan comment, sets exactly one label (`ready to ride on` or `open questions`) and catches the ticket status up with the single-issue form (`issue-status.py sync <N>`; its shell allow-list is anchored to that script's `sync` form); skips on a dirty clone; never implements, commits or closes | `deepseek/deepseek-flash#high` |
| `issue-planner` | Issue pipeline, phase 1–2: reads the onboarding files, the issue and the code; writes the plan file (checklist, batched questions, closing condition) and revises it on reviewer objections; read-only outside the plan file | `deepseek/deepseek-flash#high` |
| `issue-reviewer` | Issue pipeline, phases 2 and 4: independent plan and code review in a fixed JSON verdict; only evidenced, essential findings are `blocking`; read-only | `zai-coding-plan/glm-5.4#high` (another model family than the flash agents) |
| `issue-worker` | Issue pipeline, phases 3–4: implements the approved plan in green, issue-linked commits and fixes code-review objections; never closes the issue | `deepseek/deepseek-flash#high` |

## Commands (`commands/`)

| Command | Purpose | Delegates to |
|---------|---------|-------------|
| `/improve` | Planning-only analysis of commands/skills for inconsistencies | none |
| `/issue` | Argument layer of the pipeline (plan → plan review → implementation → code review → close). Candidates are the open issues of the current repository (`gh issue list --state open --limit 100 --json number,title,labels,updatedAt`); `$ARGUMENTS` resolves to one of them — **a number** (`/issue 57`, also `owner/repo#57` for this repository) is the ticket number, **anything else** (`/issue the flaky audio-focus test`) describes the issue and is matched against titles and labels (a candidate's body is read only where that leaves the choice open), **empty** means every candidate matches. One match starts the pipeline; several show the ten most recently updated plus the total and ask via the `question` tool; none say so and offer the ten. The command restates no rule of the skill — sessions, rounds and briefs are the skill's (#182) | `issue-pipeline` |
| `/knowledge-assess` | Assess student knowledge-check submissions | `knowledge-assessment` |
| `/knowledge-exam` | Generate a German mini-exam from Git history | `knowledge-exam` |
| `/knowledge-persist` | Persist session context into docs/ai/ files | `knowledge-persistence` |
| `/nextprompt` | Run `aitranscribe -q` and treat output as next instruction | none (external tool) |
| `/tmpissue` | Create a GitHub issue from `/tmp/issue.md` per the `issue-workflow` skill (duplicate-check gate, sub-issue link), then delete the file | `issue-workflow` |

Commands are discovered as **files**: `~/.config/opencode/commands/` for global
use (symlink into this repo's `commands/`), `.opencode/commands/` per project;
the legacy singular `command/` also works. No command is defined inline in
`opencode.json` — an inline `commands.<name>.template` shadows nothing but
drifts from `commands/<name>.md` (see DECISIONS 2026-11-22). A command is
the **argument layer plus a pointer**: it resolves `$ARGUMENTS` and names the
skill, and restates no rule of the skill it dispatches — the restatement is
what drifted (`/issue` carried the pre-#176 reviewer-session sentence for
eleven days; see DECISIONS 2026-12-30, #182).

## Scripts

| Script | Purpose |
|--------|---------|
| `scripts/issue-triage-guard.sh` | Precondition guard for the daily issue triage: resolves `REPO` right after `cd`, first syncs the ticket status (`skills/issue-workflow/scripts/issue-status.py sync --repo "$REPO"`, forward only, even on a dirty clone; a failure names the exit code and the triage continues), then fetches the clone, skips the run with `Klon schmutzig — übersprungen` when porcelain or unpushed commits are non-empty — no agent session started — and dispatches `opencode run --agent issue-labeler --model deepseek/deepseek-flash#high` on a clean clone (`TRUNK`/`TRIAGE_AGENT`/`TRIAGE_MODEL` overridable) |
| `skills/issue-workflow/scripts/issue-status.py` | Single writer for GitHub's native issue status (stdlib only): `show [--state open|all]`, `set <N> <status>` (explicit transition, may go backwards; refuses closing names/`Draft`/unknowns/closed issues; reads every write back) and `sync [<N>] [--dry-run]` (forward-only catch-up repository-wide or for one issue; closed issue exits 2 with the `set` message, foreign statuses are skipped/counted, drops PRs, paginates 100/page; exit 3 on ignored writes); a non-object JSON body from `gh api` raises `expected an issue object from gh api` (one stderr line, exit 4). Rules and mapping live in `issue-workflow`, "Ticket Status (second axis)" |
| `skills/deepseek-search/scripts/opencode-deepseek-search` | MCP server (Python 3, stdlib only) providing the `deepseek_search` tool: DeepSeek Search API primary, SearXNG chain as fallback; routes SearXNG-only parameters (category/engines/pageno/safesearch) straight to the fallback |
| `skills/searxng/scripts/opencode-searxng` | MCP server (Python 3, stdlib only) providing the `searxng_search` tool with category/engine/time-range/safesearch filtering — still the tool on hosts that run SearXNG only (school) |
| `skills/session-context/scripts/opencode-session-context` | MCP server (Python 3, stdlib only) — telemetry plus exactly one action (`compact`) — registered as `sessions` (tools `status`/`list`/`find`/`compact`): context fill (`tokens`/`limit`/`percent`/`headroom`), last-step and cumulative tokens/cost per OpenCode session via the local v2 API (`~/.local/state/opencode/service.json`); the step search widens 5 → 50 → 200 messages past interrupted token-less steps, and model limits fall back from `/api/model` (available models only) to the models.dev cache `~/.cache/opencode/models.json` (override `OPENCODE_MODELS_FILE`); `compact` refuses a busy session, POSTs `{}` to `/api/session/{id}/compact` and returns `before`, `compaction`, `after` (an estimate) and `after_unavailable`; no thresholds or verdicts — the issue pipeline owns reuse policy (#185) |
| `skills/searxng/searxng-search.sh` | Canonical SearXNG search logic (also the fallback backend of `deepseek-search`): prioritized engine chain against the SearXNG instance chain (`brave` → `google` → `mwmbl,searchmysite` → token-gated `braveapi`), returns JSON on stdout |
| `skills/full-sync/scripts/full-sync.sh` | Multi-repo sync: fetch every remote, fast-forward/rebase clean checkouts onto their upstream, prune dead secondary remotes, `svn up`; never commits or pushes. `--host-steps` refreshes the host: apt update/upgrade, restart of the configured user services, reboot when pending — gated on a clean sync report |
| `skills/grading-shared/read-anrede.sh` | Anrede-Gate: liest `<subject>-T/<kohorte>/anrede.txt` und gibt `Du`/`Sie` aus; fehlt/leer/ungültig → Exit 1 mit deutscher Meldung. Einzige Autorität für die Anrede in `repograde`, `knowledge-assessment`, `knowledge-exam`, `projectgrade` |
| `skills/grading-shared/emit-grade-tsv.py` | Baut die Noten-TSV (`noten.tsv`) für den Google-Doc-Import aus den `*_points.json`-Sidecars und dem `wu … roster`; read-only per Default (Probelauf nach stdout), `--write` schreibt, ganzzahlig kaufmännisch gerundet, fehlende Abgaben = 0 |
| `skills/grading-shared/aggregate-emails.py` | Aggregiert die per-Schüler:in `*_email.json` zu `EMAIL.json` (repariert doppelt escapte Newlines, validiert die Ausgabe) |
| `skills/grading-shared/verify-knowledge-points.py` | WÜ-Checkbox-Gate: prüft je Frage identische Ankreuzfeld-Anzahl (Angabe = Lösung = Abgabe) und rechnet die Punkte gegen `*_points.json` nach; read-only, Exit 0/1, `--scoring`, `--quiet` |
| `skills/grading-shared/verify-practice-points.py` | Praxisabgabe-Gate (Punkte-Summenprobe): prüft Sidecars (`kind: homework`), `GRADINGS.md`-Spaltensumme und `Gesamt`, E-Mail-Satz `insgesamt X von Y Punkten`, `EMAIL.json`-Objektmenge und `noten.tsv` (inkl. Rundung) mit deutscher Komma-Notation; read-only, `--max`, `--quiet`, Exit 0/1 |
| `skills/full-sync/scripts/test-full-sync.sh` | Shell self-test for `full-sync.sh` against throwaway bare remotes/clones (23 checks; no real repository touched) |
| `scripts/archive/` | Retired scripts (`opencode-searxng` legacy requests server, `opencode-ollama-sync`) — kept unregistered for reference |

## Tests (`tests/`)

Hermetic, stdlib-only `unittest` suite for the repo's executable code. Run with
`python3 -m unittest discover -s tests -v` — no network, no live instance.
Skills whose logic is stateful also ship a standalone shell self-test next to
the script (precedent: `skills/full-sync/scripts/test-full-sync.sh`).

| File | Purpose |
|------|---------|
| `tests/searxng_mock.py` | In-process mock of the SearXNG JSON API plus a helper that points a temp copy of `searxng-search.sh` at it |
| `tests/deepseek_search_mock.py` | In-process mock of the DeepSeek Search API (`POST /v1/tools/search`), scriptable per request (status/body/queue) |
| `tests/test_deepseek_search_mcp.py` | Provider chain end to end: DeepSeek success, missing key, every fallback trigger (402/408/429/5xx/network/empty), fatal 4xx, SearXNG-only routing, operator/`time_range` mapping, query truncation, envelope keys |
| `tests/session_context_mock.py` | In-process mock of the local OpenCode v2 session API (`/api/session`, `/active`, `/message`, `/api/model`) |
| `tests/test_session_context_mcp.py` | `sessions` MCP protocol (`initialize`/`tools/list`/`tools/call`), context fill formula + percent/headroom, missing session/model handling, retired-model limit fallback from the models.dev cache (with `OPENCODE_MODELS_FILE` fixture, `/api/model` precedence), fill after an interrupted token-less step with trailing messages, list/find filters + exclude, active flag, service-file auth/normalization |
| `tests/test_skill_frontmatter.py` | Visibility guard: hidden skills carry `metadata.opencode/autoinvoke: false`, no inert `slash:` field, exactly one advertised search skill |
| `tests/test_emit_grade_tsv.py` | `emit-grade-tsv.py`: Roster-Reihenfolge, Spaltenlayout/Zeiträume (inkl. Jahreswechsel), Rundung, 0 für fehlende Abgaben, read-only Probelauf, Warnung + Anhängen bei Abgaben ohne Roster-Eintrag, Abbruch bei gemischten Arten und widersprüchlichen Maximalpunkten |
| `tests/test_verify_practice_points.py` | `verify-practice-points.py`: hermetische synthetische Lauf-Ordner (Temp-Verzeichnis) für grünen Lauf mit Nichtabgeber und Dezimalpunkten, Summen-/E-Mail-/`noten.tsv`-Abweichungen, Stale-`EMAIL.json` (B1), Punkt- statt Komma-Notation (B3), `--max`, `--quiet` und Read-only-Assertion |
| `tests/test_read_anrede.py` | `read-anrede.sh`: `Sie`/`Du` (auch klein, mit BOM/CRLF), Stopp bei fehlender/leerer/ungültiger Datei, Exit 2 bei falschem Aufruf |
| `tests/test_full_sync.py` | `full-sync.sh`: report keys, fetch/ff/rebase pull decisions, dead-remote pruning, credential redaction in report *and* log, exit codes, `max_depth`, svn status without committing, `--host-steps` gate |
| `tests/test_searxng_search.py` | `searxng-search.sh` behavior: chain tiers (`brave`/`google`/free), the `< 3` token gate + merge/dedupe, explicit-engine/category bypass, preserved params, instance chain, first-responsive-instance reuse |
| `tests/test_opencode_searxng.py` | MCP protocol (`initialize`/`tools/list`) and hermetic `tools/call` integration in a temp skill layout |
| `tests/test_skill_links.py` | Every `](./…)` link in a `skills/*/SKILL.md` resolves to an existing sibling file |
| `tests/test_commands.py` | Command layer guard: every `commands/*.md` has frontmatter `description` + non-empty body, and no checked-in `opencode.json` defines inline `commands.<name>.template` (drift source of #138); `commands/issue.md` pins its argument contract (a number or a description, never "must be a single issue number") |
| `tests/test_tmpdir_paths.py` | Guard: no `/tmp/opencode/` literal in `skills/**/*.md`, `docs/ai/PITFALLS.md` and `AGENTS.global.md`; non-empty file list |
| `tests/test_issue_pipeline.py` | Issue pipeline guards: every `agents/*.md` pins `mode` and `model`, the reviewer is from another model family than the flash agents, the skill's model table matches the agent files; `pipeline-state.py` escalates at the fifth contested verdict, leaves a loop only on `approved`, refuses phase jumps without their precondition and rejects invalid verdicts without counting them; every state subcommand takes the explicit `--repo`/`--issue` selector with a single-file fallback, per-role `session --role R --id SES` records/replaces IDs, `archive` moves only a `closing` state into `issue-pipeline/archive/`; per-user temp directory (mode 700, fallback when the name belongs to another user); reviewer reading discipline and fresh plan review after the sieve (#176); the command leaves the sessions to the skill, and the three documented `STATE`/`TARGET` lines of `SKILL.md` run verbatim in bash against a fake `$HOME` (#182) |
| `tests/test_issue_triage.py` | Daily triage guards: `agents/issue-labeler.md` is a flash subagent whose permission order keeps edit under `/tmp/opencode-*/**`, denies destructive `gh` commands after `gh *` allow, blocks non-PATCH `gh api`, allows the status script only as the anchored `sync` form under the real `issue-workflow` script path (`$HOME` and `~` only — no wildcard inside the path, so `..` cannot reach an agent-writable directory; a script under `/tmp/opencode-*`, an expanded absolute path, `set`, `show`, repository-wide `sync` and generic `python3` stay denied), allows git only read/sync (no `git *`, no push/commit) and allows exactly `issue-planner`/`issue-reviewer`; `skills/issue-triage/SKILL.md` pins both labels, the single-issue status step, the marker comment, the milestone-free/label-free selection, the dirty-clone baseline skip (`Klon schmutzig — übersprungen`, return path exempt), `MAX_NEW_ISSUES_PER_RUN = 5`, foreign-author/epic rules, the plan-review loop, the owner-only return path with sieve + plan review, the end-of-run integrity check and the guard-first shell-action automation payload; `scripts/issue-triage-guard.sh` syncs the ticket status and checks porcelain + rev-list strictly before the `opencode run` dispatch (executed hermetically against dirty and clean throwaway clones, including a failing sync: the triage still skips a dirty clone and dispatches a clean one) |
| `tests/test_issue_status.py` | `issue-status.py` guards against a fake `gh` on PATH: mapping precedence for all label sets, `set` exact argv/idempotence/backwards move/case-insensitive names/rejections without write/closed issue/ignored write exit 3, `sync` dry-run with zero PATCH calls, forward-only rules and foreign skips, single-issue `sync <N>` (exact GET argv and one PATCH, unchanged, foreign skip, closed exit 2, dry-run, ignored exit 3), PR drop, 100+3 pagination, continue after ignored write, non-object `null`/`[]` bodies on GET and PATCH exit 4 without traceback, `show` lines and `*` markers, exit codes 2/3/4 without tracebacks, and text pins for the skill pointers |

## Skills (`skills/`)

| Skill | Purpose | Invocation |
|-------|---------|------------|
| `code-review` | Review changes since a fixed point along standards and spec axes via parallel sub-agents | Direct ("review since X") |
| `codebase-audit` | One-shot whole-repo audit across four axes (security in depth, structure/layers, coupling/entanglement, architecture) via parallel sub-agents, ending in an epic with formally linked sub-issues | Natural language ("audit the codebase") |
| `domain-modeling` | Build and sharpen a project's domain model (CONTEXT.md, ADRs) | Direct invocation |
| `fork-policy` | Enforce clean-main branch policy on forked repositories | On-demand invocation |
| `grading-shared` | Shared protocols: Anrede-Gate (`anrede.txt`), grading work environment (`~/gits`), email formulas, DB lookup, homework discovery, bulk concurrency, German/UTF-8 rules, email body format, praise guidelines, Noten-TSV, reporting, both verification gates (WÜ checkbox gate `verify-knowledge-points.py`, Praxisabgabe sum gate `verify-practice-points.py`) | Referenced by `repograde`, `knowledge-assessment`, `projectgrade` |
| `grill-me` | Relentless interview to sharpen a plan or design | Natural language ("grill me") |
| `grill-with-docs` | Grilling plus ADR/glossary docs created along the way | Natural language ("grill") |
| `grilling` | Relentless interview to stress-test a plan, decision, or idea | Natural language ("grill") |
| `homework` | Generate per-lesson `Hausübung.md` files from Git history | Direct invocation from class folder |
| `issue-workflow` | Continuous issue awareness (always work under an issue), proactive issue-linked commit/push (green commits only), completion/auto-close criteria; `start`/`commit`/`finish` remain as manual override modes. Mandatory **Duplicate-Check gate** before every issue creation (repo-local issue + PR search, decision matrix, `Duplicate check (YYYY-MM-DD): …` trace line). Owns the **ticket status** second axis ("Ticket Status (second axis)"): label → status mapping, one writer `issue-status.py` (`set` explicit transitions, `sync [<N>]` forward-only catch-up repository-wide or single-issue, `show`); a verdict ticket taken back into work removes the verdict label before `In progress`. Treats the knowledge-persistence commit as part of the flow (no empty commit after it) and runs it **pre-close** as the issue's last commit before the close (`STATE.md` records "closing", then the close follows immediately) | Continuous + natural language override triggers (no slash command) |
| `knowledge-assessment` | Assess student knowledge-check (checkbox, `verify-knowledge-points.py`) and Praxisabgabe (folder submissions, `verify-practice-points.py --max`, e.g. Net.FX exports) submissions, produce grading reports, points sidecars, email payloads and the Noten-TSV; commits the run folder in the private `-T` repo | `/knowledge-assess` |
| `knowledge-exam` | Generate German knowledge-check exams and solution files | `/knowledge-exam` |
| `knowledge-persistence` | Persist session context into structured docs/ai/ knowledge files; **always ends with its own commit + push** of the knowledge files (issue-referenced; `svn ci` in SVN), never closes issues | `/knowledge-persist` or natural language triggers ("persist knowledge") |
| `orchestration` | Scope-gated coordination for large work: decompose into sub-issues, delegate implementation to sub-agents, verify behind a hard test gate; sets the parent issue to `In progress` when the first implementation wave starts and each sub-issue at the start of its wave (`python3 $HOME/.config/opencode/skills/issue-workflow/scripts/issue-status.py set <N> "In progress" --repo <owner>/<repo>`) | Natural language ("large", multi-session work) |
| `issue-pipeline` | One GitHub issue end to end: flash planner (interactive planning, plan as issue comment, supersession sweep over open tickets), independent reviewer loop on the plan, flash worker, reviewer loop on the code, close — phase 5 also closes the user-approved superseded tickets with referencing comments. The loop cap of five rounds, the phase order, the explicit `--repo`/`--issue` state selector, the per-role `sessions` map and `archive` live in `scripts/pipeline-state.py`, not in the model's memory — `init` only names the triage check on `NEW planning`, the script never looks at the ticket (stdlib-only, hermetic); session reuse limits (30 % / 15 % with round-boundary rotation guard; since #176 plan review always starts a fresh reviewer session, the Frage-Sieb session is not carried over) live in the skill and consult the `sessions` MCP; the reviewer keeps its context small via reading discipline (targeted `rg`/`sed` excerpts, capped outputs, bundled shell checks) and delta-only follow-up briefs | `/issue <N>`, `/issue <description>` (the command resolves the description to one open issue and asks when several match) or natural language ("issue pipeline", "run the pipeline for issue N") |
| `issue-triage` | Daily, unattended triage run for a GitHub repo: reuses phase 1 (planner, Frage-Sieb, autonomous plan-review loop before `ready to ride on`), posts exactly one marker plan comment (`<!-- issue-triage-plan -->`), sets `ready to ride on` or `open questions` and catches the ticket status up (`issue-status.py sync <N>`; the mapping has its one home in `issue-workflow` — "Ticket Status"); selection is milestone-free and label-free tickets only (the owner-comment return path is exempt), cap `MAX_NEW_ISSUES_PER_RUN = 5` oldest first, foreign-author and epic tickets always `open questions`, dirty-clone baseline skip, end-of-run integrity check of the target clone; never implements, commits or closes. Automation setup is host-local (not in Git), guard-first shell action | Daily OpenCode automation (04:00 Europe/Vienna) or natural language ("issue triage", "täglicher Triage-Lauf", "Issues labeln") |
| `projectgrade` | Grade student project repositories holistically based on Git commits, GitHub Issues, Pull Requests, and further measurable contributions | Direct skill invocation |
| `repograde` | Grade student repositories (full or date-filtered) in single-repo or bulk mode with plan presentation; writes outputs (incl. `noten.tsv`) into `<subject>-T/<kohorte>/<datum>_<slug>/` and commits that run folder there | Direct skill invocation |
| `deepseek-search` | Web search via the DeepSeek Search API with the SearXNG engine chain as fallback; without a key the chain is SearXNG only. Owns the `deepseek_search` MCP server | MCP tool (the only advertised search skill) |
| `searxng` | Backend manual of the SearXNG chain (instance/credential contract, engine tiers, envelope diagnostics); owns `searxng-search.sh` and the `searxng_search` MCP server for SearXNG-only hosts | Hidden (`metadata.opencode/autoinvoke: false`), loadable via `@searxng`; its MCP tool stays registered where hosts run SearXNG only |
| `session-context` | OpenCode session telemetry MCP server `sessions` plus exactly one action: the three telemetry tools `status`/`list`/`find` (context fill, last-step/cumulative tokens and cost, active state) report data only, and `compact` compacts an idle session and estimates the fill afterwards; no thresholds, no verdicts — reuse policy is the issue pipeline's | Hidden (`metadata.opencode/autoinvoke: false`); the `sessions` MCP tools are called directly; used by `issue-pipeline` |
| `sync-upstream-skills` | Re-transplant owned skills from the mattpocock upstream after a git pull; checks duplicate names and dangling references | Natural language ("sync skills") |
| `teach` | Teach the user a new skill or concept | Direct invocation |
| `lehrplan` | Austrian HTL teaching repos: Gegenstand identification incl. conformity check, RIS sync with Novellen-Check (NOR-Kopf method), year-wise curriculum extraction into `lehrplan/` | Natural language ("Unterricht", "RIS sync", "Lehrplan extrahieren") |
| `lernplattform` | Web presence of a teaching repo: lesson manifest (`assets/lessons.js`), collapsible nav/TOC panels (`assets/nav.js`), landing page (`#lesson-index`), Pages deploy; rollout recipe and per-repo settings. Reference implementation is GRG-PMM; the skill carries no copy of `nav.js`/CSS | Natural language ("Lernplattform aufsetzen", "Docs-Seitenleisten ausrollen") |

Long reference material lives in sibling files next to a skill's `SKILL.md`, linked by a relative link (`./X.md`) and loaded only on demand: `codebase-audit/{AXES,TOOLS}.md`, `grading-shared/EMAIL-EXAMPLES.md`, `knowledge-persistence/FILE-TEMPLATES.md`, `lehrplan/{KLASSEN-ZUORDNUNG,SPENGERGASSE-KLASSEN,RIS-PRAXIS,ERLAEUTERUNGS-QUALITAET}.md`, `repograde/REPORT-FORMAT.md`, `projectgrade/REPORT-FORMAT.md`. The links are guarded by `tests/test_skill_links.py`.

## Knowledge Files (`docs/ai/`)

| File | Purpose | Update mode |
|------|---------|------------|
| HANDOFF.md | Open tasks for next session | Overwrite |
| DECISIONS.md | Active decisions still in force | Append; prune superseded → HISTORY.md |
| ARCHITECTURE.md | Living structural map of the current system | Overwrite |
| CONVENTIONS.md | Ongoing coding rules, patterns, and style agreements | Append |
| PITFALLS.md | Hard-won failure knowledge and non-obvious constraints | Append |
| DOMAIN.md | Business/teaching-domain rules | Append |
| STATE.md | Current project status snapshot | Overwrite |
| HISTORY.md | Chronological archive of superseded decisions and pruned entries | Append-only |

## Data Flows

- `commands/*.md` → `skills/<name>/SKILL.md`: Commands pass user arguments and constraints into skills for execution.
- `grading-shared` → `repograde`/`knowledge-assessment`/`projectgrade`: Shared protocols injected via skill reference at runtime.
- `skills/*` → `docs/ai/*`: Knowledge-persistence skill writes session context into knowledge files, then commits + pushes them (issue-referenced) — the run is only complete once they are on the trunk.
- `docs/ai/*` → agent bootstrap: AGENTS.md instructs agents to read knowledge files before starting any task.
- `repograde` bulk mode: fan-out to concurrent subagents → per-repo artifact files (`*_grading.md`, `*_email.json`, `*_points.json`) → fan-in aggregation into shared `EMAIL.json` and, via `emit-grade-tsv.py` plus the `wu … roster`, into `noten.tsv`.
- Grading-Workflow nach außen: Arbeitsverzeichnis `~/gits/<kohorte>-<fach>/` (kein Git-Repo, enthält `_class` und Namens-Symlinks) → Ausgaben in `<subject>-T/<kohorte>/<YYYY-MM-DD>_<slug>/` → Commit im `-T`-Repo.
- `skills/deepseek-search/scripts/opencode-deepseek-search` (MCP) → OpenCode: exposes the `deepseek_search` tool. It calls the DeepSeek Search API (`POST <DEEPSEEK_SEARCH_API_BASE or https://api.deepseek.com>/v1/tools/search`) and, when no key is configured or the call fails (402/408/429/5xx/network/empty), shells out to `skills/searxng/searxng-search.sh`. The envelope reports `provider`, `fallback_used`/`fallback_reason`, `providers_tried`/`providers_unavailable`; on the SearXNG path the engine-level flag is `engine_fallback_used`.
- `skills/searxng/scripts/opencode-searxng` (MCP) → OpenCode: exposes the `searxng_search` tool to all agents via JSON-RPC; the server shells out to `skills/searxng/searxng-search.sh` per call, which queries the instances configured in the **host overlay** (`SEARXNG_PRIMARY`/`SEARXNG_FALLBACK` in `mcp.searxng.environment`) — the skill itself ships no endpoints (#112).
- `skills/searxng/searxng-search.sh` prioritized chain: for general searches it stops at the first tier that returns results — `bing`, then `yahoo`, then the free `mwmbl,searchmysite`, and finally `engines=braveapi` **only** when `bing` and `yahoo` both failed and the free tier yielded fewer than 3 hits. `bing` is the **only** engine that serves normal results; `yahoo`, the free tier and `braveapi` are **fallback-only**. `braveapi` results are merged ahead of the free results (URL-deduplicated); the answer carries `engine_used`/`fallback_used`/`tried`/`unresponsive_engines`. An explicit `engines=` argument bypasses the chain; the profile `SEARXNG_CHAIN=strict` skips the free tier. (`brave`/`google` were the chain until 2026-10-08; both went upstream-broken: `google`'s engine calls the retired `/wml/search` endpoint → 403, searxng#5867; `brave` → 429.)
- SearXNG access control: the public vhost requires **HTTP Basic Auth** (shared secret in `/etc/nginx/searxng.htpasswd`) for both UI and API, and nginx applies `limit_req`/`limit_conn`. The container port `8888` is published only on `127.0.0.1`, so the instance is reachable solely through nginx. `/robots.txt` is served **without** auth (`location = /robots.txt`, `Disallow: /`) and every response carries `X-Robots-Tag: noindex, nofollow, noarchive` (the backend's own `X-Robots-Tag` is hidden with `proxy_hide_header`). The vhost logs to dedicated files (`/var/log/nginx/searxng.access.log`, custom `searxng` format incl. `rt=`, and `searxng.error.log`) rather than the shared `access.log`. Clients authenticate by reading `~/.config/opencode/searxng.cred` (or `$SEARXNG_AUTH`) in `searxng-search.sh`. Intended clients: claw, think, dell.
- Search deployment on **think** (2026-10-25): the host registers `mcp.deepseek.environment` with `DEEPSEEK_SEARCH_API_KEY_FILE` (key file mode `600`) and no `mcp.searxng` block any more; the tool is `deepseek_search`. The repo `opencode.json` deliberately carries **no** `mcp` block — MCP registration is host-local, so a project-level config cannot shadow the host overlay; the template is `skills/deepseek-search/env.sample`. Historic reference (#74, superseded 2026-10-25): the `mcp.searxng` overlay used `SEARXNG_PRIMARY=http://10.8.0.16` (Gregor school instance — VPN `tun0`, port 80, no auth) with `SEARXNG_CHAIN=strict` (profile name `gregor` until 2026-10-08, when the chain became `bing` → `yahoo` → `braveapi`), plus `SEARXNG_FALLBACK=https://searx.graf.priv.at` (until 2026-10-25 `searxng.claw.graf.priv.at`) authenticated via `SEARXNG_FALLBACK_CRED_FILE` (`~/.config/opencode/searxng.cred`). Purpose/rollout: Gregor is the school's **agentic** search instance — think live, dell replication next, then student agents (see DECISIONS.md 2026-09-17); no browser-UI role for student use.

## Host Services: OpenCode Server & Telegram Bot

Every host runs OpenCode V2 as a **user** systemd unit (templates:
`dotfiles/systemd/user/`, install notes next to them):

- `opencode.service` → `opencode service restart` with `Type=oneshot` +
  `RemainAfterExit=yes` (since OpenCode 2.2.0 `serve --service` forks and exits,
  so a `Type=simple` unit dies with its cgroup — PITFALLS, #116), `ExecStartPre`
  auto-upgrade, `ExecStop` → `opencode service stop`, `UMask=0077`. `restart`
  rather than `start` since #153 (2026-12-12): against a running daemon
  `service start` is a no-op and the config (`service.json`, `opencode.json`,
  MCP env) is re-read only by `restart`; on a stopped service `restart`
  degrades to a start, so the boot path stays safe. The installed unit is kept
  in step by the repo's post-pull hook (`hooks/post-merge`,
  `core.hooksPath hooks`) — copy + `daemon-reload` only, never a restart. The server binds **`127.0.0.1` only** and
  is password-protected (HTTP Basic Auth, user `opencode`, password in
  `~/.config/opencode/service.json`; `opencode service get password`). Port:
  host-pinned via `opencode service set port` or the V2 default `49374`.
- `oc-tg-bot-<host>.service` → one Telegram bot per host
  (`npx @grinev/opencode-telegram-bot@latest`), app home
  `OPENCODE_TELEGRAM_HOME=~/.config/oc-tg-bot-<host>` (`.env` mode 600,
  `settings.json`, `logs/`), `Restart=always`. Access is gated by
  `TELEGRAM_ALLOWED_USER_ID`; voice prompts are transcribed via Groq
  (`STT_MODEL=whisper-large-v3`, quality-first — see DECISIONS.md 2026-10-17).

`sudo loginctl enable-linger "$USER"` is **mandatory** on every host, otherwise
the units never start after a reboot or without an open login. The shared shell
layer (`dotfiles/bash_functions.sh`) addresses exactly these unit names
(`oc-restart`, `su-*`), and the `full-sync` host steps restart
`opencode.service` plus the `oc-tg-bot-*` units (both upgrade themselves on
restart: `opencode upgrade` in `ExecStartPre`, `npx …@latest` for the bot).

| Host | Server | Bot | Notes |
|------|--------|-----|-------|
| gregor | `127.0.0.1:4096` (pinned) | `oc-tg-bot-gregor` | reference setup |
| kik | `127.0.0.1:49374` (V2 default) | `oc-tg-bot-kik` (`@schurlix_kik_bot`) | installed 2026-10-17 (#111) |
| dell | V2 default | `oc-tg-bot-dell` (`@schurlixclaw_bot`) | verified 2026-11-11: unit `Type=oneshot` active, `Linger=yes`, `STT_MODEL=whisper-large-v3`, `mcp.deepseek` overlay (#116) |

Two **OpenCode automations** run host-locally on think (OpenCode runtime state
in `~/.local/share/opencode/opencode.db`, **not in Git**): `issue-janitor`
weekly (`0 9 * * 1`, Europe/Vienna) for `polished-recognition` and
`issue-labeler` daily (`0 4 * * *`, Europe/Vienna) for
`polished-recognition` (#336; activated only for that tracker repo). The
triage entry is a **shell action** running `scripts/issue-triage-guard.sh`
(#180): since #184 the guard first syncs the ticket status
(`issue-status.py sync --repo "$REPO"`, forward only, even on a dirty clone),
then checks the clone (fetch, porcelain, rev-list) and skips with no agent
session on a dirty clone; on a clean clone it dispatches
`opencode run --agent issue-labeler --model deepseek/deepseek-flash#high`.

## SearXNG Egress

Outgoing search-engine traffic from the self-hosted SearXNG instance (claw)
does not leave via claw's datacenter IP. It is routed through the school
network:

```
SearXNG (claw) ──VPN (tun0)──> tinyproxy on gregor (10.8.0.16:1080) ──> internet
                                                                        (egress: 192.189.51.211)
```

- Egress IP `192.189.51.211` is the HTL Spengergasse school network.
- Configured globally in the instance's `settings.yml` under
  `outgoing.proxies` (`all://` → `http://10.8.0.16:1080`); every engine goes
  through it.
- **Reason:** claw's datacenter IP (`85.215.162.182`) is bot-blocked or served
  garbage by most engines; the school IP is treated like normal user traffic.
  `google` — the secondary scraper engine in the chain — only works via this egress.
- tinyproxy listens only on the VPN interface (`Listen 10.8.0.16`,
  `Allow 10.8.0.0/24`) with a systemd `Restart=always` drop-in.
- **Failure mode:** if tinyproxy/VPN is down, all engines return 0 results;
  recovery is automatic via systemd restart.
- Egress check: `curl --proxy http://10.8.0.16:1080 https://api.ipify.org`
  must return `192.189.51.211`.
- `braveapi` (Brave Search API, prepaid plan) is retained as the only
  non-scraper general engine — an independent-index, token-gated fallback
  immune to the HTML bot-blocking the scraper engines hit. It pauses when its
  monthly free credit is exhausted and revives automatically.

This is backend deployment knowledge. The portable `searxng` skill only notes
the 0-results failure mode; operational pitfalls live in `PITFALLS.md`.
