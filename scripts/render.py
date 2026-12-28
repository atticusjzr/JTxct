#!/usr/bin/env python3
"""畫圖程式（只有 JavaScript 內容）→ PNG、可匯入的 JSON、可編輯 html，另出一張跟航照疊起來的對照圖。

用法：python3 scripts/render.py 畫圖.js 輸出資料夾/檔名 [--scale 250] [--ortho out/航照.png]
畫圖.js 裡直接呼叫下面這些小工具（座標都是圖紙 px，從 航照-格線.png 抄）；範例見 examples/road-from-ortho.js。
  line(x1,y1,x2,y2,{color,h})        白實線
  line(x1,y1,x2,y2,dash)             車道虛線，照實際的線 4 公尺、間 6 公尺；導引用的短虛線寫 shortDash（0.5／0.5 公尺）
                                     長短不同就寫 {...dash, dashLen:px, gapLen:px}
  yellow(x1,y1,x2,y2)                雙黃線；單黃線用 line(…,{color:Y})，W＝白、Y＝黃
  poly([[x,y],…],{…})                連續折線（路緣）
  corner([x1,y1],[cx,cy],[x2,y2],r)  圓角路緣：兩端點、兩條路緣延長線的交點、圓弧半徑 px。轉角一律用這個
  stop(x1,y1,x2,y2)                  停止線
  zebra(x,y,w,h,斜幾度)              斑馬線：左上角與寬高，條紋排列方向自動取長邊；路斜交時最後填順時針度數
  motoZone(x,y,w,h,'右',斜幾度)      機車停等區：左上角與寬高、車往哪個方向開（圖案的車頭朝那邊）
  arrow('straight'|'turn'|'straight-turn'|'three-way',cx,cy,'右',{len,w,flip,deg})
                                     車道箭頭：中心、車行方向；len 長、w 寬，deg 斜幾度。預設右轉，左轉加 flip:true
  roadText('禁行機車',cx,cy,'右',{len,w,color,deg})  路面標字：中心、駕駛人看字時車開的方向
  island(x1,y1,x2,y2,寬,{color})     分隔島；黃色槽化分隔帶填 {color:Y}
  text('字',x,y,{size,bold,color})   文字（頂層圖）
  compass(度)、scalebar()            指北針（路口.json 的 compass_rotation_deg）、比例尺
  summary('…')                       底部經過欄，自動撐滿
  add({...})                         其他元件，欄位見 SKILL.md
"""
import argparse, os, subprocess, sys
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sys.exit('缺 playwright：先跑 pip install playwright pillow')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETUP = r"""(arg)=>{
addSpecialLayer('base');addSpecialLayer('top');layers.forEach(l=>{if(l.specialType)l.locked=true;});
const i0=layers.findIndex(l=>!l.specialType&&!objects.some(o=>o.layerId===l.id));if(i0>=0)layers.splice(i0,1);
activeIdx=0;addLayer();const R=layers[activeIdx];R.name='路面標線';addLayer();const C=layers[activeIdx];C.name='車輛';
const T=layers.find(l=>l.specialType==='top');_applyGlobalScale(arg.scale);
const W='#ffffff',Y='#f9c400',DIR={'右':0,'下':Math.PI/2,'左':Math.PI,'上':-Math.PI/2};
const M=100*PX_PER_CM/arg.scale,rad=d=>(d||0)*Math.PI/180;
const dash={type:'marking-single-dashed',dashLen:4*M,gapLen:6*M},shortDash={type:'marking-single-dashed',dashLen:.5*M,gapLen:.5*M};
const dir=d=>{if(!(d in DIR))throw Error('方向只能是 上下左右：'+d);return DIR[d];};
const add=o=>{const z=Object.assign({rotation:0,color:W,layerId:R.id},o);objects.push(z);return z;};
const line=(x1,y1,x2,y2,p={})=>{const L=Math.hypot(x2-x1,y2-y1),h=p.h||9;return add(Object.assign({type:'marking-single-solid',x:(x1+x2)/2-L/2,y:(y1+y2)/2-h/2,w:L,h,rotation:Math.atan2(y2-y1,x2-x1)},p,{h}));};
const yellow=(a,b,c,d,p={})=>line(a,b,c,d,Object.assign({type:'marking-dbl-solid',color:Y,h:11},p));
const poly=(q,p)=>{for(let i=1;i<q.length;i++)line(...q[i-1],...q[i],p);};
const corner=(a,c,b,r)=>{const o=add({type:'marking-turn',cx:c[0],cy:c[1],a1x:a[0]-c[0],a1y:a[1]-c[1],a2x:b[0]-c[0],a2y:b[1]-c[1],radius:r,thickness:2.6,x:0,y:0,w:0,h:0});syncTurnBBox(o);return o;};
const rect=(x,y,w,h,color=W)=>add({type:'marking-rect',x,y,w,h,color});
const stop=(x1,y1,x2,y2)=>line(x1,y1,x2,y2,{type:'marking-rect',h:5});
const zebra=(x,y,w,h,deg)=>{const v=h>w,a=v?h:w,b=v?w:h,m=M;return add({type:'marking-zebra',x:x+w/2-a/2,y:y+h/2-b/2,w:a,h:b,rotation:(v?Math.PI/2:0)+rad(deg),dashLen:.4*m,gapLen:.8*m,thickness:2});};
const motoZone=(x,y,w,h,d,deg)=>{const r=dir(d)+Math.PI/2,v=Math.abs(Math.sin(r))>.5,a=v?h:w,b=v?w:h;return add({type:'marking-moto-zone',x:x+w/2-a/2,y:y+h/2-b/2,w:a,h:b,rotation:r+rad(deg)});};
const arrow=(k,cx,cy,d,p={})=>{const n={straight:['marking-arrow',.42],turn:['marking-arrow-turn',.75],'straight-turn':['marking-arrow-straight-turn',.8],'three-way':['marking-arrow-three-way',1]}[k];if(!n)throw Error('沒有這種箭頭：'+k);const h=p.len||30,w=p.w||h*n[1];return add({type:n[0],x:cx-w/2,y:cy-h/2,w,h,rotation:dir(d)+Math.PI/2+rad(p.deg),flipH:!!p.flip});};
const roadText=(s,cx,cy,d,p={})=>{const w=p.w||1.6*M,h=p.len||[...s].length*2.5*M;return add({type:'marking-text',markText:s,markDir:'v',x:cx-w/2,y:cy-h/2,w,h,rotation:dir(d)+Math.PI/2+rad(p.deg),color:p.color||W});};
const island=(x1,y1,x2,y2,w,p={})=>line(x1,y1,x2,y2,Object.assign({type:'marking-sepisle',h:w},p));
const ctx=document.createElement('canvas').getContext('2d');
const text=(s,x,y,p={})=>{const fs=p.size||14,L=s.split('\n');ctx.font=(p.bold?'bold ':'')+fs+'px sans-serif';return add({type:'freetext',text:s,fontSize:fs,fontFamily:'sans-serif',color:p.color||'#212121',bold:!!p.bold,italic:false,underline:false,showBorder:false,x,y,w:Math.round(Math.max(...L.map(l=>ctx.measureText(l).width))+16),h:Math.round(L.length*fs*1.4+8),layerId:T.id});};
const compass=deg=>add({type:'compass',x:66,y:142,w:80,h:80,rotation:deg*Math.PI/180,color:'#000000',layerId:T.id});
const scalebar=()=>add({type:'scalebar',x:781,y:130,w:231,h:32,color:'#000000',layerId:T.id});
const summary=s=>{for(let fs=30;fs>=9;fs--){ctx.font=fs+'px sans-serif';const L=[];let u='';for(const c of s){if(ctx.measureText(u+c).width>738){L.push(u);u=c;}else u+=c;}L.push(u);if(L.length*fs*1.4<=88)return text(L.join('\n'),88,613+(88-L.length*fs*1.4)/2,{size:fs});}throw Error('經過太長，放不下');};
/*__DRAW__*/
selectedObjs=[];syncSel();composite();renderLayers();saveSnap('建圖');return objects.length;}"""


