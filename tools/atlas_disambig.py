"""Batch 34: Systematic contextual disambiguation for cross-source homographs."""
import csv
from collections import Counter, defaultdict
from pathlib import Path

from atlas_lexcore import LexCore
from atlas_source import corpus

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/atlas'

# The original 40 conflict codes recorded in Batch 33 (kept explicit for full auditability)
ORIGINAL_40 = [
    '262', '323', '162-067', '029', '071', '294', '133-018', '015', '101', '261-019',
    '295-131', '020-327', '207', '261-339', '285', '133-140', '340-339', '251-186', '334-019-345', '020-161',
    '133', '244-122', '340-262', '017', '334-131', '340-289', '226-251', '289', '178-345', '244-189',
    '283-020', '028-372', '245', '295-072', '340-122', '033-353', '052', '053-189', '229-184', '238',
]

# 14 pseudo-conflicts resolved at the lexicon normalization / core-meaning layer
PSEUDO_RESOLVED = {
    '262': 'L2词根库首词误取“亥”，核心义即“事”（affair/matter）',
    '323': '同义：其 / 该（指示代词）',
    '162-067': 'L2词根库首词误取“在”，核心义即“州”（prefecture zhou）',
    '071': 'L2词根库首词误取“剋”，核心义即“王”（prince/king）',
    '294': 'L2词根库首词误取“四”，核心义即“南”（south/southern）',
    '101': 'L2词根库首词误取“第”，核心义即“弟”（younger brother）',
    '261-339': 'L2“prefecture Li”即“醴”（醴州/礼/李音译）',
    '285': '契丹语“金/黄”一词多义，非真正冲突',
    '334-019-345': '繁简归一：宫 / 宮',
    '295-072': '同义：级 / 品（官阶品级）',
    '052': '中英同义：記 / to record',
    '207': 'L2“thousand/千”与“孔孟之”并列，非数词区可消歧为孟',
    '340-122': 'L2“name of a prefecture”与Otake“開(國)”语境互补',
}

# 8 loanwords whose Otake proper-noun pairing does NOT occur in our 25 small-script docs
NON_CORPUS_LOANS = {
    '251-186': 'Otake“那哥”在25篇0命中；实测10例均接婚配/人名/夫人语境，归位“配?”',
    '133-018': 'Otake“彰愍宫”在25篇0命中；8例右接“志”(052-334-361)，归位“墓?”',
    '133': 'Otake“观音”在25篇0命中；保留“墓?”本义',
    '340-262': 'Otake“韩国夫人”在25篇0命中；多接否定/至达语境，归位动词“至?”',
    '289': 'Otake“子舆/张禹”在25篇0命中；仅见JU 5例，保留“卒?”与人名待核',
    '245': 'Otake“武清县”在25篇0命中；仅2例（Dao.34/DiX.32）',
    '053-189': 'Otake“河西/河间”在25篇0命中；仅Gao.7.8 1例',
    '238': 'Otake“崔禹称/遂哥”在25篇0命中；仅Dao.23.25 1例（否定后动词“生”）',
}

NUM_TOKENS = {'001', '026', '027', '134', '166', '368', '029', '085', '033', '240', '002', '155', '015', '207'}


