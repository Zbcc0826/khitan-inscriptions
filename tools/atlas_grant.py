"""Piece-bounded search. Never merge physical blocks, even across line ends."""
import csv
from collections import defaultdict
from itertools import groupby
from atlas_source import corpus, root

GUARD = {'178-041','178-372-041','233-041'}
NEG = {'146','336'}
GIVE = {'372-341','372-262','372-097'}
TAIL = {'131-152','131-153','172-152','172-153'}


def scan(rows):
    out, families = [], defaultdict(set)
    for doc, group in groupby(rows, lambda r:r['doc']):
        if doc=='Z':
            continue
        items=list(group)
        a=['']*3+[r['num'] for r in items]+['']*6
        for i,r in enumerate(items,3):
            x=a[i]
            def emit(test):
                out.append([test,doc,r['line'],r['slot'],' '.join(a[i-3:i]).strip(),
                            x,' '.join(a[i+1:i+7]).strip(),items[min(i+3,len(items)-1)]['line']])
            if x.split('-')[:2]==['323','162']:
                emit('323全例')
            if x in GUARD:
                if a[i+1] in NEG:
                    emit('职后否定' if a[i+2] in GIVE else '否定其他')
                elif a[i+1] in GIVE:
                    emit('授后否定' if a[i+2] in NEG else '直接相邻')
                else:
                    emit('职形其他')
            if x.startswith('283-080-112-'):
                emit('言说对照')
            parts=x.split('-')
            if len(parts)>=3 and '-'.join(parts[-2:]) in TAIL:
                has=parts[-3]=='261'
                base='-'.join(parts[:-3 if has else -2])
                if base and '□' not in base:
                    families[base].add(has)
                    emit('配对 '+base)
    for row in out:
        if not row[0].startswith('配对 ') or len(families[row[0][3:]])==2:
            yield row


def annotate(m,s):
    src='第十三批·职名与否定'
    m['Gu',8]=['授职候选','……授侍卫职？……','8–10 对 DiX 27.7–9',src,'前项356与357不同，不能定为同一机构。']
    m['Shi',12]=['转纪年','……未授职？','15–17 接13.1，对 PU 7.2–6',src,'前文残，无法确定受事人。']
    m['Shi',13]=['纪月','寿昌六年四月某日……长子……','1–8，年号在底表合为一块','刘凤翥、董新林 2007 PDF 3','原刊正文称第12行，电子层为13行，不推定日数。']
    for d,l,i,j,g in [
        ('DiX',27,8,2,'授职?'),('Gu',8,9,2,'授职?'),('Shi',12,15,3,'未授职?'),
        ('Shi',13,1,1,'寿昌'),('Shi',13,7,1,'长?'),('PU',7,2,3,'未授职?'),
        ('PU',6,6,2,'授职?'),('PU',6,8,2,'未成?'),('JU',3,56,1,'官职?'),
        ('JU',4,1,2,'未赐?'),('JU',4,47,2,'授职?'),('JU',32,38,4,'高十少傅'),
        ('JU',32,42,3,'未授职?'),('JU',32,55,4,'高十少傅之'),('JU',33,1,2,'妻'),
        ('Xu',47,31,3,'未授职?'),('Xu',47,34,2,'妻?'),('JU',41,40,1,'侍卫处?')]:
        s[d,l,i]=(j,g,src)
    for d,l,i in [('JU',41,38),('DiX',27,20)]:
        s[d,l,i]=(1,'义未定','第十三批·不据前无否定推完成')
        m[d,l][4]+=' 此处323系列无独立完成义证据。'
    s['DiX',27,19]=(1,'事于?', '吴、Janhunen 第108页')
    s['DiX',27,22]=(1,'底表缺·刊本言说形?', 'al456 第108、345页，未回填')
    m['DiX',27][1]='幼时……授职？……北院之事……〔言说？〕……西北……'
    m['DiX',27][2]+='。7–9 对 Gu 8.8–10，19–22 参刊本108页'
    for k,txt in [(('JU',32),'第四项高十少傅后试作未授职，另有未嫁说。'),
                  (('Xu',47),'31–33与玦志32.42–44同式，女二使婚配义仍须保留。'),
                  (('PU',6),'6–9否定靠后，不能直接译未授职。'),
                  (('PU',7),'2–4试读未授职，对 Shi 12末。'),
                  (('JU',3),'56接下行1–2试读官职未赐。'),
                  (('JU',4),'47–48授职候选，对上行末。')]:
        m[k][4]+=' '+txt
    m['JU',32][1]=m['JU',32][1].replace('第四高十','第四高十少傅〔未授职？〕')


if __name__=='__main__':
    with (root/'docs/atlas/grant.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['条件','篇','行','位','前三','中心','后六','右窗止行'])
        w.writerows(scan(corpus()))