def launch(p):
    err = []
    for kw in ({}, {'channel': 'chrome'}, {'executable_path': '/usr/bin/chromium'}):
        try:
            return p.chromium.launch(**kw)
        except Exception as e:
            err.append(str(e).splitlines()[0])
    sys.exit('開不了瀏覽器，先跑 playwright install chromium。\n' + '\n'.join(err))


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('js'); ap.add_argument('out'); ap.add_argument('--scale', type=int, default=250); ap.add_argument('--ortho')
o = ap.parse_args()
os.makedirs(os.path.dirname(os.path.abspath(o.out)), exist_ok=True)
with sync_playwright() as p:
    b = launch(p); pg = b.new_page(viewport={'width': 1600, 'height': 1000}, accept_downloads=True); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('file://' + ROOT + '/index.html'); pg.wait_for_function("typeof _baseImg!=='undefined'&&_baseImg.complete&&_topImg.complete"); pg.wait_for_timeout(500)
    try:
        n = pg.evaluate(SETUP.replace('/*__DRAW__*/', open(o.js, encoding='utf-8').read()), {'scale': o.scale})
    except Exception as e:
        sys.exit('畫圖.js 出錯：' + str(e))
    pg.evaluate('n=>setProj(n)', os.path.basename(o.out))
    for f, ext in (('cmdExportImage()', '.png'), ('cmdExport()', '.json')):
        with pg.expect_download() as d: pg.evaluate(f)
        d.value.save_as(o.out + ext)
    b.close()
if errs: sys.exit('頁面出錯：' + '；'.join(errs))
subprocess.run([sys.executable, ROOT + '/scripts/make_editable.py', ROOT + '/index.html', o.out + '.json', o.out + '-可編輯.html'], check=True)
if o.ortho:
    from PIL import Image, ImageChops
    a = Image.open(o.out + '.png').convert('RGB'); g = Image.open(o.ortho).convert('RGB').resize((a.width * 2, a.height * 2))
    # 白、黃標線改成洋紅疊在航照上，偏幾 px 一眼看得出來
    r, gr, bl = a.split(); hi = lambda c, t: c.point(lambda v: 255 if v >= t else 0)
    white = ImageChops.multiply(ImageChops.multiply(hi(r, 235), hi(gr, 235)), hi(bl, 235))
    yel = ImageChops.multiply(ImageChops.multiply(hi(r, 235), gr.point(lambda v: 255 if 180 <= v <= 212 else 0)), bl.point(lambda v: 255 if v < 90 else 0))
    m = Image.new('L', a.size, 0); box = (52, 122, 1012, 597); m.paste(ImageChops.lighter(white, yel).crop(box), box[:2])
    g.paste((255, 0, 200), mask=m.resize(g.size).point(lambda v: int(v * .65))); g.save(o.out + '-對照.png')
print('物件', n, '→', o.out + '.png／.json／-可編輯.html' + ('／-對照.png' if o.ortho else ''))
