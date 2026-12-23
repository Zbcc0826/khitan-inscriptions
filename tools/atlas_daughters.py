"""Daughter lists. Compare complete blocks without joining broken spellings."""
import csv
from collections import defaultdict
from atlas_source import corpus, root

def scan(rows):
    docs=defaultdict(list)
    for r in rows:
        if r['doc']!='Z':
            docs[r['doc']].append(r)
    def loc(r):
        return f"{r['doc']}.{r['line']}.{r['slot']}"
    for d,rs in docs.items():
        a=[r['num'] for r in rs]
        for i,k in enumerate(a):
            if k in ('133-253-118','133-255-118','133-252-118','133-174-118'):
                kind='长位候选'
            elif k=='021-247' and a[i+1:i+2]==['134']:
                kind='女二直连'
            elif k=='162-123' and a[i+1:i+2]==['019']:
                kind='早亡候选'
            elif k=='311-151-290' and a[i+1:i+2]==['166']:
                kind='子女三'
            elif k=='248-118':
                kind='幼位对照'
            elif k=='162-361':
                kind='未决块'
            else:
                continue
            def hits(pred):
                return ' '.join(loc(rs[j]) for j in range(i+1,min(i+41,len(rs))) if pred(a[j]))
            yield [kind,loc(rs[i]),k,' '.join(a[max(i-2,0):i]),' '.join(a[i+1:i+4]),
                   hits(lambda v:v.startswith('372-366-')),hits(lambda v:v=='248-118'),
                   hits(lambda v:v in ('162-236-361','162-236-341')),min(40,len(rs)-1-i)]

def run():
    rows=list(scan(corpus()))
    with (root/'docs/atlas/daughters.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('检索组 位置 块 前二 后三 后见婚配形 后见幼形 后见第二形 实查后位'.split())
        w.writerows(rows)

def annotate(manual,special,lines):
    for row in """Hu 27|配偶转长子|妻乌卢本娘子……今五十一。男儿二，长……|32–49 接28.1–6|年岁属妻，行尾长字领下行姓名。|32-33妻 34乌卢本 35娘子 42今 43岁 44五十 45一 46-47男儿 48二 49长
Hu 28|长子一家转二女|罗汉奴，年三十四……次子杨皙，年十八……女儿二，长……|1–6、27–32、42–46 接29.1|16起是长子一支，不能把这一行的儿女数全部相加。|1-3罗汉奴 4岁 5三十 6四 27小 28-29杨皙 30岁 31十 32八 42-43女儿 44二 45长女? 46长女名
Hu 29|二女婚配转葬期|……嫁。〔长女？〕早已不在。子女三〔所属待核〕……幼女……嫁。大安七年……九月……|6–7 对21–22，8–9 对 Xiang15.18、16.21，13 对 PU15.34，23起转纪年|三疑属长女一支。12未释，亦可能另起一句。未定谁先亡。|6郎君于? 7嫁? 8-9早已不在? 10子女? 11三 13幼女? 14幼女名 17秦 18王之 21郎君于? 22嫁? 23-24大安 25七 26年 31九 32月
Hu 30|葬仪与在场亲属|妻乌卢本娘子，子女〔列名〕罗汉奴、杨皙……|1–10 回指27.32–35、28.1–3及28.28–29|没有据此断言两女均已亡。|1-2妻 3乌卢本 4娘子 5子女 6-8罗汉奴 9-10杨皙
Xu 51|两女婚配|女二，长女福德……将军……嫁……|17–21、36–42 对 PU15.20–29，续52行|长字中部255保留。43残，不补次或幼。|17女 18二 19长女? 20-21福德 41军于? 42嫁?
Xu 52|第二婚配谓语|……嫁……|9–10 对51.41–42，两处末块相同|两处谓语支持分列，但换人的确切位置有残。|10嫁?
Gao 12|分列男女数|第二妻……子女，男四、女二……|14–16、25–29 对 PU14.29–34|数字只限本支，30不见长女标记。|14第二 15-16妻 25子女 26男 27四 28女 29二
Xu 47|子女计数后转列名？|……女二，长……军……妻……|24–26、30、34–35 对 PU14.33–37|26用133-186，或已转列男儿。前两位残，不能补人数。|24女 25二 26长?
Zhong 30|三人列次|……子女三，长……第二……第三……|5–11 对 KL7.28–35 及 Gao5.3、5.14|末尾341使男性解释可取，但不能单凭三字确定性别。|5子女 6三 7长? 9第二 11第三?
Gu 17|另起女性排行？|……长……夫人……第二……|7、16、21 对16.17–21|上行已见长和第二，本行可能嵌套另一支，不能排为同一组三人。|7长女? 16夫人 21第二?""".splitlines():
        key,f,b,c,e,gloss=row.split('|')
        d,l=key.split()
        l=int(l)
        ref={'Hu':'吴英喆 2012 第111–112页，夹句为试读','Xu':'许51–52参乌拉熙春 2004 PDF 180、184页'}.get(d,'未独立对史')
        manual[d,l]=[f,b,c,ref if key!='Xu 47' else '未独立对史',e]
        for item in gloss.split():
            import re
            u,v,g=re.fullmatch(r'(\d+)(?:-(\d+))?(.+)',item).groups()
            special[d,l,int(u)]=(int(v or u)-int(u)+1,g,'二女对读，参逐行依据')
    for d,l,positions,note in [
        ('Zhong',29,[(8,'女'),(11,'长女?'),(17,'嫁?'),(19,'幼女?')],'8–19 女二，长……嫁……幼……，参乌拉熙春 2004 PDF 180页。31又见长，慎分支。'),
        ('Gu',16,[(17,'长女?'),(20,'娘子?'),(21,'第二?'),(25,'第三?'),(28,'娘子?')],'15–28 子女三，长……娘子，第二……第三……娘子。21为341尾，25为361尾，或男女混排。')]:
        manual[d,l][2]+='。'+note
        for u,g in positions:
            special[d,l,u]=(1,g,'二女对读，参逐行依据')

if __name__=='__main__':
    run()
