import re
import csv
import unittest
from pathlib import Path
from collections import Counter,defaultdict

folder=Path(__file__).resolve().parents[1]/'docs/atlas'
def load(name):
    with (folder/name).open(encoding='utf-8-sig') as f:
        return list(csv.reader(f))[1:]

class Atlas(unittest.TestCase):
    def test_batch_order(self):
        doc=(folder/'README.md').read_text(encoding='utf8')
        parts=re.split(r'^## 第([一二三四五六七八九十]+)批',doc,flags=re.M)
        self.assertEqual(parts[1::2],list('一二三四五六七八九十')+['十一','十二','十三','十四','十五','十六','十七','十八','十九','二十','二十一','二十二','二十三','二十四','二十五','二十六','二十七','二十八','二十九','三十','三十一','三十二','三十三','三十四','三十五','三十六'])
        self.assertNotRegex(doc,r'(?m)^\[第[一二三四五六七八九十]+批')
        for body,stem in zip(parts[18::2],['issue','external','slots','negation','grant','case','goryeo','return','flat','near','lineage','names','stems','bridge','modal','coord','link','bilingual','eulogies_a','eulogies_b','monographs','disputed','chronicles_a','chronicles_b','crosscheck','disambig','frontier','frontier2']):
            self.assertIn(']('+stem+'.md)',body)
            for link in re.findall(r'\]\(([^)]+)\)',body):
                if not link.startswith(('http','#')):
                    self.assertTrue((folder/link.split('#')[0]).exists(),link)

    def test_lineage(self):
        dual=load('dual.csv')
        self.assertEqual((len(dual),len({x[0] for x in dual}),sum(x[4]!='0' for x in dual)),(29,10,25))
        for name,n,other,hits in [('dual_controls',13,71,0),('dual_wide',12,67,5)]:
            rows=load(name+'.csv')
            self.assertFalse({'Xu','Nan'} & {r[0] for r in rows})
            for r in rows:
                self.assertEqual(int(r[-1]),int(bool({'311-168','311-151-290'} & set(r[5:-1]))))
            self.assertEqual(Counter((r[4]=='134-140',r[-1]) for r in rows),
                             {(True,'1'):n,(False,'0'):other-hits,(False,'1'):hits} if hits else
                             {(True,'1'):n,(False,'0'):other})
        self.assertEqual(sum(r[3]=='相容' for r in load('edges.csv')),4)
        pos={tuple(r[:3]):r[4] for r in load('positions.csv')}
        self.assertEqual(pos['JU','33','15'],'二人之女')
        self.assertEqual(pos['Xu','8','32'],'二人之?')

    def test_near(self):
        rows=load('near.csv')
        self.assertEqual(len(rows),8729)
        self.assertEqual(len({(r[3],r[4],r[9],r[10]) for r in rows}),len(rows))
        for row in rows:
            n,l,r=map(int,row[:3])
            self.assertEqual(l+1+r,n)
            self.assertGreaterEqual(n,6)
            self.assertNotEqual(row[5],row[11])
            self.assertLess(row[3],row[9])
        self.assertEqual(sum(min(map(int,r[1:3]))>=2 for r in rows),510)
        self.assertFalse(any({r[5],r[11]}=={'100','101'} for r in rows))
        self.assertEqual([r[1:3] for r in rows if {r[5],r[11]}=={'268','270'}],[['6','8']])
        self.assertEqual([r[5].split()[0] for r in load('family18.csv') if r[3]=='134-140'],
                         ['162-236-341']*3+['133-186','311-151-290'])

    def test_flat(self):
        rows=load('flat.csv')
        self.assertEqual((len(rows),sum(r[1]=='异' for r in rows)),(1614,68))
        self.assertEqual(len(set(map(tuple,rows))),len(rows))
        for n,kind,a,u,v,x,b,i,j,y in rows:
            self.assertNotEqual(a,b)
            self.assertEqual(kind=='异',x!=y)
            self.assertGreaterEqual(int(n),6)
        self.assertIn(['13','异','Nan','20.16/1','20.21/1','2|4|6|8|12','Xu','12.7/1','12.13/1','2|4|6|8|10|12'],rows)
        m=load('manage.csv')
        self.assertEqual(len(m),17)
        group=[r for r in m if r[3].endswith(' 262') and r[5].startswith('-205 ')]
        self.assertEqual(len(group),4)
        self.assertTrue(all(r[5].startswith('-205 186-') for r in group))

    def test_return(self):
        rows=load('return.csv')
        a=[r for r in rows if r[0]=='189-082.1']
        self.assertEqual((len(a),len(set(r[1] for r in a))),(10,6))
        self.assertEqual([r[1:4] for r in a if r[6].startswith('295-016-')],[['JU','28','36'],['PU','11','16']])
        self.assertEqual([r[1:4] for r in rows if r[5]=='280-020-339'],[['PU','11','18']])
        b=[r[5].split() for r in rows if r[0]=='十二原字']
        self.assertEqual(list(map(len,b)),[5,6])
        self.assertEqual({'-'.join(x) for x in b},{'028-289-133-339-226-251-101-097-142-131-152-205'})
        self.assertEqual([r[3:5] for r in load('positions.csv') if r[:3]==['JU','28','39']],[['39–40','枢密']])

    def test_goryeo(self):
        rows=load('goryeo.csv')
        dates=[r[1:4] for r in rows if r[0]=='第二形' and r[6].startswith('368 122 ')]
        self.assertEqual(dates,[['PU','11','19'],['PU','13','28']])
        self.assertEqual(sum(r[0]=='返形' for r in rows),15)
        self.assertEqual(sum(r[0]=='第二形' and r[6].startswith('122 ') for r in rows),4)
        self.assertEqual([r[6].split()[:3] for r in rows if r[0]=='高丽形'],[['071-154','131-097','372-097']]*2)

    def test_case(self):
        rows=load('case.csv')
        for omit,long,short in [((),(19,25),(0,47)),(('JU',),(15,20),(0,41)),(('JU','Xu'),(12,17),(0,35))]:
            for tag,expected in [('长式',long),('短式',short)]:
                group=[r for r in rows if r[0]==tag and r[1] not in omit]
                self.assertEqual((sum(r[9] in ('205','179') for r in group),len(group)),expected)
        self.assertTrue(any(r[:4]==['其他366','Xu','46','1'] and r[10]=='45' for r in rows))
        self.assertFalse(any(r[0]=='长式' and r[7] for r in rows))
        self.assertEqual(load('case_image.csv')[0][3:5],['Xu.50.40','295-062-264'])
        self.assertTrue(any(r[:3]==['Xu','47','27'] and r[5]=='残缺' for r in load('positions.csv')))

    def test_grant(self):
        rows=load('grant.csv')
        self.assertEqual(Counter(r[1] for r in rows if r[0]=='职后否定'),
                         {'JU':2,'PU':1,'Xu':1,'Shi':1})
        self.assertEqual({r[0] for r in rows if r[0].startswith('配对 ')},
                         {'配对 218','配对 340-128-020','配对 323-162'})
        self.assertEqual(sum(r[0]=='323全例' for r in rows),7)
        self.assertTrue(any(r[:4]==['职后否定','JU','3','56'] and r[6].startswith('146 372-341') for r in rows))
        self.assertTrue(any(r[:4]==['授后否定','PU','6','6'] for r in rows))
        self.assertTrue(any(r[:3]==['DiX','27','22'] and r[5]=='残缺' for r in load('positions.csv')))

    def test_negation(self):
        rows=load('negation.csv')
        frames=[r for r in rows if r[0]=='记述前项']
        self.assertEqual(len(frames),6)
        self.assertEqual(Counter(r[1] for r in frames if r[6].startswith('323-162')),
                         {'Hu':1,'Zhong':2,'JU':1,'Xu':1})
        self.assertEqual([(r[1],r[2]) for r in rows if r[0]=='宽比较窗' and r[6].endswith(' 178 067-262')],[('Xu','26')])
        self.assertEqual(sum(r[0]=='记述后项' for r in rows),7)

    def test_slots(self):
        rows = load('slots.csv')
        self.assertEqual({tuple(r[1:4]) for r in rows if r[0]=='人无'},
                         {('Xu','26','29'),('Xiang','4','27')})
        self.assertEqual(sum(r[5]=='067-262' for r in rows),12)
        self.assertEqual(sum(r[0]=='bir形' for r in rows),7)
        self.assertTrue(any(r[1:4]==['Nan','5','5'] and r[4].endswith('□-□-□') for r in rows))

    def test_addresses(self):
        cells=defaultdict(list)
        for r in load('positions.csv'):
            cells[tuple(r[:2])].append(int(r[2]))
            self.assertTrue(0<=int(r[7])<=8)
        self.assertEqual(len(cells),711)
        self.assertEqual(sum(map(len,cells.values())),22664)
        rows=load('lines.csv')
        self.assertEqual(Counter(x[2]for x in rows),{'史传对读':8,'片段研判':703})
        for r in rows:
            self.assertEqual(cells.pop(tuple(r[:2])),list(range(1,int(r[8])+1)))
        self.assertFalse(cells)
        self.assertEqual(len(load('index.csv')),26)

    def test_public(self):
        html=(folder/'reader.html').read_text()
        self.assertNotIn('/*ATLAS*/',html)
        self.assertNotIn('iVBORw0KGgoAAA',html)
        self.assertNotIn('/Users/',html)
        self.assertIn("default-src 'none'",html)
        self.assertIn('JU.21',html)

    def test_routes(self):
        rows=load('lines.csv')
        seen=set()
        for d,a,b,n,name,note,manual in load('paragraphs.csv'):
            group=[r for r in rows if r[0]==d and int(a)<=int(r[1])<=int(b)]
            self.assertEqual(len(group),int(n))
            self.assertEqual('、'.join(r[1]for r in group if r[2] in ('片段研判','史传对读'))or '仅上下文',manual)
            for r in group:
                self.assertEqual(r[12:],[name,note])
                self.assertNotIn(tuple(r[:2]),seen)
                seen.add(tuple(r[:2]))
        self.assertEqual(len(seen),711)
        self.assertEqual(len(load('frames.csv')),321)
        self.assertEqual(len(load('paragraphs.csv')),133)

    def test_parallel(self):
        pairs=load('parallel.csv')
        self.assertEqual(Counter(r[0] for r in pairs),{'12':1,'11':3,'7':30})
        self.assertIn('12 DiX 12 16 KL 4 21 6 188-246 188-169'.split(),pairs)
        variants=load('alternations.csv')
        self.assertEqual(len(variants),22)
        for a,b,i,n,m,x,y in variants:
            parts=a.split('-')
            self.assertEqual(parts[int(i)-1],'169')
            parts[int(i)-1]='246'
            self.assertEqual('-'.join(parts),b)
            self.assertEqual((int(n),int(m)),(len(x.split()),len(y.split())))
        self.assertEqual([r[4] for r in load('positions.csv') if r[:2]==['KL','4'] and r[2] in ('32','33')],['女儿?','子女'])

    def test_daughters(self):
        data=load('daughters.csv')
        triples=[x for x in data if x[0]=='子女三']
        self.assertEqual(len(triples),8)
        self.assertEqual([r[1] for r in triples if r[4].split()[1] not in
                          {'373','133-186','133-174-169','133-253-118'}],['Hu.29.10'])
        self.assertEqual([r[5:7] for r in data if r[1]=='Hu.28.45'],
                         [['Hu.29.7 Hu.29.22','Hu.29.13']])
        p={(d,l,u):g for d,l,u,_,g,*_ in load('positions.csv')}
        self.assertEqual(p['Hu','28','28'],p['Hu','30','9'])
        self.assertEqual(p['Hu','28','30'],'岁')
        self.assertEqual(p['Hu','29','12'],'有／在?')

    def test_issue(self):
        rows=load('issue.csv')
        p=[r for r in rows if r[0]=='P']
        self.assertEqual(Counter(r[6] for r in p),
                         {'C':5,'R':2,'其他':12,'否定后其他':1,'无':4,'有':5})
        self.assertEqual({r[7] for r in p if r[6]=='R'},
                         {'KL.7.7','Xiang.9.32'})
        self.assertEqual({r[1] for r in rows if r[0]=='R' and r[6]=='否定'},
                         {'KL.7.7','Xiang.9.32','JU.7.23'})
        self.assertEqual(len(rows),84)
        self.assertEqual([r[7] for r in p if r[1]=='Xiang.14.34'],['Xiang.15.1'])

    def test_external(self):
        rows=load('extra.csv')
        self.assertEqual(len(rows),17)
        self.assertEqual(sum(float(r[3])>=1.5 for r in rows),15)
        self.assertEqual(Counter(r[7] for r in rows if r[8]=='P 146 162-341'),
                         {'sm22':2,'sm27':2})
        self.assertEqual(sum(r[8]=='P 019' for r in rows),6)

