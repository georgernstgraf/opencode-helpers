"""Tests für skills/grading-shared/verify-practice-points.py (Punkte-Summenprobe).

Hermetisch: baut einen synthetischen Praxisabgabe-Lauf-Ordner in einem
Temporärverzeichnis und ruft das Gate als Subprozess auf. Kein Netz, keine
echten Schülerdaten — nur erfundene Namen und Beispielpunkte.
"""

import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "grading-shared" / "verify-practice-points.py"

MAX_POINTS = 40
TEST_DATE = "2026-12-09"
TITLE = "Praxistest 2026-12-09"

DEFAULT_PEOPLE = [("Albers Bea", 10), ("Berger Carl", 30)]
DEFAULT_ROSTER = ["Albers Bea", "Berger Carl", "Cordes Dora"]


def fmt_de(value):
    number = Decimal(str(value))
    text = format(number, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text.replace(".", ",")


def round_half_up(value):
    return int(Decimal(str(value)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def slug(name):
    return name.lower().replace(" ", "_")


class Fixture:
    def __init__(self, directory):
        self.dir = directory

    def write(self, name, text):
        (self.dir / name).write_text(text, encoding="utf-8")

    def read(self, name):
        return (self.dir / name).read_text(encoding="utf-8")

    def edit(self, name, old, new):
        text = self.read(name)
        self.assert_changed = old in text
        if old not in text:
            raise AssertionError(f"{name}: '{old}' nicht gefunden")
        self.write(name, text.replace(old, new, 1))

    def sidecar(self, name, points, max_points=MAX_POINTS, kind="homework"):
        entry = {
            "name": name,
            "kind": kind,
            "klasse": "3XY",
            "assignments": [
                {
                    "from": TEST_DATE,
                    "to": TEST_DATE,
                    "title": TITLE,
                    "max": max_points,
                    "points": points,
                }
            ],
        }
        return json.dumps([entry], ensure_ascii=False, indent=2)

    def email_obj(self, name, points, max_points=MAX_POINTS, sentence=None):
        if sentence is None:
            sentence = (
                f"Du hast insgesamt {fmt_de(points)} von "
                f"{fmt_de(max_points)} Punkten erreicht."
            )
        return {
            "mailto": f"{slug(name).replace('_', '.')}@example.com",
            "subject": f"Ergebnis des Praxistests am {TEST_DATE}",
            "body": (
                "Liebe Person,\n\n"
                f"{sentence}\n\n"
                "Lieben Gruß,\n\n   Georg Graf"
            ),
        }

    def aggregate_emails(self):
        entries = []
        for path in sorted(self.dir.glob("*_email.json")):
            if path.name == "EMAIL.json":
                continue
            entries.extend(json.loads(path.read_text(encoding="utf-8")))
        self.write("EMAIL.json", json.dumps(entries, ensure_ascii=False, indent=2))

    def build(
        self,
        people=None,
        roster=None,
        max_points=MAX_POINTS,
        kind="homework",
        include_non_submitter_row=False,
    ):
        people = list(people if people is not None else DEFAULT_PEOPLE)
        roster = list(roster if roster is not None else DEFAULT_ROSTER)

        for name, points in people:
            self.write(
                f"{slug(name)}_points.json",
                self.sidecar(name, points, max_points=max_points, kind=kind),
            )
            obj = self.email_obj(name, points, max_points=max_points)
            self.write(
                f"{slug(name)}_email.json",
                json.dumps([obj], ensure_ascii=False, indent=2),
            )
        self.aggregate_emails()

        rows = []
        for name, points in people:
            rows.append(
                f"| {name} | {fmt_de(points)} | 0 | **{fmt_de(points)}** |"
            )
        if include_non_submitter_row:
            submitted = {name for name, _ in people}
            for name in roster:
                if name not in submitted:
                    rows.append(f"| {name} | 0 | 0 | **0** |")
        gradings = (
            "# Praxistest 3XY — 2026-12-09\n\n"
            "**Gesamtpunkte:** 40\n\n"
            "| Name | A1 (/20) | A2 (/20) | Gesamt (/40) |\n"
            "|------|---------:|---------:|-------------:|\n"
            + "\n".join(rows)
            + "\n"
        )
        self.write("GRADINGS.md", gradings)

        points_by_name = {name: points for name, points in people}
        lines = [
            f"\t\t{TITLE}",
            f"\t\t{max_points}",
            "\t\t",
        ]
        for name in roster:
            value = points_by_name.get(name, 0)
            lines.append(f"{name}\t\t{round_half_up(value)}")
        self.write("noten.tsv", "\n".join(lines) + "\n")


class VerifyPracticePointsTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.fx = Fixture(self.dir)

    def tearDown(self):
        self._tmp.cleanup()

    def lauf(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=self.dir,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_gruener_lauf_mit_nicht_abgegebenem_roster_schueler(self):
        self.fx.build()

        ergebnis = self.lauf("--max", "40")

        self.assertEqual(ergebnis.returncode, 0, ergebnis.stdout + ergebnis.stderr)
        self.assertIn(
            "2 points.json, 2 GRADINGS.md-Zeilen, 2 E-Mail-Dateien, "
            "3 noten.tsv-Zeilen — OK",
            ergebnis.stdout,
        )
        self.assertIn("Cordes Dora\t\t0", self.fx.read("noten.tsv"))

    def test_gruener_lauf_nicht_abgeber_zeile_mit_null_in_gradings(self):
        self.fx.build(include_non_submitter_row=True)

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 0, ergebnis.stdout)
        self.assertIn("OK", ergebnis.stdout)

    def test_gruener_lauf_mit_dezimalpunkten(self):
        self.fx.build(people=[("Albers Bea", 26.5), ("Berger Carl", 30)])

        ergebnis = self.lauf("--max", "40")

        self.assertEqual(ergebnis.returncode, 0, ergebnis.stdout)
        self.assertIn("26,5", self.fx.read("GRADINGS.md"))
        self.assertIn("26,5 von 40 Punkten", self.fx.read("albers_bea_email.json"))
        self.assertIn("Albers Bea\t\t27", self.fx.read("noten.tsv"))

    def test_abweichung_in_gradings_gesamt(self):
        self.fx.build()
        self.fx.edit("GRADINGS.md", "| **10** |", "| **11** |")

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("GRADINGS.md", ergebnis.stdout)

    def test_abweichung_in_spaltensumme(self):
        self.fx.build()
        self.fx.edit(
            "GRADINGS.md",
            "| Albers Bea | 10 | 0 | **10** |",
            "| Albers Bea | 9 | 0 | **10** |",
        )

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("Spaltensumme", ergebnis.stdout)

    def test_gradings_26_5_gegen_sidecar_27_schlaegt_fehl(self):
        self.fx.build(people=[("Albers Bea", 27), ("Berger Carl", 30)])
        self.fx.edit(
            "GRADINGS.md",
            "| Albers Bea | 27 | 0 | **27** |",
            "| Albers Bea | 26,5 | 0 | **26,5** |",
        )

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("Sidecar-points", ergebnis.stdout)

    def test_gradings_mit_punkt_statt_komma_schlaegt_fehl(self):
        self.fx.build(people=[("Albers Bea", 26.5), ("Berger Carl", 30)])
        self.fx.edit(
            "GRADINGS.md",
            "| Albers Bea | 26,5 | 0 | **26,5** |",
            "| Albers Bea | 26.5 | 0 | **26.5** |",
        )

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("deutsche Punktzahl", ergebnis.stdout)

    def test_email_body_abweichend(self):
        self.fx.build()
        obj = self.fx.email_obj("Albers Bea", 11)
        self.fx.write(
            "albers_bea_email.json", json.dumps([obj], ensure_ascii=False)
        )
        self.fx.aggregate_emails()

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("E-Mail nennt 11 Punkte", ergebnis.stdout)

    def test_email_body_26_5_gegen_sidecar_26_schlaegt_fehl(self):
        self.fx.build(people=[("Albers Bea", 26), ("Berger Carl", 30)])
        obj = self.fx.email_obj(
            "Albers Bea", 26.5,
            sentence="Du hast insgesamt 26,5 von 40 Punkten erreicht.",
        )
        self.fx.write(
            "albers_bea_email.json", json.dumps([obj], ensure_ascii=False)
        )
        self.fx.aggregate_emails()

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("E-Mail nennt 26.5 Punkte", ergebnis.stdout)

    def test_email_body_mit_punkt_notation_schlaegt_fehl(self):
        self.fx.build(people=[("Albers Bea", 26.5), ("Berger Carl", 30)])
        obj = self.fx.email_obj(
            "Albers Bea", 26.5,
            sentence="Du hast insgesamt 26.5 von 40 Punkten erreicht.",
        )
        self.fx.write(
            "albers_bea_email.json", json.dumps([obj], ensure_ascii=False)
        )
        self.fx.aggregate_emails()

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("Pflichtsatz", ergebnis.stdout)

    def test_noten_tsv_wert_abweichend(self):
        self.fx.build()
        self.fx.edit("noten.tsv", "Albers Bea\t\t10", "Albers Bea\t\t11")

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("noten.tsv Zeile", ergebnis.stdout)

    def test_sidecar_schueler_fehlt_in_noten_tsv(self):
        self.fx.build()
        lines = self.fx.read("noten.tsv").splitlines()
        lines = [line for line in lines if not line.startswith("Albers Bea\t")]
        self.fx.write("noten.tsv", "\n".join(lines) + "\n")

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("fehlt in noten.tsv", ergebnis.stdout)

    def test_email_ohne_sidecar(self):
        self.fx.build()
        extra = self.fx.email_obj("Dorn Emil", 5)
        self.fx.write(
            "dorn_emil_email.json", json.dumps([extra], ensure_ascii=False)
        )
        self.fx.aggregate_emails()

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("E-Mail ohne zugehörigen Sidecar", ergebnis.stdout)

    def test_sidecar_ohne_email(self):
        self.fx.build()
        (self.dir / "albers_bea_email.json").unlink()
        self.fx.aggregate_emails()

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("Sidecar ohne *_email.json", ergebnis.stdout)

    def test_email_json_fehlt(self):
        self.fx.build()
        (self.dir / "EMAIL.json").unlink()

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("EMAIL.json fehlt", ergebnis.stdout)

    def test_email_json_objektzahl_falsch(self):
        self.fx.build()
        data = json.loads(self.fx.read("EMAIL.json"))
        self.fx.write("EMAIL.json", json.dumps(data[:-1], ensure_ascii=False))

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("Objektmenge", ergebnis.stdout)

    def test_email_json_mailto_leer(self):
        self.fx.build()
        obj = self.fx.email_obj("Albers Bea", 10)
        obj["mailto"] = ""
        self.fx.write(
            "albers_bea_email.json", json.dumps([obj], ensure_ascii=False)
        )
        self.fx.aggregate_emails()

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("mailto", ergebnis.stdout)

    def test_email_geaendert_aber_email_json_nicht_neu_aggregiert(self):
        self.fx.build()
        self.fx.edit(
            "albers_bea_email.json", "Lieben Gruß", "Lieben  Gruß"
        )

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("Objektmenge", ergebnis.stdout)

    def test_gemischte_max_werte(self):
        self.fx.build()
        sidecar = json.loads(self.fx.read("albers_bea_points.json"))
        sidecar[0]["assignments"][0]["max"] = 50
        self.fx.write(
            "albers_bea_points.json", json.dumps(sidecar, ensure_ascii=False)
        )

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("Gemischte max-Werte", ergebnis.stdout)

    def test_falsches_kind(self):
        self.fx.build(kind="knowledge")

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("'homework'", ergebnis.stdout)

    def test_max_mismatch(self):
        self.fx.build()

        ergebnis = self.lauf("--max", "50")

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("--max", ergebnis.stdout)

    def test_quiet_nur_zusammenfassung(self):
        self.fx.build()

        ergebnis = self.lauf("--quiet")

        self.assertEqual(ergebnis.returncode, 0, ergebnis.stdout)
        self.assertIn("— OK", ergebnis.stdout)
        self.assertNotIn("Praxisabgabe-Punkte-Summenprobe", ergebnis.stdout)

    def test_noten_tsv_zeile_2_max_abweichend(self):
        self.fx.build()
        self.fx.edit("noten.tsv", "\t\t40\n", "\t\t39\n")

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("noten.tsv Zeile 2", ergebnis.stdout)

    def test_gradings_zeile_ohne_sidecar_mit_punkten_schlaegt_fehl(self):
        self.fx.build()
        self.fx.edit(
            "GRADINGS.md",
            "| Berger Carl | 30 | 0 | **30** |",
            "| Berger Carl | 30 | 0 | **30** |\n| Dorn Emil | 5 | 0 | **5** |",
        )

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("ohne Sidecar", ergebnis.stdout)

    def test_malformed_sidecar_json(self):
        self.fx.build()
        self.fx.write("albers_bea_points.json", "{kein json")

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("kein gültiges JSON", ergebnis.stdout)

    def test_keine_sidecars(self):
        self.fx.build()
        for path in self.dir.glob("*_points.json"):
            path.unlink()

        ergebnis = self.lauf()

        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("Keine *_points.json", ergebnis.stdout)

    def test_read_only_keine_datei_geschrieben_oder_veraendert(self):
        self.fx.build()

        def snapshot():
            return {
                path.name: (path.read_bytes(), path.stat().st_mtime_ns)
                for path in sorted(self.dir.iterdir())
                if path.is_file()
            }

        before = snapshot()
        ergebnis = self.lauf("--max", "40")
        after = snapshot()

        self.assertEqual(ergebnis.returncode, 0, ergebnis.stdout)
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
