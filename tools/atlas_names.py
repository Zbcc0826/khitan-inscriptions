"""Index name-like occurrences without replacing the underlying readings."""
import csv
from itertools import groupby
from atlas_source import root,corpus
folder=root/'docs/atlas'
tab='247-196-020-361'
section={'340-244-349-344','340-244-112-344','340-244-349-344-144'}
title={'210-262','241-033-222','241-033-222-140','028-189-069','244-175-273','170','374'}
kin={'311-168','311-151-290','021','178','311-168-339'}
order={'162-236-341','162-236-361','133-186','188-169','188-246'}
intro={'076-261-311-222','076-261-288'}
def write(name,head,rows):
    with (folder/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(head.split())
        w.writerows(rows)

def scan(rows):
    with (folder/'name_seeds.csv').open(encoding='utf-8-sig') as f:
        lookup={k:v for k,v in list(csv.reader(f))[1:]}
    for d,group in groupby(rows,lambda x:x['doc']):
        if d=='Z':
            continue
        a=list(group)
        for i,t in enumerate(a):
            num=t['num']
            if '□' in num:
                continue
            def get(offset):
                j=i+offset
                if not 0<=j<len(a):return ''
                for k in range(min(i,j),max(i,j)):
                    if int(a[k+1]['line'])-int(a[k]['line'])>1:return ''
                return a[j]['num']
            p,n=get(-1),get(1)
            tags=[]
            if num in lookup:tags.append('词表')
            if n in title:tags.append('称谓前')
            if p in kin:tags.append('亲属形后')
            if p in order:tags.append('排行形后')
            if num in intro or num in section:tags.append('对照')
            if not tags:continue
            role='待核'
            if num in intro:
                if get(-3)=='081':role='朔候选'
                elif n=='210-262':role='娘子前名候选'
                elif '052-334-361' in (p,get(-2)) and n in ('162-112-080','162-349-080','162-349-076'):role='题署序候选'
            if num==tab:
                if n in section:role='连用待断'
                elif [get(-2),p]==['021','178'] and n in ('241-033-222','241-033-222-140'):role='妻名候选'
            if num=='222-168' and n in intro:role='朔前戌候选'
            if num=='222-168' and n=='122':role='年支戌候选'
            if num=='222-168' and p=='244-362-118':role='日支戌候选'
            if num=='134-140' and p in ('241-033-222','210-262') and d!='Xu':role='二人之候选'
            if num in order and n=='311-168' and p=='134-140':role='排行候选'
            if num=='247' and n=='134-140':role='指示或复数待分'
            yield [d,t['line'],t['slot'],num,'|'.join(tags),lookup.get(num,''),role,
                   ' '.join(get(j) for j in (-3,-2,-1)).strip(),' '.join(get(j) for j in (1,2,3)).strip()]

def cycle(pair):
    return next(i for i in range(60) if '甲乙丙丁戊己庚辛壬癸'[i%10]+'子丑寅卯辰巳午未申酉戌亥'[i%12]==pair)

dates=[
 ('Gu',25,11,'庚子','己酉','十','10','白鼠至黄鸡'),
 ('Hu',29,35,'丙戌','乙卯','三十','30','赤狗至青兔'),
 ('Xuan',5,14,'己未','辛酉','三','3','黄羊至白鸡'),
 ('Ren',11,19,'丙辰','辛酉','六','6','丙由末日倒推，不能作独立验证'),
 ('Dao',4,13,'壬戌','甲戌','□三','13','十为推补'),
 ('Xing',1,13,'丙戌','己丑','四','4','己为推补，牛形保留'),
 ('Zhong',50,13,'甲戌','','十九','19','未见下一组日干支')]
def day_rows(rows):
    index={(t['doc'],int(t['line']),int(t['slot'])):t['num'] for t in rows}
    for d,l,i,first,last,visible,n,note in dates:
        assert index[d,l,i] in intro
        colors={'004':3,'285':2,'261-362-118':1,'261-362-246':1,'321-131':4,'244-362-118':0,'244-161-246':0}
        animals={'216-151':0,'059':1,'029-206-189':3,'208':4,'270-189':7,'247-168-189':9,'222-168':10}
        for pos,pair in [(i-2,first),(i+2 if d in ('Gu','Hu') else i+3,last)]:
            if not pair:continue
            color=index[d,l,pos]
            if color not in ('261-357-082','□'):assert colors[color]==cycle(pair)%10//2
            assert animals[index[d,l,pos+1]]==cycle(pair)%12
        delta=(cycle(last)-cycle(first))%60+1 if last else ''
        if last:assert delta==int(n)
        yield d,l,i,first,last,visible,delta,note

def annotate(m,s):
    src='第二十批·日期与人名'
    def mark(d,l,i,n,g,source=src):
        s[d,l,i]=(n,g,source)
    for d,l,i,first,last,visible,n,note in dates:
        if (d,l) not in m:
            m[d,l]=['朔日与纪日','','',src,'']
        row=m[d,l]
        row[1]={'Gu':'……五年四月庚子朔，十日己酉……书。',
                'Hu':row[1].replace('九月……','九月丙戌朔，三十日乙卯。'),
                'Xuan':'元年……十一月己未朔，三日辛酉。',
                'Ren':'……大康二年……三月丙辰朔，六日辛酉。',
                'Dao':'……正月壬戌朔，〔十〕三日甲戌。',
                'Xing':'……八月丙戌朔，四日〔己〕丑。',
                'Zhong':'二年……九月甲戌朔，十九日……书。'}[d]
        row[2]+=f' 朔在{i}，参 days20.csv'
        if d in ('Gu','Xuan','Dao','Xing','Ren'):row[4]=note+'。不换算公历，不据此认定事件。'
        mark(d,l,i-2,2,first+('?' if d=='Ren' else ''))
        mark(d,l,i,1,'朔')
        if d in ('Gu','Hu','Xuan','Ren','Dao'):mark(d,l,{'Gu':13,'Hu':37,'Xuan':17,'Ren':22,'Dao':16}[d],2,last)
        if d=='Xing':mark(d,l,17,1,'丑')
    mark('Hu',29,36,1,'三十')
    mark('PU',14,20,1,'挞不衍','al450 PDF 68、267')
    mark('PU',19,33,1,'挞不衍?','al450 PDF 269，句界另检')
    m['PU',19][1]='鸟、狩……事……亡……〔挞不衍？〕……'
    m['PU',19][4]='不确定33是否回指14行大妻，34另有144尾。'
    m['Hu',22]=['连用候选','……年……〔挞不衍形＋未释〕……','40–41 对 DiX 48.13–14、JU 5.15–16',src,'仅判同形，不能据此增加人物。']
    for d,l,i in [('Hu',22,40),('JU',5,15),('DiX',48,13),('DiX',25,19),('Xiang',14,9)]:
        mark(d,l,i,1,'挞不衍形?',src)
        m[d,l][2]+='。见 names.md 断句比较'
    mark('JU',5,17,1,'初?', 'RTref1 PDF 223')
    mark('Hu',1,11,1,'序?', 'RTref1 PDF 36')
    mark('Hu',1,12,1,'并?', 'RTref1 PDF 36')
    mark('Nan',1,53,1,'序?', 'RTref1 PDF 36，前隔一块')

def tails(rows):
    for d,l,i,num,_,_,_,left,right in rows:
        if num not in section:continue
        window=right.split()[:2]
        hits=[f'{j}.{stem}' for j,w in enumerate(window,1)
              for stem in ('028-058-261-349','052-348','356-189-196-254-261-051')
              if w==stem or w.startswith(stem+'-')]
        yield d,l,i,num,int(left.split()[-1:]==[tab]),' '.join(window),'|'.join(hits),int('□' in right[:len(' '.join(window))])

if __name__=='__main__':
    r=corpus()
    write('names','篇 行 位 编号 入选条件 来源页 分流 前三 后三',scan(r))
    write('tails20','篇 行 位 编号 前接挞不衍形 后两块 位次及起首 有缺',tails(scan(r)))
    write('days20','篇 行 朔位 初一 纪日 底表日序 干支反算日序 备注',day_rows(r))
