"""Guard for the fleet-wide opencode config (issue #181).

dotfiles/opencode/fleet.jsonc is the single opencode config for every fleet
host, symlinked as ~/.config/opencode/opencode.jsonc. The repo is public, so
the file must never carry secrets, and it must keep the registrations every
host depends on (deepseek + sessions MCPs, fleet model policy, update
disable).
"""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FLEET = ROOT / "dotfiles" / "opencode" / "fleet.jsonc"
LINK_SH = ROOT / "dotfiles" / "opencode" / "link.sh"
README = ROOT / "dotfiles" / "opencode" / "README.md"


def parse_jsonc(text: str):
    """Parse JSONC: strip // and /* */ comments outside strings, then json.loads."""
    out = []
    i, n = 0, len(text)
    in_string = False
    while i < n:
        ch = text[i]
        if in_string:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
            continue
        if ch == '"':
            in_string = True
            out.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
            continue
        out.append(ch)
        i += 1
    import json

    return json.loads("".join(out))


class FleetConfigTest(unittest.TestCase):
    """Guard for issue #181: fleet.jsonc stays uniform, secret-free, complete."""

    def setUp(self):
        self.raw = FLEET.read_text(encoding="utf-8")
        self.config = parse_jsonc(self.raw)

    def test_file_parses_as_jsonc(self):
        self.assertIsInstance(self.config, dict)

    def test_no_secrets(self):
        import re

        # no secret-shaped VALUES anywhere (env var NAMES like *_CRED_FILE are fine)
        for pattern in (r"sk-[A-Za-z0-9_-]{10,}", r"cred_[0-9a-f]{8,}", r"password"):
            self.assertIsNone(
                re.search(pattern, self.raw, re.IGNORECASE),
                f"fleet.jsonc must not match secret pattern {pattern!r}",
            )
        # no apiKey KEY anywhere in the parsed config (gregor's old inline keys)
        def walk(node):
            if isinstance(node, dict):
                for key, value in node.items():
                    self.assertNotIn("apikey", key.lower())
                    walk(value)
            elif isinstance(node, list):
                for item in node:
                    walk(item)

        walk(self.config)

    def test_uniform_paths_use_env_home(self):
        self.assertNotIn("/home/georg", self.raw, "absolute /home/georg breaks grafg on kik")
        self.assertIn("{env:HOME}", self.raw)

    def test_mcp_servers_registered(self):
        servers = self.config["mcp"]["servers"]
        self.assertIn("deepseek", servers)
        self.assertIn("sessions", servers)
        for server in servers.values():
            self.assertEqual(server["type"], "local")
            self.assertIn("opencode-helpers", server["command"][-1])

    def test_sessions_mcp_points_at_session_context_script(self):
        command = self.config["mcp"]["servers"]["sessions"]["command"]
        self.assertIn("session-context/scripts/opencode-session-context", command[-1])

    def test_deepseek_mcp_keeps_credential_files_by_path(self):
        env = self.config["mcp"]["servers"]["deepseek"]["environment"]
        self.assertTrue(env["DEEPSEEK_SEARCH_API_KEY_FILE"].endswith("deepseek.key"))
        self.assertTrue(env["SEARXNG_PRIMARY_CRED_FILE"].endswith("searxng.cred"))

    def test_fleet_model_policy(self):
        self.assertEqual(self.config["model"], "opencode-go/deepseek-v4.1-flash")
        for agent in ("plan", "build"):
            self.assertEqual(self.config["agents"][agent]["model"], "deepseek/deepseek-flash#high")

    def test_update_disabled_and_permissions_allow_all(self):
        self.assertEqual(self.config["update"], "disable")
        self.assertEqual(
            self.config["permissions"],
            [{"action": "*", "resource": "*", "effect": "allow"}],
        )

    def test_link_sh_is_valid_bash(self):
        import subprocess

        result = subprocess.run(
            ["bash", "-n", str(LINK_SH)], capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_readme_documents_pattern_and_secrets_policy(self):
        readme = README.read_text(encoding="utf-8")
        self.assertIn("opencode.jsonc", readme)
        self.assertIn("PUBLIC", readme)
        self.assertIn("link.sh", readme)


if __name__ == "__main__":
    unittest.main()
