"""Four-source cross-verification lexicon loader (no local paths in outputs)."""
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT.parent / 'raw'
LOCAL_SRC = ROOT / 'local/sources'

# Compact English->Chinese mapping for frequent scholarly_roots glosses
EN_ZH_MAP = {
    'north': '北', 'northern': '北', 'south': '南', 'southern': '南',
    'east': '东', 'west': '西', 'great': '大', 'big': '大', 'small': '小',
    'heaven': '天', 'sky': '天', 'earth': '地', 'gold': '金', 'jin': '金',
    'water': '水', 'fire': '火', 'wood': '木', 'mountain': '山', 'river': '河',
    'year': '年', 'month': '月', 'day': '日', 'time': '时', 'period': '期',
    'spring': '春', 'summer': '夏', 'autumn': '秋', 'winter': '冬',
    'father': '父', 'mother': '母', 'son': '子', 'child': '子', 'daughter': '女',
    'brother': '兄弟', 'younger brother': '弟', 'elder brother': '兄',
    'sister': '姊妹', 'wife': '妻', 'husband': '夫', 'grandson': '孙',
    'grandfather': '祖', 'ancestor': '先祖', 'family': '家族', 'lineage': '宗族',
    'king': '王', 'prince': '王', 'emperor': '皇帝', 'empress': '皇后',
    'khan': '可汗', 'khitan': '契丹', 'state': '国', 'country': '国',
    'people': '人', 'person': '人', 'man': '人', 'woman': '妇人',
    'name': '名', 'title': '衔/号', 'rank': '位阶', 'office': '官职',
    'die': '卒/逝', 'death': '死/卒', 'dead': '亡', 'ill': '病', 'illness': '病',
    'burial': '葬', 'bury': '葬', 'tomb': '墓', 'grave': '墓', 'epitaph': '墓志',
    'write': '写/书', 'compose': '撰', 'record': '记/录', 'say': '曰',
    'give': '赐/给', 'grant': '授/赐', 'receive': '受', 'appoint': '任/授',
    'serve': '仕/奉', 'go': '往/行', 'come': '来/至', 'return': '归/返',
    'live': '居/生', 'born': '生', 'birth': '生', 'age': '岁',
    'good': '善/好', 'virtue': '德', 'loyalty': '忠', 'filial': '孝',
    'wisdom': '智', 'honest': '诚', 'brave': '勇', 'greatness': '伟',
    'heavenly': '天之', 'imperial': '皇', 'eternal': '永/长', 'long': '长',
    'all': '皆/凡', 'many': '多', 'one': '一', 'two': '二', 'three': '三',
    'four': '四', 'five': '五', 'six': '六', 'seven': '七', 'eight': '八',
    'nine': '九', 'ten': '十', 'twenty': '二十', 'thirty': '三十',
    'forty': '四十', 'fifty': '五十', 'hundred': '百', 'thousand': '千',
    'ten thousand': '万', 'not': '不', 'no': '无', 'have': '有', 'be': '为/是',
    'army': '军', 'war': '战', 'soldier': '兵', 'general': '将军',
    'palace': '宫', 'hall': '殿', 'court': '朝廷', 'city': '城', 'prefecture': '州',
    'commandery': '郡', 'county': '县', 'bureau': '司/院', 'seal': '印',
    'horse': '马', 'dragon': '龙', 'tiger': '虎', 'dog': '犬', 'ox': '牛',
    'white': '白', 'black': '黑', 'red': '红', 'yellow': '黄', 'blue': '青',
    'green': '青', 'silver': '银', 'iron': '铁', 'stone': '石', 'jade': '玉',
    'sun': '日', 'moon': '月', 'star': '星', 'wind': '风', 'rain': '雨',
    'cloud': '云', 'snow': '雪', 'flower': '花', 'bird': '鸟', 'deer': '鹿',
    'new': '新', 'old': '旧', 'first': '初/长', 'second': '次/二', 'last': '末',
    'third': '三', 'fourth': '四', 'fifth': '五', 'sixth': '六',
    'together': '同', 'with': '与', 'also': '亦', 'again': '复/再',
    'now': '今', 'then': '乃/时', 'before': '前', 'after': '后',
    'above': '上', 'below': '下', 'inside': '内', 'outside': '外', 'middle': '中',
    'heart': '心', 'body': '身', 'hand': '手', 'head': '首', 'face': '颜',
    'eye': '目', 'ear': '耳', 'mouth': '口', 'blood': '血', 'bone': '骨',
    'wine': '酒', 'eat': '食', 'drink': '饮', 'hunt': '猎', 'fight': '战',
    'govern': '治', 'manage': '掌', 'know': '知', 'see': '见', 'hear': '闻',
    'speak': '言', 'call': '称/号', 'order': '敕/命', 'edict': '敕',
    'blessing': '福', 'fortune': '福/运', 'disaster': '祸', 'sorrow': '哀',
    'sad': '悲', 'grief': '哀', 'joy': '喜', 'peace': '安/平', 'righteous': '义',
}


