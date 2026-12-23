"""Compare surface endings, preserving the transcription and gaps."""
from itertools import groupby
from atlas_names import corpus,write,tab,section
B=('340-244-349','340-244-112')
C='028-058'
F='247-257-261-349'
def windows(rows):
    for d,g in groupby(rows,lambda t:t['doc']):
        if d=='Z':continue
        a=list(g)
        for i,t in enumerate(a):
            x=t['num']
            def get(j):
                if 0<=j<len(a) and abs(int(a[j]['line'])-int(t['line']))<=1:
                    return a[j]['num']
                return ''
            p,n=get(i-1),get(i+1)
            for base in (*B,C,F,'247-257-261-112','356-189-196-254','102-236','291','340-092'):
                if x!=base and not x.startswith(base+'-'):continue
                tags=[]
                if p==tab:tags.append('挞不衍形后')
                if p in section:tags.append('分区形后')
                if p=='227':tags.append('227后')
                if n=='340-092':tags.append('340-092前')
                if n=='028-274-197':tags.append('善前')
                yield d,t['line'],t['slot'],base,x[len(base)+1:],x,p,n,'|'.join(tags)

def annotate(m,s):
    src='第二十一批 · stems.md'
    for d,l,i in [('Nan',3,2),('Nan',28,39),('Zhong',4,29)]:
        if (d,l) not in m:m[d,l]=['引《易》','','',src,'']
        row=m[d,l]
        row[1]+='……'+('善〔积？〕，下接29行' if l==28 else '积善之家，必有余庆。')
        row[2]+=f' 第{i}位起，参大竹 2015c 例6、7'
        s[d,l,i]=(1,'善',src)
        if l!=28:s[d,l,i+1]=(1,'积',src)
    m['Nan',29]=['引《易》续','……之家，必有余庆。……','1–5 对 Nan 3.4–8',src,'引文止于福，平行串仍延续。']
    for d,l,i in [('Nan',3,4),('Nan',29,1),('Zhong',4,31)]:
        for j,g in enumerate(['家','必','有','余','福']):
            s[d,l,i+j]=(1,g,'大竹 2015c 例6、7')
    for d,l,i in [('Ling',28,7),('Nan',3,20),('DiX',48,15),('JU',9,17),('JU',5,18),('Xu',10,13),('JU',10,1)]:
        if (d,l) not in m:m[d,l]=['词形对照','……〔动作待释〕……','',src,'邻接相同不保证同义。']
        m[d,l][2]+=f' 第{i}位比对 028-058 族，见 stems.md'
        s[d,l,i]=(1,'择取?' if (d,l) in [('DiX',48),('JU',5)] else '028-058形?',src)

if __name__=='__main__':
    write('stems','篇 行 位 检索起首 余部 全形 前块 后块 环境',windows(corpus()))

def blind(rows):
    for d,g in groupby(rows,lambda t:t['doc']):
        if d in ('Z','DiX','JU'):continue
        a=list(g)
        for i,t in enumerate(a):
            x=t['num']
            if '-' not in x or '□' in x:continue
            for j in [i-1,i+1]:
                if not 0<=j<len(a) or abs(int(a[j]['line'])-int(t['line']))>1:continue
                w=a[j]['num']
                label=('B后' if w in section else '227后' if w=='227' else '') if j<i else ('340-092前' if w=='340-092' else '')
                if label:yield label,'-'.join(x.split('-')[:2]),d,t['line'],t['slot'],x,w

if __name__=='__main__':
    write('mask21','环境 起首 篇 行 位 全形 邻项',blind(corpus()))
    from collections import defaultdict
    endings=defaultdict(set)
    for t in corpus():
        k,_,end=t['num'].rpartition('-')
        if k and t['doc']!='Z':endings[k].add(end)
    print('三尾齐见',sorted(k for k,v in endings.items() if {'020','341','361'}<=v))
