---
type: Conventions
title: Conventions
description: Coding patterns, naming rules and style agreements.
tags: [helpers, conventions]
generated: { by: opencode/knowledge-persistence, at: 2026-12-30T21:28:38Z }
status: stable
---
# Conventions

Coding patterns, naming rules, and style agreements for this project.
Follow these without question. Do not deviate unless explicitly told.

## File Layout

- Keep slash commands short; use them as entrypoints, not long procedures.
- Move reusable multi-step workflows into `skills/<name>/SKILL.md`.
- Prefer thin commands that pass arguments and constraints into a skill.
- Every `skills/<name>/SKILL.md` must start with OpenCode YAML frontmatter.
- Keep skill `name` values lowercase, hyphenated, and identical to the skill directory name.
- Issue workflow is a continuous state (issue awareness, proactive commit/push); natural language ("issue start", "issue commit", "issue finish") acts as a manual override. The agent parses user intent and invokes the `issue-workflow` skill directly.
- Use class-folder content generation commands as thin wrappers around dedicated standalone skills.
- Lesson directories inside class folders live directly as `<YYYY-MM-DD>__<topic>/` with `lesson.html` + `README.md` (e.g., `2026-09-25__r-kennzahlen-und-verteilungen`); create-lesson never uses a separate `lessons/` folder (existing such folders are legacy).
- Homework is generated as per-lesson `Hausübung.md` (singular) files inside lesson directories, not as cumulative `Hausübungen.md`.
- MCP servers live inside the skill that owns them (`skills/<name>/scripts/`); `opencode.json` references the server by absolute path — no `~/bin` indirection.
- Shared skills and scripts ship **no credentials** and no host-local endpoints — instance selection, endpoints and auth come exclusively from host-local overlays (e.g. `mcp.deepseek.environment` in each host's `opencode.json`; see `skills/searxng/env.sample` and `skills/deepseek-search/env.sample`). Never hardcode a domain of a *host-run* service. A **vendor API base URL** may ship as a documented default (the provider's own public endpoint, e.g. `https://api.deepseek.com`), because it is not host-specific and is overridable via env for tests/proxies.
- Skills that should not compete for the model's attention carry `metadata.opencode/autoinvoke: false` (hidden from `available_skills`, still loadable by ID / `@skill-id`). `slash: true` is **not** an opencode field and has no effect — never use it. Guard: `tests/test_skill_frontmatter.py`.

## Classroom Material (create-lesson)

- The skill prepares a lesson for a **KM / part of a KM** (the planned units in `unterricht/`). The requirement is the **KM**; `Unterlagen/` and older lessons are *lived practice* — critically checked for coverage, borrow/copy allowed, but **not an upper bound**; gaps are filled by the skill.
- Workspace is **`unterricht/`**: prepared lessons live in `unterricht/prepared-lessons/NN-slug.html` (plus a Tages-README template `NN-slug.md`). Class folders are **never** written directly — the teacher copies `lesson.html` + `README.md` into `<klasse>/YYYY-MM-DD__thema/` by hand.
- The skill **never asks** (single exception: a missing order format `KM/part-KM + Ziel-UE + Thema`).
- Every lesson carries a full **double period (~90 min)** and covers the KM **completely** (e.g. CSS inclusion: `style` attribute, `<style>` block, linked stylesheet — all three).
- Lesson HTML always includes a shared light/dark toggle asset under `assets/` (CSS variables + toggle JS): default follows `prefers-color-scheme`, the choice persists via `localStorage`, print stays light, no CDN. Reuse the asset, never inline a per-lesson copy.
- **Beamer suitability:** code boxes are light (light background, dark text), high-contrast and large enough for a projector; no black/dark code boxes. When a central repo asset defines the boxes, fix it at the central location, not per lesson.
- The Tages-README (`<klasse>/YYYY-MM-DD__thema/README.md`, copied from the `NN-slug.md` template) leads with content (lesson link, summary list) and **always** carries the Aufgabe as its **first own `## Aufgabe` H2 section** (mandatory, with submission convention) — never as a list item; it ends with a `## Housekeeping` block carrying exactly Lehrplan · KM-Bezug · Runtime — never in the HTML header.
- Student-facing lesson wording is always **Aufgabe**, never "Hausübung"; the Aufgabe **is** the Mitarbeit. On-disk master files may keep repo-convention names (`hausaufgabe.md`/`Hausübung.md`), and the `homework` skill's per-lesson `Hausübung.md` artifact name is unaffected.
- Quizzes carry **1–5 questions** per lesson, sized to the material; the correct positions rotate across the actual question count, each question exactly one correct. Quiz markup is `<div class="quiz" data-loesung="N">` (central `assets/quiz.js`), and every question must be covered by the lesson text (no next-unit material, no merely name-dropped terms). Lessons tables record the sequence (e.g. `B·A·C·D·B`).

