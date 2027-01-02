"""Tests for the sessions MCP server (skills/session-context).

Hermetic: an in-process mock of the local OpenCode v2 API answers the HTTP
calls; no live server and no network beyond loopback are touched.
"""

import importlib.machinery
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import session_context_mock as mock_api

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "skills" / "session-context" / "scripts" / "opencode-session-context"


def load_server():
    """The server as an importable module (the script has no .py extension)."""
    loader = importlib.machinery.SourceFileLoader("opencode_session_context", str(SERVER))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class ServerCase(unittest.TestCase):
    """Drives the server over stdio: one process, one JSON-RPC message list."""

    def _call(self, messages, service_url, service_file=None, models_file=None):
        payload = "\n".join(json.dumps(m) for m in messages) + "\n"
        env = dict(os.environ)
        # Hermetic by default: never read the host's models.dev cache unless a
        # test supplies its own fixture.
        env["OPENCODE_MODELS_FILE"] = models_file or "/nonexistent/models.json"
        if service_file is not None:
            env["OPENCODE_SERVICE_FILE"] = service_file
        else:
            tmp = tempfile.NamedTemporaryFile(
                "w", suffix=".json", delete=False, encoding="utf-8"
            )
            self.addCleanup(os.unlink, tmp.name)
            json.dump({"url": service_url, "password": "secret"}, tmp)
            tmp.close()
            env["OPENCODE_SERVICE_FILE"] = tmp.name
        proc = subprocess.run(
            [sys.executable, str(SERVER)],
            input=payload,
            capture_output=True,
            text=True,
            timeout=60,
            env=env,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]

    def _tool(self, mock, name, arguments):
        """The payload of one tools/call against the mock."""
        out = self._call(
            [{
                "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": name, "arguments": arguments},
            }],
            mock.url,
        )
        self.assertIn("result", out[0], out[0])
        return json.loads(out[0]["result"]["content"][0]["text"])


