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
  `limit` must be 1–200 and `order` `asc` or `desc`; anything else is a 400.
- `POST /api/session/{id}/compact` with the JSON body `{}` — triggers a
  compaction; used by the `compact` tool only.
- `GET /api/model` — model `limit.context`, cached in the MCP process.

## Tools

| Tool | Arguments | Returns |
|---|---|---|
| `status` | `session_id` (required) | one session's telemetry; `{found: false}` when missing |
| `list` | `agent`, `directory`, `title_contains`, `parent_id`, `exclude`, `limit` | newest-first sessions with telemetry |
| `find` | same as `list`, but at least one of `agent`/`directory`/`title_contains`/`parent_id` is required | candidates for rediscovery after a resume |
| `compact` | `session_id` (required), `timeout_seconds` (1–600, default 120) | outcome of one compaction plus a labelled estimate of the new fill |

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
   messages from earlier runs.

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
    "inputs": {"first_prompt_tokens": 12285, "summary_tokens": 289, "kept_turn_tokens": 1865}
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
compaction keeps the last user/assistant exchange and summarizes everything
older, so:

    after.tokens = first_prompt_tokens + summary_tokens + kept_turn_tokens

- `first_prompt_tokens` — prompt of the session's first assistant step, a
  per-session stand-in for the fixed overhead (system prompt, tools).
- `summary_tokens` — `compaction.tokens.output`.
- `kept_turn_tokens` — `before.tokens` minus the context of the last assistant
  step older than the message `metadata.keepID` names. Without a usable
  `keepID` (missing, or outside the newest 200 messages) nothing counts as
  freed: the first prompt stands in for that step, which gives
  `before.tokens + summary_tokens` whenever the context is not smaller than
  the first prompt.

The three inputs are reported so the caller can judge the number. A compaction
right after a long turn frees little or nothing — the estimate can be higher
than `before.tokens`. Never read `after.tokens` as the measured fill; the
first `status` call after another step is.

Call `compact` only on a session the caller may change: from then on the
session's model sees the summary instead of the older messages.

## Measured limits

Against OpenCode v2.7.0 (2026-12-31):

- The message endpoint caps `limit` at 200; above it the API answers
  `HTTP 400 InvalidRequestError`. `order` must be `asc` or `desc`. The session
  list has no such cap (`limit=1000` is accepted).
- The estimate looks for the kept turn in the newest 200 messages. When the
  last turn alone is longer than that window, `metadata.keepID` is outside it;
  the tool cannot find the step before the kept exchange and falls back to the
  conservative estimate (nothing counted as freed).
- `list` and `find` see only the 200 newest sessions of the host. That is the
  server's own `SESSION_FETCH_LIMIT` (pre-existing), not an API cap; older
  sessions are invisible to both tools.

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