## Grading Workflow

- **`repograde` must output a percentage (0-100%) alongside the score.** This applies only to `repograde`; `projectgrade` (holistic, no numeric scores or percentages) and `knowledge-assessment` (points only, no percentage scores) are explicitly exempt.
- `repograde` is the canonical repository-grading skill; it handles both full-history and date-filtered grading. There is no separate command — invoke the skill directly.
- `repograde` repository grading reports must use one exact top-level section order: `Rahmen`, `Commit-Überblick`, `Pünktlichkeit der Abgaben`, `Hausübungs-Abdeckung`, `Codequalität`, `Konkrete technische Beobachtungen`, `Stärken`, `Verbesserungspotenzial`, `Endbewertung`.
- `repograde` subagents must not improvise free-form grading bodies; they must keep the required section order, include the required metrics, and stay within the requested section scope.
- `repograde` homework grading emails must follow one fixed paragraph order: greeting, automatic assessment disclaimer, grading period opening, commit summary, homework overview, per-homework evaluation, coverage/timeliness summary, recommendations, final score, closing.
- `projectgrade` is the project-grading skill; it runs from inside the project Git repo. There is no separate command — invoke the skill directly.
- Grading operates from the current working directory. `repograde` and `projectgrade` require a Git context (`projectgrade` MUST run from inside a Git repo); `knowledge-assessment` runs in the private `<subject>-T` repository and commits and pushes its grading outputs there (see `knowledge-assessment/SKILL.md` Git protocol) — never in a public repository.
- `Hausübungen.md` (legacy, cumulative) or per-lesson `Hausübung.md` files in `<date>_<topic>` directories provide homework assignments for grading; at least one must exist in the CWD.
- Student repositories must already exist locally; never clone them as part of grading.
- Before grading, use `git pull` to verify latest version and `git status` to check for uncommitted changes; if uncommitted changes exist, stop immediately.
- Single-repo and bulk repository grading must both use `grading-shared` for address style, email formulas, database lookup, email JSON structure, and second-person address rules.
- All grading content must use second-person address (Sie or Du based on class); never use third-person to refer to the student.
- In `repograde`, derive output filenames from the repository basename; single-repo and bulk per-repo outputs are `<basename>_grading.md` and `<basename>_email.json`.
- `repograde` must never write `INDIVIDUAL.md` or `CLASS.md` (except date-filtered bulk mode which writes `CLASS.md`).
- `repograde` bulk mode must write `GRADINGS.md` (class-wide overview table).
- `repograde` date-filtered bulk mode must write `GRADINGS.md` and `CLASS.md`.
- `knowledge-assessment` must write per-student `<name>_grading.md` files instead of `INDIVIDUAL.md`.
- `knowledge-assessment` must always write `GRADINGS.md` and `CLASS.md` (both mandatory).
- Shared `EMAIL.json` is created only by the bulk-mode master workflow after all per-repo outputs are finished.
- In bulk repository grading, use dynamic concurrency with default 5 concurrent runs and an approximately 3-second delay before starting the next run.
- `grading-shared` contains shared protocols for: repository analysis, homework discovery, bulk grading concurrency, email/database rules, German/UTF-8 constraints, email body format, praise guidelines, and reporting. Grading skills reference these instead of duplicating.
- All `repograde` reports written in German with 0-100 score (Final Grade / Endbewertung); `projectgrade` is holistic and has no 0-100 score.
- EMAIL.json contains full grading reports as email body (long emails expected)
- Email bodies MUST be plain ASCII text. Only code blocks with backtick fences are allowed as Markdown. No headers, bold, tables, or lists in email bodies.
- Formal/informal address and email formulas: see `grading-shared` skill for centralized configuration
- `vacuum.db` must exist at start of `knowledge-assessment` (Knowledge-Check mode); if missing, stop immediately (do not create or copy). **Praxisabgabe exception only:** look up `vacuum.db` in the run folder, else in an earlier run folder of the same cohort (read-only, never copy), then the LDAP fallback, then STOP (see `grading-shared` Praxisabgabe-Modus). WÜ keeps the CWD requirement unchanged.
- If any student email address is missing from the database, run the LDAP fallback first (`grading-shared`); only addresses still unresolved then stop immediately and present all unresolved names to the user; do not generate `EMAIL.json` until all emails are resolved; never generate a `null` or empty `mailto`.
- Grading must use pure AI evaluation; scripting or automating the evaluation step is forbidden. Use sub-agents for large volumes of student submissions.

