#!/usr/bin/env python3
"""Score verdicts on the small bilingual intent set. Does not call or rate a model by itself."""
import argparse
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "evals"


def score(expected, predicted):
    if not isinstance(predicted, dict) or set(expected) != set(predicted):
        raise ValueError("provide exactly one verdict for each case ID in evals/intent.json")
    missed = {k: {"expected": v, "received": predicted[k]}
              for k, v in expected.items() if predicted[k] != v}
    return {"correct": len(expected) - len(missed), "total": len(expected), "missed": missed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path, help='JSON object like {"zh01":"supported", ...}')
    args = parser.parse_args()
    try:
        expected = json.loads((DATA / "answers.json").read_text(encoding="utf-8"))
        result = score(expected, json.loads(args.predictions.read_text(encoding="utf-8-sig")))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return int(bool(result["missed"]))


if __name__ == "__main__":
    raise SystemExit(main())
