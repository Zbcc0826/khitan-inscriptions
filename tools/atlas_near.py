"""Maximal ungapped matches with exactly one unequal original sign."""
from collections import defaultdict
from itertools import combinations,product,groupby
import csv
from atlas_flat import flatten,corpus,root,describe

def near(docs,n=6):
    # Canonical seed begins at the leftmost possible start containing the change.
    for pos in range(n):
        index=defaultdict(dict)
        for d,a in docs.items():
            for start in range(len(a)-n+1):
                seq=tuple(x[0] for x in a[start:start+n])
                if None in seq:
                    continue
                index[seq[:pos]+seq[pos+1:]].setdefault(seq[pos],[]).append((d,start+pos))
        for variants in index.values():
            for u,v in combinations(variants.values(),2):
                for (d,i),(e,j) in product(u,v):
                    if d==e:
                        continue
                    if d>e:
                        d,e,i,j=e,d,j,i
                    a,b=docs[d],docs[e]
                    l=pos
                    while l<min(i,j) and a[i-l-1][0] and a[i-l-1][0]==b[j-l-1][0]:
                        l+=1
                    if pos!=min(l,n-1):
                        continue
                    r=n-1-pos
                    while i+r+1<len(a) and j+r+1<len(b) and a[i+r+1][0] and a[i+r+1][0]==b[j+r+1][0]:
                        r+=1
                    yield d,i,e,j,l,r

def table(docs):
    for d,i,e,j,l,r in sorted(near(docs),key=lambda t:(-min(t[4:]),-sum(t[4:]),t)):
        def side(doc,k):
            a=docs[doc]
            x,addr,p,_=a[k]
            return [doc,addr+'/'+str(p),x,*describe(a,k-l,l+r+1)]
        yield [l+r+1,l,r,*side(d,i),*side(e,j)]

if __name__=='__main__':
    with (root/'docs/atlas/near.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('长度 左同 右同 甲 异位甲 字甲 起甲 止甲 内界甲 乙 异位乙 字乙 起乙 止乙 内界乙'.split())
        w.writerows(table(flatten(corpus())))

def annotate(m,s):
    src='第十八批·近似对读'
    m['Xiang',11]=['协理候选','……北院林牙……〔协助殿监掌事？〕',
        '28–33 对 DiX 14.9–12，al456 PDF 88–89、163、293、380','吴英喆、Janhunen 2010 旧释',
        '28底表缺，殿监据刊本。30录100-097，作者校读101-097。未合并字码。']
    s['Xiang',11,30]=(1,'协助?','al456 PDF 163 校读')
    s['Xiang',11,31]=(2,'知掌?','al456 PDF 163 结构存疑')
    s['DiX',14,11]=(2,'协理?','al456 PDF 88–89')
    m['DiX',14][1]='南院协理？……度使……将军？……号。'
    m['DiX',14][2]+='。11–12 对 Xiang 11.30–32，al456 PDF 88–89'
    m['Gu',5][1]='第二子……〔名？〕郎君，子……详稳？……子……子……子迪辇……'
    m['Gu',5][2]+='。18、22、26、31 对 Nan 8.1、14、39、10.35，37 见 RTref1 PDF 69'
    m['Nan',7]=['排行起点','……子女……长……〔二者之？〕第二……','42–44 接 8.1，对 Gu 5.17–18、Nan 8.11–14、36–39',src,'二者所指未定，不能推出二妻。']
    m['Nan',8][1]='〔承上〕子……〔名？〕郎君……第二子……详稳？……第二子……'
    m['Nan',8][2]+='。1–4、39–42 对 Gu 5.18–21、26–29'
    m['Nan',10][2]+='。32–35 对 Nan 8.11–14，排行换成长'
    m['Nan',10][1]='……长子？……太……'
    for d,l,i in [('Gu',5,20),('Nan',8,3)]:
        s[d,l,i]=(1,'名号后项?',src)
        s[d,l,i+1]=(1,'郎君',src)
    for l,i,label in [(7,44,'第二'),(8,13,'第二'),(8,38,'第二'),(10,34,'长?')]:
        s['Nan',l,i]=(1,label,src)
        s['Nan',l,i-2]=(2,'二者之?',src)
    m["Nan",12][2]+="。11.48–12.1 对 7.42–43，二者之？"
    s["Nan",12,1]=(1,"二者之?〔承上〕",src)
    s['Gu',5,37]=(1,'迪辇?','RTref1 PDF 69')
    s['Gu',5,25]=(1,'详稳?',src)
    for l,i in [(4,8),(10,30)]:
        s['JU',l,i]=(1,'解里?','al450 PDF 181、184')
    for l,i in [(5,48),(21,41)]:
        m['Zhong',l]=['官阶','……开府仪同三司？……',f'{i}–{i+5} 对 Ling 6.17–22、PU 4.16–21，RTref1 PDF 196、210',src,
                      '同形尾部也见于其他语境。须连同开府判断。']
        s['Zhong',l,i]=(6,'开府仪同三司?',src)
    for d,l,i in [('Xu',12,32),('Gao',20,25)]:
        s[d,l,i]=(2,'将军?','RTref1 PDF 83')
        m[d,l][2]+='。Xu 12.32–33 对 Gao 20.25–26，将军异写'

def family(rows):
    for d,group in groupby(rows,lambda x:x['doc']):
        if d=='Z':
            continue
        a=list(group)
        for i,t in enumerate(a[:-1]):
            if t['num']=='247' and a[i+1]['num'].startswith('134-140'):
                yield [d,t['line'],t['slot'],a[i+1]['num'],' '.join(x['num'] for x in a[max(0,i-3):i]),' '.join(x['num'] for x in a[i+2:i+6])]

if __name__=='__main__':
    with (root/'docs/atlas/family18.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['篇','行','位247','下一块','前三块','其后四块'])
        w.writerows(family(corpus()))
