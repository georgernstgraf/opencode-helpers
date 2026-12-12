#!/usr/bin/env bash
#
# sync-units.sh - keep the installed user units in step with the templates.
#
# The canonical unit templates live in dotfiles/systemd/user/. This script is
# run by the git hooks hooks/post-merge and hooks/post-rewrite (activate with
# `git config core.hooksPath hooks`) and does exactly three things:
#
#   1. copy a template over an ALREADY INSTALLED unit of the same name when
#      the two differ (it never installs a unit on a host that does not have
#      it - first installation stays a manual, host-specific step),
#   2. keep one previous generation of the overwritten file under
#      ~/.local/state/opencode-helpers/unit-sync/<name>.prev (cp -p),
#   3. run `systemctl --user daemon-reload` once and print a notice.
#
# It NEVER starts, stops or restarts a service. A restart tears down the
# agent session that invoked it (docs/ai/PITFALLS.md, full-sync host steps),
# so the new unit only takes effect at the next start/restart - the notice
# says so ("restart pending - no service was restarted").
#
# Guards, because a hook must never make a pull fail:
#   - templates whose non-comment lines carry a placeholder (<HOST>,
#     <NODE_BIN_DIR>) are skipped: they are per-host materialisations, and
#     overwriting e.g. claws own oc-tg-bot.service with the placeholder
#     template would destroy it,
#   - every copied template has to pass `systemd-analyze --user verify`
#     first; a failing template is reported and not installed,
#   - without a user bus (XDG_RUNTIME_DIR unset, e.g. cron/daily pull) the
#     whole sync is skipped with one warning: `systemd-analyze --user verify`
#     and `systemctl --user daemon-reload` both need the bus and would fail
#     for every template otherwise,
#   - no systemctl, no systemd-analyze or a write error ends in a warning,
#     never in a non-zero exit,
#   - OC_NO_UNIT_SYNC=1 turns the hook off silently (escape hatch after a
#     broken template).
#
# Usage: sync-units.sh [post-merge|post-rewrite]   (the argument only labels
#        the notice; the logic is identical)
# Exit:  always 0.

set -u

TAG="unit-sync"

say() { printf '%s: %s\n' "$TAG" "$*" >&2; }

[ "${OC_NO_UNIT_SYNC:-0}" = "1" ] && exit 0

HOOK="${1:-manual}"

ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || exit 0
[ -n "$ROOT" ] || exit 0
SRC="$ROOT/dotfiles/systemd/user"
[ -d "$SRC" ] || exit 0

DEST="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
# No unit directory: this host does not run the units. Install nothing.
[ -d "$DEST" ] || exit 0

STATE="${XDG_STATE_HOME:-$HOME/.local/state}/opencode-helpers/unit-sync"

have() { command -v "$1" >/dev/null 2>&1; }

if ! have systemctl; then
    say "WARN: systemctl not found in PATH - nothing synced"
    exit 0
fi

# Without a user bus every `systemd-analyze --user verify` fails ("Failed to
# initialize manager: No such device or address") and `systemctl --user
# daemon-reload` could not run either - exactly the situation of a
# non-interactive pull (cron, daily-repo-pull). Skip the whole sync with one
# warning instead of reporting a verify failure per template.
if [ -z "${XDG_RUNTIME_DIR:-}" ] || [ ! -d "${XDG_RUNTIME_DIR:-}" ]; then
    say "WARN: no user bus (XDG_RUNTIME_DIR unset or missing) - unit sync skipped"
    exit 0
fi

HAVE_ANALYZE=1
have systemd-analyze || HAVE_ANALYZE=0

# A template with a placeholder in a non-comment line is per-host material
# and must never be copied over a host-specific unit (claw's own
# oc-tg-bot.service).
has_placeholder() {
    grep -v '^[[:space:]]*#' "$1" 2>/dev/null | grep -Eq '<[A-Z_][A-Z0-9_]*>'
}

changed=()
skipped=()
failed=()

for src in "$SRC"/*.service "$SRC"/*.timer; do
    [ -e "$src" ] || continue
    name="$(basename "$src")"
    dest="$DEST/$name"
    # Only update what is installed; never install.
    [ -e "$dest" ] || continue

    if has_placeholder "$src"; then
        skipped+=("$name")
        continue
    fi

    cmp -s "$src" "$dest" && continue

    if [ "$HAVE_ANALYZE" = 1 ] &&
        ! systemd-analyze --user verify "$src" >/dev/null 2>&1; then
        failed+=("$name")
        continue
    fi

    mkdir -p "$STATE" 2>/dev/null
    [ -d "$STATE" ] && cp -p "$dest" "$STATE/$name.prev" 2>/dev/null

    if cp -p "$src" "$dest" 2>/dev/null; then
        changed+=("$name")
    else
        failed+=("$name")
    fi
done

for name in "${skipped[@]+"${skipped[@]}"}"; do
    say "template, skipped: $name (contains placeholders)"
done

for name in "${failed[@]+"${failed[@]}"}"; do
    say "WARN: not installed: $name (systemd-analyze verify failed or copy failed)"
done

if [ "${#changed[@]}" -gt 0 ]; then
    if ! systemctl --user daemon-reload; then
        say "WARN: systemctl --user daemon-reload failed"
    fi
    say "$HOOK: updated ${changed[*]}"
    say "restart pending - no service was restarted"
fi

exit 0
