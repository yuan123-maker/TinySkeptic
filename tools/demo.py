#!/usr/bin/env python3
"""Create a read-only-audit exercise in a brand new directory, then run all three demos."""
from copy import copy
from pathlib import Path
import argparse
import json
import subprocess
import sys

from openpyxl import Workbook, load_workbook

ROOT = Path(__file__).resolve().parents[1]


def run(skill, script, *params, expected=0):
    path = ROOT / "skills" / skill / "scripts" / script
    p = subprocess.run([sys.executable, str(path), *map(str, params)], capture_output=True,
                       encoding="utf-8")
    if p.returncode != expected:
        raise RuntimeError(f"{script} returned {p.returncode}: {p.stderr or p.stdout}")
    return json.loads(p.stdout)


def build_demo(out):
    wb = Workbook()
    ws = wb.active
    ws.title = "Data"
    ws.append(["Case", "Part", "Units", "Price", "Amount", "Group", "Status", "Notes"])
    ws.append(["001", "Sample", 3, 8, "=C2*D2", "A", "Ready", ""])
    wb.create_sheet("Lookup").sheet_state = "hidden"
    wb.save(out / "before.xlsx")
    wb.close()
    for name in ("correct", "drift"):
        book = load_workbook(out / "before.xlsx")
        data = book.active
        for cell in data[1]:
            if name == "drift" and cell.coordinate == "H1":
                continue
            font = copy(cell.font)
            font.name = "Arial"
            cell.font = font
        if name == "drift":
            data["E2"] = 24
            del book["Lookup"]
        book.save(out / (name + ".xlsx"))
        book.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    try:
        out.mkdir(parents=True, exist_ok=False)
    except OSError as exc:
        parser.error(str(exc))
    examples = ROOT / "examples"
    data = {"quotes": run("did-i-say-that", "check_quotes.py",
                           examples / "transcript.json", examples / "audit.json")}
    build_demo(out)
    for name, code in (("correct", 0), ("drift", 1)):
        result = run("just-this", "compare.py", out / "before.xlsx", out / (name + ".xlsx"),
                     "--policy", examples / "font-only.json", expected=code)
        (out / f"{name}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                                         encoding="utf-8")
        data[name] = {k: result[k] for k in ("status", "counts", "by_field")}
    run("messy-excel", "generate.py", "--rows", 1000, "--seed", 42, "--out", out / "fixtures")
    data["fixture"] = run("messy-excel", "verify.py", out / "fixtures")
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
