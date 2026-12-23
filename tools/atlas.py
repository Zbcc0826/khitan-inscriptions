"""Build public semantic concordance. No transcribed lines or facsimiles in output."""
from atlas_source import read,root,digest,corpus
from atlas_ju import forms,notes
from collections import defaultdict, Counter
import csv, json, re

out=root/'docs/atlas'
rows=corpus()
assert digest(rows)=='fd33c92e8494d9ddd0f11caa74972cf6851d70bad3af2af00628bf124d267256'
titles={r['doc']:r['title']for r in read('data/corpus/documents.tsv')}
titles['Z']='耶律凖墓志（大字原印）'
lines=defaultdict(list)
for r in rows:
    line=lines[r['doc'],int(r['line'])]
    assert int(r['slot'])==len(line)+1
    line.append(r)

def seq(rs):
    return tuple(x['num'] for x in rs) if all(x['ok']=='1' for x in rs) else ()

# All exact repeats are keyed by work, not by the number of editions.
hits=defaultdict(dict)
for (d,l),rs in lines.items():
    for i,r in enumerate(rs):
        for n in range(1,min(8,len(rs)-i)+1):
            k=seq(rs[i:i+n])
            if not k: break
            hits[k].setdefault(r['work'],f'{d} {l}.{i+1}')

lex={}
for r in read('data/studies/shape/single.tsv'):
    if (r['task'],r['scene'],r['mode'])==('S','all','shape'):
        for num in r['number'].split(','):
            if num!='243':lex[num,]=(r['answer'],'形义基准')
for line in """122 年
122-205 年于
122-140 年之
131-366 冬
251-184-097 秋
002 二十
155 五十
159-205 日于
092-097 元
243 247-344 咸雍
243 174-123 清宁
243 090-249-261-051-189-123 重熙
294 南
131-236 院
261-270-151-189 林牙
339-235 号
374 180 太师
374 180-140 太师之
374 263 太尉
374 263-140 太尉之
334-335-270 334-362 检校
075 374 250 皇太后
075 374 250-273 皇太后之
075 037 皇帝
244-018 334-262 秦国
244-018 334-262 071-154 秦国王之
071 王
071-154 王之
247-345 295-189-011 通判
241 028-289 副署／副职?
028-199 244-314 334-329-140 上将军之
334-329 军
247-257-261-112-020 授
069-341 赐
295-018 食／计量?
311-168 子
178 人
178-372-273 人之
101 弟
251-154-140 代之
007-235-341 251-154-140 第八代之
365-339 契丹
162-362-118-262 汉儿
162-362-246-097 汉儿
319-341 053 家可汗
244-257-080 病
244-122-222-341 261-339 太医
323 其
244-059 夜
340-116-137-289-179 更于
262 事
247-165 曰
340-127 皆
295-186-255 成
028-335 善
189-051-189-098 居
142-341 知／相识?
162-339-033 亲属
189-122 在
026-244-334 同
262-244-254 诸事
262-244-254-341 诸事〔带尾〕
368 279-354 四时""".splitlines():
    *k,g=line.split()
    lex[tuple(k)]=(g,'gather' if k[0] in ['142-341','162-339-033','189-122','026-244-334'] else
                   'affairs' if g.startswith('诸事') else 'fortune' if g=='四时' else 'JU 类比')
from atlas_frontier import extend_lex
extend_lex(lex)
from atlas_frontier2 import extend_lex2
extend_lex2(lex)
manual={}
for l,n in zip(forms,notes):
    manual['JU',l]=n.split('|')
special={
 ('Nan',28,4):(2,'一同在场?','gather','会葬','亲属、相识或一同在场。','另读知州。须结合葬地句界。'),
 ('Gu',16,8):(2,'安葬之处?','burial','葬地','或指前述人物所葬之地。','也可能表示旧墓的方位关系。'),
 ('Xiang',34,15):(4,'四时无常?','fortune','引语／感叹','四时或无常定。','另解为四时轮替。真伪有争议。'),
 ('Ren',24,1):(3,'凡事都?','119','范围','无论哪件事都……','119 也可能表示疏失。'),
 ('Dao',30,31):(2,'何事','119','范围','何事……接下行第一块。','跨行合读，不能据本行定范围。'),
 ('Dao',31,1):(1,'也／都?','119','范围','承上行何事，试读凡事都……','另有疏漏义。'),
 ('Zhong',34,6):(4,'连一件事也没有?','119','否定','连一件事也没有。','也可能是没有一件疏失。'),
 ('Zhong',25,3):(1,'诸事','affairs','事项','诸事……','不能用大字拟读反证小字。'),
 ('Z',19,21):(3,'诸事?','affairs','事项','诸事……','原划线仅及两字。'),
 ('Z',30,23):(4,'诸事〔带尾〕?','affairs','事项','诸事……','可能在第三字断开，格义未定。'),
 ('B',1,3):(8,'十三年六月二十三日于?','形义基准＋JU','纪日','十三年六月二十三日……','未核年号，不能换算公历。'),
 ('PC',1,6):(2,'五年?','形义基准＋JU','纪日','五年……二月二十二日。','其间三块保留，闰月问题待核。'),
 ('Nan',1,39):(3,'〔食?〕二千','JU21','授予／计量','……二千……','后续数列不同，不套用玦志的封户数。'),
 ('Nan',13,41):(4,'月二十九日于','JU28','纪日','……月二十九日……','相同日期结构不能证明同一事件。'),
 ('KL',2,18):(2,'第八代之?','JU7','世系','……第八代之……','起算代与所指人物待定。'),
}
for (d,l,u),(n,g,src,f,b,c) in special.items():
    assert len(lines[d,l][u-1:u-1+n])==n
    manual[d,l]=[f,b,f'{u}–{u+n-1} · {src}','未独立对史',c]

