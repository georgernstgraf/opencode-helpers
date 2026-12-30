#!/usr/bin/env python3
"""Keep GitHub's native issue status in step with the label-carried lifecycle (stdlib only, hermetic).

GitHub's native issue **status** (public preview) is a second axis next to
the labels: labels classify a ticket, the status shows its lifecycle on the
board and in the `Active` filter. This script is the single writer for it —
`gh` has no `--status` flag, an unauthorized or unavailable status write is
ignored silently, and every write is read back.

Subcommands (one line per event on stdout; failures print one line to stderr):

  show [--repo O/R] [--state open|all]   one line per issue (ascending by
                                         number): number, current status (or
                                         `none`), labels, derived status, and a
                                         trailing `*` where `sync` would write;
                                         ends with `SHOW <repo>: <n> open, <k>
                                         would move`
  set <number> <status> [--repo O/R]     explicit transition, may go backwards;
                                         refuses closing-category names (`Done`,
                                         `Not planned`, `Duplicate`), `Draft`,
                                         unknown names and closed issues;
                                         already set prints `STATUS #<N>
                                         already <status>`
  sync [<number>] [--repo O/R] [--dry-run]
                                         catch-up, forward only: derive the
                                         status from the labels and write only
                                         when the current rank is lower; a
                                         foreign status is skipped; with
                                         `<number>` only that issue (closed
                                         issue exits 2); `--dry-run` prints
                                         `WOULD SET ...` and writes nothing

Mapping (precedence top-down):
  owner-verdict / reporter-verdict -> In review
  in progress                      -> In progress
  ready to ride on                 -> Todo
  anything else                    -> Backlog

Forward order: none (-1) < Backlog (0) < Todo (1) < In progress (2) <
In review (3). Status names match case-insensitively; output uses the
canonical spelling. Exit codes: 0 ok (also "nothing to do" and `--dry-run`),
2 usage error, 3 at least one write was ignored, 4 a `gh` call failed.
"""

import argparse
import json
import re
import subprocess
import sys

OPEN_STATUSES = ("Backlog", "Todo", "In progress", "In review")
CLOSING_STATUSES = ("Done", "Not planned", "Duplicate")
DRAFT_STATUS = "Draft"
MANAGED_STATUSES = OPEN_STATUSES + CLOSING_STATUSES + (DRAFT_STATUS,)
RANK = {None: -1, "Backlog": 0, "Todo": 1, "In progress": 2, "In review": 3}
CANONICAL = {name.lower(): name for name in MANAGED_STATUSES}
VERDICT_LABELS = ("owner-verdict", "reporter-verdict")
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
IGNORED_SUFFIX = "(no permission, or issue statuses unavailable in this repository)"


class GhError(Exception):
    """A `gh` invocation failed or returned unusable output."""


def fail(message, code):
    print(" ".join(str(message).split()), file=sys.stderr)
    sys.exit(code)


def gh(*argv):
    try:
        proc = subprocess.run(["gh", *argv], capture_output=True, text=True)
    except OSError as error:
        raise GhError(str(error))
    if proc.returncode != 0:
        lines = (proc.stderr or proc.stdout or "").strip().splitlines()
        detail = lines[-1] if lines else "exit status {}".format(proc.returncode)
        raise GhError(detail)
    return proc.stdout


def gh_json(*argv):
    text = gh(*argv)
    try:
        return json.loads(text)
    except ValueError as error:
        raise GhError("invalid JSON from gh api: {}".format(error))


def canonical_name(name):
    if name is None:
        return None
    return CANONICAL.get(" ".join(str(name).split()).lower())


def display_status(name):
    """The canonical spelling for a managed status, the raw name otherwise."""
    if name is None:
        return None
    return canonical_name(name) or str(name)


def resolve_repo(args):
    if args.repo is not None:
        if not REPO_RE.match(args.repo):
            fail("invalid --repo {!r}: expected OWNER/REPO".format(args.repo), 2)
        return args.repo
    try:
        repo = gh(
            "repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner"
        ).strip()
    except GhError as error:
        fail("no repository: pass --repo OWNER/REPO (gh repo view failed: {})".format(error), 2)
    if not repo:
        fail("no repository: pass --repo OWNER/REPO", 2)
    return repo


