#!/usr/bin/env python3
"""路口名稱 → 轉正、換算好比例、疊上圖紙座標格線的航照，拿來描路口圖。

用法：
  python3 scripts/fetch_ortho.py 縣市 行政區 路A 路B [選項]
  python3 scripts/fetch_ortho.py --at 緯度,經度 [選項]        （沒有路名的巷口、停車場口）
例：python3 scripts/fetch_ortho.py 臺北市 大安區 和平東路 新生南路

路A 會轉成圖上的橫向。輸出到 --out（預設 out/）：
  航照.png       圖紙範圍的航照，寬高是圖紙的 2 倍，沒有格線
  航照-格線.png  同一張疊上圖紙座標（每 50 px 一條、每 100 px 標數字），座標直接抄進畫圖程式
  路口.json      中心經緯度、比例、每公尺幾 px、指北針角度、各路往哪邊
選項：
  --scale 250    比例尺分母（圖面放得下約 63×31 公尺；大路口用 400 或 500）
  --turn 度      在自動轉正之外再順時針多轉幾度（航照跟橫線沒對齊時微調；180＝左右對調）
  --shift 右,下  畫面中心往右、往下移幾公尺
  --pick N       兩路有好幾個交會處時選第幾個
資料：OpenStreetMap（Overpass）、國土測繪中心正射影像 PHOTO2。
"""
import argparse, json, math, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from io import BytesIO
try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit('缺 pillow：先跑 pip install pillow')

W, H = 1123, 794                    # 圖紙 px
CX, CY = 532.5, 359.0               # 路面區中心
OVERPASS = 'https://overpass-api.de/api/interpreter'
WMTS = 'https://wmts.nlsc.gov.tw/wmts/PHOTO2/default/GoogleMapsCompatible/{z}/{y}/{x}'


def get(url, data=None, tries=3):
    host = urllib.parse.urlparse(url).netloc
    for k in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={'User-Agent': 'JTxct-ortho/1.0'})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 502, 503, 504) and k < tries - 1:
                time.sleep(5 * (k + 1)); continue
            hint = '：伺服器忙，過幾分鐘再試' if e.code in (429, 502, 503, 504) else '：可能被網路設定擋住，請使用者把這個網域加進允許清單'
            sys.exit(f'{host} 回 {e.code}{hint}')
        except OSError as e:
            if k < tries - 1:
                time.sleep(2); continue
            sys.exit(f'連不上 {host}（{e}）。雲端環境請使用者在網路設定允許這個網域；允許了還連不上，就是對方不收這台主機的連線。')


def overpass(body):
    d = json.loads(get(OVERPASS, urllib.parse.urlencode({'data': '[out:json][timeout:50];' + body}).encode()))
    if d.get('remark'):
        sys.exit('Overpass 沒查完：' + d['remark'])
    return d['elements']


def name_re(s):                     # 臺／台都認；路名沒寫段就各段都找
    return re.sub('[臺台]', '[臺台]', re.escape(s))


def road_re(s):
    return '^' + name_re(s) + ('$' if re.search(r'(段|巷|弄)$', s) else '([一二三四五六七八九十]+段)?$')


def dist(a, b):                     # 公尺：東、北
    k = 111320.0
    return (b[1] - a[1]) * k * math.cos(math.radians(a[0])), (b[0] - a[0]) * 110574.0


