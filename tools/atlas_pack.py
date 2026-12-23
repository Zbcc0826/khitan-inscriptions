"""Private use only. Build offline glyph companion from locally obtained editions."""
from atlas_source import corpus, digest, read, root
import base64, json, hashlib, collections, io
from PIL import Image, ImageDraw, ImageFont
import fitz

src=root/'local/sources'
boxes={}
def addr(r):
    return (r['doc'],r['line'],r['slot'])
for table,ref,page in [('pair_audit','edition','PDF'),('printed_positions','source','page'),('changes','ref','page')]:
    for r in read('data/apparatus/'+table+'.tsv'):
        if r['rect'] and r[ref]!='al456':
            boxes[addr(r)]=r[ref],int(r[page]),fitz.Rect(*map(float,r['rect'].split(',')))
for r in read('data/corpus/wu_positions.tsv'):
    boxes[addr(r)]='al450',int(r['page']),fitz.Rect(*map(float,r['rect'].split(',')))
for r in read('data/corpus/ye_positions.tsv'):
    k='Ye',r['line'],r['slot']
    b=fitz.Rect(*map(float,r['rect'].split(',')))
    if k in boxes:
        assert boxes[k][1]==int(r['page'])
        b |= boxes[k][2]
    boxes[k]='Yeluniangzi',int(r['page']),b
for r in read('data/apparatus/zhun/zfinal.tsv'):
    boxes['Z',r['line'],r['place']]='WuZhun',int(r['pdf']),fitz.Rect(*map(float,r['box'].split(',')))
books={}
for r in read('data/corpus/sources.lock.tsv'):
    if r['id'] in {v[0] for v in boxes.values()}:
        path=src/r['name']
        assert hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256']
        books[r['id']]=fitz.open(path)
fontfile=src/'NotoSerifKhitanSmallScript-Regular.ttf'
assert hashlib.sha256(fontfile.read_bytes()).hexdigest()=='3e164843a3f04b9f89b533a8cb87141b0ee72661b035a4229cb6f58934d44eba'
font=ImageFont.truetype(str(fontfile),34)
def reset_type(t):
    im=Image.new('L',(84,42*((len(t)+1)//2)),255)
    pen=ImageDraw.Draw(im)
    for i,c in enumerate(t):
        x=42 if i==len(t)-1 and i%2==0 else 21+42*(i%2)
        y=21+42*(i//2)
        if c in '□※':
            pen.rectangle((x-12,y-12,x+12,y+12),outline=100,width=2)
            if c=='※':pen.line((x-12,y-12,x+12,y+12),fill=100)
        else:
            a,b,u,v=pen.textbbox((0,0),c,font=font)
            pen.text((x-(a+u)/2,y-(b+v)/2),c,font=font,fill=0)
    return im
rows=corpus()
imgs={}; entries={}; pagekey=None
for r in rows:
    k=addr(r)
    label='Noto 重排'
    if k in boxes:
        ref,n,b=boxes[k]
        if (ref,n)!=pagekey:
            pagekey=ref,n
            page=books[ref][n-1]
            scale=min(5,3600/max(page.rect.width,page.rect.height))
            pix=page.get_pixmap(matrix=fitz.Matrix(scale,scale),colorspace=fitz.csGRAY)
            full=Image.frombytes('L',(pix.width,pix.height),pix.samples)
        margin=min(b.width,b.height)*.055
        crop=(b+(-margin,-margin,margin,margin)) & page.rect
        assert not crop.is_empty,k
        im=full.crop(tuple(round(x*scale)for x in crop))
        im.thumbnail((134,195))
        label=f'{ref} p.{n}'
        if im.getextrema()[0]>200:
            if r['doc']=='Z':raise ValueError(k)
            im=reset_type(r['token'])
            label='Noto 重排'
    else:
        im=reset_type(r['token'])
    f=io.BytesIO()
    im.save(f,format='PNG')
    raw=f.getvalue()
    key=hashlib.sha256(raw).hexdigest()[:24]
    imgs[key]=base64.b64encode(raw).decode()
    entries['.'.join(k)]=[key,label,r['num'],r['token']]
assert len(entries)==len(rows)
out=root/'local/atlas-glyphs.json'
out.write_text(json.dumps(dict(version=1,corpus=digest(rows),entries=entries,images=imgs),ensure_ascii=False))
print(out,len(imgs),collections.Counter(v[1].split()[0]for v in entries.values()))
