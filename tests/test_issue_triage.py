"""Guards the daily issue triage (`issue-triage` skill + `issue-labeler` agent).

Hermetic and host-independent: no network, no GitHub, no live instance. It pins:

1. `agents/issue-labeler.md` exists as a flat subagent with the flash model pin.
2. Permission order (OpenCode V2: the LAST matching rule wins): edit only under
   `/tmp/opencode-*/**`; shell only `gh *` with the destructive `gh` denies and
   the `gh api` PATCH exception after it; the status script is allowed only as
   the anchored `sync` form under the real `issue-workflow` script path
   (`$HOME` and `~` only — no wildcard inside the path, so `..` cannot reach
   an agent-writable directory; `set`, `show`, repository-wide `sync` and
   generic `python3` stay denied); git only for narrow read/sync patterns (no `git *`,
   no push/commit); subagents allowed are exactly `issue-planner` and
   `issue-reviewer` (never `issue-worker`).
3. `skills/issue-triage/SKILL.md` carries the binding rules: both labels, the
   marker comment, the milestone-free and label-free selection (claimed
   tickets — milestones/labels — are never triaged), `MAX_NEW_ISSUES_PER_RUN = 5`,
   the foreign-author and epic rules, the plan-review loop (fresh session, max 5
   rounds, only `approved` passes), the owner-only return path (exempt from the
   selection filters) with its full sieve + plan-review chain, the dirty-clone
   baseline skip, the end-of-run integrity check and the guard-first automation
   payload.
4. `scripts/issue-triage-guard.sh` checks the clone (fetch, porcelain,
   rev-list) BEFORE any agent dispatch, first syncs the ticket status
   (`issue-status.py sync`, even on a dirty clone), and only then starts the
   agent run.
"""

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = ROOT / "agents" / "issue-labeler.md"
SKILL = ROOT / "skills" / "issue-triage" / "SKILL.md"
GUARD = ROOT / "scripts" / "issue-triage-guard.sh"


def frontmatter(text):
    if not text.startswith("---"):
        raise AssertionError("no frontmatter")
    return text[3 : text.index("\n---", 3)]


def field(text, name):
    match = re.search(r"^\s*{field}\s*:\s*(.+?)\s*$".format(field=name),
                      text, re.MULTILINE)
    return match.group(1).strip().strip("\"'") if match else None


def norm(text):
    return " ".join(text.split())


def plain(text):
    """Normalized whitespace, emphasis and backticks stripped for content pins."""
    return norm(text).replace("*", "").replace("`", "")


def permissions(head):
    """Parse the list-of-mappings under `permissions:` into (action, resource, effect)."""
    rules = []
    in_perms = False
    current = None
    for raw in head.splitlines():
        line = raw.rstrip()
        if not in_perms:
            if line.strip() == "permissions:":
                in_perms = True
            continue
        if line and not line.startswith(" "):
            break
        stripped = line.strip()
        if stripped.startswith("- "):
            if current:
                rules.append(current)
            current = {}
            stripped = stripped[2:].strip()
        if current is None:
            continue
        if ":" in stripped:
            key, value = stripped.split(":", 1)
            current[key.strip()] = value.strip().strip("\"'")
    if current:
        rules.append(current)
    return [
        (rule.get("action"), rule.get("resource"), rule.get("effect"))
        for rule in rules
        if rule.get("action") and rule.get("resource") and rule.get("effect")
    ]


def glob_match(pattern, value):
    regex = "".join(
        ".*" if char == "*" else re.escape(char) for char in pattern
    )
    return re.fullmatch(regex, value) is not None


def last_effect(rules, action, resource):
    effect = None
    for rule_action, resource_pattern, rule_effect in rules:
        if rule_action == action and glob_match(resource_pattern, resource):
            effect = rule_effect
    return effect


