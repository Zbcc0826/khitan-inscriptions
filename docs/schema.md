# 数据字典与版本

## 目录与证据

221 是条目数。统计独立实物时请检查 relations.tsv 的关系类型，再结合题盖、分目和出土地核定。同物待定的条目应报告合并前后的计数。

原始共享表采用 UTF-8、制表符分隔和 LF。用 `csv.DictReader(stream, delimiter="\t")` 读取。编号、年份、格次和字组须保留前导零，禁止交给电子表格自动转日期。SQLite 从这些表生成，多数导入字段为 TEXT，按数值排序时使用 `CAST`。

|位置|检索键及含义|
|---|---|
|[items](../data/catalog/items.tsv)|`id` 为实物、分目或对照条目 ID。`script` 分小字、大字、待分、辨伪、汉文。`parent` 指上层条目。`aliases` 保留异名。`docs` 是对应的小字单元列表，可能为空|
|[relations](../data/catalog/relations.tsv)|`a, b, relation` 记录分目、疑同物和对照，关系的证据强弱有别|
|[sources](../data/catalog/sources.tsv)|`id` 用于跨表引用。`pages` 为文件页数。`sha256` 是整理时核过的文件摘要。`duplicate` 指同一文件的在先记录，空白不保证不同材料。`access` 为整理时能查到的形式|
|[links](../data/catalog/links.tsv)|`key → items.id`，`ref → sources.id`，`role` 是引据用途。`start/end` 为从 1 起的 PDF 页，闭区间。空页码只支持书目级关联。`pdf` 为便于阅读的说明|
|[images](../data/catalog/images.tsv)|`key → items.id`，`image` 是图像 ID。`source` 为出处页，`download` 为原站当时文件地址。`width/height`、`sha256` 协助识别复本。六件只通过本表定位|
|[missing](../data/catalog/missing.tsv)|`gaps` 表示本次未取得或未确认的内容。不可据此认定从未发表|
|[documents](../data/corpus/documents.tsv)|`doc` 为分析单元。`key` 关联目录。`holdout` 为留出分组。`original_id` 关联上游 v5。`slots/full/signs` 取最新的 extended 层|
|[changes](../data/apparatus/changes.tsv)|主键 `doc + line + slot`。`before/after` 是整块原字号，空的 before 只用于追加。`ref, page, rect` 指证据。`word_table, index_ids` 保留另两表位置。`top1` 仅在 restore 记录中区分子集|
|[printed_positions](../data/apparatus/printed_positions.tsv)|1985 年排印本 8,514 处正文框。方框可含不可认字，不能直接充当可读数|
|[pair_audit](../data/apparatus/pair_audit.tsv)|174／175 审核含 154 处改动、39 处当时未校全的位置和 14 处对照。之后的层可能补出旧空位。`figure` 关联证据编号|
|[大字对齐](../data/apparatus/zhun/zchosen.tsv)|`addr` 指原印位置或拟补间隙。`line,pos` 指含三处拟补的对齐次序。`old` 是字表 A 的近形号。`grade=?` 仍为空位|

`items.image/printed` 含图版或成段录文的证据标记，局部及摹本可能计入。`photo_count` 只统计独立图像著录。`study_checked` 表示整理时核到专题资料。`frozen_slots` 沿用 21,079 位的早期小字层。`date_count`、`other`、`CWJ_photo`、`CWJ_text`、`West`、`WG` 等是旧目录对照或摘要，细查须回原刊。公开版不提供原书全文检索。

## 小字的七个版本

|层|位置|完整块|构造|
|---|---:|---:|---|
|raw|21,079|17,847|v5 的 19 个文本单元，另取吴本五个单元和娘子志。已排除重录|
|gao|21,079|17,847|只改韩高十九处。用于重放最早的缺字实验|
|pair|21,079|17,847|在 raw 上共改 154 处，包含前九处|
|base|21,079|17,845|屏蔽 `Xing 8.21`、`Xu 23.4` 两处。位置保留作屏障|
|top1|21,079|19,429|base 加 1,584 处首选补录和 8 处改校，作为较保守的比较层|
|full|21,079|19,851|base 加 2,006 处补录和 8 处改校。双叠实验主层|
|extended|21,234|19,977|full 加 126 处可读行末块、28 个保留空位和 `Xu 62.12` 一个序号断点。119 实验用此层|

