"""Enumerate intact and damaged controls without filling the source layer."""
import csv
from itertools import groupby
from atlas_source import corpus, root


def scan(rows):
    for (doc, line), group in groupby(rows, lambda r: (r['doc'], r['line'])):
        if doc == 'Z':
            continue
        items = list(group)
        a = [r['num'] for r in items]
        for i, x in enumerate(a):
            tags = []
            if x in {'222-252-097', '222-372-097'}:
                tags.append('部形')
            if x in {'247-107-244', '254-107-244'}:
                tags.append('部名前项')
            if x == '294-151':
                tags.append('迭剌形')
            if x == '311-235' or x.startswith('311-235-'):
                tags.append('bir形')
            if x in {'067-262','375-123-339'}:
                tags.append('否定形' if x == '067-262' else '离格形')
            if a[i:i+2] == ['178', '067-262']:
                tags.append('人无')
            if x == '052-348' and i+1 < len(a) and a[i+1].split('-')[0] == '178':
                tags.append('评价候选')
            for tag in tags:
                yield [tag, doc, line, items[i]['slot'], ' '.join(a[max(0,i-2):i]),
                       x, ' '.join(a[i+1:i+4])]


def annotate(manual, special, lines):
    manual['Nan',5]=['祖系与部属','……〔缺〕迭剌部……石烈……','4–8 对 Hu 2.9–13',
                     '卢迎红、周峰第48页','缺位拟补247-107-244，摹本未示原字数。']
    manual['Hu',2]=['祖先籍属','……先祖〔？〕迭剌部斡纳阿剌石烈……','8–13 对 Nan 5.4–8、PU 2.23–25',
                    '吴英喆第107页','第9块或属上文，部字中码与另两碑不同。']
    manual['Xu',26]=['引语与择人','……贤人……没有比你更合适的人？','15–16、27–30 对 Xiang 4.26–28',
                     '大竹例7转录，比较义试拟','也可理解为除你没有别人。不能把别处的家户义一律替换。']
    manual['Xiang',4]=['人物与否定','……大〔贤？〕人不在了？','25–28 对 Xu 26.27–30',
                       '吴、Janhunen 2010，PDF 146','可能委婉言死，不能直接移作比较句。']
    for d,l,i,n,g in [
        ('Nan',5,4,1,'缺·拟补见第十一批'),('Nan',5,5,2,'迭剌部?'),('Nan',5,8,1,'石烈?'),
        ('Hu',2,8,1,'先祖'),('Hu',2,10,2,'迭剌部'),('Hu',2,12,1,'斡纳阿剌'),('Hu',2,13,1,'石烈'),
        ('Hu',2,9,1,'部名前项?'),('PU',2,23,1,'部名前项?'),('PU',3,28,1,'部名前项?'),
        ('Xu',26,15,1,'贤?'),('Xu',26,16,1,'人〔变形〕'),('Xu',26,27,1,'比你?'),
        ('Xu',26,28,1,'合适／其他?'),('Xu',26,30,1,'无?'),
        ('Xiang',4,26,1,'贤／有名?'),('Xiang',4,28,1,'无／亡?')]:
        special[d,l,i]=(n,g,'第十一批·平行句试读')


if __name__ == '__main__':
    with (root/'docs/atlas/slots.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['筛选条件','篇','行','位','左二','中心','右三'])
        w.writerows(scan(corpus()))
