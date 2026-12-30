"""Guards the ticket-status script (`skills/issue-workflow/scripts/issue-status.py`).

Hermetic and host-independent: a fake `gh` written into a temp dir and put
first on `PATH` serves the issue list, single-issue reads and PATCH writes; no
network, no GitHub. Pinned here:

1. The label axis -> status axis mapping precedence.
2. `set` is an explicit transition (may go backwards), never writes closing
   names (`Done`, `Not planned`, `Duplicate`), `Draft` or unknown names, and
   reports an ignored write with exit 3.
3. `sync` (repository-wide and single-issue `sync <N>`) is forward only,
   repairs drift, skips foreign statuses, refuses closed issues, drops pull
   requests, paginates 100 per page and continues after an ignored write;
   non-object JSON responses exit 4 without a traceback.
4. `show` prints the tab-separated line per issue with `*` markers.
5. The skill texts of the second axis exist and point at the one writer.
"""

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "issue-workflow" / "scripts" / "issue-status.py"
WORKFLOW = ROOT / "skills" / "issue-workflow" / "SKILL.md"
PIPELINE = ROOT / "skills" / "issue-pipeline" / "SKILL.md"
TRIAGE = ROOT / "skills" / "issue-triage" / "SKILL.md"
ORCHESTRATION = ROOT / "skills" / "orchestration" / "SKILL.md"
LABELER = ROOT / "agents" / "issue-labeler.md"
AGENTS = ROOT / "AGENTS.md"

FAKE_GH = r'''#!/usr/bin/env python3
import json
import os
import sys

state_path = os.environ["FAKE_GH_STATE"]
log_path = os.environ["FAKE_GH_LOG"]
argv = sys.argv[1:]

with open(log_path, "a", encoding="utf-8") as log:
    log.write(json.dumps(argv) + "\n")

with open(state_path, encoding="utf-8") as handle:
    state = json.load(handle)

fail = os.environ.get("FAKE_GH_FAIL")
if fail and fail in " ".join(argv):
    print("fake gh failure: " + " ".join(argv), file=sys.stderr)
    sys.exit(1)


def emit(payload):
    print(json.dumps(payload))


if argv[:2] == ["repo", "view"]:
    if os.environ.get("FAKE_GH_NO_REPO"):
        print("not a git repository", file=sys.stderr)
        sys.exit(1)
    print(state.get("repo", "owner/repo"))
    sys.exit(0)

if argv[:1] == ["api"]:
    rest = argv[1:]
    if rest[:1] == ["--method"]:
        method, endpoint = rest[1], rest[2]
        assert method == "PATCH", method
        number = int(endpoint.rsplit("/", 1)[1])
        wanted = next(a.split("=", 1)[1] for a in rest if a.startswith("status="))
        raw_patch = os.environ.get("FAKE_GH_RAW_PATCH")
        if raw_patch is not None:
            print(raw_patch)
            sys.exit(0)
        ignore = os.environ.get("FAKE_GH_IGNORE")
        ignored = ignore == "*" or ignore == str(number)
        issue = next(i for i in state["issues"] if i["number"] == number)
        if not ignored:
            issue["status"] = {"name": wanted, "category": "started", "id": 1}
            with open(state_path, "w", encoding="utf-8") as handle:
                json.dump(state, handle)
        emit(issue)
        sys.exit(0)
    endpoint = rest[0]
    if "?" in endpoint:
        path, query = endpoint.split("?", 1)
        params = dict(part.split("=", 1) for part in query.split("&"))
        wanted_state = params.get("state", "open")
        per_page = int(params.get("per_page", "100"))
        page = int(params.get("page", "1"))
        entries = [
            i for i in state["issues"]
            if wanted_state == "all" or i.get("state", "open") == "open"
        ]
        start = (page - 1) * per_page
        emit(entries[start:start + per_page])
        sys.exit(0)
    number = int(endpoint.rsplit("/", 1)[1])
    raw_get = os.environ.get("FAKE_GH_RAW_GET")
    if raw_get is not None:
        print(raw_get)
        sys.exit(0)
    for issue in state["issues"]:
        if issue["number"] == number:
            emit(issue)
            sys.exit(0)
    print("HTTP 404: Not Found", file=sys.stderr)
    sys.exit(1)

print("unexpected gh call: " + " ".join(argv), file=sys.stderr)
sys.exit(1)
'''


