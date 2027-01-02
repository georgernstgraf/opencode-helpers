---
name: session-context
description: >-
  OpenCode session telemetry MCP server (`sessions`): context fill (tokens,
  limit, percent, headroom) and API usage/cost per session, so an orchestrator
  can reuse a healthy subagent session, start a fresh one or compact one.
  status, list and find only read; compact is the mutating tool. Used by the
  issue pipeline; hidden because the MCP tools are called directly.
metadata: { "opencode/autoinvoke": false }
---

# Session Context

MCP server that reports how full an OpenCode session's context is and what it
has cost so far — and, on request, compacts a session. `status`, `list` and
`find` only read; `compact` is the **only mutating tool**. No thresholds and
no reuse verdicts live here — the calling skill owns the policy.

## Architecture

`scripts/opencode-session-context` is a Python 3 stdlib-only MCP stdio server
(newline-delimited JSON-RPC, MCP 2024-11-05), registered as the `sessions` MCP
server. In Code Mode the tools are `tools.sessions.status`,
`tools.sessions.list`, `tools.sessions.find`, `tools.sessions.compact`.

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
  An interrupted/failed assistant step carries no `tokens`, and trailing
  shell/idle messages can push the last finished step out of that window, so
  the search widens to `limit=50` then `limit=200` before reporting no step
  (a session with a real fill must never be reported as 0 %).
  `limit` must be 1–200 and `order` `asc` or `desc`; anything else is a 400.
- `POST /api/session/{id}/compact` with the JSON body `{}` — triggers a
  compaction; used by the `compact` tool only.
