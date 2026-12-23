import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "did-i-say-that" / "scripts"))
from check_quotes import verify


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        example = ROOT / "examples"
        self.source = json.loads((example / "transcript.json").read_text(encoding="utf-8"))
        self.audit = json.loads((example / "audit.json").read_text(encoding="utf-8"))
        self.items = self.audit["findings"]

    def test_complete_example(self):
        result = verify(self.source, self.audit)
        self.assertTrue(result["evidence_valid"])
        self.assertEqual((result["claims"], result["findings"], result["quotes"]), (3, 4, 6))

    def test_reject_fabricated_quote(self):
        self.items[0]["evidence"][0]["quote"] = "保证在周五交付"
        self.assertIn("not verbatim", verify(self.source, self.audit)["errors"][0])

    def test_role_mismatch(self):
        self.items[0]["evidence"][0]["role"] = "user"
        self.assertIn("speaker mismatch", verify(self.source, self.audit)["errors"][0])

    def test_earlier_and_later_order(self):
        self.items[1]["evidence"].reverse()
        self.assertFalse(verify(self.source, self.audit)["evidence_valid"])

    def test_missing_and_duplicate_claim(self):
        self.items[0] = copy.deepcopy(self.items[2])
        self.assertEqual(len(verify(self.source, self.audit)["errors"]), 2)

    def test_real_unknown_can_have_no_evidence(self):
        self.items[0].update(verdict="unverified", evidence=[])
        self.assertTrue(verify(self.source, self.audit)["evidence_valid"])
        self.items[0]["verdict"] = "supported"
        self.assertFalse(verify(self.source, self.audit)["evidence_valid"])

    def test_no_source_or_duplicate_turn(self):
        self.source["messages"].append(self.source["messages"][0])
        with self.assertRaises(ValueError):
            verify(self.source, self.audit)
        self.source["messages"] = []
        with self.assertRaises(ValueError):
            verify(self.source, self.audit)

    def test_unknown_source(self):
        self.items[2]["evidence"][0]["id"] = "unavailable"
        self.assertFalse(verify(self.source, self.audit)["evidence_valid"])

    def test_no_empty_quotes(self):
        self.items[0]["evidence"][0]["quote"] = "  "
        with self.assertRaises(ValueError):
            verify(self.source, self.audit)

    def test_semantic_limit_is_explicit(self):
        self.items[0]["verdict"] = "supported"
        result = verify(self.source, self.audit)
        self.assertTrue(result["evidence_valid"])
        self.assertIn("requires", result["semantic_review"])