class SessionContextMcpTest(ServerCase):
    def _fixture(self):
        sessions = [
            mock_api.session("ses_planner", "issue-planner", "Plan Issue #7",
                             updated=3000, parent_id="ses_parent",
                             tokens={"input": 50000, "output": 9000,
                                     "reasoning": 3000,
                                     "cache": {"read": 200000, "write": 0}}),
            mock_api.session("ses_worker", "issue-worker", "Implement Issue #7",
                             updated=2000, directory="/repos/demo/sub"),
            mock_api.session("ses_reviewer", "issue-reviewer", "Frage-Sieb Issue #7",
                             updated=1000, cost=0.5),
            mock_api.session("ses_other", "other-agent", "Unrelated",
                             updated=500, directory="/repos/other"),
        ]
        active = {"ses_worker": {"type": "running"}}
        messages = {
            "ses_planner": [
                {"type": "assistant", "content": []},  # in-progress: no tokens yet
                mock_api.assistant_step(1000, 49000, 200, cost=0.002),
            ],
            "ses_worker": [mock_api.assistant_step(100, 100, 50)],
        }
        models = [
            {"id": "deepseek-flash", "providerID": "deepseek",
             "limit": {"context": 100000, "output": 10000}},
            {"id": "glm-5.4", "providerID": "zai-coding-plan",
             "limit": {"context": 200000}},
        ]
        mock = mock_api.MockOpenCode(
            sessions=sessions, active=active, messages=messages, models=models
        ).start()
        self.addCleanup(mock.stop)
        return mock


    def test_protocol_initialize_and_tools_list(self):
        out = self._call(
            [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
            ],
            "http://127.0.0.1:1",
        )
        by_id = {m["id"]: m for m in out}
        self.assertEqual(by_id[1]["result"]["serverInfo"]["name"], "sessions")
        self.assertEqual(by_id[1]["result"]["serverInfo"]["version"], "1.1.0")
        names = [t["name"] for t in by_id[2]["result"]["tools"]]
        self.assertEqual(names, ["status", "list", "find", "compact"])
        status_schema = by_id[2]["result"]["tools"][0]["inputSchema"]
        self.assertIn("session_id", status_schema["properties"])
        compact_schema = by_id[2]["result"]["tools"][3]["inputSchema"]
        self.assertEqual(compact_schema["required"], ["session_id"])
        timeout = compact_schema["properties"]["timeout_seconds"]
        self.assertEqual(
            (timeout["minimum"], timeout["maximum"], timeout["default"]),
            (1, 600, 300),
        )

    def test_status_reports_fill_cost_and_uses_service_file(self):
        mock = self._fixture()
        # 0.0.0.0 in the service file is normalized to 127.0.0.1.
        service_url = "http://0.0.0.0:{}".format(mock.port)
        out = self._call(
            [{
                "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": "status",
                           "arguments": {"session_id": "ses_planner"}},
            }],
            service_url,
        )
        payload = json.loads(out[0]["result"]["content"][0]["text"])
        self.assertTrue(payload["found"])
        self.assertEqual(payload["agent"], "issue-planner")
        self.assertEqual(payload["state"], "idle")
        self.assertEqual(payload["model"]["provider"], "deepseek")
        self.assertEqual(payload["context"]["tokens"], 50200)
        self.assertEqual(payload["context"]["prompt_tokens"], 50000)
        self.assertEqual(payload["context"]["limit"], 100000)
        self.assertEqual(payload["context"]["percent"], 50.2)
        self.assertEqual(payload["context"]["headroom"], 49800)
        self.assertEqual(payload["last_step"]["output"], 200)
        self.assertEqual(payload["cumulative"]["tokens"]["input"], 50000)
        self.assertEqual(payload["cumulative"]["cost"], 0.01)
        self.assertNotIn("verdict", payload)
        self.assertNotIn("threshold", payload)
        auth = [r["authorization"] for r in mock.requests if r["authorization"]]
        self.assertTrue(auth and auth[0].startswith("Basic "))

    def test_status_missing_session_returns_found_false(self):
        mock = self._fixture()
        self.addCleanup(mock.stop)
        out = self._call(
            [{
                "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": "status",
                           "arguments": {"session_id": "ses_absent"}},
            }],
            mock.url,
        )
        payload = json.loads(out[0]["result"]["content"][0]["text"])
        self.assertEqual(payload, {"found": False, "session_id": "ses_absent"})

    def test_list_filters_and_marks_active_sessions(self):
        mock = self._fixture()
        self.addCleanup(mock.stop)
        out = self._call(
            [{
                "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": "list",
                           "arguments": {"directory": "/repos/demo"}},
            }],
            mock.url,
        )
        payload = json.loads(out[0]["result"]["content"][0]["text"])
        ids = [s["id"] for s in payload["sessions"]]
        # /repos/demo/sub belongs to /repos/demo; newest first.
        self.assertEqual(ids, ["ses_planner", "ses_worker", "ses_reviewer"])
        by_id = {s["id"]: s for s in payload["sessions"]}
        self.assertEqual(by_id["ses_worker"]["state"], "active")
        # ses_worker's model step has 100+100+0+50 = 250 tokens -> 0.3 %.
        self.assertEqual(by_id["ses_worker"]["context"]["tokens"], 250)
        self.assertEqual(payload["total_matches"], 3)

    def test_list_agent_and_title_filters(self):
        mock = self._fixture()
        self.addCleanup(mock.stop)
        out = self._call(
            [{
                "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": "list",
                           "arguments": {"agent": "issue-reviewer",
                                         "title_contains": "#7"}},
            }],
            mock.url,
        )
        payload = json.loads(out[0]["result"]["content"][0]["text"])
        self.assertEqual([s["id"] for s in payload["sessions"]], ["ses_reviewer"])

    def test_find_requires_a_selector_and_honors_exclude(self):
        mock = self._fixture()
        self.addCleanup(mock.stop)
        out = self._call(
            [
                {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                 "params": {"name": "find", "arguments": {}}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                 "params": {"name": "find",
                            "arguments": {"agent": "issue-planner",
                                          "exclude": ["ses_planner"]}}},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                 "params": {"name": "find",
                            "arguments": {"title_contains": "Issue #7",
                                          "exclude": "ses_planner"}}},
            ],
            mock.url,
        )
        by_id = {m["id"]: m for m in out}
        self.assertIn("error", by_id[1])
        self.assertEqual(
            json.loads(by_id[2]["result"]["content"][0]["text"])["candidates"], []
        )
        candidates = json.loads(by_id[3]["result"]["content"][0]["text"])["candidates"]
        self.assertEqual([c["id"] for c in candidates][:2],
                         ["ses_worker", "ses_reviewer"])

    def test_unknown_model_limit_yields_null_percent(self):
        mock = self._fixture()
        self.addCleanup(mock.stop)
        mock.models = []
        out = self._call(
            [{
                "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": "status",
                           "arguments": {"session_id": "ses_planner"}},
            }],
            mock.url,
        )
        payload = json.loads(out[0]["result"]["content"][0]["text"])
        self.assertIsNone(payload["context"]["percent"])
        self.assertIsNone(payload["context"]["limit"])
        self.assertIsNone(payload["context"]["headroom"])

    def _models_file(self, data):
        tmp = tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False, encoding="utf-8"
        )
        self.addCleanup(os.unlink, tmp.name)
        json.dump(data, tmp)
        tmp.close()
        return tmp.name

    def test_retired_model_limit_falls_back_to_models_cache(self):
        mock = self._fixture()
        self.addCleanup(mock.stop)
        mock.models = []
        models_file = self._models_file({
            "deepseek": {"models": {
                "deepseek-flash": {"limit": {"context": 100000}},
            }},
        })
        out = self._call(
            [{
                "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": "status",
                           "arguments": {"session_id": "ses_planner"}},
            }],
            mock.url,
            models_file=models_file,
        )
        payload = json.loads(out[0]["result"]["content"][0]["text"])
        self.assertEqual(payload["context"]["limit"], 100000)
        self.assertEqual(payload["context"]["percent"], 50.2)
        self.assertEqual(payload["context"]["headroom"], 49800)

    def test_api_model_limit_wins_over_models_cache(self):
        mock = self._fixture()
        self.addCleanup(mock.stop)
        models_file = self._models_file({
            "deepseek": {"models": {
                "deepseek-flash": {"limit": {"context": 200000}},
            }},
        })
        out = self._call(
            [{
                "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": "status",
                           "arguments": {"session_id": "ses_planner"}},
            }],
            mock.url,
            models_file=models_file,
        )
        payload = json.loads(out[0]["result"]["content"][0]["text"])
        self.assertEqual(payload["context"]["limit"], 100000)
        self.assertEqual(payload["context"]["percent"], 50.2)

    def test_fill_survives_an_interrupted_step_and_trailing_messages(self):
        mock = self._fixture()
        self.addCleanup(mock.stop)
        mock.messages["ses_planner"] = [
            mock_api.assistant_step(1000, 49000, 200, cost=0.002),
            {"type": "assistant", "content": [],
             "finish": "error", "error": {"type": "aborted"}},
            {"type": "idle", "outcome": "interrupted"},
            {"type": "shell"}, {"type": "shell"},
            {"type": "idle", "outcome": "failed"},
        ]
        out = self._call(
            [{
                "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": "status",
                           "arguments": {"session_id": "ses_planner"}},
            }],
            mock.url,
        )
        payload = json.loads(out[0]["result"]["content"][0]["text"])
        self.assertEqual(payload["context"]["tokens"], 50200)
        self.assertEqual(payload["context"]["percent"], 50.2)
        self.assertEqual(payload["last_step"]["output"], 200)
        reads = [
            int(r["query"]["limit"][-1]) for r in mock.requests
            if r["path"] == "/api/session/ses_planner/message"
        ]
        self.assertEqual(reads[:2], [5, 50])

    def test_missing_service_file_surfaces_an_error(self):
        out = self._call(
            [{
                "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": "status",
                           "arguments": {"session_id": "ses_planner"}},
            }],
            "http://127.0.0.1:1",
            service_file="/nonexistent/service.json",
        )
        self.assertIn("error", out[0])
        self.assertIn("service file", out[0]["error"]["message"])


