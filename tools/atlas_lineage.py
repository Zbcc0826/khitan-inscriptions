"""Kinship contexts, paired entries and conditional generation constraints."""
from itertools import groupby, product
import csv
from atlas_source import root, corpus

def contexts(rows):
    for d,group in groupby(rows,lambda r:r['doc']):
        if d=='Z':
            continue
        g=list(group)
        for i,t in enumerate(g):
            if t['num']!='134-140':
                continue
            left=[]; right=[]
            for step,target in [(-1,left),(1,right)]:
                k=i
                while 0<=k+step<len(g) and len(target)<4:
                    if abs(int(g[k+step]['line'])-int(g[k]['line']))>1:
                        break
                    k+=step
                    target.append(g[k]['num'])
            hit=next((j for j,x in enumerate(right[:2],1) if x in ('311-168','311-151-290')),0)
            yield d,t['line'],t['slot'],left[0] if left else '',hit,' '.join(left[::-1]),' '.join(right)

def models():
    # Each edge advances by one generation or stays in the same generation.
    for ab,bc,cd in product((0,1),repeat=3):
        yield ab,bc,cd,'相容' if cd else '冲突','相容' if cd and ab and bc else '冲突'

entries=[
 ('A','5.18–21','7.44–8.4','7.36–41','第二','郎君','178-172-366 名号或职称','首字268/270异，不能定名'),
 ('B','5.22–25','8.13–17','8.7–10','第二','详稳？','244-123-051-290 撒懒？','8.5残，不能直接连成父子'),
 ('C','5.26–30','8.38–43','8.34–35','第二','采访','吼，接9.32–33','采访不是唯一身份标记'),
 ('D','5.31–35','10.34–39','10.27–31','长','太师','何鲁不，字斜宁？','太师非卷77独立所证'),
 ('E','5.36–6.2','11.24–28','11.18–22','未定','170','迪辇？','孙的先行词未定，141-361与247-302-361不同'),
 ('F','6.3–9','12.2–9','11.41–47','幼？','太师','028-327-073-222 起名衔','两篇前块不同，不能确认同人'),
 ('G','6.35–7.3','12.32–34、12.46–13.5','12.21–25','未定','太师','孙或子女分支','跨段参照，非逐字平行')]

def annotate(m,s):
    ref='第十九批·家系对读'
    def mark(d,l,i,n,g,source=ref):
        s[d,l,i]=(n,g,source)
    for d,l,i in [('Gu',5,27),('Nan',8,40)]:
        mark(d,l,i,2,'曷鲁本·吼?', 'Kane PDF 54、101')
        mark(d,l,i+2,2,'采访','Kane PDF 101、146')
    for d,l,i in [('Gu',5,32),('Nan',10,36)]:
        mark(d,l,i,1,'斜宁?',ref)
        mark(d,l,i+1,1,'何鲁不?', 'Kane PDF 54、210')
        mark(d,l,i+2,2,'太师','RTref1 PDF 387')
    for d,l,i in [('Gu',5,23),('Nan',8,15)]:
        mark(d,l,i,1,'撒懒?', 'RTref1 PDF 242，同名不定人')
    m['Gu',5][1]='第二子……郎君，子撒懒？……详稳？……子曷鲁本·吼采访，子斜宁？何鲁不太师，子迪辇？……'
    m['Gu',5][4]='卷七十七支持吼与何鲁不为父子，其余各代未定。'
    m['Nan',8][1]='子……郎君……第二子……详稳？……第二子曷鲁本·吼采访……'
    m['Nan',10][1]='……长子斜宁？何鲁不太师……'
    for key in [('Gu',5),('Nan',8),('Nan',10)]:
        m[key][3]='辽史卷七十七、九十六，Kane PDF 54、101、209–210'
    m['Nan',9]=['吼的履历','……七贤传？……采访之号？……','承8.40–44，9.1–5、32–34', '辽史卷七十七，RTref1 PDF 189','七贤传为事件对照，不逐字定译。']
    mark('Nan',9,32,2,'采访之?')
    m['Nan',11]=['孙辈与婚配','……夫人……孙一，迪辇？……妻……','18–29、41–48 对 Gu 5.36–6.2','RTref1 PDF 39、69、158','孙的参照人未明。末段的妻不能直接归给前一个男子。']
    mark('Nan',11,24,2,'孙')
    mark('Nan',11,26,1,'一')
    mark('Nan',11,27,1,'迪辇?')
    m['Gu',7]=['隔代称呼','……太师之孙……大康七年五月十八日……','承6.35–36，1–12','RTref1 PDF 39、457','未定何人何事，不以日期认定生日。']
    mark('Gu',7,2,2,'孙')
    mark('Gu',7,4,2,'大康?')
    mark('Gu',7,6,1,'七')
    mark('Gu',7,28,2,'孙')
    m['Xu',8]=['亲属与排行','……夫人……〔二人之？〕第二子……','31–34 对 Ling 12.11–14、Nan 8.36–39',ref,'RTref2 PDF 63 另列 Xu 8 人名 Jur-en。前文残，双亲未定。']
    for d,l,i,rank in [('Xu',8,32,'第二'),('Ling',12,12,'长')]:
        mark(d,l,i,1,'二人之?')
        mark(d,l,i+1,1,rank)
    m['Ling',12][2]+='。11–14 对 Xu 8.31–34'
    for l,i in [(31,13),(33,15)]:
        mark('JU',l,i,2,'二人之女','al450 PDF 34、197–198')
        m['JU',l][2]+='。父母关系见 al450 PDF 34'
    m['JU',31][1]='……二人之女嫁敞稳……敞稳与夫人子女五，长乌卢本娘子……'

def controls(rows,n=3):
    # Hold out the discovery and test inscriptions. Count identical right offsets.
    for d,group in groupby(rows,lambda r:r['doc']):
        if d in ('Nan','Xu','Z'):
            continue
        g=list(group)
        for i,t in enumerate(g[:-n]):
            if t['num'] not in ('241-033-222','210-262'):
                continue
            tail=g[i+1:i+1+n]
            if any(int(y['line'])>int(x['line'])+1 for x,y in zip(g[i:i+n],tail)):
                continue
            nums=[x['num'] for x in tail]
            if any('□' in x or 'x' in x for x in nums):
                continue
            yield d,t['line'],t['slot'],t['num'],*nums,int(any(x in ('311-168','311-151-290') for x in nums[1:]))

if __name__=='__main__':
    for name,head,body in [
        ('dual_controls','篇 行 位 女性称谓 后一 后二 后三 后二或三见子形',controls(corpus())),
        ('dual_wide','篇 行 位 女性称谓 后一 后二 后三 后四 后五 后二至五见子形',controls(corpus(),5)),
        ('lineage','组 故耶律氏 迪烈王 婚配回查位置 排行或分支 职称或原码 试读 保留问题',entries),
        ('dual','篇 行 位 紧前块 后两块内子或子女位置 前四 后四',contexts(corpus())),
        ('edges','AB进代 BC进代 CD进代 仅吼父子约束 另假定前三次第二均为不同家庭且只许同胞或父子',models())]:
        with (root/f'docs/atlas/{name}.csv').open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(head.split())
            w.writerows(body)
