#!/usr/bin/env python3
"""Validate a structured audit's evidence anchors. No model, network or file writes."""
import argparse
import json
from pathlib import Path

VERDICTS = {"supported", "overstated", "misattributed", "superseded",
            "contradicted", "unverified", "omitted"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def string(record, key, where):
    value = record.get(key)
    require(isinstance(value, str) and value.strip(), f"{where}.{key} must be a non-empty string")
    return value


def index_records(doc, group, fields):
    records = doc.get(group)
    require(isinstance(records, list), f"{group} must be an array")
    index = {}
    for i, row in enumerate(records):
        where = f"{group}[{i}]"
        require(isinstance(row, dict), f"{where} must be an object")
        uid = string(row, "id", where)
        require(uid not in index, f"{where} has a duplicate id")
        for key in fields:
            string(row, key, where)
        index[uid] = row
    return index


def verify(source, report):
    require(isinstance(source, dict) and isinstance(report, dict), "expected JSON objects")
    turns = index_records(source, "messages", ("role", "text"))
    claims = index_records(source, "claims", ("text",))
    require(turns, "provide original messages")
    positions = {uid: i for i, uid in enumerate(turns)}
    rows = report.get("findings")
    require(isinstance(rows, list) and rows, "findings must be a non-empty array")
    seen, errors, quotes = set(), [], 0
    for i, row in enumerate(rows):
        where = f"findings[{i}]"
        require(isinstance(row, dict) and "claim_id" in row, f"{where} needs claim_id")
        cid = row["claim_id"]
        verdict = string(row, "verdict", where)
        require(verdict in VERDICTS, f"{where} unknown verdict")
        string(row, "reason", where)
        if verdict != "supported":
            string(row, "correction", where)
        if verdict == "omitted":
            require(cid is None, f"{where} omission requires null claim_id")
        else:
            cid = string(row, "claim_id", where)
            if cid not in claims:
                errors.append(f"{where} unknown claim")
            if cid in seen:
                errors.append(f"{where} repeated claim")
            seen.add(cid)
        refs = row.get("evidence")
        require(isinstance(refs, list), f"{where}.evidence must be an array")
        if not refs and verdict != "unverified":
            errors.append(f"{where} missing evidence")
        order = []
        for j, ref in enumerate(refs):
            loc = f"{where}.evidence[{j}]"
            require(isinstance(ref, dict), f"{loc} must be an object")
            tid, role, quote = (string(ref, key, loc) for key in ("id", "role", "quote"))
            quotes += 1
            if tid not in turns:
                errors.append(f"{loc} unknown source turn")
                continue
            order.append(positions[tid])
            if turns[tid]["role"] != role:
                errors.append(f"{loc} speaker mismatch")
            if quote not in turns[tid]["text"]:
                errors.append(f"{loc} quote is not verbatim")
        if verdict == "superseded" and (len(set(order)) < 2 or order != sorted(order)):
            errors.append(f"{where} expected earlier and later source turns in order")
    for i, cid in enumerate(claims):
        if cid not in seen:
            errors.append(f"claims[{i}] has no finding")
    return {"evidence_valid": not errors, "claims": len(claims), "findings": len(rows),
            "quotes": quotes, "semantic_review": "requires human or agent", "errors": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transcript", type=Path)
    parser.add_argument("audit", type=Path)
    args = parser.parse_args()
    try:
        result = verify(*(json.loads(p.read_text(encoding="utf-8-sig"))
                          for p in (args.transcript, args.audit)))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["evidence_valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