def status_of(issue):
    status = issue.get("status")
    if not isinstance(status, dict):
        return None
    name = status.get("name")
    return str(name) if name else None


def labels_of(issue):
    labels = []
    for label in issue.get("labels") or []:
        if isinstance(label, dict):
            name = label.get("name")
        else:
            name = label
        if name:
            labels.append(str(name))
    return labels


def derive(labels):
    names = set(labels)
    if any(label in names for label in VERDICT_LABELS):
        return "In review"
    if "in progress" in names:
        return "In progress"
    if "ready to ride on" in names:
        return "Todo"
    return "Backlog"


def list_issues(repo, state):
    """Open/all issues page by page, pull requests dropped."""
    issues = []
    page = 1
    while True:
        batch = gh_json(
            "api",
            "repos/{}/issues?state={}&per_page=100&page={}".format(repo, state, page),
        )
        if not isinstance(batch, list):
            raise GhError("expected a list of issues from gh api")
        for entry in batch:
            if isinstance(entry, dict) and "pull_request" not in entry:
                issues.append(entry)
        if len(batch) < 100:
            break
        page += 1
    return issues


def get_issue(repo, number):
    issue = gh_json("api", "repos/{}/issues/{}".format(repo, number))
    if not isinstance(issue, dict):
        raise GhError("expected an issue object from gh api")
    return issue


def patch_status(repo, number, wanted):
    response = gh_json(
        "api",
        "--method",
        "PATCH",
        "repos/{}/issues/{}".format(repo, number),
        "-f",
        "status={}".format(wanted),
    )
    if not isinstance(response, dict):
        raise GhError("expected an issue object from gh api")
    return response


def cmd_show(args):
    repo = resolve_repo(args)
    try:
        issues = list_issues(repo, args.state)
    except GhError as error:
        fail("gh api failed: {}".format(error), 4)
    issues.sort(key=lambda issue: issue.get("number") or 0)
    open_count = 0
    would_move = 0
    for issue in issues:
        number = issue.get("number")
        labels = labels_of(issue)
        derived = derive(labels)
        raw = status_of(issue)
        current = canonical_name(raw)
        foreign = raw is not None and current not in OPEN_STATUSES
        star = ""
        if issue.get("state", "open") == "open":
            open_count += 1
            current_rank = RANK.get(current, -1)
            if not foreign and current_rank < RANK[derived]:
                star = "\t*"
                would_move += 1
        label_text = ", ".join(labels) if labels else "-"
        print(
            "#{}\t{}\t{}\t{}{}".format(
                number, display_status(raw) or "none", label_text, derived, star
            )
        )
    print("SHOW {}: {} open, {} would move".format(repo, open_count, would_move))


def cmd_set(args):
    wanted = canonical_name(args.status)
    if wanted is None:
        fail(
            "unknown status {!r}: managed statuses are {} (closing is `gh issue close`)".format(
                args.status, ", ".join(OPEN_STATUSES)
            ),
            2,
        )
    if wanted not in OPEN_STATUSES:
        fail(
            "refusing to set status {}: only {} can be set here (closing is `gh issue close`)".format(
                wanted, ", ".join(OPEN_STATUSES)
            ),
            2,
        )
    if args.number < 1:
        fail("invalid issue number {}".format(args.number), 2)
    repo = resolve_repo(args)
    try:
        issue = get_issue(repo, args.number)
    except GhError as error:
        fail("gh api failed on #{}: {}".format(args.number, error), 4)
    if issue.get("state") == "closed":
        fail(
            "issue #{} is closed — reopen it first (`gh issue reopen`)".format(
                args.number
            ),
            2,
        )
    raw = status_of(issue)
    if (raw or "").lower() == wanted.lower():
        print("STATUS #{} already {}".format(args.number, wanted))
        return
    start = display_status(raw) or "none"
    try:
        response = patch_status(repo, args.number, wanted)
    except GhError as error:
        fail("gh api failed on #{}: {}".format(args.number, error), 4)
    got = status_of(response)
    if (got or "").lower() != wanted.lower():
        print(
            "STATUS #{} IGNORED: wanted {}, is {} {}".format(
                args.number, wanted, display_status(got) or "none", IGNORED_SUFFIX
            )
        )
        sys.exit(3)
    print("STATUS #{} {} → {}".format(args.number, start, wanted))