# Reading windows. Preserve the underlying block boundaries.
for row in """Hu 7|亲属与头衔|王之子……太师……太尉……授……南院。|2–7、35–42|间隔多人名候选，不宜合为一人履历。
Xuan 5|纪月|元年……十一月……|3–4、9–11|月与三、日之间隔三块，暂不补为初三。
Shi 13|纪月|六年四月……|2–6|紧接日字不代表初一。年号待核。
Lang 5|纪日|……年……冬……十四日。|3、5–8|月序不明。冬与十四日相接不等于十二月。
Mir 3|重复结构|甲甲乙乙，后接异块。|1＝2、3＝4|或为叠写，也可能是录文重出。暂不释义。
A 3|题记用字|人……|1，参照 JU 7.37|孤立人字不能证明后为姓名。
Gao 20|纪年|六年……八年冬……|6–7、18–20|未定两年是否同一纪元。末段百五九不强合成数。
DiX 2|世系平行句|……代之〔甲〕……代之〔甲〕……|10–13 与16–19 四块完全重合|前置数形不同。院、年可能参与专名，勿逐字连译。
Xing 2|纪月|清宁〔缺〕年十一月……|2.25–30 接 3.1 月|第27位缺，保留年次空缺。
Ling 12|亲属与头衔|子……太师……子、太师……|3–6 与14–16|首组中多一块，不能据两次太师断为两个儿子。
Xu 54|在场句对照|……一同在场？|16–17 对 Nan 28.4–5，见 gather|前文缺直接亲属锚点，保留官职或其他用法。
Cha 11|纪日与病况|其年秋八月五日病……|51–58，末二块对 JU 28.66–67|病后用字与玦志不同，不能由日期断为卒日。
KC 1|题盖|大……契丹……|1、4，盖题位置|中间两块未定，不补国号全称。
PU 8|纪日|清宁四年十一月十日……|13–21|未定事件性质。不能直接当作卒日。
Ye 7|病况|病……〔成？〕|13–14 对 JU 14.18–19、KL 17.1–2|两块复现可支持切分，未区分患病或病势变化。
JU 14|病况|病……〔成？〕|18–19 对 Ye 7.13–14、KL 17.1–2|与本篇28行病后所接不同，不能合并为同一次病。
KL 17|病况|病……〔成？〕|1–2 对 JU 14.18–19、Ye 7.13–14|起于行首，需上行判断病者身份。
Ren 14|纪日|其年六月十日……|7–12|不可仅凭哀册体裁判为去世日。
Zhong 6|纪日|……年五月三日……|35–39|不能跳过白字直接连上前面的六。
Dao 5|纪月|……元年四月……|33–36|不据皇帝称谓推定年号。
Xiang 30|时序|四时……|6–7，见 fortune|与34行开头相合，不能借补后文。""".splitlines():
    loc,f,b,c,e=row.split('|')
    d,l=loc.split()
    manual[d,int(l)]=[f,b,c,'未独立对史',e]

from atlas_windows import extend,align
extend(manual,lines)
align(special,lines)
from atlas_windows import second
second(manual,special,lines)
from atlas_large import large
large(manual,special,lines)
from atlas_sections import books
books(manual,special,lines)
from atlas_frames import formulas
formulas(manual,special,lines)
from atlas_paragraphs import checks
checks(manual,special,lines)
from atlas_parallel import annotate
annotate(manual,special,lines)
from atlas_daughters import annotate as daughters
daughters(manual,special,lines)
from atlas_issue import annotate as issue
issue(manual,special,lines)

from atlas_slots import annotate as slots
slots(manual,special,lines)
from atlas_negation import annotate as negation
negation(manual,special)
from atlas_grant import annotate as grant
grant(manual,special)
from atlas_case import annotate as case_notes
case_notes(manual,special)
from atlas_goryeo import annotate as goryeo
goryeo(manual,special)
from atlas_return import annotate as returns
returns(manual,special)
from atlas_flat import annotate as flat_notes
flat_notes(manual,special)
from atlas_near import annotate as near_notes
near_notes(manual,special)
from atlas_lineage import annotate as lineage_notes
lineage_notes(manual,special)
from atlas_names import annotate as name_notes
name_notes(manual,special)
from atlas_stems import annotate as stem_notes
stem_notes(manual,special)
from atlas_bridge import annotate as bridge_notes
bridge_notes(manual,special)
from atlas_modal import annotate as modal_notes
modal_notes(manual,special)
from atlas_coord import annotate as coord_notes
coord_notes(manual,special)
from atlas_link import annotate as link_notes
link_notes(manual,special)
from atlas_bilingual import annotate as bilingual_notes
bilingual_notes(manual,special)
from atlas_fulltrans import annotate as fulltrans_notes
fulltrans_notes(manual,special,lines,set(forms))

