# 从第九批之外的碑文复查“无后”和“未录”

Zbcc0826 与 Codex（契丹文字破译项目） · 第十批

**本次找到了两件带 162 句尾的新对照，没有找到足以裁决两种译法的外证。** 在谱系数据库里建议把这两件标成“后嗣受否定，所否定的内容未决”。不能直接把人数填为零。

[第九批预测](https://github.com/Zbcc0826/khitan-inscriptions/blob/8eb53eb/docs/atlas/issue.md) · [逐点读图表](extra.csv) · [来源和原文链接](../../data/catalog/sources.tsv) · [复跑代码](../../tools/atlas_external.py)

## 先核对预测的条件

P 表示 295-097-244。原预测的前提是连续出现 170 P 146 或 191 P 146。下列外篇中两类完整前提均未确认，直接试验分母为零。没有把一个相似的九形字当作 191，也没有用省略 146 的短式充数。

|篇目与 PDF 页|观察|裁决|
|---|---|---|
|《萧图古辞》al520 第1页与 al346 第6页，第5行附近|上一列末见“男的”旁注，续列 P 146 162-341，再转尚书。两个印本可核同一串|可能限于男性后代，也可能说男方一支。不能扩大成全家无子女|
|《韩敌烈》al420 第4页与 al354 第12页|相字后 P 146 162-341。后一刊本 162-341 旁有“写”|对“162 必指存在”的直接异读。两刊本只算一件，没有独立汉文证明究竟有没有后人|
|《耶律永宁郎君》al490 第3页|四次 P 019。页内 x816、y59 处可与大竹昌巳 2018 例12 的 YUN 21–22 核对，前为配偶属格，后有弟辈。例文解释同第一段婚姻无子，后来再婚有子|否定可以限定在一段婚姻内。此处只有 019，不检验 162 和 052 的差别|
|《耶律智先》al482 第3页|两处 P 019，另一次 P 146 后有复杂字块|后者不强分，不能靠 146 单独补谓语|
|《萧大山和永清公主》al478 第9、10、14页|有疑似 191 在 P 前的例子，但未紧接独立 146。第10页郎君之下见 P 146，下一块左部近目|既不能转录成 052，也不能省去疑字去凑模板|

**必须补入的反证。** Róna-Tas 在 [2019 年书评 PDF 第7页](https://altaica.c4.starlingdb.org/LIBRARY/khitan/R%C3%B3na-Tas_A%20New%20Comprehensive%20Monograph%20on%20Khitan%20%28review%2C%20AOH%2072-2%29_2019.pdf#page=7) 把详稳 9 和敌鲁 26 两处 162 式都解作后人未被记录。书评将详稳末尾列为 341，本项目底本保留 347。这是两种解释之间实质性的竞争，不能把转写规范化后当成新碑证。第九批对 052 的“未录”仍可保留为候选，但不再用词干单独断定 162 一侧为无后。

## 本地复核

按[字形检索说明](../tiles.md)准备依赖和本地 PDF。仓库根目录运行 `/Users/march3rd/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3HONPATH=. python3 tools/atlas_external.py`。24 个文件、109 个 PDF 页面，清单来自 [pages.tsv](../../data/studies/gather/pages.tsv) 与脚本中的来源交集。检索结果写入 local/issue-search.tsv。也可以只用 tiles_scan.py 查询一页。

```sh
/Users/march3rd/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3HONPATH=. python3 tools/tiles_scan.py --pdf local/sources/al420.pdf --first 4 --last 4 --words 295-097-244 146 162-341 --widths 640,850,1128,1500,1990,2640 --run hanIssue
```

在读过结果后选取 P 的两位小数评分至少 1.50 的全部15处，加上同碑另版2处，共17处。按 PDF 显示方向从左上角量点，坐标指向 P。模型可能漏检，未逐字穷尽全部页面。分数只用来排序。图形搜索、电子底本、同碑另刊与独立史料的证据强度不同。

YUN 的例句对照来自 [mkpoli 整理的转写](https://github.com/mkpoli/khitan-input)，otake2018 例12 第2小行第5–8块。原报告未直接核阅，本文另核郑晓光刊本。PDF 和字图不随表发布。
