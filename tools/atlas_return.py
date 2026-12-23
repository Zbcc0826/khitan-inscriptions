"""Search exact block shapes and a boundary-independent office sequence."""
import csv
from itertools import groupby
from atlas_source import corpus, root

office='028-289-133-339-226-251-101-097-142-131-152-205'

def scan(rows):
    for doc,group in groupby(rows,lambda r:r['doc']):
        if doc=='Z':
            continue
        items=list(group)
        a=[r['num'] for r in items]
        for i,r in enumerate(items):
            x=a[i]
            pair=a[i:i+2]
            tags=[]
            if x in ('189-082.1','295-016-339','295-016-020','340-262-104','262-339'):
                tags.append(x)
            if x.startswith('280-020-'):
                tags.append('280组')
            if pair==['028-289','133-339']:
                tags.append('枢密形')
            if pair==['332-254','101-097']:
                tags.append('官众同形')
            if x=='101-097' and len(pair)==2 and pair[1].startswith('142-'):
                tags.append('同接142')
            for tag in tags:
                yield [tag,doc,r['line'],r['slot'],' '.join(a[max(0,i-3):i]),x,' '.join(a[i+1:i+6])]
        flat=[(s,i,j) for i,x in enumerate(a) for j,s in enumerate(x.split('-'))]
        signs=[t[0] for t in flat]
        target=office.split('-')
        for k in range(len(flat)-len(target)+1):
            if signs[k:k+len(target)]==target:
                _,i,start=flat[k]
                _,end,last=flat[k+len(target)-1]
                yield ['十二原字',doc,items[i]['line'],items[i]['slot'],str(start+1),' '.join(a[i:end+1]),str(last+1)]

def annotate(m,s):
    src='第十六批·跨碑拟读'
    m['Xu',12]=['职掌候选','……北院……枢密院同知？……','7–12 对 Nan 20.16–20',src,'末两块在 Nan 合书。也可能是共同掌事，未坐实官名。']
    m['Nan',20][1]='南院同知？……枢密院同知？……北院林牙，任。'
    m['Nan',20][2]+='。10–11、16–20 对 Xu 12.7–12'
    for d,l,i,n in [('Xu',12,7,2),('Nan',20,16,1)]:
        s[d,l,i]=(3,'枢密院?',src)
        s[d,l,i+3]=(1+n,'同知?',src)
    s['Nan',20,10]=(2,'同知?',src)
    s['JU',14,10]=(2,'同知?',src)
    m['JU',14][1]='南院同知？……病……〔成？〕'
    m['JU',14][2]+='。8–11 对 Nan 20.8–11，少末字205'
    s['PU',11,16]=(1,'居而?',src)
    s['PU',11,18]=(1,'归后未释',src)
    m['PU',11][2]+='。16–18 对 JU 28.36–38、19.8–9'
    m['JU',28][2]+='。36–44 对 PU 11.16–18，官职段参吴本 PDF 195'

if __name__=='__main__':
    with (root/'docs/atlas/return.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['条件','篇','行','位','前三或起字序','中心','后五或止字序'])
        w.writerows(scan(corpus()))
