"""Batch 36: 9 source-verified phrases, 13 high-frequency single blocks, and 6 open hard targets."""
import csv
from collections import defaultdict
from pathlib import Path

from atlas_source import corpus

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/atlas'

# 9 high-confidence multi-block phrases (checked in RTref1 / RTref2 / Kane / Otake)
PHRASES_36 = [
    (('373', '247-019-137'), '大康', 'RTref2 p.32', '辽道宗年号大康（1075–1085）；区别于裸块迪里姑人名'),
    (('067-366-334', '076-189-011'), '故后', 'RTref1 p.225', '殁后/故后，常见时间状语'),
    (('241', '133-189'), '驸马', 'RTref1/Otake', '借词官衔，高于单块 241'),
    (('241', '033'), '副使', 'RTref1 p.233', 'pu shi 官衔'),
    (('334-335', '251-131'), '家奴', 'RTref1 p.59', '常见人名尾'),
    (('063', '335-277'), '永福', 'Kane p.110', '永福陵/永福专名'),
    (('334-262', '071'), '国王', 'Otake/Kane', '封爵，高于单块 334-262'),
    (('334-262', '071-154'), '国王之', 'Otake/Kane', '属格 -154'),
    (('334-262', '334-106'), '国公', 'Otake/Kane', '封爵'),
]

# 13 source-verified high-frequency single blocks
SINGLES_36 = [
    (('336',), '不(动否)', 'RTref1 p.67 / RTref2 p.153', '动词否定副词 ul2，对应蒙语 ülü'),
    (('076-189-011',), '后/后裔', 'RTref1 p.225 / RTref2 p.25', 'or-a-an 后/后代'),
    (('189-290',), '为/在(系)', 'RTref1 p.88', '存在动词 a- 系词形'),
    (('189-123',), '曾为/曾在', 'RTref1 p.94 / RTref2 p.158', '存在动词 a- 过去完成式'),
    (('241',), '副/府?', 'RTref1 p.233 / RTref2 p.197', '兼指副/府，短语 驸马/副使 优先'),
    (('332',), '官/首', 'RTref1 p.82 / RTref2 p.24 / Kane p.123', 'nai 官/首长'),
    (('131-273',), '文?', 'RTref1 p.275', '借词文，保留问号'),
    (('251-131',), '奴', 'RTref1 p.59 / RTref2 p.200', '高频人名尾，短语 家奴 优先'),
    (('063',), '永', 'RTref1 p.166 / Kane p.110', '借词永，短语 永福 优先'),
    (('334-262',), '国?', 'Otake/Kane', '兼有圭/归音译，短语 国王/国公 优先'),
    (('115',), '大?', 'L2 词根 da', '单源/借词待核'),
    (('311-174',), '又/复', 'L2 词根 b-as', '对比蒙语 basa'),
    (('378',), '重文符', 'Kane/RT/al116', 'REPEAT/DITTO，拒收 L5 误释“在”'),
]

# 6 genuinely unresolved high-frequency hard blocks (honestly left open!)
OPEN_HARD_36 = [
    ('227', '未释硬骨头', 'RTref1 p.124 明注 ???, 155x, Chin no gloss', '保留未释'),
    ('316', '未释硬骨头', 'RTref1 p.345 仅拟音 <žul>，无词义', '保留未释'),
    ('307-020', '未释硬骨头', 'RTref1 p.66 明注 No Chin gloss（句末断言谓词功能候选）', '保留未释'),
    ('021-341', '未释硬骨头', 'RTref1 p.65 / RTref2 p.36 147x 无汉注（道 vs 城邑有分歧）', '保留未释'),
    ('329-361', '未释硬骨头', 'ün-en，RT1/Kane 未定（L5 拟“真诚”待外证）', '保留未释'),
    ('247-019-137', '未释硬骨头', '兼见迪里姑人名(RT1 p.120)与大康(RT2 p.32)；仅双块 373 247-019-137 锁定大康', '裸块保留未释'),
]


def extend_lex2(lex):
    """Non-destructively enrich atlas.py's lex dict with Batch 36 entries."""
    for seq, gloss, src, _ in PHRASES_36:
        lex.setdefault(seq, (gloss, '第三十六批 · ' + src))
    for seq, gloss, src, _ in SINGLES_36:
        lex.setdefault(seq, (gloss, '第三十六批 · ' + src))


def generate_frontier2_table():
    rows = [r for r in corpus() if r['doc'] != 'Z']
    by_dl = defaultdict(list)
    for r in rows:
        by_dl[r['doc'], int(r['line'])].append(r)

    def count_seq(seq):
        n = len(seq)
        cnt = 0
        docs = set()
        for (d, _), rs in by_dl.items():
            for i in range(len(rs) - n + 1):
                if all(rs[i + k]['ok'] == '1' and rs[i + k]['num'] == seq[k] for k in range(n)):
                    cnt += 1
                    docs.add(d)
        return cnt, len(docs)

    out = []
    for seq, gloss, src, note in PHRASES_36:
        c, nd = count_seq(seq)
        out.append(('已锚定短语', ' '.join(seq), gloss, c, nd, src, note))
    for seq, gloss, src, note in SINGLES_36:
        c, nd = count_seq(seq)
        out.append(('已锚定高频块', seq[0], gloss, c, nd, src, note))
    for code, status, src_note, action in OPEN_HARD_36:
        c, nd = count_seq((code,))
        out.append((status, code, '—（诚实留空）', c, nd, src_note, action))

    with (OUT / 'frontier36.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow('类型 编号或序列 释义 全库小字命中次数 涉及篇数 原典出处 边界与异说'.split())
        w.writerows(out)
    print(f'frontier36: {len(out)} rows ({len(PHRASES_36)} phrases + {len(SINGLES_36)} singles + {len(OPEN_HARD_36)} open hard)')


if __name__ == '__main__':
    generate_frontier2_table()
