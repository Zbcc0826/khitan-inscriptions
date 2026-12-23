"""Compare endings without merging reconstructed roots or crossing gaps."""
from atlas_modal import A,B,stretches,loc
from atlas_names import corpus,write

def scan(rows):
    endings,quotes=[],[]
    patterns=[('AB',['146',A,'146',B]),('BA',['146',B,'146',A]),
              ('近AB',['146','210-236','131-262','146',B])]
    for seq in stretches(rows):
        a=[t['num'] for t in seq]
        start=0
        for i,x in enumerate(a):
            left=a[i-1] if i else ''
            right=a[i+1] if i+1<len(a) else ''
            for tail in ['051-098','051-189-098','098-051-122','098-189-122']:
                if x==tail or x.endswith('-'+tail):
                    endings.append((loc(seq[i]),x,tail,x[:-len(tail)-1],left,right,
                                    int(left=='142-339'),int(right=='029-041-090-262')))
            if x!='247-165':continue
            lo=max(start,i-25)
            hits=[(tag,loc(seq[j]),i-j-len(p)) for tag,p in patterns
                  for j in range(lo,i-len(p)+1) if a[j:j+len(p)]==p]
            triple=a[max(lo,i-3):i]
            quotes.append((loc(seq[i]),*(hits[-1] if hits else ('','','')),
                           int(len(triple)==3 and triple[0].endswith('-051-098')),
                           int(len(triple)>=2 and all(v.startswith('052-334-') for v in triple[-2:])),
                           ' '.join(triple)))
            start=i+1
    return endings,quotes

def annotate(m,s):
    src='第二十五批 · link.md'
    for d,l,i,g,why in [
        ('JU',12,58,'就位而?','长形右接进'),('JU',24,54,'就位而?','短形右接进'),
        ('Xiang',24,5,'就位或人名?','下接进，人名说仍可成立'),
        ('Dao',14,9,'受任?','后接疑似封授形，并非进'),
        ('JU',15,25,'受命?','前接掌，与敌鲁29对读'),
        ('DiX',29,6,'受命?','前接掌，旧译有任命义'),
        ('Xiang',27,4,'受命?','前接掌，倒数第二字异'),
        ('JU',43,10,'进?','与40行同见189-290后接进，隔开否定和记述'),
        ('JU',40,41,'进?','对照43行，不能据此断为实授升迁')]:
        row=m.setdefault((d,l),['对照例','……〔局部待释〕……','',src,'只试读局部，保留其他解释。'])
        row[2]+=f' {i}位{why}，见 link.md。'
        s[d,l,i]=(1,g,src)

if __name__=='__main__':
    endings,quotes=scan(corpus())
    write('link','位置 全形 末串 余串 左邻 右邻 左掌 右进',endings)
    write('frames25','曰位 否定型 否定起点 间隔 前三带尾 双记述 末三块',quotes)
