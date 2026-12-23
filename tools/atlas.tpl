<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>契丹碑志 · 逐行对读</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;padding:3vw;max-width:1440px;color:#1e3935;background:#f6f4eb;font:15px/1.65 system-ui}h1,h2{font-family:serif;margin:0}small,summary,button,label{color:#884123}header,nav,section{display:flex;align-items:center;flex-wrap:wrap;gap:10px}header{justify-content:space-between}nav{padding:14px 0}button,select,input,label{border:1px solid #bdc9bf;border-radius:6px;padding:8px;background:white;font:inherit;max-width:100%}button,label,summary{cursor:pointer}label{background:#17594e;color:white}main{display:grid;grid-template-columns:minmax(265px,31%) 1fr;gap:18px}aside,article{overflow:auto;max-height:73vh}article{background:white;padding:2%;border-radius:10px}aside button{text-align:left;width:100%;margin-bottom:5px;color:inherit}button[aria-current=true]{background:#164d44;color:white}aside span{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}p{margin:.7em 0}b{color:#7c4028}table{border-collapse:collapse;width:100%}td,th{padding:7px;border-bottom:1px solid #e2e8df;text-align:left}th{background:#eaf0e8}figure{display:inline-grid;margin:3px;justify-items:center;color:#5a645f;font-size:12px}img{max-width:66px;height:55px;object-fit:contain;cursor:zoom-in}dialog{border:1px solid #aaa;border-radius:12px;text-align:center}dialog img{height:210px;max-width:80vw;image-rendering:auto}td:nth-child(2){max-width:160px;overflow-wrap:anywhere}summary{padding:10px 0}#state{font-size:14px}#translation{font:600 20px/1.6 serif}#sample{background:#f8f7f1;padding:10px} @media(max-width:750px){main{display:block}aside{max-height:23vh}article{max-height:none}td,th{font-size:13px;padding:4px}}
.context{background:#eef1e9;border-left:3px solid #4b7568;margin:12px 0;padding:10px 14px}.context button{padding:2px 7px;font-size:13px;margin-top:6px}#route{max-width:min(95%,305px)}</style>
<header><div><small>契丹文字破译项目　/　Zbcc0826 × Codex</small><h1>契丹碑志 · 逐行对读</h1></div><section><label>加载本地字形包<input hidden type=file id=file accept=".json"></label><button id=clear>卸载</button></section></header>
<div id=state role=status>公开注释版 · 可直接筛选。字形需选择 atlas-glyphs.json，仅读取本机文件。</div>
<nav><select id=doc aria-label=篇目><option value="">全部篇目</option></select><select id=route aria-label="候选段落"></select><select id=kind aria-label=层次><option value="">全部层次</option><option selected>人工研判</option><option>史传对读</option><option>片段研判</option><option>词组索引</option><option>待释</option></select><input type=search id=q placeholder="搜释义、行号或本地编号"><span id=count></span><button id=reset>显示全部</button></nav>
<main><aside></aside><article></article></main>
<details><summary>怎样读这张表</summary>候选段落按整行导航，分界可能在行中。点击查看整段可解除关键词与层次限制。史传对读与片段研判只对注明的范围负责。词组索引按编号匹配，不能连读成句。省略号为跳读。组义跨多位时只读一次。外组统计从该位开始、行内最长八块的连续重合，排除同组，只列前三组起点。大字仅一篇，不与小字混算。排印图与重排图都不等于拓片。卸载或刷新即清除当前显示，文件仍在本机。详见仓库 docs/atlas。</details>
<dialog><div id=zoom></div><button onclick="this.parentNode.close()">关闭</button></dialog>
<script>
const [version,titles,lines,positions]=/*ATLAS*/;
const $=x=>document.querySelector(x),doc=$('#doc'),kind=$('#kind'),q=$('#q'),side=$('aside'),view=$('article'),state=$('#state'),file=$('#file');
const escapeText=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const route=$('#route');
function routes(){
 route.replaceChildren(new Option('全部段落',''));
 const seen=new Set();
 for(const r of lines)if((!doc.value||doc.value===r[0])&&!seen.has(r[11])){
 seen.add(r[11]);route.add(new Option(r[11]+' · '+r[12],r[11]))}
}
routes();
const byLine=new Map(),key=r=>r[0]+'.'+r[1],pos=r=>key(r)+'.'+r[2];
let pack=null,selected='JU.21';
for(const [d,t] of Object.entries(titles))doc.add(new Option(d+' · '+t,d));
for(const r of positions){if(!byLine.has(key(r)))byLine.set(key(r),[]);byLine.get(key(r)).push(r)}
function draw(line){
 view.scrollTop=0;
 if(!line){view.textContent='未找到匹配行。可清除筛选或改搜单字。';return}
 selected=key(line);
 for(const b of side.children)b.setAttribute('aria-current',String(b.dataset.k===selected));
 const [d,l,t,f,b,c,h,e,n,m,g]=line,rs=byLine.get(selected);
 const img=k=>'<img alt="'+k+'" data-k="'+k+'" src="data:image/png;base64,'+pack.images[pack.entries[k][0]]+'">';
 view.innerHTML='<small>'+t+'　·　'+m+' / '+n+' 位有提示　·　版本行 '+rs[0][10]+'</small><h2>'+titles[d]+'　L'+l+'</h2><div class="context"><small>候选段落　'+line[11]+'　'+line[12]+'</small><div>'+line[13]+'</div><button id=around>查看整段</button></div><b>'+f+'</b><p id=translation>'+b+'</p><p>依据　'+c+'<br>史料　'+h+'<br>限制　'+e+'</p>'+
 (pack?'<div>'+rs.map(r=>'<figure>'+img(pos(r))+r[2]+'</figure>').join('')+'</div>':'')+
 '<p id=sample>'+(g||'尚无可用组读')+'</p><table><tr><th>位</th><th>原文与出处</th><th>组范围及组义</th><th>性质与依据</th><th>外证 · 长度 / 组数</th></tr>'+
 rs.map(r=>'<tr><td>'+r[2]+'</td><td>'+(pack?escapeText(pack.entries[pos(r)].slice(1).reverse().join(' · ')):'—')+'</td><td>'+r[3]+' '+r[4]+'</td><td>'+r[5]+' '+r[6]+'</td><td>'+r[7]+' / '+r[8]+'<br>'+r[9]+'</td></tr>').join('')+'</table>';
 $('#around').onclick=()=>{doc.value=d;routes();route.value=line[11];q.value=kind.value='';filter()};
 view.querySelectorAll('img').forEach(el=>el.onclick=()=>{const k=el.dataset.k;$('#zoom').innerHTML=img(k)+'<p>'+k+'　'+escapeText(pack.entries[k].slice(1).join(' · '))+'</p>';$('dialog').showModal()});
}
function filter(){
 const word=q.value.trim().toLowerCase();
 const subset=lines.filter(r=>(!route.value||r[11]===route.value)&&(!doc.value||doc.value===r[0])&&(!kind.value||kind.value===r[2]||(kind.value==='人工研判'&&['史传对读','片段研判'].includes(r[2])))&&
 (!word||[titles[r[0]],key(r),'L'+r[1],...r].join(' ').toLowerCase().includes(word)||(pack&&byLine.get(key(r)).some(x=>pack.entries[pos(x)].slice(1).join(' ').toLowerCase().includes(word)))));
 $('#count').textContent=subset.length+' / '+lines.length+' 行';side.replaceChildren();
 for(const r of subset){const el=document.createElement('button');el.dataset.k=key(r);el.innerHTML=titles[r[0]]+'　L'+r[1]+'<span>'+r[3]+' · '+r[4]+'</span>';el.onclick=()=>draw(r);side.append(el)}
 draw(subset.find(r=>key(r)===selected)||subset[0]);side.scrollTop=0;
 const active=side.querySelector('[aria-current=true]');if(active)side.scrollTop=active.offsetTop-side.firstChild.offsetTop;
}
doc.onchange=()=>{routes();filter()};route.onchange=()=>{kind.value=q.value='';filter()};kind.onchange=q.oninput=filter;$('#reset').onclick=()=>{doc.value=kind.value=q.value='';routes();filter()};
function unload(){pack=null;$('#zoom').replaceChildren();file.value='';state.textContent='已卸载 · 仅显示公开注释';filter()}
$('#clear').onclick=unload;
file.onchange=async()=>{
 const f=file.files[0];if(!f)return;
 try{
 state.textContent='核对版本和位置…';
 if(f.size>160000000)throw Error();
 const a=JSON.parse(await f.text());
 if(a.version!==1||a.corpus!==version||Object.keys(a.entries).length!==positions.length)throw Error();
 for(const r of positions){
 const v=a.entries[pos(r)];
 if(!Array.isArray(v)||v.length!==4||!v.every(x=>typeof x==='string')||!Object.hasOwn(a.images,v[0])||!/^iVBORw0KGgo[A-Za-z0-9+/=]+$/.test(a.images[v[0]]))throw Error();
 }
 pack=a;filter();state.textContent='已加载 '+positions.length+' 位 · 点字形放大并查看出处 · 仅本次打开有效';
 }catch{unload();state.textContent='未加载。请解压并选择同版 atlas-glyphs.json，检查版本及文件完整性。'}
};
filter();
</script></html>