class NameChecks(unittest.TestCase):
    def test_names(self):
        rows=load('names.csv')
        self.assertEqual(len(rows),1337)
        self.assertEqual(sum(r[6]=='待核' for r in rows),1279)
        self.assertEqual(Counter(r[6] for r in rows if r[3]=='076-261-311-222'),
            {'题署序候选':7,'娘子前名候选':3,'朔候选':1,'待核':2})
        tails=load('tails20.csv')
        self.assertEqual(Counter(r[4] for r in tails),{'1':6,'0':17})
        self.assertEqual(sorted(r[0] for r in tails if '028-058-261-349' in r[6]),['DiX','JU'])
        self.assertEqual([r[6] for r in load('days20.csv')],['10','30','3','6','13','4',''])

    def test_masked(self):
        rows=[r for r in load('dual_controls.csv') if r[0] not in ('Xu','Nan')
              and r[3]=='241-033-222' and r[6]=='311-168']
        self.assertFalse(any(r[5]=='162-236-341' for r in rows))
        self.assertEqual(sorted((r[0],r[4]) for r in rows if r[5] in ('133-186','162-236-361')),
                         [('JU','134-140'),('Ling','134-140')])

    def test_stems(self):
        rows=load('stems.csv')
        self.assertEqual(len(rows),176)
        self.assertEqual(Counter(r[4] for r in rows if r[8]=='挞不衍形后'),{'344':5,'344-144':1})
        self.assertEqual(Counter(r[4] for r in rows if r[3]=='028-058' and r[4].startswith('261-349-')),
                         {'261-349-020':4,'261-349-341':2,'261-349-361':3})
        groups=defaultdict(set)
        for r in load('mask21.csv'):
            self.assertNotIn(r[2],('DiX','JU'))
            groups[r[0]].add(r[5])
        self.assertEqual(len(groups),3)
        self.assertEqual(set.intersection(*groups.values()),{'028-058-222'})

    def test_bridge(self):
        rows=load('bridge.csv')
        self.assertEqual(len(rows),161)
        self.assertEqual(sum(r[3]=='340-092' for r in rows),5)
        self.assertEqual([(r[0],r[7]) for r in rows if r[3]=='028-058-356-341'],
                         [('Nan','076-189-011'),('JU','076-189-011')])
        c=load('controls22.csv')
        for cat,total,hits in [('227',59,0),('227-334',15,7),('其他334收尾',180,1),('其他227起首',9,0)]:
            sub=[r for r in c if r[3]==cat]
            self.assertEqual((len(sub),sum(r[5]=='146' for r in sub)),(total,hits))
        self.assertEqual({r[0] for r in c if r[3]=='227-334' and r[5]=='146'},{'JU','Gu','Nan'})
        p=[r for r in load('praise22.csv') if r[-1]=='1']
        self.assertEqual([r[10:12] for r in p],[['2','3'],['2','5']])
        self.assertEqual([i for i in range(3,10) if p[0][i]!=p[1][i]],[7])

    def test_modal(self):
        rows=load('modal.csv')
        self.assertEqual(Counter(r[1] for r in rows)['076-131-152'],4)
        self.assertEqual(sum(r[1]=='227-334' and r[3].split()[:1]==['146'] for r in rows),7)
        self.assertEqual(Counter(r[1] for r in load('ends23.csv')),{'361':25,'152':20,'205':6,'221':3})
        pairs=load('links23.csv')
        self.assertEqual(Counter(r[3] for r in pairs),{'Zhong.42.49':2,'Zhong.42.47':1,'KL.18.5':1})
        neg=load('paired23.csv')
        self.assertEqual(len(neg),19)
        self.assertEqual([(r[5],r[7]) for r in neg if r[5]],
                         [('AB','9'),('近似AB','11'),('BA','13'),('AB','23')])
        self.assertEqual([r[0] for r in neg if r[1]!=r[3]],['Cha.11.34'])

    def test_coord(self):
        rows=load('coord.csv')
        self.assertEqual(len(rows),66)
        for tag,n,near in [('A',5,3),('B',11,6),('首字254',10,0)]:
            group=[r for r in rows if r[1]==tag]
            self.assertEqual((len(group),sum(bool(r[7]) for r in group)),(n,near))
        q=load('quotes24.csv')
        self.assertEqual(len(q),26)
        self.assertEqual(Counter((r[4],r[5]) for r in q),{('1','1'):3,('1','0'):1,('0','0'):22})
        self.assertEqual([r[7] for r in q if r[5]=='1'],['6','7','20'])
        years=load('years24.csv')
        self.assertEqual(len(years),32)
        self.assertEqual([r[6] for r in years if r[5]=='1'],['6','8','4'])
        self.assertEqual(sum(bool(r[6]) for r in years),9)

    def test_link(self):
        rows=load('link.csv')
        self.assertEqual(Counter(r[2] for r in rows),{'051-098':45,'051-189-098':22,'098-051-122':25,'098-189-122':1})
        for tail,n,h in [('051-098',3,2),('051-189-098',2,1),('098-051-122',4,2)]:
            group=[r for r in rows if r[3]=='244-189' and r[2]==tail]
            self.assertEqual((len(group),sum(int(r[6 if tail.startswith('098') else 7]) for r in group)),(n,h))
        for mid,n,h in [('067',3,2),('098',11,4)]:
            right=[r[5] for r in rows if r[1]==f'020-{mid}-051-098']
            self.assertEqual((len(right),sum(x.startswith('295-') for x in right),sum(x.startswith('052-334-') for x in right)),(n,h,1))
        q=load('frames25.csv')
        self.assertEqual(len(q),26)
        self.assertEqual([(r[1],r[3],r[4],r[5]) for r in q if r[1] or r[5]=='1'],
                         [('AB','5','1','1'),('','','0','1'),('近AB','6','1','1'),('BA','9','0','0'),('AB','19','1','1')])

    def test_bilingual(self):
        b=load('bilingual26.csv')
        self.assertEqual(len(b),92)
        diffs={(r[0],r[1]) for r in b if '合写' in r[4] or 'dbLab末字' in r[4]}
        for key in [('4','1'),('4','9'),('4','11'),('5','1'),('6','9')]:
            self.assertIn(key,diffs)
        s=load('short26.csv')
        self.assertEqual(len(s),97)
        self.assertEqual(Counter(r[0] for r in s),{'B':37,'A':32,'Mir':28})
        by_key={(r[0],r[1],r[2]):r for r in s}
        self.assertIn('大定',by_key['B','1','2'][6])
        self.assertIn('Xuan.31.7',by_key['Mir','3','1'][5])
        self.assertIn('JU.26.51',by_key['Mir','7','2'][5])

    def test_fulltrans_and_crosscheck(self):
        eul=load('eulogies27_28.csv')
        self.assertEqual(len(eul),135)
        self.assertEqual(Counter(r[1] for r in eul),{'Dao':37,'Ren':32,'Xuan':30,'Xing':36})
        epi=load('epitaphs29_32.csv')
        self.assertEqual(len(epi),410)
        for r in epi:
            if r[1] in ('DiX','Xiang'):
                self.assertIn('真伪',r[7])
        summ=load('audit33_summary.csv')
        self.assertEqual(len(summ),26)
        self.assertEqual(sum(int(r[3]) for r in summ),711)
        self.assertEqual(sum(int(r[5]) for r in summ),22664)
        self.assertTrue(all(int(r[4])==int(r[3]) for r in summ))
        confs=load('audit33_conflicts.csv')
        self.assertTrue(5<=len(confs)<20)

    def test_disambig(self):
        dsum=load('disambig34_summary.csv')
        self.assertEqual(len(dsum),40)
        by_code={r[0]:r for r in dsum}
        self.assertEqual(by_code['340-289'][3],'0')
        self.assertEqual(by_code['178-345'][3],'0')
        dev=load('disambig34.csv')
        self.assertGreaterEqual(len(dev),200)
        hits={(r[1],r[2],r[3]):(r[0],r[6]) for r in dev}
        self.assertEqual(hits['Gao','23','31'],('R01_ZHAOTAO_CROSSLINE','招'))
        self.assertEqual(hits['Gao','24','1'],('R01_ZHAOTAO_CROSSLINE','討'))
        self.assertEqual(hits['Nan','24','8'],('R08_YUKONG','空'))
        self.assertEqual(hits['Zhong','21','31'],('R18_TANQING','覃'))
        self.assertEqual(hits['Xiang','21','11'],('R16_YINGER','兒'))

    def test_frontier(self):
        fr=load('frontier35.csv')
        self.assertEqual(len(fr),32)
        self.assertEqual(Counter(r[0] for r in fr),{'已锚定短语':12,'已锚定高频块':12,'未释前沿':8})
        dev=load('disambig34.csv')
        hits={(r[1],r[2],r[3]):(r[0],r[6]) for r in dev}
        self.assertEqual(hits['Nan','41','24'],('R04_LIU_PROPER_TITLE','劉'))
        self.assertEqual(hits['Zhong','5','16'],('R04_LIU_PROPER_TITLE','留'))
        self.assertEqual(hits['Xing','2','3'],('R09_SHEN_GATE','神?'))
        hinted=sum(1 for r in load('positions.csv') if r[5] not in ('未释','残缺'))
        self.assertGreater(hinted,8100)

    def test_frontier2(self):
        fr2=load('frontier36.csv')
        self.assertEqual(len(fr2),28)
        self.assertEqual(Counter(r[0] for r in fr2),{'已锚定短语':9,'已锚定高频块':13,'未释硬骨头':6})
        hinted=sum(1 for r in load('positions.csv') if r[5] not in ('未释','残缺'))
        self.assertGreater(hinted,8550)
        ext=(folder/'external.md').read_text(encoding='utf8')
        self.assertNotIn('/Users/',ext)
