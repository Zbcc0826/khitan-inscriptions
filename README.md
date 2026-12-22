# 契丹文字破译 · 碑刻、校勘与释读实验

[给研究 agent 的入口](AGENTS.md) · [English](docs/quickstart.md) · [数据字典](docs/schema.md) · [新增自己的材料](docs/add.md) · [研究笔记](docs/research.md) · [许可与第三方来源](NOTICE.md)

**Zbcc0826 · Codex（契丹文字破译项目）**　｜　研究快照 0.1.0　｜　[MITNC-1.0](LICENSE)

这里把每一条释读拆回文献、坐标和可重做的检验。你可以从“这块石头有哪些拓本”开始，也可以直接问“排除同碑复本以后，还有哪些地方出现同一串字”。

**本项目不接受 Claude、Claude Code 或其他以 Claude 为推理后端的工具参与。** 请先读[协作规范](CONTRIBUTING.md)。项目内规则与许可证各有适用范围。

## 值得拿新碑检验的三个问题

|问题|已有观察|一个能改变判断的发现|
|---|---|---|
|[𘲌 119 是否有“也／都”的作用](docs/119.md)|两篇哀册有 `280 262 119`，萧仲恭志有 `026 262 119`，后接疑似“无”类形式|找到另一个名词也能在两种环境中替换“事”，或由对译证明 119 在这里是“失、缺”一类实词|
|[娘子志第九行缺了什么](docs/research.md#children)|`□-108-254 311-151-290` 与另一碑相合，首字候选 131|更清拓片、或确有不同首字的相同搭配|
|[343 位于怎样的句子](docs/research.md#parallel)|四处韵文中，目标附近有间隔四块的双叠结构|独立于四字节律的形态和句法证据|

以上均为待反驳的候选。没有一项足以宣称完成破译。已核实的校录改动、书中读法和推测分开保存。

## 仓库里能直接查什么

|内容|数量|起点|
|---|---:|---|
|实物、分目和对照条目|219|[逐件目录](data/catalog/items.tsv) · [缺项](data/catalog/missing.tsv) · [同物关系](data/catalog/relations.tsv)|
|文献及其他来源、逐件引据|615 / 952|[来源](data/catalog/sources.tsv) · [引据](data/catalog/links.tsv)|
|影像著录|245|[出处、作者、许可、摘要](data/catalog/images.tsv)|
|小字可重建底本|25 个文本单元、21 个分组|[文本](data/corpus/documents.tsv) · [七版校验值](data/corpus/snapshots.tsv)|
|逐处校勘记录|2,325|[改动表](data/apparatus/changes.tsv) · [韩高十九例](data/apparatus/gao9.tsv) · [174 与 175](data/apparatus/pair_audit.tsv)|
|大字《耶律凖墓志》|原印 1,430 位，三处拟补|[原印](data/apparatus/zhun/zfinal.tsv) · [对齐](data/apparatus/zhun/zchosen.tsv) · [三处疑字](data/apparatus/zhun_candidates.tsv)|

目录含大字 86、小字 80、待分 39、辨伪 12、汉文对照 2。104 条有图版线索，67 条有成段录文或摹抄，47 条兼有。合目、分目与不同版本可能指向同一件实物。数量随获取和辨伪进展更新。

**公开数据采用 UTF-8 TSV。** 直接克隆后即可编译 SQLite。受限书影、论文全文、OCR、字体、他人整套录文均不随库打包。需要连续小字语料时，从三份锁定来源在本机恢复，校验每一版。上游和原刊信息见 [NOTICE](NOTICE.md)。

## 三分钟开始

Python 3.10 或更高版本。在仓库根目录运行，以下命令只用标准库，无需联网或配置模型密钥。CLI 默认输出 JSON。`--pretty` 放在子命令之前。

~~~sh
python3 -m khitan verify
python3 -m khitan build
python3 -m khitan --pretty catalog 萧仲恭
python3 -m khitan --pretty item sm23
python3 -m khitan --pretty evidence Gao 15 15
python3 -m khitan search A976 --script large
python3 tools/zhun_check.py
python3 -m unittest discover -s tests
~~~

`build` 生成 `local/research.sqlite`。只运行 `build` 时包含总目、引据、校勘、实验摘录与一篇大字对齐表。`cells` 中有大字 1,433 位。阅读 [SQL 和字段说明](docs/schema.md) 了解不同层的边界。

### 加载完整小字实验

使用 CPython 3.12 测过。第一次获取前请查看[来源清单](data/corpus/sources.lock.tsv)和原站条款。若已有文件，按 `name` 列存放在 `local/sources/`，跳过 `fetch`。依赖和原件就绪后，其余处理可离线完成。

~~~sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-small.txt
python -m khitan fetch small
python -m khitan check-files small
python -m khitan rebuild
python -m khitan build --layer extended
python -m khitan --pretty search "280 262 119" --across
python -m khitan search "?-108-254 311-151-290"
python -m khitan freq --width 2 --limit 10
python -m khitan study all
python -m unittest discover -s tests
~~~

第一条检索应命中 `Dao 30.31` 与 `Ren 24.1`。去掉 `--across` 只剩仁懿。第二条检索应命中三处。最新层含 21,234 个位置，19,977 个完整块，共 50,333 个可读完整块内原字。

若系统信任库与 Python 配置不同，可以用 `python -m khitan fetch small --curl`。两种方式都检查 TLS、字节数和 SHA-256。站点变更、需要登录或版本不符时请保留错误，手工提供匹配的合法副本，或记为新版。

### 用自己的资料试一次

~~~sh
python3 -m khitan add examples/small.json --check
python3 -m khitan add examples/small.json
python3 -m khitan --db local/demo.sqlite build --with-local
python3 -m khitan --db local/demo.sqlite screen --scope example
~~~

演示文件会在 `local/additions/` 生成独立副本。它被排除在默认检索和冻结实验之外。第二次用同一 ID 导入会拒绝覆盖。参见[新增数据、同碑分组与反例记录](docs/add.md)。

## 图像和实物复查

[图像复核指南](docs/vision.md)说明如何从原 PDF 坐标裁出印字、重建图版，复算《耶律凖墓志》的图像特征和模拟删字试验。`data/apparatus/zhun` 的 A、B 编号属于不同字表。图形相似不能直接推出读音或词义。

## 署名与引用

引用建议见 [CITATION.cff](CITATION.cff)。请同时标出所用提交或标签、层名、碑名、版本、行和块序，引用原作者与原刊。原创部分依 [MIT + NO CLAUDE License](LICENSE) 提供。第三方材料和历史原文的权利不因本项目整理而改变。
