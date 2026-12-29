"""Build shop_map.html: a tappable version of the floor map covering every shop.

Reads shops.csv, stalls.csv and purchases.csv; geometry and colours come from
plot_block_map.py so both maps match. Tap a stall for its shop: website (if it has
one), a Google image search, phone, stalls and what was bought there.

Own photos are optional and picked up at build time:
  photos/<shop_code>.jpg  shown on the shop      e.g. photos/4322.jpg
  photos/aisle_<k>.jpg    shown on 第k通路       e.g. photos/aisle_3.jpg
Open shop_map.html#4322 to jump straight to a shop.
"""
import csv
import json
from urllib.parse import quote

from plot_block_map import (AISLE, AS_OF, COL_FIRST, GROUP_COLOR, N_SLOTS, OTHER, ROOT,
                            ROW_H, ROWS, SLOT_W, col_span, row_y, slot_x)

OUT = ROOT / "shop_map.html"
S = 14                         # px per slot in the SVG
LEFT, TOP, BOTTOM = 50, 60, 50

# url in shops.csv that does not lead to the shop (checked 2026-12-29)
BAD_URL = {
    "1419", "1535",            # 越虎, 尾寅: domain no longer resolves
    "4055", "4449",            # 布長, 丸泉: general Mマート top page
}


