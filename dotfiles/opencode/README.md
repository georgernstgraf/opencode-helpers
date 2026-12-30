# Fleet-wide opencode config

One uniform opencode config for every fleet host, versioned here. A
`git pull` in the local clone puts config changes in place at the next
fresh opencode process — no per-host edits, ever.

## Pattern

```
~/.config/opencode/opencode.jsonc  ->  $REPO/dotfiles/opencode/fleet.jsonc
```

Identical symlink target on every host (same pattern as
`~/.config/opencode/AGENTS.md` -> `AGENTS.global.md`). Cutover is one
command per host:

```bash
bash "$HOME/repos/georgernstgraf/opencode-helpers/dotfiles/opencode/link.sh"
```

`link.sh` is idempotent: it moves any real `opencode.json`/`opencode.jsonc`
to `.bak-<stamp>` (so exactly one config source remains) and creates the
symlink. Verify with `opencode mcp list` — expect `deepseek connected` and
`sessions connected`. Running TUIs need a restart to pick up changes.

## What fleet.jsonc carries

- `model: opencode-go/deepseek-v4.1-flash`, `plan`/`build` agents on
  `deepseek/deepseek-flash#high` (think's deliberate policy, promoted to fleet
  default, #181)
- `permissions` allow-all
- `update: disable` — no in-TUI upgrades on service hosts (session-scope
  orphan risk); upgrade only via `systemctl --user restart opencode.service`
- MCP servers `deepseek` and `sessions` (both repo-path commands with
  `{env:HOME}` so any fleet user works: `georg`, `grafg` on kik)

## Secrets policy (repo is PUBLIC)

Nothing secret may enter this directory: no API keys, no passwords, no
`.cred`/`.key` file contents. The config references credential files by
path only; each host provisions them locally:

- `~/.config/opencode/deepseek.key`
- `~/.config/opencode/searxng.cred`
- provider credentials in the opencode credential store / `auth.json`

Guard test: `tests/test_fleet_config.py`.

## Host status

| Host | User | State |
|------|------|-------|
| think | georg | cut over (#181) |
| elite | georg | cut over (#181) |
| claw | georg | cut over (#181) |
| gregor | georg | cut over after opencode upgrade (#181); pre-fleet config (legacy searxng MCP, inline LiteLLM keys) retired to `.bak` |
| kik | grafg | cut over via jump host (#181, school-LAN-only ssh) |
| dell | georg | open — host offline during rollout |
| swift | — | open — Windows/NSSM, config path to verify |
| murl, tik, pixel10a | — | no opencode config |

Host-specific needs (e.g. local Qwen/LiteLLM on gregor's GPU) belong in a
**project-level** `opencode.json` inside the project that needs them —
never in the fleet file.