def find(city, town, a, b, pick):
    area = (f'area["name"~"^{name_re(city)}$"]["boundary"="administrative"]->.c;'
            f'rel["name"~"^{name_re(town)}$"]["boundary"="administrative"](area.c);map_to_area->.t;')
    q = lambda r: f'way(area.t)["highway"]["name"~"{road_re(r)}"]'
    E = overpass(f'{area}({q(a)};{q(b)};);out tags geom;')
    A = [w for w in E if re.search(road_re(a), w['tags']['name'])]
    B = [w for w in E if re.search(road_re(b), w['tags']['name'])]
    for r, L in ((a, A), (b, B)):
        if not L:
            sys.exit(f'地圖上在{city}{town}找不到「{r}」。核對路名與行政區（路口在兩區交界時換另一區試），或改用 --at 緯度,經度。')
    pts = lambda L: {(g['lat'], g['lon']) for w in L for g in w['geometry']}
    X = sorted(pts(A) & pts(B))
    if not X:
        sys.exit(f'「{a}」和「{b}」在地圖上沒有相接（可能是高架、地下道，或地圖沒接上）。改用 --at 緯度,經度。')
    groups = []                     # 分隔路會有好幾個交會點，60 公尺內算同一個路口
    for p in X:
        for g in groups:
            if any(math.hypot(*dist(p, o)) < 60 for o in g):
                g.append(p); break
        else:
            groups.append([p])
    C = [(sum(p[0] for p in g) / len(g), sum(p[1] for p in g) / len(g)) for g in groups]
    if len(C) > 1:
        print(f'兩路有 {len(C)} 個交會處，現在用第 {pick} 個（--pick 換）：')
        for i, c in enumerate(C, 1): print(f'  {i}. {c[0]:.6f},{c[1]:.6f}')
    if not 1 <= pick <= len(C):
        sys.exit(f'--pick 只能填 1～{len(C)}')
    return C[pick - 1]


def axis(center, ways, r0=0, r1=45):
    """路在中心附近的走向：東邊起算、往北為正的弧度，落在 ±90 度內。用線段方向的倍角平均，雙向分隔路也對。"""
    s = c = 0
    for w in ways:
        g = [dist(center, (p['lat'], p['lon'])) for p in w['geometry']]
        for p, q in zip(g, g[1:]):
            n = max(1, int(math.dist(p, q) / 2)); t = math.atan2(q[1] - p[1], q[0] - p[0])
            for i in range(n):
                f = (i + .5) / n; d = math.hypot(p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f)
                if r0 <= d <= r1:
                    s += math.sin(2 * t); c += math.cos(2 * t)
    return None if not (s or c) else math.atan2(s, c) / 2


