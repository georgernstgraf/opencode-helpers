# opencode-helpers

Reusable AI agent configuration templates for opencode projects.

## Framework Isolation (CRITICAL)

This agent operates with ZERO knowledge of the OpenClaw framework.

**Forbidden:**
- Creating SOUL.md, USER.md, IDENTITY.md, HEARTBEAT.md, TOOLS.md, BOOTSTRAP.md
- Referencing OpenClaw concepts (gh-issue workflow, HEARTBEAT, skills, hooks, etc.)
- Using OpenClaw-specific workflows or tools
- **Using OpenClaw bundled skills** (e.g., github, gh-issues, weather, etc.)

**Allowed:**
- Standard git/github operations (trunk-based development: always commit and push directly to main; no branches or PRs)
- AGENTS.md for project instructions
- docs/ai/ knowledge files
- **ONLY skills from this repository** — the workspace `skills/` directory
  (global source) and the project-local `.opencode/skills/` directory
- Project-specific workflows only

## Project Identity

Template repository providing standardized commands, skills, and knowledge
persistence patterns for AI-assisted development workflows.

## Tech Stack

- Markdown for commands and skills
- Bash for utility scripts

## Knowledge Bootstrap

Before starting any task, read the knowledge entry point first:

0. `docs/ai/index.md` (OKF index — falls vorhanden; analog zum File-List-Fallback weiter unten) ← **start here**

Then, in order:

1. `docs/ai/HANDOFF.md` ← **read first, act on it**
2. `docs/ai/CONVENTIONS.md`
3. `docs/ai/DECISIONS.md`
4. `docs/ai/ARCHITECTURE.md`
5. `docs/ai/PITFALLS.md`
6. `docs/ai/STATE.md`
7. `docs/ai/DOMAIN.md` (if task involves business logic)
8. `docs/ai/HISTORY.md` (reference only — read last, as needed)

Knowledge files follow the Open Knowledge Format v0.2 (Spec:
`skills/knowledge-persistence/OKF-SPEC.md`); eine Datei ohne
Frontmatter ist nicht konform und wird zu Beginn des nächsten
Persistence-Laufs migriert.

If the user says "continue", "resume", or "finish where we left off":
read and act on HANDOFF.md immediately without asking clarifying questions. If `HANDOFF.md` contains open tasks, complete them before starting any new work unless the user explicitly says otherwise.

When the user asks to save context or invokes the knowledge-persist workflow, the intended
knowledge-persistence output is the `docs/ai/` knowledge set:

- `HANDOFF.md` for open tasks and next-session context
- `CONVENTIONS.md` for ongoing rules and working patterns
- `DECISIONS.md` for durable architectural or process choices and rationale
- `ARCHITECTURE.md` for the living structural map of the current system
- `PITFALLS.md` for non-obvious failures, gotchas, and ordering constraints
- `DOMAIN.md` for business or teaching-domain rules when relevant
- `STATE.md` for the current focus, completed work, pending work, and blockers
- `HISTORY.md` for the append-only archive of superseded entries

Treat this as the contract for the future knowledge-persistence implementation,
even if the surrounding automation is still being refined.

## Skill Triggers

The following skills have NO slash commands. Invoke them by natural language:

**Knowledge Persistence** — when the user says:
  "remember", "merke dir", "don't forget", "behalte das im Kopf",
  "merk dir das", "save context", "persist knowledge"
  → load and execute the `knowledge-persistence` skill

**Issue Workflow** — the `issue-workflow` skill applies **continuously**
  (issue awareness, proactive commit/push, completion criteria — see
  `AGENTS.global.md` and the skill itself). Natural language triggers are
  manual overrides:
  - start: "issue start", "start issue", "begin issue", "neues issue",
           "ich arbeite an"
  - commit: "issue commit", "commit issue", "speichere issue", "checkpoint"
  - finish: "issue commit and push", "finish issue", "issue done",
            "issue fertig", "schließe issue"
  → parse intent (start/commit/finish) and load the `issue-workflow` skill
    with the corresponding mode.

**Grilling** — when the user says:
  "grill me", "grill this plan", "stress-test this", "grill", "grill that idea",
  "challenge this", "sharpen a plan", "sharpen this design"
  → load and execute the `grilling` skill. If the user wants the session to also
  build `CONTEXT.md` and ADRs (i.e. they have a codebase), load and execute
  `grill-with-docs` instead, which drives `grilling` + `domain-modeling`.

**Teach** — when the user says:
  "teach me", "teach me about", "I want to learn", "can you teach me",
  "teach me something"
  → load and execute the `teach` skill

**Sync Upstream Skills** — when the user says:
  "sync skills", "refresh from upstream", "pull matt's skills",
  "sync upstream", "bring transplanted skills up to date"
  → load and execute the `sync-upstream-skills` skill

**Model Params** (repo-local project skill `.opencode/skills/model-params/`)
  — when the user says:
  "model params aktualisieren", "update model params", "params sync",
  "modellparameter aktualisieren", "neue Modelle in params aufnehmen"
  → load and execute the `model-params` skill

