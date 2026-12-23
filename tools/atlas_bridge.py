"""Audit direction and distance of neighbours in the small-script layer."""
from atlas_names import corpus,write
from itertools import groupby

def scan(rows):
    for d,g in groupby(rows,lambda t:t['doc']):
        if d=='Z':continue
        a=list(g)
        for i,t in enumerate(a):
            def get(n):
                if not 0<=i+n<len(a):return ''
                for j in range(min(i,i+n),max(i,i+n)):
                    if abs(int(a[j+1]['line'])-int(a[j]['line']))>1:return ''
                return a[i+n]['num']
            x=get(0)
            if not (x.startswith(('227-','028-058-')) or x in
                {'227','340-092','076-189-011','162-257-140','150-123','244-092-236-349-341'}):continue
            tags=[]
            if get(1)=='146':tags.append('未前')
            if get(2)=='076-189-011':tags.append('隔一至后形')
            if get(1).startswith('150-'):tags.append('紧接150形')
            if get(-1)=='227':tags.append('227后')
            if get(-2)=='227':tags.append('227隔一')
            if get(1)=='340-092':tags.append('340-092前')
            if get(1).startswith('052-334-') and get(2)=='317-245':tags.append('志铭前')
            yield d,t['line'],t['slot'],x,get(-2),get(-1),get(1),get(2),'|'.join(tags)

def annotate(m,s):
    src='第二十二批 · bridge.md'
    def add(d,l,i,g,note):
        row=m.setdefault((d,l),['平行句复核','……〔局部待释〕……','',src,'只比位置，不补全句。'])
        row[2]+=f' {i}位{note}，见 bridge.md'
        s[d,l,i]=(1,g,src)
    m['JU',37][1]='〔岂不谓之大孝？〕……酒……〔岂不谓之大笃义？〕……礼、文……'
    m['JU',37][4]+=' 反问为句级试读，另可能是无人不称。'
    for i in (4,39):
        s['JU',37,i]=(1,'谓?',src)
    for d,l,i in [('Nan',21,19),('JU',24,4)]:
        add(d,l,i,'动作待分?', '隔一块接后形')
    add('JU',24,21,'推许或列举?', '对三传，可能另起下句')
    for d,l,i in [('Dao',8,11),('Ren',22,17),('JU',41,11)]:
        add(d,l,i,'交代撰作?', '150起首，非曰的确译')
    for d,l,i in [('Nan',29,15),('Gu',20,14),('JU',24,47),('JU',36,51),('JU',37,35),('JU',38,35),('JU',39,25)]:
        add(d,l,i,'否定前项?', '后接146，否定义归后块')
    for d,l,i in [('DiX',48,16),('Ling',28,8),('Dao',30,27),('Dao',33,4),('Xu',59,15)]:
        add(d,l,i,'句界待定?', '340-092未定词类')
    for d,l,i in [('Hu',29,20),('DiX',48,17)]:
        add(d,l,i,'名衔或动作?', '另篇同形，未据此认人')
    for d,l,i in [('DiX',48,15),('JU',5,18)]:
        s[d,l,i]=(1,'选取或评列?',src)
if __name__=='__main__':
    write('bridge','篇 行 位 全形 前二 前一 后一 后二 观察',scan(corpus()))

def controls(rows):
    for d,g in groupby(rows,lambda t:t['doc']):
        if d=='Z':continue
        a=list(g)
        for t,u in zip(a,a[1:]):
            x,y=t['num'],u['num']
            if int(u['line'])-int(t['line'])>1 or '□' in x:continue
            if x in ('227','227-334'):cat=x
            elif x.startswith('227-'):cat='其他227起首'
            elif x.endswith('-334'):cat='其他334收尾'
            else:continue
            yield d,t['line'],t['slot'],cat,x,y,int(y=='146'),int('□' in y)
if __name__=='__main__':
    write('controls22','篇 行 位 分组 全形 后块 后接146 后块含缺',controls(corpus()))

def praise(rows):
    for d,g in groupby(rows,lambda t:t['doc']):
        if d=='Z':continue
        a=list(g)
        for i,t in enumerate(a[:-6]):
            seq=a[i:i+7]
            if any(int(y['line'])-int(x['line'])>1 for x,y in zip(seq,seq[1:])):continue
            w=[v['num'] for v in seq]
            if w[:4]==['349-140-341','227-334','146','133-186'] and w[5:]==['283-361','076-131-152']:
                for j,u in enumerate(a[:-1]):
                    if u['num']=='133-186' and a[j+1]['num']==w[4]:
                        yield d,t['line'],t['slot'],*w,u['line'],u['slot'],int(j<i)

if __name__=='__main__':
    write('praise22','篇 行 位 前项 待释 否定 大 变项 谓形 末块 同组行 同组位 是否在前',praise(corpus()))
