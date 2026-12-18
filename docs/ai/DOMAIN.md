---
type: Domain Notes
title: Domain Knowledge
description: Business rules and domain relationships not obvious from code.
tags: [helpers, domain]
generated: { by: opencode/knowledge-persistence, at: 2026-12-18T06:16:38Z }
status: stable
---
# Domain Knowledge

Business rules and domain relationships not obvious from code.

## Central Configuration

The `grading-shared` skill (`skills/grading-shared/SKILL.md`) provides centralized
configuration for all grading workflows:
- Class-to-address-style mapping
- Email generation protocol (greetings, closings, gender determination)
- Database lookup patterns
- Email JSON structure

All grading-related skills and commands reference this shared configuration.

## Entities

- **Student**: Submits knowledge-check answers, receives personalized feedback via email.
- **Teacher**: Generates exams from Git history, assesses submissions, sends bulk emails.
- **Class**: Group of students with shared communication preferences (formal/informal address).

## Rules

- Knowledge exams contain 10 multiple-choice questions and 3 free-text questions by default; the per-run `mc-count`/`free-count` override the defaults.
- Multiple-choice questions have exactly 4 answer options, worth 4 points total (1 point per correctly handled option).
- MC options are printed as editable checkbox lines `[ ] <Aussage>` (one statement per physical line, no letters, no bullets); students answer by replacing the bracket with `[x]` (true) or `[-]` (ambiguous), leaving `[ ]` for false.
- Solutions identify options positionally (`Richtig: ☑ ☑ ☐ ☑` plus one reason per position); the statements are not repeated.
- Free-text questions are worth 15 points each.
- Address style and email formulas: see `grading-shared` skill for centralized configuration.
- Students have one week to complete homework from the assignment date (e.g., March 11th assignment → March 18th deadline); submissions are only late after this one-week period.
- **Praxisabgabe (`knowledge-assessment`, Modus B):** folder submission against a solution file with a point key (generic; the Net.FX export is the documented concrete form: submission folders `pmm00XX (Vorname Nachname)`, teacher account from `settings.ini` excluded, `.LOG/`/`vorbereitung/` not graded). Sidecar `kind: homework` with `title` (`Praxistest <YYYY-MM-DD>`), one assignment entry `{from, to, title, max, points}`; `max` from the solution file. Numbers notation: sidecar `26.5`, `GRADINGS.md`/email `26,5`, `noten.tsv` rounded `27`. Gate `verify-practice-points.py --max <MAX>` after aggregation, never `verify-knowledge-points.py`. Beweis-Punkt-Regel: name/form criteria count literally, a deviation costs exactly that point, the submission is not rejected, the deduction is named as a formal deduction. No class comparison in the email body.

## Workflows

- **Exam generation**: Git history analysis → German exam file → separate solutions file.
- **Assessment**: Student submissions → point-based grading → individual feedback → class patterns → bulk email JSON.
- **Email composition**: Individual assessment → structured paragraphs → solutions note → sign-off → EMAIL.json.
- **Repository grading**: `repograde` skill (invoked directly, no command) → parses user request for mode (single-repo/bulk, filtered/unfiltered) → plan presentation → per-repo `<basename>_grading.md` and `<basename>_email.json` outputs → bulk master aggregation into `EMAIL.json`.
- **Project grading**: `projectgrade` skill (invoked directly, no command) → runs from inside project Git repo → holistic assessment of commits, PRs, issues, further contributions → qualitative per-student report `<basename>_grading.md` and `<basename>_email.json`.
- **Homework generation**: `homework` skill → auto-detect current lesson directory → discover sources → generate `Hausübung.md` inside lesson directory.

## Homework Formats

Homework assignments exist in two formats; grading skills must support both:

| Format | Filename | Location | Date Source |
|--------|----------|----------|-------------|
| Legacy cumulative | `Hausübungen.md` | CWD (class folder root) | German date parsing from headings |
| Per-lesson | `Hausübung.md` | Inside `<YYYY-MM-DD>_<topic>` directory | Extracted from directory name |

- Legacy format uses German date headings (`## Hausübung vom 16. März`).
- Per-lesson format extracts date from directory name directly (no parsing needed).
- If both exist for the same date, prefer per-lesson file.
- The `homework` skill only generates per-lesson format; it never creates cumulative files.

## Constraints

- All exam and assessment content must be written in German.
- All repository grading reports must be written in German.
- `CLASS.md` must remain anonymous for public repository use.
- `*_solutions.md` files are git-ignored to avoid exposing answers.
- Individual assessments must preserve paragraph spacing when copied to email bodies.
- Email body contains the ENTIRE grading report (long emails expected).
- Email bodies are plain ASCII text; only code blocks with backtick fences are allowed as Markdown formatting.

## Database

Databases and lookup protocol are defined in `grading-shared` skill.

| Database | Path | Purpose |
|----------|------|---------|
| UploadThing | `/home/georg/OneDrive/uploadthing.db` | Repository grading |
| Vacuum | `vacuum.db` (current directory) | Knowledge-check grading |

Table schema: `users` with columns `email`, `name`, `klasse`.

For WÜ runs `vacuum.db` must exist in the CWD at start; the Praxisabgabe-only
exception (run folder → earlier cohort run folder read-only → LDAP fallback →
STOP) is documented in `grading-shared` Praxisabgabe-Modus.
