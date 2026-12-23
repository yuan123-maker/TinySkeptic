# TinySkeptic

[![TinySkeptic CI](https://github.com/yuan123-maker/TinySkeptic/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/yuan123-maker/TinySkeptic/actions/workflows/checks.yml) [![MIT](https://img.shields.io/badge/license-MIT-176655)](LICENSE)

**[简体中文 · 图解与操作步骤](README.zh-CN.md)** · [Download ZIP](https://github.com/yuan123-maker/TinySkeptic/archive/refs/heads/main.zip) · [Local tools](#local-tools) · [Install skills](#install) · [Contribute](CONTRIBUTING.md)

核对原话、检查 Excel 改动、生成测试数据。下载并解压，双击 **`start.html`** 就能试用中文交互示例。

**Did I commit to Friday? What happened to my formula? Can my importer handle an invisible space?**

[Download the project](https://github.com/yuan123-maker/TinySkeptic/archive/refs/heads/main.zip), extract it and open **`start.html`** in a browser. Choose **English** in the top right. No installation is needed to try the examples, find exact quotes, copy prompts or save an Excel rule. For real workbook processing, use the [local tools](#local-tools).

| Skill | Try it now | Details |
| --- | --- | --- |
| [Did I Say That?](skills/did-i-say-that/SKILL.md) | Check who actually said “Friday” | [Evidence and verdicts](skills/did-i-say-that/references/evidence.md) |
| [Just This](skills/just-this/SKILL.md) | Move the quantity from 3 to 4 and watch both totals | [Edit rules](skills/just-this/references/policy.md) |
| [Messy Excel](skills/messy-excel/SKILL.md) | Choose whitespace cases and set the test size | [All 16 cases](skills/messy-excel/references/cases.md) |

## Did I Say That

![Friday came from the assistant. The user left the date open.](docs/source.svg)

Paste one message per line with its speaker and search for an exact phrase. Read the surrounding messages before attributing consent. Copy the prompt to ask an agent to review the meaning. The offline search matches literal text.

## Just This

![A formula updates from 24 to 32 while a fixed number stays at 24. Two edits were out of scope and one was missed.](docs/audit.svg)

In the local tools, select **Run built-in example**. Download the three sample workbooks. Compare `before.xlsx` with `drift.xlsx`, then with `correct.xlsx`. The first has two unexpected changes and one missed target. The second passes all eight font checks.

## Messy Excel

![Clean and messy values for leading zeros, hidden characters and missing quantities](docs/fixture.svg)

Choose the layout, seed and anomaly types. The default local example verifies 8,000 fields, 250 mutations and five layout cases. Give the importer only `messy.xlsx`. Keep the clean workbook and answer key separate. [Explore all three worked examples](docs/examples.md).

## Local tools

Use Python 3.9+ at the project root. If you already have a compatible openpyxl, run `python3 studio.py` directly. Otherwise, set up an isolated environment first.

**macOS / Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python studio.py
```

**Windows PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe studio.py
```

The browser opens automatically. If it doesn't, use the loopback URL printed in the terminal. Press Ctrl+C to stop. Workbook requests go to this machine only. Temporary copies are deleted at request completion. Check private content before sharing prompts or files with any agent.

The local UI accepts unencrypted .xlsx files up to 10 MiB each, shows up to 100 samples per group and generates up to 5,000 records. Use the CLI for more complex policies or up to 50,000 generated rows. The display language and the generated workbook language can be set independently.

## Install

In your target project, use the [skills CLI](https://github.com/vercel-labs/skills) with Node.js 22.20+ to select one or more skills.

```sh
npx skills add yuan123-maker/TinySkeptic
```

To pick only the Excel auditor in Codex, run `npx skills add yuan123-maker/TinySkeptic --skill just-this -a codex` instead.

**Manual installation** — Copy the desired folder from [skills/](skills/) into your client's skill directory. For [Codex](https://developers.openai.com/codex/skills/), a project install of Just This should contain `.agents/skills/just-this/SKILL.md` together with its `agents/`, `references/` and `scripts/` subdirectories.

**Python** — For either Excel skill, run `python -m pip install "openpyxl>=3.1.5,<4"` in the environment your agent uses. The evidence checker needs only the Python standard library.

### Example prompts

- **$did-i-say-that** — Compare the summary with the transcript. Which promises came from the assistant? Restore the conditions the summary missed.
- **$just-this** — Compare the two attached workbooks. Only the font family in Data!A1:H1 should change to Arial. Show me anything else and any missed cells.
- **$messy-excel** — Build a 500-row English test sheet with hidden whitespace and numeric text. Use seed 9, a 20% rate and a flat layout.

## Quick start

Run all three examples with Git and Python 3.9+ on macOS or Linux. If the project is already open at its root, skip the first two commands. No agent installation is needed.

```sh
git clone https://github.com/yuan123-maker/TinySkeptic.git
cd TinySkeptic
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

For a separate language exercise, give an agent the first skill and [16 bilingual cases](evals/intent.json) without the answers. Ask for one primary verdict per ID in a JSON object such as `{"zh01":"overstated", ...}`. Run `python tools/score_intent.py predictions.json`. Use this small set to check for regressions. It cannot estimate overall accuracy.

[Report an issue](https://github.com/yuan123-maker/TinySkeptic/issues/new/choose) or read the [contribution guide](CONTRIBUTING.md). Include a minimal synthetic example, the expected result and a failing test when possible. Keep private transcripts, customer workbooks, credentials and generated test artifacts out of commits. The command-line utilities process data locally. How an agent processes attachments depends on its host.

[MIT license](LICENSE)
