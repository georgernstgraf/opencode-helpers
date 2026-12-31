---
name: issue-pipeline
description: >-
  Run one GitHub issue through the full pipeline: a flash agent plans it with
  the user, an independent reviewer verifies the plan, a flash agent implements
  it, the reviewer checks the result, and the issue is closed — autonomous from
  the settled plan to the close. Use when the user runs `/issue <N>` or says
  "issue pipeline", "run the pipeline for issue N", or wants a ticket done
  away from keyboard. Do not use for multi-issue coordination (orchestration),
  for a single focused change, or in read-only grading skills and student
  repositories.
license: MIT
compatibility: opencode
metadata:
  category: workflow
  scope: github
---

# Issue Pipeline

One issue, five phases, three sub-agents. The main session is the orchestrator:
it dispatches, relays, records state and escalates. It never authors the plan
or the code — that is what keeps its context small enough to hold the loops.

| Role | Agent file | Model |
| --- | --- | --- |
| Planner (flash) | `agents/issue-planner.md` | from the agent file's frontmatter |
| Reviewer (independent) | `agents/issue-reviewer.md` | from the agent file's frontmatter |
| Worker (flash) | `agents/issue-worker.md` | from the agent file's frontmatter |

**The agent file's frontmatter is the single source of truth for the model.**
The orchestrator dispatches WITHOUT a `model` parameter — the frontmatter
decides. Changing a model means editing the agent file's frontmatter, nothing
else; no skill text repeats the pin.

The reviewer comes from a different model family than the planner and worker
on purpose: a same-family reviewer shares the planner's blind spots. This
family-independence rule is the hard constraint; which concrete models sit in
the frontmatters is the owner's call.

**Visibility rule:** every dispatch and every progress report names the
agent's role together with its model and provider, read from the agent file's
frontmatter — e.g. `Issue Planner [<provider>/<model>]: Plan Issue #247`. The
user must never have to guess which model is working; a substitute model
(phase 2) is named the same way. The frontmatter stays the single source of
truth — no skill text repeats the pin.

## Sessions — reuse, rotation and recording

Subagents run in child sessions and can be continued by passing their session
ID to the `subagent` tool (`sessionID`, plus `agent` when the role changes —
for example the worker continues the planner session with
`agent="issue-worker"`). The orchestrator records every role's session ID in
the pipeline state and checks its context fill before each dispatch. The four
state roles are `planner`, `reviewer_a`, `reviewer_b` and `worker`:

```bash
$STATE session $TARGET --role planner --id ses_...
$STATE show $TARGET   # prints the sessions map
```

Default split: the planner and the worker keep one session across rounds —
their context compounds. A session over its reuse limit is compacted first,
not replaced at once: it is kept when the estimated post-compaction fill
satisfies the limit, and only three boundaries start fresh on purpose (table
and rules below). The reviewer starts a fresh session for the Frage-Sieb
(phase 1), recorded as `reviewer_a`, and does **not** carry it into the
plan-review loop: phase 2 always starts a fresh reviewer session
(replacing `reviewer_a`), because the plan review must not be anchored by the
sieve's classifications and dropped answers — a compaction would keep them as
the summary. Within the plan-review loop the session is reused; **session B**
is fresh for the code-review loop (see the Reviewer-B rule below for its one
exception). Reviewer independence lives in the context it does not share:
neither reviewer session ever sees the planner's or worker's context. Within a
loop the reviewer remembers only its own objections — a delta brief
re-verifies them against the current repository state (see
`agents/issue-reviewer.md`, "Folgerunden").

**Session reuse limits (the policy; the MCP `sessions` tools report data and
run `compact` on request — thresholds and verdicts stay here):**

