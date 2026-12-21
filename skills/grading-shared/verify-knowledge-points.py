#!/usr/bin/env python3
"""Structure check and score recomputation for knowledge-check runs.

Usage: verify-knowledge-points.py [OPTIONS]

Run inside a knowledge-assessment run folder (private -T repo). This script
does NOT grade and does NOT write anything: it

1. checks the structure of the exam file (Angabe), the solutions file
   (Loesungen) and every student submission — the number of checkbox fields
   per question must be identical across all three (Angabe = Loesungen =
   Abgabe, per question),
2. recomputes every student's score deterministically from the extracted
   marks (+1 correctly handled / -1 wrongly handled, per-question minimum 0,
   `[-]` counts 0 points) and compares it against the claimed value in the
   student's *_points.json sidecar.

It is an advisory consistency gate: any reported DIFFERENCE must be resolved
by re-examining the AI grading — the script never corrects or overwrites a
score, and it never decides which statements are correct (that is the
solutions file's job, applied mechanically here).

Files discovered in the current working directory:
  - Angabe:    the exam file given via --angabe (or the only knowledge_*.md
               without a name prefix and without _solutions)
  - Loesung:   *_solutions.md (or via --loesung)
  - Abgaben:   *-knowledge_*.md (student files), excluding Angabe/Loesung
  - Sidecars:  <name>_points.json matched by normalized student name

Options:
  --angabe FILE      exam file (default: auto-discover)
  --loesung FILE     solutions file (default: auto-discover)
  --allow-missing-points  do not fail when a submission has no points.json
                     (retroactive verification of old runs)
  --quiet            only print the summary line(s)

Exit code 0 when everything is consistent, 1 when any check fails.
"""

import argparse
import json
import re
import sys
from pathlib import Path

FIELD_RE = re.compile(r"\[([^\[\]]{0,12})\]")
FENCE_RE = re.compile(r"```.*?```|~~~.*?~~~", re.S)
IMG_RE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
LINK_RE = re.compile(r"\[[^\]]*\]\([^)]*\)")
CODESPAN_RE = re.compile(r"`[^`\n]*`")
QUESTION_RE = re.compile(r"^#{3}\s*(\d+)[.:)\-–]?\s*", re.M)
RICHTIG_RE = re.compile(r"^Richtig:\s*(.+)$", re.M)


def clean_text(text: str) -> str:
    """Remove content that contains square brackets but is not a mark."""
    text = FENCE_RE.sub(" ", text)
    text = IMG_RE.sub(" ", text)
    text = LINK_RE.sub(" ", text)
    text = CODESPAN_RE.sub(" ", text)
    return text


def classify(token: str) -> str:
    t = token.strip().lower()
    if t in ("x", "x ", " x", "+", " +"):
        return "checked"
    if t in ("", "-", " -"):
        if token.strip() == "":
            return "empty"
        return "dash"
    if "x" in t or "+" in t:
        return "checked"
    if "-" in t:
        return "dash"
    return "other"


def split_questions(text: str):
    """Return {qnum: section_text} based on '### N.' headings."""
    heads = list(QUESTION_RE.finditer(text))
    out = {}
    for i, m in enumerate(heads):
        start = m.end()
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        qnum = int(m.group(1))
        if qnum in out:
            raise ValueError(f"Doppelte Fragenummer {qnum}")
        out[qnum] = text[start:end]
    return out


def fields_per_question(text: str):
    """{qnum: list of (kind, token)} using positional mark order."""
    qs = split_questions(clean_text(text))
    return {
        q: [(classify(tok), tok) for tok in FIELD_RE.findall(sec)]
        for q, sec in qs.items()
    }


def solution_pattern(text: str):
    """{qnum: [True/False]} from 'Richtig: ☑ ☐ …' lines."""
    qs = split_questions(text)
    pattern = {}
    for q, sec in qs.items():
        m = RICHTIG_RE.search(sec)
        if not m:
            pattern[q] = None
            continue
        line = m.group(1)
        vals = []
        for ch in line:
            if ch in "☑✔xX✓":
                vals.append(True)
            elif ch in "☐□✗oO-–":
                vals.append(False)
        pattern[q] = vals
    return pattern


def norm(name: str) -> str:
    return re.sub(r"[-_\s]+", "_", name).strip("_").lower()


def recompute(marks, pattern, penalty=True):
    """Score one question from its marks vs the solution pattern.

    penalty=True: +1 correctly handled / -1 wrongly handled, floored at 0
    (the default +1/-1 exam model). penalty=False: +1 per correctly handled
    option, 0 otherwise (legacy +1-only model), no floor needed.
    """
    if pattern is None:
        return None
    raw = 0
    for i, (kind, _tok) in enumerate(marks):
        if i >= len(pattern):
            break
        truth = pattern[i]
        if kind == "dash" or kind == "other":
            continue  # 0 Punkte
        correct = (kind == "checked") == truth
        if penalty:
            raw += 1 if correct else -1
        else:
            raw += 1 if correct else 0
    if penalty:
        return max(0, min(raw, len(pattern)))
    return min(raw, len(pattern))


