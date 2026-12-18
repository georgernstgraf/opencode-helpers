---
description: Assess knowledge-check submissions and prepare reports
---
Runs in the teacher's private `<subject>-T` repository (sibling of the public
teaching repo). Grading outputs are committed and pushed there, never in a
public repository.

Use the `knowledge-assessment` skill for the full workflow. Both modes share
the run folder `<subject>-T/<kohorte>/<YYYY-MM-DD>_<slug>/` and the artifact
set:

- **Knowledge-Check (WÜ):** checkbox submissions against the knowledge
  solutions file; `vacuum.db` must exist in the current working directory at
  start (missing → stop immediately). Mandatory gate
  `verify-knowledge-points.py` before aggregation.
- **Praxisabgabe (folder submissions, e.g. Net.FX exports):** submission folders
  against the solution file under `<kohorte>/<YYYY-MM-DD>__test/`; `vacuum.db`
  lookup run folder → earlier cohort run folder (read-only) → LDAP fallback →
  STOP. Mandatory replacement gate `verify-practice-points.py --max <MAX>` after
  `aggregate-emails.py` and `emit-grade-tsv.py --write` and before the commit;
  never `verify-knowledge-points.py` in this mode.

Read the Anrede only from `<kohorte>/anrede.txt` via `read-anrede.sh`; a missing
or invalid file stops the run before the first write.

Required outputs:

- `GRADINGS.md`
- `CLASS.md`
- `<name>_grading.md` (one per student)
- `<name>_points.json` (one per student)
- `*_email.json` per student and `EMAIL.json`
- `noten.tsv`

Important constraints:

- If multiple submission versions exist, grade the highest version only.
- Use the point-based scoring rules defined in the `knowledge-assessment`
  skill; in Praxisabgabe mode apply the Beweis-Punkt-Regel.
- Keep `CLASS.md` anonymous because it may be committed publicly.
- Never include grade labels or percentages in grading outputs.
- Retrieve recipient email addresses from `vacuum.db` (Praxisabgabe address
  rule as above; WÜ requires `vacuum.db` in the CWD at start); never a
  `null`/empty `mailto`.
- Use the second-person address (Sie or Du from `anrede.txt`) and the email
  rules defined in the `knowledge-assessment` skill; keep feedback and bodies
  warm, respectful, well structured, and detailed.