2,325 条记录是操作总数。屏蔽和保留空位也在其中。两种待核资料另见[表外位置](../data/apparatus/open_positions.tsv)和[分歧](../data/apparatus/reading_disputes.tsv)。`Xing 8.21` 及 `Xu 62.12` 没有可裁的独立印字框。

[各版 SHA-256](../data/corpus/snapshots.tsv) 按文本单元固定顺序，单元内依行和块序，每格取 `doc TAB line TAB slot TAB token LF` 的 UTF-8 字节。实验的首选层不随用户 additions 改变。`data/corpus/sources.lock.tsv` 核验上游版次，根目录 `SHA256SUMS` 核验公开输入，二者用途不同。

### 坐标与字符

小字的 `line` 是电子行，`slot` 为本行从 1 起的块号，包含缺块。`edition` 在 cells 内表示原版行。宣懿去掉电子第 2 行后，电子 3 起原版行减 1。`box` 采用 PyMuPDF 页序及左上为原点的 `x0,y0,x1,y1` 点值。一些框只圈住目标原字。大字拓片对齐使用[另外一套像素坐标](vision.md)。

`num` 用 `-` 分隔块内原字。`token` 是 Unicode 线性串，不含二维排版控制字符。`□` 和 `※` 使整块 `ok=0`。号表以 Róna-Tas 对应关系为基础，其余用 x 加提案序号。1985 原书的 215 在库内按 x460 查询。已保留字组表及原字索引的原始写法。U+18BE1 对 174，U+18BE2 对 175。不要从旧的私用码按偏移量批量推断。

`work/holdout` 指留出组。Dao 与 Xuan、KC 与 KL、PC 与 PU、A 与 B 各合一组。吴本 HU 与 v5 Hu 指同一志，当前取 Hu。皇家哀册有共用套语，检验 119 时还要额外合并道宗与仁懿作为一种文体来源。大字 `Zhun` 独立统计。

### SQL 例子

执行 `python3 -m khitan build --layer extended` 后可用系统 SQLite 或 Python 的 `sqlite3`。去掉层参数编公众版也能运行第一和第三条。详情见 [database.py](../khitan/database.py)。

~~~sql
SELECT source_id, role, pages, url FROM bibliography WHERE item='sm23';

SELECT num, count(*) AS n, count(DISTINCT holdout) AS groups_seen
FROM corpus
WHERE script='small' AND scope='reference' AND ok=1
GROUP BY num ORDER BY n DESC LIMIT 20;

SELECT doc, line, slot, before, after, page, rect
FROM changes WHERE action='gao9'
ORDER BY CAST(line AS INTEGER), CAST(slot AS INTEGER);
~~~

`units` 按 doc 存版本、出处、范围和留出组。`cells` 以 doc、line、slot 为主键。`corpus` 合并两者。`documents` 保留冻结版信息，无论本次是否加载完整语料。`metadata.small_layer` 的实际取法为 `SELECT value FROM metadata WHERE name='small_layer'`。大字 `ok=1` 表示较可靠的字形对齐，小字 `ok=1` 只表示完整编码。数据库中 `status` 的意义依页别和来源而异，不能混成统一的释读概率。

### 葬地与字形检索

以下表在公开版也可查询。[葬地札记](burial.md)给出窗口定义，[图像检索指南](finder.md)解释分数与复跑。

|SQLite 表名|字段和用途|
|---|---|
|`burial_reference`|`at` 为 25 个电子层窗口的起点，`v_at` 是 V 的印本行次，跨行保留。`mountain` 和 `close` 分别是近山块和后项位置|
|`burial_external`|`item` 关联目录。八篇表外读图记录。`near` 可能是原字号、`none` 或 `unclear`，`follow` 为 `yes/no/unknown`|
|`burial_related`|`set` 与 `key` 分别指来源集和该表中的起点或条目 ID。相同 `cluster` 是根据刊载的亲属关系另合并的组，仅用于这次重算|
|`burial_locations`|`id` 表示裁图位置。`ref`、`page` 指原刊和 PDF 页，`rect` 是四个点值，`ccw` 为逆时针转角|
|`finder_classes`|`label` 是模型类别。`codes` 列出对应字形，空格分隔多个候选，0 包括背景|
|`finder_pages`|`id` 关联来源编号，`page` 从 1 起。`widths` 以逗号分隔，单位为像素|
|`finder_anchors`|`id` 关联裁图位置。`x,y,radius` 是人工核对点和半径。两套训练的 `original,all215` 为每类全局名次，`-` 表示未在半径内找到|