def issue(number, state="open", labels=(), status=None, pull_request=False):
    entry = {
        "number": number,
        "state": state,
        "labels": [{"name": name} for name in labels],
        "status": {"name": status, "category": "x", "id": 1} if status else None,
    }
    if pull_request:
        entry["pull_request"] = {"url": "https://example.invalid/pull/{}".format(number)}
    return entry


class FakeGhCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = tmp.name
        bin_dir = os.path.join(self.base, "bin")
        os.mkdir(bin_dir)
        gh_path = os.path.join(bin_dir, "gh")
        with open(gh_path, "w", encoding="utf-8") as handle:
            handle.write(FAKE_GH)
        os.chmod(gh_path, os.stat(gh_path).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        self.state_path = os.path.join(self.base, "state.json")
        self.log_path = os.path.join(self.base, "calls.log")
        self.env = dict(
            os.environ,
            PATH=bin_dir + os.pathsep + os.environ.get("PATH", ""),
            FAKE_GH_STATE=self.state_path,
            FAKE_GH_LOG=self.log_path,
        )
        self.env.pop("FAKE_GH_NO_REPO", None)
        self.env.pop("FAKE_GH_FAIL", None)
        self.env.pop("FAKE_GH_IGNORE", None)
        self.env.pop("FAKE_GH_RAW_GET", None)
        self.env.pop("FAKE_GH_RAW_PATCH", None)
        open(self.log_path, "w").close()

    def write_state(self, issues, repo="owner/repo"):
        with open(self.state_path, "w", encoding="utf-8") as handle:
            json.dump({"repo": repo, "issues": issues}, handle)

    def read_state(self):
        with open(self.state_path, encoding="utf-8") as handle:
            return json.load(handle)

    def run_script(self, *args, env=None):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True,
            text=True,
            env=dict(self.env, **(env or {})),
            cwd=self.base,
        )

    def calls(self):
        with open(self.log_path, encoding="utf-8") as handle:
            return [json.loads(line) for line in handle if line.strip()]

    def patch_calls(self):
        return [c for c in self.calls() if "--method" in c and "PATCH" in c]


class MappingPrecedenceTest(FakeGhCase):
    def test_label_sets_map_with_precedence(self):
        self.write_state([
            issue(1, labels=["owner-verdict", "ready to ride on"]),
            issue(2, labels=["reporter-verdict"]),
            issue(3, labels=["reporter-verdict", "in progress"]),
            issue(4, labels=["in progress", "ready to ride on"]),
            issue(5, labels=["ready to ride on"]),
            issue(6, labels=["open questions"]),
            issue(7, labels=[]),
        ])
        result = self.run_script("show", "--repo", "owner/repo")
        self.assertEqual(result.returncode, 0, result.stderr)
        derived = {}
        for line in result.stdout.splitlines():
            if line.startswith("#"):
                cols = line.split("\t")
                derived[int(cols[0][1:])] = cols[3]
        self.assertEqual(derived, {
            1: "In review",
            2: "In review",
            3: "In review",
            4: "In progress",
            5: "Todo",
            6: "Backlog",
            7: "Backlog",
        })


