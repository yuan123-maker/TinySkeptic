import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "messy-excel" / "scripts"))
from generate import generate, KINDS
from verify import verify


class FixtureTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name) / "set"

    def test_reopen_every_kind(self):
        doc = generate(self.out, rows=55, rate=0.40, seed=123, locale="en")
        check = verify(self.out)
        self.assertEqual((check["cell_changes"], check["layout_cases"], check["fields"]), (22, 5, 440))
        for k in KINDS:
            self.assertEqual(doc["counts"][k], 2)
        self.assertEqual(doc["row_map"][-1]["messy_row"], 59)

    def test_half_record_rounds_up_without_float_drift(self):
        generate(self.out, rows=50, rate=0.29, layout="plain")
        self.assertEqual(verify(self.out)["cell_changes"], 15)

    def test_older_manifest_still_verifies(self):
        doc = generate(self.out, rows=20, rate=0.25)
        del doc["rounding"]
        (self.out / "answer-key.json").write_text(json.dumps(doc), encoding="utf-8")
        self.assertEqual(verify(self.out)["cell_changes"], 5)

    def test_case_meanings(self):
        doc = generate(self.out)
        by_kind = {c["kind"]: c for c in doc["cells"]}
        self.assertIn("\u200b", by_kind["zero_width"]["messy"]["value"])
        self.assertTrue(by_kind["nbsp"]["messy"]["value"].endswith("\u00a0"))
        self.assertEqual(by_kind["space_only"]["messy"]["value"], "   ")
        self.assertEqual(by_kind["scientific"]["messy"]["value"], by_kind["scientific"]["clean"]["value"])
        self.assertEqual(by_kind["mixed_date"]["messy"]["type"], "s")
        self.assertIsNone(by_kind["missing"]["messy"]["value"])
        self.assertIsInstance(by_kind["leading_zero_loss"]["messy"]["value"], int)

    def test_controls_and_single_record(self):
        generate(self.out, rows=1, layout="plain", rate=0)
        check = verify(self.out)
        self.assertEqual(check["cell_changes"] + check["layout_cases"], 0)

    def test_repeatable_placement_and_distinct_seeds(self):
        other = self.out.parent / "again"
        new = self.out.parent / "different"
        first = generate(self.out, seed=-51)
        self.assertEqual(first, generate(other, seed=-51))
        self.assertNotEqual(first["cells"], generate(new, seed=234)["cells"])

    def test_scoped_kinds_and_stable_ids(self):
        d = generate(self.out, rows=16, layout="plain", kinds=["duplicate_id", "leading_zero_loss"], rate=0.5)
        self.assertEqual(d["counts"], {"duplicate_id": 4, "leading_zero_loss": 4})
        self.assertEqual(verify(self.out)["fields"], 128)

    def test_no_accidental_overwrite(self):
        generate(self.out)
        with self.assertRaises(FileExistsError):
            generate(self.out, seed=2)
        self.assertTrue(verify(self.out)["verified"])

    def test_bad_requests_do_not_create_output(self):
        for kwargs in ({"rows": 0}, {"rows": 2}, {"rate": -1}, {"kinds": ["bad"]},
                       {"rate": 1, "kinds": ["duplicate_id"]}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                generate(self.out, **kwargs)
            self.assertFalse(self.out.exists())

    def test_detect_edited_fixture_outside_manifest(self):
        generate(self.out)
        path = self.out / "messy.xlsx"
        b = load_workbook(path)
        b.active["F3"] = -1
        b.save(path)
        b.close()
        with self.assertRaisesRegex(ValueError, "difference"):
            verify(self.out)

    def test_misplaced_key(self):
        d = generate(self.out)
        d["cells"][0]["clean_cell"] = "B900"
        (self.out / "answer-key.json").write_text(json.dumps(d), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "incorrect mutation"):
            verify(self.out)

    def test_exhaustive_rate_single_kinds(self):
        d = generate(self.out, rows=8, layout="plain", kinds=["space_only"], rate=1)
        self.assertEqual(len(d["cells"]), 8)
        self.assertTrue(verify(self.out)["verified"])
