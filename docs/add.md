# 放入你自己的材料

目标是让另一位研究者能重放同一个判断。每次只引入一个版本，原始底本、整理者改动和拟释各自保留。旧版本不覆盖。

## 第一次跑通

以下命令可在全新克隆中运行。两份例子均是人工拼接的测试数据，和任何出土文物无关。验证命令没有写入副作用。第二次提交同一个 ID 会被拒绝。

~~~sh
python3 -m khitan add examples/small.json --check
python3 -m khitan add examples/large.json --check
python3 -m khitan add examples/small.json
python3 -m khitan add examples/large.json
python3 -m khitan --db local/demo.sqlite build --with-local
python3 -m khitan --db local/demo.sqlite search "280 262 119" --scope example
python3 -m khitan --db local/demo.sqlite search A976 --scope example --script large
python3 -m khitan --db local/demo.sqlite screen --scope example
~~~

示例库内共 1,449 位。第一条检索只命中 `DemoSmall 1.1`，大字只命中 `DemoLarge 1.1`。`screen` 输出的 `eligible_new_groups` 为空。去掉 `--scope example` 不会检索合成材料。

## 新建一个版本

复制 [小字样例](../examples/small.json) 或 [大字样例](../examples/large.json) 到 `local/draft.json`。用实际读到的内容替换全部示例数据。一个 UTF-8 JSON 文件表示一个版本，无需写代码。

|字段|要求|
|---|---|
|`id`|新版本的唯一 ASCII 标识，字母起首，大小写视为相同。例 `ResearcherX_v2`|
|`script`|`small` 或 `large`。同一文件只用一种文字|
|`title, edition`|题名、具体刊本或抄本版本|
|`source, locator`|可复核书目或馆藏号，版本内定位。可在每一行另加 `locator` 说明图页、行号偏移、起始字次|
|`rights, contributor`|谁提供、谁有权授权、哪些用途有限制或尚不清楚。只存在本地也须标记|
|`group`|同一实物多版沿用同一分组。新碑用新组。复用套语和大段共文还应另做合并测试|
|`scope`|实际整篇用 `full`。节录、未录全行、行中残段用 `excerpt`。测试始终用 `example`|
|`item`|可选。已编目者填 `items.tsv` 的 ID。新实物可暂缺此键。已知同碑会校验分组，例如 `sm23` 必须用 `Zhong`|
|`lines`|对象数组。每个对象有正整数 `line` 和非空 `blocks` 数组。行号递增，缺整行可以跳号。每个数组元素为一个块或一个大字位置|
|`url, notes, tooling`|可选。来源页、版别疑问、工具型号和分工。不要粘贴账号、登录态、敏感链接或私人联系方式|

**块内规则。** 小字接受 `026`、`067-366-112-341` 和直接 Unicode 线性串，如 `𘬣`。不自动分词，不能把几个字块粘成一串。一个未确定原字填 `□`，如 `□-108-254`。未能编码的形填 `※`。长度未明时用一个占位并在 notes 交代。输入查询时可用 `U+18C8C`，录文请写 `119` 或字形本身。`?` 是检索语法。

大字采用 `A976`、`B794`、`PE399` 等带字表的原子标识。`P` 后为十六进制私用码。给出字库名和版本，否则同一私用码无法跨材料解释。新编码标识 `U+…` 只作逐字记录，工具不验证其所属文字类别。请勿以相似排序第一名代替未确认字。

**位置。** 块号从本次录入的每一行起首算 1。若从原书 34.6 开始节录，写 `line=34`、首块元数据写在该行 `locator` 内，命中时会给库内 `34.1`。请在报告换回原书号。`excerpt` 与 `example` 禁止自动跨行。`full` 的跨行模式只连接相邻原版行。

## 把新碑作为独立检验

[诸事的对读](affairs.md)需要同时查整块和分写。检查 `affairs_windows` 的原块及左右各两块。先核 `262-244-254`、`262-244-254-341`，再查 `262-244 254`、`262-244 254-341` 和末字 269、252、311、347、107。[异体对照](er.md)仅比较候选，不能据此把编号互换。修饰词保留 174、175 两读。检索程序只对完整原字串报确切模式，残片须另查。旧物《弘用》《奴》《仁先》建议用 `sm30`、`sm32`、`sm33` 作 group。旧录篇按 [documents.tsv](../data/corpus/documents.tsv) 的 holdout 归组。若代理用了新拼法或新分组，应在计数前人工并回。入库前另存可确认的原录和研究者的假说。

~~~sh
python3 -m khitan add local/draft.json --check
python3 -m khitan add local/draft.json
python3 -m khitan --db local/field.sqlite build --with-local
python3 -m khitan --db local/field.sqlite screen --scope added
python3 -m khitan --db local/field.sqlite search "119" --scope added --window 5
python3 -m khitan --db local/field.sqlite freq --scope added --width 2
~~~

以上后面三条适用于小字。大字改用 `search A976 --script large --scope added`、`freq --script large --scope added`。`screen` 只针对小字。若已完成 `rebuild`，加入 `build --layer extended --with-local` 后可以用 `--scope combined`。它会逐位置合计底本和自加实录。遇到一碑两版时需回到 `--scope added` 与 `reference` 分别分析，避免重复。

**检查“祸福／四时”后的两块。** 在上面的 `screen` 返回值里找 `season_pairs`。它以《副部署》32 的 `247-224-254-080-140 067-366-349-348` 为基准，每块允许换一个原字。保留 `left2, left, right, right2`，即前后各两块，及差异格号 `c_pos, d_pos`。`reference` 为 `UMR` 或 `Xiang` 表示同那一组拼写完全一致，`near` 是其他近形。该标签只比较形式。节录坐标与原书不同时请回查录入的行定位。请将《副部署》的其他录文归到 `UMR`，将《详稳》的其他录文归到 `Xiang`。相同引典和转录来源仍需人工去重。

可另查 `python3 -m khitan --db local/field.sqlite search "247-224-?-080-140 067-366-?-348" --scope added --across`，把差异限在第三格。只查此式会漏掉其他位置的差别。请明确记下零结果和近义词未命中项，参见[现有检验](season.md)。

例外情况先看标准错误。已有版本需修复时，新建另一 ID，沿用原 `group`，说明与旧版的关系。`add` 写 `local/additions/`，重新 `build --with-local` 才能在所选 SQLite 库中看到它。个人版本默认不会出现在 git 跟踪清单中。

## 给研究 agent 的复验任务

先固定候选及失败条件，再看新材料。以 119 为例，记录所有单块、紧邻左两块和右一块、与“一／何”的关系、相同表达中缺少 119 的例子、实物是否属于旧分组。如果“事”换成了别的名词，必须另有依据确定该名词，避免先按假说给它定意再拿来证明假说。

`screen` 只查一组固定模式，能够返回候选与反例入口。还需人工控制体裁和公式套用。`study all` 永远复跑固定基线。两个命令的分母不能混用。

补充目录时在 `local/` 建独立表，沿用 [items](../data/catalog/items.tsv)、[sources](../data/catalog/sources.tsv)、[links](../data/catalog/links.tsv) 的表头。核实同物、版次和授权后把可公开部分放进单独 PR。不要为了让检查通过自行更新既有版次的基线。