class ShowTest(FakeGhCase):
    def test_show_lines_markers_and_summary(self):
        self.write_state([
            issue(372, status="In progress"),
            issue(130, labels=["open questions"]),
            issue(129, labels=["owner-verdict", "ready to ride on"]),
            issue(50, state="closed", status="Done"),
            issue(343, labels=["owner-verdict"], status="Backlog"),
            issue(359),
        ])
        result = self.run_script("show", "--repo", "owner/repo")
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = result.stdout.splitlines()
        self.assertEqual(lines[:5], [
            "#129\tnone\towner-verdict, ready to ride on\tIn review\t*",
            "#130\tnone\topen questions\tBacklog\t*",
            "#343\tBacklog\towner-verdict\tIn review\t*",
            "#359\tnone\t-\tBacklog\t*",
            "#372\tIn progress\t-\tBacklog",
        ])
        self.assertEqual(lines[5], "SHOW owner/repo: 5 open, 4 would move")
        self.assertIn(
            ["api", "repos/owner/repo/issues?state=open&per_page=100&page=1"],
            self.calls(),
        )

        result = self.run_script("show", "--repo", "owner/repo", "--state", "all")
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = result.stdout.splitlines()
        self.assertEqual(lines[0], "#50\tDone\t-\tBacklog")
        self.assertEqual(lines[-1], "SHOW owner/repo: 5 open, 4 would move")
        self.assertIn(
            ["api", "repos/owner/repo/issues?state=all&per_page=100&page=1"],
            self.calls(),
        )


class SetTest(FakeGhCase):
    def test_set_happy_path_exact_argv_and_case_insensitive(self):
        self.write_state([issue(7, status="Backlog")])
        result = self.run_script("set", "7", "in review", "--repo", "owner/repo")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "STATUS #7 Backlog → In review")
        self.assertEqual(
            self.patch_calls(),
            [["api", "--method", "PATCH", "repos/owner/repo/issues/7",
              "-f", "status=In review"]],
        )
        self.assertEqual(self.read_state()["issues"][0]["status"]["name"], "In review")

    def test_set_from_none(self):
        self.write_state([issue(7)])
        result = self.run_script("set", "7", "In progress", "--repo", "owner/repo")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "STATUS #7 none → In progress")

    def test_set_is_idempotent(self):
        self.write_state([issue(7, status="In review")])
        result = self.run_script("set", "7", "in REVIEW", "--repo", "owner/repo")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "STATUS #7 already In review")
        self.assertEqual(self.patch_calls(), [])

    def test_set_rejects_closing_draft_and_unknown_names_without_write(self):
        self.write_state([issue(7, status="Backlog")])
        for name in ("Done", "Not planned", "Duplicate", "Draft", "Blocked", "in_progress"):
            result = self.run_script("set", "7", name, "--repo", "owner/repo")
            self.assertEqual(result.returncode, 2, name)
            self.assertTrue(result.stderr.strip(), name)
            self.assertIn("gh issue close", result.stderr, name)
        self.assertEqual(self.patch_calls(), [])
        self.assertEqual(self.read_state()["issues"][0]["status"]["name"], "Backlog")

    def test_set_refuses_a_closed_issue(self):
        self.write_state([issue(8, state="closed", status="Done")])
        result = self.run_script("set", "8", "In review", "--repo", "owner/repo")
        self.assertEqual(result.returncode, 2)
        self.assertIn("closed", result.stderr)
        self.assertEqual(self.patch_calls(), [])

    def test_set_ignored_write_exits_3(self):
        self.write_state([issue(7, status="Backlog")])
        result = self.run_script(
            "set", "7", "In review", "--repo", "owner/repo",
            env={"FAKE_GH_IGNORE": "7"},
        )
        self.assertEqual(result.returncode, 3)
        self.assertEqual(
            result.stdout.strip(),
            "STATUS #7 IGNORED: wanted In review, is Backlog "
            "(no permission, or issue statuses unavailable in this repository)",
        )

    def test_set_can_move_backwards(self):
        self.write_state([issue(7, status="In review")])
        result = self.run_script("set", "7", "Backlog", "--repo", "owner/repo")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "STATUS #7 In review → Backlog")
        self.assertIn("-f", self.patch_calls()[0])
        self.assertIn("status=Backlog", self.patch_calls()[0])

    def test_repo_detection_without_repo_flag(self):
        self.write_state([issue(7, status="Backlog")])
        result = self.run_script("set", "7", "In progress")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.calls()[0],
            ["repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner"],
        )
        self.assertEqual(
            self.patch_calls()[0][3], "repos/owner/repo/issues/7",
        )

    def test_set_gh_failure_exits_4_without_traceback(self):
        self.write_state([issue(7, status="Backlog")])
        result = self.run_script(
            "set", "7", "In review", "--repo", "owner/repo",
            env={"FAKE_GH_FAIL": "repos/owner/repo/issues/7"},
        )
        self.assertEqual(result.returncode, 4)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(len(result.stderr.strip().splitlines()), 1)
        self.assertIn("gh api failed", result.stderr)