| Role | Reuse only while | Over the limit |
| --- | --- | --- |
| Planner (existing session) | `context.percent <= 30` | compact, then decide on `after.percent <= 30` |
| Worker at phase-3 start | Planner session if `context.percent < 15` | compact the planner session, then decide on `after.percent < 15` |
| Worker (later rounds) | `context.percent <= 30` | compact, then decide on `after.percent <= 30` |
| Reviewer A (Frage-Sieb) | never reused — plan review always starts fresh | no compaction — deliberate |
| Reviewer A (plan-review loop) | `context.percent <= 30` | compact, then decide on `after.percent <= 30` |
| Reviewer B (start) | Reviewer-A session if `context.percent < 15`; otherwise a fresh session B | no compaction of A — deliberate |
| Reviewer B (later rounds) | `context.percent <= 30` | compact, then decide on `after.percent <= 30` |

- **Then decide** (every cell that says compact, then decide):
  `sessions.compact` (Code Mode `tools.sessions.compact`) returns `after`, an
  **estimate** of the post-compaction fill. Does `after.percent` satisfy the
  role's limit? Continue the same session (same ID) with the round's brief.
  Otherwise start fresh with the role's full brief and record the new ID.
  Fresh as well: a compaction that ended `failed` or `timeout`, and one that
  ended `completed` with `after: null` (no estimate). `busy` and `not_found`
  reach no decision; neither do `after` with `percent: null` (the model's
  context limit is unknown), a tool error from `sessions.compact`, and
  `compact` missing from the tool catalog (an older `sessions` MCP process)
  — all of them take the third dispatch path below: a fresh session with the
  full brief.
- **Stale after a compaction:** right after `compact`, `sessions.status` keeps
  reporting the pre-compaction fill until the session's next assistant step.
  Do not re-read `status` right after `compact` to judge the result — decide
  on `after`, and let the regular `sessions.status` check at the next boundary
  confirm.
- **Deliberately fresh — no compaction, in three places.** Frage-Sieb → plan
  review: a compacted sieve session would still carry the sieve's
  classifications and dropped answers as its summary, and plan-review
  independence lives in the context it does not share. Reviewer B starting
  from reviewer A: B must not inherit A's plan-review deliberations, not even
  in summarized form. A dead or lost session: there is nothing to compact.
  Each of the three starts with the role's full brief.
- Read the numbers with the `sessions` MCP: `sessions.status` for a known
  session ID (Code Mode `tools.sessions.status`), `sessions.list` /
  `sessions.find` to rediscover a session after a resume (`agent`,
  `directory`, `title_contains`, `parent_id`, `exclude`). The server reports
  data **and** performs one action: `sessions.compact` applies no threshold
  and gives no reuse verdict — the comparison stays in this skill. The status
  tools return `context.tokens`, `context.limit`, `context.percent`,
  `context.headroom` plus cumulative cost/tokens and **no verdict** — compare
  `context.percent` yourself.
- Before dispatching a role: load its ID from `$STATE show $TARGET`; if an ID
  exists, check it with `sessions.status`. Three paths: (1) within the role's
  limit and `state` is `idle` → continue it with
  `subagent(sessionID=..., agent=...)`; likewise an over-limit, idle session
  **whose row offers compaction** when the cost guard below forbids a
  rotation. (2) Over the limit, `state` is `idle`, the table's over-limit
  column offers compaction, and the cost guard allows a rotation →
  `sessions.compact`, then decide. (3) Everything else (a never-reused
  boundary, a dead session, a session that is not idle, a refused or failed
  compaction) → dispatch fresh with the role's full brief and record the
  returned session ID immediately with
  `$STATE session $TARGET --role ... --id ...`. A session whose fill cannot
  be read (`context.percent` is `null`, unknown model limit) takes path (3) —
  a fresh session with the full brief.
- Missing ID after a resume: `sessions.find` with the role's agent, the
  repository directory and `#<N>` in `title_contains` (dispatch descriptions
  carry the issue number). Reuse the newest idle candidate that satisfies the
  reuse table — the over-limit column applies to it too; otherwise start
  fresh.
