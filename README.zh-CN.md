# TinySkeptic · 三个能自己试的小工具

[![TinySkeptic CI](https://github.com/yuan123-maker/TinySkeptic/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/yuan123-maker/TinySkeptic/actions/workflows/checks.yml) [![MIT](https://img.shields.io/badge/license-MIT-176655)](LICENSE)

**[下载完整项目 ZIP](https://github.com/yuan123-maker/TinySkeptic/archive/refs/heads/main.zip)** · [使用自己的 Excel](#本机工具) · [安装为 Skill](#安装) · [English](README.md)

AI 把自己的建议写成了你的承诺？只改了字体，表里的公式却没了？这里有三个小工具，帮你找原话、查表格、做测试数据。

## 先玩一分钟

[下载 ZIP](https://github.com/yuan123-maker/TinySkeptic/archive/refs/heads/main.zip) 并解压，双击根目录里的 **`start.html`**。页面默认中文，右上角可以切换英文。看示例无需安装 Python、Node.js 或 AI 助手。在 GitHub 里点 HTML 文件名看到的是源码，解压后用浏览器打开就能操作。

| 想做的事 | 在页面里试一试 | 中文详解 |
| --- | --- | --- |
| 核对是谁答应了哪件事 | 查找“周五交付”，再搜“时间要等我确认” | [我说过吗？ · 7 种判断](skills/did-i-say-that/references/evidence.zh-CN.md) |
| 检查 Excel 有没有误改或漏改 | 把数量从 3 拖到 4，看两个总价如何变化 | [只改这里 · 判读报告](skills/just-this/references/policy.zh-CN.md) |
| 给导入程序准备异常样本 | 点“只选空白字符”，试试 500 行、20% 异常 | [脏数据生成器 · 16 类异常](skills/messy-excel/references/cases.zh-CN.md) |

直接打开页面可查找原话、生成提示词、下载检查规则和复制命令。要读取自己的工作簿或生成真正的 Excel 文件，请使用[本机工具](#本机工具)。

## 我说过吗

![助手提出周五交付，用户只同意试 B，交付日期仍然待定](docs/source.zh-CN.svg)

**准备**　保留发言人和时间顺序，每行一条消息，例如“助手：周五交付”。要核对整份摘要，请同时提供摘要和相关原文。

**试一试**　点击“查找原话”，看命中的行号和发言人。打开“查看给 AI 的提示词”，核对内容后再复制。页面只做逐字检索，语义判断由读者或 AI 助手完成。

**看结果**　周五是助手的建议，用户只同意尝试 B。完整对话还要求“暂时别发给客户”。[查看四条原始消息](examples/transcript.json) · [查看核对结果](examples/audit.json)

## 只改这里

![改动前公式会随数量增加到 32，改稿仍显示 24。另有隐藏表删除和 H1 漏改](docs/audit.zh-CN.svg)

**准备**　原稿、改稿和具体要求。没有表格也可以在本机工具里点击“运行内置案例”，下载原稿 `before.xlsx`、正确改稿 `correct.xlsx` 和错误改稿 `drift.xlsx`。

**试一试**　先放原稿，再放错误改稿。保持工作表 `Data`、范围 `A1:H1`、目标字体 `Arial`。点击“检查两份表格”，再换成正确改稿复测。

**看结果**　错误改稿有 **2 处误改、1 处漏改、7 处符合范围**。点击结果分类即可查看坐标。正确改稿有 8 处允许的字体改动。滑块演示乘法关系，实际检查器读取保存的公式，不负责重算。

## 脏数据生成器

![前导零丢失、零宽字符和数量缺失的正确值与异常值对照](docs/fixture.zh-CN.svg)

**准备**　确定行数、异常比例和随机种子。选“平表”只测试字段，选“复杂报表”会额外加入表头、空行、隐藏行列等 5 类问题。

**试一试**　保留默认的 1,000 行、25%、种子 42。在本机工具里点“生成并验证”，再下载 ZIP。

**看结果**　程序会回读 8,000 个字段，核对 250 处字段变化和 5 类布局问题。把 `messy.xlsx` 交给待测程序，保留 `clean.xlsx` 和 `answer-key.json` 用于评分。

## 本机工具

需要 Python 3.9 或更高版本。在解压出的项目目录打开终端。以下命令会创建独立环境，首次安装依赖可能需要联网。已安装合适版本 openpyxl 的用户可以直接运行 `python3 studio.py`。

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

浏览器会自动打开。没打开时，复制终端打印的 `http://127.0.0.1:…` 地址。用完在终端按 `Ctrl+C` 关闭服务。

- 页面仅连接本机 Python 服务，不向项目作者或 AI 服务发送文件。每次请求使用独立临时目录，处理完成后清理。转交给其他 AI 助手前，请自行检查提示词和附件。
- 本机页面支持每份不超过 10 MiB 的未加密 `.xlsx`，每类报告最多显示 100 个样例。勾选“隐藏单元格值”可在页面和下载报告中隐藏值，表名、位置仍会显示。
- 本机页面最多生成 5,000 行。需要更多行或更复杂的修改规则时，可以使用[脚本](#单独运行脚本)。生成脚本上限为 50,000 行。

## 常见问题

| 遇到的情况 | 处理方法 |
| --- | --- |
| 普通页面没有选文件的按钮 | 查看右上角是否显示“离线示例”。运行 `studio.py`，在新开的“本机工具”页面操作 |
| 找不到工作表 | 用真实表名替换 `Data`。如果不确定检查范围，先选“仅比较差异” |
| 脚本提示输出目录已存在 | 换一个新目录名，避免覆盖之前的文件 |
| 模板贴到 AI 里没生效 | 确认当前客户端已安装对应 Skill，并提供原始对话或两份表格 |

## 安装

在想使用 Skill 的项目目录里运行以下命令，按提示勾选要安装的一个或多个 Skill。[安装工具](https://github.com/vercel-labs/skills)需要 Node.js 22.20 或更高版本。

```sh
npx skills add yuan123-maker/TinySkeptic
```

如果只想在 Codex 里安装「只改这里」，可直接用 `npx skills add yuan123-maker/TinySkeptic --skill just-this -a codex`。

**手动安装**　从 [skills/](skills/) 复制所需的完整文件夹到客户端的技能目录。以 [Codex 项目目录](https://developers.openai.com/codex/skills/)为例，安装「只改这里」后应能找到 `.agents/skills/just-this/SKILL.md` 和同级的 `agents/`、`references/`、`scripts/` 三个文件夹。

**Python 依赖**　使用任一 Excel 工具前，请在 AI 助手执行脚本的 Python 环境中运行 `python -m pip install "openpyxl>=3.1.5,<4"`。核对引文只用 Python 标准库。

### 可以直接试用的提示词

- **$did-i-say-that**　对照聊天记录检查这份交接稿。谁提议周五交付？我有没有答应？把遗漏的限制补回来。
- **$just-this**　对照这两份 Excel，只允许把 Data 表 A1 到 H1 的字体名称改为 Arial。查出所有误改和漏改。
- **$messy-excel**　帮我生成 500 行中文测试数据，20% 的记录有问题，只要零宽字符、不换行空格和文本数字，种子用 9，使用平表。

## 本地演示

装好 Git 和 Python 3.9 或更高版本，就能一次跑完三个演示，无需先安装 Skill。下面的命令适用于 macOS 和 Linux。已在项目根目录时可跳过前两行。

```sh
git clone https://github.com/yuan123-maker/TinySkeptic.git
cd TinySkeptic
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

[提交问题](https://github.com/yuan123-maker/TinySkeptic/issues/new/choose)或查看[贡献指南](CONTRIBUTING.md)。欢迎补充最小复现样本、预期结果和测试用例。请使用虚构数据，避免提交真实对话、客户表格、凭证或临时产物。命令行脚本离线运行，AI 客户端如何处理附件取决于所用平台。

[MIT 许可](LICENSE)