def read(name):
    with open(ROOT / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def photo(stem):
    p = ROOT / "photos" / f"{stem}.jpg"
    return f"photos/{stem}.jpg" if p.exists() else ""


def build_data():
    shops = {}
    for r in read("shops.csv"):
        code, url = r["shop_code"], (r["url"].split() or [""])[0]
        if code in BAD_URL or not url.startswith(("http://", "https://")):
            url = ""
        shops[code] = dict(
            name=r["shop_name"], company=r["company"], kana=r["kana"], groups=r["groups"],
            tel=r["tel"], url=url, photo=photo(code), stalls=[], buys=[],
            color=GROUP_COLOR.get(r["groups"].split(" / ")[0], OTHER[1]),
            search="https://www.google.com/search?udm=2&q=" + quote(f"{r['name_plain']} 豊洲市場 仲卸"))
    at = {}
    for r in read("stalls.csv"):
        at[r["row"], int(r["slot"])] = r["shop_code"]
        shops[r["shop_code"]]["stalls"].append(r["stall_no"])
    for p in read("purchases.csv"):
        if p["shop_code"] in shops:
            shops[p["shop_code"]]["buys"].append([p["date"], p["item"], p["total_incl_tax"]])

    top = row_y(len(ROWS) - 1) + ROW_H
    y_px = lambda i: TOP + (top - row_y(i) - ROW_H) * S
    runs, blocks = [], []
    for i, row in enumerate(ROWS):
        for c in range(9):
            x, w = col_span(c)
            blocks.append([round(LEFT + x * S, 1), round(y_px(i), 1), w * S])
        s = 1
        while s <= N_SLOTS:
            code, e = at.get((row, s)), s
            while code and e < N_SLOTS and at.get((row, e + 1)) == code and e + 1 not in COL_FIRST:
                e += 1
            if code:
                runs.append([code, round(LEFT + slot_x(s) * S, 1), round(y_px(i), 1), e - s + 1])
            s = e + 1
    cols = []
    for c in range(9):
        x, w = col_span(c)
        last = COL_FIRST[c + 1] - 1 if c < 8 else N_SLOTS
        cols.append([LEFT + (x + w / 2) * S, f"{COL_FIRST[c]:03d}~{last:03d}"])
    return dict(
        shops=shops, runs=runs, blocks=blocks, cols=cols, slot=SLOT_W * S, rowH=ROW_H * S,
        rows=[[r, y_px(i) + ROW_H * S / 2] for i, r in enumerate(ROWS)],
        aisles=[[k, LEFT + (slot_x(COL_FIRST[k]) - AISLE / 2) * S, photo(f"aisle_{k}")]
                for k in range(1, 9)],
        w=LEFT + (slot_x(N_SLOTS) + SLOT_W) * S + 10, h=TOP + top * S + BOTTOM,
        legend=[*GROUP_COLOR.items(), OTHER])


PAGE = r"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>豊洲 水産仲卸 店舗マップ</title>
<style>
*{box-sizing:border-box}
body{margin:0;height:100dvh;display:flex;flex-direction:column;background:#fcfcfb;color:#0b0b0b;
 font-family:"BIZ UDPGothic","Hiragino Sans","Yu Gothic",Meiryo,sans-serif}
header{padding:10px 14px;border-bottom:1px solid #dcdbd6;display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center}
h1{font-size:17px;margin:0} h1 small{font-weight:400;color:#52514e;font-size:12px}
input[type=search]{font:inherit;font-size:16px;padding:7px 10px;border:1px solid #8a8984;border-radius:6px;width:min(270px,100%)}
button{font:inherit;padding:6px 12px;border:1px solid #8a8984;border-radius:6px;background:#fff;cursor:pointer}
label{cursor:pointer;font-size:14px}
.legend{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:12px;color:#52514e}
.legend i{display:inline-block;width:12px;height:12px;margin-right:4px;vertical-align:-1px}
main{flex:1;min-height:0;display:flex}
#map{flex:1;min-width:0;overflow:auto}
svg{display:block}
.run{cursor:pointer}.run rect{stroke:#fcfcfb;stroke-width:1.5}
.run.bought rect{stroke:#0b0b0b;stroke-width:3}
.run text{font-weight:700;text-anchor:middle;dominant-baseline:central;pointer-events:none}
.dim{opacity:.18}
.run.sel rect{stroke:#c4006a;stroke-width:5}
.run:focus{outline:none}.run:focus-visible rect{stroke:#c4006a;stroke-width:4}
.aisle{cursor:pointer;font-size:15px;fill:#52514e;text-anchor:middle}
aside{width:330px;overflow:auto;border-left:1px solid #dcdbd6;padding:16px;font-size:14px;line-height:1.6}
aside h2{margin:0;font-size:22px} aside p{margin:4px 0} aside img{width:100%;border-radius:6px;margin-top:8px}
.sub{color:#52514e}
.link{display:block;margin:8px 0;padding:10px 12px;border:1px solid #1f5fa8;border-radius:6px;color:#1f5fa8;text-decoration:none;font-weight:700}
.link:hover{background:#eef4fb}
.hit{display:block;width:100%;text-align:left;margin:4px 0}
table{border-collapse:collapse;width:100%}td{border-top:1px solid #dcdbd6;padding:4px 6px 4px 0}td:last-child{text-align:right;padding-right:0;white-space:nowrap}
@media(max-width:760px){main{flex-direction:column}aside{width:auto;max-height:45%;border-left:0;border-top:1px solid #dcdbd6}
 .legend{display:none}}
</style></head><body>
<header><h1>豊洲 水産仲卸 店舗マップ <small>__AS_OF__現在</small></h1>
<input type="search" id="q" placeholder="店名・カナ・店舗番号" aria-label="店を検索">
<label><input type="checkbox" id="only"> ★購入した店だけ強調</label>
<span><button id="out" aria-label="縮小">−</button> <button id="in" aria-label="拡大">＋</button> <button id="fit">全体</button></span>
<div class="legend" id="legend"></div></header>
<main><div id="map"></div><aside id="panel" aria-live="polite"></aside></main>
<script id="data" type="application/json">__DATA__</script>
<script>
const D=JSON.parse(document.getElementById('data').textContent),$=i=>document.getElementById(i);
const NS='http://www.w3.org/2000/svg',map=$('map'),panel=$('panel');
function S(t,a,p,txt){const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);if(txt!=null)e.textContent=txt;p.append(e);return e}
function H(t,txt,p,c){const e=document.createElement(t);if(txt!=null)e.textContent=txt;if(c)e.className=c;p.append(e);return e}
const svg=S('svg',{viewBox:`0 0 ${D.w} ${D.h}`},map),els={};
for(const [x,y,w] of D.blocks)S('rect',{x,y,width:w,height:D.rowH,fill:'none',stroke:'#dcdbd6'},svg);
for(const [t,y] of D.rows)S('text',{x:28,y,'font-size':24,'font-weight':700,fill:'#52514e','text-anchor':'middle','dominant-baseline':'central'},svg,t);
for(const [x,t] of D.cols)S('text',{x,y:D.h-18,'font-size':22,'font-weight':700,fill:'#52514e','text-anchor':'middle'},svg,t);
for(const [k,x,ph] of D.aisles){const t=S('text',{x,y:38,class:'aisle',tabindex:0,role:'button'},svg,`第${k}通路`);act(t,()=>aisle(k,ph))}
function act(e,f){e.addEventListener('click',f);e.addEventListener('keydown',v=>{if(v.key==='Enter'||v.key===' '){v.preventDefault();f()}})}
const bought=[];
for(const [code,x,y,n] of D.runs){
  const s=D.shops[code],b=s.buys.length>0,w=n*D.slot,h=D.rowH,i=b?2:0;
  const g=S('g',{class:'run'+(b?' bought':''),tabindex:0,role:'button','aria-label':s.name},svg);
  S('title',{},g,s.name);
  S('rect',{x:x+i,y:y+i,width:w-2*i,height:h-2*i,fill:s.color},g);
  const c=[...s.name],top=b?13:0,av=h-top-6;
  if(b)S('text',{x:x+w/2,y:y+10,'font-size':12},g,'★');
  const across=(w-8)/c.length;
  if(across>=10)S('text',{x:x+w/2,y:y+top/2+h/2,'font-size':Math.min(18,across)},g,s.name);
  else{ // narrow: vertical, in as many right-to-left columns as fit best
    let best=[0,1];for(let k=1;k<=3;k++){const f=Math.min(13,(w-4-2*i)/k,av/Math.ceil(c.length/k));if(f>best[0])best=[f,k]}
    const [f,k]=best,per=Math.ceil(c.length/k);
    c.forEach((ch,j)=>{const col=Math.floor(j/per),r=j%per,ln=Math.min(per,c.length-col*per);
      S('text',{x:x+w/2+((k-1)/2-col)*f,y:y+top+3+av/2+(r-(ln-1)/2)*f,'font-size':f},g,ch==='ー'?'｜':ch)})}
  act(g,()=>show(code));(els[code]??=[]).push(g);if(b)bought.push(g)}
for(const g of bought)svg.append(g); // outlines on top
for(const [n,c] of D.legend){const s=H('span',null,$('legend'));const i=H('i',null,s);i.style.background=c;s.append(n)}
let W;function zoom(w,keep=true){const cx=(map.scrollLeft+map.clientWidth/2)/(W||1),cy=(map.scrollTop+map.clientHeight/2)/(W||1);
  W=Math.max(300,Math.min(5000,w));svg.setAttribute('width',W);svg.setAttribute('height',W*D.h/D.w);
  if(keep){map.scrollLeft=cx*W-map.clientWidth/2;map.scrollTop=cy*W-map.clientHeight/2}}
$('in').onclick=()=>zoom(W*1.4);$('out').onclick=()=>zoom(W/1.4);$('fit').onclick=()=>zoom(map.clientWidth);
function link(t,u){const a=H('a',t,panel,'link');a.href=u;a.target='_blank';a.rel='noopener noreferrer'}
function pic(src,alt){const i=H('img',null,panel);i.src=src;i.alt=alt}
function mark(code){document.querySelectorAll('.sel').forEach(e=>e.classList.remove('sel'));(els[code]||[]).forEach(e=>e.classList.add('sel'))}
function show(code,go){const s=D.shops[code];if(!s)return;mark(code);panel.replaceChildren();
  H('h2',s.name,panel);H('p',`${s.company}（${s.kana}）`,panel,'sub');
  if(s.photo)pic(s.photo,s.name);
  if(s.url)link('公式サイトを開く',s.url);
  link('写真を検索（Google）',s.search);
  H('p','業会：'+s.groups,panel);H('p','店舗番号：'+s.stalls.join('、'),panel);if(s.tel)H('p','電話：'+s.tel,panel);
  if(s.buys.length){H('h3','購入履歴（税込）',panel);const t=H('table',null,panel);
    for(const [d,i,y] of [...s.buys].reverse()){const r=H('tr',null,t);H('td',d,r);H('td',i,r);H('td',y?Number(y).toLocaleString()+'円':'',r)}}
  history.replaceState(null,'','#'+code);panel.scrollTop=0;
  if(go&&els[code])els[code][0].scrollIntoView({block:'center',inline:'center'})}
function aisle(k,ph){mark();panel.replaceChildren();H('h2',`第${k}通路`,panel);
  if(ph)pic(ph,`第${k}通路`);else H('p',`写真はまだありません。photos/aisle_${k}.jpg を置いて再作成すると表示されます。`,panel,'sub')}
const norm=t=>t.normalize('NFKC').toLowerCase().replace(/[ぁ-ゖ]/g,c=>String.fromCharCode(c.charCodeAt(0)+96)).replace(/\s/g,'');
const keys=Object.entries(D.shops).map(([c,s])=>[c,[s.name,s.company,s.kana,...s.stalls].map(norm).join('|')]);
function filter(){const q=norm($('q').value),only=$('only').checked,hit=new Set(keys.filter(([,k])=>k.includes(q)).map(([c])=>c));
  for(const c in els)els[c].forEach(e=>e.classList.toggle('dim',!hit.has(c)||(only&&!D.shops[c].buys.length)));return hit}
function home(){panel.replaceChildren();H('p','店をタップすると、公式サイト・写真検索・電話・購入履歴が出ます。',panel);
  H('p','★ = 購入した店',panel);for(const c in D.shops)if(D.shops[c].buys.length)hitBtn(c)}
function hitBtn(c){const s=D.shops[c],b=H('button',`${s.name}　${s.stalls[0]||''}`,panel,'hit');b.onclick=()=>show(c,true)}
$('q').oninput=()=>{const hit=filter();mark();if(!$('q').value.trim())return home();panel.replaceChildren();
  H('p',`${hit.size}件`,panel,'sub');[...hit].slice(0,40).forEach(hitBtn)};
$('only').onchange=filter;
home();zoom(Math.max(map.clientWidth,1500),false);
if(location.hash)show(location.hash.slice(1),true);
</script></body></html>
"""


def main():
    data = build_data()
    js = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    OUT.write_text(PAGE.replace("__AS_OF__", AS_OF).replace("__DATA__", js), encoding="utf-8")
    shops = data["shops"].values()
    print(f"{len(shops)} shops ({sum(bool(s['url']) for s in shops)} with a website, "
          f"{sum(bool(s['buys']) for s in shops)} bought from) -> {OUT}")


if __name__ == "__main__":
    main()
