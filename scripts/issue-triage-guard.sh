#!/usr/bin/env bash
# issue-triage-guard.sh — precondition guard for the daily issue triage run
# (issue-triage skill / issue-labeler agent).
#
# Usage: issue-triage-guard.sh <clone-dir>
#
# Skips the run WITHOUT starting an agent session when the clone is dirty or
# carries unpushed commits — evidence of in-progress agent work (e.g. a
# multi-day epic) that the triage must not interfere with. Dispatches the
# issue-labeler agent on a clean clone.
#
# Environment overrides: TRUNK (default: main), TRIAGE_AGENT
# (default: issue-labeler), TRIAGE_MODEL (default: deepseek/deepseek-flash#high).

set -euo pipefail

# The automation service may run shell actions with a limited PATH; opencode
# installs to ~/.opencode/bin (think) — make sure it and gh are resolvable.
export PATH="$HOME/.opencode/bin:$PATH"

CLONE="${1:?usage: issue-triage-guard.sh <clone-dir>}"
TRUNK="${TRUNK:-main}"
AGENT="${TRIAGE_AGENT:-issue-labeler}"
MODEL="${TRIAGE_MODEL:-deepseek/deepseek-flash#high}"

cd "$CLONE"
git fetch --quiet origin

if [ -n "$(git status --porcelain)" ]; then
  echo "Klon schmutzig — übersprungen ($(git status --porcelain | wc -l) Einträge in git status --porcelain)"
  exit 0
fi

if [ -n "$(git rev-list "origin/${TRUNK}..HEAD")" ]; then
  echo "Nicht gepushte Commits auf origin/${TRUNK} — übersprungen ($(git rev-list "origin/${TRUNK}..HEAD" | wc -l) Commits)"
  exit 0
fi

REPO="$(gh repo view --json nameWithOwner --jq .nameWithOwner)"

exec opencode run --agent "$AGENT" --model "$MODEL" --archived \
  --title "${REPO} — daily issue triage" \
  "Daily issue triage for ${REPO}. Load the issue-triage skill and follow it for repo ${REPO} (local clone: this directory). Report results in one short paragraph."