def _norm_token(s):
    return '-'.join(p.zfill(3) if p.isdigit() else p for p in s.strip().split())


TRAD_SIMP = str.maketrans({
    '軍': '军', '國': '国', '囯': '国', '樞': '枢', '書': '书', '壽': '寿',
    '萬': '万', '歲': '岁', '長': '长', '親': '亲', '喪': '丧', '東': '东',
    '風': '风', '鳳': '凤', '龍': '龙', '馬': '马', '鳥': '鸟', '雲': '云',
    '華': '华', '聖': '圣', '禮': '礼', '義': '义', '遼': '辽', '將': '将',
    '節': '节', '監': '监', '詳': '详', '穩': '稳', '縣': '县', '歸': '归',
    '貴': '贵', '寶': '宝', '師': '师', '衛': '卫', '漢': '汉', '兒': '儿',
    '無': '无', '與': '与', '為': '为', '從': '从', '來': '来', '時': '时',
    '進': '进', '過': '过', '發': '发', '遷': '迁', '顯': '显', '榮': '荣',
    '樂': '乐', '廟': '庙', '諡': '谥', '銘': '铭', '誌': '志', '記': '记',
    '錄': '录', '寫': '写', '勅': '敕', '賜': '赐', '贈': '赠', '賢': '贤',
    '貞': '贞', '誠': '诚', '順': '顺', '溫': '温', '靜': '静', '謹': '谨',
    '寬': '宽', '肅': '肃', '聰': '聪', '壯': '壮', '學': '学', '經': '经',
    '詩': '诗', '陽': '阳', '陰': '阴', '開': '开', '關': '关', '統': '统',
    '總': '总', '維': '维', '紀': '纪', '給': '给', '結': '结', '續': '续',
    '繼': '继', '歷': '历', '應': '应', '慶': '庆', '廣': '广', '澤': '泽',
    '葉': '叶', '稱': '称', '種': '种', '類': '类', '餘': '余', '黨': '党',
    '齊': '齐', '齒': '齿', '龜': '龟', '邊': '边', '鎮': '镇', '宮': '宫',
    '體': '体', '討': '讨', '劉': '刘', '獨': '独', '許': '许', '薩': '萨',
    '採': '采', '訪': '访', '門': '门', '僕': '仆', '儀': '仪', '嶽': '岳',
})

# Established scholarly synonym / polysemy equivalence sets (pseudo-conflict removal)
SYNONYM_PAIRS = [
    {'其', '该'},                 # 323 demonstrative
    {'级', '品'},                 # 295-072 official grade/rank
    {'金', '黄'},                 # 285 Khitan gold/yellow polysemy
    {'记', 'record', 'torecord'}, # 052 verb 'to record'
    {'礼', '醴', '李'},           # 261-339 prefecture Li / Li surname / ritual loan
    {'宫', '宫于'},               # 334-019-345 palace / locative
]

# Explicit core EN->ZH overrides where source gloss_zh starts with a noisy homograph
EN_CORE_FIX = {
    'affair / office / matter': '事',
    'south, southern': '南',
    'younger brother': '弟',
    'prince / king (wang)': '王',
    'prefecture (zhou)': '州',
    'to record': '记',
    'that': '该',
    'name of a prefecture; the prefecture li, genitive': '醴',
    'a geographic name; name of a prefecture': '开?',
}


def _norm_gloss(s):
    s = (s or '').translate(TRAD_SIMP)
    s = re.sub(r'[?？\[\]〔〕\(\)（）\s/／，,、。.;；·]+', '', s)
    return s.lower()


def _short_zh(gloss_zh, gloss_en):
    """Return concise Chinese gloss, preferring meanings aligned with gloss_en."""
    en_low = (gloss_en or '').lower().strip()
    if en_low in EN_CORE_FIX:
        return EN_CORE_FIX[en_low]
    en_zh = ''
    if gloss_en:
        for key in sorted(EN_ZH_MAP, key=len, reverse=True):
            if en_low == key or en_low.startswith(key + ',') or en_low.startswith(key + ' /') or en_low.startswith(key + ';'):
                en_zh = EN_ZH_MAP[key]
                break
    if gloss_zh:
        parts = [p.strip() for p in re.split(r'[/／；;]', gloss_zh) if p.strip()]
        if en_zh:
            for p in parts:
                if _norm_gloss(en_zh) in _norm_gloss(p) or _norm_gloss(p) in _norm_gloss(en_zh):
                    return p[:8]
        if parts:
            return parts[0][:8]
    if en_zh:
        return en_zh
    if gloss_en:
        zh_hit = re.findall(r'[\u4e00-\u9fff]{1,6}', gloss_en)
        if zh_hit:
            return zh_hit[0]
    return ''


