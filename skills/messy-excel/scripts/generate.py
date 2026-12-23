#!/usr/bin/env python3
"""Build paired synthetic Excel fixtures with an independent, cell-level answer key."""
import argparse
from collections import Counter
from datetime import datetime, timedelta
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import random
import shutil

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

KINDS = ("leading_zero_loss", "zero_width", "mixed_date", "scientific", "space_only",
         "number_text", "same_name", "punctuation", "missing", "duplicate_id", "nbsp")
HEADERS = {
    "zh": ["样本键", "编号", "显示名", "分区", "登记日", "数量", "金额", "备注"],
    "en": ["Case key", "Identifier", "Display name", "Zone", "Date", "Units", "Amount", "Notes"],
}
SHEET = "Data"


def sample(index, rng, locale):
    """Keep a stable key separate from fields that are allowed to get dirty."""
    zone = rng.randrange(4)
    return [f"S{index:06d}", f"{index:010d}",
            ("样本" if locale == "zh" else "Sample ") + f"{index:05d}",
            ("东区", "南区", "西区", "北区")[zone] if locale == "zh" else ("E", "S", "W", "N")[zone],
            datetime(2024, 1, 1) + timedelta(days=rng.randrange(730)),
            rng.randrange(1, 500), rng.randrange(101, 900000) / 100, None]


def make_sheet(locale, report):
    wb = Workbook()
    ws = wb.active
    ws.title = SHEET
    ws.sheet_view.showGridLines = False
    for i, width in enumerate((16, 18, 24, 14, 18, 12, 16, 20), 1):
        ws.column_dimensions[get_column_letter(i)].width = width
    if report:
        for region, title in zip(("A1:C1", "D1:E1", "F1:H1"),
                                 (("样本", "登记", "明细") if locale == "zh"
                                  else ("Identity", "Registration", "Measurements"))):
            ws.merge_cells(region)
            ws[region.split(":")[0]] = title
        ws.column_dimensions["D"].hidden = True
    top = 2 if report else 1
    for col, title in enumerate(HEADERS[locale], 1):
        ws.cell(top, col, title)
    for row in range(1, top + 1):
        ws.row_dimensions[row].height = 22
        for cell in ws[row]:
            cell.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="0C635B" if row == top else "173653")
            cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.freeze_panes = f"B{top + 1}"
    return wb, ws, top


def put_record(ws, row, data):
    for col, value in enumerate(data, 1):
        cell = ws.cell(row, col, value)
        if col == 5:
            cell.number_format = "yyyy-mm-dd"
        if col == 7:
            cell.number_format = "#,##0.00"


def describe(cell):
    value = cell.value.isoformat() if isinstance(cell.value, datetime) else cell.value
    return {"value": value, "type": cell.data_type, "format": cell.number_format}


def mutate(sheet, row, original, kind, other):
    """Change exactly one field. Other is a real record in the dirty sheet."""
    field, value, fmt = {
        "leading_zero_loss": (2, int(original[1]), None),
        "zero_width": (3, original[2][:1] + "\u200b" + original[2][1:], None),
        "mixed_date": (5, original[4].strftime("%d/%m/%Y"), "General"),
        "scientific": (7, original[6], "0.00E+00"),
        "space_only": (8, "   ", None),
        "number_text": (6, str(original[5]), "@"),
        "same_name": (3, other[2], None),
        "punctuation": (4, "【" + original[3] + "】,Ａ", None),
        "missing": (6, None, None),
        "duplicate_id": (2, other[1], None),
        "nbsp": (4, original[3] + "\u00a0", None),
    }[kind]
    cell = sheet.cell(row, field)
    cell.value = value
    if fmt:
        cell.number_format = fmt
    return cell


def allocate(n, rate, kinds, rng):
    # Use the decimal input so 50 records at 29% rounds from 14.5 to 15.
    count = int((n * Decimal(str(rate))).to_integral_value(rounding=ROUND_HALF_UP))
    # Reserve a clean reference for duplicates. All other cases can use every row.
    targets = list(range(1, n + 1))
    rng.shuffle(targets)
    uses_copy = any(k in kinds[:count] for k in ("same_name", "duplicate_id"))
    if uses_copy and count == n:
        raise ValueError("a duplicate case needs one clean reference row. Decrease --rate or add more rows")
    if uses_copy:
        targets.remove(1)
    return {index: kinds[i % len(kinds)] for i, index in enumerate(targets[:count])}