- **Cost guard for rotation:** rotate only at a phase or round boundary, never
  mid-step, and not when only a small remainder of the phase or round budget
  is left (for example the final review round before close) — a fresh session
  re-pays onboarding input and thinking tokens. A compaction is not free
  either: it costs a summarising pass over the whole context and, right
  after a long turn, frees less than the drop to a summary suggests — the
  server keeps a budgeted tail of that turn — the `after`
  estimate shows that before anything is committed to. When the guard forbids
  a rotation because only a small remainder of the budget is left, the
  over-limit session is continued as it is — no compaction, no fresh start —
  for the remaining rounds. On rotation use the full brief plus pointers to
  the plan file, verdict files and state, as in the phase fallbacks below.
- Dispatch descriptions standardize on the role and issue, e.g.
  `Plan Issue #<N>`, `Frage-Sieb Issue #<N>`, `Plan-Review Issue #<N>`,
  `Implement Issue #<N>`, `Code-Review Issue #<N>` so `title_contains` can
  rediscover them.

## Non-default behaviors

1. **User interaction happens in phase 1 only.** From the settled plan to the
   close the pipeline runs without asking. The only user round is the sieved
   questions plus the ride-on choice (default: ride on); with no surviving
   questions the pipeline rides on silently. The only exits are an escalation
   (round cap, fundamental blocker) and a close that needs the user. A loop
   that stops shrinking its blocking count escalates before its cap; a visibly
   converging loop may use its full budget.
2. **The script counts, not the model.** Every reviewer verdict is registered
   with [scripts/pipeline-state.py](scripts/pipeline-state.py). The script
   prints the decision (`CONTINUE`, `APPROVED`, `ESCALATE`); the orchestrator
   acts on that line and never keeps the round count in its own context.
   Owner-authorized round extensions go through the script too
   (`$STATE budget $TARGET --phase <p> --rounds <n>`, counter reset included); the
   state file is never hand-edited.
3. **Push, then review.** The worker commits and pushes green units directly
   to the trunk line (the `issue-workflow` policy). Review findings become
   follow-up commits; nothing stays committed-but-not-pushed.

## Preconditions

- A Git repository with a GitHub remote. In an SVN working copy or a repository
  without an issue system, stop and report — this pipeline is issue-centred.
- Repository freshness per `AGENTS.global.md` (fetch; fast-forward only when
  nothing is local; with local changes report and let the user decide).
- The issue exists and is open: `gh issue view <N> --json title,body,comments`.
  Announce it ("Working under issue #<N>: <title>").
- Title the session after the issue: `#<N> <title>` (Code Mode
  `tools.opencode.session.rename`, omitting `sessionID` renames the current
  session) — set once, right after the announcement; a resumed run in a fresh
  session re-titles the same way.

## Working directory

Create the per-user temp directory with the script:

```bash
python3 ~/.config/opencode/skills/issue-pipeline/scripts/pipeline-state.py tmpdir
```

It prints `/tmp/opencode-<username>` (or a fresh private directory when that
name is taken by another user). The pipeline state and the plan file live
there, never in the repository:

```bash
STATE="python3 $HOME/.config/opencode/skills/issue-pipeline/scripts/pipeline-state.py --tmpdir <dir>"
STATUS="python3 $HOME/.config/opencode/skills/issue-workflow/scripts/issue-status.py"
TARGET="--repo <owner>/<repo> --issue <N>"
$STATE init $TARGET
```

Every state subcommand takes the explicit selector `$TARGET` — it makes
parallel or foreign state files in the shared per-user temp directory
harmless. Without a selector only a single existing state file is accepted.
`$STATUS` sets GitHub's native ticket status — the rules and the mapping live
in `issue-workflow`, "Ticket Status"; never write the status another way.

`init` prints `NEW planning` (a fresh state file — the ticket may already carry
a plan) or `RESUME <phase>` — after a lost session, run
`/issue <N>` again and pick up at the printed phase. The plan comment on the
issue is the canonical plan; the plan file is a working copy. A planning
state whose `comment` is still `null` first checks for an issue-triage plan
comment to adopt (see "Triage hand-off" under Phase 1).