def _zh_candidates(gloss_zh, gloss_en):
    """Return all normalized candidate meanings from an L2 entry."""
    cands = []
    if gloss_zh:
        for p in re.split(r'[/／；;]', gloss_zh):
            p = p.strip()
            if p:
                cands.append(p)
    en_low = (gloss_en or '').lower().strip()
    if en_low in EN_CORE_FIX:
        cands.append(EN_CORE_FIX[en_low].rstrip('?'))
    if gloss_en:
        for key in sorted(EN_ZH_MAP, key=len, reverse=True):
            if en_low == key or en_low.startswith(key + ',') or en_low.startswith(key + ' /') or en_low.startswith(key + ';'):
                cands.append(EN_ZH_MAP[key])
                break
        if 'prefecture li' in en_low:
            cands.extend(['醴', '礼', '李'])
        if 'prefecture (zhou)' in en_low:
            cands.append('州')
        if 'to record' in en_low:
            cands.append('记')
    return list(dict.fromkeys(cands))


def _gloss_compatible(a, b):
    if not a or not b:
        return True
    na, nb = _norm_gloss(a), _norm_gloss(b)
    if not na or not nb:
        return True
    if na == nb or na in nb or nb in na:
        return True
    for grp in SYNONYM_PAIRS:
        gn = {_norm_gloss(x) for x in grp}
        if na in gn and nb in gn:
            return True
    # Shared Hanzi character overlap (after traditional->simplified fold)
    ha = set(re.findall(r'[\u4e00-\u9fff]', (a or '').translate(TRAD_SIMP)))
    hb = set(re.findall(r'[\u4e00-\u9fff]', (b or '').translate(TRAD_SIMP)))
    if ha and hb and (ha & hb):
        return True
    return False