class AgentLabelerTest(unittest.TestCase):
    def setUp(self):
        self.text = AGENT.read_text(encoding="utf-8")
        self.head = frontmatter(self.text)
        self.rules = permissions(self.head)

    def test_agent_is_a_pinned_subagent(self):
        self.assertTrue(AGENT.is_file())
        self.assertEqual(field(self.head, "mode"), "subagent")
        self.assertEqual(field(self.head, "model"), "deepseek/deepseek-flash#high")
        self.assertTrue(field(self.head, "description"))

    def test_edit_is_limited_to_the_per_user_triage_directory(self):
        self.assertEqual(last_effect(self.rules, "edit", "*"), "deny")
        self.assertEqual(
            last_effect(
                self.rules, "edit",
                "/tmp/opencode-georg/issue-triage/comment-1.md",
            ),
            "allow",
        )
        self.assertEqual(
            last_effect(
                self.rules, "edit",
                "/home/georg/repos/georgernstgraf/polished-recognition/README.md",
            ),
            "deny",
        )

    def test_shell_allows_gh_but_denies_destructive_commands(self):
        allowed = [
            "gh issue list --repo owner/repo --state open",
            "gh issue view 1 --repo owner/repo --json comments",
            "gh issue edit 1 --repo owner/repo --add-label \"ready to ride on\"",
            "gh issue comment 1 --repo owner/repo --body-file /tmp/x.md",
            "gh label create \"open questions\" --repo owner/repo",
            "gh label list --repo owner/repo --json name",
            "gh pr list --repo owner/repo --state open --json number,title,author",
            "gh repo view owner/repo --json owner --jq .owner.login",
            "gh api --method PATCH repos/owner/repo/issues/comments/1 -F body=@/tmp/x.md",
        ]
        for command in allowed:
            self.assertEqual(last_effect(self.rules, "shell", command), "allow", command)

        denied = [
            "gh issue close 1 --repo owner/repo",
            "gh issue delete 1 --repo owner/repo",
            "gh issue create --repo owner/repo --title x",
            "gh pr merge 1 --repo owner/repo",
            "gh repo delete owner/repo",
            "gh api repos/owner/repo/issues/1/comments",
        ]
        for command in denied:
            self.assertEqual(last_effect(self.rules, "shell", command), "deny", command)

        shell_rules = [
            (resource, effect)
            for action, resource, effect in self.rules
            if action == "shell"
        ]
        gh_allow = shell_rules.index(("gh *", "allow"))
        for pattern in (
            "gh issue close *",
            "gh issue delete *",
            "gh issue create *",
            "gh pr merge *",
            "gh repo delete *",
            "gh api *",
        ):
            index = shell_rules.index((pattern, "deny"))
            self.assertLess(gh_allow, index, pattern)
        self.assertLess(
            shell_rules.index(("gh api *", "deny")),
            shell_rules.index(("gh api --method PATCH *", "allow")),
        )

    def test_git_is_read_and_sync_only(self):
        for command in (
            "git status --porcelain",
            "git -C /clone status --porcelain",
            "git -C /clone log origin/main..HEAD",
            "git -C /clone diff --stat",
            "git -C /clone fetch --quiet origin",
            "git log --oneline -5",
            "git diff --stat",
            "git rev-parse HEAD",
            "git fetch origin",
            "git pull --ff-only",
            "whoami",
        ):
            self.assertEqual(last_effect(self.rules, "shell", command), "allow", command)
        for command in (
            "git push origin main",
            "git commit -m 'x (#336)'",
            "git reset --hard",
            "git stash",
            "rm -rf /tmp/opencode-georg",
            "ls docs/ai",
        ):
            self.assertEqual(last_effect(self.rules, "shell", command), "deny", command)

        allows = [
            resource
            for action, resource, effect in self.rules
            if action == "shell" and effect == "allow"
        ]
        self.assertNotIn("git *", allows)
        for pattern in allows:
            if pattern.startswith("git"):
                self.assertNotIn("push", pattern)
                self.assertNotIn("commit", pattern)

    def test_subagents_are_planner_and_reviewer_only(self):
        self.assertEqual(last_effect(self.rules, "subagent", "*"), "deny")
        self.assertEqual(
            last_effect(self.rules, "subagent", "issue-planner"), "allow"
        )
        self.assertEqual(
            last_effect(self.rules, "subagent", "issue-reviewer"), "allow"
        )
        self.assertEqual(
            last_effect(self.rules, "subagent", "issue-worker"), "deny"
        )
        allowed = {
            resource
            for action, resource, effect in self.rules
            if action == "subagent" and effect == "allow"
        }
        self.assertEqual(allowed, {"issue-planner", "issue-reviewer"})

    def test_status_sync_is_anchored_to_the_real_script(self):
        suffix = ".config/opencode/skills/issue-workflow/scripts/issue-status.py"
        for home in ("$HOME", "~"):
            command = "python3 {}/{script} sync 1 --repo owner/repo".format(
                home, script=suffix
            )
            self.assertEqual(last_effect(self.rules, "shell", command), "allow", command)
        denied = [
            "python3 /tmp/opencode-georg/issue-triage/issue-status.py sync 1",
            "python3 /home/georg/issue-status.py sync 1",
            "python3 -c 'print(1)'",
            "python3 $HOME/.config/opencode/skills/issue-workflow/scripts/"
            "issue-status.py set 1 Done",
            "python3 $HOME/.config/opencode/skills/issue-workflow/scripts/"
            "issue-status.py show --repo owner/repo",
            # An expanded path is not prescribed; a wildcard inside the path
            # would let `..` reach the agent-writable /tmp/opencode-* tree.
            "python3 /home/georg{script} sync 1 --repo owner/repo".format(script=suffix),
            "python3 /home/georg/../../tmp/opencode-georg/issue-triage{script} sync 1".format(
                script=suffix
            ),
        ]
        for command in denied:
            self.assertEqual(last_effect(self.rules, "shell", command), "deny", command)
        allows = [
            resource
            for action, resource, effect in self.rules
            if action == "shell" and effect == "allow"
        ]
        self.assertNotIn("python3 */issue-status.py *", allows)
        for pattern in allows:
            if pattern.startswith("python3 "):
                # The script path must be fixed: no `*` before the argument tail.
                self.assertNotIn("*", pattern.rsplit(" sync ", 1)[0], pattern)

    def test_agent_body_points_at_the_skill_and_limits(self):
        body = norm(self.text)
        self.assertIn("Lade den Skill `issue-triage` und folge ihm", body)
        self.assertIn("ohne Milestone und ohne jegliches Label", body)
        self.assertIn("git -C <clone> status --porcelain", body)
        self.assertIn("git -C <clone> log origin/<trunk>..HEAD", body)
        self.assertIn("Klon schmutzig — übersprungen", body)
        self.assertIn("Kein Issue anlegen, kein Issue schließen", body)
        self.assertIn("issue-worker", self.text)


