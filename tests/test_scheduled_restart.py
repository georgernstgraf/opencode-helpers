"""Hermetic tests for the scheduled opencode restart: hooks/schedule-restart.sh
wired into hooks/pre-push (after a push) and hooks/post-merge (after a pull
that brought commits in).

The scheduler runs a detached, delayed `opencode service restart` via
`systemd-run --user` - but only on clones that opt in with a `.git/opencode`
symlink pointing at the opencode binary (absolute path, no PATH search).
Everything here runs against a throwaway HOME and a throwaway repository
copy, with `systemd-run`, `systemctl` and the opencode binary replaced by
recording stubs; nothing touches the real ~/.config, the real units, or the
network, and no service is ever actually restarted.
"""

import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOKS = os.path.join(ROOT, "hooks")
HOOK_SCRIPTS = ("pre-push", "post-merge", "sync-units.sh",
                "schedule-restart.sh")

REFS = "refs/heads/main deadbeef refs/heads/main cafebabe\n"

ALPHA = """\
[Unit]
Description=alpha test unit

[Service]
Type=oneshot
ExecStart=/bin/true
"""

ALPHA_NEW = """\
[Unit]
Description=alpha test unit (updated)

[Service]
Type=oneshot
ExecStart=/bin/true
"""

# Tools the wrappers and the shared scripts need; symlinked into a private
# PATH so that no real systemd-run/systemctl/opencode can leak in from the
# host.
TOOLS = ("bash", "sh", "git", "grep", "cmp", "cp", "mkdir", "basename",
         "dirname", "cat", "rm", "chmod", "mv", "sed", "env", "readlink")

SYSTEMD_RUN_STUB = """\
#!/bin/sh
# A failed systemd-run creates no unit - only successful calls schedule.
if [ "${SYSTEMD_RUN_EXIT:-0}" = "0" ]; then
    printf 'systemd-run %s\\n' "$*" >> "$RECORD"
fi
exit "${SYSTEMD_RUN_EXIT:-0}"
"""

SYSTEMCTL_STUB = """\
#!/bin/sh
printf 'systemctl %s\\n' "$*" >> "$RECORD"
exit 0
"""

OPENCODE_STUB = """\
#!/bin/sh
printf 'opencode %s\\n' "$*" >> "$RECORD"
exit 0
"""


