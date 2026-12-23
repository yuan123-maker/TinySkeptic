# TinySkeptic

**Three small agent skills for checking what was said, what changed, and what a spreadsheet importer can handle.**

[简体中文](README.zh-CN.md) · [Run a demo](#quick-start) · [Evaluation set](evals/intent.json) · [MIT](LICENSE)

> “Only change the header font.” The headers look fine. The grand total still reads 24.
> Then you change a quantity. The total stays 24.

The included example catches the formula replacement, a deleted hidden sheet and one missed header cell. All examples are synthetic. The Python utilities run locally with no API credentials.

| Skill | Give it | Get back |
| --- | --- | --- |
| [Did I Say That?](skills/did-i-say-that/SKILL.md) | Conversation + proposed summary | Claims paired with verbatim evidence and a corrected draft |
| [Just This](skills/just-this/SKILL.md) | Two Excel versions + intended edit | Allowed changes, unexpected changes, unmet requirements and review items |
| [Messy Excel](skills/messy-excel/SKILL.md) | Record count, seed and error types | A dirty workbook, a clean reference and a field-level answer key |

## Quick start

Use Python 3.9+ in the project root. The Excel utilities need openpyxl. The quote checker uses only the standard library.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python tools/demo.py --out demo-output
```

On Windows, create the environment with `py -m venv .venv`, then activate it in PowerShell with `.\.venv\Scripts\Activate.ps1`. Use a new output folder on each run. The demo refuses to replace previous files.

| Demo | Expected result |
| --- | --- |
| Conversation | 3 claims, 1 missing constraint, 6 verified quotes |
| Correct workbook | 8 permitted font changes |
| Workbook with drift | 7 permitted changes, 2 unexpected changes, 1 missed cell |
| Synthetic data | 1,000 records, 250 field mutations, 5 layout cases, 8,000 checked fields |

The intentionally incorrect workbook should fail its audit. The demo itself succeeds when both cases behave as expected. Compare `correct.json` with `drift.json` in the output directory.

## Use as agent skills

Copy any whole directory inside [skills/](skills/) to the project skill directory your client recognizes. For [Codex project skills](https://developers.openai.com/codex/skills/) use `.agents/skills/<skill-name>/SKILL.md`, keeping the folder's `scripts`, `references` and `agents` directories next to the entry point. Each skill stands alone. Install the Excel dependency in the Python environment used by your agent.

### Example prompts

- **$did-i-say-that** — Compare the summary with the transcript. Which promises came from the assistant? Restore the conditions the summary missed.
- **$just-this** — Compare the two attached workbooks. Only the font family in Data!A1:H1 should change to Arial. Show me anything else and any missed cells.
- **$messy-excel** — Build a 500-row English test sheet with hidden whitespace and numeric text. Use seed 9, a 20% rate and a flat layout.

## Run utilities directly

### Check evidence links

```sh
python skills/did-i-say-that/scripts/check_quotes.py examples/transcript.json examples/audit.json
```

The agent interprets the dialogue. The checker validates quote text, speakers, claim coverage and source order for changed decisions. A correct citation can still be used in a misleading claim. See the [evidence format](skills/did-i-say-that/references/evidence.md).

### Audit an edit

```sh
python skills/just-this/scripts/compare.py demo-output/before.xlsx demo-output/drift.xlsx --policy examples/font-only.json
```

This example intentionally exits 1. Omit `--policy` for a neutral diff. Use `--hide-values` to omit field contents from samples. Sheet names and addresses remain visible. See [policy rules and limits](skills/just-this/references/policy.md).

The comparator reads unencrypted .xlsx files by sheet name and coordinate. It checks stored formulas, selected styles, structural properties and some package parts. It does not recalculate formulas or render pages. Inserting a row can shift a large part of a sheet. Inspect the structure first.

### Make a reproducible fixture

```sh
python skills/messy-excel/scripts/generate.py --out flat-demo --rows 500 --seed 9 --locale en --rate 0.2 --layout plain --kinds zero_width nbsp number_text
python skills/messy-excel/scripts/verify.py flat-demo
```

For a blind cleaning exercise, give the importer only `messy.xlsx`. Keep `clean.xlsx` and `answer-key.json` for scoring. Match records by column A. See the [11 field cases and 5 layout cases](skills/messy-excel/references/cases.md).

## Test and contribute

```sh
python -m unittest discover -s tests -v
```

For a separate language exercise, give an agent the first skill and [16 bilingual cases](evals/intent.json) without the answers. Ask for one primary verdict per ID in a JSON object such as `{"zh01":"overstated", ...}`. Run `python tools/score_intent.py predictions.json`. The set is a small regression exercise, not a general accuracy estimate.

Contributions are welcome. Include a minimal synthetic example, the expected result and a failing test when possible. Keep private transcripts, customer workbooks, credentials and generated test artifacts out of commits. The scripts make no network calls. How an agent processes attachments depends on its host.

[MIT license](LICENSE)