Owner asides that arrive mid-loop — clarifications, re-scopings, accepted
risks — are recorded by the orchestrator in a notes file in the working
directory (`close-notes.txt`) and travel as fixed constraints into every
subsequent brief; phase 5 hands them to `knowledge-persistence` for the
`docs/ai/` write-back.

## Phase 1 — Planning (interactive)

### Triage hand-off (re-entry into a triaged issue)

The daily `issue-triage` run already executes the first half of phase 1 and
leaves two artifacts on the ticket: a marker plan comment whose body starts
with `<!-- issue-triage-plan -->` (the plan plus a **Triage-Ergebnis** block)
and exactly one triage label — `open questions` or `ready to ride on`.

Whenever the state is `NEW planning` (or a resumed `planning` state whose
`comment` is still `null`), check the issue for that marker comment and
label **before** dispatching the planner. If both are present, adopt them
instead of re-running the planner and the Frage-Sieb:

1. Save the marker comment body verbatim as the plan file — the
   `<!-- issue-triage-plan -->` line stays the first line — and record it
   with `$STATE adopt $TARGET --comment <id> --label "<label>"`. It prints
   `ADOPTED open questions` (phase stays `planning`) or
   `ADOPTED ready to ride on` (phase jumps to `implementation`).
2. **`open questions`** — planner and Frage-Sieb already ran; the surviving
   owner questions are in the comment's **Triage-Ergebnis** block under
   "Verbleibende Owner-Fragen" (each with its proposed answer), and the
   "Bereits geklärt" lines are the sieve's dropped questions. Go directly
   to the question round: ask those surviving questions (not a fresh
   planner batch) with the same ride-on question as the last question of
   the round, and show the already-settled lines as transparency lines. A
   repo-owner comment newer than the marker comment is an owner answer or
   constraint: carry it in the planner brief below instead of asking it
   again. If the block names no question, skip the user round like an empty
   sieve.
   After the round, dispatch a fresh planner with the plan file and the
   owner's answers to fold them into the plan (resolving the open-questions
   section and updating the Abschlussbedingung); record its session as
   `planner`. Then update the marker comment **in place**
   (`gh api --method PATCH repos/<owner>/<repo>/issues/comments/<id> -F
   body=@<plan file>` — never `gh issue comment`; the ticket keeps exactly
   one plan comment, and the `<!-- issue-triage-plan -->` line stays first),
   switch the label from `open questions` to `ready to ride on`
   (`gh issue edit <N> --add-label "ready to ride on" --remove-label "open
   questions"`), set the ticket status to `Todo` (`$STATUS set <N> "Todo"` —
   rules in `issue-workflow`, "Ticket Status"), and enter the plan-review loop
   (`$STATE enter $TARGET --phase plan_review`) as usual. The triage plan
   was not plan-reviewed yet, so phase 2 runs normally.
3. **`ready to ride on`** — triage already ran planner, Frage-Sieb and an
   approved plan-review loop; no owner question is open. Do not dispatch a
   planner, a Frage-Sieb or a plan review: go straight to phase 3 and
   record the base commit before the worker starts.

If the marker comment or the triage label is missing, the label and the
Triage-Ergebnis disagree, or the state is `RESUME` past planning, the normal
phase-1 flow applies. A classification of `epic` or `trivial` recorded in
the adopted plan is honoured as usual.

Dispatch the **planner** with a brief that carries only what it cannot look up:
the issue number, the repository path, the plan file path, and the repo's
knowledge entry point (`docs/ai/index.md` or the order in its `AGENTS.md`).
Record the returned session ID as `planner` (`$STATE session $TARGET --role
planner --id <ID>`).

The planner reads the onboarding files, the issue and the code, writes the
plan file and reports: the files it read (one line each — the reviewer checks
this list against the bootstrap order), a size classification, and **all**
open questions in one batch, each with a proposed answer. The plan also
carries the supersession sweep: every other open ticket classified against
the current one (`superseded-by-this` / `overlaps` / `unrelated`; the
planner agent owns the mechanics). Uncertain classifications surface as
owner-decision questions in the same round — the user approves the ticket
closures together with the plan.

