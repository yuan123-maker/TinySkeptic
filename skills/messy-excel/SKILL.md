---
name: messy-excel
description: "Generate reproducible synthetic Excel test fixtures, paired clean data and a cell-level answer key for importers, data cleaning or QA. Use for 脏数据生成、构造异常表格、测试 Excel 导入或清洗程序. Do not activate for cleaning a real workbook or creating a normal business spreadsheet."
---

# Messy Excel · 脏数据生成器

Create new synthetic examples. Keep personal data and existing workbooks out of the generator. Use Python 3.9+ and `openpyxl>=3.1.5,<4`. Scripts are relative to this skill directory.

1. Translate the requested size into the number of **data records**. Pick `--layout plain` for a flat table or `report` for merged headers, a repeated header, a gap and hidden dimensions. Read [references/cases.md](references/cases.md) for case selection, rates and limits.
2. Choose an unused output folder. Keep the seed with the result. Unless specified, use 100 records, seed 42, a 25% rate and report layout. Choose the language of the request for the headers (`zh` or `en`), defaulting to English for other languages.
3. Run the generator, then reopen and verify the saved files. Example:

```sh
python3 scripts/generate.py --rows 1000 --seed 42 --rate 0.25 --locale zh --layout report --out demo-output
python3 scripts/verify.py demo-output
```

4. Return `messy.xlsx` as test input, `clean.xlsx` as reference, and `answer-key.json` for matching records, field changes and structural issues. Keep the answers separate from the input for blind tests. Report actual case counts, the exact command, and verification status. If selected types outnumber the changed records, say which were omitted.
5. Use column A as the stable key for evaluation. In report layout, headers and gaps move physical cells. Check the row map before comparing coordinates. Only score the fields the user's cleaner was meant to restore. Arbitrary missing values and lost digits need reference information for exact recovery.

For Chinese instructions, examples of all case types and scoring guidance, see [中文说明 · 异常类型与评分方法](references/cases.zh-CN.md).