class CompactToolTest(ServerCase):
    """The compact tool: POST, polling, result shape and the fill estimate."""

    def _three_turns(self):
        """Three exchanges; every number is chosen to be checkable by hand.

        Assistant steps carry input + cache.read + cache.write + output:
          msg_a1  800 + 0 + 11700 + 100  -> first prompt 12500
          msg_a2  100 + 12900 + 0 + 900  -> context 13900, the step before the
                                            kept exchange (keepID = msg_u3)
          msg_a3  200 + 14800 + 0 + 500  -> context 15500, the latest step
        so the kept exchange counts for 15500 - 13900 = 1600 tokens.
        """
        return [
            mock_api.message("msg_u1", "user"),
            mock_api.assistant_step(800, 0, 100, cache_write=11700, message_id="msg_a1"),
            mock_api.message("msg_u2", "user"),
            mock_api.assistant_step(100, 12900, 900, message_id="msg_a2"),
            mock_api.message("msg_u3", "user"),
            mock_api.assistant_step(200, 14800, 500, message_id="msg_a3"),
        ]

    def _mock(self, sessions, messages, active=None, compactions=None, models=None):
        mock = mock_api.MockOpenCode(
            sessions=sessions,
            active=active,
            messages=messages,
            models=models if models is not None else [
                {"id": "deepseek-flash", "providerID": "deepseek",
                 "limit": {"context": 100000, "output": 10000}},
            ],
            compactions=compactions,
        ).start()
        self.addCleanup(mock.stop)
        return mock

    def _new_compaction(self, **overrides):
        """A compaction script for msg_c9; the numbers of the three-turn fixture."""
        options = {"output": 344, "cache_read": 14800,
                   "cost": 0.000421842, "keep_id": "msg_u3"}
        options.update(overrides)
        return mock_api.compaction_script("msg_c9", **options)

    def _message_reads(self, mock, session_id=None):
        """(order, limit) of every message window the server asked for —
        for one session only when its id is given."""
        return [
            (request["query"]["order"][0], request["query"]["limit"][0])
            for request in mock.requests
            if request["path"].endswith("/message")
            and (session_id is None or request["path"] == "/api/session/{}/message".format(session_id))
        ]

    def test_completed_reports_before_compaction_and_the_estimate(self):
        mock = self._mock(
            sessions=[mock_api.session("ses_multi", "issue-planner", "Three turns", 3000)],
            messages={"ses_multi": self._three_turns()},
            compactions={"ses_multi": self._new_compaction(states=["running", "completed"])},
        )
        payload = self._tool(mock, "compact", {"session_id": "ses_multi"})
        seconds = payload["compaction"].pop("seconds")
        # Seen `running` on the first poll, `completed` one poll later.
        self.assertGreaterEqual(seconds, 1.0)
        self.assertLess(seconds, 30)
        self.assertEqual(payload, {
            "found": True,
            "session_id": "ses_multi",
            "status": "completed",
            "before": {"tokens": 15500, "limit": 100000, "percent": 15.5,
                       "headroom": 84500},
            "compaction": {
                "id": "msg_c9",
                "state": "completed",
                "tokens": {"input": 635, "cache_read": 14800, "output": 344},
                "cost": 0.000421842,
                "error": None,
            },
            # 12500 (first prompt) + 344 (summary) + 1600 (kept turn, below
            # the budget) = 14444
            "after": {
                "tokens": 14444, "limit": 100000, "percent": 14.4, "headroom": 85556,
                "estimated": True,
                "capped": False,
                "inputs": {"first_prompt_tokens": 12500, "summary_tokens": 344,
                           "kept_turn_tokens": 1600,
                           "recent_budget_tokens": 20000},
            },
            "after_unavailable": None,
            "status_stale_until_next_step": True,
        })
        self.assertEqual(len(mock.posts), 1)
        post = mock.posts[0]
        self.assertEqual(post["path"], "/api/session/ses_multi/compact")
        self.assertEqual(json.loads(post["body"]), {})
        self.assertTrue(post["authorization"].startswith("Basic "))
        self.assertTrue(post["content_type"].startswith("application/json"))
        reads = self._message_reads(mock)
        self.assertIn(("desc", "5"), reads)     # the pre-compaction fill
        self.assertIn(("desc", "50"), reads)    # the polls for the new message
        self.assertIn(("asc", "10"), reads)     # the first prompt
        self.assertIn(("desc", "200"), reads)   # the widest window the API allows

    def test_single_turn_session_estimates_context_plus_summary(self):
        mock = self._mock(
            sessions=[mock_api.session("ses_once", "issue-planner", "One turn", 3000)],
            messages={"ses_once": [
                mock_api.message("msg_u1", "user"),
                # first prompt 700 + 0 + 12300 = 13000, answer 400
                mock_api.assistant_step(700, 0, 400, cache_write=12300, message_id="msg_a1"),
            ]},
            compactions={"ses_once": self._new_compaction(keep_id="msg_u1")},
        )
        payload = self._tool(mock, "compact", {"session_id": "ses_once"})
        self.assertEqual(payload["status"], "completed")
        self.assertEqual(payload["before"]["tokens"], 13400)
        # No step is older than the kept exchange: the first prompt stands in
        # for it, and the 400-token answer stays below the budget.
        self.assertEqual(payload["after"], {
            "tokens": 13744, "limit": 100000, "percent": 13.7, "headroom": 86256,
            "estimated": True,
            "capped": False,
            "inputs": {"first_prompt_tokens": 13000, "summary_tokens": 344,
                       "kept_turn_tokens": 400, "recent_budget_tokens": 20000},
        })

    def test_missing_keep_id_counts_the_budget_in_full(self):
        """Without a usable keepID the tail is longer than the window shows:
        the budget counts in full, not what the window would suggest."""
        turns = self._three_turns()
        mock = self._mock(
            sessions=[mock_api.session("ses_nokeep", "issue-planner", "No keepID", 3000),
                      mock_api.session("ses_orphan", "issue-planner", "Orphan keepID", 2000)],
            messages={"ses_nokeep": list(turns), "ses_orphan": list(turns)},
            compactions={
                # metadata without keepID / a keepID that names no stored message
                "ses_nokeep": self._new_compaction(keep_id=None),
                "ses_orphan": self._new_compaction(keep_id="msg_missing"),
            },
        )
        for session_id in ("ses_nokeep", "ses_orphan"):
            payload = self._tool(mock, "compact", {"session_id": session_id})
            self.assertEqual(payload["status"], "completed", session_id)
            # 12500 (first prompt) + 344 (summary) + 20000 (budget) — the
            # window alone would suggest a kept turn of 3000.
            self.assertEqual(payload["after"], {
                "tokens": 32844, "limit": 100000, "percent": 32.8, "headroom": 67156,
                "estimated": True,
                "capped": True,
                "inputs": {"first_prompt_tokens": 12500, "summary_tokens": 344,
                           "kept_turn_tokens": 20000, "recent_budget_tokens": 20000},
            }, session_id)

    def _long_turn(self, latest_context):
        """Two exchanges, then a last turn that starts from a context of
        20000 and ends at `latest_context` — it added `latest_context` - 20000."""
        return [
            mock_api.message("msg_u1", "user"),
            mock_api.assistant_step(800, 0, 100, cache_write=11700, message_id="msg_a1"),
            mock_api.message("msg_u2", "user"),
            mock_api.assistant_step(100, 18900, 1000, message_id="msg_a2"),
            mock_api.message("msg_u3", "user"),
            mock_api.assistant_step(200, latest_context - 5200, 5000, message_id="msg_a3"),
        ]

    def test_long_tail_is_capped_at_the_budget(self):
        """A compaction keeps a budgeted tail of the last turn, however long
        the turn is: above the budget the kept term is the budget."""
        mock = self._mock(
            sessions=[mock_api.session("ses_long", "issue-planner", "Long turn", 3000),
                      mock_api.session("ses_edge", "issue-planner", "At the budget", 2000)],
            messages={"ses_long": self._long_turn(80000),
                      "ses_edge": self._long_turn(40000)},
            compactions={"ses_long": self._new_compaction(),
                         "ses_edge": self._new_compaction()},
        )
        capped = {
            "tokens": 32844, "limit": 100000, "percent": 32.8, "headroom": 67156,
            "estimated": True,
            "inputs": {"first_prompt_tokens": 12500, "summary_tokens": 344,
                       "kept_turn_tokens": 20000, "recent_budget_tokens": 20000},
        }
        payload = self._tool(mock, "compact", {"session_id": "ses_long"})
        self.assertEqual(payload["status"], "completed")
        self.assertEqual(payload["before"]["tokens"], 80000)
        self.assertEqual(payload["after"], dict(capped, capped=True))
        # A tail of exactly 20000 fits the budget: nothing was cut off.
        payload = self._tool(mock, "compact", {"session_id": "ses_edge"})
        self.assertEqual(payload["before"]["tokens"], 40000)
        self.assertEqual(payload["after"], dict(capped, capped=False))

    def test_keep_id_outside_the_window_counts_the_budget_in_full(self):
        """A last turn longer than the 200-message window: keepID is stored,
        but not among the newest 200 messages — the budget counts in full."""
        filler = [mock_api.message("msg_f{}".format(n), "user") for n in range(200)]
        mock = self._mock(
            sessions=[mock_api.session("ses_huge", "issue-planner", "Huge turn", 3000)],
            messages={"ses_huge": self._long_turn(80000)[:4] + filler + [
                # 205 messages: keepID (index 2) is outside the newest 200
                mock_api.assistant_step(200, 74800, 5000, message_id="msg_a3"),
            ]},
            compactions={"ses_huge": self._new_compaction(keep_id="msg_u2")},
        )
        payload = self._tool(mock, "compact", {"session_id": "ses_huge"})
        self.assertEqual(payload["status"], "completed")
        self.assertEqual(payload["before"]["tokens"], 80000)
        self.assertEqual(payload["after"]["capped"], True)
        self.assertEqual(payload["after"]["tokens"], 12500 + 344 + 20000)
        self.assertIn(("desc", "200"), self._message_reads(mock))

    def test_summary_counts_output_and_reasoning(self):
        """Some providers bill the summary as reasoning (GLM: output 1,
        reasoning 1671); both belong to the summary's size."""
        mock = self._mock(
            sessions=[mock_api.session("ses_glm", "issue-planner", "Reasoned summary", 3000)],
            messages={"ses_glm": self._three_turns()},
            compactions={"ses_glm": self._new_compaction(output=1, reasoning=1671)},
        )
        payload = self._tool(mock, "compact", {"session_id": "ses_glm"})
        self.assertEqual(payload["status"], "completed")
        self.assertEqual(payload["compaction"]["tokens"]["output"], 1)
        self.assertEqual(payload["after"]["inputs"], {
            "first_prompt_tokens": 12500, "summary_tokens": 1672,
            "kept_turn_tokens": 1600, "recent_budget_tokens": 20000,
        })
        self.assertEqual(payload["after"]["tokens"], 12500 + 1672 + 1600)
        self.assertFalse(payload["after"]["capped"])

    def test_three_glm_compactions_as_measured(self):
        """Three measured GLM compactions (pre-compaction context 72-198K
        tokens, tails of 58-60K, summaries billed as reasoning) and the
        estimates the budgeted formula gives for them."""
        glm = {"id": "glm-5.4", "providerID": "zai-coding-plan"}
        rows = [
            # session, first prompt, pre-compaction C, tail C - C_prev,
            # compaction output, compaction reasoning, expected estimate
            ("ses_row1", 15372, 197932, 58823, 1, 1671, 37044),
            ("ses_row2", 19245, 114602, 58406, 1, 3132, 42378),
            ("ses_row3", 19245, 175994, 59796, 1, 3195, 42441),
        ]
        sessions, messages, compactions = [], {}, {}
        for name, first, total, tail, output, reasoning, _ in rows:
            sessions.append(mock_api.session(name, "issue-reviewer", "GLM", 3000, model=glm))
            messages[name] = [
                mock_api.message("msg_u1", "user"),
                mock_api.assistant_step(1000, first - 1000, 1, message_id="msg_a1"),
                mock_api.message("msg_u2", "user"),
                # the step before the kept exchange ends at C - tail
                mock_api.assistant_step(1000, total - tail - 2000, 1000, message_id="msg_a2"),
                mock_api.message("msg_u3", "user"),
                mock_api.assistant_step(1000, total - 7000, 6000, message_id="msg_a3"),
            ]
            compactions[name] = self._new_compaction(output=output, reasoning=reasoning)
        mock = self._mock(
            sessions=sessions, messages=messages, compactions=compactions,
            models=[dict(glm, limit={"context": 200000})],
        )
        for name, first, total, tail, output, reasoning, expected in rows:
            payload = self._tool(mock, "compact", {"session_id": name})
            self.assertEqual(payload["status"], "completed", name)
            self.assertEqual(payload["before"]["tokens"], total, name)
            self.assertEqual(payload["after"]["inputs"], {
                "first_prompt_tokens": first,
                "summary_tokens": output + reasoning,
                "kept_turn_tokens": 20000,
                "recent_budget_tokens": 20000,
            }, name)
            self.assertTrue(payload["after"]["capped"], name)
            self.assertEqual(payload["after"]["tokens"], expected, name)

    def test_unknown_model_limit_leaves_the_estimate_without_percent(self):
        mock = self._mock(
            sessions=[mock_api.session("ses_multi", "issue-planner", "Three turns", 3000)],
            messages={"ses_multi": self._three_turns()},
            compactions={"ses_multi": self._new_compaction()},
            models=[],
        )
        payload = self._tool(mock, "compact", {"session_id": "ses_multi"})
        self.assertEqual(payload["status"], "completed")
        for block in (payload["before"], payload["after"]):
            self.assertIsNone(block["limit"])
            self.assertIsNone(block["percent"])
            self.assertIsNone(block["headroom"])

    def test_failed_compaction_reports_the_error_verbatim(self):
        mock = self._mock(
            sessions=[mock_api.session("ses_empty", "issue-planner", "Empty", 3000)],
            messages={"ses_empty": [mock_api.message("msg_u1", "user")]},
            compactions={"ses_empty": self._new_compaction(states=["failed"])},
        )
        out = self._call(
            [{
                "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": "compact",
                           "arguments": {"session_id": "ses_empty"}},
            }],
            mock.url,
        )
        text = out[0]["result"]["content"][0]["text"]
        self.assertIn(
            '"error": {"message": "Nothing to compact yet", '
            '"type": "compaction.unavailable"}',
            text,
        )
        payload = json.loads(text)
        del payload["compaction"]["seconds"]
        self.assertEqual(payload, {
            "found": True,
            "session_id": "ses_empty",
            "status": "failed",
            "before": None,
            "compaction": {"id": "msg_c9", "state": "failed", "tokens": None,
                           "cost": None,
                           "error": {"message": "Nothing to compact yet",
                                     "type": "compaction.unavailable"}},
            "after": None,
            "after_unavailable": None,
            "status_stale_until_next_step": False,
        })

    def test_timeout_reports_the_last_state_seen(self):
        mock = self._mock(
            sessions=[mock_api.session("ses_slow", "issue-planner", "Still running", 3000)],
            messages={"ses_slow": self._three_turns()},
            compactions={"ses_slow": self._new_compaction(states=["running"])},
        )
        payload = self._tool(
            mock, "compact", {"session_id": "ses_slow", "timeout_seconds": 1}
        )
        seconds = payload["compaction"].pop("seconds")
        self.assertGreaterEqual(seconds, 1.0)
        self.assertLess(seconds, 10)
        self.assertEqual(payload, {
            "found": True,
            "session_id": "ses_slow",
            "status": "timeout",
            "before": {"tokens": 15500, "limit": 100000, "percent": 15.5,
                       "headroom": 84500},
            "compaction": {"id": "msg_c9", "state": "running", "tokens": None,
                           "cost": None, "error": None},
            "after": None,
            "after_unavailable": None,
            "status_stale_until_next_step": False,
        })
        self.assertEqual(len(mock.posts), 1)

    def test_timeout_before_the_message_is_stored_reports_no_compaction(self):
        mock = self._mock(
            sessions=[mock_api.session("ses_queued", "issue-planner", "Queued", 3000)],
            messages={"ses_queued": self._three_turns()},
            compactions={"ses_queued": self._new_compaction(states=[None])},
        )
        payload = self._tool(
            mock, "compact", {"session_id": "ses_queued", "timeout_seconds": 1}
        )
        self.assertEqual(payload["status"], "timeout")
        self.assertIsNone(payload["compaction"])
        self.assertIsNone(payload["after"])
        self.assertFalse(payload["status_stale_until_next_step"])
        self.assertEqual(len(mock.posts), 1)

    def test_two_failed_polls_then_a_good_one_still_complete(self):
        """A failing poll must not hide a compaction that was triggered and
        paid for: it counts as a non-terminal poll."""
        mock = self._mock(
            sessions=[mock_api.session("ses_flaky", "issue-planner", "Flaky reads", 3000)],
            messages={"ses_flaky": self._three_turns()},
            compactions={"ses_flaky": self._new_compaction()},
        )
        # Reads are counted after the POST: 1-3 are the polls, 4 and 5 the
        # estimate's windows.
        mock.fail_message_reads = {"ses_flaky": (1, 2)}
        payload = self._tool(mock, "compact", {"session_id": "ses_flaky"})
        seconds = payload["compaction"].pop("seconds")
        self.assertGreaterEqual(seconds, 2.0)
        self.assertEqual(payload["status"], "completed")
        self.assertEqual(payload["compaction"]["error"], None)
        self.assertEqual(payload["after"]["tokens"], 14444)
        polls = [("desc", "50")] * 3
        self.assertEqual(
            self._message_reads(mock, "ses_flaky"),
            [("desc", "5")] + polls + [("asc", "10"), ("desc", "200")],
        )
        self.assertEqual(len(mock.posts), 1)

    def test_three_failed_polls_in_a_row_end_in_a_timeout_that_says_so(self):
        turns = self._three_turns()
        boom = 'failed: HTTP 500 — {"_tag": "TestCase", "message": "boom"}'

        def poll_error(session_id):
            return {
                "type": "poll read failed",
                "message": "OpenCode API /api/session/{}/message?limit=50&order=desc ".format(session_id) + boom,
            }

        mock = self._mock(
            sessions=[mock_api.session("ses_blind", "issue-planner", "Blind", 3000),
                      mock_api.session("ses_deaf", "issue-planner", "Deaf", 2000),
                      mock_api.session("ses_late", "issue-planner", "Late", 1000)],
            messages={"ses_blind": list(turns), "ses_deaf": list(turns),
                      "ses_late": list(turns)},
            compactions={
                "ses_blind": self._new_compaction(),
                # seen `running` once, completed only on the third read
                "ses_deaf": self._new_compaction(states=["running", "running", "completed"]),
                "ses_late": self._new_compaction(),
            },
        )
        polls = [("desc", "50")] * 3
        before = {"tokens": 15500, "limit": 100000, "percent": 15.5, "headroom": 84500}

        # Every read fails from the first poll on: nothing was ever seen.
        mock.fail_message_reads = {"ses_blind": (1, None)}
        payload = self._tool(mock, "compact", {"session_id": "ses_blind"})
        del payload["compaction"]["seconds"]
        self.assertEqual(payload, {
            "found": True,
            "session_id": "ses_blind",
            "status": "timeout",
            "before": before,
            "compaction": {"id": "msg_c9", "state": None, "tokens": None,
                           "cost": None, "error": poll_error("ses_blind")},
            "after": None,
            "after_unavailable": None,
            "status_stale_until_next_step": False,
        })
        self.assertEqual(self._message_reads(mock, "ses_blind"), [("desc", "5")] + polls)

        # Seen `running`, then every read fails: the last seen state stays.
        mock.fail_message_reads = {"ses_deaf": (2, None)}
        payload = self._tool(mock, "compact", {"session_id": "ses_deaf"})
        del payload["compaction"]["seconds"]
        self.assertEqual(payload["status"], "timeout")
        self.assertEqual(payload["compaction"], {
            "id": "msg_c9", "state": "running", "tokens": None, "cost": None,
            "error": poll_error("ses_deaf"),
        })
        self.assertEqual(self._message_reads(mock, "ses_deaf"),
                         [("desc", "5")] + [("desc", "50")] * 4)
        self.assertEqual(len(mock.posts), 2)

        # Fewer failures than three when the deadline passes: a plain timeout.
        mock.fail_message_reads = {"ses_late": (1, None)}
        payload = self._tool(
            mock, "compact", {"session_id": "ses_late", "timeout_seconds": 1}
        )
        self.assertEqual(payload["status"], "timeout")
        self.assertIsNone(payload["compaction"])
        self.assertEqual(self._message_reads(mock, "ses_late"), [("desc", "5")] + polls[:2])

    def test_older_compaction_message_does_not_count_as_the_new_one(self):
        turns = self._three_turns()
        earlier = mock_api.compaction_script("msg_c1", output=999, keep_id="msg_u1")
        turns[2:2] = [mock_api.compaction_message(earlier, "completed")]
        mock = self._mock(
            sessions=[mock_api.session("ses_multi", "issue-planner", "Compacted before", 3000)],
            messages={"ses_multi": turns},
            # the new message is absent, then running, then completed
            compactions={"ses_multi": self._new_compaction(states=[None, "running", "completed"])},
        )
        payload = self._tool(mock, "compact", {"session_id": "ses_multi"})
        self.assertEqual(payload["status"], "completed")
        self.assertEqual(payload["compaction"]["id"], "msg_c9")
        self.assertGreaterEqual(payload["compaction"]["seconds"], 2.0)
        # The summary of the new compaction (344), not of the old one (999).
        self.assertEqual(payload["after"]["inputs"], {
            "first_prompt_tokens": 12500, "summary_tokens": 344,
            "kept_turn_tokens": 1600, "recent_budget_tokens": 20000,
        })
        self.assertEqual(payload["after"]["tokens"], 14444)

    def test_busy_session_is_refused_without_a_post(self):
        mock = self._mock(
            sessions=[mock_api.session("ses_busy", "issue-worker", "Running", 3000)],
            messages={"ses_busy": self._three_turns()},
            active={"ses_busy": {"type": "running"}},
            compactions={"ses_busy": self._new_compaction()},
        )
        payload = self._tool(mock, "compact", {"session_id": "ses_busy"})
        self.assertEqual(payload, {
            "found": True,
            "session_id": "ses_busy",
            "status": "busy",
            "before": None,
            "compaction": None,
            "after": None,
            "after_unavailable": None,
            "status_stale_until_next_step": False,
        })
        self.assertEqual(mock.posts, [])

    def test_unknown_session_is_not_posted_to(self):
        mock = self._mock(
            sessions=[mock_api.session("ses_multi", "issue-planner", "Three turns", 3000)],
            messages={},
        )
        payload = self._tool(mock, "compact", {"session_id": "ses_absent"})
        self.assertEqual(payload, {
            "found": False,
            "session_id": "ses_absent",
            "status": "not_found",
            "before": None,
            "compaction": None,
            "after": None,
            "after_unavailable": None,
            "status_stale_until_next_step": False,
        })
        self.assertEqual(mock.posts, [])

    def test_missing_session_id_is_an_invalid_params_error(self):
        mock = self._mock(
            sessions=[mock_api.session("ses_multi", "issue-planner", "Three turns", 3000)],
            messages={},
        )
        out = self._call(
            [{
                "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": "compact", "arguments": {}},
            }],
            mock.url,
        )
        self.assertEqual(out[0]["error"]["code"], -32602)
        self.assertIn("session_id", out[0]["error"]["message"])
        self.assertEqual(mock.requests, [])

    def test_completed_without_a_finished_step_has_no_fill(self):
        mock = self._mock(
            sessions=[mock_api.session("ses_fresh", "issue-planner", "No step", 3000)],
            messages={"ses_fresh": [
                mock_api.message("msg_u1", "user"),
                {"id": "msg_a1", "type": "assistant", "tokens": None},  # never finished
            ]},
            compactions={"ses_fresh": self._new_compaction(keep_id="msg_u1")},
        )
        payload = self._tool(mock, "compact", {"session_id": "ses_fresh"})
        del payload["compaction"]["seconds"]
        self.assertEqual(payload, {
            "found": True,
            "session_id": "ses_fresh",
            "status": "completed",
            "before": None,
            "compaction": {"id": "msg_c9", "state": "completed",
                           "tokens": {"input": 635, "cache_read": 14800, "output": 344},
                           "cost": 0.000421842, "error": None},
            "after": None,
            "after_unavailable": "no finished assistant step",
            "status_stale_until_next_step": True,
        })

    def test_completed_without_a_first_step_in_the_window_names_it(self):
        """A finished step, but none among the first ten messages: the reason
        says which read came up empty."""
        messages = [mock_api.message("msg_u{}".format(n), "user") for n in range(11)]
        messages.append(
            mock_api.assistant_step(700, 0, 400, cache_write=12300, message_id="msg_a1"))
        mock = self._mock(
            sessions=[mock_api.session("ses_chatter", "issue-planner", "Eleven prompts", 3000)],
            messages={"ses_chatter": messages},
            compactions={"ses_chatter": self._new_compaction(keep_id="msg_u10")},
        )
        payload = self._tool(mock, "compact", {"session_id": "ses_chatter"})
        self.assertEqual(payload["status"], "completed")
        self.assertEqual(payload["before"]["tokens"], 13400)
        self.assertIsNone(payload["after"])
        self.assertEqual(payload["after_unavailable"],
                         "no finished assistant step among the first 10 messages")

    def test_completed_result_survives_a_failing_estimate_read(self):
        """The compaction is over when the estimate reads run: a failing read
        must not turn the call into an error — it becomes the reason."""
        turns = self._three_turns()
        mock = self._mock(
            sessions=[mock_api.session("ses_first_read", "issue-planner", "First read", 3000),
                      mock_api.session("ses_second_read", "issue-planner", "Second read", 2000)],
            messages={"ses_first_read": list(turns), "ses_second_read": list(turns)},
            compactions={"ses_first_read": self._new_compaction(),
                         "ses_second_read": self._new_compaction()},
        )
        # Reads are counted after the POST: 1 is the poll that sees the
        # completed message, 2 and 3 are the estimate's asc and desc window.
        mock.fail_message_reads = {"ses_first_read": (2, 2), "ses_second_read": (3, 3)}
        boom = 'failed: HTTP 500 — {"_tag": "TestCase", "message": "boom"}'
        expected = {
            "ses_first_read": (
                [("desc", "5"), ("desc", "50"), ("asc", "10")],
                "estimate read failed: OpenCode API /api/session/ses_first_read"
                "/message?limit=10&order=asc " + boom,
            ),
            "ses_second_read": (
                [("desc", "5"), ("desc", "50"), ("asc", "10"), ("desc", "200")],
                "estimate read failed: OpenCode API /api/session/ses_second_read"
                "/message?limit=200&order=desc " + boom,
            ),
        }
        for session_id, (reads, reason) in expected.items():
            payload = self._tool(mock, "compact", {"session_id": session_id})
            self.assertEqual(payload.pop("after_unavailable"), reason, session_id)
            del payload["compaction"]["seconds"]
            self.assertEqual(payload, {
                "found": True,
                "session_id": session_id,
                "status": "completed",
                "before": {"tokens": 15500, "limit": 100000, "percent": 15.5,
                           "headroom": 84500},
                "compaction": {"id": "msg_c9", "state": "completed",
                               "tokens": {"input": 635, "cache_read": 14800,
                                          "output": 344},
                               "cost": 0.000421842, "error": None},
                "after": None,
                "status_stale_until_next_step": True,
            }, session_id)
            # One attempt per read: the failed window was not asked for again.
            self.assertEqual(self._message_reads(mock, session_id), reads, session_id)


