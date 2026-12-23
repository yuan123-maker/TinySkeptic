---
name: just-this
description: "Check two Excel .xlsx versions against an edit request. Detect changes outside allowed cells or properties, overwritten formulas, missing sheets and unmet edits. Use for 只改这里、核对表格改动、Excel 修改验收、检查有没有误改、漏改. Use this for comparison, not spreadsheet creation."
---

# Just This · 只改这里

Use the original, candidate and user instruction as distinct inputs. Keep the originals unchanged. Use Python 3.9+ with `openpyxl>=3.1.5,<4`. The local comparator reads unencrypted `.xlsx` files.

## Run the audit

1. Establish which workbook is the baseline. If one file is missing, request it. If the request is unclear, run an unscoped comparison and describe the ambiguity. Do not infer permission from the candidate.
2. Translate explicit scope into a temporary JSON policy following [references/policy.md](references/policy.md). For “only change the title font to Arial”, permit just `font.name` in the identified title range and require the result. Do not allow all styling. For a vague font name or unknown heading, report what changed without claiming the work is complete.
3. From this skill directory run `python3 scripts/compare.py before.xlsx after.xlsx --policy policy.json --limit 20`. Omit the policy for a plain diff. Add `--hide-values` when cell contents should remain private. Interpret exit 1 as findings and 2 as invalid input. Do not retry by weakening the policy.
4. Inspect `unexpected`, `unmet` and `review` separately. Examine formulas and structural changes before cosmetic ones. A sheet insertion, row sort or shifted header can cause many address changes. If layout moved, explain the coordinate comparison and do not interpret every differing cell as a new business error. Reconcile records by a confirmed unique key when requested.
5. Answer in the user's language. State what was checked, required outcomes that failed, unexpected changes with addresses, and any manual review items. Give counts for changed properties, not a count of unique cells. State when samples were truncated. Do not silently fix files during an audit.

## Boundaries

A pass covers the supported fields within the expressed policy. A permission-only policy does not prove that an edit happened. A changed drawing or chart part requires visual verification. Byte differences alone do not prove that a picture moved. The comparator does not calculate formulas, inspect cached results or render Excel. Do not promise pixel-level fidelity. If a user only provides Word, PPT or PDF files, explain that this version handles Excel workbooks.

For Chinese policy examples, explanations and repair steps, see [中文说明 · 检查范围和结果说明](references/policy.zh-CN.md).
