"""Descriptive contrast of verb spellings, not supervised sense labels."""
import base64
import csv
import io
import json
from itertools import groupby
from atlas_source import corpus, root


def scan(rows):
    for d, group in groupby(rows, lambda r:r['doc']):
        if d=='Z':
            continue
        items=list(group)
        a=['']*3+[r['num'] for r in items]+['']*3
        for i,r in enumerate(items,3):
            x=a[i]
            p=x.split('-')
            tags=[]
            if p[:1] in (['131'],['372']) and p[1:2]==['366'] and p[2:3] in (['112'],['349']):
                tags.append('长式')
            elif x in {'372-341','372-262','372-097'}:
                tags.append('短式')
            elif p[:2] in (['131','366'],['372','366']):
                tags.append('其他366')
            if a[i-1] in ('244-062','244-314') and p[0]=='334' and p[1:2]==['329']:
                tags.append('将军')
            if x=='028-067-131':
                tags.append('寿候选')
            if x in ('218-341','131-097'):
                tags.append('礼赠对照')
            for tag in tags:
                neg=a[i-1] if a[i-1] in ('146','336') else ''
                j=i-1-bool(neg)
                left=a[j]
                yield [tag,d,r['line'],r['slot'],' '.join(a[i-3:i]).strip(),x,
                       ' '.join(a[i+1:i+4]).strip(),neg,left,left.split('-')[-1],
                       items[j-3]['line'] if j>=3 else '']


def rank(pack):
    import numpy as np
    from PIL import Image, ImageOps
    def vector(key):
        raw=base64.b64decode(pack['images'][key])
        im=ImageOps.invert(Image.open(io.BytesIO(raw)).convert('L'))
        box=im.point(lambda x:255 if x>150 else 0).getbbox()
        return np.asarray(im.crop(box).resize((24,24)),float)/255
    target=vector(pack['entries']['Xu.47.27'][0])
    return sorted((float(np.mean((vector(k)-target)**2)),addr,num)
                  for addr,(k,label,num,_) in pack['entries'].items()
                  if addr!='Xu.47.27' and label.startswith('al116 ') and '□' not in num)


def annotate(m,s):
    ref='第十四批·词尾对照'
    for d,l,title,body,loc,warn in [
        ('Xu',45,'夫人与婚配','……娘子……郎君于？','46–47 接46.1–3','排印分块不改，郎君前一块缺。'),
        ('Xu',48,'排行与将军之子','第二长寿？……将军之子……第三某寿？','1–3、21–23、34–36','不把第三人自动等同51行福寿。'),
        ('Xu',49,'第四人','第四德寿？太尉……','12–16 对51.12–13','寿从丰田五郎1991，非唯一分词。'),
        ('Xu',50,'人名重见','……房寿？长寿？','40–43 对47.27–28、48.2–3','同名未必同人。'),
        ('Xu',35,'礼赠候选','……大礼……赠予？','19–21 对36.20–23','后缺，不断定所赠物。'),
        ('Xu',36,'礼赠候选','……以大礼赐予？','20–23 对仲恭17.21–23','或指按礼给付，非必为实物。'),
        ('Zhong',17,'礼赠候选','……按礼赐予？','21–23 对许王36.21–23','不能推出受赠人或礼品。')]:
        m[d,l]=[title,body,loc,ref,warn]
    m['Xu',47]=['排行、职名及妻','……女二，长……房寿？将军，未授职？妻……',
                '24–35 对48、49的排行及50行复名','丰田五郎1991 第105页及第十四批',
                '长或已转列男儿。另有少将军说。未授职不等于一生无官。']
    m['Xu',46][1]='〔承上〕嫁？第二……'+m['Xu',46][1]
    m['Xu',46][4]+=' 末尾将军于接47.1，关系未定。'
    m['Xu',51][4]+=' 行首福寿与第三人首块不合，暂不合人。'
    m['JU',32][4]+=' 42前无205或179，短式中也未见二尾，不能据此独断。'
    for d,l,i,n,g in [
        ('Xu',45,46,2,'郎君于?'),('Xu',46,1,2,'嫁?'),('Xu',46,3,1,'第二?'),
        ('Xu',46,42,2,'将军于?'),('Xu',47,27,1,'房?〔底表空〕'),('Xu',47,28,1,'寿?'),
        ('Xu',47,29,2,'将军'),('Xu',48,1,1,'第二?'),('Xu',48,2,2,'长寿?'),
        ('Xu',48,21,2,'将军之?'),('Xu',48,34,1,'第三?'),('Xu',48,35,2,'某寿?'),
        ('Xu',49,12,1,'第四?'),('Xu',49,13,2,'德寿?'),('Xu',50,40,2,'房寿?'),
        ('Xu',50,42,2,'长寿?'),('Xu',51,1,2,'福寿?'),('Xu',51,12,2,'德寿?'),
        ('Xu',51,40,2,'将军于?'),('Xu',35,20,2,'按礼赠予?'),('Xu',36,21,3,'按礼赠予?'),
        ('Zhong',17,21,3,'按礼赠予?'),('PU',10,33,2,'赠予?'),('PU',11,14,2,'赠予?')]:
        s[d,l,i]=(n,g,ref)


if __name__=='__main__':
    folder=root/'docs/atlas'
    with (folder/'case.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['条件','篇','行','位','前三','中心','后三','跳过否定','前项','尾码','前项行'])
        w.writerows(scan(corpus()))
    matches=rank(json.loads((root/'local/atlas-glyphs.json').read_text()))
    with (folder/'case_image.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['目标','候选总数','名次','位置','底表编号','均方差'])
        for i,(loss,address,num) in enumerate(matches[:10],1):
            w.writerow(['Xu.47.27',len(matches),i,address,num,f'{loss:.6f}'])