class ApiClientTest(unittest.TestCase):
    """`Api.get` and `Api.post`: one request path, one error mapping."""

    def setUp(self):
        self.server = load_server()
        self.mock = mock_api.MockOpenCode(
            sessions=[mock_api.session("ses_api", "issue-planner", "Api", 1000)],
            compactions={"ses_api": mock_api.compaction_script("msg_c1")},
        ).start()
        self.addCleanup(self.mock.stop)
        self.api = self.server.Api(self.mock.url, "secret")

    def test_post_sends_a_json_object_and_unwraps_the_envelope(self):
        ack = self.api.post("/api/session/ses_api/compact", {})
        self.assertEqual(ack["id"], "msg_c1")
        self.assertEqual(ack["sessionID"], "ses_api")
        request = self.mock.posts[0]
        self.assertEqual(request["method"], "POST")
        self.assertEqual(request["body"], "{}")
        self.assertTrue(request["content_type"].startswith("application/json"))
        self.assertTrue(request["authorization"].startswith("Basic "))

    def test_404_is_not_found_for_both_methods(self):
        with self.assertRaises(self.server.NotFound):
            self.api.get("/api/session/ses_absent")
        with self.assertRaises(self.server.NotFound):
            self.api.post("/api/session/ses_absent/compact", {})

    def test_other_http_errors_carry_status_and_detail(self):
        cases = (
            (lambda: self.api.get("/api/failure"), 500, "boom"),
            (lambda: self.api.post("/api/failure", {}), 500, "boom"),
            # the mock rejects a body that is not a JSON object, as the server does
            (lambda: self.api.post("/api/session/ses_api/compact", [1, 2, 3]),
             400, "Expected a valid JSON body"),
        )
        for call, code, detail in cases:
            with self.assertRaises(RuntimeError) as caught:
                call()
            message = str(caught.exception)
            self.assertIn("failed: HTTP {} — ".format(code), message)
            self.assertIn(detail, message)

    def test_get_still_returns_the_envelope_data(self):
        self.assertEqual(self.api.get("/api/session/ses_api")["id"], "ses_api")
        self.assertEqual(self.api.get("/api/session/active"), {})

    def test_timeout_argument_defaults_and_clamps(self):
        argument = self.server._timeout_argument
        self.assertEqual(argument({}), 300)
        self.assertEqual(argument({"timeout_seconds": 45}), 45)
        self.assertEqual(argument({"timeout_seconds": 5000}), 600)
        self.assertEqual(argument({"timeout_seconds": -3}), 1)
        self.assertEqual(argument({"timeout_seconds": 0}), 300)
        self.assertEqual(argument({"timeout_seconds": "later"}), 300)


