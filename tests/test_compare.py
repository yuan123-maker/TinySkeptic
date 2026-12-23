import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from openpyxl import load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Font

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "just-this" / "scripts"))
sys.path.insert(0, str(ROOT / "tools"))
from compare import compare, load_policy
from demo import build_demo


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.out = Path(work.name)
        build_demo(self.out)
        self.before = self.out / "before.xlsx"
        self.after = self.out / "correct.xlsx"
        self.drift = self.out / "drift.xlsx"
        self.policy = load_policy(ROOT / "examples" / "font-only.json")

    def edit(self, edit):
        b = load_workbook(self.before)
        edit(b)
        b.save(self.after)
        b.close()

    def test_noop_and_no_writes(self):
        raw = self.before.read_bytes()
        self.assertEqual(compare(self.before, self.before)["status"], "match")
        self.assertEqual(raw, self.before.read_bytes())

    def test_requested_change_with_blank_round_trip(self):
        result = compare(self.before, self.after, self.policy)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["counts"], {"allowed": 8})

    def test_missing_formula_sheet_and_one_unmet_cell(self):
        result = compare(self.before, self.drift, self.policy)
        self.assertEqual(result["status"], "fail")
        self.assertEqual(result["counts"], {"allowed": 7, "unexpected": 2, "unmet": 1})
        self.assertEqual(result["by_field"]["unexpected"], {"sheet.exists": 1, "formula": 1})
        self.assertEqual(result["samples"]["unmet"][0]["at"], "H1")

    def test_no_policy_is_neutral(self):
        result = compare(self.before, self.after)
        self.assertEqual(result["status"], "different")
        self.assertEqual(result["counts"], {"changed": 8})

    def test_value_rule_does_not_hide_formula_loss(self):
        self.edit(lambda w: w.active.__setitem__("E2", 24))
        result = compare(self.before, self.after, {"allow": [
            {"sheet": "*", "range": "*", "fields": ["value", "type"]}]})
        self.assertEqual(result["by_field"]["unexpected"], {"formula": 1})

    def test_styles_remain_scoped(self):
        self.edit(lambda w: setattr(w.active["A1"], "font", Font(name="Arial", bold=True)))
        result = compare(self.before, self.after, self.policy)
        self.assertIn("font.bold", result["by_field"]["unexpected"])
        self.assertEqual(result["counts"]["unmet"], 7)

    def test_type_and_hidden_rows(self):
        def edit(w):
            w.active["A2"] = 1
            w.active.row_dimensions[2].hidden = True
            w.active.column_dimensions["D"].hidden = True
            w["Lookup"].sheet_state = "visible"
        self.edit(edit)
        result = compare(self.before, self.after, {"allow": []})
        self.assertEqual(result["by_field"]["unexpected"], {
            "type": 1, "value": 1, "row.settings": 1, "column.settings": 1, "sheet.visibility": 1})

    def test_text_spaces_and_notes(self):
        def edit(w):
            w.active["H2"] = "   "
            w.active["B2"].comment = Comment("Review this", "Sam")
            w.active.merge_cells("A5:C5")
        self.edit(edit)
        events = compare(self.before, self.after)["by_field"]["changed"]
        self.assertIn("value", events)
        self.assertIn("comment", events)
        self.assertIn("sheet.merge", events)

    def test_blank_selection_and_bounded_blank_expectations(self):
        policy = {"expect": [{"sheet": "Data", "range": "A9:B9", "field": "value", "equals": None}]}
        self.assertEqual(compare(self.before, self.before, policy)["status"], "fail")
        policy["expect"][0]["cells"] = "all"
        result = compare(self.before, self.before, policy)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["expectations_checked"], 2)

    def test_policy_rejects_unknowns_and_unbounded_expansion(self):
        for change in ({"field": "font"}, {"range": "XFE20"}, {"range": "B:B"},
                       {"cells": "all", "range": "*"}, {"sheet": "nope"}, {"any": True}):
            bad = {"expect": [{**self.policy["expect"][0], **change}]}
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                compare(self.before, self.after, bad)

    def test_duplicate_policy_keys_are_refused(self):
        policy = self.out / "policy.json"
        policy.write_text('{"allow":[],"allow":[]}', encoding="utf-8")
        with self.assertRaises(ValueError):
            load_policy(policy)

    def test_omit_values_and_limit_counts(self):
        result = compare(self.before, self.drift, self.policy, limit=1, hide_values=True)
        self.assertEqual(result["counts"]["allowed"], 7)
        self.assertEqual(len(result["samples"]["allowed"]), 1)
        self.assertNotIn("Arial", json.dumps(result))

    def test_package_changes_need_review(self):
        self.after.write_bytes(self.before.read_bytes())
        with ZipFile(self.after, "a") as z:
            z.writestr("xl/media/example.png", b"synthetic test bytes")
        self.assertEqual(compare(self.before, self.after, {"allow": []})["status"], "review")

    def test_wrong_extension_and_macro_part(self):
        with self.assertRaises(ValueError):
            compare(self.before, self.out / "file.csv")
        with ZipFile(self.after, "a") as z:
            z.writestr("xl/vbaProject.bin", b"")
        with self.assertRaises(ValueError):
            compare(self.before, self.after)

    def test_unchanged_font_does_not_satisfy_a_new_request(self):
        result = compare(self.before, self.before, self.policy)
        self.assertEqual(result["counts"], {"unmet": 8})

    def test_nonempty_false_and_zero_are_not_blank(self):
        self.edit(lambda wb: wb.active.__setitem__("A9", False))
        policy = {"expect": [{"sheet": "Data", "range": "A9", "field": "value", "equals": 0}]}
        result = compare(self.after, self.after, policy)
        self.assertEqual(result["status"], "fail")
        self.assertEqual(result["expectations_checked"], 1)
