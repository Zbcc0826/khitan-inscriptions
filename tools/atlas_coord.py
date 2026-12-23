"""Exact blocks and alternative boundaries near coordinated negatives."""
from atlas_modal import A,B,stretches,loc
from atlas_names import corpus,write
D='254-257-020'
N='251-154'
R='098-194'
def scan(rows):
    terms=[]
    dates=[]
    for seq in stretches(rows):
        a=[t['num'] for t in seq]
        for i,x in enumerate(a):
            def get(j):
                return a[i+j] if 0<=i+j<len(a) else ''
            tag=''
            if x==A:tag='A'
            elif x.endswith('-236-090-262'):tag='首字异'
            elif x=='210-236' and get(1)=='131-262':tag='分写近形'
            elif x in (B,D):tag='B' if x==B else '首字254'
            elif x.startswith((B+'-',D+'-')):tag='带尾另计'
            elif x==N:tag='代形'
            elif x.endswith('-051-098') and x.count('-')==3 and '□' not in x:tag='四字同尾'
            if tag:
                q=next((j for j in range(1,26) if get(j)=='247-165'),None)
                terms.append([loc(seq[i]),tag,x,get(-2),get(-1),get(1),get(2),
                             q or '',loc(seq[i+q]) if q else ''])
            if seq[i]['doc']=='Zhong' and x in ('122','122-205'):
                j=next((k for k in range(1,10) if get(k).startswith(('247-257-261-','254-257-261-'))),None)
                dates.append([loc(seq[i]),get(-2),get(-1),x,get(1),int(get(1)==R),
                              j or '',loc(seq[i+j]) if j else '',get(j) if j else ''])
    return terms,dates

def annotate(m,s):
    src='第二十四批 · coord.md'
    def note(d,l,i,g,reason):
        row=m.setdefault((d,l),['对照例','……〔局部待释〕……','',src,'保留底表原编号。'])
        row[2]+=f' {i}位{reason}，见 coord.md'
        s[d,l,i]=(1,g,src)
    for d,l,i in [('Nan',16,28),('Dao',18,17)]:
        note(d,l,i,'A义未定?', '未紧接否定词之后')
    for d,l,i in [('DiX',37,8),('DiX',40,2),('Ren',21,14),('Xuan',10,8)]:
        note(d,l,i,'记或授?', 'B的非成对环境')
    for d,l,i in [('JU',27,18),('JU',43,3),('DiX',37,9)]:
        note(d,l,i,'代或世?', '检验B后断句')
    for d,l,i in [('JU',43,19),('Xiang',39,36)]:
        note(d,l,i,'记述前项?', '先与后一个记述动词合读')
    note('Nan',36,33,'046或020?', '对照仁先69校记497，暂不改字')
    note('Xu',58,20,'首字129?', '与A同尾，排印首字不同')
    for l,i in [(20,17),(20,57),(21,15)]:
        note('Zhong',l,i,'引出加阶?', '后有独立授予形')
    for l,i in [(20,14),(20,54),(21,12),(35,20)]:
        note('Zhong',l,i,'天眷年号成分?', '对照纪年及授阶')
    m['Zhong',20][1]='十五年……〔天眷〕元年……将军……〔天眷〕二年……'
    m['Zhong',20][4]='年号依旧释与逐年顺序试补。098-194待释。'
    m['Zhong',21][1]='……〔天眷〕三年……〔特进？〕……开府仪同三司？……'
    m['Zhong',35][1]='……〔天眷〕二年……'
    m['Zhong',35][4]='年后不接098-194。'
    m['Gu',21][4]='A、B旧说见 RTref2 PDF 122、155。并列结构不决定词义。'
def quotes(rows):
    for seq in stretches(rows):
        a=[t['num'] for t in seq]
        for i,x in enumerate(a):
            if x!='247-165':continue
            w=['']*max(0,3-i)+a[max(0,i-3):i]
            double=all(t.startswith('052-334-') for t in w[1:])
            tail=w[0].count('-')==3 and w[0].endswith('-051-098') and '□' not in w[0]
            j=next((j for j in range(i-1,max(-1,i-26),-1) if a[j]==B),None)
            yield loc(seq[i]),*w,int(double),int(tail),loc(seq[j]) if j is not None else '',i-j if j is not None else ''

if __name__=='__main__':
    write('quotes24','曰位 前三 前二 前一 双记述 四字同尾 前25块最近B 距离',quotes(corpus()))
    terms,dates=scan(corpus())
    write('coord','位置 组 全形 前二 前一 后一 后二 至曰距离至多25 曰位',terms)
    write('years24','年位 前二 前一 年形 后一 后接待释形 至授予形距离至多9 授予位 授予形',dates)
