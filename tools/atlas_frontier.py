"""Batch 35: 12 source-verified high-frequency words, 12 phrases, and 8 open frontier blocks."""
import csv
from collections import Counter, defaultdict
from pathlib import Path

from atlas_source import corpus

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/atlas'

# 12 high-confidence multi-block phrases (checked in RTref1 / Kane / Otake)
PHRASES_35 = [
    (('374', '071'), '大王', 'RTref1/Otake p.533', '爵号“大王”，高于单块切分'),
    (('374', '071-154'), '大王之', 'RTref1/Otake p.533', '属格 -154'),
    (('021', '178'), '妇人', 'RTref1 p.59', 'eme + 人，固定名词短语'),
    (('340-179-144', '319-341'), '横帐', 'RTref1 p.33', '辽皇族宗帐专称'),
    (('335', '101'), '兄弟', 'RTref1 p.187 / Kane p.89', 'ia + deu 并列亲属词'),
    (('335', '101-273'), '兄弟之', 'RTref1 p.187 / Kane p.89', '属格 -273'),
    (('244-314', '334-345'), '相公', 'Kane p.146', '借词官衔 s-iang g-ung'),
    (('244-314', '334-345-273'), '相公之', 'Kane p.146', '属格 -273'),
    (('244-314', '334-329'), '将军', 'Kane', '借词官衔 s-iang g-ün'),
    (('283-257', '017-255'), '奉敕', 'RTref1 p.124 / Kane p.51', 'k-em sỏ-or 常见诏命套语'),
    (('218', '295-122-083-140'), '牌印司之', 'RTref1 p.82', 'dor p-ai-sï-en 官署名'),
    (('180', '147-345-273'), '侍中之', 'RTref1 p.124', 'shï ju-ung-un 官衔'),
]

# 12 source-verified high-frequency single blocks previously absent from atlas.py lex
SINGLES_35 = [
    (('243',), '天', 'RTref1 p.77', '仅在年号长词组未命中时作“天”，绝不覆盖咸雍/清宁/重熙'),
    (('146',), '不/未', '本库否定专题', '高频否定副词'),
    (('021',), '母/妇人?', 'RTref1 p.59', '单独出现时兼指母/妇人，短语 021 178 优先作“妇人”'),
    (('133-186',), '大/长?', 'Kane p.37 / RTref1 p.46', '部分人名中亦作音译“么”，标问号待核'),
    (('374',), '太/大', '官衔/爵号', '短语 太师/太尉/大王 优先匹配'),
    (('319-341',), '帐/房', 'RTref1 p.33 / Kane p.77', 'go-er 宗帐/家室'),
    (('335',), '兄', 'RTref1 p.187 / Kane p.89', 'ia 兄/伯'),
    (('180',), '使/师?', 'RTref1 p.124', '官衔尾“使”与“太师”之师同形'),
    (('244-314',), '相/将?', 'Kane p.146', '短语 相公/将军 优先匹配'),
    (('017-255',), '奉', 'RTref1 p.124 / Kane p.51', 'dai-ri5 / sỏ-or 奉/受'),
    (('218',), '礼/印', 'RTref1 p.39 / Kane p.34', 'doro 礼仪/官印双义'),
    (('244-175-273',), '详稳', 'RTref1 p.92 / Otake 2018 p.13', '《辽史》官衔 s-eng-un'),
]

# 8 genuinely unresolved high-frequency frontier blocks (honestly left open!)
OPEN_FRONTIER_35 = [
    ('227', '未释前沿', 'Kane p.188 注极常见但未定；常见于敕命/否定前；L5 无稳固单义', '保留未释'),
    ('336', '未释前沿', 'RT2026 标 ?ul2；Lang.2.14 有形近“好”旧测存疑', '保留未释'),
    ('247-019-137', '未释前沿', 'RTref1 p.120 仅在迪里姑专名中析出音值 t-iu-ir，非专名义未定', '保留未释'),
    ('316', '未释前沿', 'RT2026 标 ?zhul；多居行首或“南”前，待核方位/动词', '保留未释'),
    ('189-290', '未释前沿', 'Otake 析作后缀/词尾 -aa-aň，独立词义待核', '保留未释'),
    ('076-189-011', '未释前沿', '常见于代词 323“该”后或句尾，语义待核', '保留未释'),
    ('329-361', '未释前沿', '音值 ün-en，多接天干戊/官名后，词义待核', '保留未释'),
    ('189-123', '未释前沿', 'Otake 析作后缀/过去式 -aa-ar，独立词义待核', '保留未释'),
]


def extend_lex(lex):
    """Non-destructively enrich atlas.py's lex dict with Batch 35 entries."""
    for seq, gloss, src, _ in PHRASES_35:
        lex.setdefault(seq, (gloss, '第三十五批 · ' + src))
    for seq, gloss, src, _ in SINGLES_35:
        lex.setdefault(seq, (gloss, '第三十五批 · ' + src))


def generate_frontier_table():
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
    for seq, gloss, src, note in PHRASES_35:
        c, nd = count_seq(seq)
        out.append(('已锚定短语', ' '.join(seq), gloss, c, nd, src, note))
    for seq, gloss, src, note in SINGLES_35:
        c, nd = count_seq(seq)
        out.append(('已锚定高频块', seq[0], gloss, c, nd, src, note))
    for code, status, src_note, action in OPEN_FRONTIER_35:
        c, nd = count_seq((code,))
        out.append((status, code, '—（诚实留空）', c, nd, src_note, action))

    with (OUT / 'frontier35.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow('类型 编号或序列 释义 全库小字命中次数 涉及篇数 原典出处 边界与异说'.split())
        w.writerows(out)
    print(f'frontier35: {len(out)} rows ({len(PHRASES_35)} phrases + {len(SINGLES_35)} singles + {len(OPEN_FRONTIER_35)} open frontier)')


if __name__ == '__main__':
    generate_frontier_table()