~~~sql
SELECT a.item, a.label, b.what, a.source, a.page, a.original, a.all215
FROM finder_anchors AS a JOIN burial_locations AS b ON a.id=b.id
WHERE a.original='-' OR a.all215='-';
~~~

单独的权重、逐框分数、书影和本地训练输入均未写入 SQLite。

### 《耶律奴》语序与图像比对

[《奴》续考](nu.md)用第 4 行作表外个案，`nu_frames` 全部取自 25 单元，不能从该表查得《奴》全文。

|SQLite 表名|复查要点|
|---|---|
|`nu_frames`|按 `at` 定位。`kind` 表示 A、B、T、裸写墓字两类 M 与 M2、称衔字形或方位字形。`left_class` 只看紧邻前一块。`n_left,n_right` 最多 5、4 块，`prior_mountain` 向前，`next_mountain,next_direction,next_grave` 向后。墓允许同一开头带格尾。`close,close40` 向后最多 22、40 块内以 `186-149-051` 起首的位置。各偏移从 1 起，以空格隔开，空值为未见。`n40` 记可见窗长，`unclear4` 为后四块中含缺记的块数|
|`nu_windows`|`id` 标记 19 个行内字块和 14 个比对框。`ref,page,rect` 对应 PDF 及坐标。`compare` 是要检验的第 4 行块次。`Nu4pA` 这类代号中的 p 表示 PDF 页内另取的相似字，不是第 4 行|
|`nu_within`|`top,runner` 为原框的前两名，`score,second` 为相似度。`rank` 为指定位置名次，`wins/tries` 是移动截框后该位置获第一的次数与比较总数|
|`nu_halves`|`split` 是左右分界的横坐标，单位 PDF 点。`Nu4` 对应 `Nu4_10`|
|`nu_font_scores`|`first,second,third` 是限定双原字词表后的头三名。`rank_M` 为 `133-018` 的名次。`left_133,right_018` 是不限配对、分半查询各原字时的名次|

### 字形、词义与大字“京”形

[图像实验](shape.md)先比较有旧释的字，然后才找可疑位置。[爵号异读](jing.md)只提出一个具体判断供考辨。

|表前缀|表及复核要点|
|---|---|
|`jing_`|`witnesses` 记页码和证据用途。`signtest` 把行中的目标位置与各列实物、字模比较。`signctrl` 用相同的六个位置做扰动，`recut` 另切全碑，`hits` 有零时不计完全定位。|
|`shape_` 原件|`inputs` 是 `shape` 组文件及摘要，`labels` 只留 D、X 的列内对位索引与异文。`historical` 是拓片各字位识别数，`new_n` 指微调拓片无对应汉字的测试位数。|
|`shape_` 单项|`single`、`hmap`、`learn` 和对应的 `_statistics` 有各题和汇总。S 小字、L 大字、Z 凖志、C 同目标的汉字、H 另外的汉字。`scene` 为语料范围，`mode` 为方法或拿掉目标的设置，`rank` 为组内平均名次，`open_rank` 为大候选库中的平均名次，1 最高。`pairs` 为成对比较。`loans` 的 `number` 和 `first` 对应 2004 年字表转录编号，`loan_statistics` 保留重复答案集合和并列。|
|`shape_` 词组|`phrases` 与 `phrase_statistics` 为小字的诊断，`K` 是按临时译签合成的串。`month` 含乱序和原词形。`zhunSearch` 是按 A 号汇总后的汉字近邻，`zhun_terms` 是指定位置的排名，`zhun_scout` 是各组取分最高的窗口，`term_controls` 中 `replace_left/right` 的 `rank` 为替换后名次中位数，`cases` 为替换数，`first` 和 `top5` 为其中命中数。|

表中的短横表示没有对应计算。名次、字数等数值列在 SQLite 编译时按文字保存，排序前请显式转换类型。
## 葬礼中到场者

各表见[丧礼句复核指南](gather.md)所引数据。SQLite 前缀为 `gather_`。两套权重只按文件分发。

