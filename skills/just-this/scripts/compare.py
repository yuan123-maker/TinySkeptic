#!/usr/bin/env python3
"""Audit two .xlsx files against a narrow, explicit cell-edit policy. Read only."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from zipfile import BadZipFile

from openpyxl.utils import get_column_letter, range_boundaries
from openpyxl.utils.exceptions import InvalidFileException

from workbook import CELL_KEYS, Snapshot, sheet_features


def ensure(ok, why):
    if not ok:
        raise ValueError(why)


def bounds(ref):
    ensure(isinstance(ref, str), "range must be '*' or an A1 range")
    if ref == "*":
        return 1, 1, 16384, 1048576
    left, top, right, bottom = range_boundaries(ref)
    ensure(None not in (left, top, right, bottom) and
           1 <= left <= right <= 16384 and 1 <= top <= bottom <= 1048576,
           f"invalid bounded range: {ref}")
    return left, top, right, bottom


def same(x, y):
    # bool is a subclass of int in Python, but they are distinct in Excel.
    return x == y and isinstance(x, bool) == isinstance(y, bool)


class Rule:
    def __init__(self, spec, required, names):
        keys = {"sheet", "range", "field", "equals", "cells"} if required else {"sheet", "range", "fields"}
        ensure(isinstance(spec, dict) and set(spec) <= keys, "unknown or malformed policy field")
        self.sheet = spec.get("sheet")
        ensure(isinstance(self.sheet, str) and (self.sheet in names or self.sheet == "*" and not required),
               "use an existing sheet name, or '*' for an allow rule")
        self.box = bounds(spec.get("range"))
        self.required = required
        self.all_cells = False
        fields = spec.get("fields")
        if required:
            self.field = spec.get("field")
            fields = [self.field]
            ensure("equals" in spec, "an expectation needs equals")
            self.value = spec["equals"]
            self.seen = 0
            mode = spec.get("cells", "nonempty")
            ensure(mode in ("nonempty", "all"), "unknown cells mode")
            self.all_cells = mode == "all"
            l, t, r, b = self.box
            ensure(not self.all_cells or (r - l + 1) * (b - t + 1) <= 50000,
                   "an explicit all-cells target must cover at most 50000 cells")
        ensure(isinstance(fields, list) and fields and
               all(isinstance(f, str) and f in CELL_KEYS for f in fields),
               f"fields must be selected from {sorted(CELL_KEYS)}")
        self.fields = set(fields)

    def targets(self, sheet, pos, occupied):
        if self.sheet not in (sheet, "*"):
            return False
        if self.required and not (occupied or self.all_cells):
            return False
        row, col = pos
        l, t, r, b = self.box
        return l <= col <= r and t <= row <= b

    def positions(self):
        l, t, r, b = self.box
        return ((row, col) for row in range(t, b + 1) for col in range(l, r + 1))


def parse_policy(doc, names):
    if doc is None:
        return [], []
    ensure(isinstance(doc, dict) and doc and set(doc) <= {"allow", "expect"},
           "policy must contain allow and/or expect")
    sets = []
    for label in ("allow", "expect"):
        rows = doc.get(label, [])
        ensure(isinstance(rows, list), "allow and expect are arrays")
        sets.append([Rule(row, label == "expect", names) for row in rows])
    return sets


def shortened(obj):
    if isinstance(obj, (str, list, dict)) and len(str(obj)) > 240:
        return str(obj)[:230] + "…"
    return obj


class Report:
    def __init__(self, policy, limit, hide_values):
        self.scoped = policy is not None
        self.limit = limit
        self.hide_values = hide_values
        self.counts = Counter()
        self.fields = defaultdict(Counter)
        self.samples = defaultdict(list)
        self.checked = 0

    def add(self, sheet, addr, field, old, new, status=None):
        if status is None:
            status = "unexpected" if self.scoped else "changed"
        self.counts[status] += 1
        self.fields[status][field] += 1
        if len(self.samples[status]) < self.limit:
            row = {"sheet": sheet, "at": addr, "field": field}
            if not self.hide_values:
                if status == "unmet":
                    row.update(expected=shortened(old), actual=shortened(new))
                else:
                    row.update(before=shortened(old), after=shortened(new))
            self.samples[status].append(row)

    def finish(self):
        if self.counts["unexpected"] or self.counts["unmet"]:
            status = "fail"
        elif self.counts["changed"]:
            status = "different"
        elif self.counts["review"]:
            status = "review"
        else:
            status = "pass" if self.scoped else "match"
        return {"status": status, "expectations_checked": self.checked,
                "counts": dict(self.counts), "by_field": dict(self.fields),
                "sample_limit_per_group": self.limit, "samples": dict(self.samples),
                "coverage": "Compared supported workbook properties only. No recalculation or visual rendering."}


def compare_cells(a, b, name, rules, expected, report):
    positions = set(a.wb[name]._cells) | set(b.wb[name]._cells)
    for rule in expected:
        if rule.sheet == name and rule.all_cells:
            positions.update(rule.positions())
    for pos in sorted(positions):
        x, y = a.at(name, pos), b.at(name, pos)
        addr = f"{get_column_letter(pos[1])}{pos[0]}"
        occupied = x["value"] is not None or y["value"] is not None
        active = [rule for rule in rules if rule.targets(name, pos, occupied)]
        formula = "f" in (x["type"], y["type"])
        for field, old in x.items():
            if field == "type" and formula:
                continue
            if field == "value" and formula:
                if x["type"] == y["type"] and same(old, y[field]):
                    continue
                prop, old, new = "formula", [x["type"], old], [y["type"], y[field]]
            else:
                new = y[field]
                if same(old, new):
                    continue
                prop = field
            permitted = any(prop in rule.fields for rule in active)
            report.add(name, addr, prop, old, new, "allowed" if permitted else None)
        for rule in active:
            if not rule.required:
                continue
            rule.seen += 1
            report.checked += 1
            key = rule.field
            value = y["value" if key == "formula" else key]
            wrong_type = ((key == "formula" and y["type"] != "f") or
                          (key == "value" and y["type"] == "f"))
            if wrong_type or not same(value, rule.value):
                report.add(name, addr, key, rule.value,
                           [y["type"], value] if wrong_type else value, "unmet")


def compare_books(a, b, policy, limit, hide_values):
    report = Report(policy, limit, hide_values)
    allow, expected = parse_policy(policy, set(a.names) | set(b.names))
    for field in a.book:
        if a.book[field] != b.book[field]:
            report.add("", "", field, a.book[field], b.book[field])
    for name in sorted(set(a.names) ^ set(b.names)):
        report.add(name, "", "sheet.exists", name in a.names, name in b.names)
    left = [k for k in a.names if k in b.names]
    right = [k for k in b.names if k in a.names]
    if left != right:
        report.add("", "", "sheet.order", left, right)
    for name in left:
        first = sheet_features(a.wb[name])
        second = sheet_features(b.wb[name])
        for addr, field in sorted(set(first) | set(second)):
            x, y = first.get((addr, field)), second.get((addr, field))
            if x != y:
                report.add(name, addr, field, x, y)
        compare_cells(a, b, name, allow + expected, expected, report)
    for rule in expected:
        if not rule.seen:
            l, t, r, bot = rule.box
            addr = f"{get_column_letter(l)}{t}:{get_column_letter(r)}{bot}"
            report.add(rule.sheet, addr, rule.field, rule.value, "no matching cells", "unmet")
    for part in sorted(set(a.parts) | set(b.parts)):
        if a.parts.get(part) != b.parts.get(part):
            report.add("", part, "package.bytes", a.parts.get(part), b.parts.get(part), "review")
    for msg in sorted(set(a.warnings + b.warnings)):
        report.add("", "", "reader.warning", None, msg, "review")
    return report.finish()


def compare(before, after, policy=None, limit=20, hide_values=False):
    ensure(limit >= 0, "limit must be non-negative")
    a = Snapshot(before)
    try:
        b = Snapshot(after)
        try:
            return compare_books(a, b, policy, limit, hide_values)
        finally:
            b.close()
    finally:
        a.close()


def load_policy(path):
    if path is None:
        return None
    def strict(pairs):
        data = {}
        for key, value in pairs:
            ensure(key not in data, f"duplicate key in policy: {key}")
            data[key] = value
        return data
    policy = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=strict)
    ensure(isinstance(policy, dict), "expected a policy object")
    return policy


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("before", type=Path)
    p.add_argument("after", type=Path)
    p.add_argument("--policy", type=Path, help="JSON cell permissions and required outcomes")
    p.add_argument("--limit", type=int, default=20, help="max examples per group, counts stay complete")
    p.add_argument("--hide-values", action="store_true", help="omit field values, retain addresses and sheet names")
    args = p.parse_args()
    try:
        result = compare(args.before, args.after, load_policy(args.policy), args.limit, args.hide_values)
    except (OSError, ValueError, KeyError, TypeError, BadZipFile, InvalidFileException, SyntaxError) as exc:
        p.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] in ("match", "pass") else 1


if __name__ == "__main__":
    raise SystemExit(main())