- **Question sieve (before the first user interaction).** Dispatch the
  **reviewer** once in its Frage-Sieb mode (see `agents/issue-reviewer.md`)
  with the question list. It classifies every question — `owner-decision`
  stays in the user round, `planner-decidable` is dropped with its answer and
  evidence, duplicates are merged — and MAY ADD questions the planner failed
  to ask, by the same evidence rule. "Needs-owner" is justified only by what
  is NOT derivable from the repository (a preference, a product call, a risk
  acceptance). The sieve consumes no round budget (it runs before
  `$STATE enter $TARGET --phase plan_review`). Dropped questions appear in the user
  round as one transparency line each ("already settled — applying X
  (source: …)"), overridable by typing a custom answer. Record the session as
  `reviewer_a` (`$STATE session $TARGET --role reviewer_a --id <ID>`), but
  keep it only for the sieve: phase 2 always starts a fresh reviewer session
  so plan review does not carry the sieve's context — the sieve session is
  deliberately not compacted either (see "Deliberately fresh" above).
- **Question round (only when questions survive).** When the sieve leaves at
  least one `owner-decision` question, ask them all in one round (`question`
  tool) and append, as the last question of the same round, the ride-on
  choice: "ride all the way to the end, or see the plan first?" with options
  "Ride on — to the end" (default, first option) and "see the plan first".
  Accepting the proposed answers is one reply and therefore defaults to ride
  on; the user may also grill the plan (`grilling` skill) — relay each answer
  round to the planner's session.
- **Ride on (default).** The planner folds the answers in and finalizes the
  plan file; post it as one comment (`gh issue comment <N> --body-file <plan
  file>`), record the comment id (`$STATE comment $TARGET --id <id>`) and
  enter the review loop (`$STATE enter $TARGET --phase plan_review`) — no
  separate approval wait. The plan-review loop is the gate; `ESCALATE` still
  reaches the user.
- **See the plan first.** Present the plan; the user may grill it (`grilling`
  skill) — relay each answer round to the planner's session; when the user
  approves, post it as one comment, record the comment id and enter the
  review loop.
- **Empty sieve → automatic ride-on.** When the sieve leaves no question,
  there is NO user round: the planner finalizes the plan file, the
  orchestrator posts it as one comment and enters the review loop — same
  steps, no choice. If the owner dislikes the plan, a git rollback is the
  remedy.
- **Bypass:** a classification of `trivial` (one file, one verification cycle)
  ends the pipeline. Do the change directly in the session under
  `issue-workflow`; delegation would cost more than the change.
- **Hand-over:** a classification of `epic` (several sub-issues with
  dependencies) ends the pipeline in favour of the `orchestration` skill.

## Phase 2 — Plan review (autonomous loop)

Start a **fresh reviewer session** — never continue the Frage-Sieb session —
and record it as `reviewer_a` (replacing the sieve session). The brief
carries only what the reviewer cannot look up: the issue number, the plan file
path, the review mode Plan-Review and the plan anchors/claims to verify. If a
plan-review session already exists from an earlier round, reuse it per the
reuse table (over the limit: compact first, then decide) and continue with a
delta brief. If the orchestrator session was
lost and resumed, try `sessions.find` for a reusable plan-review session
before starting fresh. The reviewer reads the repository itself — verifying
each superseded-ticket claim against the actual issue; a wrong claim is
blocking — and answers with a verdict in this exact shape:

```json
{ "verdict": "approved" | "objections",
  "blocking":     [ { "id": "...", "location": "path:line", "problem": "...",
                      "evidence": "...", "required_change": "..." } ],
  "non_blocking": [ { "id": "...", "location": "...", "suggestion": "..." } ] }
```

Only `blocking` items keep the loop open. The reviewer reports the JSON and
writes nothing — the orchestrator saves it to a verdict file and registers it:

```bash
$STATE verdict $TARGET --phase plan_review --file <verdict file>
```

- `CONTINUE n/<budget>` — send every blocking item to the planner's **existing**
  session (its session ID), have it revise the plan file and answer each item,
  then update the plan comment in place and continue the **plan-review
  session** with a delta brief: only the blocking item IDs and the planner's
  per-item answers — no repeated plan, issue or history (see "Folgerunden" in
  the reviewer agent file).
- `APPROVED` — append the non-blocking suggestions to the plan as an optional
  section, update the plan comment, go to phase 3.
- `ESCALATE` — stop the loop. Report the open blocking items to the user and
  wait; do not start the implementation on a contested plan.

To update the comment in place:
`gh api --method PATCH repos/<owner>/<repo>/issues/comments/<id> -F body=@<plan file>`.

If the reviewer fails to start or reports a provider error (quota, rate limit,
authentication — not a poor review), re-dispatch it once WITHOUT a `model`
override. If the same provider errors again, ask the user for a substitute
model — the only hard constraint is the family rule (≠ planner/worker
family) — dispatch the substitute without an override, and say the
substitution in the report (visibility rule: name provider and model). If the
session itself is dead (start failure, lost session), fall back to a fresh
session with the full brief; the verdict files in the working directory keep
the loop's history.

## Phase 3 — Implementation (autonomous)

Set the ticket status to `In progress` (`$STATUS set <N> "In progress"` —
rules in `issue-workflow`, "Ticket Status"). Before the worker starts, record
the base commit of the diff:

```bash
$STATE base $TARGET --sha "$(git rev-parse HEAD)"
```

Dispatch the worker per the reuse table: if the planner session is idle and
its fill is `< 15 %`, continue it with `agent="issue-worker"` and record the
same ID as `worker`; otherwise compact the planner session first
(`sessions.compact`) and continue it the same way when the post-compaction
estimate `after.percent` is `< 15 %`; otherwise start a fresh worker session
and record it as `worker`.

Only once the worker has reported, open the code review loop with
`$STATE enter $TARGET --phase code_review` (refused without the base commit; a
mis-sequenced enter is corrected with `$STATE phase $TARGET --set implementation`).

The brief points at the plan file and follows the mandatory delegation
components of the `orchestration` skill: step 0 pull (abort and report on
divergence), self-discovery over a fixed file list, atomic finish (commit and
push, or an explicit blocker), process cleanup, and the report shape (files
changed, exact commands, pushed SHAs, pass/fail per verification). Commits
reference the issue (`(#<N>)`) and are green — `issue-workflow` owns both
rules. Fork-policy repositories follow the `fork-policy` skill.

The worker never closes the issue. A fundamental blocker (a design decision, a
missing dependency) comes back as the report and goes to the user.

## Phase 4 — Code review (autonomous loop)

Once the code review loop is open, dispatch the **reviewer** as session B: if
the `reviewer_a` session is idle and its fill is `< 15 %`, continue it;
otherwise start a FRESH session B (it must not inherit session A's plan-review
deliberations unless the 15 % rule explicitly reuses A — a compacted A is not
an option here, because its summary would still carry those deliberations).
Record the resulting session as `reviewer_b`. The brief names the issue
number, the plan file, the
diff range (`git diff <base>..<HEAD>`; the base is in `$STATE show $TARGET`),
the changed files (`git diff --stat <base>..<HEAD>`), the touched test files
and the plan's checklist. It checks test quality (forced execution, not a
cached green), unnecessary complexity, and conformance to the plan's
checklist. The reviewer is
read-only by design: it reads tests and artifacts but runs no build.

