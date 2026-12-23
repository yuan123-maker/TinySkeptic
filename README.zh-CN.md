# TinySkeptic · 三个小检查工具

[English](README.md) · [示例对话](examples/transcript.json) · [中英文测试题](evals/intent.json) · [MIT 许可](LICENSE)

**只让 AI 改表头字体，为什么总价不会跟着数量变了？**

演示表里，原本的 `=C2*D2` 被替换成了固定数字 `24`。表面上金额一样，改数量时才发现问题。下面三个 Skill 都有能在本地跑的例子，数据全部虚构。

| 名称 | 适合什么时候用 | 交付结果 |
| --- | --- | --- |
| [我说过吗？](skills/did-i-say-that/SKILL.md) | 怀疑摘要把建议写成了决定 | 原话、发言人、误读之处和修订稿 |
| [只改这里](skills/just-this/SKILL.md) | 需要核对修改前后的 Excel | 允许的改动、误改、漏改和需要人工复核的项目 |
| [脏数据生成器](skills/messy-excel/SKILL.md) | 想测试导入或清洗程序 | 异常样本、干净对照表和逐项答案 |

## 一次跑完三个演示

在项目根目录执行以下命令。需要 Python 3.9 或更高版本。引文检查仅使用标准库，Excel 工具需要 openpyxl。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python tools/demo.py --out demo-output
```

Windows 可以先运行 `py -m venv .venv`，再在 PowerShell 中执行 `.\.venv\Scripts\Activate.ps1`。每次演示请使用新的输出目录，程序会拒绝覆盖已有文件。

| 演示 | 你会看到的结果 |
| --- | --- |
| 对话核验 | 3 条摘要，1 条遗漏的限制，核对 6 处引文 |
| 正确改稿 | 8 个表头的字体全部修改到位 |
| 有问题的改稿 | 7 处符合要求，公式丢失、隐藏表被删，H1 漏改 |
| 复杂报表 | 1,000 行数据，250 处字段异常，5 类布局问题，回读核对 8,000 个字段 |

有问题的改稿应该显示 `fail`。这说明检查器识别到了预先设置的问题。打开输出目录里的 `correct.json` 和 `drift.json` 可以对照查看。

## 在 AI 助手中使用

三个 Skill 可以分开使用。将 [skills/](skills/) 下想使用的完整子目录复制到客户端支持的技能目录。以 [Codex 项目级目录](https://developers.openai.com/codex/skills/) 为例，入口文件应位于 `.agents/skills/技能名/SKILL.md`，一并保留同级的脚本、参考文档与配置。请确保 AI 执行脚本时使用的 Python 环境已安装依赖。

### 可以直接试用的提示词

- **$did-i-say-that**　对照聊天记录检查这份交接稿。谁提议周五交付？我有没有答应？把遗漏的限制补回来。
- **$just-this**　对照这两份 Excel，只允许把 Data 表 A1 到 H1 的字体名称改为 Arial。查出所有误改和漏改。
- **$messy-excel**　帮我生成 500 行中文测试数据，20% 的记录有问题，只要零宽字符、不换行空格和文本数字，种子用 9，使用平表。

## 单独运行脚本

### 1. 核对发言人和原话

```sh
python skills/did-i-say-that/scripts/check_quotes.py examples/transcript.json examples/audit.json
```

AI 负责判断语义。脚本逐条核查引文是否真实存在、发言人是否一致、摘要有无漏核，以及改口的先后顺序。引文通过检查，仍需判断引用的语境是否恰当。详见[证据格式](skills/did-i-say-that/references/evidence.md)。

### 2. 检查 Excel 修改范围

```sh
python skills/just-this/scripts/compare.py demo-output/before.xlsx demo-output/drift.xlsx --policy examples/font-only.json
```

这条命令应返回退出码 1，表示发现了问题。去掉 `--policy` 可以单纯比较差异。添加 `--hide-values` 可以隐去样例中的内容，仍保留工作表名称和单元格地址。详见[规则说明](skills/just-this/references/policy.md)。

当前只支持未加密的 .xlsx 文件。按工作表名和坐标比较，检查公式、数据、部分样式和表格结构。插行或排序会导致大范围错位，应先核对结构。程序不会重算公式，图片或图表的内部文件变化需要人工确认。

### 3. 生成与复核测试数据

```sh
python skills/messy-excel/scripts/generate.py --out flat-demo --rows 500 --seed 9 --locale zh --rate 0.2 --layout plain --kinds zero_width nbsp number_text
python skills/messy-excel/scripts/verify.py flat-demo
```

将 `messy.xlsx` 交给待测程序，留下 `clean.xlsx` 和 `answer-key.json` 作为答案，使用 A 列的样本键匹配数据。支持 [11 类字段异常与 5 类布局问题](skills/messy-excel/references/cases.md)。

## 测试与贡献

```sh
python -m unittest discover -s tests -v
```

还可以将第一个 Skill 和 [16 条中英文样例](evals/intent.json) 交给 AI 单独作答。要求按编号输出 JSON 对象，每题选一个主要判断，例如 `{"zh01":"overstated", ...}`。将结果存为 `predictions.json`，执行 `python tools/score_intent.py predictions.json` 评分。这套小样本适合复测具体场景，无法代表整体准确率。

欢迎提交最小复现样本、预期结果和测试用例。请使用虚构数据，避免提交真实对话、客户表格、凭证或临时产物。脚本本身不联网，AI 客户端如何处理附件取决于所用平台。

[MIT 许可](LICENSE)
