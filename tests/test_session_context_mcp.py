"""Tests for the sessions MCP server (skills/session-context).

Hermetic: an in-process mock of the local OpenCode v2 API answers the HTTP
calls; no live server and no network beyond loopback are touched.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import session_context_mock as mock_api

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "skills" / "session-context" / "scripts" / "opencode-session-context"


class SessionContextMcpTest(unittest.TestCase):
    def _call(self, messages, service_url, service_file=None):
        payload = "\n".join(json.dumps(m) for m in messages) + "\n"
        env = dict(os.environ)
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
        names = [t["name"] for t in by_id[2]["result"]["tools"]]
        self.assertEqual(names, ["status", "list", "find"])
        status_schema = by_id[2]["result"]["tools"][0]["inputSchema"]
        self.assertIn("session_id", status_schema["properties"])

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


if __name__ == "__main__":
    unittest.main()