def resolve_line(rs, prev_line_last='', next_line_first=''):
    """Apply deterministic contextual rules to a line of token dicts.

    Supports optional cross-line boundary tokens (prev_line_last, next_line_first)
    within the same document. Damaged tokens ('□' or ok != '1') block gate rules.
    Returns dict: 1-based slot -> (rule_id, gloss, cite, before_conflict, trigger_ctx).
    """
    hits = {}
    n = len(rs)

    def tok_raw(i):
        if i == -1:
            return prev_line_last
        if i == n:
            return next_line_first
        if 0 <= i < n:
            return rs[i]['num'] if rs[i]['ok'] == '1' else '□'
        return ''

    def tok(i):
        v = tok_raw(i)
        return '' if v == '□' else v

    for i in range(n):
        x = tok(i)
        if not x:
            continue
        prev = tok(i - 1)
        prev_raw = tok_raw(i - 1)
        nxt = tok(i + 1)
        nxt_raw = tok_raw(i + 1)
        nxt2 = tok(i + 2)
        slot = i + 1

        # R01: 招討 (015 + 029/029-273, supporting cross-line Gao.23.31-24.1)
        if x == '015' and nxt in ('029', '029-273'):
            rid = 'R01_ZHAOTAO_CROSSLINE' if i == n - 1 else 'R01_ZHAOTAO'
            hits[slot] = (rid, '招', 'Otake p.563', '百 vs 招', f'{x}+{nxt}')
        elif x == '029' and prev == '015':
            rid = 'R01_ZHAOTAO_CROSSLINE' if i == 0 else 'R01_ZHAOTAO'
            hits[slot] = (rid, '討', 'Otake p.562', '五 vs 討', f'{prev}+{x}')

        # R02: 数词“五” (029 not after 015, adjacent to year/month/day/ten/children)
        elif x == '029' and (nxt in ('122', '081', '159', '122-140', '081-140', '159-205') or prev in ('240', '002', '311-151-290', '311-168', '015-029')):
            hits[slot] = ('R02_FIVE_NUM', '五', '语境数词', '五 vs 討', f'{prev or "^"}|{x}|{nxt or "$"}')

        # R03: 数词“百” (015 not before 029*, adjacent to year/num/official-count)
        elif x == '015' and (nxt in ('122', '122-140', '332', '207') or prev in ('134', '166', '368', '029', '085', '033')):
            hits[slot] = ('R03_HUNDRED_NUM', '百', '语境数词', '百 vs 招', f'{prev or "^"}|{x}|{nxt or "$"}')

        # R04: 留守 (261-019 + 028-067 or 334-303-140 + 261-019) + Batch 35 proper/title rules
        elif x == '261-019' and (nxt == '028-067' or prev == '334-303-140'):
            hits[slot] = ('R04_LIUSHOU', '留', 'Otake p.564', '崩 vs 留/劉/柳', f'{prev or "^"}|{x}|{nxt or "$"}')
        elif x == '261-019' and prev == '244-327':
            hits[slot] = ('R04_LIU_PROPER_TITLE', '六', '第七批 谢六太尉', '崩 vs 留/劉/柳', f'{prev}+{x}')
        elif x == '261-019' and nxt == '334-335' and nxt2 == '251-131':
            hits[slot] = ('R04_LIU_PROPER_TITLE', '劉', 'Otake p.564 劉家奴', '崩 vs 留/劉/柳', f'{x}+{nxt}+{nxt2}')
        elif x == '261-019' and prev == '241':
            hits[slot] = ('R04_LIU_PROPER_TITLE', '留', '副留守官衔', '崩 vs 留/劉/柳', f'{prev}+{x}')
        elif x == '261-019' and prev == '162-018' and nxt == '334-262':
            hits[slot] = ('R04_LIU_PROPER_TITLE', '留', '陳留國王', '崩 vs 留/劉/柳', f'{prev}+{x}+{nxt}')
        elif x == '261-019' and prev == '020-327-073' and nxt == '340-339-303':
            hits[slot] = ('R04_LIU_PROPER_TITLE', '留', '燕留慶人名', '崩 vs 留/劉/柳', f'{prev}+{x}+{nxt}')

        # R05: 多寶奴 (017 + 295-131 + 251-131)
        elif x == '017' and nxt == '295-131' and nxt2 == '251-131':
            hits[slot] = ('R05_DUOBAONU', '多', 'Otake p.554', '大 vs 多', f'{x}+{nxt}+{nxt2}')
        elif x == '295-131' and prev == '017' and nxt == '251-131':
            hits[slot] = ('R05_DUOBAONU', '寶', 'Otake p.563', '是 vs 部/保/寶', f'{prev}+{x}+{nxt}')

        # R06: 副部署 / 保州
        elif x == '295-131' and prev in ('241', '241-131'):
            hits[slot] = ('R06_FUBUSHU', '部', 'Otake p.559', '是 vs 部/保/寶', f'{prev}+{x}')
        elif x == '295-131' and nxt in ('162-067', '162-067-140', '162-067-273'):
            hits[slot] = ('R06_BAOZHOU', '保', 'Otake p.562', '是 vs 部/保/寶', f'{x}+{nxt}')

        # R07: 僕射 (295-097-244 + 020-327)
        elif x == '020-327' and prev == '295-097-244':
            hits[slot] = ('R07_PUSHE', '射', 'Otake p.556', '有 vs 射', f'{prev}+{x}')

        # R08: 孔孟 / 獄空 / 数词“千”
        elif x == '178-345' and nxt in ('207', '207-011'):
            hits[slot] = ('R08_KONGMENG', '孔', 'Otake p.541', '公 vs 空/孔', f'{x}+{nxt}')
        elif x == '178-345' and prev == '264-289':
            hits[slot] = ('R08_YUKONG', '空', 'Otake p.541 (S.DIL 24)', '公 vs 空/孔', f'{prev}+{x}')
        elif x == '207' and prev in NUM_TOKENS:
            hits[slot] = ('R08_THOUSAND_NUM', '千', '语境数词', '千 vs 孟', f'{prev}+{x}')

        # R09: 中書門下 / 監門衛 + Batch 35 神?门控
        elif x == '133-140' and (prev in ('028-289', '334-335-270') or nxt in ('130-335', '263')):
            hits[slot] = ('R09_MENXIA', '門', 'Otake p.526', '神 vs 門', f'{prev or "^"}|{x}|{nxt or "$"}')
        elif x == '133-140' and prev_raw != '□' and nxt_raw != '□':
            hits[slot] = ('R09_SHEN_GATE', '神?', 'RTref1 p.204 (m-en)；Otake門仅见门下/监门', '神 vs 門', f'{prev_raw or "^"}|{x}|{nxt_raw or "$"}')

        # R10: 採訪 (244-122 + 295-071/295-071-154)
        elif x == '244-122' and nxt in ('295-071', '295-071-154'):
            hits[slot] = ('R10_CAIFANG', '採', 'Otake p.546', '御医 vs 採', f'{x}+{nxt}')

        # R11: 獨孤 (237-172 + 334-131)
        elif x == '334-131' and prev == '237-172':
            hits[slot] = ('R11_DUGU', '孤', 'Otake p.558', '玉 vs 姑/孤', f'{prev}+{x}')

        # R12: 許王/許國 vs 姐妹之妹
        elif x == '340-289' and nxt in ('071', '071-154', '334-262'):
            hits[slot] = ('R12_XUWANG', '許', 'Otake p.560', '妹 vs 許', f'{x}+{nxt}')
        elif x == '340-289' and prev in ('161', '161-140'):
            hits[slot] = ('R12_SISTER', '妹', '亲属对举', '妹 vs 許', f'{prev}+{x}')

        # R13: 樞密院 / 簽院 / 制院 (left context)
        elif x == '226-251' and prev in ('133-339', '244-327-270', '028-289', '087'):
            hits[slot] = ('R13_YUAN', '院', 'Otake p.526', '必 vs 院', f'{prev}+{x}')

        # R14: 開國公/伯 (283-020 / 340-122 + 334-262)
        elif x in ('283-020', '340-122') and nxt in ('334-262', '334-262-140'):
            hits[slot] = ('R14_KAIGUO', '開', 'Otake p.547', f'{x} 谓/地名 vs 開', f'{x}+{nxt}')

        # R15: 蜀國王 (028-372 + 334-262)
        elif x == '028-372' and nxt in ('334-262', '334-262-140'):
            hits[slot] = ('R15_SHUGUO', '蜀', 'Otake p.572', '书 vs 蜀', f'{x}+{nxt}')

        # R16: 迎兒 / 菩薩奴
        elif x == '033-353' and prev == '264-303':
            hits[slot] = ('R16_YINGER', '兒', 'Otake p.553', '九 vs 兒', f'{prev}+{x}')
        elif x == '244-189' and nxt == '251-131':
            hits[slot] = ('R16_PUSANU', '薩', 'Otake p.567', '在 vs 薩', f'{x}+{nxt}')

        # R17: 宥郡 / 姚哥 / 黃應期 / y-au a-an
        elif x == '020-161' and nxt == '334-329':
            hits[slot] = ('R17_YOUJUN', '宥', 'Otake p.566', '礼 vs 姚/宥', f'{x}+{nxt}')
        elif x == '020-161' and nxt == '334-348':
            hits[slot] = ('R17_YAOGE', '姚', 'Otake p.564', '礼 vs 姚/宥', f'{x}+{nxt}')
        elif x == '020-161' and nxt == '189-290':
            hits[slot] = ('R17_YAU_AAN', '礼?', 'y-au a-an惯用搭配，非宥/姚', '礼 vs 姚/宥', f'{x}+{nxt}')
        elif x == '340-339' and prev == '303':
            hits[slot] = ('R17_YINGQI', '期', 'Otake p.549', '谓 vs 起/期/禧', f'{prev}+{x}')

        # R18: 覃慶 / 墓志
        elif x == '229-184' and nxt == '340-303-341':
            hits[slot] = ('R18_TANQING', '覃', 'Otake p.543', '宝 vs 覃', f'{x}+{nxt}')
        elif x == '133-018' and nxt == '052-334-361':
            hits[slot] = ('R18_MUZHI', '墓', '碑志套语', '墓 vs 愍', f'{x}+{nxt}')

        # R19: 非专名语境库外专名借词过滤（8 项 0 命中专名）
        elif x in NON_CORPUS_LOANS:
            gloss_map = {
                '251-186': '配?', '133-018': '墓?', '133': '墓?',
                '340-262': '至?', '289': '卒?', '245': '平原?',
                '053-189': '可汗?', '238': '生',
            }
            hits[slot] = ('R19_LOAN_GATE', gloss_map[x], '库外专名0命中过滤', f'{x} 库外借词干扰', f'{prev or "^"}|{x}|{nxt or "$"}')

        # R20: 单搭配借词反证门控（仅在决定性邻位完整且 != '□' 时生效）
        elif x == '029' and prev_raw != '□' and prev != '015':
            hits[slot] = ('R20_SINGLE_COLLOC_GATE', '五', 'Otake仅见招討，左非015且非残缺', '五 vs 討', f'{prev_raw or "^"}|{x}')
        elif x == '015' and nxt_raw != '□' and nxt not in ('029', '029-273'):
            hits[slot] = ('R20_SINGLE_COLLOC_GATE', '百', 'Otake仅见招討，右非029且非残缺', '百 vs 招', f'{x}|{nxt_raw or "$"}')
        elif x == '020-327' and prev_raw != '□' and prev != '295-097-244':
            hits[slot] = ('R20_SINGLE_COLLOC_GATE', '有?', 'Otake仅见僕射，左非僕且非残缺', '有 vs 射', f'{prev_raw or "^"}|{x}')
        elif x == '244-122' and nxt_raw != '□' and nxt not in ('295-071', '295-071-154'):
            hits[slot] = ('R20_SINGLE_COLLOC_GATE', '御医/善?', 'Otake仅见採訪，右非訪且非残缺', '御医 vs 採', f'{x}|{nxt_raw or "$"}')
        elif x == '017' and nxt_raw != '□' and nxt != '295-131':
            hits[slot] = ('R20_SINGLE_COLLOC_GATE', '大?', 'Otake仅见多寶奴，右非寶且非残缺', '大 vs 多', f'{x}|{nxt_raw or "$"}')
        elif x == '244-189' and nxt_raw != '□' and nxt != '251-131':
            hits[slot] = ('R20_SINGLE_COLLOC_GATE', '在/居?', 'Otake仅见菩薩奴，右非奴且非残缺', '在 vs 薩', f'{x}|{nxt_raw or "$"}')
        elif x == '283-020' and nxt_raw != '□' and nxt not in ('334-262', '334-262-140'):
            hits[slot] = ('R20_SINGLE_COLLOC_GATE', '谓?', 'Otake仅见開國，右非國且非残缺', '谓 vs 開', f'{x}|{nxt_raw or "$"}')
        elif x == '028-372' and nxt_raw != '□' and nxt not in ('334-262', '334-262-140'):
            hits[slot] = ('R20_SINGLE_COLLOC_GATE', '书?', 'Otake仅见蜀國王，右非國且非残缺', '书 vs 蜀', f'{x}|{nxt_raw or "$"}')

    return hits