class SkillTriageTest(unittest.TestCase):
    def setUp(self):
        self.text = SKILL.read_text(encoding="utf-8")
        self.head = frontmatter(self.text)
        self.body = norm(self.text)

    def test_skill_exists_with_matching_frontmatter(self):
        self.assertTrue(SKILL.is_file())
        self.assertEqual(field(self.head, "name"), SKILL.parent.name)
        self.assertEqual(field(self.head, "name"), "issue-triage")
        self.assertTrue(field(self.head, "description"))
        self.assertNotIn("opencode/autoinvoke", self.head)

    def test_skill_pins_labels_marker_and_cap(self):
        body = plain(self.text)
        for needle in (
            "ready to ride on",
            "open questions",
            "<!-- issue-triage-plan -->",
            "MAX_NEW_ISSUES_PER_RUN = 5",
            "älteste zuerst",
            "gh label create",
            "gh issue edit",
            "gh api --method PATCH",
        ):
            self.assertIn(plain(needle), body, needle)

    def test_skill_pins_milestone_and_label_free_selection(self):
        body = plain(self.text)
        for needle in (
            "milestone,author,comments,updatedAt",
            "ohne Milestone",
            "milestone == null",
            "ohne jegliches Label",
            "leeres labels-Array",
            "bereits verplant",
            "Die Filter gelten nur für die Neu-Auswahl",
            "unabhängig von Milestone oder weiteren Labels",
        ):
            self.assertIn(plain(needle), body, needle)
        # the old exclusion list is gone from the selection rules
        self.assertNotIn("kein Label aus", body)

    def test_skill_pins_dirty_clone_baseline_skip(self):
        body = plain(self.text)
        for needle in (
            "Baseline vor dem Lauf",
            "git -C <clone> fetch --quiet origin",
            "Klon schmutzig — übersprungen",
            "keine Planner-/Reviewer-Dispatches",
            "vor dem Agent-Start",
            "scripts/issue-triage-guard.sh",
            "manuelle Läufe",
            "kein `cd`, kein `&&`",
        ):
            self.assertIn(plain(needle), body, needle)

    def test_skill_references_planner_and_reviewer_and_never_closes(self):
        body = plain(self.text)
        for needle in (
            "agents/issue-planner.md",
            "agents/issue-reviewer.md",
            "skills/issue-pipeline/SKILL.md",
            "nicht schließen",
            "Kein Issue anlegen",
            "issue-worker",
            "Keine Stufe-2-Logik",
            "Keine Credential-Stores",
        ):
            self.assertIn(plain(needle), body, needle)

    def test_skill_pins_sieve_foreign_author_and_epic_rules(self):
        body = plain(self.text)
        for needle in (
            "Frage-Sieb",
            "owner-decision",
            "planner-decidable",
            "merged",
            "added",
            "owner_round",
            "Fremd-Autor-Regel",
            "Anfrage von @<author> annehmen?",
            "Repo-Owner",
            "Größenklasse `epic`",
            "open questions",
        ):
            self.assertIn(plain(needle), body, needle)

    def test_skill_pins_plan_review_loop(self):
        body = plain(self.text).lower()
        for needle in (
            "Plan-Review-Loop",
            "Frische Reviewer-Session",
            "niemals die Frage-Sieb-Session",
            "Delta-Brief",
            "Höchstens 5 Plan-Review-Runden",
            "ESCALATE",
            "Nur ein `approved`-Verdict",
            "objections",
        ):
            self.assertIn(plain(needle).lower(), body, needle)

    def test_skill_pins_owner_only_return_path_with_full_chain(self):
        body = plain(self.text).lower()
        for needle in (
            "Rückweg aus `open questions`",
            "vom Auswahl-Filter (Milestone/Label) ausgenommen",
            "maßgeblich ist allein der neuere Repo-Owner-Kommentar",
            "Repo-Owners",
            "neuer ist als der Marker-Kommentar",
            "Kommentare anderer Autoren",
            "nie eine Neuplanung aus",
            "nie als Antworten",
            "Frage-Sieb über alle neuen/geänderten Fragen",
            "Plan-Review-Loop (frische Reviewer-Session, Delta-Briefs, maximal 5 Runden)",
            "Nur ein `approved`-Verdict wechselt das Label auf `ready to ride on`",
            "halten das Ticket auf `open questions`",
            "in place aktualisiert",
        ):
            self.assertIn(plain(needle).lower(), body, needle)

    def test_skill_pins_integrity_check_and_report(self):
        body = plain(self.text)
        for needle in (
            "git -C <clone> status --porcelain",
            "git -C <clone> log origin/<trunk>..HEAD",
            "Beide müssen **leer** sein",
            "Integrität Status:",
            "Integrität Log:",
            "keine Selbstreparatur",
            "keine Selbstreparatur (kein `stash`, kein `reset`)",
            "Fehler je Issue",
        ):
            self.assertIn(plain(needle), body, needle)

    def test_skill_pins_automation_payload_and_scope(self):
        body = plain(self.text)
        for needle in (
            '"type": "shell"',
            '"sessionID": "ses_..."',
            "A shell action needs a session",
            "--model deepseek/deepseek-flash#high",
            "--agent issue-labeler",
            "scripts/issue-triage-guard.sh",
            '"type": "cron"',
            '"cron": "0 4 * * *"',
            '"tz": "Europe/Vienna"',
            "Aktivierung nur für `polished-recognition`",
            "keine Automation für `opencode-helpers`",
            "opencode api post /api/experimental/automation",
            "Kein `timeout` im Payload",
            "/tmp/opencode-<username>/issue-triage/",
        ):
            self.assertIn(plain(needle), body, needle)

    def test_guard_script_checks_baseline_before_dispatch(self):
        self.assertTrue(GUARD.is_file(), "scripts/issue-triage-guard.sh missing")
        self.assertTrue(os.access(GUARD, os.X_OK), "guard script not executable")
        guard = GUARD.read_text(encoding="utf-8")
        marks = {}
        for key, needle in (
            ("usage", "Usage: issue-triage-guard.sh <clone-dir>"),
            ("fetch", "git fetch --quiet origin"),
            ("porcelain", 'git status --porcelain'),
            ("revlist", "git rev-list"),
            ("skip", "Klon schmutzig — übersprungen"),
            ("dispatch", "exec opencode run --agent"),
        ):
            marks[key] = guard.find(needle)
            self.assertGreaterEqual(marks[key], 0, needle)
        # checks run strictly before the dispatch, skip exits without dispatch
        self.assertLess(marks["fetch"], marks["porcelain"])
        self.assertLess(marks["porcelain"], marks["revlist"])
        self.assertLess(marks["revlist"], marks["dispatch"])
        self.assertLess(guard.find("exit 0"), marks["dispatch"])
        self.assertIn("--model \"$MODEL\"", guard)
        self.assertIn('MODEL="${TRIAGE_MODEL:-deepseek/deepseek-flash#high}"', guard)
        self.assertIn('export PATH="$HOME/.opencode/bin:$PATH"', guard)
        self.assertLess(guard.find('export PATH="$HOME/.opencode/bin:$PATH"'), marks["fetch"])
        self.assertIn("set -euo pipefail", guard)

    def test_guard_syncs_issue_status_before_clone_checks(self):
        guard = GUARD.read_text(encoding="utf-8")
        self.assertIn("issue-status.py", guard)
        sync = guard.find("sync --repo")
        self.assertGreaterEqual(sync, 0)
        path_mark = guard.find('export PATH="$HOME/.opencode/bin:$PATH"')
        self.assertLess(path_mark, sync)
        self.assertLess(sync, guard.find("git fetch --quiet origin"))
        self.assertIn("triage continues", guard)

    def test_skill_has_no_shared_tmp_opencode_literal(self):
        self.assertNotIn("/tmp/opencode/", self.text)

    def test_skill_does_not_use_relative_file_links(self):
        self.assertEqual(re.findall(r"\]\(\./[^)]+\)", self.text), [])