def spans(d,l,rs):
    if d=='JU' and l in forms:
        starts=[(int(i),g)for i,g in re.findall(r'(\d+)(\S+)',forms[l])]+[(len(rs)+1,'')]
        for (u,g),(v,_) in zip(starts,starts[1:]):
            yield u,v-1,g,'吴本组读'
        return
    u=1
    while u<=len(rs):
        if (d,l,u) in special:
            n,g,src,*_=special[d,l,u]
        else:
            n,g,src=1,'…',''
            for length in range(min(4,len(rs)-u+1),0,-1):
                if any((d,l,x) in special for x in range(u+1,u+length)):continue
                k=seq(rs[u-1:u-1+length])
                if k in lex:
                    n=length
                    g,src=lex[k]
                    break
        yield u,u+n-1,g,src
        u+=n

def infer(gs):
    s=' '.join(gs)
    tags=[]
    for pattern,label in [('月.{0,20}日','纪日'),('年.{0,8}[冬秋月]|[二三四五六七八九十元] 年','纪年'),
            ('太师|上将军|林牙|太尉|通判|检校|副署','职衔'),('皇帝|皇太后|可汗','帝后称谓'),
            ('亲属|代之','亲属／世系'),('病|太医','病况'),('四时','时序'),('赐','赏赐')]:
        if re.search(pattern,s):tags.append(label)
    return '、'.join(tags) or '未判'

summary=[];detail=[];stats=[]
for d,title in titles.items():
    start=len(summary);off=len(detail)
    for (doc,l),rs in lines.items():
        if doc!=d: continue
        gl=[];parts=[];occupied=0;gap=0
        for u,v,g,src in spans(d,l,rs):
            assert u==occupied+1
            occupied=v
            name=str(u) if v==u else f'{u}–{v}'
            if g!='…':
                gl.append(name+' '+g)
                parts.append(g)
            elif not parts or parts[-1]!='…':parts.append('…')
            for i in range(u,v+1):
                r=rs[i-1]
                state='残缺' if r['ok']!='1' else '未释' if g=='…' else '存疑' if '?'in g else '组内' if v>u else '单块'
                gap+=int(state in ('残缺','未释'))
                match=[]
                for size in range(min(8,len(rs)-i+1),0,-1):
                    k=seq(rs[i-1:i-1+size])
                    match=[z for w,z in hits.get(k,{}).items()if w!=r['work']]
                    if match:break
                detail.append([d,l,i,name,g,state,src,size if match else 0,len(match),' / '.join(match[:3]),r['edition']])
        assert occupied==len(rs)
        if (d,l) in manual:
            f,b,c,h,e=manual[d,l]
            typ='史传对读' if d=='JU' and l in forms else '片段研判'
        else:
            typ='词组索引' if gl else '待释'
            f=infer(parts)
            b=' '.join(parts) if gl else '未释'
            c='只列同形提示' if gl else '无匹配'
            h='未对史'
            e='同形可异义，行界未必是句界。' if gl else '缺少可用语义锚点。'
        summary.append([d,l,typ,f,b,c,h,e,len(rs),len(rs)-gap,' · '.join(gl)])
    stats.append([d,title,len(summary)-start,len(detail)-off,sum(x[9]for x in summary[start:]),sum(x[2] in ['史传对读','片段研判']for x in summary[start:])])
assert len(summary)==711 and len(detail)==22664
def table(name,header,data):
    with (out/name).open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split());w.writerows(data)
from atlas_paragraphs import paragraphs
segments=paragraphs(summary)
table('paragraphs.csv','篇 起行 末行 实收行数 段意候选 定位依据及限制 人工研判行',segments)
table('lines.csv','篇 行 层次 功能或线索 节译或同形串 依据 史料 限制 位置数 有提示位置 组读 段范围 段意候选 段依据及限制',summary)
table('positions.csv','篇 行 位 组范围 组义 状态 依据 从此最长外篇重合长度 外组数 例前三 版本行',detail)
table('index.csv','篇 名称 行数 位置数 有提示位置 人工研判行',stats)
tpl=(root/'tools/atlas.tpl').read_text()
(out/'reader.html').write_text(tpl.replace('/*ATLAS*/',json.dumps([digest(rows),titles,summary,detail],ensure_ascii=False).replace('<','\\u003c')))
print(Counter(x[2] for x in summary),Counter(x[5]for x in detail))
