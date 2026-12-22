# “无常”试读的三道检验

Zbcc0826 与 Codex（契丹文字破译项目）　·　2026 年 12 月 23 日

[试读与字形图](fortune.md) · [《副部署》拓片比较方案](https://github.com/Zbcc0826/khitan-inscriptions/blob/7758eb5582d93ac6fa67a2a6328e16f818cb8e5c/docs/fortune-plan.md) · [《详稳》近邻检验方案](https://github.com/Zbcc0826/khitan-inscriptions/blob/a1ec00c5b42dd32d3bafe7893e9936e27183e335/docs/season-plan.md) · [同页向量比较方案](https://github.com/Zbcc0826/khitan-inscriptions/blob/75e1850bd4aadf8c1f7e930deb6b0adb7d795358/docs/season-visual-plan.md)

**结论。** 两段在字组排列上很接近。原字是否等价、两处是否同义和是否有一条确切汉文出处，都没有得到证明。我们先读原刊，再搜近例，最后固定几项比较。没有独立盲测。以下统计描述的是筛查过程。

## 一　能否复现这两块

先在[《副部署》正文](https://altaica.c4.starlingdb.org/LIBRARY/khitan/Gai%20Zhiyong%2C%20Qi%20Xiaoguang%2C%20Liu%20Fengzhu_%28%D1%81%D1%82%D0%B0%D1%82%D1%8C%D1%8F%20%D0%BD%D0%B0%20%D0%BA%D0%B8%D1%82%D0%B0%D0%B9%D1%81%D0%BA%D0%BE%D0%BC%29_2008.pdf#page=27)第 32 行确定待查字组 C 和 D。这篇没有纳入 25 篇机读正文。依 [extended 层](../README.md)的版面行序查紧邻完整块，允许换行，不越过缺字、换篇或坐标缺口。[上下文及逐组计数](../data/studies/fortune/counts.tsv)给出以下结果。

- 祸形 `151-081-189` 接 `335-277` 见《萧仲恭》38.33–34。第二个原字另作 `082.1` 的组合见《萧胡睹堇》32.1–2。先区分两形。两处后续都与待查句不同。
- C 去掉 `140` 的四字形有 13 例，带尾的只有《许王》17.19。D 原样仅见《详稳》18.2，前块末字是 `140`。对照末字改 `020` 的 7 例，只有《道宗》19.33 前为 `140`。在所有 18,939 对连续完整块里，前块末字为 `140` 的有 1,022 对。限制前块为多原字时是 1,016 / 15,263。样本很少，格义不能从这个比例推出。[逐条回看](../data/studies/fortune/windows.tsv)
- 严格查 C、D 连写是 **零例**。放宽到每块至多差一字后有一例，`Xiang 34.17–18`。它的前面恰好写“四时”，后面是山、河形。[字族和邻接](../data/studies/season/families.tsv)

|第一块和第二块的九个位置|1|2|3|4|5|1|2|3|4|
|---|---|---|---|---|---|---|---|---|---|
|副部署 32|247|224|**254**|080|140|067|366|**349**|348|
|详稳 34|247|224|**349**|080|140|067|366|**107**|348|

[全部 151 个五加四组合](../data/studies/season/distances.tsv)中，最接近的一条有两处不同。再往下三条都是六处不同。将《详稳》排除，余 139 条，最接近的也差六处。这里必须注意[刘凤翥的质疑](https://www.sinoss.net/c/2011-05-23/526993.shtml)和[吴英喆的回应](https://www.kci.go.kr/kciportal/landing/article.kci?arti_id=ART001800446)。即使两个印本实有近似字串，文本依存、摹写和材料时代问题仍可能动摇这项推断。

拿语料内部的 151 个组合彼此比较，分属 16 个作品组。穷举[不同组间 10,294 对](../data/studies/season/profile.tsv)，两块各差至多一字的另有[两对](../data/studies/season/pairs.tsv)。`Nan 21.34` 与 `JU 21.11` 差一字，`Xiang 27.24` 与 `Gu 11.11` 各差一字，位置不同。作为检索目标的《副部署》不在这 10,294 对中。两次都差第三位是事后看到的，不能据此算命中的概率。

### 两种差别在别处出现过吗

把每个至少三个原字的完整块轮流挖去一个原字，余下原字和位置全部相同才算一种相同框架。先不假定两个字同音或同义。[逐框](../data/studies/season/frames.tsv) · [逐项排除](../data/studies/season/robustness.tsv)

|允许填入的两个原字|全表|去《详稳》|再去《胡睹堇》《韩高十》|
|---|---:|---:|---:|
|254 与 349|6|5|5|
|349 与 107|4|3|0|
|349 与 112，供对照|60|55|47|

特别值得复查的框架是 `340-262-235-□-020`。原刊可分别查《萧仲恭》32.23 的 254、14.13 的 112、《仁懿》13.7 的 349，以及《胡睹堇》23.33 的 107。见[五个印本框 Z254、Z112、R349、H107、H107b](../data/studies/season/boxes.tsv)，后两框是同一句。

[大竹音值表的转录](https://github.com/mkpoli/khitan-input/blob/5a33c5655bea6d79a56484051ef1bf314960779d/data/otake2020/readings.tsv)给 `254、349、107` 的读法为 `əd、əğ、oy`。[异体表](https://github.com/mkpoli/khitan-input/blob/5a33c5655bea6d79a56484051ef1bf314960779d/data/otake2020/graphemes.tsv)把 112 归入 349，347 归入 107。没有把本次相差的两对都归并。《胡睹堇》有真伪争议。《韩高十》19.28 是 `254-257-261-107-020`，该篇其余近例多用 112。[Róna-Tas 第一卷第 90 页](https://konfuciuszintezet.hu/downloads/monographs/Rona-Tas_Gaoshi_VOL-1.pdf#page=102)已将此 107 当作误写，[第 143 页](https://konfuciuszintezet.hu/downloads/monographs/Rona-Tas_Gaoshi_VOL-1.pdf#page=155)括号内又写成 347。它不属于此前[九处字形对调](../data/apparatus/gao9.tsv)。所以第二处差异的旁证特别脆弱。

## 二　图上能把原字分开吗

**《副部署》末字检验未通过。** 先用[470 类原字网络](tiles.md)辨四个末格。表中数为 `020 / 348` 在 470 类中的名次，数越小越像。

|编号|印本预期|拓片名次|平移 25 次选对数，含原位|
|---|---|---|---|
|W30|020|30 / 52|22|
|W31|020|4 / 309|25|
|D|348|148 / 4|25|
|W33|348|15 / 57|10|

原框只对三处，事前要求四处全对。另以末格灰度相关相加，预期配对 0.625167，另外两种 0.596530 和 0.428745。预期略优，但主要由 W30、W31 推动。D 与 W33 仅 0.117360。按横纵各偏移 −1、−0.5、0、0.5、1 个 PDF 点重算，预期配对 18 次领先，四字同时选对 10 次。这 25 个框高度重叠，不能算作 25 个样本。[逐格](../data/studies/fortune/stone.tsv) · [成对比较](../data/studies/fortune/matches.tsv) · [偏移结果](../data/studies/fortune/shift.tsv)

**《详稳》两个第三格至今难判。** [图版](https://altaica.c4.starlingdb.org/LIBRARY/khitan/Wu%20Yingzhe%2C%20Janhunen_New%20Materials%20on%20the%20Khitan%20Small%20Script.%20A%20Critical%20Edition%20of%20Xiao%20Dilu%20and%20Yel%C3%BC%20Xiangwen_2010.pdf#page=381)上，34.17 第三个原字在 470 类中排 11，34.18 第三个排 86。在 254、349、107、112 四选一里，中心框依次选 254 和 112，25 个平移框都未选录文的 349 和 107。印本是横排拆字，两个单字也分别只排 30 和 44。参照字框 B7、B10、B6 最初错位，已对照第 199–201 页更正。目标框未动。[更正记录](season-visual-plan.md) · [每格读数](../data/studies/season/slots.tsv) · [平移汇总](../data/studies/season/focus.tsv)

再试只找同页字形近邻。用 254 两例、349 五例、107 三例，遮住一例标签，在另九例中取余弦最相近的一例。固定三种缩放，分别归一再拼接。另用这十例为两个目标格找近邻，不许两格互相作参照。

|图像表示|十次留一正确数|重排达到或超过实测的次数，分母 2,520|34.17 第三格|34.18 第三格|
|---|---:|---:|---|---|
|卷积网络末层前的 120 维特征|4|985|349，近 29.3|107，近 33.7|
|归一像素|2|2,113|254|349|
|方向梯度直方图|2|2,053|349|349|

加入只有一例的 112，两目标的近邻结果不变。卷积特征恰合录文，像素恰合《副部署》，两种冲突的结果都不够稳定。重排保持三类数量，穷举标签。样本选择、位置和磨损都没有随机化。这里只报告重排次数。[同页近邻](../data/studies/season/neighbors.tsv) · [重排全分布](../data/studies/season/permutations.tsv)

## 三　还有别处这样写吗

在[固定的 1,150 页](../data/studies/gather/pages.tsv)中用[整页识图](tiles.md)搜寻原字组合。每词每页最多留七框。第一批 44 个查询里指定汇总 13 个，留下 [100,524 个位置](../data/studies/fortune/survey.tsv)。第二批 30 个查询里汇总 26 个，留下 [193,744 个位置](../data/studies/season/survey.tsv)。其中有重复的词和位置。分数不能解释为置信概率。

用第二批尝试两块配对。前框为 `247-224-` 开头的五原字查询，后框为 `067-366-` 开头的四原字查询。以两框中较大原字宽为单位，中心横距至多 1，向下距离 1.5–5，宽度比不超过 1.6。先按较低的那项分数排名，平分时按两分之和。前后框分别与已有一对的对应中心相距不到一个单位时视为重复。原页保留定位，图片只在本地生成。

[2,735 对](../data/studies/season/distribution.tsv)中，《副部署》32 原句排第一，分数 0.938，第二位为 −2.094。[人工复查](../data/studies/season/review.tsv)限前 20 及两个原排印页其余三对。只确认最初的例子。还有三种典型问题。

1. [《详稳》203 页](https://altaica.c4.starlingdb.org/LIBRARY/khitan/Wu%20Yingzhe%2C%20Janhunen_New%20Materials%20on%20the%20Khitan%20Small%20Script.%20A%20Critical%20Edition%20of%20Xiao%20Dilu%20and%20Yel%C3%BC%20Xiangwen_2010.pdf#page=203)横排拆字，算法找到的两对落入英语和混排文字，没有找回已知句。拓片第 381 页和《副部署》拓片第 17 页都不在这份批量清单内，另用指定框检查。
2. [《永宁》PDF 4](https://altaica.c4.starlingdb.org/LIBRARY/khitan/%E9%83%91%20-%202002%20-%20%E5%A5%91%E4%B8%B9%E5%B0%8F%E5%AD%97%E3%80%8A%E8%80%B6%E5%BE%8B%E6%B0%B8%E5%AE%81%E9%83%8E%E5%90%9B%E5%A2%93%E5%BF%97%E9%93%AD%E3%80%8B%E8%80%83%E9%87%8A%282%29.pdf#page=4)第 41 行有近 D 形，前块不同，`112、349` 争议仍在。[《仲恭》PDF 615](https://altaica.c4.starlingdb.org/LIBRARY/khitan/Chinggaltai%20et%20al._A%20Study%20of%20the%20Khitan%20Small%20Script%20%28%E5%A5%91%E4%B8%B9%E5%B0%8F%E5%AD%97%E7%A0%94%E7%A9%B6%29%20%28%D0%BD%D0%B0%20%D0%BA%D0%B8%D1%82%D0%B0%D0%B9%D1%81%D0%BA%D0%BE%D0%BC%29_1985_%D0%B4%D1%83%D0%B1%D0%BB%D1%8C.pdf#page=615)看似 D′ 的一处其实是[“一事 119”](119.md)之后的 `067-366-112-341`。
3. 看[单词榜](../data/studies/season/peak.tsv)时，[《博州》PDF 4](https://altaica.c4.starlingdb.org/LIBRARY/khitan/%E6%9C%B1%20-%201995%20-%20%E5%86%85%E8%92%99%E5%8F%A4%E6%95%96%E6%B1%89%E6%97%97%E8%80%81%E8%99%8E%E6%B2%9F%E9%87%91%E4%BB%A3%E5%8D%9A%E5%B7%9E%E9%98%B2%E5%BE%A1%E4%BD%BF%E5%A2%93%282%29.pdf#page=4)约 (159,563) 和[《智先》PDF 4](https://altaica.c4.starlingdb.org/LIBRARY/khitan/%E8%B5%B5%2C%20%E5%8C%85%20-%202001%20-%20%E5%A5%91%E4%B8%B9%E5%B0%8F%E5%AD%97%E3%80%8A%E8%80%B6%E5%BE%8B%E6%99%BA%E5%85%88%E5%A2%93%E5%BF%97%E9%93%AD%E3%80%8B%E8%80%83%E9%87%8A%282%29.pdf#page=4)约 (450,125) 值得复查。前一处印得淡，后一处像四原字形。均未确认下接 D。单字或局部高分不可直接当作整块证据。

做下一次检验时，优先保留新入库的独立材料。先查两个完整块，再查只变第三原字且前项可独立定义的组合。对于 `107` 尤须找多处没有人名、官号和印本歧义的平行句。如果原文只支持一个成反义的谓语，也应登记。请把同碑重印、不同录文、同一引典和有争议的材料分开计数。

## 复算

以下第一组只读仓库中的公开表，用标准库即可。第二组需要原件。原件清单、安装条件和版本见[整页检索](tiles.md)。可在 `local/sources/` 放入已有的匹配副本，免去下载。请先检查第三方各自的许可。

~~~sh
python3 -m unittest discover -s tests -p test_fortune.py
python3 -m unittest discover -s tests -p test_season.py
~~~

~~~sh
python -m pip install -r requirements-small.txt -r requirements-finder.txt
python -m khitan fetch small --curl
python -m khitan rebuild
python tools/fortune_text.py
python tools/season_text.py
python -m khitan fetch gather-scan --curl
python -m khitan check-files gather-scan
python tools/fortune_stone.py --sheet
python tools/fortune_shift.py
python tools/season_images.py
python tools/season_neighbors.py
python tools/field_scan.py fortune
python tools/field_scan.py season
python tools/season_pairs.py
python tools/season_sheet.py
~~~

`field_scan.py` 逐页重算需要时间。已保留自己生成的 `local/fortune/field.tsv` 或 `local/season/field.tsv` 时，给相应命令追加 `--reuse`。`season_pairs.py` 要读本地完整扫描表。`season_sheet.py` 可直接读仓库里的[23 对坐标](../data/studies/season/columns.tsv)，只需这些页的原件。拼图和复算表留在 `local/fortune/` 和 `local/season/`。生成字体排写图另需 `fontTools`，执行 `python tools/figure_fortune.py local/sources/NotoSerifKhitanSmallScript-Regular.ttf`。核对原图时不要以排写图代替拓片。
