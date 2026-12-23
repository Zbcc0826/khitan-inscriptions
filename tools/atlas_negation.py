"""Audit local negation frames. Preserve damaged signs and physical line breaks."""
import csv
from itertools import groupby
from atlas_source import corpus, root


def scan(rows):
    for doc, group in groupby(rows, lambda r: r['doc']):
        if doc == 'Z':
            continue
        items = list(group)
        a = ['']*3 + [r['num'] for r in items] + ['']*3
        for i, r in enumerate(items,3):
            left, x, right = a[i-1:i+2]
            tags = []
            if x.endswith('-339') and a[i+2]=='178':
                tags.append('宽比较窗')
            if x=='052-334-244-080':
                tags.append('长形对照')
            if x in ('146','336') and right.split('-')[:2]==['052','334']:
                tags.append('记述后项')
            if x in ('146','336') and left.split('-')[:2]==['052','334']:
                tags.append('记述前项')
            if x == '146' and right.split('-')[0] == '142':
                tags.append('否定后142')
            if x.split('-')[:2] == ['323','162']:
                tags.append('323系列')
            if x in ('375-123-339','311-235','311-235-066-361'):
                tags.append('比较对照')
            if x == '067-262':
                tags.append('无形')
            if x in ('146','336') and a[i+2]=='026':
                tags.append('否定隔一块接一')
            for tag in tags:
                window = items[max(0,i-6):i+1]
                yield [tag,doc,r['line'],r['slot'],' '.join(a[i-3:i]).strip(),x,
                       ' '.join(a[i+1:i+4]).strip(), '跨行' if window[0]['line']!=window[-1]['line'] else '行内']


def annotate(manual,special):
    for d,l,i in [('Hu',32,35),('Xu',57,36),('Zhong',10,36),('Zhong',14,52),('JU',5,5)]:
        k=d,l
        if d=='JU':
            manual[k][1]='……不尽记？'+manual[k][1]
            manual[k][2]+='。4–6 另据四碑比较'
            manual[k][4]+=' “尽”只据句式推测。'
        else:
            manual[k]=['记述范围？','……事迹〔？〕，未能尽记？……',
                       f'{i-2}–{i+1} 对 JU 5.4–6、Hu 32.33–36','第十二批·跨篇对读',
                       '也可能指未载或未能办理。许王57.38另分块，不拼接。']
            special[d,l,i-2]=(1,'事迹?', 'RTref1 PDF 67 对照')
        for j,g in enumerate(['记述?','不?','尽／办到?'],i-1):
            special[d,l,j]=(1,g,'第十二批·范围未定')
    for d,l,i in [('Shi',7,6),('Shi',9,9),('Xu',43,6)]:
        manual[d,l]=['否定与142','……未办理？……',f'{i-1}–{i+1} 对 Shi 7、9 与 Xu 43',
                     'RTref1 PDF 87、110','142形也用于官名。许王另有记述块。']
        special[d,l,i]=(1,'不?', '第十二批')
        special[d,l,i+1]=(1,'办理?', '第十二批·142形')
    for d,l,i in [('Xu',39,6),('Zhong',12,50)]:
        manual[d,l]=['数量否定？','……没有一个不〔X〕？……' if d=='Xu' else '……人……一个也无？……',
                     f'{i-2}–{i+1} 对 Xu 39、Zhong 12','第十二批·数量对照',
                     '一可能属前句，无也可能指亡。X未释。']
        special[d,l,i+1]=(1,'无／亡?', '第十二批')
    for d,l,starts in [('Xu',56,[32,42]),('Zhong',45,[2])]:
        manual[d,l]=['省记候选','……未列记？……','Xu 56.32–33、42–43 对 Zhong 45.2–3',
                     '第十二批·否定在前','不能判断省去何人或何事。长形也可不带否定。']
        for i in starts:
            special[d,l,i]=(2,'未列记?', '第十二批·顺序对照')
    special['Xu',39,4]=(1,'不?', '第十二批·辖域待定')
    special['Xu',39,5]=(1,'行为或状态?', '第十二批·未定词义')


if __name__=='__main__':
    with (root/'docs/atlas/negation.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['检索','篇','行','位','前三','中心','后三','窗口'])
        w.writerows(scan(corpus()))
