"""Enumerate same-length windows with exactly one divergent complete block."""
import csv
from collections import defaultdict,Counter
from atlas_source import corpus,root

def windows(rows,width):
    byline=defaultdict(list)
    for r in rows:
        if r['doc']!='Z':
            byline[r['doc'],int(r['line'])].append(r)
    for (d,l),rs in byline.items():
        for i in range(len(rs)-width+1):
            win=rs[i:i+width]
            if all(t['ok']=='1' for t in win):
                yield (d,l,i+1),rs[0]['work'],tuple(t['num']for t in win)

def find(rows,width):
    groups=defaultdict(list)
    ws=list(windows(rows,width))
    result=[]
    for j in range(width):
        groups.clear()
        for loc,w,k in ws:
            frame=k[:j]+k[j+1:]
            for p,y,x in groups[frame]:
                if w!=y and x!=k[j]:
                    result.append([width,*p,*loc,j+1,x,k[j]])
            groups[frame].append((loc,w,k[j]))
    counts=Counter(w for loc,w,k in ws)
    count=(len(ws)**2-sum(v*v for v in counts.values()))//2
    print(width,len(ws),count,len(result))
    return result

def run():
    a=corpus()
    result=[]
    for width in (12,11,7):
        result.extend(find(a,width))
    with (root/'docs/atlas/parallel.csv').open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('长度 甲篇 甲行 甲起 乙篇 乙行 乙起 差异序位 甲块 乙块'.split())
        w.writerows(result)
    assert [12,'DiX',12,16,'KL',4,21,6,'188-246','188-169'] in result
    assert [7,'Gao',1,6,'DiX',24,7,3,'188-169','188-246'] in result
    assert [11,'Hu',26,33,'KL',5,5,9,'334-262-018','334-262-140'] in result
    for x in result:
        if x[0]>=11:print(x)
    forms=defaultdict(list)
    for r in a:
        if r['ok']=='1' and r['doc']!='Z':
            forms[r['num']].append('.'.join(str(r[k]) for k in ('doc','line','slot')))
    with (root/'docs/atlas/alternations.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('含169 含246 替换位 甲数 乙数 甲地址 乙地址'.split())
        for k,v in sorted(forms.items()):
            for i,c in enumerate(k.split('-')):
                if c!='169':continue
                t=k.split('-')
                t[i]='246'
                z='-'.join(t)
                if z in forms:
                    w.writerow([k,z,i+1,len(v),len(forms[z]),' '.join(v),' '.join(forms[z])])

def annotate(manual,special,lines):
    for row in """Hu 26|夫人父系|……夫人，出仲父房，……宰相之女？|33–43 对 KL5.5–15，仅第九块异|父名末块异，不能仅据此认定同一人。
DiX 13|盖·次妻父系|……夫人，仲父房……宰相之女？|1–11 对 Hu26.33–43，另见吴英喆、Janhunen 2010 第86页|人名第二块、宰相之写法都不同。真伪有争议。
Ling 6|列衔|……开府仪同三司、检校太……？|17–25 对 PU4.16–24|第二块异，下一块262与180不同，不补师。
Gao 23|授职|……虎军上将军？……授……|15–19 对 JU1.9–13，21授|左邻异，不据玦志补龙。授予对象待核。
Hu 28|女儿列次|……女儿二……|42–44 对 Ling24.3–5，接29.6–7婚配候选|45与另两篇长字不同，暂不排定长幼。
Ling 24|女儿列次|……女儿三，长……？|3–6 对 Xiang18.5–8，参 Hu28.42–44|所比详稳志真伪有争议，三人身份待核。
Nan 8|列子及职名|……子……详稳？……|14–17 对 Gu5.22–25，26再见末块|复现可支持切分，不能由同衔确定同人。
Nan 10|列子及职名|……子……太……|35–39 对 Gu5.31–35|同序列在另一篇名录出现，末块不据字面补全。
Nan 12|子女分支|……子女二……〔名衔？〕……夫人……|2–3、5–9 对 Gu6.4–8，25夫人|4与对篇前一块异，不移入子字。
Gu 6|续列子嗣|……子，〔名衔？〕……|3–8 对 Nan12.5–9，35复现第4块|平行串从4开始，35以后分歧，不确指同人。""".splitlines():
        key,f,b,c,e=row.split('|')
        d,l=key.split()
        assert (d,int(l)) not in manual
        manual[d,int(l)]=[f,b,c,'未独立对史',e]
    for d,l,u in [('KL',4,21),('DiX',12,16),('KL',5,5),('Hu',26,33),('DiX',13,1)]:
        first=l in (4,12)
        gloss=['人名?','人名续?','夫人','兄','弟之']+(
            ['季?','父之?','谢?','六?','太','尉之','女儿?'] if first else
            ['仲?','父之?','人名?','人名续?','宰相之?','女儿?'])
        assert lines[d,l][u+len(gloss)-2]['num']=='311-168'
        for i,g in enumerate(gloss):
            special[d,l,u+i]=(1,g,'夫人父系平行文试分')
        if first or d=='KL':
            m=manual[d,l]
            m[2]+=f'。{u}–{u+len(gloss)-1} 对照'+(' DiX12、KL4，试读季父房谢六太尉之女' if first else ' Hu26、DiX13，试读宰相之女')
            m[4]+=' 女为关系推断，人名拟音未定。'
    for d,l,u in [('Gao',1,6),('DiX',24,7)]:
        for i,g in enumerate(['兄','弟之','季?','父之?','秦','王之','房?']):
            special[d,l,u+i]=(1,g,'秦王房平行文试分')
        manual[d,l][2]+=f'。{u}–{u+6} 对读 Gao1、DiX24，疑季父秦王房'
    for d,l,u,n,g in [('Ling',6,17,8,'开府仪同三司检校?'),('Gao',23,15,5,'虎军上将军?'),('Hu',28,42,3,'女儿二?'),('Ling',24,3,4,'女儿三长?'),('Nan',8,17,1,'详稳?')]:
        special[d,l,u]=(n,g,'平行文试分')

if __name__=='__main__':run()