Register the verdict with `$STATE verdict $TARGET --phase code_review --file <file>`.

- `CONTINUE n/<budget>` — send the blocking items to the worker's **existing**
  session; it fixes them in green follow-up commits and reports. Then
  continue **session B** with a delta brief: only the blocking item IDs and
  the worker's fix report with the commit SHAs — no repeated plan or history.
- `APPROVED` — run the post-flight sweep of the `orchestration` skill: in the
  touched repository `git status -sb` and `git log origin/main..HEAD`, kill
  stray processes, and run one forced, filtered aggregate verification against
  the pushed state yourself. Spot-check one claim of the worker's report.
- `ESCALATE` — stop and report the open items to the user.

## Phase 5 — Close

Apply the completion criteria of `issue-workflow`: the implementation covers
the issue goal, verification is green, no sub-issue is open, and the user has
not signalled anything against closing. Knowledge persistence (with the
close-notes) runs **before** the close, as the issue's last commit — the
pre-close pattern of `issue-workflow`.

- The plan states one of two closing conditions. **Autonomous:** close the
  issue, name the number in the final message, then archive the finished run
  with `$STATE archive $TARGET` — it prints `ARCHIVED <name>` (the state file
  moves to `issue-pipeline/archive/` and the shared tmpdir stays clean).
