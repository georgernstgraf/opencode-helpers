---
description: Run a GitHub issue through the issue-pipeline (plan with the user, independent plan review, implementation, code review, close) — named by number (/issue 57) or described in words (/issue the flaky audio test); with no argument, list the open issues to pick from
---
Run the **`issue-pipeline` skill** for the issue named in `$ARGUMENTS`. Load
that skill and follow it phase by phase — do not invent a parallel procedure.
This session stays the orchestrator; the planner, the reviewer and the worker
run as sub-agents. The skill owns the sub-agent sessions, the rounds and the
briefs.

The candidates are the open issues of the current repository:

`gh issue list --state open --limit 100 --json number,title,labels,updatedAt`

Resolve `$ARGUMENTS` to one candidate:

- **A number** (`/issue 57`, also as `owner/repo#57` for this repository) is
  the ticket number: take the candidate with that number.
- **Anything else** (`/issue the flaky audio-focus test`, `/issue work on the
  one suggesting a drift sweep`) describes the issue: take the candidate whose
  title and labels match the description, reading a candidate's body
  (`gh issue view <N> --json body`) where they leave the choice open.
- **Empty** (`/issue`): every candidate matches.

One match: start the pipeline for that issue in the current repository.

Several matches: show the ten most recently updated candidates (number, title,
labels, date of the last update) and the total number of open issues, then ask
with the `question` tool which one to run and resolve the answer the same way.

No match: say so — for a number, that it is not an open issue of the current
repository (closed, unknown or another repository's) — and offer the ten as
above.
