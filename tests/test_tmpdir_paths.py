import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
BANNED = "/tmp/opencode/"


def checked_files():
    files = sorted(SKILLS.rglob("*.md"))
    files.append(ROOT / "docs" / "ai" / "PITFALLS.md")
    files.append(ROOT / "AGENTS.global.md")
    return files


class TmpDirPathsTest(unittest.TestCase):
    """Guard for issue #147: no skill or doc may name the shared /tmp/opencode/ path.

    AGENTS.global.md requires working files outside the repository to go to the
    per-user temp directory /tmp/opencode-<username> (mode 700, mktemp -d
    fallback); the shared /tmp/opencode is not writable for every agent user on
    multi-user hosts.
    """

    def test_no_shared_tmp_opencode_path(self):
        files = checked_files()
        self.assertTrue(files)
        rel_names = {path.relative_to(ROOT).as_posix() for path in files}
        for required in (
            "AGENTS.global.md",
            "docs/ai/PITFALLS.md",
            "skills/orchestration/SKILL.md",
            "skills/orchestration/work-order.md",
            "skills/repograde/SKILL.md",
            "skills/grading-shared/SKILL.md",
            "skills/knowledge-assessment/SKILL.md",
            "skills/knowledge-persistence/SKILL.md",
        ):
            self.assertIn(required, rel_names)

        findings = []
        for path in files:
            text = path.read_text(encoding="utf-8")
            for lineno, line in enumerate(text.splitlines(), start=1):
                if BANNED in line:
                    findings.append(
                        f"{path.relative_to(ROOT).as_posix()}:{lineno}: {line.strip()}"
                    )
        self.assertEqual(
            findings,
            [],
            "Shared /tmp/opencode/ path found (use /tmp/opencode-<username>/):\n"
            + "\n".join(findings),
        )


if __name__ == "__main__":
    unittest.main()
