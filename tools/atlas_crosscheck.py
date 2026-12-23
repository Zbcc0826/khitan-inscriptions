"""Independent five-point cross-verification auditor for the full-corpus atlas."""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ATLAS = ROOT / 'docs/atlas'
DOSSIERS = ROOT.parents[1] / 'outputs/契丹碑志全译对读'

sys.path.insert(0, str(ROOT / 'tools'))
from atlas_source import corpus


def read_csv(name):
    with (ATLAS / name).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def fail(msg):
    print(f'[FAIL] {msg}', file=sys.stderr)
    sys.exit(1)


def main():
    rows = corpus()
    lines = read_csv('lines.csv')
    positions = read_csv('positions.csv')
    summ = read_csv('audit33_summary.csv')
    confs = read_csv('audit33_conflicts.csv')
    eul = read_csv('eulogies27_28.csv')
    epi = read_csv('epitaphs29_32.csv')

    # Check 1: Completeness across repo tables AND 10 readable dossiers
    if len(summ) != 26 or len(lines) != 711 or len(positions) != 22664:
        fail(f'Unexpected counts: summ={len(summ)}, lines={len(lines)}, pos={len(positions)}')
    tier_cnt = Counter(r['层次'] for r in lines)
    if tier_cnt != Counter({'史传对读': 8, '片段研判': 703}):
        fail(f'Unjudged lines remain: {tier_cnt}')
    slots_by_dl = defaultdict(list)
    for r in positions:
        slots_by_dl[r['篇'], int(r['行'])].append(int(r['位']))
    for lr in lines:
        key = (lr['篇'], int(lr['行']))
        if slots_by_dl[key] != list(range(1, int(lr['位置数']) + 1)):
            fail(f'Non-contiguous slots at {key}')

    expected_dossiers = [
        '00-总进度与交叉核验台账.md',
        '01-郎君行记与三件短题记全译对读.md',
        '02-道宗与仁懿哀册全译对读.md',
        '03-宣懿与兴宗哀册全译对读.md',
        '04-韩高十故耶律氏娘子与室鲁全译对读.md',
        '05-萧敌鲁与耶律详稳存疑二碑全译对读.md',
        '06-迪烈王与萧胡睹堇全译对读.md',
        '07-许王萧仲恭与萧令公全译对读.md',
        '08-玦回琏蒲速里查剌与大字凖志全译对读.md',
        '09-跨源冲突消歧专题报告.md',
        '10-残余五词与高频未释前沿深挖报告.md',
        '11-第三十六批原典铁证突破与终审交付报告.md',
        '99-全库交叉核验与校对报告.md',
    ]
    if not DOSSIERS.exists():
        fail(f'Missing dossier directory: {DOSSIERS}')
    joined_md = ''
    for fn in expected_dossiers:
        p = DOSSIERS / fn
        if not p.exists() or p.stat().st_size < 500:
            fail(f'Missing or empty dossier: {fn}')
        txt = p.read_text(encoding='utf-8')
        if 'zsh:' in txt or 'command not found' in txt:
            fail(f'Shell expansion residue detected in {fn}')
        joined_md += '\n' + txt
    all_docs = {r['篇'] for r in summ}
    for d in all_docs:
        if f'`{d}`' not in joined_md:
            fail(f'Document code {d} missing from readable dossiers')
    print(f'[PASS] Check 1 (Completeness): 26 docs / 711 lines / 22,664 positions / {len(expected_dossiers)} dossiers clean.')

    # Check 2: Anti-hallucination & damaged-slot guard + DiX/Xiang authenticity flag + Z boundary
    pos_map = {(r['篇'], int(r['行']), int(r['位'])): r for r in positions}
    bad_damaged = 0
    for r in rows:
        if r['ok'] != '1':
            pr = pos_map[r['doc'], int(r['line']), int(r['slot'])]
            if pr['状态'] != '残缺':
                bad_damaged += 1
    if bad_damaged:
        fail(f'{bad_damaged} damaged slots were not marked 残缺!')
    damaged_total = sum(1 for r in rows if r['ok'] != '1')

    for r in lines:
        if r['篇'] in ('DiX', 'Xiang') and '真伪' not in r['限制']:
            fail(f"Missing authenticity warning in lines.csv at {r['篇']}.{r['行']}")
    for r in epi:
        if r['篇'] in ('DiX', 'Xiang') and '真伪' not in r['真伪与版本标记']:
            fail(f"Missing authenticity warning in epitaphs29_32.csv at {r['篇']}.{r['行']}")
    z_lines = [r for r in lines if r['篇'] == 'Z']
    if len(z_lines) != 36 or sum(int(r['位置数']) for r in z_lines) != 1430:
        fail('Z large-script boundary violated!')
    print(f'[PASS] Check 2 (Anti-hallucination): {damaged_total}/{damaged_total} damaged slots guarded; DiX/Xiang 100% flagged; Z=36/1430 intact.')

    # Check 3: Explicit cross-source conflict register & Batch 34 disambiguation ledger
    dis_ev = read_csv('disambig34.csv')
    dis_sum = read_csv('disambig34_summary.csv')
    if len(dis_sum) != 40:
        fail(f'disambig34_summary.csv should account for all 40 original codes, got {len(dis_sum)}')
    if not dis_ev:
        fail('disambig34.csv is empty!')
    resid_expected = sum(1 for r in dis_sum if int(r['残余未消歧位数']) > 0)
    if len(confs) != resid_expected:
        fail(f'Residual conflict count mismatch: audit33_conflicts={len(confs)} vs disambig34_summary={resid_expected}')
    for c in confs:
        if not c['原字码'] or not c['分歧类型'] or not c['处置原则']:
            fail(f'Incomplete conflict record: {c}')
    print(f'[PASS] Check 3 (Conflicts): 40 original -> {len(confs)} residual ({len(dis_ev)} token hits resolved explicitly).')

    # Check 4: 12 chronological & historical hard anchors
    required_anchors = [
        ('Lang', '1134'), ('B', '1173'), ('Dao', '1101'), ('Ren', '1076'),
        ('Xuan', '1101'), ('Xing', '1055'), ('Gao', '1068'), ('Nan', '1092'),
        ('Hu', '1091'), ('JU', '1071'), ('PU', '1105'), ('Z', '1068'),
    ]
    report_txt = (DOSSIERS / '99-全库交叉核验与校对报告.md').read_text(encoding='utf-8')
    for doc, yr in required_anchors:
        if f'`{doc}`' not in report_txt or yr not in report_txt:
            fail(f'Chronological anchor missing in report 99: {doc} ({yr})')
        doc_lines_txt = ' '.join(r['史料'] + ' ' + r['功能或线索'] for r in lines if r['篇'] == doc)
        if yr not in doc_lines_txt:
            fail(f'Chronological anchor {yr} missing in lines.csv for {doc}')
    print(f'[PASS] Check 4 (Chronology): all {len(required_anchors)} Liao-Jin reign/year anchors verified consistent.')

    # Check 5: Repository privacy & safety boundaries (strict across ENTIRE docs/atlas/)
    all_public = [ATLAS / 'reader.html', ATLAS / 'onepage.html'] + sorted(list(ATLAS.glob('*.md')) + list(ATLAS.glob('*.csv')))
    for p in all_public:
        txt = p.read_text(encoding='utf-8', errors='ignore')
        if '/Users/' in txt or '/Volumes/' in txt:
            fail(f'Local path leaked into {p.name}')
        if 'iVBORw0KGgoAAA' in txt:
            fail(f'Embedded PNG image leaked into {p.name}')
    print(f'[PASS] Check 5 (Privacy/Safety): ALL {len(all_public)} public atlas files clean (0 local paths, 0 warnings).')

    # Print quick table verification
    print(f'[SUMMARY] eulogies27_28={len(eul)}, epitaphs29_32={len(epi)}, audit33_summary={len(summ)}, audit33_conflicts={len(confs)}')
    print('ALL FIVE CROSS-VERIFICATION CHECKS PASSED.')


if __name__ == '__main__':
    main()
