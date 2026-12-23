import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from score_intent import score


class IntentEvaluationTests(unittest.TestCase):
    def test_cases_are_complete(self):
        samples = json.loads((ROOT / "evals/intent.json").read_text(encoding="utf-8"))
        expected = json.loads((ROOT / "evals/answers.json").read_text(encoding="utf-8"))
        self.assertEqual({x["id"] for x in samples}, set(expected))
        self.assertEqual(len(samples), len(expected))
        self.assertTrue(all(x["source"] and x["claim"] and "verdict" not in x for x in samples))

    def test_score_does_not_ignore_missing_ids(self):
        with self.assertRaises(ValueError):
            score({"c1": "supported"}, {})
        result = score({"c1": "supported", "c2": "unverified"},
                       {"c1": "supported", "c2": "overstated"})
        self.assertEqual(result["correct"], 1)
        self.assertIn("c2", result["missed"])