**Protokoll** — when the user says:
  "protokoll", "Protokoll erstellen", "Protokoll schreiben",
  "Transkript aufräumen", "clean up the transcript",
  "meeting protocol"
  → load and execute the `protokoll` skill

**Full Sync** — when the user says:
  "full sync", "Voll-Sync", "repo sync", "morning sync", "Morgen-Sync",
  "sync everything", "Tagesstart", "pull all repos", "commit and push everything"
  → load and execute the `full-sync` skill. The script only reports
    repository state; the agent judges what to commit and what to push.
    Host steps (`apt update/upgrade`, restart of `opencode.service` + the
    Telegram bots, reboot when pending) are a separate `--host-steps`
    invocation that always runs AFTER the commit/push judgment — the restart
    ends the calling session. There is no manual `opencode upgrade`: the
    service upgrades itself via `ExecStartPre`, the bots via `npx …@latest`.

**Issue Pipeline** — has the slash command `/issue`: a flash agent plans the
issue with the user, an independent reviewer verifies the plan, a flash agent
implements it, the reviewer checks the code, and the issue is closed. From
the approved plan to the close it runs without asking. `/issue` takes the
issue number or a description of the issue (`/issue the flaky audio test`);
with no argument it lists the open issues of the current repository to pick
from. Natural language: "issue pipeline", "run the pipeline for issue N"
  → load and execute the `issue-pipeline` skill.

**Issue Triage** — daily, unattended triage run for a GitHub repo: the
`issue-labeler` agent runs `issue-triage` (planner, question sieve, and the
autonomous plan-review loop before `ready to ride on`) and labels new tickets
`ready to ride on` or `open questions`. New tickets = milestone-free and
label-free only (claimed tickets are left alone); a dirty clone skips the run
— the host-local timer checks this via `scripts/issue-triage-guard.sh` before
any agent session starts; the guard first syncs the ticket status (label axis →
status axis, `issue-status.py sync`). It never implements or closes. The daily
timer (host-local OpenCode automation, 04:00 Europe/Vienna) starts the
same agent. Natural language: "issue triage", "täglicher Triage-Lauf",
"Issues labeln", "triage die offenen Issues von <repo>"
  → load and execute the `issue-triage` skill.

## Skill Source Rule

This repo is the **single global skill source** (linked via `~/.config/opencode/skills`).

## Global Instructions Rule

`AGENTS.global.md` (repo root) is the **single global instructions file**,
linked via `~/.config/opencode/AGENTS.md`. It carries the continuous
issue-awareness and proactive commit/push policy and overrides the opencode
default "never commit unless asked" for those workflows (read-only skills and
student-repo grading skills excluded; `knowledge-assessment`, `knowledge-exam`
and `repograde` create and commit their files in the private `<subject>-T`
repo). Edit it here, not in `~/.config/opencode/`.

## Agent Source Rule

This repo is also the **single global agent source** (linked via
`~/.config/opencode/agents` → `agents/`). Agent definitions are flat
`agents/<name>.md` files — the filename becomes the agent name. opencode's
agent loader scans `{agent,agents}/**/*.md` recursively with `symlink: true`,
so exactly **one `.md` file per agent** (any additional `.md` in the tree
would become a phantom agent — no README.md inside `agents/`). The mattpocock upstream at `~/repos/mattpocock/skills` is **pull-only** — never linked live, never listed in an opencode `skills` array, no `~/.opencode/skills` symlink (that path is cwd-dependent and not v2-stable). One source per skill name; collisions are structurally impossible. Six skills are transplanted with opencode-native frontmatter (see `skills/sync-upstream-skills/mapping.json` for provenance). Use the `sync-upstream-skills` skill to re-apply upstream content changes while preserving the opencode frontmatter.

## Shell Function Source Rule

`dotfiles/bash_functions.sh` (repo root) is the **single source** of the
shared, host-neutral shell functions and aliases (`oc*`, `su-*`, `git-acp`).
Every host sources it from its `opencode-helpers` clone via `~/.bash_aliases`
(path uses `$HOME`, so the same line works for `georg` and `grafg`). Edit it
here, never in the clones or in `~/.bash_aliases`; host-specific aliases stay
in the local `~/.bash_aliases`. **Never put secrets in it** — server passwords
live in `~/.config/opencode/service.json`/`pass`.

## Repository

- GitHub: `georgernstgraf/opencode-helpers`
- Issue tracker: GitHub Issues

## Key Contacts

- Owner: Georg Graf <grafg@spengergasse.at>

## gh CLI Conventions

- Always use `gh issue view <N> --json title,body,comments` — never bare `gh issue view`. The bare form triggers a deprecation warning and may break in future `gh` versions.
- Prefer `--json` with explicit field selection for all `gh` read commands to avoid deprecation warnings and reduce output noise.

## Development Environment

- Markdown for skills and commands
- ev. JSON configs
- Tests: `python3 -m unittest discover -s tests -v` — stdlib only and hermetic (local mock, no network, no live instance). Run them after changing `skills/searxng/searxng-search.sh`, `skills/deepseek-search/scripts/opencode-deepseek-search`, or any `SKILL.md` frontmatter (the visibility guard pins `metadata.opencode/autoinvoke`).
