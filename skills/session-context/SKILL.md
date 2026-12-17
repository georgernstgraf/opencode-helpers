---
name: session-context
description: >-
  Read-only OpenCode session telemetry MCP server (`sessions`): context fill
  (tokens, limit, percent, headroom) and API usage/cost per session, so an
  orchestrator can reuse a healthy subagent session or start a fresh one.
  Used by the issue pipeline; hidden because the MCP tools are called directly.
metadata: { "opencode/autoinvoke": false }
---

# Session Context

Read-only MCP server that reports how full an OpenCode session's context is and
what it has cost so far. It is a **data source only**: no thresholds, no reuse
verdicts and no session mutations live here — the calling skill owns the
policy.

## Architecture

`scripts/opencode-session-context` is a Python 3 stdlib-only MCP stdio server
(newline-delimited JSON-RPC, MCP 2024-11-05), registered as the `sessions` MCP
server. In Code Mode the tools are `tools.sessions.status`,
`tools.sessions.list`, `tools.sessions.find`.

It talks to the local OpenCode v2 API:

- Service discovery: `~/.local/state/opencode/service.json` (`url`, `password`);
  `OPENCODE_SERVICE_FILE` overrides the file path, `OPENCODE_PASSWORD` overrides
  the password. A `0.0.0.0` host in the service URL is normalized to
  `127.0.0.1`; auth is HTTP Basic (`opencode:<password>`).
- `GET /api/session` / `/api/session/{id}` — metadata, model, state, cumulative
  tokens and cost.
- `GET /api/session/active` — currently running sessions.
- `GET /api/session/{id}/message?limit=5&order=desc` — latest finished
  assistant step with token usage (lighter than the full `/context` payload).
- `GET /api/model` — model `limit.context`, cached in the MCP process.

## Tools

| Tool | Arguments | Returns |
|---|---|---|
| `status` | `session_id` (required) | one session's telemetry; `{found: false}` when missing |
| `list` | `agent`, `directory`, `title_contains`, `parent_id`, `exclude`, `limit` | newest-first sessions with telemetry |
| `find` | same as `list`, but at least one of `agent`/`directory`/`title_contains`/`parent_id` is required | candidates for rediscovery after a resume |

`directory` matches the session directory or a parent directory;
`title_contains` is a case-insensitive substring; `exclude` omits session IDs;
`limit` is 1–50 (default 10).

Each session object:

```json
{
  "found": true,
  "id": "ses_...",
  "title": "Plan Issue #123",
  "agent": "issue-planner",
  "model": {"provider": "deepseek", "id": "deepseek-flash", "variant": "default"},
  "directory": "/path/to/repo",
  "parent_id": "ses_...",
  "state": "idle",
  "outcome": "succeeded",
  "updated_ms": 1797488804967,
  "context": {
    "tokens": 405034,
    "prompt_tokens": 404802,
    "limit": 1048576,
    "percent": 38.6,
    "headroom": 643542
  },
  "last_step": {
    "input": 194, "output": 232, "reasoning": 328,
    "cache": {"read": 404608, "write": 0}, "cost": 0.0015
  },
  "cumulative": {
    "cost": 0.1168,
    "tokens": {"input": 215116, "output": 57265, "reasoning": 25105,
               "cache": {"read": 12136704, "write": 0}}
  }
}
```

Definitions:

- `context.tokens` = last finished assistant step: `input + cache.read +
  cache.write + output` (the prompt the model saw plus what it produced — an
  estimate of the next prompt size). `prompt_tokens` is the same without
  `output`.
- `context.percent` = `tokens / limit * 100`, rounded to one decimal; `null`
  when the model limit is unknown.
- `state` is `active` while the session is running, otherwise `idle`.
- Cost fields are OpenCode's reported values (provider pricing may be zero on
  subscription/flat-rate plans).

## Registration

Add the server to the host's `~/.config/opencode/opencode.json` (host-local
path, no secrets in this repo):

```json
"mcp": {
  "servers": {
    "sessions": {
      "type": "local",
      "command": [
        "python3",
        "/home/georg/repos/georgernstgraf/opencode-helpers/skills/session-context/scripts/opencode-session-context"
      ]
    }
  }
}
```

## Done when

- [ ] The caller read context and cost fields as data only; no reuse decision
      was inferred from a field that does not exist (there is no verdict).
- [ ] Fresh vs reused session decisions were made by the calling skill's own
      policy (for the issue pipeline: `issue-pipeline`).
