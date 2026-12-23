"""Keep the written endings separate, then compare pairs of adjacent blocks."""
from atlas_names import corpus,write
from itertools import groupby
from collections import defaultdict

pairs=[('361','100'),('152','153'),('205','179'),('221','222')]
A='210-236-090-262'
B='247-257-020'
NEG={'146','336'}
def stretches(rows):
    for d,g in groupby(rows,lambda t:t['doc']):
        if d=='Z':continue
        seq=[]
        for t in g:
            if seq and int(t['line'])-int(seq[-1]['line'])>1:
                yield seq
                seq=[]
            seq.append(t)
        if seq:yield seq

def loc(t):
    return '.'.join(t[k] for k in ('doc','line','slot'))

def audit(rows):
    tails=defaultdict(set)
    adjacency=defaultdict(list)
    contexts=[]
    neg=[]
    for seq in stretches(rows):
        a=[t['num'] for t in seq]
        for i,x in enumerate(a):
            addr=loc(seq[i])
            if '-' in x and '□' not in x:
                stem,end=x.rsplit('-',1)
                tails[end].add(stem)
            if i+1<len(a):adjacency[x,a[i+1]].append(addr)
            if x in {'102-179','102-205','227-334','283-361','283-100',A,B,
                      '264-289-205','264-289-179','076-131-152','076-131-153'}:
                contexts.append([addr,x,' '.join(a[max(0,i-3):i]),' '.join(a[i+1:i+4])])
            if x not in NEG:continue
            for k in (2,3):
                if i+k+1>=len(a) or a[i+k] not in NEG:continue
                mid=' '.join(a[i+1:i+k])
                y=a[i+k+1]
                tag={(A,B):'AB',(B,A):'BA',('210-236 131-262',B):'近似AB'}.get((mid,y),'')
                j=next((j for j in range(i+1,len(a)) if a[j]=='247-165'),None)
                neg.append([addr,x,mid,a[i+k],y,tag,loc(seq[j]) if j else '',j-i if j else ''])
    variants=[]
    for u,v in pairs:
        for base in sorted(tails[u]&tails[v]):variants.append([base,u,v])
    hits=[]
    for (l,r),(m,n) in (pairs[:2],pairs[2:]):
        for (x,y),places in adjacency.items():
            if not (x.endswith('-'+l) and y.endswith('-'+m)) or '□' in x+y:continue
            alt=(x.rsplit('-',1)[0]+'-'+r,y.rsplit('-',1)[0]+'-'+n)
            for p in places:
                for q in adjacency.get(alt,[]):
                    if p.split('.')[0]!=q.split('.')[0]:hits.append([p,x,y,q,*alt])
    return contexts,neg,variants,hits

def annotate(m,s):
    src='第二十三批 · modal.md'
    def note(d,l,i,g,msg):
        row=m.setdefault((d,l),['平行句','……','','',''])
        row[2]+=f' {i}位{msg}，见 modal.md'
        s[d,l,i]=(1,g,src)
    for d,l,i in [('Nan',36,27),('JU',42,46),('Gu',21,33),('Xiang',39,28)]:
        note(d,l,i,'不?','试作两项并列否定')
    for d,l,i in [('Nan',36,29),('JU',43,1),('Gu',22,2),('Xiang',39,31)]:
        note(d,l,i,'不?','次项否定，AB可倒序')
    for d,l,i in [('Zhong',42,47),('Cha',11,32),('KL',18,5)]:
        note(d,l,i,'极处?', '对读102两形')
        s[d,l,i+1]=(1,'至?',src)
    m['Zhong',42]=['福与纪时','……〔可谓福至其极？〕其年其……','46–50 对 Cha 11、KL 18、JU 37，51起接下行',src,'47为补录，句读与情态均待证。']
    for d,l,i in [('Zhong',42,50),('JU',37,5),('JU',37,40),('Cha',11,37)]:
        note(d,l,i,'可?', '情态候选')
    for d,l,i in [('Zhong',42,46),('Cha',11,31)]:s[d,l,i]=(1,'福?',src)
    s['Zhong',42,49]=(1,'谓?',src)
    for i in (34,36):s['Cha',11,i]=(1,'不?',src)
    m['JU',37][4]+=' 仲恭仅支持谓形后的句尾，反问未证。'
    m['Gu',21][1]='……〔不B、不A？〕（跨22行）'
    m['Gu',21][4]='字母代表未定词义的两项。'
    for l,i in [(5,12),(11,10)]:
        note('Ye',l,i,'引语前项?', '两尾同环境')
        m['Ye',l][1]='……〔同一前项？〕曰……'

if __name__=='__main__':
    for spec,rows in zip([
        ('modal','地址 全形 前三 后三'),
        ('paired23','起位 否定一 中间 否定二 后项 类型 下个曰 距离'),
        ('ends23','共同起首 尾一 尾二'),
        ('links23','甲位 甲前 甲后 乙位 乙前 乙后')],audit(corpus())):
        write(*spec,rows)
