# 许可、署名与来源边界

## 原创贡献

Zbcc0826 与 Codex（契丹文字破译项目）将本仓库中有权授权的原创代码、研究说明、数据整理成果和测试材料按 [MITNC-1.0](LICENSE) 提供。自定义 SPDX 表达式为 `LicenseRef-MITNC-1.0`。采用 [the-shop/mitnc 的固定提交](https://github.com/the-shop/mitnc/tree/c60939f0d38bcd3368c16680de33d2cf96adb87a)，仅替换版权署名。上游原件 SHA-256 为 `2090f6c6012b88de074e5c60de0a0fcd54bccae4b6250be747ebe0e90c9dfb71`。

本项目不接受 Claude 参与的贡献，详见 [CONTRIBUTING.md](CONTRIBUTING.md)。这是项目对协作方式的要求。标准许可证第 2(c) 节单独说明独立第三方用户选择工具的情形。公开可见性无法阻止未经同意的抓取。不要将本项目称为无条件 MIT 授权。

以下来源各有其权利和引用要求。仓库的许可只作用于贡献者有权授权的部分。对史料本身、个人版本和第三方字表的权利不作统一声明。

## 引用链

|来源|本库怎样使用|保留项|
|---|---|---|
|[Kuba Fracek 的 v5 电子语料](https://github.com/KubaFracek/khitan-small-script-decipherment-lab/tree/ca796d625107bfb524b863544e236cd3df84f915)|只取 19 个单元的行、含缺块序列和重行标记，本地重建。保留 `doc_id` 及电子位置，另列校订。未打包上游 JSON|[作者许可](licenses/KubaFracek-MIT.txt)和[第三方声明](licenses/KubaFracek-NOTICE.md)。上游标明 Wikisource 录文适用 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。注意各子来源异同|
|[mkpoli / khitan-input](https://github.com/mkpoli/khitan-input/tree/5a33c5655bea6d79a56484051ef1bf314960779d)|对读铭文标识、年地和出版记录。本库另整理 470 个码位与编号的对照、异码和版间例外|[作者许可](licenses/mkpoli-MIT.txt)及[原始资料逐项说明](https://github.com/mkpoli/khitan-input/blob/5a33c5655bea6d79a56484051ef1bf314960779d/data/sources.tsv)。Kane、West、大竹、Róna-Tas 等原作另有出处|
|清格尔泰等《契丹小字研究》1985、吴英喆与 Janhunen 2010、吴英喆 2012、彭鞑茹罕 2025、Róna-Tas 2026|页码、版面坐标、印字与索引差异、校订和少量论证片段。完整底本从使用者自己取得的材料在本地重建|`al116`、`al456`、`al450`、`Yeluniangzi`、`RTref1/2` 见[原刊表](data/catalog/sources.tsv)|
|[Wu, Jiruhe & Peng 2017](https://doi.org/10.1556/062.2017.70.2.5)、[N4631](https://www.unicode.org/wg2/docs/n4631%201of5.pdf)、[N5319](https://www.unicode.org/wg2/docs/n5319-KhitanLargeScriptEncoding.pdf)|自行测量 PDF 内的字模、图片索引、位置、哈希及视觉匹配结果。原图和嵌入字体不分发|`WuZhun` 以及 [7 份锁定来源](data/corpus/sources.lock.tsv)，原刊释文、字表及图形权利归原作者与权利人|
|[Andrew West](https://www.babelstone.co.uk/Blog/2012/10/khitan-seals.html)、[井黒忍](https://pub.sgu.ac.jp/~siberia/pdf/2004/2004_04siryou.pdf)、[东洋文库](https://app.toyobunko-lab.jp/assets/takuhon20260107.pdf)、Wikimedia Commons、各原刊及考古机构|本库整理的条目关联、对照、图像指针与缺项|[逐图署名和许可入口](data/catalog/images.tsv)与[逐件引据](data/catalog/links.tsv)。元数据可能更新，使用前回原页核实|

非本库创作的许可声明按原文保留。文献表中的“已核”指整理阶段依据的版本，可能只核过某一页或元数据。下载链接仅供查找，链接存在不代表获准转发。使用者再分发自行恢复的内容前，应分别核查原作和各录文的许可，不可将本仓库许可附加到不相容的第三方材料上。

## 首页字形图

[三处对照图](docs/119.svg)、[葬地三例](docs/burial.svg)、[《耶律奴》对读](docs/nu.svg)和[丧礼七处](docs/gather.svg)用 [Noto Serif Khitan Small Script](https://github.com/google/fonts/tree/main/ofl/notoserifkhitansmallscript) 1.000 排写，© 2022 The Noto Project Authors，见 [SIL Open Font License 1.1](licenses/Noto-OFL.txt)。未分发字体文件。使用者可将匹配的 TTF 交给 [figure_119.py](tools/figure_119.py) 或 [figure_burial.py](tools/figure_burial.py) 复算排版。图中仅为标准字形，原拓位置见[札记](docs/119.md)。

## 小字图像检索

[通用检索](docs/finder.md)与[丧礼句检索](docs/gather.md)训练时在本地使用 [Andrew West 的小字字体](https://www.babelstone.co.uk/Fonts/KhitanSmall.html)、上列 Noto 字体、mkpoli 整理的编号映射和四种研究本的字形或背景。见[版次及下载入口](data/studies/finder/training.tsv)和[原刊记录](data/corpus/sources.lock.tsv)。[按原字检索](docs/tiles.md)用同表的字体与映射，研究本只用 `al116` 和 `RTref2` 训练。丧礼句另列[复核原件](data/studies/gather/inputs.tsv)与[检索增量](data/studies/gather/extra.tsv)。本库发布自训网络的数值参数、算法、分类目标及原件定位。未附字体、裁图片、原页或训练样本库。请按各原站说明取得与使用第三方资料。

## 研究分工

Zbcc0826 发起项目，确定问题、共享范围和协作方式。Codex（契丹文字破译项目）整理数据、编写工具、提出和核验候选。Cursor Grok 协助部分计数和盲测，Gemini 参与候选讨论和反例评议。反馈经可定位材料复核后才进入说明。模型间意见相同不增加例证数。

## 汉字图像和文本的迁移实验

[实验所用 25 项输入](data/studies/shape/inputs.tsv)包括[东洋文库所藏汉文哀册拓本](https://app.toyobunko-lab.jp/s/main/document/8b9403f3-327d-ba5b-603b-e144cfb94626)、在线《全辽文》各卷、OpenCC 字符表、LXGW WenKai TC、Noto CJK、Noto Serif Khitan Small Script、Andrew West 的 BabelStone 大小字字体，以及 mkpoli 整理的 Kane 索引、刘凤翥与王云龙字表及大竹昌巳的小字借词表。机构日文名为東洋文庫。另用 `small` 与 `large` 两组原件。字形与旧释的出处见[方案](docs/shape-plan.md)和[实验记录](docs/shape.md)。本文的排名、排除、人工对位和诊断不能替代原录文与字表。本项的字体、语料全文、图版、训练样本和模型参数留在本地，不随仓库分发。

## 萧太师残石与异拼

[版次表](data/studies/ling/inputs.tsv)锁定大竹昌巳论文、大竹博士论文相关表的第三方转录及所用各印本。图文归原作者及权利人。另参见[各例页码](data/studies/ling/comparisons.tsv)、[扫页清单](data/studies/gather/pages.tsv)及[目录来源](data/catalog/sources.tsv)。本项目公开对位位置、必要的短例、异读与判据。原刊整页、旧字库的字符流、裁片及派生的本地修订表不随仓库分发。模型读数和本项目的修订均不代表原作者的认可。陶金文中的两枚藏印只录来源、元数据和辨认说明。

## 独写原字与四德

[单块排列模型](docs/block.md)另用 `al116` 的三篇标框训练。发布的是自训权重及模型输出的数值、定位和人工复核记录。[四德检验](docs/virtue.md)沿用上面的来源和《全辽文》快照。新列书目与原文页号见[来源表](data/catalog/sources.tsv)和[逐件索引](data/catalog/links.tsv)。短语、出处和不同释读各归原作者。

[祸福、四时对读](docs/fortune.md)沿用以上原件和识图模型。排写图 [fortune.svg](docs/fortune.svg) 按 Noto Serif Khitan Small Script 生成，见 [OFL](licenses/Noto-OFL.txt) 和[排版脚本](tools/figure_fortune.py)。[来源表](data/catalog/sources.tsv)的 `mkCognates、mkSeg、mkVar、mkLoans、mkUses` 指向大竹昌巳研究的第三方转录。`ShuCai、Sun6、ChenWX22` 仅为汉文比较材料。两组[检验](docs/season.md)的数字、图像框、表述和假说是本项目成果。相同旧说、书影、目录、原文及字体权利按原来源处理。

[“诸事”断词](docs/affairs.md)沿用上述原刊、字表及字体。另核即实 1991 的《乣邻墓志》校抄本、陈乃雄与杨杰 1999、石金民与于泽民 2001、刘凤翥与清格勒 2003、丰田五郎及大竹昌巳、武内康则的研究。[原刊索引](data/catalog/sources.tsv)对应 al302、al262、al408、al350、Toyoda15、al610、al644。字距、位置、模型输出、人工核查说明和对读假说由本项目整理。示意图 [affairs.svg](docs/affairs.svg) 按 [Noto 字形](licenses/Noto-OFL.txt) 由[脚本](tools/figure_affairs.py)排写。原图和完整录文不随本次发布。

[异体与末格检验](docs/er.md)另对照 Róna-Tas 2017 年[元音研究](https://doi.org/10.1556/062.2017.70.2.2)（al194）和 2026 年两卷书，沿用 al116、al408、al450 的图版、位置和字形标识。新增的比较、检验和模型输出属本项目。异体说及词表读法归原作者。
