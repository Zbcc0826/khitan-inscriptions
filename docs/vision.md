# 回到印字和拓片

## 看一个位置

查 `evidence` 不需要 PDF。若需核图，准备[锁定的来源](../data/corpus/sources.lock.tsv)。`small` 是小字重建用的三份，`evidence` 另含四份参考印本，`large` 为《耶律凖墓志》和两套提案的七份 PDF。下载受阻时可用已有副本，按 `name` 命名并校验摘要。以下用仓库根目录的 Python 3.12 虚拟环境。

~~~sh
python -m pip install -r requirements-small.txt
python -m khitan build
python -m khitan fetch evidence --curl
python -m khitan check-files evidence
python -m khitan --pretty evidence Gao 15 15
python -m khitan render Gao 15 15 --zoom 8
python -m khitan render Dao 30 32
python -m khitan fetch small --curl
python -m khitan render Ye 9 29 --zoom 8
~~~

输出都在 `local/images/`。渲染以原印目标框外加少量边距，有时只框块中的一个字。`Gao` 采用卷一线性印字，`Dao` 采用 1985 年竖排本，`Ye` 采用 2025 年论文。三个版本不能互换。`render` 不自动转向没有实测框的拓片，缺框时查 `references` 和书目。图像放大不能恢复缺失笔画。

## 大字字形匹配和对齐

~~~sh
python tools/zhun_check.py
python -m pip install -r requirements-vision.txt
python -m khitan fetch large --curl
python -m khitan check-files large
python tools/zhun_extract.py
python tools/zhun_vision.py
python tools/zhun_blind.py
~~~

第一条只用标准库核表。其余命令重建个人图像缓存，读取本地 PDF。可给提取脚本传入另一个原件目录。不要使用 `-O`。计算结果和中间图像只进入 `local/zhun/`，不含可自由再分发的承诺。

1. **提取。** [2017 年原刊](https://real.mtak.hu/56023/1/062.2017.70.2.5.pdf#page=28) 的 PDF 第 28 至 33 页里，1,394 个位置由字体记录，36 个位置由图片记录。分行合并续写后有 1,430 位，433 种印字代号。第 35 页的 12 条图像拼成见证图。按源内索引和图块摘要核对两套提案 4,427 个参照图。
2. **图形。** 对印字轮廓与参照样本做灰度归一化，以梯度方向和多尺度形状特征比较。`zglyph.tsv` 中 E 表示形似分和领先量过门槛，S 为较弱的字体候选，I 为未过强匹配门槛的图片字。本次在 1,430 个位置中分别为 1,320、74、36。E 仍然只有字形层面的意义。A 编号取 N4631，B 取 N5319。
3. **对齐。** 基于列范围、墨量和局部相似性生成候选上下界，用动态规划保序对齐后比较漏位。`zchosen.tsv` 记录对齐序号 `pos`、原印位置 `addr` 及拓片 `x,y,top,bottom`。坐标原点在拼接见证图左上，单位为像素，下界不含。第 15、20 行的 `0+` 在首字前，第 34 行 `13+` 在原印 13、14 之间。`?` 为未定，`old=0` 仅表示原印无可确认的对应字模。
4. **校准。** 两版各评估 1,466 个候选间隙，模拟移去一个字模 1,430 次，首位恢复 995、1,059 次。该实验依赖已有边界。已知强匹配位置的同碑最近邻移去自身后，883/1,320 与印本代号一致。扰动裁框 75 次不是 75 件独立实物。
5. **局限。** 三处依序与 A976、A2094、A554 相似。裁框变化下分别保留该近邻编号 44、9、66 次，中间一处尤其不稳。`zhun_blind.py` 重建 42 对行首测试图并核对 84 个摘要，其中 6 对人为删首字。它不召回模型，不能承诺再获相同模型排名。`lpZ35.tsv` 的全幅定位结果作为外部校验表保留，脚本不重做整幅图块搜索。

## 读表顺序

[原印字位](../data/apparatus/zhun/zfinal.tsv) → [字模候选](../data/apparatus/zhun/zglyph.tsv) → [字表示例](../data/apparatus/zhun/zrefs.tsv) → [拓片对齐](../data/apparatus/zhun/zchosen.tsv) → [拟补与竞争解释](../data/apparatus/zhun_candidates.tsv)。

`python -m khitan evidence Zhun 15 1` 对应首处拟补，`zfinal` 为空，须看拓片。`python -m khitan render Zhun 12 40 --zoom 8` 可核对另一个原印近形。`--script large` 的检索默认只查 E 级已对齐字形（或显式方框），`--uncertain` 纳入 S / I。A、B 和印本私用码始终分开，主索引用 A 候选号，查 B 参照请回字模表。
