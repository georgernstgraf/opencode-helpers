"""Guards the issue pipeline (`/issue <N>` → `issue-pipeline` skill).

Four things are pinned here, all host-independent:

1. The loop cap lives in a script, not in the model's memory. `pipeline-state.py`
   must escalate at the fifth contested verdict, leave a loop only on an
   approved verdict, and refuse a phase jump that skips a precondition.
2. Every state subcommand accepts an explicit `--repo`/`--issue` selector so
   parallel pipelines in the shared per-user tmpdir cannot collide; `archive`
   moves only a `closing` state file into `issue-pipeline/archive/`.
3. The reviewer comes from another model family than the planner and the
   worker (a same-family reviewer shares the planner's blind spots), and
   every agent file pins its model explicitly — an unpinned sub-agent would
   silently follow the newest catalog model.
4. The model table in the skill and the agent files never drift apart.
"""

import importlib.util
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "issue-pipeline" / "scripts" / "pipeline-state.py"
SKILL = ROOT / "skills" / "issue-pipeline" / "SKILL.md"
AGENTS = ROOT / "agents"

PLANNER = "issue-planner"
REVIEWER = "issue-reviewer"
WORKER = "issue-worker"

MODEL = re.compile(r"^[a-z0-9][a-z0-9._-]*/[A-Za-z0-9][A-Za-z0-9._:-]*(#[a-z]+)?$")
FIELD = r"^\s*{field}\s*:\s*(.+?)\s*$"


def frontmatter(text):
    """The raw YAML frontmatter block of an agent file (no delimiters)."""
    if not text.startswith("---"):
        raise AssertionError("no frontmatter")
    return text[3 : text.index("\n---", 3)]


def field(text, name):
    match = re.search(FIELD.format(field=name), text, re.MULTILINE)
    return match.group(1).strip().strip('"\'') if match else None


def run(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], capture_output=True, text=True
    )


def family(model):
    return model.split("/", 1)[1].split("-", 1)[0]


NEW_STATE = "NEW planning (no local state — check the ticket for a triage plan first)"
APPROVED = {"verdict": "approved", "blocking": [], "non_blocking": []}
OBJECTED = {
    "verdict": "objections",
    "blocking": [{"id": "B1", "location": "a.py:1", "problem": "p",
                  "evidence": "e", "required_change": "r"}],
    "non_blocking": [],
}


class AgentPinTest(unittest.TestCase):
    def test_every_agent_pins_mode_and_model(self):
        offenders = []
        for path in sorted(AGENTS.glob("*.md")):
            head = frontmatter(path.read_text(encoding="utf-8"))
            if not field(head, "description"):
                offenders.append("{}: no description".format(path.stem))
            if field(head, "mode") not in ("primary", "subagent", "all"):
                offenders.append("{}: no valid mode".format(path.stem))
            model = field(head, "model")
            if not model or not MODEL.match(model):
                offenders.append("{}: no pinned provider/model".format(path.stem))
        self.assertEqual(offenders, [], "; ".join(offenders))

    def test_reviewer_is_from_another_family_than_flash_agents(self):
        models = {
            name: field(frontmatter((AGENTS / (name + ".md")).read_text(
                encoding="utf-8")), "model")
            for name in (PLANNER, REVIEWER, WORKER)
        }
        self.assertEqual(family(models[REVIEWER]), "glm", models)
        self.assertNotEqual(family(models[REVIEWER]), family(models[PLANNER]))
        self.assertNotEqual(family(models[REVIEWER]), family(models[WORKER]))

    def test_skill_text_does_not_repeat_an_agent_pin(self):
        """Inverted drift guard: since 72af3bd the frontmatter is the single
        source of truth for the model — the skill text names NO pin, but must
        still reference every agent file."""
        skill = SKILL.read_text(encoding="utf-8")
        leaked = [
            "{}: {}".format(name, field(frontmatter((AGENTS / (name + ".md"))
                .read_text(encoding="utf-8")), "model"))
            for name in (PLANNER, REVIEWER, WORKER)
            if field(frontmatter((AGENTS / (name + ".md")).read_text(
                encoding="utf-8")), "model") in skill
        ]
        self.assertEqual(leaked, [], "skill text repeats an agent pin")
        missing = [
            name for name in (PLANNER, REVIEWER, WORKER)
            if "agents/{}.md".format(name) not in skill
        ]
        self.assertEqual(missing, [], "skill table drifted from agents/")

    def test_flash_roles_run_on_the_flash_model(self):
        for name in (PLANNER, WORKER):
            head = frontmatter((AGENTS / (name + ".md")).read_text(encoding="utf-8"))
            self.assertEqual(field(head, "model"),
                             "deepseek/deepseek-flash#high", name)


