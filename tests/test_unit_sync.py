"""Hermetic tests for hooks/sync-units.sh, hooks/post-merge, hooks/post-rewrite.

The hook copies changed unit templates from dotfiles/systemd/user/ into
~/.config/systemd/user/ and runs `systemctl --user daemon-reload` - and it
must never start, stop or restart a service. Everything here runs against a
throwaway HOME and a throwaway repository copy, with `systemctl` and
`systemd-analyze` replaced by recording stubs; nothing touches the real
~/.config, the real units, or the network.
"""

import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOKS = os.path.join(ROOT, "hooks")
HOOK_SCRIPTS = ("sync-units.sh", "post-merge", "post-rewrite")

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

BETA = """\
[Unit]
Description=beta test unit

[Service]
Type=oneshot
ExecStart=/bin/true
"""

BOT = """\
[Unit]
Description=bot test unit (<HOST>)

[Service]
Type=oneshot
ExecStart=/opt/<NODE_BIN_DIR>/npx bot
"""

BOT_HOST = """\
[Unit]
Description=bot test unit (claw)

[Service]
Type=oneshot
ExecStart=/usr/bin/npx bot
"""

# Tools the hook and the wrappers need; symlinked into a private PATH so that
# no real systemctl/systemd-analyze can leak in from the host.
TOOLS = ("bash", "sh", "git", "grep", "cmp", "cp", "mkdir", "basename",
         "dirname", "cat", "rm", "chmod", "mv", "sed", "env")

SYSTEMCTL_STUB = """\
#!/bin/sh
printf 'systemctl %s\\n' "$*" >> "$RECORD"
exit 0
"""

ANALYZE_STUB = """\
#!/bin/sh
printf 'systemd-analyze %s\\n' "$*" >> "$RECORD"
exit "${ANALYZE_EXIT:-0}"
"""