class LexCore:
    def __init__(self):
        self.u2k = {}
        self.l1_single = {}      # num -> gloss
        self.l2_roots = {}       # num -> dict
        self.l2_phrases = {}     # tuple(nums) -> dict
        self.l3_loans = {}       # num -> list of (hanzi, translit, page)
        self.l3_forms = {}       # num -> list of (seg, form, gloss, citation)
        self.l4_phon = {}        # single_kane -> (display, rt_reading)
        self._load()

    def _load(self):
        # Unicode -> Kane mapping
        kidx = LOCAL_SRC / 'm_data_unicode_kane2009_index.tsv'
        if kidx.exists():
            with kidx.open(encoding='utf-8') as f:
                for r in csv.DictReader(f, delimiter='\t'):
                    no = r['kane_no'].strip()
                    no = no.zfill(3) if no.isdigit() else no
                    for cp in r['codepoints'].split():
                        cp = cp.strip().replace('U+', '')
                        if cp:
                            try:
                                self.u2k[chr(int(cp, 16))] = no
                            except ValueError:
                                pass

        # L1: project shape benchmark singletons
        s_path = ROOT / 'data/studies/shape/single.tsv'
        if s_path.exists():
            with s_path.open(encoding='utf-8') as f:
                for r in csv.DictReader(f, delimiter='\t'):
                    if (r.get('task'), r.get('scene'), r.get('mode')) == ('S', 'all', 'shape'):
                        for num in r['number'].split(','):
                            num = num.strip()
                            if num and num != '243':
                                self.l1_single[num] = r['answer']

        # L2: scholarly_roots + scholarly_phrases
        rl_path = RAW_DIR / 'K_data_processed_khitan_root_lexicon.json'
        if rl_path.exists() and self.u2k:
            rl = json.loads(rl_path.read_text(encoding='utf-8'))
            for stem, info in rl.get('scholarly_roots', {}).items():
                gzh = info.get('gloss_zh') or ''
                gen = info.get('gloss_en') or ''
                short = _short_zh(gzh, gen)
                outside = bool(info.get('attested_outside_gaoshi', True))
                rt_hw = ', '.join((info.get('rt_headwords') or [])[:2])
                for ub in info.get('unicode_blocks', []):
                    kn = self._ublock_to_kane(ub)
                    if kn and (short or gen):
                        prev = self.l2_roots.get(kn)
                        if not prev or (not prev['gloss_zh'] and short):
                            self.l2_roots[kn] = {
                                'gloss_zh': short, 'gloss_zh_full': gzh,
                                'gloss_en': gen, 'stem': stem,
                                'rt_headwords': rt_hw, 'outside_gaoshi': outside,
                            }
            for ph in rl.get('scholarly_phrases', []):
                gzh = ph.get('gloss_zh') or ''
                gen = ph.get('gloss_en') or ''
                short = _short_zh(gzh, gen)
                kns = tuple(self._ublock_to_kane(ub) for ub in ph.get('unicode_blocks', []))
                if 2 <= len(kns) <= 4 and all(kns) and (short or gen):
                    if kns not in self.l2_phrases:
                        self.l2_phrases[kns] = {
                            'gloss_zh': short, 'gloss_zh_full': gzh,
                            'gloss_en': gen, 'rt_headword': ph.get('rt_headword', ''),
                        }

        # L3: Otake 2020 loan spellings + morphology forms
        ol_path = LOCAL_SRC / 'm_data_otake2020_loan_spellings.tsv'
        if ol_path.exists():
            tmp = defaultdict(list)
            with ol_path.open(encoding='utf-8') as f:
                for r in csv.DictReader(f, delimiter='\t'):
                    sp = _norm_token(r.get('spelling', ''))
                    hz = (r.get('hanzi') or '').strip()
                    if sp and hz:
                        tmp[sp].append((hz, r.get('transliteration', ''), r.get('printed_page', '')))
            self.l3_loans = dict(tmp)

        of_path = RAW_DIR / 'm_data_otake2020_forms.tsv'
        if of_path.exists():
            tmpf = defaultdict(list)
            with of_path.open(encoding='utf-8') as f:
                for r in csv.DictReader(f, delimiter='\t'):
                    sp = _norm_token(r.get('spelling', ''))
                    if sp and (r.get('gloss') or r.get('form')):
                        tmpf[sp].append((r.get('segmentation', ''), r.get('form', ''),
                                         r.get('gloss', ''), r.get('citation', '')))
            self.l3_forms = dict(tmpf)

        # L4: multilayer phonology/display readings (transparent reference only)
        l4_path = RAW_DIR / 'K_data_processed_lexicon_multilayer_v4_verified.json'
        if l4_path.exists():
            data = json.loads(l4_path.read_text(encoding='utf-8'))
            for _, e in data.get('entries', {}).items():
                k = e.get('kane2009') or {}
                no = (k.get('kane_no') or '').strip()
                if not no:
                    continue
                no = no.zfill(3) if no.isdigit() else no
                disp = (e.get('consensus_reading_for_display') or {}).get('display') or ''
                rt = (e.get('ronatas2026_full_sec19_1') or {}).get('reading_clean') or ''
                if disp or rt:
                    self.l4_phon[no] = (disp, rt)

    def _ublock_to_kane(self, ub):
        out = []
        for ch in ub:
            kn = self.u2k.get(ch)
            if not kn:
                return None
            out.append(kn)
        return '-'.join(out) if out else None

    def lookup_block(self, num):
        sources = []
        l1 = self.l1_single.get(num, '')
        l2 = self.l2_roots.get(num)
        l3 = self.l3_loans.get(num)
        l3f = self.l3_forms.get(num)
        l2_zh = l2['gloss_zh'] if l2 else ''
        l2_en = l2['gloss_en'] if l2 else ''
        l3_zh = l3[0][0] if l3 else ''
        l3_alt = '/'.join(dict.fromkeys(x[0] for x in l3[:3])) if l3 else ''
        l3_page = l3[0][2] if l3 else ''
        if l1:
            sources.append('L1')
        if l2 and (l2_zh or l2_en):
            sources.append('L2')
        if l3:
            sources.append('L3')
        # Agreement / conflict across full candidate sets (post trad->simp & synonym fold)
        l2_cands = _zh_candidates(l2['gloss_zh_full'], l2_en) if l2 else []
        l3_cands = [x[0] for x in l3] if l3 else []
        conflict = False
        if l1 and l2 and not any(_gloss_compatible(l1, c) for c in (l2_cands or [l2_zh])):
            conflict = True
        if l1 and l3 and not any(_gloss_compatible(l1, c) for c in l3_cands):
            conflict = True
        if l2 and l3 and not any(_gloss_compatible(c2, c3) for c2 in (l2_cands or [l2_zh]) for c3 in l3_cands):
            conflict = True
        # Choose display gloss carefully: L1 > L2+L3 > L2 > L3
        if l1:
            gloss = l1
        elif l2_zh and l3_zh and not conflict:
            gloss = l2_zh
        elif l2_zh:
            gloss = l2_zh
        elif l3_zh:
            gloss = l3_zh
        else:
            gloss = ''
        agree = len(sources) if not conflict else 1
        detail = []
        if l1:
            detail.append(f'L1:{l1}')
        if l2 and (l2_zh or l2_en):
            detail.append(f"L2:{l2_zh or l2_en}")
        if l3:
            detail.append(f"L3:{l3_alt}(Otake p.{l3_page})" if l3_page else f"L3:{l3_alt}")
        if l3f and not l3:
            detail.append(f"L3f:{l3f[0][1] or l3f[0][2]}")
        return {
            'gloss_zh': gloss,
            'gloss_en': l2_en,
            'l1': l1,
            'l2_zh': l2_zh,
            'l2_full': l2['gloss_zh_full'] if l2 else '',
            'l3_zh': l3_zh,
            'l3_alt': l3_alt,
            'l3_page': l3_page,
            'sources': sources,
            'agreement_count': agree,
            'conflict_flag': conflict,
            'detail': ' | '.join(detail),
            'outside_gaoshi': l2['outside_gaoshi'] if l2 else True,
        }

    def lookup_phrase(self, seq_tuple):
        return self.l2_phrases.get(seq_tuple)

    def phon_hint(self, num):
        parts = num.split('-')
        out = []
        for p in parts:
            info = self.l4_phon.get(p)
            out.append(info[0] if info and info[0] else (info[1] if info and info[1] else p))
        return '-'.join(out)

    def audit_conflicts(self, rows, existing_lex):
        """Compare L1 (benchmark + existing_lex), L2 (roots), L3 (Otake loans) across the corpus."""
        occ = defaultdict(list)
        for r in rows:
            if r['doc'] != 'Z' and r['ok'] == '1':
                occ[r['num']].append(f"{r['doc']}.{r['line']}.{r['slot']}")

        # Merge L1 singletons + existing_lex single-block entries
        l1_all = dict(self.l1_single)
        for k, (g, _) in existing_lex.items():
            if len(k) == 1 and k[0] not in l1_all:
                l1_all[k[0]] = g

        conflicts = []
        all_nums = sorted(set(occ) & (set(l1_all) | set(self.l2_roots) | set(self.l3_loans)),
                          key=lambda x: (-len(occ[x]), x))
        for num in all_nums:
            g1 = l1_all.get(num, '')
            l2 = self.l2_roots.get(num)
            g2 = (l2['gloss_zh'] or l2['gloss_en']) if l2 else ''
            l3 = self.l3_loans.get(num)
            g3 = '/'.join(dict.fromkeys(x[0] for x in l3[:3])) if l3 else ''
            l2_cands = _zh_candidates(l2['gloss_zh_full'], l2['gloss_en']) if l2 else []
            l3_cands = [x[0] for x in l3] if l3 else []
            pairs = []
            if g1 and l2 and not any(_gloss_compatible(g1, c) for c in (l2_cands or [g2])):
                pairs.append('L1≠L2')
            if g1 and l3 and not any(_gloss_compatible(g1, c) for c in l3_cands):
                pairs.append('L1≠L3')
            if l2 and l3 and not any(_gloss_compatible(c2, c3) for c2 in (l2_cands or [g2]) for c3 in l3_cands):
                pairs.append('L2≠L3')
            if pairs:
                kind = '、'.join(pairs)
                if 'L1≠L3' in pairs or 'L2≠L3' in pairs:
                    policy = '保留既有释义，单列借词音译/同形异义候选，不静默覆盖。'
                else:
                    policy = '以既有锚点/语境优先，并列 L2 词根释读待外证复核。'
                conflicts.append((num, len(occ[num]), ' / '.join(occ[num][:3]),
                                  g1, g2, g3, kind, policy))
        return conflicts


if __name__ == '__main__':
    from atlas_source import corpus
    lc = LexCore()
    rows = corpus()
    cs = lc.audit_conflicts(rows, {})
    print(f'LexCore loaded: u2k={len(lc.u2k)}, L1={len(lc.l1_single)}, L2_roots={len(lc.l2_roots)}, L2_phrases={len(lc.l2_phrases)}, L3_loans={len(lc.l3_loans)}, L4_phon={len(lc.l4_phon)}')
    print(f'Conflicts detected (L1/L2/L3): {len(cs)}')
    for c in cs[:8]:
        print(' ', c)