|表|内容|
|---|---|
|`inputs`、`extra`|前者是复核图与论证原件，后者是复跑全部页面需要的增量。`name` 为本地文件名，与目录 `id` 关联。|
|`locations`、`predictions`、`external`|`views` 存一个或多个区域号。`predictions` 按原字全中计，未决保留空值。`external` 与 `burial_external` 共用篇次，`gap` 为后面到指定块之间的块数。紧排另记 `layout`。|
|`observations`、`frames`、`controls`|`at` 为版本行及行内位。`n_dist`、`close_dist` 为此后十二块内到 N 与“闭”形的正距离，留空表未见。`between` 为空位时写 ∅。`controls` 给各分组中 W、左近 K、右接 R、交集的计数。|
|`pages`、`recheck`、`discovery_classes`、`classes`|前两表列出两轮页序及横向扫描宽度，后两表依次定义两轮类别。不要跨轮比较相同标签号。|
|`anchors`、`scores`|`view` 接 `locations.id`。区域中心 `x,y` 和半径 `r` 均为 PDF 点。每个指定标签取圆内保留下来的最高分。未检出为空。|
|`discovery_DW`、`recheck_DW`、`recheck_QW`、`review`|`direction` 为垂直或水平，`s1,s2` 是检测分数。`review.series` 加从 1 起算的数据行号指回首三表，`view` 为短横线时是应剔除的误报。|
|`pieces`、`rankings`、`whole`|字块框的 `code` 是待检验的对应，不是标注真值。`check`、`query` 分别为拆开与整块比时要查的字组。`wins` 是不同切法中排第一的次数。`seen` 是整块候选库中该词的例数，没有时名次留空。`H_better` 是 `340-127` 优于 `*-327-073` 的配对数，`H_vs_X` 只与 `340-327-073` 比。`ext_rank` 为所有该字尾写法中最佳名次。|

## 原字模型和整页检索

见[操作与判分](tiles.md)。`data/studies/tiles/` 下除两份权重外均编入数据库。键 `doc,line,slot` 按 `extended` 的 `doc,edition,slot`，行号指对应底表的排印行。查询内用连字符连接原字编号。

|表|记录内容|
|---|---|
|`tiles_hold`|`length,guess` 为已知、估计的个数。`word_seen` 表示训练三篇曾有同一块。`seen` 每位一原字，0 为训练三篇正文未见。`ranks` 是在给定个数下依次取得的名次，`auto_ok` 为自估长度整块正确标记|
|`tiles_hold_scores`|`doc,slice` 汇总。`known_ok` 为给定个数整块正确数。`unseen_sign` 行的块数指含稀见原字的块，`signs,top,top5` 只计这些未见过的原字位置|
|`tiles_samples`|`ref,page` 为复核的十页，关联 `sources.id` 与从 1 起的 PDF 页码|
|`tiles_anchors`|每一行对应一个查询。`x,y,radius` 单位为 PDF 点。`position` 为例号，可跨版重复。`rank` 是页内同词名次或缺失标记 `-`|
|`tiles_search`|留出三篇中目标字块在本页的 `rank,score`。`controls` 是其他等长词的查询个数，`ctrl1,ctrl7` 记录这些词误碰同一目标框的次数|
|`tiles_cuts`|`length` 为 0 全部、1 独字、2 二字、3 三字及以上。`minimum` 为分数下限或 `all`，`limit` 为每页同词名次上限。`targets,windows,matched` 为参考位置数、返回框数和命中数。`no_label` 为该页三篇范围内无对应完整块时的返回框数|

## 萧太师、称名和“汉儿的”

`ling_inputs` 锁定校对论文与转录文件。`ling_comparisons` 以 `key` 定位引例，`item` 指目录，`ref` 指来源。`dependency` 相同的引例不能当成两件实物。`pdf` 是从 1 开始的 PDF 页，矩形从左上角起算。`ling_windows` 保留整块边界，`at/end` 是起讫版面行、块。`n` 是本次用到的块数。

