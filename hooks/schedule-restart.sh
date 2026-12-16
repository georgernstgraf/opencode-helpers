#!/usr/bin/env bash
#
# schedule-restart.sh - schedule a detached, delayed opencode service restart.
#
# Shared logic of hooks/pre-push (after a push) and hooks/post-merge (after
# a pull that brought commits in). The caller passes its label for the
# notices. Scheduling is detached and delayed ON PURPOSE: systemd-run --user
# puts the restart into its own transient unit (oc-sched-restart), outside
# opencode.service's cgroup, 1h out (Georg, #169: "unconditional 1h nach
# dem pull - dann wird nix unterbrochen"). Whatever ran the git command and
# the session around it keep working; an hour later the restart lands -
# fresh helpers effective, ExecStartPre has fetched the binary upgrade. A
# restart tears down the invoking agent session (docs/ai/PITFALLS.md), but
# by then the triggering command is long done.
#
# The transient is volatile: a reboot inside the window makes the restart
# moot - after a reboot the enabled unit starts fresh anyway, so the missed
# timer costs nothing.
#
# Activation: a `.git/opencode` symlink pointing at the opencode binary.
# This clone restarts only when that symlink exists - every other clone
# stays silent. The symlink also replaces the PATH search ("care for
# PATH"): a hook inherits whatever environment the invoker had (IDE, cron,
# another agent), and ~/.opencode/bin is not reliably on it; the symlink
# target is an absolute path, no lookup needed. Bootstrap per clone:
#   ln -s "$HOME/.opencode/bin/opencode" .git/opencode
#
# Guards, because a hook must never make the git command fail (exit 0
# everywhere):
#   - OC_NO_SERVICE_RESTART=1 -> off, silent (full-sync sets this; it
#     restarts in its own --host-steps invocation),
#   - no .git/opencode symlink -> not activated, silent,
#   - symlink does not resolve to an executable, opencode.service not
#     installed, no user bus, no systemd-run -> one WARN line, exit 0.
#
# Bursts coalesce: repeated calls within the window reuse the fixed
# transient name oc-sched-restart; `systemctl --user reset-failed` clears a
# leftover failed unit first so the name stays reusable.
#
# Usage: schedule-restart.sh [pre-push|post-merge]  (label for the notices)
# Exit: always 0.

set -u

TAG="sched-restart"

say() { printf '%s: %s\n' "$TAG" "$*" >&2; }

HOOK="${1:-manual}"

[ "${OC_NO_SERVICE_RESTART:-0}" = "1" ] && exit 0

# ~/.opencode/bin first: whatever the binary shells out to must be found
# even when the invoker's PATH is minimal.
export PATH="${HOME:-}/.opencode/bin:${PATH:-/usr/local/bin:/usr/bin:/bin}"

gitdir="$(git rev-parse --absolute-git-dir 2>/dev/null)" || exit 0
[ -n "$gitdir" ] || exit 0

# The opt-in: no symlink, no restart - silent, the normal case.
link="$gitdir/opencode"
[ -L "$link" ] || exit 0

have() { command -v "$1" >/dev/null 2>&1; }

bin="$(readlink -f "$link" 2>/dev/null || true)"
if [ -z "$bin" ] || [ ! -x "$bin" ]; then
    say "WARN: $link does not resolve to an executable - nothing scheduled"
    exit 0
fi

unit="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user/opencode.service"
if [ ! -e "$unit" ]; then
    say "WARN: opencode.service not installed - nothing scheduled"
    exit 0
fi

if [ -z "${XDG_RUNTIME_DIR:-}" ] || [ ! -d "${XDG_RUNTIME_DIR:-}" ]; then
    say "WARN: no user bus (XDG_RUNTIME_DIR unset or missing) - nothing scheduled"
    exit 0
fi

if ! have systemd-run; then
    say "WARN: systemd-run not found in PATH - nothing scheduled"
    exit 0
fi

if have systemctl; then
    systemctl --user reset-failed oc-sched-restart >/dev/null 2>&1 || true
fi

if systemd-run --user --unit=oc-sched-restart --on-active=1h \
    --description="opencode-helpers scheduled restart ($HOOK)" \
    "$bin" service restart >/dev/null 2>&1; then
    say "$HOOK: scheduled: opencode service restart in 1h (oc-sched-restart)"
else
    say "$HOOK: restart already pending (oc-sched-restart exists)"
fi

exit 0
