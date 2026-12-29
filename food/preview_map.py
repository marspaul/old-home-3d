"""俯視地圖預覽：路照估出來的寬度畫、店家編號、導覽路線。python3 food/preview_map.py 輸出.png [x0 y0 x1 y1]"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build  # noqa: E402
import textures  # noqa: E402

w = json.load(open(os.path.join(HERE, '..', 'food_web', 'public', 'world', 'world.json')))
data = json.load(open(os.path.join(HERE, 'data', 'changhua.json')))
out = sys.argv[1] if len(sys.argv) > 1 else '/tmp/map.png'
X0, Y0, X1, Y1 = map(float, sys.argv[2:6]) if len(sys.argv) > 5 else (-1850, -1350, 250, 650)
S = float(os.environ.get("S", 1.0))   # 每公尺幾個像素
W, H = int((X1 - X0) * S), int((Y1 - Y0) * S)
img = Image.new('RGB', (W, H), (232, 230, 222)); d = ImageDraw.Draw(img)
P = lambda x, y: ((x - X0) * S, (Y1 - y) * S)
for b in data['buildings']:
    c = b[4]
    pts = [P(*build.ll(c[i], c[i + 1])) for i in range(0, len(c), 2)]
    if len(pts) > 2:
        d.polygon(pts, fill=(196, 190, 180), outline=(170, 164, 154))
col = {'primary': (255, 214, 120), 'secondary': (255, 228, 150), 'tertiary': (255, 255, 255)}
for e in sorted(w['edges'], key=lambda e: e['w']):
    p = e['p']; pts = [P(p[i], p[i + 1]) for i in range(0, len(p), 2)]
    c = col.get(e['k'], (250, 250, 250) if e['k'] not in ('footway', 'path', 'pedestrian', 'cycleway') else (214, 170, 150))
    d.line(pts, fill=(120, 120, 120), width=max(1, int(e['w'] * S) + 2), joint='curve')
for e in sorted(w['edges'], key=lambda e: e['w']):
    p = e['p']; pts = [P(p[i], p[i + 1]) for i in range(0, len(p), 2)]
    c = col.get(e['k'], (250, 250, 250) if e['k'] not in ('footway', 'path', 'pedestrian', 'cycleway') else (214, 170, 150))
    d.line(pts, fill=c, width=max(1, int(e['w'] * S)), joint='curve')
# 導覽路線
nodes = w['nodes']; ed = w['edges']
for leg in w['legs']:
    if len(leg) > 3:
        d.line([P(leg[k], leg[k + 1]) for k in range(0, len(leg), 2)], fill=(30, 140, 110), width=int(4 * S) + 1, joint='curve')
f = textures.font(int(16 * max(S, 1)))
for k, i in enumerate(w['tour']):
    s = w['shops'][i]
    x, y = P(s['x'], s['y'])
    r = 11 * max(S, 1)
    d.ellipse([x - r, y - r, x + r, y + r], fill=(190, 30, 30), outline=(255, 255, 255), width=2)
    t = str(k + 1); bb = d.textbbox((0, 0), t, font=f)
    d.text((x - (bb[0] + bb[2]) / 2, y - (bb[1] + bb[3]) / 2), t, font=f, fill=(255, 255, 255))
    d.text((x + r + 3, y - r), s['name'], font=f, fill=(120, 20, 20), stroke_width=3, stroke_fill=(255, 255, 255))
for m in w['landmarks']:
    x, y = P(m['x'], m['y'])
    d.rectangle([x - 7, y - 7, x + 7, y + 7], fill=(30, 100, 60), outline=(255, 255, 255), width=2)
    d.text((x + 10, y - 9), m['name'], font=f, fill=(20, 80, 50), stroke_width=3, stroke_fill=(255, 255, 255))
img.save(out)
print(out, W, H)
