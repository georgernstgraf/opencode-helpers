"""Guards the knowledge-persistence skill against the #143 regression.

SKILL.md used to call files without frontmatter "tolerated" (a misreading
of OKF-SPEC.md §11) while `scripts/okf-check` reports them as errors, so
the skill's own confirmation step failed in every not-yet-migrated bundle.
The wording and the checker must not drift apart again.
"""

import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "knowledge-persistence"

# Files that state the rule for agents.
RULE_FILES = (
    SKILL / "SKILL.md",
    SKILL / "FILE-TEMPLATES.md",
    ROOT / "AGENTS.md",
)

TOLERATED_LEGACY = re.compile(
    r"(?i)(legacy[^\n]{0,60}(tolerated|toleriert|valid))"
    r"|((tolerated|toleriert)[^\n]{0,60}(frontmatter|vorspann))"
    r"|legacy-but-valid"
)


class EnvelopeRuleWordingTest(unittest.TestCase):
    def test_no_wording_calls_a_missing_envelope_tolerated(self):
        offenders = []
        for path in RULE_FILES:
            for nr, line in enumerate(
                path.read_text(encoding="utf-8").splitlines(), 1
            ):
                if TOLERATED_LEGACY.search(line):
                    offenders.append("{}:{}: {}".format(
                        path.relative_to(ROOT), nr, line.strip()))
        self.assertEqual(offenders, [], "\n".join(offenders))

    def test_skill_has_the_envelope_migration_step(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("**Envelope migration (start of every run):**", skill)


class OkfCheckSelfTest(unittest.TestCase):
    def test_shell_self_test_passes(self):
        result = subprocess.run(
            ["bash", str(SKILL / "scripts" / "test_okf_check.sh")],
            capture_output=True, text=True, cwd=str(ROOT), timeout=120,
        )
        self.assertEqual(
            result.returncode, 0,
            "test_okf_check.sh failed:\n" + result.stdout + result.stderr,
        )


if __name__ == "__main__":
    unittest.main()