- `GET /api/model` — model `limit.context`, cached in the MCP process. It
  lists only currently available models, so `~/.cache/opencode/models.json`
  (OpenCode's models.dev cache; `OPENCODE_MODELS_FILE` overrides the path) fills
  in missing `(provider, model)` limits for retired model IDs without
  overriding `/api/model`. Still-unknown models yield `percent: null`.

## Tools

| Tool | Arguments | Returns |
|---|---|---|
| `status` | `session_id` (required) | one session's telemetry; `{found: false}` when missing |
| `list` | `agent`, `directory`, `title_contains`, `parent_id`, `exclude`, `limit` | newest-first sessions with telemetry |
| `find` | same as `list`, but at least one of `agent`/`directory`/`title_contains`/`parent_id` is required | candidates for rediscovery after a resume |
| `compact` | `session_id` (required), `timeout_seconds` (1–600, default 300) | outcome of one compaction plus a labelled estimate of the new fill |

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

## Compaction

`compact` is the server's only mutating tool: it triggers a real compaction of
the session. Flow:

1. Missing `session_id` → JSON-RPC error -32602. Unknown session →
   `status: "not_found"`, nothing is sent.
2. Session in `/api/session/active` → `status: "busy"`, **nothing is sent**.
   The server would queue the compaction behind the running turn and
   acknowledge it like an immediate one — nothing in the response says so.
3. Otherwise the tool reads the pre-compaction fill, POSTs `{}`, and polls the
   stored compaction message every second (the first poll immediately) until
   it is `completed` or `failed`, or until `timeout_seconds` pass. The message
   is matched by the id in the POST ack — a session may hold older compaction
   messages from earlier runs. Two failed polls in a row are tolerated; the
   third ends the wait as a `timeout` that says so.

How long a compaction takes, measured: 2.6 s at 24–40K tokens
(deepseek-flash), 20–40 s until the next message at 72–197K tokens (GLM).
Allow `timeout_seconds` up to 600 for sessions of several hundred thousand
tokens.

Result of a completed compaction (`before`, `compaction` and `after` are
`null` where they do not apply):

```json
{
  "found": true,
  "session_id": "ses_...",
  "status": "completed",
  "before": {"tokens": 14152, "limit": 1048576, "percent": 1.3, "headroom": 1034424},
  "compaction": {
    "id": "msg_...", "state": "completed", "seconds": 2.06,
    "tokens": {"input": 642, "cache_read": 14080, "output": 289},
    "cost": 0.00031193999999999997, "error": null
  },
  "after": {
    "tokens": 14439, "limit": 1048576, "percent": 1.4, "headroom": 1034137,
    "estimated": true,
    "capped": false,
    "inputs": {"first_prompt_tokens": 12285, "summary_tokens": 289,
               "kept_turn_tokens": 1865, "recent_budget_tokens": 20000}
  },
  "after_unavailable": null,
  "status_stale_until_next_step": true
}
```

- `status` is `completed`, `failed`, `timeout`, `busy` or `not_found`;
  `found` is `false` only for `not_found`.
- `before` is the context fill of the latest finished assistant step — the
  same numbers as `status.context`; `null` without a finished step.
- `compaction` is what was last seen of the compaction message. `state` is
  `running`, `completed` or `failed` (`unknown` without a status);
  `seconds` is the wall-clock time from the POST until that state was seen,
  with a poll resolution of one second; `tokens` and `cost` are the usage of
  the summarizing call itself and exist once it completed. For `failed`,
  `error` carries the server's `{type, message}` verbatim. For `timeout` it is
  the last state seen, or `null` when the message never appeared. It is `null`
  for `busy` and `not_found`.
- A `timeout` after three failed polls in a row keeps the compaction block:
  `state` is what was last seen (`null` when nothing was) and `error` is
  `{"type": "poll read failed", "message": …}`. The compaction was triggered
  all the same; its outcome is unknown.
- `after` exists only for `completed`, and only when the session's latest
  finished assistant step and its first one could be read.
- `after_unavailable` says why a `completed` compaction has no estimate; it is
  `null` whenever `after` is given or the status is not `completed`. Reasons:
  `no finished assistant step`, `no finished assistant step among the first
  10 messages`, or `estimate read failed: …` when one of the two message
  reads behind the estimate fails. The compaction is over by then and stays
  reported; each read gets one attempt, no retry.
- `limit`, `percent` and `headroom` of `before` and `after` follow the
  `status` conventions (`null` for an unknown model limit).

**`status` is stale after a compaction.** `context.tokens` is the usage of the
newest `assistant` message, and the compaction message is not one: right after
a completed compaction `status` still reports the pre-compaction fill, hence
`status_stale_until_next_step: true`. The first true reading arrives with the
session's next assistant step.

**`after` is an estimate, not a measurement** (`estimated: true`). The
compaction replaces the older messages by a summary and keeps a budgeted tail
of the last turn, so:

    after.tokens = first_prompt_tokens + summary_tokens + kept_turn_tokens

- `first_prompt_tokens` — prompt of the session's first assistant step, a
  per-session stand-in for the fixed overhead (system prompt, tools).
- `summary_tokens` — `compaction.tokens.output + tokens.reasoning`; some
  providers (GLM) bill the summary as reasoning.
- `kept_turn_tokens` — what the last turn added to the context: `before.tokens`
  minus the context of the last assistant step older than the message
  `metadata.keepID` names, cut at the budget. Without an assistant step older
  than `keepID` the first prompt stands in for it.
- `recent_budget_tokens` — the cap on the kept turn, 20000.
- `capped` — `true` when the budget counted in full: the turn is longer than
  the budget, or `keepID` is missing or not among the newest 200 messages, so
  the tail is longer than the tool can see.

The inputs are reported so the caller can judge the number. Never read
`after.tokens` as the measured fill; the first `status` call after another
step is.

Call `compact` only on a session the caller may change: from then on the
session's model sees the summary and the budgeted tail instead of the older
messages.

## Measured limits

Against OpenCode v2.7.0 (2026-12-31):

- The message endpoint answers `{data, cursor: {previous, next}}` and caps
  `limit` at 200; above it the API answers `HTTP 400 InvalidRequestError`.
  `order` must be `asc` or `desc`. The session list has no such cap
  (`limit=1000` is accepted).
- `cursor` cannot be combined with `order` (400 `InvalidCursorError`). Older
  pages were not reachable in one try — unverified; the tool reads the newest
  200 messages only.
- The estimate looks for the kept turn in the newest 200 messages. When the
  last turn alone is longer than that window, `metadata.keepID` is outside it
  and the budget counts in full (`capped: true`).
- The tail a compaction retains is budgeted: the summary is a checkpoint with
  a `<recent-context>` section that renders the messages from `keepID` up to
  the compaction, truncated. Three measured GLM compactions retained about
  16–18K tokens each, whatever the tail's size (58–60K). The server keeps
  about 15000 estimated tokens (`keep`, configurable; about 60000
  characters); the cap of 20000 sits above the measured values and holds
  from about 3 characters per token on. A token-dense tail (JSON, number
  tables, non-Latin text) retains more than the cap, so the estimate can
  also be too low — the next `status` read shows the truth.
- `list` and `find` see only the 200 newest sessions of the host. That is the
  server's own `SESSION_FETCH_LIMIT` (pre-existing), not an API cap; older
  sessions are invisible to both tools.
- The tool is visible to sessions only after the opencode server reconnected
  its MCP servers (the MCP processes are long-lived and shared by all
  sessions). A session whose catalog lacks `tools.sessions.compact` runs an
  older server process.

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
- [ ] `compact` was called on a session the caller may change, and a `busy`
      result was taken as "nothing happened".
- [ ] After a completed compaction the fill was taken from `after.tokens` as
      an estimate, not from `status`, until the session's next step.