def discover(folder: Path):
    knowledge = [
        p for p in folder.glob("*.md") if "knowledge" in p.name.lower()
    ]
    loesung = [p for p in knowledge if p.stem.endswith("_solutions")]
    angabe = [p for p in knowledge if p not in loesung and re.match(
        r"^knowledge_", p.name, re.I)]
    abgaben = [
        p for p in knowledge
        if p not in loesung and p not in angabe and not re.match(
            r"^knowledge_", p.name, re.I)
    ]
    if len(angabe) != 1 or len(loesung) != 1:
        return None, None, abgaben
    return angabe[0], loesung[0], abgaben


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--angabe")
    ap.add_argument("--loesung")
    ap.add_argument("--allow-missing-points", action="store_true")
    ap.add_argument("--scoring", choices=["penalty", "no-penalty"],
                    default="penalty",
                    help="penalty: +1/-1 mit Frage-Minimum 0 (Standard der "
                         "+1/-1-Prüfungen); no-penalty: +1 je korrekt "
                         "behandelter Option (Altmodell ohne Abzug)")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    folder = Path.cwd()
    angabe = Path(args.angabe) if args.angabe else None
    loesung = Path(args.loesung) if args.loesung else None
    if angabe is None or loesung is None:
        d_ang, d_loes, d_abg = discover(folder)
        angabe = angabe or d_ang
        loesung = loesung or d_loes
        abgaben = [p for p in d_abg if p not in (angabe, loesung)]
    else:
        abgaben = [
            p for p in folder.glob("*-knowledge_*.md")
            if p not in (angabe, loesung)
        ]
    if angabe is None or loesung is None or not angabe.exists() or not loesung.exists():
        print("FEHLER: Angabe oder Lösungsdatei nicht gefunden.", file=sys.stderr)
        return 1

    problems = []
    warn = []

    exam_fields = fields_per_question(angabe.read_text(encoding="utf-8"))
    pattern = solution_pattern(loesung.read_text(encoding="utf-8"))

    if not args.quiet:
        total_fields = sum(len(v) for v in exam_fields.values())
        print(f"Angabe:   {angabe.name} — {len(exam_fields)} Fragen, "
              f"{total_fields} Ankreuzfelder")
        print(f"Lösung:   {loesung.name} — {len(pattern)} Fragen")

    # Check 1: Angabe <-> Lösungen
    for q in sorted(set(exam_fields) | set(pattern)):
        n_exam = len(exam_fields.get(q, []))
        n_pat = len(pattern.get(q) or [])
        if q not in exam_fields:
            problems.append(f"Frage {q}: in der Angabe fehlt der Abschnitt")
        elif q not in pattern:
            problems.append(f"Frage {q}: in der Lösungsdatei fehlt 'Richtig:'")
        elif n_exam != n_pat:
            problems.append(
                f"Frage {q}: Angabe {n_exam} Felder vs. Lösung {n_pat} Positionen")

    # Check 2 + 3: Abgaben — Struktur und Wertung
    sidecars = {
        norm(p.stem.replace("_points", "")): p
        for p in folder.glob("*_points.json")
    }
    if not args.quiet:
        print(f"Abgaben:  {len(abgaben)} Datei(en)")
    for sub in sorted(abgaben):
        stem = sub.name.split("-knowledge")[0]
        marks = fields_per_question(sub.read_text(encoding="utf-8"))
        # Struktur: je Frage gleich viele Felder wie die Angabe
        for q in sorted(set(exam_fields) | set(marks)):
            n_exam = len(exam_fields.get(q, []))
            n_sub = len(marks.get(q, []))
            if q not in marks:
                problems.append(f"{stem}: Frage {q} fehlt in der Abgabe")
            elif n_exam != n_sub:
                problems.append(
                    f"{stem}: Frage {q} — Angabe {n_exam} Felder, "
                    f"Abgabe {n_sub}")
        # Wertung: nachrechnen
        total = 0
        verifiable = True
        for q, pat in pattern.items():
            m = marks.get(q, [])
            if len(m) != len(pat):
                verifiable = False
                continue
            for kind, tok in m:
                if kind == "other":
                    warn.append(f"{stem}: Frage {q} — ungewöhnliche Markierung "
                                f"`[{tok}]` (0 Punkte)")
            total += recompute(m, pat, penalty=args.scoring == "penalty") or 0
        # Sidecar-Vergleich
        claimed = None
        sidecar = sidecars.get(norm(stem))
        if sidecar:
            claimed = json.load(open(sidecar, encoding="utf-8"))[0]["points"]
        if claimed is None:
            warn.append(f"{stem}: keine <name>_points.json gefunden")
        if verifiable and claimed is not None and claimed != total:
            problems.append(
                f"{stem}: Nachrechnung {total} vs. Sidecar {claimed}")
        if not args.quiet:
            state = "OK" if verifiable else "STRUKTURDIFF"
            got = f"{total}" if verifiable else "?"
            claim = f"{claimed}" if claimed is not None else "kein Sidecar"
            match = "OK" if (verifiable and claimed is not None
                             and claimed == total) else ""
            print(f"  {stem:<38} Punkte berechnet {got:>3} / "
                  f"Sidecar {claim:>3}  {state:<12} {match}")

    if warn and not args.quiet:
        print("\nHinweise:")
        for w in warn:
            print(f"  - {w}")
    if problems:
        print("\nDIFFERENZEN:")
        for p in problems:
            print(f"  - {p}")
        print(f"\nERGEBNIS: {len(problems)} Differenz(en) — Klärung durch "
              "erneute Prüfung der KI-Bewertung nötig; das Skript korrigiert "
              "nichts.")
        return 1
    if not args.quiet:
        print("\nERGEBNIS: alles konsistent — Struktur (Angabe = Lösung = "
              "Abgabe) und alle Punktesummen stimmen.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
