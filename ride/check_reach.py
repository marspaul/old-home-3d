"""匯出後跑：標出過不去的路段，並檢查每一站到老家車子真的騎得過去。用法：Blender 內附的 python 執行。"""
import collections
import gzip
import json
import math
import os
import struct
import sys

import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../ride_web/public/world')
w = json.load(open(os.path.join(OUT, 'world.json')))
NX, NY, T = w['nx'], w['ny'], w['tile']
solid = np.ones((NY * T * 2, NX * T * 2), bool)
z = np.zeros((NY * T, NX * T), np.float32)
for j in range(NY):
    for i in range(NX):
        p = os.path.join(OUT, f'0_{i}_{j}.bin')
        if not os.path.exists(p):
            continue
        raw = gzip.decompress(open(p, 'rb').read())
        n = struct.unpack('<I', raw[:4])[0]
        head = json.loads(raw[4:4 + n])
        bits = np.unpackbits(np.frombuffer(raw[-(2 * T) ** 2 // 8:], np.uint8), bitorder='little').reshape(2 * T, 2 * T)
        h = np.frombuffer(raw[-(2 * T) ** 2 // 8 - (T + 1) ** 2 * 2:-(2 * T) ** 2 // 8], '<u2').reshape(T + 1, T + 1)
        solid[j * 2 * T:(j + 1) * 2 * T, i * 2 * T:(i + 1) * 2 * T] = bits
        z[j * T:(j + 1) * T, i * T:(i + 1) * T] = head['z0'] + h[:-1, :-1] / 100
cell = lambda x, y: (int((y - w['y0']) * 2), int((x - w['x0']) * 2))


# 每一小段路量幾個橫切面：路寬裡找不到 1.6 公尺以上的空隙就標成過不去，路線規劃會避開
free = lambda x, y: (lambda c: 0 <= c[0] < solid.shape[0] and 0 <= c[1] < solid.shape[1] and not solid[c])(cell(x, y))


def gap(x, y, nx, ny, half):
    run = best = 0
    for s in np.arange(-half, half + .01, .2):
        run = run + .2 if free(x + nx * s, y + ny * s) else 0
        best = max(best, run)
    return best


shut = total = 0
for r in w['roads']:
    bad, half = [], max(r['w'], 1.6)
    for n, (p, q) in enumerate(zip(r['p'], r['p'][1:])):
        ln = math.dist(p[:2], q[:2]) or 1
        nx, ny = -(q[1] - p[1]) / ln, (q[0] - p[0]) / ln
        if any(gap(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, nx, ny, half) < 1.6 for t in np.linspace(0, 1, max(2, int(ln / .5) + 1))):
            bad.append(n)
    r['b'] = bad; shut += len(bad); total += len(r['p']) - 1


# 行車線：每一小段看車道上有沒有牆或柱子。車道位置跟網頁 traffic.js 的 lane() 同一組數字
def lane(r, car):
    big = r['k'] in ('primary', 'secondary', 'tertiary')
    return 0 if r['o'] else .5 if not big else (3.2 if car else 6) if r['k'] == 'primary' else r['w'] * .36


def blocked(p, q, off, half):
    ln = math.dist(p[:2], q[:2]) or 1
    c, s = (q[0] - p[0]) / ln, (q[1] - p[1]) / ln
    return any(not free(p[0] + c * u + s * (off + v), p[1] + s * u - c * (off + v)) for u in np.arange(0, ln + .01, .5) for v in (-half, 0, half))


count = [0, 0]
for r in w['roads']:
    big = r['k'] in ('primary', 'secondary', 'tertiary')
    if not big and not (r['k'] in ('residential', 'unclassified') and r['w'] >= 2.6):
        continue
    for key, car in (('c', True), ('m', False)):
        if car and not big:
            continue
        pairs = list(zip(r['p'], r['p'][1:]))
        # [順向不通的段, 逆向不通的段]
        r[key] = [[n for n, (p, q) in enumerate(pairs) if blocked(p, q, lane(r, car), .8 if car else .3)], [] if r['o'] else [n for n, (p, q) in enumerate(pairs) if blocked(q, p, lane(r, car), .8 if car else .3)]]
        count[0] += sum(map(len, r[key])); count[1] += len(pairs) * (1 if r['o'] else 2)
print(f'車道 {count[1]} 段，不通 {count[0]}（{count[0] / count[1]:.0%}）')
json.dump(w, open(os.path.join(OUT, 'world.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print(f'路段 {total}，過不去 {shut}（{shut / total:.0%}）')


def flood(x, y):
    dist = np.full(solid.shape, -1, np.int32)
    s = cell(x, y); dist[s] = 0; q = collections.deque([s])
    while q:
        a, b = q.popleft()
        for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            c = a + da, b + db
            if 0 <= c[0] < solid.shape[0] and 0 <= c[1] < solid.shape[1] and dist[c] < 0 and not solid[c]:
                dist[c] = dist[a, b] + 1; q.append(c)
    return dist


home = flood(-1.5, 4.6)
print(f'從老家門口騎得到的面積 {(home >= 0).sum() / 4e4:.1f} 公頃')
bad = 0
spots = [(s['name'], *s['start'][:2]) for s in w['stations']] + [(f'參數 {a}', *map(float, a.split(','))) for a in sys.argv[1:]]
for name, x, y in spots:
    d = home[cell(x, y)]; bad += d < 0
    near = home[cell(x, y)[0] - 20:cell(x, y)[0] + 20, cell(x, y)[1] - 20:cell(x, y)[1] + 20]
    print(f'{name:10s} {"到得了" if d >= 0 else "到不了"} 格數 {d}  高度 {z[cell(x, y)[0] // 2, cell(x, y)[1] // 2]:.1f}  周圍可達 {(near >= 0).mean():.0%}')
np.save(os.path.join(os.environ.get('TMPDIR', '/tmp'), 'home.npy'), home)
sys.exit(bool(bad))
