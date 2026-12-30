#!/usr/bin/env bash
# Fleet cutover for the uniform opencode config (opencode-helpers#181).
#
# Idempotent: symlinks ~/.config/opencode/opencode.jsonc -> fleet.jsonc in the
# local opencode-helpers clone. Any real config file (opencode.json or
# opencode.jsonc) is moved to .bak-<stamp> first so exactly one config source
# remains. Safe to re-run on every fleet host (user georg on most hosts,
# grafg on kik). The clone must exist and contain the fleet config.
#
# Usage: bash "$HOME/repos/georgernstgraf/opencode-helpers/dotfiles/opencode/link.sh"
set -euo pipefail

CONFIG_DIR="$HOME/.config/opencode"
LINK="$CONFIG_DIR/opencode.jsonc"
REPO="${OPENCODE_HELPERS_REPO:-$HOME/repos/georgernstgraf/opencode-helpers}"
FLEET="$REPO/dotfiles/opencode/fleet.jsonc"

die() { echo "link.sh: $*" >&2; exit 1; }

[ -f "$FLEET" ] || die "fleet config not found: $FLEET — clone/pull opencode-helpers first"
mkdir -p "$CONFIG_DIR"

backup() { # move any existing file/symlink out of the way
  local f="$1"
  [ -e "$f" ] || [ -L "$f" ] || return 0
  local bak="$f.bak-$(date +%Y%m%d-%H%M%S)"
  mv -- "$f" "$bak"
  echo "link.sh: backed up $f -> $bak"
}

# A real opencode.json next to our symlink would mean two config sources.
backup "$CONFIG_DIR/opencode.json"
backup "$CONFIG_DIR/opencode.jsonc"

if [ -L "$LINK" ] && [ "$(readlink "$LINK")" = "$FLEET" ]; then
  echo "link.sh: already linked: $LINK -> $FLEET"
else
  ln -s "$FLEET" "$LINK"
  echo "link.sh: linked $LINK -> $FLEET"
fi

echo "link.sh: verify with: opencode mcp list"
