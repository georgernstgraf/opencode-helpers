---
type: Pitfalls
title: Pitfalls
description: Things that do not work, subtle bugs and non-obvious constraints.
tags: [helpers, pitfalls]
generated: { by: opencode/knowledge-persistence, at: 2027-01-02T04:45:00Z }
verified: { by: opencode/knowledge-persistence, at: 2027-01-02T04:45:00Z }
status: stable
---
# Pitfalls

Things that do not work, subtle bugs, and non-obvious constraints.
Read this file carefully before making changes in affected areas.

## General

- `okf-check` reports a file without frontmatter as `missing frontmatter block` (error, exit 1). OKF-SPEC.md §11 requires the block in every non-reserved `.md` file; its "permissive" list covers optional fields, unknown types and keys, broken links and missing `index.md` files — never a missing block. Do not soften the checker: the `knowledge-persistence` skill migrates such files at the start of its next run (SKILL.md step 1, "Envelope migration"). Observed 2026-12-06: the confirmation step failed this way in 13 of 14 repositories under `~/repos/georgernstgraf/`.
- `okf-check --preserve-from <dir>` needs an existing directory. A mistyped or uncreated path used to report `OK: 0/0 non-empty lines preserved` and exit 0 — a vacuous pass; since #143 it is a usage error (exit 2).
- Always read existing files before editing - OpenCode requires this.
- Never assume a library is available - check imports/package files first.
- OpenCode may show linked skills as `None` when `SKILL.md` files are missing required YAML frontmatter.
- Do not move runtime-critical skill instructions into adjacent helper Markdown files unless skill loading is known to include them.
- Do not allow issue workflow commits without a GitHub issue number in the commit message.
- Never close an issue that has open sub-issues. Always list sub-issues and verify all are closed before closing.
- When passing Markdown with backticks to `gh issue create` or `gh issue comment` through the shell, quote it safely or the shell may try to execute the backticked fragments before posting the content.
- OpenCode has no built-in throttling for parallel sub-agent execution - use dynamic concurrency with a maximum limit and ~3 second delays between agent starts to avoid overwhelming API rate limits.
- When delegating multi-repo edits to sub-agents: make `git pull --ff-only` the mandatory first step (a stale base caused a divergent WMC commit that had to be reset and redone), and have each agent **discover the target files itself** (`grep -rln 'class="quiz"' …`) instead of trusting a hand-written list — concurrent repo commits had added quiz files that a fixed list missed.
- A sub-agent task reported as `Task cancelled` may have already committed locally **without pushing** — a four-agent wave left two unpushed local commits invisible in the task status. After every delegation wave, sweep each touched repo (`git status -sb`, `git log origin/main..HEAD`) regardless of task status: check state, don't trust status.
- Sub-agents that verify via `python3 -m http.server` (or `serve.sh`) leave those processes running — sweep `ps` after each wave and kill the leftovers; four stray servers survived the quiz migration wave.
- When removing or renaming a skill, update every dependent command, agent, README entry, and knowledge file in the same change or stale workflow references remain behind.
- `~/.config/opencode/skills` is a symlink to the repo's `skills/` directory; editing one location updates both automatically. Full chain: `~/.config/opencode/skills` → `~/repos/georgernstgraf/opencode-helpers/skills`.
- `~/.config/opencode/agents` is a symlink to the repo's `agents/` directory (same pattern as skills). opencode's agent loader scans `{agent,agents}/**/*.md` recursively with `symlink: true` — **every** `.md` in that tree becomes an agent, so never add README or auxiliary Markdown files to `agents/` (this is why the global instructions file lives at the repo root as `AGENTS.global.md`, not inside `agents/`).
- `~/.config/opencode/AGENTS.md` is a symlink to the repo's `AGENTS.global.md` — edit the repo file, never the symlink target path; the global instructions only load on the next session start after a change.
- Host-local endpoints in shared skills break off-host — and since 2026-10-19 (#112) shared tooling ships **no endpoints at all**: the searxng skill takes its instances from the host overlay (`SEARXNG_PRIMARY`/`SEARXNG_FALLBACK`). Never add built-in endpoints (localhost OR domain names) to shared tooling.
- When refactoring shared content into `grading-shared`, keep grading-specific logic (date filtering, homework weighting) in the consuming skill — only truly shared protocols belong in `grading-shared`.
- The `repograde` skill now handles both full-history and date-filtered grading; there is no separate `repogradesince` skill or command.
- Reference/illustrative material may live in sibling `*.md` files next to a `SKILL.md` (loaded on demand; the skill loader reads only `SKILL.md`). Runtime-critical instructions must stay in `SKILL.md`; sibling content must be linked by a relative link (`./X.md`). `tests/test_skill_links.py` validates every `](./…)` link in `skills/*/SKILL.md` only — illustrative `./src/...` links inside sibling format templates are intentionally not checked.
- When extracting a section that contains a fenced code block with Markdown headings, promote heading levels fence-aware (track the ` ``` ` toggles) — a blanket `###`→`##` replace corrupts headings inside the template code block.
- `tests/test_skill_links.py` scans every `](./…)` link in `skills/*/SKILL.md`, including links **inside fenced code blocks** — an illustrative example link to `./lesson.html` fails the guard. Write example paths as plain backticked text (`` `lesson.html` ``), not as Markdown links.

## Full Sync / Git

- `full-sync.sh` fetches and catches up (ff/rebase) but never commits, never pushes, never `svn add`/`ci`. The commit and push decisions belong to the agent (Phase B/C of the skill). A script that can commit turns the report into a lie.
- `full-sync.sh` must **fetch before it measures** `ahead`/`behind`: measuring first makes the report a run stale. Observed 2026-10-06 — a run reported `behind=0` everywhere, and its own fetch then revealed 9 repos behind `origin`.
- Never set `LC_ALL=C` **globally** in `full-sync.sh`: `svn up` then fails on non-ASCII filenames (`E000022: Can't convert string from native encoding to 'UTF-8'`, seen 2026-10-06 on umlaut PDF names). Scope it to the `git fetch` call, which is the only place that needs English git messages (for the dead-remote match).
- A **dead secondary remote** (fetch fails with `Repository not found` or `does not appear to be a git repository`) is pruned by `full-sync.sh` behind `fetch.remove_dead_remotes`. Never prune the upstream remote — its failure is an `ERROR`, the local view is stale — and never prune a repo's **only** remote, or there is nothing left to fall back to.
- `~/bin/allgits-pull` was an `awk | sh` pipeline with **no error checking** — it could not fail, so any "abort before the risky step" gate built on it was a no-op for Git. The old `morning-sync` shipped exactly that bug. Use the explicit loops in `full-sync.sh` instead, and never reintroduce an `allgits`-driven pull as a sync step. (The wrapper was removed in SVN r7518; only the generic `~/bin/allgits <git args>` remains.)
- `~/bin/svnkack.sh` must stay out of any sync: `svn commit -mm` commits with an **empty** log message, errors are unchecked (`cd ${DIR} || exit` only exits the subshell), and 3 of its 5 paths (`svn/Toolset`, `svn/sudokusolver`, and `svn/mexx` which has no `.svn`) no longer exist. Only `svn up` belongs in the script; the `svn ci` is an agent decision.
- Never print an unredacted remote URL into a report or a log. `full-sync.sh` masks `https://user:token@host` and `ghp_`/`gho_`/`github_pat_` tokens before output; keep it that way and do not bypass it with a manual `git remote -v`.
- House style for remotes is `git@github.com:` (SSH). A `https://user:token@github.com/…` remote leaves the credential in `.git/config`. `cha-spg/pos-wmc-fachgruppe-inf-erw` was the last such outlier and was migrated 2026-09-30; with `credential.helper=store` the credential belongs in `~/.git-credentials` (mode `600`), never in the URL.
- `systemctl --user restart opencode.service` **ends the opencode session that invoked it** (the service cgroup is torn down mid-tool-call). That is why the full-sync host steps live in a **separate invocation** (`full-sync.sh --host-steps`) that runs only after the commit/push judgment, gated on a clean sync report. Never move the restarts into the sync run itself.
- **No manual `opencode upgrade` step exists any more.** `opencode.service` upgrades itself via `ExecStartPre= opencode upgrade --method curl`, the `oc-tg-bot-*` Telegram bots run `npx @grinev/opencode-telegram-bot@latest` — a plain restart picks up the newest versions on both. A manual upgrade call is redundant and hides restart failures.
- A configured root that does not exist on the current host is a `WARN`, not an `ERROR` — `full-sync` is meant to run on any host, and a root belonging to another machine must not make the run exit 1. Same for a `host_steps.services` entry whose unit does not exist on the current host: the list is shared across hosts.
- A repository with **no** remote is not a fetch failure; `full-sync.sh` prints `--- no remote: fetch skipped` and does not count it as an error.
- A **second opencode session can be writing into a repository while the sync runs** (`opencode attach --dir=…` is a separate process on the same tree). Always `find <repo> -newermt '-30 minutes'` and check `ps` for other agent processes before committing a dirty repo: snapshotting half-written work is worse than leaving it dirty, because the history then contains an artifact that looks finished and is not. Observed 2026-09-30 in `georgernstgraf/GRG-PMM` (`KM7-02-chi-quadrat-test/` had `lesson.html` + `hausaufgabe.md` but no `praesentation.html` yet).
- A repository can be **ahead and dirty at the same time**, and the remote may have moved in the meantime: `git pull --rebase` before pushing, otherwise the push is rejected as non-fast-forward (happened with `GRG-WMC` while a concurrent session pushed `opencode-helpers#94`).

## SearXNG Backend

- The public SearXNG instance is not open: nginx enforces HTTP Basic Auth on the whole vhost and the container port `8888` must stay published on `127.0.0.1` only. If `8888` is ever bound to `0.0.0.0` again, the API is reachable unauthenticated **bypassing nginx** (observed 2026-09-13: third-party Chinese-language queries hit `8888` directly, invisible in the nginx access log).
- The public hostname is **`searx.graf.priv.at`** (since 2026-10-25; before: `searxng.claw.graf.priv.at`). The old name was **retired without a redirect** — vhost, symlink and certificate lineage are gone, so any host still configured with it fails the TLS handshake (the catch-all `default` vhost answers with the `claw.graf.priv.at` certificate). Clients on other hosts must be migrated on the host itself; grep for `searxng.claw` before blaming the skill.
- The legacy stdlib MCP server `scripts/archive/opencode-searxng` (and its deployed copy `/usr/local/bin/opencode-searxng`, not wired into any unit or MCP config) still hardcodes the **old** hostname as its `SEARX_URL` default. It is archived history, not a client — use `skills/searxng` instead.
- The JSON/CSV/RSS API and the HTML UI share the same credential. `searxng-search.sh` reads `$SEARXNG_AUTH` or `~/.config/opencode/searxng.cred` (`user:password`); missing/incorrect credentials yield `401`. Deploy the cred file on every client host, mode `600`, never in git/SVN.

- SearXNG egress goes through a tinyproxy on host **think** (`10.8.0.4:1080`, residential) since 2026-10-08 — it was on gregor (school IP) before. If **all** engines return 0 results, suspect the proxy/VPN first — not the skill or MCP server. Egress check: `curl --proxy http://10.8.0.4:1080 https://api.ipify.org` must return `84.115.210.32`. think is a **single point of failure** for the claw instance with **no failover** since 2026-10-19 (the gregor fallback was deliberately dropped with the instance separation — gregor carries no tinyproxy anymore).
- tinyproxy: use `Listen 10.8.0.4` (listening socket), **never** `Bind` — `Bind` forces the outgoing source IP and would push egress into the VPN tunnel. The user directive is `User`; `UserName` is invalid syntax.
- In this SearXNG instance, `disabled: true` excludes an engine from default queries but keeps it explicitly selectable (`engines=<name>` or `!<bang>`); `inactive: true` removes it entirely. `disabled: true` alone does **not** remove an engine (it stays reachable via explicit `engines=`) — to remove, drop it from `keep_only` **and** delete its custom block.
- SearXNG has **no native conditional fallback**: `weight` only re-ranks the merged results and all engines of a category run in parallel. The prioritized `bing` → `yahoo` → `mwmbl,searchmysite` → `braveapi` chain is therefore implemented in `skills/searxng/searxng-search.sh`, not in the instance. Each tier is one `engines=` request; return the first tier with results. (Was `brave` → `google` until 2026-10-08; both went upstream-broken: `google`'s engine calls the retired `/wml/search` endpoint → 403, searxng#5867; `brave` → 429.)
- SearXNG **ignores `engines=` when `categories=` is also present** (the category wins). Always send `engines` without a category. This silently broke explicit engine selection in the wrapper until the two parameters were split.
- `braveapi` is `disabled: true` in `settings.yml` so ordinary searches skip it (no quota burn); the wrapper selects it per request via `engines=braveapi`. Verified 2026-09-12: a disabled engine is still selectable this way. Plan B if that ever changes: prefix the query with the `!braveapi` bang.
- SearXNG's default `disabled: true` for `google` must be overridden with explicit `disabled: false` in `settings.yml` for the engine to work.
- `bing` web and `yahoo` were removed 2026-09-12 (spam/parse errors) but **re-enabled 2026-10-08** — they were the only general engines still working after `brave`/`google` broke upstream (see above), and the SearXNG engine code changed in the meantime (2026.10.7). Both now need an explicit `disabled: false` override; re-test after every image update.
- Brave Search API billing: new activations are **prepaid-only**; existing postpaid plans are grandfathered (unchanged) but **cannot be reactivated after cancellation** — cancelling means only prepaid is available afterwards. **Switching a plan means the old API key stops working; a new key must be generated** and put into `settings.yml`.
- Brave gives **$5 in free credits per plan, per month** — not per billing model. Running postpaid + prepaid versions of the same plan does **not** yield double $5; the credit moves to the prepaid plan.
- Prepaid pauses at $0 balance; postpaid keeps billing pay-as-you-go beyond the included credits (set a usage limit if kept).
- Diagnosing `braveapi` suspensions: `unresponsive: braveapi → "Suspended: access denied"` means **key/auth** (wrong/old key). HTTP 402 `code: CREDIT_EXHAUSTED` with `current_balance_units < min_request_cost_units` means **insufficient credit**. After a top-up the engine revives automatically on the next query — **no `docker restart` needed**, because the key in `settings.yml` is unchanged.
- `systemctl reload nginx` **does work** (the unit's `ExecReload` runs `nginx -g 'daemon on; master_process on;' -s reload`). An earlier "systemctl reload has no effect" observation (2026-09-13) was a **misdiagnosis**: on a graceful reload the **old workers keep serving until they drain**, so a request issued in that window is still answered/logged with the *old* config. Verify a reload by a **worker-PID change** (`ps -o pid,lstart -C nginx`) and wait for the drain before concluding the reload failed.
- The SearXNG backend already emits `X-Robots-Tag: noindex, nofollow`. The vhost adds its own `X-Robots-Tag: noindex, nofollow, noarchive`, so the proxy `location` needs `proxy_hide_header X-Robots-Tag;` — otherwise responses carry the header twice.
- The vhost's `robots.txt` is an exact-match, **unauthenticated** `location = /robots.txt` (`User-agent: *` / `Disallow: /`). Without it, requests fall through to `location /` and get `401`, so crawlers never see the rules. Do **not** proxy the backend's own `/robots.txt` — it is permissive (`Allow: /`).
- A custom nginx `log_format` (here `searxng`, adding `rt=$request_time`) must be defined in the **`http` context** (`/etc/nginx/conf.d/searxng-logformat.conf`) before the vhost's `access_log … searxng;` can reference it; `include conf.d/*.conf` runs before `sites-enabled/*` in `nginx.conf`.

## Database

- Class lookup in `uploadthing.db` is case-sensitive; `klasse` column stores uppercase (e.g., "2AHWII") but `grading-shared` config uses lowercase ("2ahwii"); always use `UPPER(klasse)` comparison.

## Grading Workflow

- Never assume grading runs from within a Git repository - it operates from a local folder (CWD).
- `projectgrade` is the exception: it MUST run from within a Git repository (the project being evaluated).
- `git branch -a` only shows existing branches; `projectgrade` must also recover contributions from deleted branches via merge commit history and GitHub PR API.
- `Hausübungen.md` (legacy) is always in the CWD, never inside a student repository.
- `Hausübungen.md` (legacy) may be a symbolic link; follow symlinks when reading.
- Per-lesson `Hausübung.md` files live inside `<date>_<topic>` directories; grading skills must discover both formats.
- Student repositories must already exist locally; never attempt to clone them.
- If any student repository has uncommitted changes, grading must stop immediately.
- All grading skills use `<name>_grading.md` pattern; `INDIVIDUAL.md` is deprecated.
- `knowledge-assessment` outputs `GRADINGS.md` and `CLASS.md` (both mandatory) plus per-student `<name>_grading.md` files.
- Email bodies must be plain ASCII text — no Markdown headers, bold, tables, or lists in email JSON bodies; only code blocks with backtick fences are allowed.
- The `repograde` skill is invoked directly (no command wrapper); it handles full-history and date-filtered grading in one skill.
- The `projectgrade` skill is invoked directly (no command wrapper); it uses holistic descriptive grading, not numeric weights.
- **Agents frequently attempt to write Python or bash scripts to automate student evaluation.** This produces machine-like, impersonal grades that fail to capture the unique nuances of individual student submissions. Grading must always be done through direct AI reasoning — never through scripts, test runners, linters, or automated checkers. The agent itself is the evaluator.

## Project Configuration

- OpenClaw-specific configuration (agent binding, Telegram groups, memory settings) belongs in OpenClaw's channel config, not in `AGENTS.md` or other project files.
- Project `AGENTS.md` should contain only project-relevant instructions and conventions.
- Searching for "latest" technologies or software versions (e.g., "Gemma 4") without a `time_range` or exact quoting (`"Gemma 4"`) often returns irrelevant legacy documentation due to higher domain authority of old sites (e.g., Firefox 4, MDN). Always check if a time filter is needed for brand-new topics.

## Test Suite on Hosts Without a Git Identity in a Fresh `HOME`

`tests/test_full_sync.py` builds throwaway repositories under a **redirected
`HOME`** (`/tmp/full-sync-test-*/home`) and runs real `git commit`. On a host
whose `~/.gitconfig` holds the identity (`kik`, 2026-10-17: 9 errors
`CalledProcessError … commit … exit status 128`, `fatal: empty ident name
(for <user@host>)`) the redirected HOME has no identity and git refuses to
commit. The suite is fine — the environment is not:

```sh
GIT_AUTHOR_NAME=Test GIT_AUTHOR_EMAIL=test@example.com \
GIT_COMMITTER_NAME=Test GIT_COMMITTER_EMAIL=test@example.com \
python3 -m unittest discover -s tests   # → OK (skipped=1)
```

Do not "fix" the tests for this; export the identity variables for the run.

## Search Providers (DeepSeek + SearXNG)

- **Das eingebaute `websearch` gewinnt ohne Rangordnung** (2026-12-07): Seit V2 steht `websearch` im direkten Tool-Verzeichnis und nennt sich „the user's selected search integration". Agenten griffen damit wiederholt am verfügbaren `deepseek_search` vorbei — auch in Sessions, die den Skill in `available_skills` stehen hatten. Ursachen: `AGENTS.global.md` hatte keine Such-Sektion, die Regel stand nur in dieser Datei (gelesen nur bei Arbeit im Repo), und die Skill-Beschreibung machte sich mit „or when only the deepseek_search tool is available" selbst optional. In Code Mode erscheint der MCP-Server zudem als `deepseek (1 tool, none shown)` — ohne Beschreibung, aber live (`tools.deepseek.search`). Fix: Sektion „Web Search" in `AGENTS.global.md` plus umformulierte Skill-Beschreibung (#145); drei frische Sessions (glm-5.4 und deepseek-flash, Prompt ohne das Wort „suchen") griffen danach ausschließlich zum Haussuch-Tool. Guard: `tests/test_search_precedence.py`. Ein im Chat gegebenes „ich nehme künftig das richtige Tool" existiert in der nächsten Session nicht — Verhalten, das jede Session tragen soll, gehört in immer geladene Instructions.
- **`slash: true` ist in OpenCode 2 wirkungslos** (2026-10-25): Unbekannte Frontmatter-Felder werden ignoriert, und `metadata` steuert keine Slash-Commands. Fünf Skills (`grill-me`, `grill-with-docs`, `teach`, `codebase-audit`, dazu der neu stille `searxng`) waren dadurch jahrelang für das Modell sichtbar, obwohl „user-invoked" gemeint war. Richtig ist `metadata.opencode/autoinvoke: false` (Alias `disable-model-invocation: true`, wobei `opencode/autoinvoke` gewinnt): Skill verschwindet aus `available_skills`, bleibt aber per ID / `@skill-id` ladbar. Guard: `tests/test_skill_frontmatter.py`. Bestätigt empirisch: nach dem Setzen meldet OpenCode die Skill-IDs als „no longer available".
- **Fehlender DeepSeek-Key darf kein Fallback auf fremde Tokens sein** (2026-10-25): Die Kette prüft die Key-Verfügbarkeit *vor* dem Aufruf; ohne `DEEPSEEK_SEARCH_API_KEY`/`_FILE` existiert der Provider nicht (`providers_unavailable: ["deepseek"]`), und ein Host mit `DEEPSEEK_SEARCH_PROVIDERS=searxng` ruft ihn gar nicht erst auf. Es gibt genau eine Credential-Quelle (Host-Overlay) — niemand kann versehentlich die private Suche eines anderen Hosts anzapfen. Schul-Hosts (gregor/dell/kik) bleiben ohne Key.
- **DeepSeek-Suche ist nicht seitenweise paginierbar** (2026-10-25): Es gibt `count` (1–50), aber kein `pageno`; `pageno>1` muss deshalb auf SearXNG routen. Ebenso sind `category`/`engines`/`safesearch` SearXNG-only — DeepSeek kennt sie nicht, die Anfrage würde sonst stillschweigend anders interpretiert.
- **`time_range` → `after:` filtert auf Publikationsdatum** (2026-10-25): Seiten ohne Datum fallen komplett aus dem Ergebnis, ohne Warnung. Bei `week`/`day` kann das die Trefferliste drastisch schrumpfen. Wenn erwartete Quellen undatiert sind: `after`/`before` explizit setzen oder den Filter weglassen und die `date`-Felder selbst prüfen.
- **Query-Limit 128 Zeichen** (2026-10-25): Längere Queries werden wortgrenzen-scharf gekürzt (Operatoren bleiben erhalten) und der Envelope trägt einen `warnings`-Eintrag — nicht als Fehler behandeln, aber bei leeren Ergebnissen zuerst dort nachsehen.
- **DeepSeek-`fetch` ist nicht übernommen** (2026-10-25): Der Endpoint liefert Markdown mit massivem Backslash-Escaping (`\# CLI`, `\-`, `\|`, `\.`), das erst eine De-Escaping-Schicht braucht. `webfetch` deckt den Fall ab; `need_content: true` in der Suche liefert Seiteninhalt in derselben (einmal bezahlten) Anfrage.
- **Kosten und Limits** (Stand 2026-10-25): $0,75/1 000 erfolgreiche Suchen = $0,00075 pro Suche, Abrechnung pro Request (nicht pro Treffer); Fehlschläge und leere Ergebnisse sind gratis. 100 QPS pro Account. Die „kostenlos für Harness-Tool-Calls"-Regel galt nur für DeepSeek Harness / Claude Code / Codex und endete am **2026-11-01** — nicht darauf verlassen.
- **Provider- vs. Engine-Fallback heißen unterschiedlich** (2026-10-25): Im `deepseek_search`-Envelope bedeutet `fallback_used` den **Provider**-Wechsel (deepseek → searxng); die Engine-Kette darunter meldet sich als `engine_fallback_used`. Das alte `searxng_search`-Feld `fallback_used` hieß „nicht bing" — die Diagnose-Rezepte in dieser Datei entsprechend lesen.

## Service Units (OpenCode 2.2.0, 2026-10-27)

- **`serve --service` forkt seit 2.2.0** und beendet sich selbst (Status 0).
  Eine Unit mit `Type=simple` gilt damit nach ~180 ms als beendet; systemd
  killt die restliche Cgroup, der geforkte Daemon stirbt, `systemctl status`
  zeigt `inactive` — und Clients starten einen eigenen Server im
  Session-Scope (Orphan). `Type=forking` hilft nicht (getestet, gleiches
  Ergebnis).
- **Richtige Unit:** `Type=oneshot` + `RemainAfterExit=yes`,
  `ExecStart=%h/.opencode/bin/opencode service restart`,
  `ExecStop=-%h/.opencode/bin/opencode service stop`, `TimeoutStopSec=30`.
  Der Daemon läuft dann mit PPID = systemd --user, `status` zeigt
  `active (exited)`, und `systemctl --user restart` ist der reguläre
  Upgrade-Weg (`ExecStartPre` holt die Version; Journal: `From 2.1.4 → 2.2.0`).
- **`service start` ist gegen einen laufenden Daemon ein No-op (2026-12-12,
  #153).** `service.json`, `opencode.json` und MCP-Env werden nur von
  `opencode service restart` neu gelesen; `start` lässt den laufenden Prozess
  samt alter Config stehen (Sandbox-Beleg: Portwechsel in `service.json` wurde
  von `start` ignoriert, von `restart` übernommen). Deshalb steht in der Unit
  `ExecStart=… service restart` — auf einem gestoppten Service degradiert
  `restart` zu einem Start (Exit 0), der Boot-Pfad bleibt sicher.
- **Der Unit-Sync im post-pull-Hook synchronisiert nur, er restartet nie — der Restart läuft separat und verzögert (2026-12-12 #153, erweitert 2026-12-16 #168).** `hooks/post-merge`/`hooks/post-rewrite` (aktiviert per
  `git config core.hooksPath hooks`) kopieren geänderte Vorlagen aus
  `dotfiles/systemd/user/` nach `~/.config/systemd/user/`, sichern eine
  Generation unter `~/.local/state/opencode-helpers/unit-sync/` und rufen
  einmal `daemon-reload`; die Notice sagt „restart pending". Ein Restart
  **direkt im Hook** würde die aufrufende Agent-Session töten (Zeile
  „`systemctl --user restart opencode.service` ends the opencode session"
  oben) und einen Hintergrund-Pull zur Gefahr machen. Seit #168 plant
  `hooks/post-merge` nach dem Sync zusätzlich den Restart **entkoppelt und
  1h verzögert** (`hooks/schedule-restart.sh`, `systemd-run`-Transient in
  eigener Cgroup, seit #169 `--on-active=1h` — nichts Aktives wird unterbrochen) — nur auf Clones mit dem Opt-in-Symlink `.git/opencode`;
  full-sync setzt deshalb `OC_NO_SERVICE_RESTART=1` und restartet in seinen
  eigenen Host-Steps. Ein `daemon-reload` allein aktiviert
  die geänderte Unit **nicht** — sie gilt erst nach dem nächsten Restart.
- **`opencode serve` (ohne `--service`)** lauscht zwar mit Port/Passwort aus
  `~/.config/opencode/service.json`, registriert sich aber **nicht** in
  `~/.local/state/opencode/service.json` → `opencode service status` sagt
  `stopped`, TUI und Bots finden ihn per Auto-Discovery nicht.
- **Verifikation nach jedem Restart:** `opencode api get /api/info` liefert
  `version` und `pid`; dieser `pid` muss der Prozess mit PPID = systemd-User
  Instanz sein (`ps -o pid,ppid,args -p <pid>`), nicht ein Terminal-Kind.
- **In-TUI-Upgrade ist auf Service-Hosts verboten** (2026-11-03): setzt man die
  Binary außerhalb von `systemctl --user restart` neu (z. B. das „Upgrade" im
  TUI), läuft der systemd-Daemon auf der alten Version weiter. Beim nächsten
  Clientstart ersetzt ihn OpenCode selbst (`background service starting
  reason=version-mismatch`) durch einen Server im **Session-Scope** — die Unit
  zeigt weiter `active`/`MainPID=0`, der echte Server überlebt Logout/Terminal
  aber nicht. Deshalb `"update": "disable"` in `~/.config/opencode/opencode.jsonc`
  auf Service-Hosts und nur via `systemctl --user restart opencode.service`
  upgraden. Orphan-Eckdiag: `cat /proc/$(pgrep -f "[o]pencode serve --service")/cgroup`
  muss `app.slice/opencode.service` enthalten.
- **Ein gefailter Unit-Start ist nicht immer sichtbar (2026-11-11, think):**
  `opencode.service` stand zwei Tage auf `failed (Result: oom-kill)` (23,5 G
  Peak), während ein **Orphan** aus einem GNOME-Terminal-Scope
  (`app-org.gnome.Terminal.slice/...`) auf `:4096` lauschte — Clients und Bot
  waren zufrieden, `systemctl --user is-active` war die einzige rote Lampe.
  Vor dem Neustart den Orphan beenden (sonst `address already in use`), dann
  `systemctl --user start opencode.service`. Erste Diagnose nach dem
  Bot-Restart, nicht nur `is-active` prüfen: `systemctl --user status` +
  `cat /proc/<pid>/cgroup`.
- **Eine offene TUI gewinnt das Rennen um den Port (2026-11-11, think):**
  Nach dem Kill des Orphans startete eine 1,5 Tage alte `opencode`-TUI (alte
  Binary, z. B. 2.2.5) ihren eigenen `serve --service` **3 Sekunden vor**
  `ExecStart` und hielt `:4096`; die Unit meldete `active`, ihr Daemon war
  aber nie der Besitzer. Prüfgröße ist nicht `is-active`, sondern
  `cat /proc/<pid-aus-api-info>/cgroup` → muss `app.slice/opencode.service`
  enthalten. Konsequenz: alte TUIs auf Service-Hosts schließen (Sessions sind
  persistent, `--continue` holt sie zurück), dann `restart`.
- **`npx …@latest` beim Bot-Restart kann am eigenen Cache scheitern
  (2026-11-11, claw):** Beim Upgrade 0.26.6 → 0.27.0 startete der Prozess,
  während npx den Paketordner noch schrieb → `ENOENT … dist/app/services/
  attach-service.js`, Exit 1. Kein Defekt, sondern ein Race: Nach dem
  Neustart ist die Datei da, der nächste Versuch läuft. Der Retry kommt wegen
  `RestartSec=1min` erst eine Minute später (`activating (auto-restart)`) —
  also nicht sofort „kaputt" rufen, sondern nach einem expliziten `restart`
  erneut prüfen.
- **Zwei `npx`-Bots gleichzeitig = zerstörter `_npx`-Cache (2026-11-16, claw,
  #134):** Starten `oc-tg-bot.service` und `oc-tg-bot-zazentimer.service` beim
  Boot gemeinsam, racen beide `npx -y …@latest` gegen **denselben** Cache. Bei
  einem neuen Release kollidiert der Rename (`npm error ENOTEMPTY … rename
  '@grinev/opencode-telegram-bot' -> '.opencode-telegram-bot-…'`), danach hat
  `dist/cli.js` kein Exec-Bit mehr → `sh: 1: opencode-telegram: Permission
  denied`, `Restart=always` dreht im Minutentakt (510 Restarts in 8 h). Der
  Reinstall allein heilt es **nicht** — npm lässt den alten `.bin`-Symlink
  stehen und chmoddet nicht; erst `rm -rf ~/.npm/_npx/<hash>` + Clean-Install
  ergibt wieder `755`. Dauerhaft: `ExecStartPre` mit `flock` (Template
  `dotfiles/systemd/user/oc-tg-bot.service`) serialisiert nur den Install.
- **WebUntis-„Stoff" ist Thema, nicht Hausübung (2026-11-01, #119).** Der
  Datumsordner einer Lesson kann am **Vorbereitungstag** entstehen (z. B.
  `5ahwit/2026-09-30-chi-quadrat-test/`, unterrichtet am 14.10.); umgekehrt
  tragen Kohorten denselben Lesson-Ordner eine Woche versetzt (3AAIF HTML am
  29.09., 3CAIF am 22.09.). Das Homework-Datum kommt daher **immer** aus dem
  Repo (Ordner/Tages-README/`Aufgabe.md`), `wu` liefert nur den nächsten
  Termin („bis"). Das WebUntis-Hausübungsfeld wird nicht verwendet.


## Grading / `-T`-Repos (seit 2026-11-01, #120)

- **Die Anrede steht in einer Datei, nicht im Klassennamen.** `<subject>-T/<kohorte>/anrede.txt`
  enthält genau `Sie` oder `Du`; fehlt sie, stoppen `repograde`,
  `knowledge-assessment`, `knowledge-exam` und `projectgrade` vor dem ersten
  Schreibzugriff (`read-anrede.sh`). Es gibt bewusst keinen Fallback — die
  frühere Klassentabelle in `grading-shared` ist ersetzt, nicht ergänzt.
- **Das Grading-Arbeitsverzeichnis ist kein Git-Repo.** `~/gits/<kohorte>-<fach>/`
  enthält nur Namens-Symlinks auf die Schüler-Repos und `_class`. `git`
  funktioniert dort nicht — Repo-Operationen laufen im Symlink-Ziel, Ausgaben
  gehen ins `-T`-Repo.
- **`~/r` ist ein Symlink auf `repos/georgernstgraf/`.** `_class`-Ziele können
  mit oder ohne abschließenden Schrägstrich auftreten — immer `readlink -f`
  verwenden, sonst entstehen zwei scheinbar verschiedene Pfade zum selben Ziel.
- **Roster ≠ Abgaben (`wu lesson <KLASSE/FACH> roster`).** Der Roster enthält
  die ganze Klasse (auch Teilnehmer:innen fremder Klassen, z. B.
  `Khalil Ammar 5AAIF`), nicht nur die Abgeber:innen. Deshalb ist der Roster die
  Zeilenquelle der Noten-TSV; wer nicht abgibt, steht dort mit `0`. Umgekehrt
  können Abgabedateien Namen tragen, die im Roster fehlen — `emit-grade-tsv.py`
  hängt sie an und warnt, statt sie zu verschlucken.
- **Namensform variiert je Quelle.** `-T`-Dateinamen nutzen `Nachname_Vorname`,
  `repograde`-Symlinks/`wu`-Roster `Nachname Vorname`. Abgleich nur über die
  Normalisierung in `emit-grade-tsv.py` (Unterstrich → Leerzeichen, NFC,
  casefold) — keine Ad-hoc-Vergleiche im Prompt.
- **`noten.tsv` ist pro Lauf neu.** Keine Fortschreibung, keine Zustandsdatei:
  die Google-Doc-Tabelle ist die kumulative Quelle, die TSV liefert nur die
  Spalten des aktuellen Laufs (Namen + neue Spalten).
- **`roster.tsv` gehört nicht in den Lauf-Ordner.** Zwischendatei unter
  `/tmp/opencode-<username>/` ablegen — sonst landet sie im `-T`-Commit.

## Issue-Pipeline State im geteilten per-User-`tmpdir`

Fund aus #155/#158 (fremde State-Files blockierten `comment`/`enter`/`show`);
in #158 behoben (`--repo/--issue`-Selektor an allen State-Subkommandos,
`archive`-Subkommando) — Details im Archiv: [HISTORY.md](HISTORY.md).

## Commands, Shell-Snippets und das Pipeline-State-Skript (2026-12-30, #182)

- **Ein `~` in einer doppelgequoteten Zuweisung bleibt literal.**
  `STATE="python3 ~/.config/…/pipeline-state.py …"` expandiert die Tilde
  nicht (Tilde-Expansion gibt es nur außerhalb von Anführungszeichen, also
  `STATE=~/…` oder `"$HOME/…"`); bei `$STATE` ist es zu spät, Python sucht
  den Pfad relativ zum Arbeitsverzeichnis und bricht ab mit
  `can't open file '<cwd>/~/.config/…': [Errno 2] No such file or directory`
  (Exit 2). Dokumentierte Snippets deshalb mit `$HOME` schreiben. Guard:
  `PipelineStateTest.test_documented_snippet_runs_verbatim` führt die drei
  STATE/TARGET-Zeilen aus `skills/issue-pipeline/SKILL.md` wörtlich in bash
  gegen ein Fake-`$HOME` aus.
- **Ein Guard, der eine Datei pinnt, fängt die Kopie in einer anderen nicht.**
  #163 (`1b00136`, 2026-12-14) schrieb die Reviewer-Session-Regel in
  `commands/issue.md` hinein; #176 (`2c69c82`, 2026-12-19) änderte die Regel
  und zog Skill, Reviewer-Agent und Tests nach — nicht den Command.
  `test_plan_review_starts_fresh_after_the_sieve` las nur den Skill-Text,
  der Command stand elf Tage veraltet. Deshalb: ein Command ist
  Argument-Schicht plus Zeiger und wiederholt keine Regel des Skills
  (DECISIONS 2026-11-22 #138 und 2026-12-30 #182); wer eine Regel trotzdem
  an zweiter Stelle führt, braucht einen Guard, der **beide** Stellen liest.
  Guards: `IssueCommandTest.test_argument_is_a_number_or_a_description`
  (`tests/test_commands.py`) und
  `ReviewerHygieneTest.test_command_leaves_the_sessions_to_the_skill`
  (`tests/test_issue_pipeline.py`).
- **Änderungen an `pipeline-state.py` warten, bis keine Session eine Pipeline
  treibt.** Eine laufende Pipeline führt das Skript bei jedem State-Aufruf
  live über den Symlink `~/.config/opencode/skills` (→ `skills/` des Repos)
  aus — so steht es im `STATE=…`-Snippet oben; ein Edit am Working Tree
  greift damit sofort im nächsten Aufruf, auch mitten in einer Phase. Vor dem
  Edit feststellen, welche State-Files noch belegt sind
  (`ls /tmp/opencode-<username>/issue-pipeline/*.json`, alles außerhalb
  `archive/`), und je Ticket über `sessions.find` (Agent, Verzeichnis,
  `#<N>` im Titel) prüfen, ob noch eine Session den Lauf treibt (`state`
  `active` vs. `idle`). **Ein `closing`-State, der nur auf den Owner wartet,
  ist kein laufender Lauf** („User action needed“: der State bleibt
  absichtlich in `closing` liegen, damit `/issue <N>` mit
  `RESUME closing` weiterläuft). Beleg #182: der `init`-Hinweis wartete, bis
  der Lauf `polished-recognition#330` archiviert war (2026-12-30, 18:16 CET)
  und für `#361`/`#343` keine Session gefunden wurde; gelandet in `f7f041b`.

## Issue-Status und Agenten-Erlaubnisse (2026-12-30, #184)

- **Kein `*` im Pfad einer Ausführungs-Erlaubnis.** Die Erlaubnis `python3 */issue-status.py *` für den `issue-labeler` ließ jede Datei dieses Namens zu — auch eine, die der Agent selbst unter `/tmp/opencode-*/**` anlegen darf (Edit ist dort erlaubt); damit wären seine `gh issue close`-/`gh api`-Verbote umgangen. Auch eine Regel mit Wildcard *innerhalb* des Pfads (`python3 /home/*/.config/...`) hält nicht: `/home/georg/../../tmp/opencode-georg/...` matcht und löst ins beschreibbare Verzeichnis auf (am eigenen `last_effect`-Matcher belegt). Erlaubt sind nur Formen mit festem Pfad (`$HOME/.config/...`, `~/.config/...`); ein ausgeschriebener absoluter Pfad wird abgelehnt — gewollt, der Guard-Sync zieht nach. Guard: `tests/test_issue_triage.py::test_status_sync_is_anchored_to_the_real_script`.
- **Ein Status namens `Done`, `Not planned` oder `Duplicate` schließt das Issue.** Darum schreibt `issue-status.py` sie nie; Schließen bleibt `gh issue close`, und GitHub setzt den Status selbst aus dem Schließgrund. Ein Reopen setzt den Status auf `Backlog` zurück. Der `sync` zieht nur vorwärts nach: ein Verdict-Ticket, das zurück in die Arbeit geht, muss erst das Verdict-Label verlieren, sonst zieht der nächste Sync es wieder auf `In review`.

## `sessions`-MCP: Kompaktieren und Füllungs-Schätzung (2026-12-31, #185)

- **`sessions.status` ist nach einer Kompaktierung veraltet.** Es ist die Usage der jüngsten `assistant`-Nachricht; die Kompaktierungs-Nachricht ist keine. Über `after` von `compact` entscheiden, nie über eine `status`-Lesung direkt nach einer Kompaktierung; die wahre Füllung kommt mit dem nächsten Schritt der Session.
- **Eine Kompaktierung behält einen budgetierten recent context, nicht den ganzen letzten Austausch.** Alles vor `metadata.keepID` wird zusammengefasst; die Nachrichten von `keepID` bis zur Kompaktierung kommen als Abschnitt `<recent-context>` der Zusammenfassung zurück, abgeschnitten. `keepID` kann eine User- oder eine Assistant-Nachricht sein. Kleine Reste bleiben ganz erhalten (deepseek-Smoke-Test: der letzte Austausch, 6–11K Tokens; nach einer langen Single-Step-Antwort gab die Kompaktierung fast nichts frei, −4 %); lange Reste werden auf etwa 16–18K Tokens gekürzt (drei echte GLM-Kompaktierungen). Den behaltenen Teil als ganzen Rest zu schätzen, überschätzt um etwa das Zweifache. Die Kappe der Schätzung (`RECENT_CONTEXT_BUDGET_TOKENS = 20000`) ist darum nicht einseitig: Der Server behält etwa 15000 geschätzte Tokens des letzten Turns (session-compaction-Config `keep`, konfigurierbar; etwa 60000 Zeichen); die Kappe gilt ab etwa 3 Zeichen pro Token, ein tokendichter Rest (JSON, Zahlentabellen, nicht-lateinischer Text) behält mehr — die Schätzung kann also auch zu niedrig sein, und die nächste `status`-Lesung zeigt die Wahrheit.
- **Die Gestalt des Endpunkts.** `POST /api/session/{id}/compact` verlangt einen JSON-Objekt-Body (ohne Body → 400), antwortet 200 mit einem Ack in ~10-20 ms und läuft asynchron (2.6 s bei 24-40 K Tokens). Die abschließende `idle`-Nachricht und das Session-`outcome` sagen `succeeded` auch nach einer **fehlgeschlagenen** Kompaktierung — einziges Erfolgssignal ist die `compaction`-Nachricht mit der Ack-ID und `status == "completed"`. Eine leere Session scheitert asynchron mit `Nothing to compact yet`. Auf einer beschäftigten Session wird die Kompaktierung still eingequeuet — darum verweigert das Tool beschäftigte Sessions. Eine Session kann ältere `completed`-Kompaktierungs-Nachrichten tragen: die Ack-ID abgleichen. GLM-Modelle facturieren die Zusammenfassung als `reasoning` (`tokens.output: 1`, Reasoning 1.7–3.2K) — eine aus `output` allein gelesene Zusammenfassungsgröße ist für sie falsch. Dauer: 2.6 s bei 24-40 K Tokens (deepseek-flash), 20–40 s bis zur nächsten Nachricht bei 72–197K Tokens (GLM) — daher der Default von 300 s im Tool.
- **Nur der Nachrichten-Endpunkt kappt `limit` bei 200** (darüber `HTTP 400 InvalidRequestError`; `offset`, `page`, `after` werden ignoriert, `cursor` existiert, lässt sich aber nicht mit `order` kombinieren). Die Schätzung sucht darum `keepID` in den jüngsten 200 Nachrichten; ein `keepID` außerhalb dieses Fensters bedeutet einen Rest, der länger als das Budget ist, also greift die Kappe. Der **Session**-Endpunkt ist nicht gekappt (`limit=500` lieferte am 2026-12-31 alle 224 Sessions) — `list` / `find` sehen nur die 200 jüngsten wegen der eigenen Konstante `SESSION_FETCH_LIMIT = 200` des Servers.
- **MCP-Änderungen sind nach einem Pull nicht live.** Die MCP-Server-Prozesse werden einmal pro opencode-Server gestartet und von allen Sessions geteilt, auch von neuen. Ein geändertes Skript wird erst gesehen, nachdem der Server seine MCP-Server neu verbunden hat (normalerweise der Service-Restart). Auf elite beherbergt der dauerhafte `opencode.service` die Agenten-Sessions — ein Restart beendet sie.
- **Ein unterbrochener Assistant-Schritt hat keine `tokens`.** `finish: "error"` / `error.type: "aborted"` liefert eine `assistant`-Nachricht ohne `tokens`; dazu können viele `shell`-/`idle`-Nachrichten den letzten fertigen Schritt aus den jüngsten 5 Nachrichten drängen. `latest_step()` sucht darum 5 → 50 → 200 Nachrichten weit (belegt an `ses_d3c7c8037ffe7ohTtEVcnZJbkM` auf elite: mit 5 Nachrichten `tokens: 0, percent: 0.0, last_step: null`, echt 134 900/1 000 000 = 13,5 % laut `/api/experimental/session/{id}/context/usage`). Ein stilles 0 % ist gefährlicher als `null` — der Orchestrator hielte die Session für frisch.
- **`/api/model` listet nur verfügbare Modelle.** Sessions auf stillgelegten IDs (`cortecs/glm-5.2`, `deepseek/deepseek-v4-flash`, `opencode/kimi-k2.5-free`, …) bekommen `limit/percent/headroom: null` (elite 2027-01-02: 69 von 241 Sessions). Der Fallback liest `~/.cache/opencode/models.json` (models.dev-Cache; `OPENCODE_MODELS_FILE` überschreibt den Pfad für Tests) nur für fehlende `(provider, model)`-Paare — `/api/model` gewinnt bei Konflikt. 66 der 69 ließen sich so auflösen; 3 × `cortecs/deepseek-v4-flash` fehlen auch im Cache und bleiben `null`.
- **Worktrees teilen sich die Stash-Ref.** Rot-Checks in parallelen Worktrees müssen den `HEAD`-Text hinein- und zurücktauschen (prüfsummen-geprüft), nicht `git stash` verwenden.
- **`python3 -m unittest tests.test_session_context_mcp` scheitert mit `ModuleNotFoundError`** (der Test importiert sein Mock-Sibling); diese Tests laufen nur per `discover -s tests` — dem dokumentierten Befehl.
