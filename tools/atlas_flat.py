"""Maximal exact cross-document matches irrespective of block boundaries."""
import csv,re
from itertools import groupby,combinations
from collections import defaultdict
from atlas_source import root,corpus

def flatten(rows):
    docs={}
    for d,g in groupby(rows,lambda r:r['doc']):
        if d=='Z': # separate large-script namespace, only one witness
            continue
        assert d not in docs
        a=docs[d]=[]
        prev=None
        for r in g:
            line=int(r['line'])
            if prev is not None and line>prev+1:
                a.append((None,'gap',1,1))
            prev=line
            parts=r['num'].split('-')
            for j,x in enumerate(parts,1):
                a.append((x if re.fullmatch(r'\d+(?:\.\d+)?',x) else None,
                          r['line']+'.'+r['slot'],j,len(parts)))
    return docs

def matches(docs,n=6):
    index=defaultdict(list)
    for d,a in docs.items():
        for i in range(len(a)-n+1):
            key=tuple(x[0] for x in a[i:i+n])
            if None not in key:
                index[key].append((d,i))
    for pairs in index.values():
        for (d,i),(e,j) in combinations(pairs,2):
            if d==e:
                continue
            a,b=docs[d],docs[e]
            if i and j and a[i-1][0] and a[i-1][0]==b[j-1][0]:
                continue
            k=n
            while i+k<len(a) and j+k<len(b) and a[i+k][0] and a[i+k][0]==b[j+k][0]:
                k+=1
            yield d,i,e,j,k

def describe(a,i,k):
    u=a[i:i+k]
    cuts=[str(t) for t,s in enumerate(u[:-1],1) if s[2]==s[3]]
    return [u[0][1]+'/'+str(u[0][2]),u[-1][1]+'/'+str(u[-1][2]),'|'.join(cuts)]

def table(docs):
    for d,i,e,j,k in sorted(matches(docs),key=lambda x:-x[-1]):
        a,b=describe(docs[d],i,k),describe(docs[e],j,k)
        yield [k,'异' if a[2]!=b[2] else '同',d,*a,e,*b]

if __name__=='__main__':
    with (root/'docs/atlas/flat.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('原字数 内界 甲 起甲 止甲 切分甲 乙 起乙 止乙 切分乙'.split())
        w.writerows(table(flatten(corpus())))

def manage(docs):
    for d,a in docs.items():
        for i in range(len(a)-2):
            if [x[0] for x in a[i:i+3]] not in (['142','131','152'],['142','131','337']):
                continue
            k=i+3
            def fmt(part):
                return ''.join((' ' if j==1 else '-')+(s or '□') for s,_,j,_ in part).strip()
            yield [d,a[i][1],a[i][2],fmt(a[max(0,i-8):i]),fmt(a[i:k]),fmt(a[k:k+6])]

if __name__=='__main__':
    with (root/'docs/atlas/manage.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['篇','行位','块内序','前八原字','中心','后六原字'])
        w.writerows(manage(flatten(corpus())))

def annotate(m,s):
    src='第十七批·跨块对读'
    def add(d,l,title,reading,evidence,note,parts):
        if (d,l) in m:
            m[d,l][1]+='〔'+reading+'〕'
            m[d,l][2]+='。'+evidence
            m[d,l][4]+=note
        else:
            m[d,l]=[title,reading,evidence,src,note]
        for i,n,g in parts:
            s[d,l,i]=(n,g,src)
    add('Nan',25,'职掌与病况','……塌母里城之度使？……受命掌其事？……病……',
        '21–27 对 JU 16.45–48、Gao 24.23–25，RTref1 PDF 259',
        '本库23作247-245，书作247-246。不可据职掌补同知。',[(21,2,'塌母里城之?'),(23,2,'度使之?'),(26,1,'掌事者?'),(27,1,'授?')])
    add('JU',16,'','45–48 林牙之事，授掌事者？','45–48 对 Nan 25.23–27，RTref1 PDF 199、222',
        '不定为林牙本人。',[(45,1,'林牙之?'),(47,1,'掌事者?'),(48,1,'授?')])
    for l,i,t in [(24,23,'同知之'),(26,26,'奉圣州')]:
        add('Gao',l,'职掌','……'+t+'事，受命掌之？',f'{i}–{i+2} 对 Nan 25.25–27，RTref1 PDF 117、125、279',
            '此处为337，不能据平行文改作152。',[(i,1,'事'),(i+1,1,'掌事者?'),(i+2,1,'授?')])
    add('Xiang',11,'职掌待考','……北院林牙……〔同？〕知掌之？……','30–33 对 JU 20.37、Gao 24.24',
        '100-097 仅一例，与101-097分列。28残，不把林牙直接接到此处。',[(30,1,'同?'),(31,2,'知掌之?')])
    for d,l,i,n in [('Xuan',3,30,2),('Dao',2,26,1)]:
        add(d,l,'撰者署衔','……臣耶律固？',f'{i}至行末，对另一哀册及 Nan 2.15–16，RTref1 PDF 175、285',
            '署式可共用，不作独立事件。',[(i,n,'臣?'),(i+n,2,'耶律固?')])
    for d,l,i,n in [('Hu',11,26,2),('Gao',14,8,1),('Nan',15,9,1)]:
        add(d,l,'补职候选','……补印牌司郎君？……',f'{i}–{i+n+2} 对 JU 12.60–13.2，RTref1 PDF 82',
            '补也可表示增补，不能确定是否初任。',[(i,1,'印'),(i+1,n,'牌司之'),(i+n+1,1,'郎君'),(i+n+2,1,'补?')])
    add('Xu',25,'职衔','……迁？〔残〕南府宰相……','10–14 对 Gao 25.14–18，RTref1 PDF 96、193',
        '11 不补。南有两种拼写。',[(10,1,'迁?'),(12,3,'南府宰相?')])