## Single Source of Truth

- Shared facts have exactly one home; every other document references it by name instead of restating it.
- Commands: a `commands/<name>.md` file is the **argument layer plus a pointer** — it resolves `$ARGUMENTS` and names the skill; it restates no rule of the skill it dispatches (sessions, rounds, briefs). The restatement is what drifted: `/issue` carried the pre-#176 reviewer-session split for eleven days (#182). Guards: `tests/test_commands.py` (`IssueCommandTest`) and `ReviewerHygieneTest.test_command_leaves_the_sessions_to_the_skill`.
- Grading: the German/UTF-8 output rule, the address-style class table, email/database rules, and the missing-email protocol live only in `grading-shared`. Per-question point totals live only in `knowledge-exam`.
- Search: the parameter schema lives in the `deepseek-search` skill's tool table; do not add a second table for the same schema. Search skills are split by role: `deepseek-search` is the advertised entry point (provider chain), `searxng` is the hidden backend manual (engine chain, instance contract).
- Skill reference material (examples, format templates, domain detail) lives in sibling files linked by a relative link (`./X.md`); every such link must resolve. Guard: `tests/test_skill_links.py`.
- GitHub ticket status: the native issue status is a second axis next to the labels; the mapping and the one writer (`skills/issue-workflow/scripts/issue-status.py`) live only in `issue-workflow`, section "Ticket Status (second axis)". `issue-pipeline`, `issue-triage`, `orchestration` and the labeler point there instead of copying the table. Guard: `tests/test_issue_status.py` pins the mapping, the forward-only `sync` and the skill pointers.
- Lernplattform pattern: the web presence of a teaching repo (lesson manifest `assets/lessons.js`, docs sidebars `assets/nav.js`, landing page `#lesson-index`, Pages deploy) and its rollout recipe live in the `lernplattform` skill. Reference implementation is GRG-PMM; `assets/nav.js` is taken over byte-identically from `(function () {` on, pattern changes start in GRG-PMM, and the skill holds no second copy of `nav.js` or CSS. `create-lesson` lists lessons in the repo's existing convention and does not migrate a repo without manifest.

## Search Strategy