- `ling_pairs` 的 `row` 是含表头的上游实体行号。`assigned` 是转录表给后块的读音，`right_form` 是原刊右词的读音。局部字形代码 `x` 接六位摘要，只在此校勘表用作对位，不能当作通行原字号。
- `ling_alignment` 把 OS39 的 `line/slot` 对到旧录 `ling_line/first/last`。`font_slots` 是原 PDF 字库的局部编码，没有 Unicode 语义。`proposal` 单独保存新本原字读法。
- `ling_endings` 的 `rect` 依次是左、上、右、下，`scale` 为栅格化倍率。`printed` 是倒数第二和末位的读数，`ling_rank` 按 `id` 相连，`rank1/rank2` 为两个读数各自的名次。
- `ling_suffixes` 保留电子表的原读、原分块与后词。`ling_witnesses` 保存另三处引例及纸本读法，`base` 缺时从 `form` 补作对照。`ling_agreement` 只对后词同形且不同 `item` 的位置配对。
- `ling_frames` 和 `ling_review` 的联合键是 `ref/page/word/n`。`word` 是查询式，`n` 是页内排名。`where` 为定位提示，不能代替主表的行列号。`category` 中 `test` 才是可判新例。本次没有此类行。`after` 中的 `other` 指已排除四种指定后项，空白表示不作后词判定。

## 单块重排和四德检验

位置以 PDF 点计，左上为原点，页码从 1 起。每个表可在 `data/studies/` 下按表名前缀和文件名找到，权重表除外，数据库不收录权重。

|表|说明|
|---|---|
|`block_dev`、`block_test`、`block_scores`|[单原字检验](block.md)。`logit` 为邻域网络输出，`combined` 为合分。`target` 只记命中参考框的位置号，同篇同位置只计首个。`ap` 为平均精度，`all_at` 是收齐需翻看的框数。|
|`block_field`、`block_first`|`before`、`after` 是对 119 的两次全体排序，`first` 为选看的子表，`ref,page,n` 对应原件、PDF 页和页内候选号。|
|`block_lateral`、`block_sides`、`block_ink`、`block_readings`|`ink` 为两侧墨量大者，未量留空。`penalty` 为乘数。`rule,position` 为另一次排名的规则和次序。`key,location,kind,note` 为目录号、定位、人工分类及说明。|
|`virtue_windows`、`virtue_chinese`、`virtue_counts`|[四德](virtue.md)的相邻两块与汉文对照。`at` 按小字版次行号和列内次序。`vol,piece,span,char` 依次为卷、篇、连续汉字段和段中字位。`family` 标家族复用，`control` 标世系表。`excluded` 单列留出的两篇哀册。|
|`virtue_pairs`|`family` 区分三种相邻查询，`left,n1,x,y,b` 和 `right,n2,xx,yy,bb` 为两组候选的编号串、原排名、中心与估计原字大小。`rank` 为页内同类排名。|
|`virtue_terms`、`virtue_survey`、`virtue_peak`、`virtue_review`|`top` 留空仅参与计算，0 保留正分，正整数保留全库前若干。`windows` 为每页返回的框数。按 `word,rank` 接人工记录，`group` 相同按同一处计。`class=longer` 表示还有尾原字。|

## 祸福、四时与无常

[试读和旧释](fortune.md)与[复算方法](season.md)分开。以下两组在公开 SQLite 中分别加 `fortune_` 和 `season_` 前缀。页码从 1 数起，图像框为左上原点的 PDF 点数，行号和字块序用 `at`。`UMR` 是另查的排印本，未并入机读正文。

|表|怎样读|
|---|---|
|`fortune_boxes`、`fortune_stone`|按 `id` 关联。`layer` 为拓片或排印，`slot` 从 1 起。`expected` 是读图前采用的原字号，`rank` 是在网络 470 类中的序位。|
|`fortune_matches`、`fortune_shift`|`pairing` 指四处组成两对的三种办法。`dx,dy` 在前表是相关比较的像素偏移，在后表是裁框移动的 PDF 点。后表四个代号列为 348 名次减 020 名次，正数偏向 020。|
|`fortune_windows`、`fortune_counts`|按 `tags` 标出可能重叠的词形集合。`AB` 要求相邻，A1、A2、A3 区分 081、082.1、082。D 在计数表里包含词干和所有词尾，W30、W33 专指 020、348 结尾。`C_tail` 含各种加尾，当前只见 140。|
|`season_distances`、`season_totals`|所有五原字块紧接四原字块的例子。`dc,dd` 对《副部署》逐位比较，`different` 是两列之和。`sample` 区分剔除《详稳》前后。|
|`season_profile`、`season_pairs`|全语料内不同 `group` 两两比较。后表仅列每块差别至多一个原字的对。`same_pos` 要求两处都有差异且位置相同。|
|`season_frames`、`season_robustness`、`season_families`|星号处可填的原字及位置，按有无排除项计相同框架种数。`with_target` 表示至少有一条目标框架。另列两词族和“四时”近邻。|
|`season_boxes`、`season_slots`、`season_focus`|`slot` 是指定对照原字的位置。`pick` 在四个原字中比较，`rank` 仍指 470 类。拓片每个目标格平移 25 次含原位。印本只有原位。|
|`season_neighbors`、`season_permutations`|`neighbor`、`pick` 为参照框及标签。带 4 的列另含 112 一例。`as_good` 是同等或更佳的重排数。|
|两组的 `terms`、`survey`、`peak`|查询清单的 `top` 为空时参与检索但不生成汇总。`survey` 为每词每页保留的候选框数，`peak` 为每词汇总排序，`rank` 是跨页名次，`n` 是页内名次。|
|`season_columns`、`season_distribution`、`season_review`|前二十及两排印页全部候选。`c_` 和 `d_` 指两块的查询、中心、尺寸和分数。`ge3` 表示两块较低分至少为 −3，以此类推。`rank` 连接人工复核，未判为新见证的行不能算确认命中。|