- **User action needed** (the plan names what, e.g. a device check): do not
  close and do not archive. Report what is done and what the user has to do;
  the state stays in `closing` so `/issue <N>` resumes with `RESUME closing`.
- **Verdict label for a device-check closing condition:** when the issue author
  is the repository owner, the issue carries `owner-verdict`. When the author is
  **not** the repository owner, it carries `reporter-verdict` instead of
  `owner-verdict`, and the tester checklist comment is addressed to the reporter
  (short, user-facing, with the expectation at every checkpoint). The issue also
  gets the status `In review` (`$STATUS set <N> "In review"` — rules in
  `issue-workflow`, "Ticket Status"). The label is
  removed when the reporter confirms or closes the issue. Both labels are
  auto-closed after 30 days of silence by the weekly `issue-janitor`.
- **Superseded tickets:** for every ticket the settled plan names as
  `superseded-by-this` — and only those — close it with a referencing
  comment (`superseded by #<N>, implemented in <sha>`) once verification is
  green. The list was settled in phase 1 (user-approved or rode on) and
  reviewer-verified in phase 2; anything beyond it needs its own approval.

## Report

The final message names the issue, the pushed commits, the verification
result, both review outcomes (rounds used), whether the plan rode on (silent
or on user answers) or was explicitly approved, the superseded tickets closed
(if any), and anything left for the user. It also names which role ran on
which provider and model (visibility rule).

## Pointers

- `issue-triage` reuses phase 1 (planner, Frage-Sieb, plan review) for the
  daily labeling run and adds the two triage labels; the phase rules stay here,
  not in a second copy.
- `issue-workflow` owns the issue lifecycle: duplicate check, commit rules,
  closing. Do not restate its commands here.
- `orchestration` owns multi-issue decomposition and the delegation brief
  components used in phases 3 and 4.
- `session-context` owns the `sessions` MCP tools (`status`, `list`, `find`,
  `compact`) and the meaning of their fields; the reuse policy lives in this
  skill.
- `grilling` owns the plan stress-test in phase 1.
- `knowledge-persistence` owns the `docs/ai/` bootstrap order the planner reads.

## Done when

- [ ] The plan was posted as a comment and updated in place after each round.
- [ ] Every reviewer verdict was registered with the state script; no loop ran
  past its budget without an escalation.
- [ ] The implementation was pushed, issue-linked and green, and an
  independent aggregate verification passed against the pushed state.
- [ ] The issue was closed, or the user got a report naming the action that
  only they can take.
- [ ] Approved superseded tickets (if any) were closed with referencing
  comments.
- [ ] A triaged issue (marker comment + triage label) was adopted via
  `$STATE adopt` without a second planner/Frage-Sieb run, or the normal
  phase-1 flow applied because no triage artefact was present.
- [ ] The ticket status tracked the pipeline (`Todo` at the triage hand-off,
  `In progress` at phase 3, `In review` on the verdict label) via `$STATUS
  set` — rules in `issue-workflow`, "Ticket Status".
