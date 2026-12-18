#!/usr/bin/env python3
"""Punkte-Summenprobe für den Praxisabgabe-Modus (knowledge-assessment).

Usage: verify-practice-points.py [OPTIONS]

Läuft im Lauf-Ordner (CWD, privates -T-Repo). Das Skript bewertet nichts und
schreibt nichts (read-only) — es prüft deterministisch die Kette:

  Sidecar (*_points.json) == GRADINGS.md-Summe == *_{email}.json-Satz
  == EMAIL.json-Objekt == noten.tsv-Wert

Geprüfte Stellen:

1. Sidecars `*_points.json`: JSON-Array mit genau einem Objekt, `kind ==
   "homework"`, `assignments` nicht leer, je Eintrag `from`/`to` (ISO), `max`
   und `points` numerisch, `0 <= points <= max`; alle Sidecars tragen denselben
   `max`; mit `--max N` muss `max == N` sein.
2. `GRADINGS.md`: Markdown-Tabelle mit Spalte `Gesamt`; die Punktespalten vor
   `Gesamt` müssen je Zeile die Spalte `Gesamt` ergeben; `Gesamt` ==
   Sidecar-`points` (Abgleich über normalisierte Namen); jeder Sidecar-Schüler
   steht in der Tabelle, Zeilen ohne Sidecar nur mit 0/leer.
3. `*_email.json`: Satz `insgesamt <points> von <max> Punkten` (Du/Sie,
   deutsche Komma-Notation) == Sidecar; E-Mail ohne Sidecar und Sidecar ohne
   E-Mail sind Fehler.
4. `EMAIL.json`: existiert, Objektmenge == Menge aller Objekte aus den
   `*_email.json`-Dateien (mailto/subject/body), keine leere/`null`-`mailto`.
5. `noten.tsv`: Zeile 2 == `max`; je Sidecar-Schüler Zeile mit kaufmännisch
   gerundetem Punktwert (`ROUND_HALF_UP`), Roster-Zeilen ohne Sidecar == 0,
   Sidecar-Schüler fehlt → Fehler.

Zahlen-Notation (verbindlich): Sidecar-JSON-Zahl mit Punkt (`26.5`),
`GRADINGS.md` und E-Mail deutsches Komma (`26,5`), `noten.tsv` gerundeter
Integer (`27`). Das Gate parst die Komma-Notation mit `Decimal` und vergleicht
exakt ohne Rundung (außer dem `noten.tsv`-Integer).

Options:
  --max N    Maximalpunkte aus der Lösungsdatei pinnen
  --quiet    nur die Zusammenfassung (plus Differenzen bei Fehlern)
  -h, --help diese Hilfe anzeigen

Exitcode 0 = konsistent, 1 = Abweichung (deutsche Meldung).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

SENTENCE_RE = re.compile(
    r"insgesamt\s+([0-9]+(?:,[0-9]+)?)\s+von\s+([0-9]+(?:,[0-9]+)?)\s+Punkten"
)
DE_NUMBER_RE = re.compile(r"^[0-9]+(?:,[0-9]+)?$")
INTEGER_RE = re.compile(r"^[0-9]+$")
SEPARATOR_CELL_RE = re.compile(r"^:?-{2,}:?$")


def norm(name: str) -> str:
    """Namensschlüssel wie emit-grade-tsv.py (NFC, '_'→Leerzeichen, casefold)."""
    text = unicodedata.normalize("NFC", name).replace("_", " ")
    text = " ".join(text.replace("\t", " ").split())
    return text.casefold()


def parse_json_number(value: object, where: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{where}: Wert ist keine JSON-Zahl ({value!r})")
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"{where}: ungültige Zahl ({value!r})") from exc
    if not number.is_finite():
        raise ValueError(f"{where}: Zahl ist nicht endlich ({value!r})")
    return number


def parse_de_number(raw: str, where: str) -> Decimal | None:
    """Parse german comma notation; empty cell → None, point notation → error."""
    text = raw.strip()
    if text.startswith("**") and text.endswith("**") and len(text) >= 4:
        text = text[2:-2].strip()
    if text == "":
        return None
    if not DE_NUMBER_RE.match(text):
        raise ValueError(
            f"{where}: '{raw.strip()}' ist keine deutsche Punktzahl "
            "(Komma-Notation, keine Punkt-/Tausenderschreibweise)"
        )
    return Decimal(text.replace(",", "."))


def parse_iso_date(value: object, where: str) -> date:
    if not isinstance(value, str):
        raise ValueError(f"{where}: kein ISO-Datum ({value!r})")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{where}: kein ISO-Datum (JJJJ-MM-TT): {value!r}") from exc


def round_half_up(value: Decimal) -> int:
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def load_sidecars(folder: Path, problems: list[str]):
    paths = sorted(folder.glob("*_points.json"))
    if not paths:
        problems.append(
            "Keine *_points.json im aktuellen Verzeichnis gefunden — "
            "die Punkte-Sidecars fehlen."
        )

    sidecars: dict[str, dict] = {}
    all_maxima: set[Decimal] = set()

    for path in paths:
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except json.JSONDecodeError as exc:
            problems.append(f"{path.name}: kein gültiges JSON ({exc})")
            continue
        except OSError as exc:
            problems.append(f"{path.name}: nicht lesbar ({exc})")
            continue

        if not isinstance(data, list) or len(data) != 1:
            problems.append(
                f"{path.name}: erwartet wird ein JSON-Array mit genau einem Objekt"
            )
            continue
        entry = data[0]
        if not isinstance(entry, dict):
            problems.append(f"{path.name}: erwartet wird ein JSON-Objekt im Array")
            continue

        name = entry.get("name")
        if not isinstance(name, str) or not name.strip():
            problems.append(f"{path.name}: Feld 'name' fehlt oder ist leer")
            continue
        key = norm(name)
        if key in sidecars:
            problems.append(
                f"{path.name}: doppelter Sidecar für '{name}' "
                f"(auch {sidecars[key]['path'].name})"
            )
            continue

        if entry.get("kind") != "homework":
            problems.append(
                f"{path.name}: Feld 'kind' muss 'homework' sein "
                f"(ist {entry.get('kind')!r})"
            )
            continue

        assignments = entry.get("assignments")
        if not isinstance(assignments, list) or not assignments:
            problems.append(
                f"{path.name}: Feld 'assignments' fehlt, ist leer oder keine Liste"
            )
            continue

        total = Decimal("0")
        entry_maxima: set[Decimal] = set()
        valid = True
        for i, assignment in enumerate(assignments, start=1):
            where = f"{path.name}: assignments[{i}]"
            if not isinstance(assignment, dict):
                problems.append(f"{where}: kein Objekt")
                valid = False
                continue
            for field in ("from", "to", "max", "points"):
                if field not in assignment:
                    problems.append(f"{where}: Feld '{field}' fehlt")
                    valid = False
            if not valid:
                continue
            try:
                start = parse_iso_date(assignment["from"], f"{where}.from")
                end = parse_iso_date(assignment["to"], f"{where}.to")
                if end < start:
                    raise ValueError(
                        f"{where}: 'to' liegt vor 'from' "
                        f"({start.isoformat()} > {end.isoformat()})"
                    )
                maximum = parse_json_number(assignment["max"], f"{where}.max")
                points = parse_json_number(assignment["points"], f"{where}.points")
            except ValueError as exc:
                problems.append(str(exc))
                valid = False
                continue
            if maximum < 0 or points < 0:
                problems.append(f"{where}: negative Punkte ({points} / {maximum})")
                valid = False
            elif points > maximum:
                problems.append(
                    f"{where}: points {points} größer als max {maximum}"
                )
                valid = False
            if "title" in assignment:
                title = assignment["title"]
                if not isinstance(title, str) or not title.strip():
                    problems.append(f"{where}: Feld 'title' ist leer oder kein Text")
                    valid = False
            if valid:
                total += points
                entry_maxima.add(maximum)

        if not valid:
            continue

        if "points" in entry:
            try:
                top_points = parse_json_number(entry["points"], f"{path.name}")
            except ValueError as exc:
                problems.append(str(exc))
                continue
            if top_points != total:
                problems.append(
                    f"{path.name}: Summe assignments[].points ({total}) "
                    f"!= Gesamt-points ({top_points})"
                )

        all_maxima.update(entry_maxima)
        sidecars[key] = {
            "path": path,
            "name": name,
            "points": total,
            "max": next(iter(entry_maxima)) if len(entry_maxima) == 1 else None,
            "assignments": assignments,
        }

    if len(all_maxima) > 1:
        rendered = ", ".join(sorted(str(m) for m in all_maxima))
        problems.append(f"Gemischte max-Werte über die Sidecars: {rendered}")
    global_max = next(iter(all_maxima)) if len(all_maxima) == 1 else None
    return sidecars, global_max


def split_table_row(line: str) -> list[str]:
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|"):
        text = text[:-1]
    return [cell.strip() for cell in text.split("|")]


def is_separator_row(cells: list[str]) -> bool:
    return bool(cells) and all(SEPARATOR_CELL_RE.match(c.replace(" ", "")) for c in cells)


def find_gradings_table(text: str):
    lines = text.splitlines()
    for i in range(len(lines) - 1):
        if "|" not in lines[i] or "|" not in lines[i + 1]:
            continue
        header = split_table_row(lines[i])
        separator = split_table_row(lines[i + 1])
        if not is_separator_row(separator):
            continue
        has_gesamt = any(
            cell.replace("*", "").strip().casefold().startswith("gesamt")
            for cell in header
        )
        if has_gesamt:
            return lines, i, header
    return None


def check_gradings(
    folder: Path, sidecars: dict[str, dict], problems: list[str]
) -> int:
    path = folder / "GRADINGS.md"
    if not path.exists():
        problems.append("GRADINGS.md fehlt im Lauf-Ordner")
        return 0
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        problems.append(f"GRADINGS.md: nicht lesbar ({exc})")
        return 0

    found = find_gradings_table(text)
    if found is None:
        problems.append(
            "GRADINGS.md: keine Markdown-Tabelle mit Kopfspalte 'Gesamt' gefunden"
        )
        return 0
    lines, header_idx, header = found

    gesamt_idx = next(
        i
        for i, cell in enumerate(header)
        if cell.replace("*", "").strip().casefold().startswith("gesamt")
    )
    name_idx = 0
    for i, cell in enumerate(header):
        if cell.replace("*", "").strip().casefold() == "name":
            name_idx = i
            break
    if gesamt_idx == 0:
        problems.append("GRADINGS.md: Spalte 'Gesamt' hat keine Punktespalten davor")
        return 0
    point_cols = [i for i in range(gesamt_idx) if i != name_idx]

    rows: list[list[str]] = []
    for raw in lines[header_idx + 2 :]:
        if "|" not in raw or raw.strip() == "":
            break
        cells = split_table_row(raw)
        if is_separator_row(cells):
            continue
        rows.append(cells)

    seen: set[str] = set()
    for row_index, cells in enumerate(rows, start=1):
        where = f"GRADINGS.md Zeile {row_index}"
        if len(cells) <= max(gesamt_idx, name_idx):
            problems.append(f"{where}: zu wenige Tabellenzellen")
            continue
        name = cells[name_idx].strip()
        if not name:
            problems.append(f"{where}: Schüler:innen-Name fehlt")
            continue
        where = f"GRADINGS.md ({name})"
        key = norm(name)
        if key in seen:
            problems.append(f"{where}: doppelter Tabelleneintrag")
            continue
        seen.add(key)
        sidecar = sidecars.get(key)

        try:
            total = parse_de_number(cells[gesamt_idx], f"{where} Gesamt")
        except ValueError as exc:
            problems.append(str(exc))
            continue
        if total is None:
            total = Decimal("0")

        parts: list[Decimal] = []
        cells_ok = True
        for col in point_cols:
            try:
                value = parse_de_number(cells[col], f"{where} Spalte {col + 1}")
            except ValueError as exc:
                problems.append(str(exc))
                cells_ok = False
                continue
            parts.append(value if value is not None else Decimal("0"))
        if not cells_ok:
            continue

        if sidecar is None:
            if total != 0 or any(p != 0 for p in parts):
                problems.append(
                    f"{where}: Eintrag ohne Sidecar hat Punkte ungleich 0 "
                    f"(Gesamt {total})"
                )
            continue

        column_sum = sum(parts, Decimal("0"))
        if column_sum != total:
            problems.append(
                f"{where}: Spaltensumme {column_sum} != Gesamt {total}"
            )
        if total != sidecar["points"]:
            problems.append(
                f"{where}: Gesamt {total} != Sidecar-points {sidecar['points']}"
            )

    for key, sidecar in sidecars.items():
        if key not in seen:
            problems.append(
                f"{sidecar['path'].name}: Schüler '{sidecar['name']}' fehlt in "
                "GRADINGS.md"
            )
    return len(rows)


def load_emails(folder: Path, problems: list[str]):
    paths = sorted(
        p for p in folder.glob("*_email.json") if p.name != "EMAIL.json"
    )
    emails: dict[str, dict] = {}
    for path in paths:
        stem = path.stem
        if stem.endswith("_email"):
            stem = stem[: -len("_email")]
        key = norm(stem)
        if key in emails:
            problems.append(
                f"{path.name}: doppelte E-Mail-Datei für '{key}' "
                f"(auch {emails[key]['path'].name})"
            )
            continue
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except json.JSONDecodeError as exc:
            problems.append(f"{path.name}: kein gültiges JSON ({exc})")
            continue
        except OSError as exc:
            problems.append(f"{path.name}: nicht lesbar ({exc})")
            continue
        if not isinstance(data, list) or not data:
            problems.append(f"{path.name}: erwartet wird ein nicht-leeres JSON-Array")
            continue
        objects = []
        ok = True
        for index, entry in enumerate(data, start=1):
            where = f"{path.name}[{index}]"
            if not isinstance(entry, dict):
                problems.append(f"{where}: erwartet wird ein JSON-Objekt")
                ok = False
                continue
            mailto = entry.get("mailto")
            if not isinstance(mailto, str) or not mailto.strip():
                problems.append(f"{where}: 'mailto' fehlt oder ist leer/null")
            if not isinstance(entry.get("body"), str):
                problems.append(f"{where}: Feld 'body' fehlt oder ist kein Text")
            objects.append(entry)
        if ok and objects:
            emails[key] = {"path": path, "objects": objects}
    return emails


def check_emails(
    sidecars: dict[str, dict], emails: dict[str, dict], problems: list[str]
):
    for key, email in emails.items():
        sidecar = sidecars.get(key)
        if sidecar is None:
            problems.append(
                f"{email['path'].name}: E-Mail ohne zugehörigen Sidecar"
            )
            continue
        for obj in email["objects"]:
            body = obj.get("body") if isinstance(obj.get("body"), str) else ""
            matches = SENTENCE_RE.findall(body)
            if not matches:
                problems.append(
                    f"{email['path'].name}: Pflichtsatz 'insgesamt <points> von "
                    "<max> Punkten' fehlt oder nutzt Punkt-Notation"
                )
            for got_points, got_max in matches:
                points = Decimal(got_points.replace(",", "."))
                maximum = Decimal(got_max.replace(",", "."))
                if points != sidecar["points"]:
                    problems.append(
                        f"{email['path'].name}: E-Mail nennt {points} Punkte, "
                        f"Sidecar hat {sidecar['points']}"
                    )
                if sidecar["max"] is not None and maximum != sidecar["max"]:
                    problems.append(
                        f"{email['path'].name}: E-Mail nennt max {maximum}, "
                        f"Sidecar-max ist {sidecar['max']}"
                    )
    for key, sidecar in sidecars.items():
        if key not in emails:
            problems.append(
                f"{sidecar['path'].name}: Sidecar ohne *_email.json "
                f"({sidecar['name']})"
            )


def check_email_json(
    folder: Path,
    emails: dict[str, dict],
    problems: list[str],
):
    path = folder / "EMAIL.json"
    if not path.exists():
        problems.append("EMAIL.json fehlt im Lauf-Ordner")
        return
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except json.JSONDecodeError as exc:
        problems.append(f"EMAIL.json: kein gültiges JSON ({exc})")
        return
    except OSError as exc:
        problems.append(f"EMAIL.json: nicht lesbar ({exc})")
        return
    if not isinstance(data, list):
        problems.append("EMAIL.json: erwartet wird ein JSON-Array")
        return
    for index, obj in enumerate(data, start=1):
        if not isinstance(obj, dict):
            problems.append(f"EMAIL.json[{index}]: kein JSON-Objekt")
            continue
        mailto = obj.get("mailto")
        if not isinstance(mailto, str) or not mailto.strip():
            problems.append(f"EMAIL.json[{index}]: 'mailto' fehlt oder ist leer/null")

    def canonical(obj: dict) -> str:
        return json.dumps(
            {
                "mailto": obj.get("mailto"),
                "subject": obj.get("subject"),
                "body": obj.get("body"),
            },
            ensure_ascii=False,
            sort_keys=True,
        )

    expected: Counter = Counter()
    for email in emails.values():
        for obj in email["objects"]:
            expected[canonical(obj)] += 1
    actual: Counter = Counter(
        canonical(obj) for obj in data if isinstance(obj, dict)
    )
    if expected != actual:
        problems.append(
            "EMAIL.json: Objektmenge weicht von den *_email.json-Dateien ab "
            "(fehlende, zusätzliche oder geänderte E-Mail — "
            "aggregate-emails.py erneut laufen lassen)"
        )


def check_noten(
    folder: Path,
    sidecars: dict[str, dict],
    global_max: Decimal | None,
    expected_max: Decimal | None,
    problems: list[str],
) -> int:
    path = folder / "noten.tsv"
    if not path.exists():
        problems.append("noten.tsv fehlt im Lauf-Ordner")
        return 0
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        problems.append(f"noten.tsv: nicht lesbar ({exc})")
        return 0
    if len(lines) < 3:
        problems.append("noten.tsv: zu wenige Zeilen (Kopf + Max erwartet)")
        return 0

    max_cells = lines[1].split("\t")
    max_values = [c.strip() for c in max_cells[2:] if c.strip()]
    if len(max_values) != 1:
        problems.append(
            "noten.tsv Zeile 2: genau eine Maximalpunkte-Zelle erwartet, "
            f"gefunden {len(max_values)} ({max_values!r})"
        )
    else:
        raw_max = max_values[0]
        if not INTEGER_RE.match(raw_max):
            problems.append(
                f"noten.tsv Zeile 2: '{raw_max}' ist keine ganze Zahl"
            )
        else:
            row_max = Decimal(raw_max)
            reference = global_max if global_max is not None else expected_max
            if reference is not None and row_max != reference:
                problems.append(
                    f"noten.tsv Zeile 2: max {row_max} != Sidecar-max {reference}"
                )

    seen: set[str] = set()
    row_count = 0
    for line_index, line in enumerate(lines[3:], start=4):
        if line.strip() == "" or all(c.strip() == "" for c in line.split("\t")):
            continue
        cells = line.split("\t")
        name = cells[0].strip()
        if not name:
            problems.append(f"noten.tsv Zeile {line_index}: Name fehlt")
            continue
        if len(cells) >= 3:
            raw_value = cells[2].strip()
        elif len(cells) == 2:
            raw_value = cells[1].strip()
        else:
            problems.append(f"noten.tsv Zeile {line_index}: Spalten fehlen")
            continue
        if not INTEGER_RE.match(raw_value):
            problems.append(
                f"noten.tsv Zeile {line_index} ({name}): '{raw_value}' ist "
                "keine ganze Zahl"
            )
            continue
        row_count += 1
        key = norm(name)
        if key in seen:
            problems.append(f"noten.tsv Zeile {line_index}: doppelter Eintrag '{name}'")
            continue
        seen.add(key)
        value = Decimal(raw_value)
        sidecar = sidecars.get(key)
        if sidecar is None:
            if value != 0:
                problems.append(
                    f"noten.tsv Zeile {line_index} ({name}): Eintrag ohne "
                    f"Sidecar hat {value} statt 0"
                )
            continue
        expected = Decimal(round_half_up(sidecar["points"]))
        if value != expected:
            problems.append(
                f"noten.tsv Zeile {line_index} ({name}): {value} != "
                f"gerundeter Sidecar-Wert {expected}"
            )

    for key, sidecar in sidecars.items():
        if key not in seen:
            problems.append(
                f"{sidecar['path'].name}: Schüler '{sidecar['name']}' fehlt in "
                "noten.tsv"
            )
    return row_count


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max", dest="max_value", metavar="N")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    expected_max: Decimal | None = None
    if args.max_value is not None:
        try:
            expected_max = Decimal(args.max_value)
        except InvalidOperation:
            print(
                f"FEHLER: --max '{args.max_value}' ist keine Zahl.",
                file=sys.stderr,
            )
            return 1
        if not expected_max.is_finite():
            print(
                f"FEHLER: --max '{args.max_value}' ist keine endliche Zahl.",
                file=sys.stderr,
            )
            return 1

    folder = Path.cwd()
    problems: list[str] = []

    sidecars, global_max = load_sidecars(folder, problems)
    if (
        expected_max is not None
        and global_max is not None
        and global_max != expected_max
    ):
        problems.append(
            f"Sidecar-max {global_max} != --max {expected_max} aus der Lösungsdatei"
        )

    if not args.quiet:
        print("Praxisabgabe-Punkte-Summenprobe (read-only)")

    gradings_rows = check_gradings(folder, sidecars, problems)
    emails = load_emails(folder, problems)
    check_emails(sidecars, emails, problems)
    check_email_json(folder, emails, problems)
    noten_rows = check_noten(folder, sidecars, global_max, expected_max, problems)

    status = "OK" if not problems else f"{len(problems)} Differenz(en)"
    print(
        f"{len(sidecars)} points.json, {gradings_rows} GRADINGS.md-Zeilen, "
        f"{len(emails)} E-Mail-Dateien, {noten_rows} noten.tsv-Zeilen — {status}"
    )
    if problems:
        print("\nDIFFERENZEN:")
        for problem in problems:
            print(f"  - {problem}")
        print(
            "\nERGEBNIS: Abweichungen gefunden — Rohdaten prüfen, Artefakte "
            "korrigieren, aggregate-emails.py und emit-grade-tsv.py --write "
            "erneut laufen lassen, dann das Gate erneut. Das Skript korrigiert "
            "nichts."
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