class SkillToolReferenceTest(ServerCase):
    """Skills, commands and agents name the sessions tools in their Code Mode
    form, `tools.sessions.<name>`. Every name they use must be advertised by
    this server: a skill must not name a tool that does not exist, and the
    server must not quietly drop one the skills rely on."""

    DOCUMENTS = ("skills/*/SKILL.md", "commands/*.md", "agents/*.md")
    REFERENCE = re.compile(r"tools\.sessions\.([A-Za-z0-9_]+)")

    def test_named_sessions_tools_are_advertised(self):
        references = {}
        for pattern in self.DOCUMENTS:
            for path in sorted(ROOT.glob(pattern)):
                lines = path.read_text(encoding="utf-8").splitlines()
                for number, line in enumerate(lines, 1):
                    for match in self.REFERENCE.finditer(line):
                        where = "{}:{}: {}".format(
                            path.relative_to(ROOT), number, match.group(0))
                        references.setdefault(match.group(1), []).append(where)
        # A scan that finds nothing would prove nothing.
        self.assertTrue(references)
        out = self._call(
            [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
            ],
            "http://127.0.0.1:1",
        )
        advertised = [tool["name"] for tool in out[1]["result"]["tools"]]
        missing = {
            name: places for name, places in sorted(references.items())
            if name not in advertised
        }
        self.assertEqual(
            missing, {},
            "tools.sessions.* named in skills/commands/agents but not advertised "
            "by the sessions MCP server: " + json.dumps(missing, indent=2),
        )


if __name__ == "__main__":
    unittest.main()