FAKE_GUARD_GH = r'''#!/usr/bin/env python3
import json
import os
import sys

argv = sys.argv[1:]
if argv[:2] == ["repo", "view"]:
    print("owner/repo")
    sys.exit(0)
if argv[:1] == ["api"]:
    if os.environ.get("FAKE_GH_FAIL_API"):
        print("fake gh failure: " + " ".join(argv), file=sys.stderr)
        sys.exit(1)
    if "--method" in argv:
        wanted = next(a.split("=", 1)[1] for a in argv if a.startswith("status="))
        print(json.dumps({
            "number": 1, "state": "open",
            "labels": [{"name": "owner-verdict"}],
            "status": {"name": wanted, "category": "started", "id": 1},
        }))
    else:
        print(json.dumps([{
            "number": 1, "state": "open",
            "labels": [{"name": "owner-verdict"}],
            "status": None,
        }]))
    sys.exit(0)
print("unexpected gh call: " + " ".join(argv), file=sys.stderr)
sys.exit(1)
'''

FAKE_OPENCODE = r'''#!/usr/bin/env bash
touch "$FAKE_OPENCODE_MARKER"
'''


class GuardExecutionTest(unittest.TestCase):
    """A dirty clone still syncs the ticket status, then skips before any
    agent dispatch — exercised against a throwaway clone with fake `gh` and
    fake `opencode` on PATH."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = tmp.name
        self.bin = os.path.join(self.base, "bin")
        os.mkdir(self.bin)
        self.home = os.path.join(self.base, "home")
        os.mkdir(self.home)
        self.marker = os.path.join(self.base, "opencode-called")
        for name, body in (("gh", FAKE_GUARD_GH), ("opencode", FAKE_OPENCODE)):
            path = os.path.join(self.bin, name)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(body)
            os.chmod(path, 0o755)
        self.env = dict(os.environ)
        self.env.pop("FAKE_GH_FAIL_API", None)

    def git(self, *args, cwd):
        subprocess.run(
            ["git", *args], cwd=cwd, check=True, capture_output=True, text=True,
        )

    def make_clone(self, dirty):
        work = os.path.join(self.base, "work")
        os.makedirs(work)
        self.git("init", "-q", cwd=work)
        with open(os.path.join(work, "README.md"), "w", encoding="utf-8") as handle:
            handle.write("x\n")
        self.git("add", "README.md", cwd=work)
        self.git(
            "-c", "user.name=t", "-c", "user.email=t@example.invalid",
            "commit", "-q", "-m", "init", cwd=work,
        )
        origin = os.path.join(self.base, "origin.git")
        subprocess.run(
            ["git", "clone", "-q", "--bare", work, origin],
            check=True, capture_output=True, text=True,
        )
        clone = os.path.join(self.base, "clone")
        subprocess.run(
            ["git", "clone", "-q", origin, clone],
            check=True, capture_output=True, text=True,
        )
        if dirty:
            with open(os.path.join(clone, "README.md"), "a", encoding="utf-8") as handle:
                handle.write("dirty\n")
        return clone

    def run_guard(self, clone, extra_env=None):
        link = os.path.join(self.base, "guard-link.sh")
        if not os.path.lexists(link):
            os.symlink(GUARD, link)
        env = dict(
            self.env,
            PATH=self.bin + os.pathsep + self.env.get("PATH", ""),
            HOME=self.home,
            FAKE_OPENCODE_MARKER=self.marker,
            **(extra_env or {}),
        )
        return subprocess.run(
            [str(link), clone], capture_output=True, text=True, env=env,
        )

    def test_dirty_clone_syncs_status_and_never_dispatches(self):
        result = self.run_guard(self.make_clone(dirty=True))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(
            "SYNC owner/repo: 1 open, 1 set (1 In review, 0 Todo, "
            "0 In progress, 0 Backlog), 0 unchanged, 0 skipped, 0 ignored",
            result.stdout,
        )
        self.assertIn("Klon schmutzig — übersprungen", result.stdout)
        self.assertFalse(os.path.exists(self.marker), "opencode was dispatched")

    def test_failing_sync_on_a_dirty_clone_skips_and_continues(self):
        result = self.run_guard(
            self.make_clone(dirty=True), {"FAKE_GH_FAIL_API": "1"}
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(
            "issue-status sync failed (exit 4) — triage continues",
            result.stdout,
        )
        self.assertIn("Klon schmutzig — übersprungen", result.stdout)
        self.assertFalse(os.path.exists(self.marker), "opencode was dispatched")

    def test_failing_sync_on_a_clean_clone_still_dispatches(self):
        result = self.run_guard(
            self.make_clone(dirty=False), {"FAKE_GH_FAIL_API": "1"}
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(
            "issue-status sync failed (exit 4) — triage continues",
            result.stdout,
        )
        self.assertNotIn("Klon schmutzig — übersprungen", result.stdout)
        self.assertTrue(os.path.exists(self.marker), "opencode was not dispatched")


if __name__ == "__main__":
    unittest.main()
