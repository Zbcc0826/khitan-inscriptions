"""Within-document controls for the two passages about Goryeo."""
import csv
from itertools import groupby
from atlas_source import corpus,root


def scan(rows):
    for doc,group in groupby(rows,lambda r:r['doc']):
        if doc=='Z':
            continue
        items=list(group)
        a=[r['num'] for r in items]
        for i,r in enumerate(items):
            x=a[i]
            tags=[]
            if x=='028-366-090-097':
                tags.append('高丽形')
            if x=='131-097' and a[i+1:i+2] in (['372-097'],['372-262'],['372-341']):
                tags.append('给付候选')
            if x=='295-016-339':
                tags.append('返形')
            if x=='280-020-339':
                tags.append('返后待释')
            if x=='162-236-361':
                tags.append('第二形')
            if a[i:i+3]==['166','122','131-366']:
                tags.append('三年冬')
            if doc=='PU' and x in ('189-290','189-082.1','363-189-123'):
                tags.append('句法对照')
            for t in tags:
                yield [t,doc,r['line'],r['slot'],' '.join(a[max(0,i-4):i]),x,' '.join(a[i+1:i+6])]


def annotate(m,s):
    ref='第十五批·高丽史卷十一与辽史卷二十六'
    m['PU',10]=['任职与高丽王','八年冬……元年……二年汉儿使者？……三年……副宫使……高丽王之〔给付？〕……',
                '1–6、8–18、22–36 对11.12–16',ref,'17–18属二年，不能移入三年。给付方向不定，后有残字。']
    m['PU',11]=['冬季回返与次年','南院护卫太保事……其冬，高丽王之〔给付？〕……返？……次年即四年……五年秋……父病。',
                '10–21 对10.31–35、13.14–16及28–30',ref,'不知谁从何处返回。十二月册使另有其名。父病不等同墓主病亡。']
    m['PU',13][2]+='。28–30对11.19–21'
    for l,i,n,g in [(10,17,2,'汉儿使者?'),(10,35,1,'系词形?'),(11,16,1,'承接?'),
                    (11,17,1,'返?'),(11,18,1,'未释'),(11,19,1,'次〔年〕?'),(13,28,1,'次〔年〕?')]:
        s['PU',l,i]=(n,g,'第十五批·对读')
    for l,i in [(10,33),(11,14)]:
        s['PU',l,i]=(2,'给付?', '第十五批·方向未定')


if __name__=='__main__':
    with (root/'docs/atlas/goryeo.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['条件','篇','行','位','前四','中心','后五'])
        w.writerows(scan(corpus()))
