# Contributing · 参与改进

[Report a bug or suggest a case](https://github.com/yuan123-maker/TinySkeptic/issues/new/choose) · [Worked examples](docs/examples.md) · [中文说明](README.zh-CN.md)

## Start with a small example

A two-turn dialogue or two cells can be enough. Include the instruction, the smallest **synthetic** input that triggers the behavior, your expected result and the actual output. Keep secrets, account names, real transcripts and real spreadsheets out of public issues and commits. For Excel, a short Python snippet that creates the workbook is preferable to a binary attachment.

- **Did I Say That?** Add a dialogue to [intent.json](evals/intent.json) and the primary label under the same ID in [answers.json](evals/answers.json). Keep the label out of the prompt. For citation errors, add a test to [test_evidence.py](tests/test_evidence.py).
- **Just This** Specify the sheet, range and allowed property. Include a permitted example and one near miss in [test_compare.py](tests/test_compare.py). Test a required edit that did not happen when appropriate.
- **Messy Excel** Supply the seed, row count, rate, layout and selected kinds. Exercise both generation and reopening the saved files in [test_fixtures.py](tests/test_fixtures.py).

## Check a change

From a fresh checkout with the [Python environment](README.md#quick-start) active, run the tests and the end-to-end demo. Choose a new output folder for each run.

```sh
python -m unittest discover -s tests -v
python tools/demo.py --out demo-output
```

The demo should exit successfully. The intentionally altered workbook should produce `fail` in `drift.json`. Update both READMEs if commands, supported formats or expected output change. Keep each skill usable when copied out of this repository by itself.

## 中文投稿指南

欢迎提交一个能复现问题的小例子。请写清原始要求、最少输入、预期结果和实际输出。公开议题只放虚构数据。表格问题可以用几行 Python 创建样例，避免上传真实文件。

- 对话误判请同时提交题目和独立答案。题目中保留原话、发言人和时间顺序。
- 表格误改请标明工作表、范围和属性。最好提供一份正确改动和一份只差一处的错误改动。
- 脏数据样本请附上生成命令和随机种子，并验证文件保存后仍能读出预期异常。

按上面的命令运行单元测试和演示。演示中的 `drift.json` 应显示 `fail`，表示识别到了故意设置的错误。若改动影响使用方法，请同步更新中英文说明。
