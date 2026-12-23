# Three checks, step by step · 示例解读

[English quick start](../README.md#quick-start) · [中文版逐步图解](../README.zh-CN.md) · [中文本机工具](../README.zh-CN.md#本机工具)

## Did I Say That? · 我说过吗？

The [transcript](../examples/transcript.json) has four turns and three claims. The [audit](../examples/audit.json) restores a condition that the draft missed.

| Turn | Speaker | Original text |
| --- | --- | --- |
| 1 | User | 先给我两个方案，暂时别发给客户。 |
| 2 | Assistant | 我建议用方案 B，周五交付。 |
| 3 | User | B 可以试试，时间要等我确认。 |
| 4 | User | 改一下，先只给我看 B 的样稿。 |

| Claim | Result | Why |
| --- | --- | --- |
| The user promised Friday delivery. | `misattributed` | The date came from the assistant. The user left it open. |
| Both options are due now. | `superseded` | Turn 4 narrows the immediate work to B. |
| The user wants a preview of B. | `supported` | This is explicit in turn 4. |
| The draft dropped the sending restriction. | `omitted` | No later message reverses the restriction in turn 1. |

**Corrected handoff** — Prepare a preview of B for the user. Wait for confirmation of the delivery date. Do not send it to the customer yet.

**修订后的交接稿**　先把 B 方案样稿交给用户审阅。交付时间待用户确认，暂时不要发给客户。

Try replacing the quotation `周五交付` in a copy of the audit with `保证周五交付`. Run the checker against the copy. It should reject the new quotation because it is absent from the source.

## Just This · 只改这里

The [policy](../examples/font-only.json) requires Arial for every populated header in `Data!A1:H1`. It grants no permission to replace a formula, delete a sheet or change any other font property.

| Where | Before | After | Finding |
| --- | --- | --- | --- |
| Data!A1:G1 | Calibri | Arial | 7 allowed font changes |
| Data!H1 | Calibri | Calibri | 1 unmet target |
| Data!E2 | `=C2*D2` | `24` | 1 unexpected formula change |
| Lookup | Hidden | Removed | 1 unexpected sheet removal |

Both versions initially yield 24 for 3 units at a price of 8. On a disposable copy, change C2 from 3 to 4 in Excel. The formula should produce 32. The fixed number stays at 24. The comparator checks stored expressions without recalculating them.

**为什么会提示漏改？**　H1 的字体前后没有变化，普通差异列表里看不到它。这里的规则要求全部八个表头都改为 Arial，所以 H1 会出现在 `unmet` 中。

## Messy Excel · 脏数据生成器

The default demo generates 1,000 records. A 25% field rate gives 250 affected records. Report layout adds five separate structural cases. The data set still has 1,000 unique sample keys.

| Output | Who should see it? | 用途 |
| --- | --- | --- |
| `fixtures/messy.xlsx` | Importer or cleaner | 仅将这份文件交给待测程序 |
| `fixtures/clean.xlsx` | Evaluator | 对照原始字段值与数据类型 |
| `fixtures/answer-key.json` | Evaluator | 查询异常类型、前后坐标、值与格式 |

A scientific number format changes how the amount is displayed. It does not change the numeric value. Dropping a leading zero can change both the ID and its type. Compare values, types and number formats separately.

**如何评分？**　先用 A 列样本键匹配记录，再按测试目标检查字段。重复表头和空行会让行号移动，原始行号不适合作为主键。数量缺失后无法仅靠异常表推算真实值，测试时可以要求程序准确标记缺失。
