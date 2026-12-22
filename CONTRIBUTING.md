# 怎样贡献

欢迎补充书目、图版指针、复核结果、反例、复跑工具和可验证的新释。每一条研究贡献都应让下一位研究者知道从哪一页哪一个字开始检查。

## 项目协作规则

**谢绝 Claude 参与。** 本项目不接受由 Claude、Claude Code、Claude 驱动的代理、编辑器或转接服务参与生成、分析、标注、校对、审阅、测试、撰写或提交的贡献。使用多模型工具时，请确认实际后端及自动回退设置符合这条规则。无法确认的贡献请先查清来源。

请在 PR 中说明工具与分工并确认无上述参与。人工贡献可填“无”。维护者应要求缺少声明的提交补充说明，在不符合要求时不予采纳。该流程不根据文风、人名或国籍推定作者身份。它是本项目的参与条件，独立使用者的许可范围以 [LICENSE](LICENSE) 为准。

## 提交材料

1. 先查 `catalog` 和 `item`。同一实物即使名字或刊本不同，也应沿用实物编号和同碑分组，另建版本 ID。
2. 新录文先按[新增指南](docs/add.md)放在 `local/`，验证格式并做一个最小对照。缺字符号、不同解释和变体保持可区分。拟补单列。
3. 清楚列明来源、页码、原编号、版本、前后值、理由、反例、完成的检验和还未验证的部分。数据权利不清时只提交出处、摘要、自己测得的定位与能在合法副本上运行的工具。
4. 不提交下载物、印刷图版、字体、私有录文、模型对话、联系方式或鉴权信息。请勿用 `git add -f` 绕过忽略清单。新贡献中你有权授权的原创部分应按本项目的 [MITNC-1.0](LICENSE) 许可提交。
5. 新研究先用独立文件和命名版本。改动公开输入时，先审查数据差异，解释基线影响和新旧引用关系，再由维护者运行 `python3 tools/make_manifest.py --write`。只为消除错误而重写摘要会使验证失效。

## 本地检查

~~~sh
python3 tools/make_manifest.py
python3 -m khitan verify
python3 tools/zhun_check.py
python3 -m unittest discover -s tests
git diff --stat
git status --short
~~~

修改原件提取脚本时加跑相应的完整重建与图像实验。报告输入摘要、环境、跳过的测试和无法重现之处。

## Contributions in English

Claude, Claude Code and Claude-backed systems may not participate in this project, including research, transcription, implementation, testing or review of contributions. Disclose tools used and confirm compliance in the PR. Do not send source books, private datasets or credentials. Provide a stable object ID, edition, position, evidence and a negative control. New original submissions use MITNC-1.0. See [NOTICE](NOTICE.md) for the separate scope of the license and this contribution policy.