def generate(out, rows=100, seed=42, rate=0.25, locale="zh", layout="report", kinds=KINDS):
    kinds = tuple(kinds)
    if not (1 <= rows <= 50000 and 0 <= rate <= 1):
        raise ValueError("use 1 to 50000 rows and a rate from 0 to 1")
    if not kinds or len(set(kinds)) != len(kinds) or not set(kinds) <= set(KINDS):
        raise ValueError("choose different, supported values for --kinds")
    if locale not in HEADERS or layout not in ("plain", "report"):
        raise ValueError("unsupported locale or layout")
    report = layout == "report"
    if report and rows < 3:
        raise ValueError("report layout needs at least 3 records. Try --layout plain")
    rng = random.Random(seed)
    assignments = allocate(rows, rate, kinds, random.Random(seed + 1))
    clean, cs, ch = make_sheet(locale, False)
    dirty, ds, dh = make_sheet(locale, report)
    structure, cells, row_map = [], [], []
    if report:
        structure.extend([{"kind": "merged_header", "ranges": ["A1:C1", "D1:E1", "F1:H1"]},
                          {"kind": "hidden_column", "column": "D"}])
    r = dh
    for i in range(1, rows + 1):
        if report and i == 1 + rows // 3:
            r += 1
            for j, title in enumerate(HEADERS[locale], 1):
                ds.cell(r, j, title)
            structure.append({"kind": "repeat_header", "row": r})
        if report and i == 1 + 2 * rows // 3:
            r += 1
            structure.append({"kind": "blank_row", "row": r})
        r += 1
        row = sample(i, rng, locale)
        if i == 1:
            first = row
        put_record(cs, ch + i, row)
        put_record(ds, r, row)
        row_map.append({"key": row[0], "clean_row": i + ch, "messy_row": r})
        if report and i == rows:
            ds.row_dimensions[r].hidden = True
            structure.append({"kind": "hidden_row", "row": r})
        if i in assignments:
            issue = assignments[i]
            after = mutate(ds, r, row, issue, first)
            before = cs.cell(i + ch, after.column)
            entry = {"key": row[0], "kind": issue, "clean_cell": before.coordinate,
                     "messy_cell": after.coordinate, "clean": describe(before),
                     "messy": describe(after)}
            if issue in ("same_name", "duplicate_id"):
                entry["copied_from"] = first[0]
            cells.append(entry)
    doc = {"schema": 1, "sheet": SHEET, "rows": rows, "seed": seed, "locale": locale,
           "rate": rate, "rounding": "decimal-half-up", "layout": layout, "kinds": list(kinds),
           "counts": dict(Counter(x["kind"] for x in cells + structure)),
           "row_map": row_map, "cells": cells, "structure": structure}
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    try:
        clean.save(out / "clean.xlsx")
        dirty.save(out / "messy.xlsx")
        (out / "answer-key.json").write_text(
            json.dumps(doc, ensure_ascii=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    except BaseException:
        shutil.rmtree(out, ignore_errors=True)
        raise
    finally:
        clean.close()
        dirty.close()
    return doc


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path, help="new directory, never overwritten")
    p.add_argument("--rows", type=int, default=100, help="canonical records, excluding extra headers and gaps")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--rate", type=float, default=0.25, help="fraction of records with one field mutation")
    p.add_argument("--locale", choices=HEADERS, default="zh")
    p.add_argument("--layout", choices=("plain", "report"), default="report")
    p.add_argument("--kinds", nargs="+", choices=KINDS, default=KINDS)
    args = p.parse_args()
    try:
        result = generate(**vars(args))
    except (ValueError, OSError) as exc:
        p.error(str(exc))
    print(json.dumps({"records": result["rows"], "cell_changes": len(result["cells"]),
                      "layout_cases": len(result["structure"]), "counts": result["counts"],
                      "out": str(args.out)}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