def mosaic(lat, lon, r):
    """中心點周圍 r 公尺的航照。z=20 有缺就整張退回 z=19。"""
    for z in (20, 19):
        mpp = 156543.03392 * math.cos(math.radians(lat)) / 2 ** z
        n = 256 * 2 ** z
        X = (lon + 180) / 360 * n
        Y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
        R = r / mpp + 4
        x0, x1, y0, y1 = (int(v // 256) for v in (X - R, X + R, Y - R, Y + R))
        im = Image.new('RGB', ((x1 - x0 + 1) * 256, (y1 - y0 + 1) * 256), 'white'); bad = 0
        for tx in range(x0, x1 + 1):
            for ty in range(y0, y1 + 1):
                b = get(WMTS.format(z=z, x=tx, y=ty))
                try:                # 沒圖的地方會回 200 但內容是空的
                    im.paste(Image.open(BytesIO(b)).convert('RGB'), ((tx - x0) * 256, (ty - y0) * 256))
                except Exception:
                    bad += 1
        total = (x1 - x0 + 1) * (y1 - y0 + 1)
        print(f'航照 z={z}：{total} 塊，缺 {bad} 塊，每像素約 {mpp:.2f} 公尺')
        if not bad: break
    if bad == total:
        sys.exit('這個位置沒有航照（座標可能不在臺灣，或國土測繪中心沒有回圖）。')
    if bad: print('⚠ 白色的地方是缺圖，不要拿來描。')
    return im, X - x0 * 256, Y - y0 * 256, mpp


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('where', nargs='*'); ap.add_argument('--at'); ap.add_argument('--out', default='out')
    ap.add_argument('--scale', type=int, default=250); ap.add_argument('--turn', type=float, default=0)
    ap.add_argument('--shift', default='0,0'); ap.add_argument('--pick', type=int, default=1)
    o = ap.parse_args()
    if o.at:
        lat, lon = (float(v) for v in o.at.split(','))
        a = None
    elif len(o.where) == 4:
        a = o.where[2]; lat, lon = find(*o.where, o.pick)
    else:
        ap.error('要給「縣市 行政區 路A 路B」四個，或用 --at 緯度,經度')
    if not (21 < lat < 27 and 117 < lon < 123):
        sys.exit('座標不在臺灣，檢查是不是緯度、經度寫反了')
    ways = overpass(f'way(around:60,{lat},{lon})["highway"];out tags geom;')
    named = [w for w in ways if w['tags'].get('name')]
    main_ways = [w for w in named if a and re.search(road_re(a), w['tags']['name'])] or named or ways
    if not a and named:
        a = named[0]['tags']['name']; main_ways = [w for w in named if w['tags']['name'] == a]
    al = axis((lat, lon), main_ways) or 0.0
    al += math.radians(o.turn)      # 圖順時針轉 al，路A 就變水平；北方也跟著順時針轉 al
    al = math.atan2(math.sin(al), math.cos(al))
    ppm = W / 29.7 * 100 / o.scale  # 圖紙每公尺幾 px
    sr, sd = (float(v) for v in o.shift.split(','))
    ca, sa = math.cos(al), math.sin(al)
    # 圖紙(右 u, 下 v 公尺) → 航照(東 e, 南 s)
    es = lambda u, v: (u * ca + v * sa, -u * sa + v * ca)
    e0, s0 = es(sr, sd)
    im, X, Y, mpp = mosaic(lat, lon, math.hypot(W, H) / ppm / 2 + math.hypot(sr, sd) + 8)
    K = 2; k = 1 / (K * ppm * mpp)
    c0 = (X + e0 / mpp - k * K * (CX * ca + CY * sa), Y + s0 / mpp - k * K * (-CX * sa + CY * ca))
    img = im.transform((W * K, H * K), Image.AFFINE, (k * ca, k * sa, c0[0], -k * sa, k * ca, c0[1]), Image.BICUBIC, fillcolor='white')
    os.makedirs(o.out, exist_ok=True); img.save(os.path.join(o.out, '航照.png'))
    d = ImageDraw.Draw(img, 'RGBA'); f = ImageFont.load_default(size=20)
    for i in range(0, max(W, H), 50):
        big = i % 100 == 0; col = (255, 235, 0, 170 if big else 80)
        if i < W: d.line([(i * K, 0), (i * K, H * K)], fill=col)
        if i < H: d.line([(0, i * K), (W * K, i * K)], fill=col)
        if big:
            for t, xy in [(f'x{i}', (i * K + 3, y * K)) for y in (124, 575) if i < W] + [(f'y{i}', (x * K, i * K + 1)) for x in (56, 960) if i < H]:
                b = d.textbbox(xy, t, font=f); d.rectangle(b, fill=(0, 0, 0, 170)); d.text(xy, t, font=f, fill=(255, 255, 0, 255))
    d.rectangle([52 * K, 121 * K, 1013 * K, 597 * K], outline=(255, 0, 0, 255), width=3)
    img.save(os.path.join(o.out, '航照-格線.png'))
    # 各路在圖上往哪邊
    legs = {}
    for w in named:
        for p in w['geometry']:
            e, n = dist((lat, lon), (p['lat'], p['lon']))
            if math.hypot(e, n) < 35: continue       # 只看離開路口後的走向
            u, v = e * ca + n * sa, e * sa - n * ca
            side = ('右' if u > 0 else '左') if abs(u) >= abs(v) else ('下' if v > 0 else '上')
            legs.setdefault(w['tags']['name'], set()).add(side)
    info = {'lat': round(lat, 7), 'lon': round(lon, 7), 'scale': o.scale, 'px_per_m': round(ppm, 3),
            'compass_rotation_deg': round(math.degrees(al), 1), 'horizontal_road': a,
            'legs': {k_: ''.join(sorted(v)) for k_, v in legs.items()},
            'osm': [{k_: w['tags'][k_] for k_ in ('name', 'highway', 'oneway', 'lanes', 'width') if k_ in w['tags']} for w in named]}
    json.dump(info, open(os.path.join(o.out, '路口.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"中心 {lat:.6f},{lon:.6f}　1:{o.scale}＝每公尺 {ppm:.2f} px　橫向：{a}")
    print(f"指北針 rotation = {info['compass_rotation_deg']} 度（程式裡要換成弧度）")
    for k_, v in info['legs'].items(): print(f'  {k_}：往圖的{v}')
    print('存在', o.out)


if __name__ == '__main__':
    main()