def resolve_doc_lines(doc_lines):
    """Resolve all lines in one document with cross-line boundary awareness."""
    ordered = sorted(doc_lines.items())
    out = {}
    for idx, (l, rs) in enumerate(ordered):
        prev_last = ''
        if idx > 0 and ordered[idx - 1][0] == l - 1 and ordered[idx - 1][1]:
            pr = ordered[idx - 1][1][-1]
            prev_last = pr['num'] if pr['ok'] == '1' else '□'
        next_first = ''
        if idx + 1 < len(ordered) and ordered[idx + 1][0] == l + 1 and ordered[idx + 1][1]:
            nr = ordered[idx + 1][1][0]
            next_first = nr['num'] if nr['ok'] == '1' else '□'
        out[l] = resolve_line(rs, prev_last, next_first)
    return out


def scan_all(rows):
    by_doc = defaultdict(lambda: defaultdict(list))
    occ_cnt = Counter()
    for r in rows:
        if r['doc'] != 'Z':
            by_doc[r['doc']][int(r['line'])].append(r)
            if r['ok'] == '1':
                occ_cnt[r['num']] += 1

    evidence = []
    resolved_by_code = Counter()
    resolved_positions = set()
    for d, dlines in sorted(by_doc.items()):
        res_map = resolve_doc_lines(dlines)
        for l, hits in sorted(res_map.items()):
            rs = dlines[l]
            for slot, (rid, gloss, cite, before, ctx) in sorted(hits.items()):
                num = rs[slot - 1]['num']
                evidence.append((rid, d, l, slot, num, before, gloss, ctx, cite))
                resolved_by_code[num] += 1
                resolved_positions.add((d, l, slot))

    lc = LexCore()
    raw_confs = {c[0]: c for c in lc.audit_conflicts(rows, {
        ('294',): ('南', 'L1'), ('101',): ('弟', 'L1'), ('262',): ('事', 'L1'),
        ('071',): ('王', 'L1'), ('178',): ('人', 'L1'), ('122',): ('年', 'L1'),
        ('323',): ('其', 'L1'), ('002',): ('二十', 'L1'), ('155',): ('五十', 'L1'),
    })}

    summary = []
    residual_cnt = 0
    for code in ORIGINAL_40:
        total = occ_cnt[code]
        res_n = resolved_by_code[code]
        rem_n = max(0, total - res_n)
        if code in PSEUDO_RESOLVED:
            cat = '伪冲突已修复'
            note = PSEUDO_RESOLVED[code]
            rem_n = 0
        elif code in NON_CORPUS_LOANS:
            cat = '库外专名已过滤'
            note = NON_CORPUS_LOANS[code]
            rem_n = 0
        elif code not in raw_confs:
            cat = '伪冲突已修复'
            note = '繁简归一或候选集合交集消除'
            rem_n = 0
        elif rem_n == 0:
            cat = '规则全量消歧'
            note = '全部语料位次已由上下文规则消歧'
        else:
            cat = '部分消歧待核' if res_n > 0 else '残余真冲突'
            note = f'已消歧{res_n}例，余{rem_n}例缺乏明确双词锚点，保留并列候选'
            residual_cnt += 1
        summary.append((code, total, res_n, rem_n, cat, note))
    return evidence, summary, residual_cnt


def write_csv(name, header, data):
    with (OUT / name).open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header.split())
        w.writerows(data)


if __name__ == '__main__':
    ev, summ, resid = scan_all(corpus())
    write_csv('disambig34.csv', '规则编号 篇 行 位 原字码 消歧前分歧 消歧后释义 触发语境 依据', ev)
    write_csv('disambig34_summary.csv', '原字码 出现总数 已消歧位数 残余未消歧位数 处置分类 说明', summ)
    cats = Counter(r[4] for r in summ)
    print(f'disambig34: {len(ev)} token hits resolved | summary: {len(summ)} codes')
    print('Breakdown:', dict(cats), '| residual codes:', resid)
    for r in summ:
        if r[4] in ('部分消歧待核', '残余真冲突', '规则全量消歧'):
            print(' ', r)