@unittest.skipUnless(os.name == "posix", "the hooks are POSIX bash scripts")
class ScheduledRestartTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="sched-restart-test-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.home = os.path.join(self.tmp, "home")
        self.runtime = os.path.join(self.tmp, "runtime")
        self.record = os.path.join(self.tmp, "calls.log")
        os.makedirs(self.home)
        os.makedirs(self.runtime)

        self.tools = os.path.join(self.tmp, "tools")
        os.makedirs(self.tools)
        for name in TOOLS:
            found = shutil.which(name)
            if found:
                os.symlink(found, os.path.join(self.tools, name))

        self.stubs = os.path.join(self.tmp, "stubs")
        os.makedirs(self.stubs)
        self._stub("systemd-run", SYSTEMD_RUN_STUB)
        self._stub("systemctl", SYSTEMCTL_STUB)
        self.opencode_stub = self._stub("opencode", OPENCODE_STUB)

        self.path = self.stubs + os.pathsep + self.tools
        self.install_unit()

    # ----------------------------------------------------------- fixtures --

    def _stub(self, name, body):
        path = os.path.join(self.stubs, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(body)
        os.chmod(path, 0o755)
        return path

    def install_unit(self):
        dest = os.path.join(self.home, ".config", "systemd", "user")
        os.makedirs(dest, exist_ok=True)
        with open(os.path.join(dest, "opencode.service"), "w",
                  encoding="utf-8") as fh:
            fh.write("[Unit]\nDescription=stub\n")

    def env(self, **extra):
        env = {
            "HOME": self.home,
            "PATH": self.path,
            "XDG_RUNTIME_DIR": self.runtime,
            "RECORD": self.record,
            "LANG": "C.UTF-8",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.path.join(self.tmp, "gitconfig"),
        }
        env.update(extra)
        return {k: v for k, v in env.items() if v is not None}

    def make_repo(self, with_scheduler=True):
        repo = os.path.join(self.tmp, "repo")
        os.makedirs(os.path.join(repo, "hooks"))
        os.makedirs(os.path.join(repo, "dotfiles", "systemd", "user"))
        for name in HOOK_SCRIPTS:
            if name == "schedule-restart.sh" and not with_scheduler:
                continue
            shutil.copy2(os.path.join(HOOKS, name),
                         os.path.join(repo, "hooks", name))
        subprocess.run(("git", "init", "-q", repo), check=True,
                       env=self.env())
        return repo

    def activate(self, repo, target=None):
        """The opt-in: .git/opencode -> absolute path of the binary."""
        if target is None:
            target = self.opencode_stub
        os.symlink(target, os.path.join(repo, ".git", "opencode"))

    def run_hook(self, repo, script="pre-push", args=(), stdin=REFS, **extra):
        return subprocess.run(
            (os.path.join(repo, "hooks", script),) + tuple(args),
            cwd=repo,
            env=self.env(**extra),
            input=stdin,
            capture_output=True,
            text=True,
        )

    def calls(self):
        if not os.path.exists(self.record):
            return []
        with open(self.record, encoding="utf-8") as fh:
            return [line.strip() for line in fh if line.strip()]

    def schedules(self):
        return [c for c in self.calls() if c.startswith("systemd-run ")]

    # ------------------------------------------------- shared guard cases --

    def test_no_symlink_is_silent(self):
        repo = self.make_repo()
        result = self.run_hook(repo)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(self.calls(), [])

    def test_regular_file_is_not_activation(self):
        repo = self.make_repo()
        with open(os.path.join(repo, ".git", "opencode"), "w") as fh:
            fh.write("not a symlink\n")
        result = self.run_hook(repo)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), [])

    def test_opt_out_env_is_silent(self):
        repo = self.make_repo()
        self.activate(repo)
        result = self.run_hook(repo, OC_NO_SERVICE_RESTART="1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), [])

    def test_dangling_symlink_warns_and_exits_zero(self):
        repo = self.make_repo()
        self.activate(repo, target=os.path.join(self.tmp, "gone", "opencode"))
        result = self.run_hook(repo)
        self.assertEqual(result.returncode, 0)
        self.assertIn("WARN", result.stderr)
        self.assertEqual(self.schedules(), [])

    def test_missing_unit_warns_and_exits_zero(self):
        repo = self.make_repo()
        self.activate(repo)
        os.remove(os.path.join(self.home, ".config", "systemd", "user",
                               "opencode.service"))
        result = self.run_hook(repo)
        self.assertEqual(result.returncode, 0)
        self.assertIn("WARN", result.stderr)
        self.assertIn("opencode.service", result.stderr)
        self.assertEqual(self.schedules(), [])

    def test_missing_user_bus_warns_and_exits_zero(self):
        repo = self.make_repo()
        self.activate(repo)
        result = self.run_hook(repo, XDG_RUNTIME_DIR=None)
        self.assertEqual(result.returncode, 0)
        self.assertIn("WARN", result.stderr)
        self.assertIn("no user bus", result.stderr)
        self.assertEqual(self.schedules(), [])

    def test_missing_systemd_run_warns_and_exits_zero(self):
        repo = self.make_repo()
        self.activate(repo)
        result = self.run_hook(repo, PATH=self.tools)
        self.assertEqual(result.returncode, 0)
        self.assertIn("WARN", result.stderr)
        self.assertIn("systemd-run", result.stderr)
        self.assertEqual(self.schedules(), [])

    # ------------------------------------------------------- push (pre-push)

    def test_empty_stdin_schedules_nothing(self):
        repo = self.make_repo()
        self.activate(repo)
        result = self.run_hook(repo, stdin="")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), [])

    def test_push_schedules_delayed_detached_restart(self):
        repo = self.make_repo()
        self.activate(repo)
        result = self.run_hook(repo)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(self.schedules()), 1, self.calls())
        call = self.schedules()[0]
        self.assertIn("--user", call)
        self.assertIn("--unit=oc-sched-restart", call)
        self.assertIn("--on-active=1h", call)
        self.assertIn(self.opencode_stub, call)
        self.assertTrue(call.endswith(" service restart"), call)
        self.assertIn("systemctl --user reset-failed oc-sched-restart",
                      self.calls())
        self.assertIn("pre-push: scheduled", result.stderr)

    def test_second_push_within_window_coalesces(self):
        repo = self.make_repo()
        self.activate(repo)
        self.run_hook(repo)
        self.assertEqual(len(self.schedules()), 1)
        result = self.run_hook(repo, SYSTEMD_RUN_EXIT="1")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(len(self.schedules()), 1, self.calls())
        self.assertIn("already pending", result.stderr)

    # ------------------------------------------------------- pull (post-merge)

    def test_pull_schedules_delayed_detached_restart(self):
        repo = self.make_repo()
        self.activate(repo)
        result = self.run_hook(repo, script="post-merge", args=("0",),
                               stdin=None)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(self.schedules()), 1, self.calls())
        call = self.schedules()[0]
        self.assertIn("--unit=oc-sched-restart", call)
        self.assertTrue(call.endswith(" service restart"), call)
        self.assertIn("post-merge: scheduled", result.stderr)

    def test_pull_runs_sync_and_schedule_in_order(self):
        repo = self.make_repo()
        self.activate(repo)
        with open(os.path.join(repo, "dotfiles", "systemd", "user",
                               "alpha.service"), "w") as fh:
            fh.write(ALPHA_NEW)
        dest = os.path.join(self.home, ".config", "systemd", "user",
                            "alpha.service")
        with open(dest, "w") as fh:
            fh.write(ALPHA)
        result = self.run_hook(repo, script="post-merge", args=("0",),
                               stdin=None)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("systemctl --user daemon-reload", self.calls())
        self.assertEqual(len(self.schedules()), 1, self.calls())
        reload_idx = self.calls().index("systemctl --user daemon-reload")
        sched_idx = next(i for i, c in enumerate(self.calls())
                         if c.startswith("systemd-run "))
        self.assertLess(reload_idx, sched_idx, self.calls())

    def test_pull_without_scheduler_still_syncs(self):
        repo = self.make_repo(with_scheduler=False)
        with open(os.path.join(repo, "dotfiles", "systemd", "user",
                               "alpha.service"), "w") as fh:
            fh.write(ALPHA_NEW)
        dest = os.path.join(self.home, ".config", "systemd", "user",
                            "alpha.service")
        with open(dest, "w") as fh:
            fh.write(ALPHA)
        result = self.run_hook(repo, script="post-merge", args=("0",),
                               stdin=None)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("systemctl --user daemon-reload", self.calls())
        self.assertEqual(self.schedules(), [])
        with open(dest, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), ALPHA_NEW)