class SyncTest(FakeGhCase):
    def test_dry_run_writes_nothing(self):
        self.write_state([
            issue(1, labels=["owner-verdict"]),
            issue(2, status="Backlog"),
            issue(3),
            issue(4, status="In progress", labels=["ready to ride on"]),
            issue(5, status="In review"),
        ])
        result = self.run_script("sync", "--dry-run", "--repo", "owner/repo")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.patch_calls(), [])
        self.assertIn("WOULD SET #1 none → In review", result.stdout)
        self.assertIn("WOULD SET #3 none → Backlog", result.stdout)
        self.assertNotIn("WOULD SET #2", result.stdout)
        self.assertNotIn("WOULD SET #4", result.stdout)
        self.assertNotIn("WOULD SET #5", result.stdout)
        self.assertEqual(
            result.stdout.splitlines()[-1],
            "SYNC owner/repo: 5 open, 2 would set (1 In review, 0 Todo, "
            "0 In progress, 1 Backlog), 3 unchanged, 0 skipped, 0 ignored",
        )

    def test_forward_only_and_foreign_skip(self):
        self.write_state([
            issue(10, status="In progress", labels=["ready to ride on"]),
            issue(11, status="In review"),
            issue(12, status="Backlog", labels=["owner-verdict"]),
            issue(13),
            issue(14, status="Draft", labels=["ready to ride on"]),
            issue(15, labels=["in progress"]),
            issue(16, labels=["ready to ride on"]),
            issue(17, status="Blocked", labels=["owner-verdict"]),
        ])
        result = self.run_script("sync", "--repo", "owner/repo")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            sorted((c[3], c[5]) for c in self.patch_calls()),
            [
                ("repos/owner/repo/issues/12", "status=In review"),
                ("repos/owner/repo/issues/13", "status=Backlog"),
                ("repos/owner/repo/issues/15", "status=In progress"),
                ("repos/owner/repo/issues/16", "status=Todo"),
            ],
        )
        self.assertIn("SKIP #14 (status Draft is not managed here)", result.stdout)
        self.assertIn("SKIP #17 (status Blocked is not managed here)", result.stdout)
        self.assertIn("STATUS #12 Backlog → In review", result.stdout)
        self.assertIn("STATUS #13 none → Backlog", result.stdout)
        self.assertIn("STATUS #15 none → In progress", result.stdout)
        self.assertIn("STATUS #16 none → Todo", result.stdout)
        self.assertEqual(
            result.stdout.splitlines()[-1],
            "SYNC owner/repo: 8 open, 4 set (1 In review, 1 Todo, 1 In progress, "
            "1 Backlog), 2 unchanged, 2 skipped, 0 ignored",
        )

    def test_pull_requests_are_dropped(self):
        self.write_state([
            issue(1, labels=["ready to ride on"]),
            issue(2, pull_request=True, labels=["ready to ride on"]),
        ])
        result = self.run_script("sync", "--dry-run", "--repo", "owner/repo")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("#2", result.stdout)
        self.assertEqual(
            result.stdout.splitlines()[-1],
            "SYNC owner/repo: 1 open, 1 would set (0 In review, 1 Todo, "
            "0 In progress, 0 Backlog), 0 unchanged, 0 skipped, 0 ignored",
        )
        self.assertEqual(self.patch_calls(), [])

    def test_pagination_stops_after_a_short_page(self):
        self.write_state([issue(n) for n in range(1, 104)])
        result = self.run_script("sync", "--dry-run", "--repo", "owner/repo")
        self.assertEqual(result.returncode, 0, result.stderr)
        list_calls = [c for c in self.calls() if "?" in c[-1]]
        self.assertEqual(
            [c[1] for c in list_calls],
            [
                "repos/owner/repo/issues?state=open&per_page=100&page=1",
                "repos/owner/repo/issues?state=open&per_page=100&page=2",
            ],
        )
        self.assertEqual(
            result.stdout.splitlines()[-1],
            "SYNC owner/repo: 103 open, 103 would set (0 In review, 0 Todo, "
            "0 In progress, 103 Backlog), 0 unchanged, 0 skipped, 0 ignored",
        )

    def test_continues_after_an_ignored_write_with_exit_3(self):
        self.write_state([
            issue(1, labels=["owner-verdict"]),
            issue(2, labels=["ready to ride on"]),
        ])
        result = self.run_script(
            "sync", "--repo", "owner/repo", env={"FAKE_GH_IGNORE": "1"},
        )
        self.assertEqual(result.returncode, 3)
        self.assertIn(
            "STATUS #1 IGNORED: wanted In review, is none "
            "(no permission, or issue statuses unavailable in this repository)",
            result.stdout,
        )
        self.assertIn("STATUS #2 none → Todo", result.stdout)
        self.assertEqual(
            result.stdout.splitlines()[-1],
            "SYNC owner/repo: 2 open, 1 set (0 In review, 1 Todo, "
            "0 In progress, 0 Backlog), 0 unchanged, 0 skipped, 1 ignored",
        )

    def test_single_issue_happy_path_exact_get_and_one_patch(self):
        self.write_state([
            issue(129, labels=["owner-verdict"]),
            issue(130, labels=["open questions"]),
        ])
        result = self.run_script("sync", "129", "--repo", "owner/repo")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(["api", "repos/owner/repo/issues/129"], self.calls())
        self.assertEqual(
            self.patch_calls(),
            [["api", "--method", "PATCH", "repos/owner/repo/issues/129",
              "-f", "status=In review"]],
        )
        self.assertIn("STATUS #129 none → In review", result.stdout)
        self.assertEqual(
            result.stdout.splitlines()[-1],
            "SYNC owner/repo #129: 1 open, 1 set (1 In review, 0 Todo, "
            "0 In progress, 0 Backlog), 0 unchanged, 0 skipped, 0 ignored",
        )

    def test_single_issue_unchanged_writes_nothing(self):
        self.write_state([
            issue(129, status="In review", labels=["owner-verdict"]),
        ])
        result = self.run_script("sync", "129", "--repo", "owner/repo")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.patch_calls(), [])
        self.assertEqual(
            result.stdout.strip(),
            "SYNC owner/repo #129: 1 open, 0 set (0 In review, 0 Todo, "
            "0 In progress, 0 Backlog), 1 unchanged, 0 skipped, 0 ignored",
        )

    def test_single_issue_foreign_status_skips(self):
        self.write_state([
            issue(129, status="Blocked", labels=["owner-verdict"]),
        ])
        result = self.run_script("sync", "129", "--repo", "owner/repo")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.patch_calls(), [])
        self.assertIn(
            "SKIP #129 (status Blocked is not managed here)", result.stdout
        )
        self.assertEqual(
            result.stdout.splitlines()[-1],
            "SYNC owner/repo #129: 1 open, 0 set (0 In review, 0 Todo, "
            "0 In progress, 0 Backlog), 0 unchanged, 1 skipped, 0 ignored",
        )

    def test_single_issue_closed_exits_2_without_write(self):
        self.write_state([issue(129, state="closed", status="Done")])
        result = self.run_script("sync", "129", "--repo", "owner/repo")
        self.assertEqual(result.returncode, 2)
        self.assertIn("closed", result.stderr)
        self.assertEqual(self.patch_calls(), [])

    def test_single_issue_dry_run_writes_nothing(self):
        self.write_state([issue(129, labels=["owner-verdict"])])
        result = self.run_script("sync", "129", "--dry-run", "--repo", "owner/repo")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.patch_calls(), [])
        self.assertIn("WOULD SET #129 none → In review", result.stdout)
        self.assertEqual(
            result.stdout.splitlines()[-1],
            "SYNC owner/repo #129: 1 open, 1 would set (1 In review, 0 Todo, "
            "0 In progress, 0 Backlog), 0 unchanged, 0 skipped, 0 ignored",
        )

    def test_single_issue_ignored_write_exits_3(self):
        self.write_state([issue(129, labels=["owner-verdict"])])
        result = self.run_script(
            "sync", "129", "--repo", "owner/repo",
            env={"FAKE_GH_IGNORE": "129"},
        )
        self.assertEqual(result.returncode, 3)
        self.assertIn(
            "STATUS #129 IGNORED: wanted In review, is none "
            "(no permission, or issue statuses unavailable in this repository)",
            result.stdout,
        )
        self.assertEqual(
            result.stdout.splitlines()[-1],
            "SYNC owner/repo #129: 1 open, 0 set (0 In review, 0 Todo, "
            "0 In progress, 0 Backlog), 0 unchanged, 0 skipped, 1 ignored",
        )

    def test_no_repo_exits_2(self):
        self.write_state([])
        result = self.run_script("show", env={"FAKE_GH_NO_REPO": "1"})
        self.assertEqual(result.returncode, 2)
        self.assertIn("--repo", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_malformed_repo_exits_2_without_gh_call(self):
        self.write_state([])
        for bad in ("owner", "owner/repo/extra", "bad repo/x", "/repo"):
            for command in (
                ("show", "--repo", bad),
                ("sync", "--dry-run", "--repo", bad),
                ("set", "1", "Todo", "--repo", bad),
            ):
                result = self.run_script(*command)
                self.assertEqual(result.returncode, 2, command)
                self.assertIn("--repo", result.stderr, command)
        self.assertEqual(self.calls(), [])

    def test_failing_gh_exits_4_without_traceback(self):
        self.write_state([issue(1)])
        for command in (
            ("sync", "--repo", "owner/repo"),
            ("show", "--repo", "owner/repo"),
        ):
            result = self.run_script(
                *command, env={"FAKE_GH_FAIL": "api repos/owner/repo/issues?state=open"},
            )
            self.assertEqual(result.returncode, 4, command)
            self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(len(result.stderr.strip().splitlines()), 1)
            self.assertIn("gh api failed", result.stderr)


class NonObjectResponseTest(FakeGhCase):
    def test_non_object_get_and_patch_exit_4_without_traceback(self):
        self.write_state([
            issue(7, status="Backlog", labels=["owner-verdict"]),
        ])
        cases = (
            (("set", "7", "In review", "--repo", "owner/repo"), "FAKE_GH_RAW_GET"),
            (("sync", "7", "--repo", "owner/repo"), "FAKE_GH_RAW_GET"),
            (("set", "7", "In review", "--repo", "owner/repo"), "FAKE_GH_RAW_PATCH"),
            (("sync", "7", "--repo", "owner/repo"), "FAKE_GH_RAW_PATCH"),
        )
        for command, variable in cases:
            for raw in ("null", "[]"):
                with self.subTest(command=command, variable=variable, raw=raw):
                    result = self.run_script(*command, env={variable: raw})
                    self.assertEqual(result.returncode, 4)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertEqual(len(result.stderr.strip().splitlines()), 1)
                    self.assertIn(
                        "expected an issue object from gh api", result.stderr
                    )


class SkillTextPinsTest(unittest.TestCase):
    def test_issue_workflow_owns_the_status_section(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("## Ticket Status (second axis)", text)
        start = text.index("## Issue Completion (Dauerzustand)")
        section = text.index("## Ticket Status (second axis)")
        end = text.index("## Issue Creation Guidance")
        self.assertLess(start, section)
        self.assertLess(section, end)
        body = text[section:end].splitlines()
        self.assertLessEqual(len(body), 40)
        for needle in (
            'STATUS="python3 $HOME/.config/opencode/skills/issue-workflow/scripts/issue-status.py"',
            "`In review`", "`In progress`", "`Todo`", "`Backlog`",
            "`owner-verdict`", "`reporter-verdict`", "`ready to ride on`",
            "$STATUS set", "$STATUS sync [<N>] [--dry-run]",
            "$STATUS show", "remove the verdict label first",
            "`gh issue close`",
        ):
            self.assertIn(needle, "\n".join(body), needle)
        start_mode = text[text.index("### 1. `start`"):text.index("### 2. `commit`")]
        self.assertIn("`In progress`", start_mode)
        done = text[text.index("## Done when"):]
        self.assertIn("status", done.lower())

    def test_issue_pipeline_points_at_the_owner(self):
        text = PIPELINE.read_text(encoding="utf-8")
        self.assertIn(
            'STATUS="python3 $HOME/.config/opencode/skills/issue-workflow/scripts/issue-status.py"',
            text,
        )
        self.assertIn('"Ticket Status"', text)
        self.assertIn("$STATUS set", text)
        handoff = text[text.index("### Triage hand-off"):text.index("## Phase 2")]
        self.assertIn("`Todo`", handoff)
        phase3 = text[text.index("## Phase 3"):text.index("## Phase 4")]
        self.assertIn("`In progress`", phase3)
        phase5 = text[text.index("## Phase 5"):text.index("## Report")]
        self.assertIn("`In review`", phase5)
        done = text[text.index("## Done when"):]
        self.assertIn("status", done.lower())

    def test_triage_skill_sets_the_status(self):
        text = TRIAGE.read_text(encoding="utf-8")
        self.assertIn(
            "python3 $HOME/.config/opencode/skills/issue-workflow/scripts/issue-status.py sync <N> --repo <R>",
            text,
        )
        self.assertIn("Ticket Status", text)
        self.assertIn("issue-workflow", text)
        self.assertNotIn("issue-status.py set", text)
        self.assertNotIn("⇒ `Todo`", text)
        self.assertNotIn("⇒ `Backlog`", text)
        done = text[text.index("## Done when"):]
        self.assertIn("issue-status.py sync <N>", done)

    def test_orchestration_constraint_names_the_status(self):
        text = ORCHESTRATION.read_text(encoding="utf-8")
        constraints = text[text.index("## Constraints"):]
        self.assertIn(
            'python3 $HOME/.config/opencode/skills/issue-workflow/scripts/issue-status.py set <N> "In progress" --repo <owner>/<repo>',
            constraints,
        )
        self.assertIn("`In progress`", constraints)
        self.assertIn("issue-workflow", constraints)
        self.assertIn("Ticket Status", constraints)

    def test_labeler_agent_and_agents_md_name_the_status(self):
        agent = LABELER.read_text(encoding="utf-8")
        self.assertIn(
            "python3 $HOME/.config/opencode/skills/issue-workflow/scripts/issue-status.py sync <N> --repo <R>",
            agent,
        )
        self.assertIn("Ticket Status", agent)
        self.assertNotIn("issue-status.py set", agent)
        self.assertNotIn("`Todo`", agent)
        self.assertNotIn("`Backlog`", agent)
        for pattern in (
            'resource: "python3 $HOME/.config/opencode/skills/issue-workflow/scripts/issue-status.py sync *"',
            'resource: "python3 ~/.config/opencode/skills/issue-workflow/scripts/issue-status.py sync *"',
        ):
            self.assertIn(pattern, agent)
        # A wildcard inside the script path lets `..` reach an agent-writable
        # directory, so the path part of these rules has to stay fixed.
        self.assertNotIn('resource: "python3 /home/*/', agent)
        self.assertNotIn('resource: "python3 */issue-status.py *"', agent)
        agents = AGENTS.read_text(encoding="utf-8")
        self.assertIn("issue-status.py sync", agents)
        self.assertIn("label axis", agents)
        self.assertIn("status axis", agents)


if __name__ == "__main__":
    unittest.main()
