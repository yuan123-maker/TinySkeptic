#!/usr/bin/env python3
"""Reopen synthetic fixtures and compare every mapped field to the answer key."""
import argparse
from collections import Counter
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException


def record(cell):
    value = cell.value
    if isinstance(value, datetime):
        value = value.isoformat()
    return {"value": value, "type": cell.data_type, "format": cell.number_format}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify(directory):
    folder = Path(directory)
    doc = json.loads((folder / "answer-key.json").read_text(encoding="utf-8"))
    require(doc["schema"] == 1, "unsupported answer key")
    a = load_workbook(folder / "clean.xlsx", data_only=False)
    b = load_workbook(folder / "messy.xlsx", data_only=False)
    try:
        require(a.sheetnames == b.sheetnames == [doc["sheet"]], "sheet mismatch")
        left, right = a.active, b.active
        n = doc["rows"]
        mapping = doc["row_map"]
        report = doc["layout"] == "report"
        require(n == len(mapping) == left.max_row - 1, "record count mismatch")
        require(left.max_column == right.max_column == 8, "column count mismatch")
        require(right.max_row == n + (4 if report else 1), "unexpected extra or missing rows")
        require(doc["counts"] == dict(Counter(x["kind"] for x in doc["cells"] + doc["structure"])),
                "case counts do not match")
        if "rounding" not in doc:
            # Older manifests used binary floating point at half-integer boundaries.
            expected = int(n * doc["rate"] + 0.5)
        else:
            require(doc["rounding"] == "decimal-half-up", "unknown rounding rule")
            expected = int((Decimal(str(doc["rate"])) * n).to_integral_value(rounding=ROUND_HALF_UP))
        require(len(doc["cells"]) == expected, "unexpected case count")
        cases = {c["messy_cell"]: c for c in doc["cells"]}
        require(len(cases) == len(doc["cells"]) == len({c["key"] for c in doc["cells"]}),
                "duplicate case entry")
        structural = {s["kind"]: s for s in doc["structure"]}
        required = {"hidden_row", "hidden_column", "blank_row", "repeat_header", "merged_header"}
        require(set(structural) == (required if report else set()) and
                len(structural) == len(doc["structure"]), "layout manifest mismatch")
        require({str(m) for m in right.merged_cells.ranges} ==
                (set(structural["merged_header"]["ranges"]) if report else set()), "merge mismatch")
        hidden_rows = {r for r, d in right.row_dimensions.items() if d.hidden}
        hidden_cols = {c for c, d in right.column_dimensions.items() if d.hidden}
        require(hidden_rows == ({structural["hidden_row"]["row"]} if report else set()), "hidden row mismatch")
        require(hidden_cols == ({structural["hidden_column"]["column"]} if report else set()), "hidden column mismatch")
        headers = [c.value for c in left[1]]
        top = 2 if report else 1
        require(headers == [c.value for c in right[top]], "header mismatch")
        data_rows = set(range(top + 1, right.max_row + 1))
        if report:
            gap = structural["blank_row"]["row"]
            repeat = structural["repeat_header"]["row"]
            require(gap in data_rows and repeat in data_rows and gap != repeat, "bad extra row position")
            require(all(c.value is None for c in right[gap]), "gap row contains data")
            require(headers == [c.value for c in right[repeat]], "repeat header mismatch")
            data_rows -= {gap, repeat}
        require(sorted(data_rows) == [m["messy_row"] for m in mapping], "row mapping mismatch")
        for idx, item in enumerate(mapping, 1):
            r, s = item["clean_row"], item["messy_row"]
            require(r == idx + 1 and item["key"] == f"S{idx:06d}" ==
                    left.cell(r, 1).value == right.cell(s, 1).value, f"record key mismatch at {idx}")
            for j in range(1, 9):
                before, after = left.cell(r, j), right.cell(s, j)
                x, y = record(before), record(after)
                case = cases.pop(after.coordinate, None)
                if case is None:
                    require(x == y, f"unexpected difference at {after.coordinate}")
                else:
                    require(case["clean_cell"] == before.coordinate and case["key"] == item["key"]
                            and x == case["clean"] and y == case["messy"] and x != y,
                            f"incorrect mutation at {after.coordinate}")
                    if case["kind"] in ("same_name", "duplicate_id"):
                        require(case["copied_from"] == mapping[0]["key"] and
                                after.value == right.cell(mapping[0]["messy_row"], j).value,
                                f"duplicate source mismatch at {after.coordinate}")
        require(not cases, "unmapped cases remain")
        return {"verified": True, "records": n, "fields": n * 8, "cell_changes": len(doc["cells"]),
                "layout_cases": len(structural)}
    finally:
        a.close()
        b.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    args = p.parse_args()
    try:
        print(json.dumps(verify(args.directory), indent=2))
    except (OSError, KeyError, IndexError, TypeError, ValueError, BadZipFile, InvalidFileException) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