## 大小字“诸事”与字距

[释读](affairs.md)和[测量方法](spacing.md)对应 27 张 `affairs_` 表。数据库名称在 [database.py](../khitan/database.py) 登记，文件见[大字与小字对照表](../data/studies/affairs/bridge.tsv)。原字和位置以文本存储，依数值排序请显式转换。`at` 为版次行位，不可按浮点数解析。

|文件名去掉 .tsv|用途|
|---|---|
|large、bridge、windows、preceding|凖志相关印字的所有邻位、两种文字的整块检索、冻结小字上下文及前置修饰语用例。前缀和独立整块分开统计。|
|tails、sensitivity、alternatives|词干后恰好两字的结尾，改变对照词干或排除作品组，末字或近形的替换。`noninitial` 为长度至少二且以所列原字结束，`fourth` 只收恰好四原字的完整块。|
|lengths|按完整多字块的原字数分组。`total、all341` 计全部及末字 341。`before254` 计倒数第二字为 254，`types、works` 计该子集的字形序列数与作品组数。`end341、end269、end252` 只计该子集。`endings` 列全部末字及次数，`examples` 按位置列末字，`all` 汇总各长度。|
|terms、survey、peak、review|扫描词表、20 个查询逐页留存数、前列识别结果、长短形各前 20 处人工复查。`x,y,size` 为 PDF 点，中心和原字尺度。|
|cuts、frames、slots|手选区域、上下文和核对材料、在原裁框及周围 24 种裁法下的分类排名。`trial` 只是待检编号。|
|boxes、lines|核图框、原刊横线。页码从 1 起，框为 PDF 左上原点的 x0,y0,x1,y1。|
|er_pairs、er_tails|[269 与 341](er.md)的逐处替换和字头交集。`elsewhere、works、examples` 排除原位置所在作品组。`held` 排除 Xu 和 KL 两组。|
|er_hold、er_nu|前表是三篇留出的全部 3,187 处，后表是《奴》同页五处。`top、first5` 为中央框，`top269` 等为 25 次平移各编号的首选次数。`reference` 按底表，六个关注编号以外的写为 `other`。|
|gaps、calibration、segments、boundaries、repeats|印本紧排宽排与拓片间距，分行次序一致率，全碑候选窗口，指定起点比较，重复三字串的成对结果。净空及中心距单位为像素。|
|blanks、stability、held|135 组参数每处得分、按目标行外的排空排序、逐行再留出。`test2` 为成对比较分数的两倍，除以两倍 `test_pairs` 得该行得分。|
|visual、split、neighbors|近形排名、二对七的全部划分、不同最低例数下相互选中的数量。`ink` 为拓片，`print` 为印字。|

另有 `shape_filter` 与 `shape_filter_counts`，详见[字形筛选](filter.md)。试查正文行号、重复来源与未通过项可用以下 SQL。

~~~sql
SELECT test, large, "at", small, small_n, examples FROM affairs_bridge;
SELECT "at", n, series, score, better, tied, windows
FROM affairs_boundaries WHERE method='net' ORDER BY "at", CAST(n AS INTEGER);
SELECT id, top, COUNT(*) AS votes
FROM affairs_slots WHERE id IN ('Nu','Nu24') AND slot='4'
GROUP BY id, top;
~~~
