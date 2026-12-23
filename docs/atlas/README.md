# 契丹碑志逐行对读

[下载离线阅读器](https://github.com/Zbcc0826/khitan-inscriptions/raw/refs/heads/main/docs/atlas/reader.html) · [篇目索引](index.csv) · [逐行表](lines.csv) · [逐位表](positions.csv)

从《耶律玦墓志》21 行开始，先看两组封赐数字。再搜“病”，比较玦志 28 行和《萧查剌相公墓志》节录 11 行。两行都以日期接病，后文不同，单凭这两个字块推不出去世日期。

**范围**　25 个小字录文单元共 675 行、21,234 位。另列《耶律凖墓志》大字原印 36 行、1,430 位。盖、正文和节录分开列，不能据此计算独立碑数。凖志用原印字次，三处拟补见[校录说明](../vision.md)，不挤入原字次。

|层次|行数|能据此做什么|
|---|---:|---|
|史传对读|8|对照玦志节译、原文位置、传记和竞争解释|
|片段研判|36|检查指定片段的语义或结构。开城镜铭只标叠写，未猜词义|
|词组索引|562|寻找同形字块和可能的话题，不能当通顺译文|
|待释|105|查看位置、外篇平行处及本地字形|

## 从 GitHub 下载的代码怎样加载本地字形图

1. 下载上面的阅读器，或从仓库 Code → Download ZIP 解压后打开 `docs/atlas/reader.html`。用浏览器在本机打开，不在 GitHub 源码页操作。默认显示 44 行研判。点「显示全部」看 711 行。
2. 有配套私有压缩包时，先解压。点「加载本地字形包」，选择 **atlas-glyphs.json**。文件不必移入仓库，不要选 ZIP、PDF 或字体。无需安装 Python 或启动服务器。
3. 看到「已加载 22664 位」后，搜 `JU.21`，点第一块。应显示 `JU.21.1`、al450 p.191 和编号 162-236-361。搜 `295-018` 可看同形位置所在行。点大字时显示附录内部代号，不能当 Unicode。
4. 页面在内存中读文件，禁止联网请求。卸载或刷新后需重新选取。若版本不合，请配套使用同一提交生成的阅读器和 JSON。校验的是格式、语料标识、全部位置和图像引用，不验证文件作者。只打开可信文件。

**图像边界**　14,854 个位置取自书刊排印框，7,810 个位置使用 Noto Serif Khitan Small Script 重排。都不是原石拓片。原印与校订编号可能有异，早期索引整行框不用作单字图。重排按两字一排、奇数末字居中，空方框表示残缺，带斜线的方框表示未编码。相同图像共用一份 PNG。图包和完整第三方录文不随仓库分发，遵守[来源与许可](../../NOTICE.md)。

## 读法与反证

- 地址为篇号、库内行、行内位，从 1 开始。版本行另列。组义在每个组员位置都显示，连读只取一次。省略号表示未释或跳读，问号表示待核。未释和残缺都留位。提示数量不等于准确率。
- 先查[逐行表](lines.csv)的依据列，再查[逐位表](positions.csv)。从每位向右最多比八个完整块，限本行，排除相同 work，只报能在外组复现的最长前缀、外组数和前三组起点。重行、合葬关联及共用套语仍可能造成相关。大字只收一篇，外组数为零。
- “JU 类比”按玦志人工组读抽取一部分词形，在其他行逐位取最长匹配。“形义基准”取自[单字对照题](../../data/studies/shape/single.tsv)的参考答案。自动标签仅检索相同写法，没有自动判读词性、异义和人名。人工范围与逐块切分可以不同。已参看对方截图，不能称为盲测。
- JU 取吴英喆 2012 排印本及旁注，页码见[坐标](../../data/corpus/wu_positions.tsv)。对读[《辽史》卷九十一](https://zh.wikisource.org/wiki/遼史/卷91)和[《耶律玦契丹小字墓志考略》](https://www.sohu.com/a/154704606_99939334)。世次、封赐和病卒已有前说，考略与碑文不能算两份独立证明。JU 共 2550 位，无法直接复算另一表按 2299 块给出的百分比。
- 295-018 在 JU 21.29、21.35、23.7、23.10 后接数词，Nan 1.39 也接二千。Hu 23.13、26.7 不依此模式。暂不固定译成户、食或实封。JU 21.34 与 21.12 同形，一处据语境拟作实封标记，另一处可读迁。
- 研究代号见[119](../119.md)、[gather](../gather.md)、[burial](../burial.md)、[fortune](../fortune.md)、[affairs](../affairs.md)。真伪及版次回查[目录](../../data/catalog/)和[篇目](../../data/corpus/documents.tsv)。

## 复跑与增补

在项目根目录按[重建指南](../../README.md#恢复完整小字语料并复跑检验)生成 extended 层。只有本地出图需要 Pillow 和额外原件。在 local/sources/ 放入[锁定清单](../../data/corpus/sources.lock.tsv)中的 al116、al450、Yeluniangzi、RTref1、WuZhun，以及[字体](https://raw.githubusercontent.com/google/fonts/main/ofl/notoserifkhitansmallscript/NotoSerifKhitanSmallScript-Regular.ttf)。校验值见[字体清单](../../data/studies/shape/inputs.tsv)。

~~~sh
python tools/atlas.py
python -m unittest discover -s tests -p test_atlas.py
python -m pip install Pillow
python tools/atlas_pack.py
~~~

最后一步在 local/ 写入 atlas-glyphs.json。不要提交此文件。录文摘要在 tools/atlas_source.py 计算。增补语义可在 tools/atlas.py 的 special 加定位、范围、试读、出处和反例，或为整行添加研判。JU 手工组读在 tools/atlas_ju.py。不要把句义复制给单字。换底本时先重校地址及固定断言，再配对生成新表和本地图包。原版表不覆盖本地新增语料。

Zbcc0826 与 Codex（契丹文字破译项目）
