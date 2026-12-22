# 在本地 PDF 里找契丹小字

手里有一篇只见摹本、没有电子录文的墓志，怎样查里面有没有“父太师之”后面那一块字？本工具把最像的几十处裁在一页上，供人逐一回到原刊读上下文。它也会选出汉字、断笔和邻列拼起来的形状。**无论出现或缺席，都需要读原页。**

[32 组目标字形](../data/studies/finder/classes.tsv) · [检索程序](../tools/kss_finder.py) · [模型参数](../data/studies/finder/weights.tsv) · [已知漏检](../data/studies/finder/anchors.tsv) · [葬地案例](burial.md)

另有[专查丧礼字组的两套 59 类模型](gather.md#读图和复算)。二者使用独立指令和分类表，请勿混用本页的模型编号。

## 只查自己的文件

在仓库根目录执行。测试环境是 Apple Silicon 上的 CPython 3.12.16、PyTorch 2.10.0，使用 CPU。依赖装好后可离线运行。检索过程不发网络请求，无需上传资料，也无需任何模型密钥。

~~~sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-finder.txt
python -m khitan verify
python tools/kss_finder.py --pdf local/my.pdf --first 1 --last 4 --labels 1,2,3 --run mine
~~~

把 `local/my.pdf` 换成自己的文件名。`--first` 与 `--last` 为 PDF 页序，两端都查，省略则查全卷。建议从字头朝上、白底黑字、图版或摹写占大半页的版本开始。找第 119 号原字可试 `--labels 13,14,23`。这些数字是**模型类别**。例如 `13` 寻找单块 119，`14` 寻找 262，`23` 寻找 119-222。只有 32 类，可以从中选，不能直接把任意原字号当标签。单块和多字块的一个部件常被相互误认。

1. 打开 `local/finder/mine/class-02.png`。每格上方是名次、来源、PDF 页与模型类别，下方是中心点和分数。默认每类画前 12 格，`--sheets 36` 可增至 36，`0` 只写表。
2. 打开同目录的 `ranking.tsv`。`source=input` 指自有 PDF。`x,y` 和估计的边长 `size` 都是以所示页面左上为原点的 PDF 点数。回原图放大查看两侧列、前后各数块。特别当心小字跨栏、题签和说明文字。每次扫描另给一个 `--run` 名称，保留旧结果。
3. 先记实际看清的字、残损和位置，再检验猜想。按[新增资料指南](add.md)录入片段。同碑的另一份摹本沿用同一留出组。不要让新来的未核读字组直接进入冻结底本。

## 复查《永宁》一例

按[来源清单](../data/corpus/sources.lock.tsv)取匹配的 `al490.pdf`，放在 `local/sources/`。已有这一份就不用取整组。也可在核实原站条件后运行 `python -m khitan fetch burial --curl`。

~~~sh
python tools/kss_finder.py --ref al490 --labels 2,3 --run yong
python tools/burial_evidence.py YongDetail
~~~

`--ref` 可接一个或多个编号，按[事先选定的页面和缩放宽度](../data/studies/finder/pages.tsv)重跑。只查 `al490` 的 2、3、4 页时，类别 2 排第一的是第 4 页 `(346.12,385.81)`。在 107 页一起排序时，它排第 21。对照 `local/images/burial/YongDetail.png`。这一处 **B** 可以读出，紧随其后的右列两字仍待确认。类别 3 没有找出那个残块。

|类别|要找的形组|不能推断的事|
|---|---|---|
|1|082.1-172-236 和 081-172-236|不能用它决定首字是哪一种|
|2|139-098-151、189-098-151、139-151-098|不能断定三者同字、同义或同词性|
|3|151-069-311-222|残损时可能一个也找不到|
|6|006-205、006-140|006 的另一半要另核，整块也不一定表示山|
|19|343-341 和 342-341|不能仅凭形似判定叠句的语法功能|

## 复跑原来 107 页

`--all` 代表扫描清单中的 23 份资料、107 页。`--labels all` 才是保留全部类别。合计需要 `burial` 组中 12 份、`finder` 组中 10 份、`evidence` 中的 `al302`。可只把所需文件放到 `local/sources/`。以下为选择按组下载时的命令，整组约 188 MB。

~~~sh
python -m khitan fetch burial --curl
python -m khitan fetch finder --curl
python -m khitan fetch evidence --curl
python tools/kss_finder.py --all --labels all --sheets 0 --run corpus
python tools/kss_check.py local/finder/corpus/ranking.tsv
~~~

同一环境下得到 17,120 框，表的 SHA-256 为 `aa71b6c974b577838cfaf73d4cf776efca326104deb19eecf0229b2a9ecc0050`。这恰好是 107 页乘以 32 类、每页每类五框。没有最低可信分数，一张没有契丹字的页面上也会有框。

[核对程序](../tools/kss_check.py)对照 [19 处人工查看过的位置](../data/studies/finder/anchors.tsv)。逐类逐页检查候选中心是否落在指定半径内，取最靠前的全局名次。`-` 表示保留的框中没有。对原模型，19 项中有 17 处附近出现框，2 处漏过。复跑的 `19/19` 只代表连同漏检在内的名次全部重现。这些位置是发现后选的，其中还包括残字。同一个位置附近也可能是别的字。**不能据此估计识别率、召回率或释义的可靠性。**

## 怎样得到排序

灰度反相后将页面缩到清单内的几种宽度。`--pdf` 可指定 `--widths 419,555,720,936,1216` 等宽度，范围 220 到 2048 像素。目标块较小时可试更宽。每种尺寸用七层 3×3 卷积、批归一化和 SiLU，最后做 1×1 分类。每次评分覆盖 37×37 像素，相邻中心相隔 4 像素。网络输出背景和 32 个目标。

设各目标输出减背景为 `d`，排序分数是 `d − 0.65 × (该点最大的 d − d)`。先找每类的局部峰，再把同一类距离小于两框较大边长 0.66 倍的低分框去掉，每页每类至多五个。名次按分数降序，平分按来源编号、页码和页内稳定次序排。分数可为负，不能当作概率。

## 可选的从头训练

仅检索无需这一步。训练需要 [README](../README.md) 的 `extended` 冻结层、`al116`、`al450`、`al456`、`RTref2`，并按[训练输入表](../data/studies/finder/training.tsv)的文件名另备三份字体和一份编号映射表。所有文件均在 `local/sources/`，脚本核对 SHA-256。若源站已换版，请登记差异，勿用新文件替换老摘要。

~~~sh
# 在上一步三组原件到位之后，另取 small 组，并按 training.tsv 准备四个文件
python -m khitan fetch small --curl
python -m khitan rebuild
python tools/kss_train.py --variant original
python tools/kss_train.py --variant all215
python tools/kss_finder.py --all --weights local/finder/all215.tsv --sheets 0 --run alternate
python tools/kss_check.py --variant all215 local/finder/alternate/ranking.tsv
~~~

[训练程序](../tools/kss_train.py)以三份字体和 `RTref2` PDF 299–306 页的原字图拼写简单字块，混入 `al116` 有坐标的排印字块。背景取自 `al116`、`al450`、`al456`。加入位置、宽高、倾斜、粗细、邻字、噪声和模糊的随机变化。用 AdamW 训练 2,400 步，每批 96 个样本。日志中的对错统计仅限正在学习的样本。模型用纯数字 TSV 保存，含 44 个张量、71,748 个数值或计数器。重训写入 `local/finder/` 下与版本同名的 TSV，再次训练同名版本会替换该文件。

|训练设置|参数文件 SHA-256|
|---|---|
|original|`d0d9bda5f60f72ee57a6f81017f018bafcf2d94675671cedafc4b7a12e21c231`|
|all215|`478fe334f90ce538f1d31a65fc2999249feacf928c9211cd7b0626dcb8be4b17`|

**一次意外的对照。** U+18CCA 在底表写作 x460，旧编号为 215。发现时只在五个补录位置用 215。第一次复现时把其余八处也改成 215，背景候选池从 7,782 变为 7,780，种子不变，抽样序列却变了。两个设置都保留了旧合成器遇到没有直接映射的 215 就略过这一笔形的缺点。标签还保留取前 15 个字符的启发式，合成仅画前四原字。对第 4 类、带小数编号及长块应格外谨慎。

|人工检查的字块|原设置|全写成 215|
|---|---:|---:|
|《镇国》的 P|漏过|第 10|
|《耶律贵》的 N|第 135|漏过|
|《永宁》的 B|第 21|第 20|
|《永宁》B 后残块|漏过|漏过|

这次改变会牵动许多训练样本。无法据此认定统一编号提高了表现。两个设置也只用了同一批资料，不能相互充当独立的释读证据。不同 CPU、库版本与计算内核可能带来浮点与排名差异，建议附上环境和实际比对表。