class ReviewerHygieneTest(unittest.TestCase):
    """The reviewer costs its whole context on every tool round, so the agent
    file pins reading discipline and phase 2 starts fresh after the sieve."""

    def test_reviewer_carries_reading_discipline(self):
        text = (AGENTS / (REVIEWER + ".md")).read_text(encoding="utf-8")
        for needle in ("Lesedisziplin", "rg -n", "sed -n 'a,bp'",
                       "git diff -U2", "git diff --stat"):
            self.assertIn(needle, text)

    def test_plan_review_starts_fresh_after_the_sieve(self):
        skill = SKILL.read_text(encoding="utf-8")
        self.assertNotIn("skips its cold read", skill)
        self.assertIn("never reused", skill)

    def test_command_leaves_the_sessions_to_the_skill(self):
        """/issue restated the per-level split; #176 then moved the plan review
        to a fresh session and the command kept the old sentence (#182)."""
        command = (ROOT / "commands" / "issue.md").read_text(encoding="utf-8")
        flat = " ".join(command.split())
        self.assertIn("The skill owns", flat)
        self.assertNotIn("Frage-Sieb", flat)
        self.assertNotIn("per level", flat)


class TriageHandoffTest(unittest.TestCase):
    """A triaged issue carries a marker plan comment and one triage label;
    `/issue <N>` adopts it instead of re-running planner and Frage-Sieb."""

    def test_skill_pins_the_triage_handoff(self):
        skill = SKILL.read_text(encoding="utf-8")
        for needle in (
            "Triage hand-off",
            "<!-- issue-triage-plan -->",
            "Triage-Ergebnis",
            "Verbleibende Owner-Fragen",
            "Bereits geklärt",
            "ADOPTED open questions",
            "ADOPTED ready to ride on",
            "open questions",
            "ready to ride on",
            "in place",
            "never `gh issue comment`",
            "not plan-reviewed yet",
            "go straight to phase 3",
            "$STATE adopt $TARGET",
        ):
            self.assertIn(needle, skill, needle)

    def test_triage_skill_points_at_the_handoff(self):
        triage = (ROOT / "skills" / "issue-triage" / "SKILL.md").read_text(
            encoding="utf-8")
        flat = " ".join(triage.split())
        self.assertIn("Triage hand-off", flat)
        self.assertIn("ohne Planner und Frage-Sieb neu zu starten", flat)
        self.assertIn("Marker-Kommentar", flat)


class TmpDirTest(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("pipeline_state", SCRIPT)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)

    def test_creates_private_per_user_directory(self):
        with tempfile.TemporaryDirectory() as base:
            path = self.module.user_tmpdir(base=base, user="alice")
            self.assertEqual(path, os.path.join(base, "opencode-alice"))
            self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o700)
            self.assertEqual(self.module.user_tmpdir(base=base, user="alice"), path)

    def test_falls_back_when_the_name_belongs_to_someone_else(self):
        with tempfile.TemporaryDirectory() as base:
            taken = os.path.join(base, "opencode-alice")
            os.mkdir(taken)
            real = os.stat(taken)
            foreign = mock.Mock(st_uid=real.st_uid + 1, st_mode=real.st_mode)
            with mock.patch.object(os, "stat", return_value=foreign):
                result = self.module.user_tmpdir(base=base, user="alice")
            self.assertNotEqual(result, taken)
            self.assertTrue(result.startswith(os.path.join(base, "opencode-alice-")))


class PipelineStateTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = self._tmp.name
        self.repo = os.path.join(self.base, "repo")
        os.mkdir(self.repo)
        self.args = ["--tmpdir", self.base]

    def state(self, *args):
        return run(*self.args, *args)

    def init(self):
        return self.state("init", "--repo", "owner/repo", "--issue", "7")

    def enter(self, phase):
        return self.state("enter", "--phase", phase)

    def verdict(self, phase, payload):
        path = os.path.join(self.base, "verdict.json")
        with open(path, "w", encoding="utf-8") as handle:
            if isinstance(payload, str):
                handle.write(payload)
            else:
                json.dump(payload, handle)
        return self.state("verdict", "--phase", phase, "--file", path)

    def rounds(self):
        return json.loads(self.state("show").stdout)["rounds"]

    def test_documented_snippet_runs_verbatim(self):
        """The STATE/TARGET lines of SKILL.md run as written. A `~` inside the
        double-quoted assignment stays literal, so `$STATE` looked for
        `<cwd>/~/.config/…` (#182)."""
        lines = [
            line for line in SKILL.read_text(encoding="utf-8").splitlines()
            if line.startswith(("STATE=", "TARGET=")) or line == "$STATE init $TARGET"
        ]
        self.assertEqual(len(lines), 3, lines)
        home = os.path.join(self.base, "home")
        skills = os.path.join(home, ".config", "opencode", "skills")
        os.makedirs(skills)
        os.symlink(ROOT / "skills" / "issue-pipeline",
                   os.path.join(skills, "issue-pipeline"))
        script = "\n".join(
            line.replace("<dir>", self.base)
                .replace("<owner>/<repo>", "owner/repo")
                .replace("<N>", "7")
            for line in lines
        )
        result = subprocess.run(
            ["bash", "-c", script], cwd=self.repo,
            env=dict(os.environ, HOME=home), capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.startswith("NEW planning"), result.stdout)
        self.assertEqual(json.loads(self.state("show").stdout)["issue"], "7")

    def test_init_is_idempotent(self):
        self.assertEqual(self.init().stdout.strip(), NEW_STATE)
        self.assertEqual(self.init().stdout.strip(), "RESUME planning")

    def test_loops_need_their_precondition(self):
        self.init()
        self.assertNotEqual(self.enter("plan_review").returncode, 0)
        self.state("comment", "--id", "42")
        self.assertEqual(self.enter("plan_review").stdout.strip(), "ENTER plan_review")
        self.assertNotEqual(self.enter("code_review").returncode, 0)

    def test_code_review_needs_a_base_commit(self):
        self.init()
        self.state("comment", "--id", "42")
        self.enter("plan_review")
        self.verdict("plan_review", APPROVED)
        self.assertNotEqual(self.enter("code_review").returncode, 0)
        self.state("base", "--sha", "abc123")
        self.assertEqual(self.enter("code_review").stdout.strip(), "ENTER code_review")

    def test_base_is_refused_outside_the_implementation_phase(self):
        self.init()
        self.assertNotEqual(self.state("base", "--sha", "abc123").returncode, 0)

    def test_three_contested_rounds_escalate(self):
        self.init()
        self.state("comment", "--id", "42")
        self.enter("plan_review")
        self.assertEqual(self.verdict("plan_review", OBJECTED).stdout.strip(),
                         "CONTINUE 1/5: 1 blocking")
        self.assertEqual(self.verdict("plan_review", OBJECTED).stdout.strip(),
                         "CONTINUE 2/5: 1 blocking")
        self.assertEqual(self.verdict("plan_review", OBJECTED).stdout.strip(),
                         "CONTINUE 3/5: 1 blocking")
        self.assertEqual(self.verdict("plan_review", OBJECTED).stdout.strip(),
                         "CONTINUE 4/5: 1 blocking")
        self.assertEqual(self.verdict("plan_review", OBJECTED).stdout.strip(),
                         "ESCALATE plan_review cap 5 reached: 1 blocking")
        self.assertEqual(self.rounds()["plan_review"], 5)
        self.assertEqual(json.loads(self.state("show").stdout)["phase"], "plan_review")

    def test_no_verdict_is_accepted_after_the_cap(self):
        self.init()
        self.state("comment", "--id", "42")
        self.enter("plan_review")
        for _ in range(5):
            self.verdict("plan_review", OBJECTED)
        result = self.verdict("plan_review", APPROVED)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.rounds()["plan_review"], 5)

    def test_approval_opens_the_next_phase(self):
        self.init()
        self.state("comment", "--id", "42")
        self.enter("plan_review")
        self.assertEqual(self.verdict("plan_review", OBJECTED).returncode, 0)
        self.assertEqual(self.verdict("plan_review", APPROVED).stdout.strip(),
                         "APPROVED after round 2 -> implementation")
        self.assertEqual(self.state("verdict", "--phase", "plan_review", "--file",
                                    os.devnull).returncode, 3)
        self.state("base", "--sha", "abc123")
        self.enter("code_review")
        self.assertEqual(self.verdict("code_review", APPROVED).stdout.strip(),
                         "APPROVED after round 1 -> closing")

    def test_invalid_verdicts_are_rejected_without_counting(self):
        self.init()
        self.state("comment", "--id", "42")
        self.enter("plan_review")
        bad = [
            "not json",
            {"verdict": "objections"},
            {"verdict": "maybe", "blocking": [], "non_blocking": []},
            {"verdict": "approved", "blocking": OBJECTED["blocking"], "non_blocking": []},
            {"verdict": "objections", "blocking": [], "non_blocking": []},
            {"verdict": "objections", "blocking": "B1", "non_blocking": []},
        ]
        for payload in bad:
            result = self.verdict("plan_review", payload)
            self.assertNotEqual(result.returncode, 0, payload)
            self.assertTrue(result.stderr.strip(), payload)
        self.assertEqual(self.rounds()["plan_review"], 0)

    def test_commands_without_a_state_file_are_refused(self):
        self.assertNotEqual(self.state("show").returncode, 0)
        self.assertNotEqual(self.enter("plan_review").returncode, 0)
        self.assertNotEqual(self.state("base", "--sha", "abc123").returncode, 0)

    def test_second_state_file_is_harmless_with_an_explicit_selector(self):
        self.assertEqual(self.state("init", "--repo", "owner/repo", "--issue", "7")
                         .stdout.strip(), NEW_STATE)
        self.assertEqual(self.state("init", "--repo", "other/repo", "--issue", "9")
                         .stdout.strip(), NEW_STATE)
        result = self.state("show", "--repo", "owner/repo", "--issue", "7")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["repo"], "owner/repo")
        self.assertEqual(json.loads(result.stdout)["issue"], "7")
        result = self.state("comment", "--repo", "other/repo", "--issue", "9",
                            "--id", "42")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "COMMENT 42")
        self.assertEqual(
            json.loads(self.state("show", "--repo", "owner/repo", "--issue", "7")
                       .stdout)["comment"],
            None,
        )
        self.assertEqual(
            json.loads(self.state("show", "--repo", "other/repo", "--issue", "9")
                       .stdout)["comment"],
            "42",
        )

    def test_selectorless_call_with_two_state_files_names_the_selector(self):
        self.init()
        self.state("init", "--repo", "other/repo", "--issue", "9")
        result = self.state("show")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--repo", result.stderr)

    def test_a_half_selector_is_refused(self):
        self.init()
        for extra in (("--repo", "owner/repo"), ("--issue", "7")):
            result = self.state("show", *extra)
            self.assertNotEqual(result.returncode, 0, extra)
            self.assertIn("together", result.stderr, extra)

    def test_explicit_selector_without_a_state_file_points_to_init(self):
        result = self.state("show", "--repo", "absent/repo", "--issue", "1")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("init", result.stderr)

    def test_every_state_subcommand_accepts_the_selector(self):
        self.init()
        self.state("comment", "--repo", "owner/repo", "--issue", "7", "--id", "42")
        verdict = os.path.join(self.base, "approved.json")
        with open(verdict, "w", encoding="utf-8") as handle:
            json.dump(APPROVED, handle)
        selector = ("--repo", "owner/repo", "--issue", "7")
        calls = [
            ("show",),
            ("adopt", "--comment", "42", "--label", "open questions"),
            ("comment", "--id", "42"),
            ("session", "--role", "planner", "--id", "ses_a"),
            ("enter", "--phase", "plan_review"),
            ("base", "--sha", "abc123"),
            ("verdict", "--phase", "plan_review", "--file", verdict),
            ("budget", "--phase", "plan_review", "--rounds", "3"),
            ("phase", "--set", "planning"),
            ("archive",),
        ]
        for call in calls:
            result = self.state(call[0], *selector, *call[1:])
            self.assertNotIn("unrecognized arguments", result.stderr, call)

    def test_adopt_open_questions_records_comment_and_stays_planning(self):
        self.init()
        result = self.state("adopt", "--comment", "8076738860",
                            "--label", "open questions")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "ADOPTED open questions")
        state = json.loads(self.state("show").stdout)
        self.assertEqual(state["phase"], "planning")
        self.assertEqual(state["comment"], "8076738860")
        self.assertEqual(state["triage"], "open questions")
        self.assertNotEqual(self.state("adopt", "--comment", "2",
                                      "--label", "open questions").returncode, 0)

    def test_adopt_ready_to_ride_jumps_to_implementation(self):
        self.init()
        result = self.state("adopt", "--comment", "8076738861",
                            "--label", "ready to ride on")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "ADOPTED ready to ride on")
        state = json.loads(self.state("show").stdout)
        self.assertEqual(state["phase"], "implementation")
        self.assertEqual(state["comment"], "8076738861")
        self.assertEqual(state["triage"], "ready to ride on")
        self.assertEqual(self.state("base", "--sha", "abc123").returncode, 0)
        self.assertEqual(self.enter("code_review").stdout.strip(), "ENTER code_review")

    def test_adopt_is_refused_outside_planning_and_for_unknown_labels(self):
        self.init()
        self.state("comment", "--id", "42")
        self.enter("plan_review")
        result = self.state("adopt", "--comment", "43",
                            "--label", "ready to ride on")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("planning", result.stderr)
        result = self.state("init", "--repo", "owner/other", "--issue", "8")
        self.assertEqual(result.stdout.strip(), NEW_STATE)
        bad = self.state("adopt", "--comment", "43", "--label", "closed",
                         "--repo", "owner/other", "--issue", "8")
        self.assertNotEqual(bad.returncode, 0)
        state = json.loads(self.state(
            "show", "--repo", "owner/other", "--issue", "8").stdout)
        self.assertEqual(state["phase"], "planning")
        self.assertIsNone(state["comment"])

    def test_adopt_accepts_the_selector(self):
        self.init()
        selector = ("--repo", "owner/repo", "--issue", "7")
        result = self.state("adopt", *selector, "--comment", "42",
                            "--label", "ready to ride on")
        self.assertEqual(result.returncode, 0, result.stderr)
        state = json.loads(self.state("show", *selector).stdout)
        self.assertEqual(state["phase"], "implementation")

    def test_session_ids_are_recorded_per_role_and_can_be_replaced(self):
        self.init()
        self.assertEqual(
            self.state("session", "--role", "planner", "--id", "ses_a").stdout.strip(),
            "SESSION planner=ses_a",
        )
        self.assertEqual(
            self.state("session", "--role", "planner", "--id", "ses_b").stdout.strip(),
            "SESSION planner=ses_b",
        )
        self.state("session", "--role", "reviewer_a", "--id", "ses_c")
        sessions = json.loads(self.state("show").stdout)["sessions"]
        self.assertEqual(sessions, {"planner": "ses_b", "reviewer_a": "ses_c"})
        for role, session_id in (("unknown", "ses_x"), ("planner", "not-a-session")):
            result = self.state("session", "--role", role, "--id", session_id)
            self.assertNotEqual(result.returncode, 0)

    def test_state_file_lives_outside_the_repository(self):
        self.init()
        self.state("comment", "--id", "42")
        self.assertEqual(os.listdir(self.repo), [])
        self.assertEqual(
            sorted(os.listdir(os.path.join(self.base, "issue-pipeline"))),
            ["owner-repo-7.json"],
        )


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = self._tmp.name
        self.folder = os.path.join(self.base, "issue-pipeline")
        self.source = os.path.join(self.folder, "owner-repo-7.json")
        self.archived = os.path.join(self.folder, "archive", "owner-repo-7.json")

    def state(self, *args):
        return run("--tmpdir", self.base, *args)

    def closing(self):
        self.state("init", "--repo", "owner/repo", "--issue", "7")
        self.state("phase", "--repo", "owner/repo", "--issue", "7", "--set", "closing")

    def test_archive_moves_a_closing_state(self):
        self.closing()
        result = self.state("archive", "--repo", "owner/repo", "--issue", "7")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "ARCHIVED owner-repo-7.json")
        self.assertFalse(os.path.exists(self.source))
        self.assertTrue(os.path.isfile(self.archived))

    def test_archive_refuses_an_active_pipeline(self):
        self.state("init", "--repo", "owner/repo", "--issue", "7")
        result = self.state("archive", "--repo", "owner/repo", "--issue", "7")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("closing", result.stderr)
        self.assertTrue(os.path.isfile(self.source))
        self.assertFalse(os.path.exists(self.archived))

    def test_init_creates_a_fresh_state_after_archive(self):
        self.closing()
        self.state("archive", "--repo", "owner/repo", "--issue", "7")
        result = self.state("init", "--repo", "owner/repo", "--issue", "7")
        self.assertEqual(result.stdout.strip(), NEW_STATE)

    def test_state_enumeration_ignores_the_archive_folder(self):
        self.closing()
        self.state("archive", "--repo", "owner/repo", "--issue", "7")
        self.state("init", "--repo", "other/repo", "--issue", "9")
        result = self.state("show")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["repo"], "other/repo")


if __name__ == "__main__":
    unittest.main()