@unittest.skipUnless(os.name == "posix", "the hooks are POSIX bash scripts")
class ScheduledRestartHooksPathTest(unittest.TestCase):
    """`git config core.hooksPath hooks` really runs the scheduler on a pull.

    A local bare origin, a clone with the activation config and the
    .git/opencode symlink, one real `git pull --ff-only` with incoming
    commits - the stub records the scheduled restart.
    """

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="sched-restart-hooks-path-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.home = os.path.join(self.tmp, "home")
        self.runtime = os.path.join(self.tmp, "runtime")
        self.record = os.path.join(self.tmp, "calls.log")
        os.makedirs(self.home)
        os.makedirs(self.runtime)
        self.tools = os.path.join(self.tmp, "tools")
        os.makedirs(self.tools)
        for name in TOOLS:
            found = shutil.which(name)
            if found:
                os.symlink(found, os.path.join(self.tools, name))
        self.stubs = os.path.join(self.tmp, "stubs")
        os.makedirs(self.stubs)
        for name, body in (("systemd-run", SYSTEMD_RUN_STUB),
                           ("systemctl", SYSTEMCTL_STUB)):
            path = os.path.join(self.stubs, name)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(body)
            os.chmod(path, 0o755)
        self.opencode_stub = os.path.join(self.stubs, "opencode")
        with open(self.opencode_stub, "w", encoding="utf-8") as fh:
            fh.write(OPENCODE_STUB)
        os.chmod(self.opencode_stub, 0o755)
        self.path = self.stubs + os.pathsep + self.tools
        dest = os.path.join(self.home, ".config", "systemd", "user")
        os.makedirs(dest)
        with open(os.path.join(dest, "opencode.service"), "w",
                  encoding="utf-8") as fh:
            fh.write("[Unit]\nDescription=stub\n")
        self.gitconfig = os.path.join(self.tmp, "gitconfig")
        with open(self.gitconfig, "w", encoding="utf-8") as fh:
            fh.write("[user]\n\tname = t\n\temail = t@example.invalid\n")

    def env(self):
        return {
            "HOME": self.home,
            "PATH": self.path,
            "XDG_RUNTIME_DIR": self.runtime,
            "RECORD": self.record,
            "LANG": "C.UTF-8",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": self.gitconfig,
        }

    def git(self, repo, *args):
        return subprocess.run(("git", "-C", repo) + args, check=True,
                              capture_output=True, text=True,
                              env=self.env()).stdout.strip()

    def test_pull_runs_the_hook_from_hooks_path(self):
        origin = os.path.join(self.tmp, "origin.git")
        seed = os.path.join(self.tmp, "seed")
        clone = os.path.join(self.tmp, "clone")
        os.makedirs(seed)
        self.git(seed, "init", "-q", "-b", "main")
        os.makedirs(os.path.join(seed, "hooks"))
        for name in HOOK_SCRIPTS:
            shutil.copy2(os.path.join(HOOKS, name),
                         os.path.join(seed, "hooks", name))
        with open(os.path.join(seed, "file.txt"), "w") as fh:
            fh.write("one\n")
        self.git(seed, "add", "-A")
        self.git(seed, "commit", "-qm", "base")
        self.git(self.tmp, "clone", "-q", "--bare", seed, origin)
        self.git(seed, "remote", "add", "origin", origin)

        self.git(self.tmp, "clone", "-q", origin, clone)
        self.git(clone, "config", "core.hooksPath", "hooks")
        os.symlink(self.opencode_stub, os.path.join(clone, ".git", "opencode"))

        with open(os.path.join(seed, "file.txt"), "w") as fh:
            fh.write("two\n")
        self.git(seed, "add", "-A")
        self.git(seed, "commit", "-qm", "second")
        self.git(seed, "push", "-q", "origin", "main")

        self.git(clone, "pull", "--ff-only", "-q")

        with open(self.record, encoding="utf-8") as fh:
            calls = [line.strip() for line in fh if line.strip()]
        scheduled = [c for c in calls if c.startswith("systemd-run ")]
        self.assertEqual(len(scheduled), 1, calls)
        self.assertIn("--unit=oc-sched-restart", scheduled[0])
        self.assertTrue(scheduled[0].endswith(" service restart"),
                        scheduled[0])


@unittest.skipUnless(os.name == "posix", "the hooks are POSIX bash scripts")
class HookGuardTest(unittest.TestCase):
    def test_hook_scripts_are_executable(self):
        for name in HOOK_SCRIPTS:
            mode = os.stat(os.path.join(HOOKS, name)).st_mode
            self.assertTrue(mode & 0o111, "{} is not executable".format(name))


if __name__ == "__main__":
    unittest.main()
