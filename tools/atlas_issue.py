"""Census of two negative endings and their controls in the small-script layer."""
import csv
from collections import defaultdict
from atlas_source import corpus,root

P='295-097-244'
C={'162-341','162-347','162-361'}
R={'052-334-341','052-334-347','052-334-361'}
NEG={'146','336'}

def scan(rows):
    docs=defaultdict(list)
    for r in rows:
        if r['doc']!='Z':
            docs[r['doc']].append(r)
    for d,rs in docs.items():
        a=[r['num'] for r in rs]
        for i,k in enumerate(a):
            def block(j):
                return a[j] if 0<=j<len(a) else ''
            def loc(j):
                t=rs[j]
                return f"{d}.{t['line']}.{t['slot']}"
            if k==P:
                x,y=block(i+1),block(i+2)
                tag='其他'
                if x in NEG:
                    tag='C' if y in C else 'R' if y in R else '否定后其他'
                if x in ('019','020-327'):
                    tag='无' if x=='019' else '有'
                end=i+(2 if x in NEG else 1 if tag in ('有','无') else 0)
                yield ['P',loc(i),block(i-1),k,x,y,tag,loc(min(end,len(a)-1)),block(end+1)]
            if k in R:
                tag='否定' if block(i-1) in NEG else '其他'
                yield ['R',loc(i),block(i-3),block(i-2),block(i-1),k,tag,loc(i),block(i+1)]

def run():
    with (root/'docs/atlas/issue.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('检索点 地址 甲 乙 丙 丁 分组 末位 后继'.split())
        w.writerows(scan(corpus()))

def annotate(manual,special,lines):
    for row in """Gao 5|分支存嗣|……有后，第三……有后，第四……|12–14、23–25|只据有无句，不能分定各房人数。|12-13有后 14第三 23-24有后 25第四
Gao 6|存嗣转下一人|……大王，无后……|6–9|未分无子与无在世后人。|6-7大王 8-9无后?
Gao 7|配偶及存嗣|……夫人，有后……夫人，有后……|4–6、16–18|有后不等于后代全数列名。|5-6有后 17-18有后
Gao 8|对照存嗣|……夫人，无后……有后……|1–3 对15–16|两处所指可能不同，不能抵消。|2-3无后? 15-16有后
Gao 11|子与后嗣|……子，无后？……第三……|9–11、22|也可能将子及后嗣合读作同一名词组。|10-11无后? 22第三
Xiang 9|兄弟分支与省记|……长兄……无后？第二兄……〔孙辈？〕后嗣未录？弟……|11–15 对29–33，后者对 KL7.4–7|仅据本篇两种句尾分读，仍可都指未记或无后。|7长 8兄 11男性称谓? 12-14无后? 15第二? 16兄 29孙辈? 30后嗣? 31不? 32记? 33弟
Xiang 10|承接弟支|……无后？……|5–7 对9.12–14|前一位残，不按另两例补男性称谓。|5-7无后?
Xiang 14|长子分支|……男儿四，长……无后？|28–35 接15.1，15.2转第二|该句跨行，不能在本行独断。有争议的录文。|28子女 29男 30四 31长 33男性称谓? 34后嗣? 35不?
DiX 26|后嗣转幼妻|……无后？……幼妻之女……|18–20、21–24|336形单列。17可能指父，前后并非必属同一人。|18后嗣? 19不? 20有? 21幼 22-23妻之? 24女?
Gu 19|四人混排列次|〔接18末〕四，长……第二……第三……第四……|1–13 对16.17–28|前三项名后均有170，第四换女性称谓。不可按四一概判男性。|1四 2长男? 4男性称谓? 5第二 7男性称谓? 8第三 10男性称谓? 11第四 13小姐?""".splitlines():
        key,f,b,c,e,s=row.split('|')
        d,l=key.split()
        l=int(l)
        assert (d,l) not in manual
        ref={'Gao':'参 RTref1 相应行','Gu':'参 al2 PDF 199页'}.get(d,'参 al456，真伪有争议')
        manual[d,l]=[f,b,c,ref,e]
        import re
        for item in s.split():
            u,v,g=re.fullmatch(r'(\d+)(?:-(\d+))?(.+)',item).groups()
            special[d,l,int(u)]=(int(v or u)-int(u)+1,g,'后嗣对读，参逐行依据')
    for d,l,note,marks in [
        ('Gao',12,'12–13 无后？14第二妻。',[(12,2,'无后?')]),
        ('KL',7,'4–7 〔孙辈？〕后嗣未录？对 Xiang9.29–32，另解无后。',[(4,1,'孙辈?'),(5,1,'后嗣?'),(6,1,'不?'),(7,1,'记?')]),
        ('Xiang',15,'1承14末或为无后句尾，2转第二。',[(1,1,'有?'),(2,1,'第二?')]),
        ('Xu',52,'27–30 子嗣未有，见 RTref2 PDF 190页。',[(27,2,'子嗣'),(29,1,'不'),(30,1,'有')]),
        ('JU',7,'21–23 吴本嗣未居。对 KL7.4–7，另试嗣未录，保留原旁注。',[]),
        ('Hu',29,'RTref2 PDF 142页已将三人系于长女，189–190页又有异解。12或为有、在。',[(12,1,'有／在?')]),
        ('Gu',16,'al2 PDF 199页已有闻哥娘子、昭明郎君、文安娘子三人之释。',[(18,2,'闻哥'),(22,2,'昭明'),(24,1,'郎君'),(26,2,'文安')]),
        ('Gu',17,'据 al2 PDF 199页改定为姐妹列次，接18行。',[(9,1,'小姐?'),(23,1,'小姐?')]),
        ('Gu',18,'3和13为第三、第四，接上行两姐妹。',[(3,1,'第三'),(5,1,'小姐?'),(13,1,'第四'),(15,1,'小姐?')])]:
        manual[d,l][2]=manual[d,l][2].rstrip('。')+'。'+note
        for u,n,g in marks:
            special[d,l,u]=(n,g,'参逐行依据')
    manual['Hu',29][1]='……嫁。早亡所指未决，子女三，有／在？幼女……嫁。大安七年……九月……'
    manual['Hu',29][3:]=['吴英喆 2012 第112页及 RTref2 第646、693–694页','早亡可属长女或三个孩子，不能判定死者。']
    manual['Gu',17][0]='姐妹列次'
    manual['Gu',17][4]='与上行三个孩子分列。'
    manual['KL',7][1]='〔后嗣未录？〕'+manual['KL',7][1]
    manual['Xu',52][1]+='子嗣未有……'

if __name__=='__main__':
    run()