@unittest.skipUnless(os.name == "posix", "the hook is a POSIX bash script")
class UnitSyncTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="unit-sync-test-")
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
        self._stub("systemctl", SYSTEMCTL_STUB)
        self._stub("systemd-analyze", ANALYZE_STUB)

        self.path = self.stubs + os.pathsep + self.tools

    # ----------------------------------------------------------- fixtures --

    def _stub(self, name, body):
        path = os.path.join(self.stubs, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(body)
        os.chmod(path, 0o755)

    def env(self, **extra):
        env = {
            "HOME": self.home,
            "PATH": self.path,
            "XDG_RUNTIME_DIR": self.runtime,
            "RECORD": self.record,
            "ANALYZE_EXIT": "0",
            "LANG": "C.UTF-8",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.path.join(self.tmp, "gitconfig"),
        }
        env.update(extra)
        return {k: v for k, v in env.items() if v is not None}

    def make_repo(self, templates):
        """A minimal clone: hooks/ plus dotfiles/systemd/user/ templates."""
        repo = os.path.join(self.tmp, "repo")
        os.makedirs(os.path.join(repo, "hooks"))
        os.makedirs(os.path.join(repo, "dotfiles", "systemd", "user"))
        for name in HOOK_SCRIPTS:
            shutil.copy2(os.path.join(HOOKS, name),
                         os.path.join(repo, "hooks", name))
        for name, text in templates.items():
            with open(os.path.join(repo, "dotfiles", "systemd", "user", name),
                      "w", encoding="utf-8") as fh:
                fh.write(text)
        subprocess.run(("git", "init", "-q", repo), check=True,
                       env=self.env())
        return repo

    def install(self, name, text):
        """Materialise an installed unit in the throwaway HOME."""
        dest = os.path.join(self.home, ".config", "systemd", "user")
        os.makedirs(dest, exist_ok=True)
        path = os.path.join(dest, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return path

    def dest_path(self, name):
        return os.path.join(self.home, ".config", "systemd", "user", name)

    def run_hook(self, repo, script="sync-units.sh", args=(), stdin=None,
                 **extra):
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

    def reloads(self):
        return [c for c in self.calls() if c.endswith("daemon-reload")]

    def read(self, path):
        with open(path, encoding="utf-8") as fh:
            return fh.read()

    # -------------------------------------------------------------- cases --

    def test_no_target_directory_does_nothing(self):
        repo = self.make_repo({"alpha.service": ALPHA})
        result = self.run_hook(repo)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), [])
        self.assertFalse(os.path.exists(self.dest_path("alpha.service")))

    def test_identical_unit_is_left_alone(self):
        repo = self.make_repo({"alpha.service": ALPHA})
        self.install("alpha.service", ALPHA)
        result = self.run_hook(repo)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), [])
        self.assertEqual(result.stderr, "")

    def test_changed_unit_is_copied_with_one_reload_and_a_backup(self):
        repo = self.make_repo({"alpha.service": ALPHA_NEW})
        self.install("alpha.service", ALPHA)
        result = self.run_hook(repo)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.read(self.dest_path("alpha.service")), ALPHA_NEW)
        self.assertEqual(len(self.reloads()), 1, self.calls())
        self.assertIn("alpha.service", result.stderr)
        self.assertIn("restart pending", result.stderr)
        prev = os.path.join(self.home, ".local", "state", "opencode-helpers",
                            "unit-sync", "alpha.service.prev")
        self.assertEqual(self.read(prev), ALPHA)

    def test_placeholder_template_is_skipped(self):
        repo = self.make_repo({"bot.service": BOT})
        self.install("bot.service", BOT_HOST)
        result = self.run_hook(repo)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.read(self.dest_path("bot.service")), BOT_HOST)
        self.assertEqual(self.calls(), [])
        self.assertIn("template, skipped", result.stderr)
        self.assertIn("bot.service", result.stderr)

    def test_two_changed_units_share_one_reload(self):
        repo = self.make_repo({"alpha.service": ALPHA_NEW, "beta.service": BETA})
        self.install("alpha.service", ALPHA)
        self.install("beta.service", ALPHA)
        result = self.run_hook(repo)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(self.reloads()), 1, self.calls())
        self.assertIn("alpha.service", result.stderr)
        self.assertIn("beta.service", result.stderr)

    def test_second_run_is_idempotent(self):
        repo = self.make_repo({"alpha.service": ALPHA_NEW})
        self.install("alpha.service", ALPHA)
        self.run_hook(repo)
        os.remove(self.record)
        result = self.run_hook(repo)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), [])
        self.assertEqual(result.stderr, "")

    def test_missing_systemctl_warns_and_exits_zero(self):
        repo = self.make_repo({"alpha.service": ALPHA_NEW})
        self.install("alpha.service", ALPHA)
        result = self.run_hook(repo, PATH=self.tools)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("WARN", result.stderr)
        self.assertIn("systemctl", result.stderr)
        self.assertEqual(self.read(self.dest_path("alpha.service")), ALPHA)

    def test_missing_user_bus_skips_the_whole_sync(self):
        repo = self.make_repo({"alpha.service": ALPHA_NEW})
        self.install("alpha.service", ALPHA)
        result = self.run_hook(repo, XDG_RUNTIME_DIR=None)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("WARN", result.stderr)
        self.assertIn("no user bus", result.stderr)
        self.assertEqual(self.read(self.dest_path("alpha.service")), ALPHA)
        self.assertEqual(self.calls(), [])

    def test_failing_verify_does_not_install(self):
        repo = self.make_repo({"alpha.service": ALPHA_NEW})
        self.install("alpha.service", ALPHA)
        result = self.run_hook(repo, ANALYZE_EXIT="1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("WARN", result.stderr)
        self.assertIn("alpha.service", result.stderr)
        self.assertEqual(self.read(self.dest_path("alpha.service")), ALPHA)
        self.assertEqual(self.reloads(), [])

    def test_opt_out_env_does_nothing(self):
        repo = self.make_repo({"alpha.service": ALPHA_NEW})
        self.install("alpha.service", ALPHA)
        result = self.run_hook(repo, OC_NO_UNIT_SYNC="1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), [])
        self.assertEqual(result.stderr, "")
        self.assertEqual(self.read(self.dest_path("alpha.service")), ALPHA)

    def test_write_error_warns_and_exits_zero(self):
        repo = self.make_repo({"alpha.service": ALPHA_NEW})
        path = self.install("alpha.service", ALPHA)
        os.chmod(path, 0o444)
        self.addCleanup(os.chmod, path, 0o644)
        result = self.run_hook(repo)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("WARN", result.stderr)
        self.assertEqual(self.read(self.dest_path("alpha.service")), ALPHA)
        self.assertEqual(self.reloads(), [])

    def test_hook_never_controls_a_service(self):
        repo = self.make_repo({"alpha.service": ALPHA_NEW, "beta.service": BETA})
        self.install("alpha.service", ALPHA)
        self.install("beta.service", ALPHA)
        self.run_hook(repo)
        self.assertTrue(self.calls(), "the stubs recorded nothing")
        for call in self.calls():
            self.assertTrue(call.startswith("systemctl --user daemon-reload")
                            or call.startswith("systemd-analyze "), call)
            for verb in (" start", " restart", " stop", " try-restart"):
                self.assertNotIn(verb, call)

    def test_post_rewrite_drains_stdin_and_syncs(self):
        repo = self.make_repo({"alpha.service": ALPHA_NEW})
        self.install("alpha.service", ALPHA)
        result = self.run_hook(repo, script="post-rewrite", args=("rebase",),
                               stdin="deadbeef cafebabe refs/heads/main\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.read(self.dest_path("alpha.service")), ALPHA_NEW)
        self.assertEqual(len(self.reloads()), 1, self.calls())

    def test_post_merge_wrapper_syncs(self):
        repo = self.make_repo({"alpha.service": ALPHA_NEW})
        self.install("alpha.service", ALPHA)
        result = self.run_hook(repo, script="post-merge", args=("0",))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.read(self.dest_path("alpha.service")), ALPHA_NEW)
        self.assertEqual(len(self.reloads()), 1, self.calls())


@unittest.skipUnless(os.name == "posix", "the hook is a POSIX bash script")
class CoreHooksPathTest(unittest.TestCase):
    """`git config core.hooksPath hooks` really runs hooks/post-merge on a pull.

    This is the one place where the documented activation is exercised for
    real: a local bare origin, two clones, one `git pull --ff-only`.
    """

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="unit-sync-hooks-path-")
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
        for name, body in (("systemctl", SYSTEMCTL_STUB),
                           ("systemd-analyze", ANALYZE_STUB)):
            path = os.path.join(self.stubs, name)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(body)
            os.chmod(path, 0o755)
        self.path = self.stubs + os.pathsep + self.tools
        self.gitconfig = os.path.join(self.tmp, "gitconfig")
        with open(self.gitconfig, "w", encoding="utf-8") as fh:
            fh.write("[user]\n\tname = t\n\temail = t@example.invalid\n")

    def env(self):
        return {
            "HOME": self.home,
            "PATH": self.path,
            "XDG_RUNTIME_DIR": self.runtime,
            "RECORD": self.record,
            "ANALYZE_EXIT": "0",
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
        os.makedirs(os.path.join(seed, "dotfiles", "systemd", "user"))
        for name in HOOK_SCRIPTS:
            shutil.copy2(os.path.join(HOOKS, name),
                         os.path.join(seed, "hooks", name))
        with open(os.path.join(seed, "dotfiles", "systemd", "user",
                               "alpha.service"), "w", encoding="utf-8") as fh:
            fh.write(ALPHA)
        self.git(seed, "add", "-A")
        self.git(seed, "commit", "-qm", "base")
        self.git(self.tmp, "clone", "-q", "--bare", seed, origin)
        self.git(seed, "remote", "add", "origin", origin)

        self.git(self.tmp, "clone", "-q", origin, clone)
        self.git(clone, "config", "core.hooksPath", "hooks")
        self.assertEqual(self.git(clone, "config", "--get", "core.hooksPath"),
                         "hooks")

        dest = os.path.join(self.home, ".config", "systemd", "user")
        os.makedirs(dest)
        with open(os.path.join(dest, "alpha.service"), "w",
                  encoding="utf-8") as fh:
            fh.write(ALPHA.replace("alpha test unit", "alpha local unit"))

        with open(os.path.join(seed, "dotfiles", "systemd", "user",
                               "alpha.service"), "w", encoding="utf-8") as fh:
            fh.write(ALPHA_NEW)
        self.git(seed, "add", "-A")
        self.git(seed, "commit", "-qm", "update template")
        self.git(seed, "push", "-q", "origin", "main")

        self.git(clone, "pull", "--ff-only", "-q")

        with open(os.path.join(dest, "alpha.service"), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), ALPHA_NEW)
        with open(self.record, encoding="utf-8") as fh:
            calls = [line.strip() for line in fh if line.strip()]
        self.assertIn("systemctl --user daemon-reload", calls)


@unittest.skipUnless(os.name == "posix", "the hook is a POSIX bash script")
class UnitTemplateGuardTest(unittest.TestCase):
    """The committed template and the committed hooks carry the #153 shape."""

    def test_opencode_service_uses_service_restart(self):
        path = os.path.join(ROOT, "dotfiles", "systemd", "user",
                            "opencode.service")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("ExecStart=%h/.opencode/bin/opencode service restart\n",
                      text)
        self.assertIn("ExecStop=-%h/.opencode/bin/opencode service stop\n", text)
        self.assertIn("Type=oneshot\n", text)
        self.assertIn("RemainAfterExit=yes\n", text)

    def test_hook_scripts_are_executable(self):
        for name in HOOK_SCRIPTS:
            mode = os.stat(os.path.join(HOOKS, name)).st_mode
            self.assertTrue(mode & 0o111, "{} is not executable".format(name))


if __name__ == "__main__":
    unittest.main()