def cmd_sync(args):
    repo = resolve_repo(args)
    target = args.number
    if target is not None:
        if target < 1:
            fail("invalid issue number {}".format(target), 2)
        try:
            issue = get_issue(repo, target)
        except GhError as error:
            fail("gh api failed on #{}: {}".format(target, error), 4)
        if issue.get("state") == "closed":
            fail(
                "issue #{} is closed — reopen it first (`gh issue reopen`)".format(
                    target
                ),
                2,
            )
        issues = [issue]
    else:
        try:
            issues = list_issues(repo, "open")
        except GhError as error:
            fail("gh api failed: {}".format(error), 4)
    issues.sort(key=lambda issue: issue.get("number") or 0)
    counts = {name: 0 for name in OPEN_STATUSES}
    set_count = unchanged = skipped = ignored = 0
    for issue in issues:
        number = issue.get("number")
        derived = derive(labels_of(issue))
        raw = status_of(issue)
        current = canonical_name(raw)
        if raw is not None and current not in OPEN_STATUSES:
            print(
                "SKIP #{} (status {} is not managed here)".format(
                    number, display_status(raw)
                )
            )
            skipped += 1
            continue
        if RANK[current] >= RANK[derived]:
            unchanged += 1
            continue
        if args.dry_run:
            print(
                "WOULD SET #{} {} → {}".format(number, current or "none", derived)
            )
            counts[derived] += 1
            set_count += 1
            continue
        try:
            response = patch_status(repo, number, derived)
        except GhError as error:
            fail("gh api failed on #{}: {}".format(number, error), 4)
        got = status_of(response)
        if (got or "").lower() != derived.lower():
            print(
                "STATUS #{} IGNORED: wanted {}, is {} {}".format(
                    number, derived, display_status(got) or "none", IGNORED_SUFFIX
                )
            )
            ignored += 1
            continue
        print("STATUS #{} {} → {}".format(number, current or "none", derived))
        counts[derived] += 1
        set_count += 1
    verb = "would set" if args.dry_run else "set"
    heading = (
        "SYNC {} #{}:".format(repo, target)
        if target is not None
        else "SYNC {}:".format(repo)
    )
    print(
        "{} {} open, {} {} ({} In review, {} Todo, {} In progress, {} Backlog), "
        "{} unchanged, {} skipped, {} ignored".format(
            heading,
            len(issues),
            set_count,
            verb,
            counts["In review"],
            counts["Todo"],
            counts["In progress"],
            counts["Backlog"],
            unchanged,
            skipped,
            ignored,
        )
    )
    if ignored:
        sys.exit(3)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)

    show = sub.add_parser("show")
    show.add_argument("--repo", metavar="OWNER/REPO")
    show.add_argument("--state", choices=["open", "all"], default="open")
    show.set_defaults(func=cmd_show)

    set_cmd = sub.add_parser("set")
    set_cmd.add_argument("number", type=int)
    set_cmd.add_argument("status")
    set_cmd.add_argument("--repo", metavar="OWNER/REPO")
    set_cmd.set_defaults(func=cmd_set)

    sync = sub.add_parser("sync")
    sync.add_argument("number", type=int, nargs="?")
    sync.add_argument("--repo", metavar="OWNER/REPO")
    sync.add_argument("--dry-run", action="store_true")
    sync.set_defaults(func=cmd_sync)

    args = parser.parse_args(argv)
    args.repo = getattr(args, "repo", None)
    args.func(args)


if __name__ == "__main__":
    main()