- **One entry point:** use the `deepseek_search` tool. It routes to SearXNG by itself (SearXNG-only hosts and SearXNG-only parameters); do not reach for `searxng_search` unless this session has no `deepseek_search`.
- **Search-tool precedence (`AGENTS.global.md`, #145):** the house tools (`deepseek_search` → `searxng_search`) rank ahead of the built-in `websearch` tool, which serves only a session that has neither. The order lives in the global policy's section "Web Search" because a rule in this file is read only while working in this repo; guard: `tests/test_search_precedence.py`.
- **Freshness First:** For rapidly evolving topics (e.g., new AI models, recent software releases), always pass `time_range` (e.g., `month` or `week`). On DeepSeek this becomes `after:<date>`, which filters on **publication date** — undated pages drop out; if the expected sources are undated, use explicit `after`/`before` or drop the filter and read the result dates.
- **Exact Matching:** Use double quotes for specific version numbers or model names (e.g., `"Gemma 4"`, `"RTX 2070 Super"`) to avoid generic results.
- **Noise Reduction:** Filter irrelevant documentation sites with `site:` (restrict) or `-site:` (exclude) operators — e.g. `-site:developer.mozilla.org` when legacy web standards flood the results.
- **Page content:** `need_content: true` returns page text in the same (single, billed) DeepSeek request instead of a second fetch round-trip.
- **Category Focus (SearXNG path only):** `category: it` / `science` leverage specialised engines; any SearXNG-only parameter routes the call there.

## Development & Git Workflow

- **Repository Freshness (`AGENTS.global.md`, #144):** A repository that is not on the state of its GitHub remote is brought up to date before any work in it, whenever a session starts or returns to it: `git fetch`, then `git pull --ff-only` — only without uncommitted changes and without unpushed commits. With local changes the repository stays untouched (no pull, stash or reset) and the state is reported. Multi-remote repositories follow `fork-policy`; the fleet-wide routine is `full-sync`.
- **Whole-repo audits** run through the `codebase-audit` skill: four axes (security in depth, structure/layers, coupling/entanglement, architecture/deep modules), deterministic tools first, interactive steering via `grilling`, then one epic with formally linked sub-issues.
- **Trunk-Based Development (CRITICAL):** Do not create feature branches or pull requests in this repository. All changes must be committed and pushed directly to the `main` branch.
- **Commit Messages with Issues:** When working on a specific issue, always include the issue number in the commit message (e.g., `feat: ... (#123)`).
- **Repo Hooks:** Git hooks of this repository live under `hooks/` and are activated per clone with `git config core.hooksPath hooks` (relative, git resolves it at the work-tree root); `.git/hooks` is then ignored entirely, so a new hook belongs in `hooks/`, never there. Hooks must never start, stop or restart a service directly — a restart tears down the invoking agent session and makes every background `git pull` dangerous; syncing files plus `systemctl --user daemon-reload` is allowed (see `hooks/sync-units.sh`, #153). The one exception is the shared scheduler `hooks/schedule-restart.sh`, wired into `hooks/pre-push` and `hooks/post-merge` (#165, #168): it schedules a detached, delayed `opencode service restart` via `systemd-run --user` (own cgroup, 1h out since #169 — nothing active gets interrupted) and only on clones that opt in with a `.git/opencode` symlink pointing at the opencode binary (`ln -s "$HOME/.opencode/bin/opencode" .git/opencode`); this opt-in — like `core.hooksPath` in `.git/config` — is clone-local, versioned nowhere (not in git, not in SVN), and must be recreated by hand after re-cloning. Without the symlink the hooks are inert, and they always exit 0 — a push or pull is never failed (`OC_NO_SERVICE_RESTART=1` disables it; full-sync sets it and restarts in its own host steps).
- **Continuous Issue Awareness:** At any point in a session the agent knows which issue it works under; unambiguous new topics get an issue without user interaction, ambiguous assignments are clarified first.
- **Proactive Commit and Push:** After each completed, self-contained unit of work, commit (with issue reference) and push immediately — but only when tests/lint for the affected area pass ("green commits only"). Never push a broken state.
- **Self-Tests:** Skills whose logic is stateful or destructive ship a standalone shell self-test next to the script (`skills/full-sync/scripts/test-full-sync.sh`, 23 checks) that runs in a temp dir and never touches a real repository; hermetic `unittest` coverage lives in `tests/`.
- **Issue Completion:** Closing an issue autonomously requires full goal coverage, green verification, and no open sub-issues; otherwise ask the user first.
- **Knowledge persistence always ends with its own commit + push** (`svn ci` in SVN), carrying the active issue reference. Persisting to disk without committing/pushing is incomplete. It runs **pre-close** as the issue's **last commit before the close** (after the final code commit); `STATE.md` records the issue as **"closing"**, and the close follows immediately after the push; never leave `docs/ai/` changes uncommitted/unpushed, and never close/reopen issues from the persistence step.
- The global policy lives in `AGENTS.global.md` (repo root, linked as `~/.config/opencode/AGENTS.md`); read-only/grading skills and student repos are excluded from it.

## Naming

## API Integration

## Logging

## Build & Deploy

- Infra/config changes on claw (e.g. `/etc/nginx`) are mirrored 1:1 into the SVN `EDV/Deployed/claw.graf.priv.at/` snapshot (`svn+ssh://www@murl/home/www/svnrepos/georg`) and committed in the same session. Git tracks the portable skills; SVN tracks the deployed host config.
- Verify an nginx reload by a worker-PID change rather than the command's exit code; a graceful reload drains old workers first and they may briefly still serve the previous config.
