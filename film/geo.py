"""範圍、座標、地形、地表分類。座標沿用老家模型：老家牆角為原點，X 沿中正路往東，Y 朝北，Z 朝上，公尺。"""
import json
import math
import os
import struct
import subprocess
import zlib

import numpy as np

from street import C, O, RECT, S, w2l

HERE = os.path.dirname(os.path.abspath(__file__))
LAT0, LON0 = 24.0838126, 120.5486522
KX, KY = 111320 * math.cos(math.radians(LAT0)), 110750
GROUND0 = 20.5  # 老家路口的海拔，模型裡當作 0
STEP = 5.0
X0, X1, Y0, Y1 = -1300, 1500, -2300, 1150
xs, ys = np.arange(X0, X1 + 1, STEP), np.arange(Y0, Y1 + 1, STEP)
GX, GY = np.meshgrid(xs, ys)


def l2w(x, y):
    return x * C - y * S + O[0], x * S + y * C + O[1]


def ll2l(lat, lon):
    return w2l(((lon - LON0) * KX, (lat - LAT0) * KY))


def smooth(t, a, b):
    t = np.clip((t - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def read_png(path):
    b, i, data = open(path, 'rb').read(), 8, b''
    while i < len(b):
        size, kind = struct.unpack('>I', b[i:i + 4])[0], b[i + 4:i + 8]
        if kind == b'IHDR':
            w, h, _, ctype = struct.unpack('>IIBB', b[i + 8:i + 18])
        if kind == b'IDAT':
            data += b[i + 8:i + 8 + size]
        i += 12 + size
    c = {2: 3, 6: 4}[ctype]
    raw, stride, prev, rows = zlib.decompress(data), w * c, bytearray(w * c), []
    for y in range(h):
        f, r = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for x in range(stride):
            a, u, q = r[x - c] if x >= c else 0, prev[x], prev[x - c] if x >= c else 0
            if f == 1: p = a
            elif f == 2: p = u
            elif f == 3: p = (a + u) // 2
            elif f == 4:
                e = a + u - q
                p = min((abs(e - a), 0, a), (abs(e - u), 1, u), (abs(e - q), 2, q))[2]
            else: p = 0
            r[x] = (r[x] + p) & 255
        rows.append(r)
        prev = r
    a = np.frombuffer(b''.join(bytes(r) for r in rows), np.uint8).reshape(h, w, c).astype(float)
    return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768


def dem(x, y, z):
    """公開高程圖磚（AWS Terrain Tiles），雙線性內插。"""
    e, n = l2w(x, y)
    lat, lon = LAT0 + n / KY, LON0 + e / KX
    size = 2 ** z * 256
    px = (lon + 180) / 360 * size - .5
    py = (1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2 * size - .5
    tx0, ty0 = int(px.min() // 256), int(py.min() // 256)
    tx1, ty1 = int((px.max() + 1) // 256), int((py.max() + 1) // 256)
    rows = []
    for ty in range(ty0, ty1 + 1):
        row = []
        for tx in range(tx0, tx1 + 1):
            path = f'{HERE}/data/dem/{z}_{tx}_{ty}.npy'
            if not os.path.exists(path):
                png = path[:-3] + 'png'
                subprocess.run(['curl', '-sf', '-m', '30', '-o', png, f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{tx}/{ty}.png'], check=True)
                np.save(path, read_png(png))
                os.remove(png)
            row.append(np.load(path))
        rows.append(np.hstack(row))
    a = np.vstack(rows)
    px, py = px - tx0 * 256, py - ty0 * 256
    i, j = np.floor(px).astype(int), np.floor(py).astype(int)
    u, v = px - i, py - j
    return (a[j, i] * (1 - u) + a[j, i + 1] * u) * (1 - v) + (a[j + 1, i] * (1 - u) + a[j + 1, i + 1] * u) * v


def blur(a, metres):
    n = int(3 * metres / STEP)
    g = np.exp(-.5 * (np.arange(-n, n + 1) * STEP / metres) ** 2)
    g /= g.sum()
    for axis in (0, 1):
        pad = np.pad(a, [(n, n) if i == axis else (0, 0) for i in (0, 1)], 'edge')
        a = np.apply_along_axis(lambda r: np.convolve(r, g, 'valid'), axis, pad)
    return a


def rect_dist(x, y, r=RECT):
    dx = np.maximum(np.maximum(r[0] - x, x - r[1]), 0)
    dy = np.maximum(np.maximum(r[2] - y, y - r[3]), 0)
    return np.hypot(dx, dy)


def inside(poly, x, y):
    r = np.zeros(np.shape(x), bool)
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if ay != by:
            r ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    return r


def stamp(mask, poly):
    px, py = [p[0] for p in poly], [p[1] for p in poly]
    i0, i1 = np.searchsorted(xs, (min(px), max(px)))
    j0, j1 = np.searchsorted(ys, (min(py), max(py)))
    if i1 > i0 and j1 > j0:
        mask[j0:j1, i0:i1] |= inside(poly, GX[j0:j1, i0:i1], GY[j0:j1, i0:i1])


# 對照衛星影像手描的山林範圍，單位是經緯度中心 (24.079, 120.553) 起算的公尺（東、北）
WOODS = [
    [(-212, 159), (-167, 179), (-87, 179), (-42, 144), (8, 94), (108, 64), (248, 59), (388, 74), (512, 84), (512, -256), (388, -226), (348, -176), (288, -96), (248, -56), (128, -16), (88, -56), (108, -86), (48, -206), (28, -156), (18, -96), (-72, -86), (-112, -136), (-162, -116), (-212, -106), (-282, -81), (-312, -41), (-322, -16), (-332, 39), (-272, 64), (-212, 84), (-182, 114)],
    [(-102, -206), (48, -226), (148, -276), (248, -356), (368, -356), (338, -316), (188, -266), (128, -226)],
]
WOODS = [[ll2l(24.079 + n * 2.65 / KY, 120.553 + e * 2.65 / KX) for e, n in w] for w in WOODS]


class Land:
    def __init__(self):
        raw = dem(GX, GY, 14)
        # 平地的高程混到房子高度，抹平得比山坡重
        wide, fine = blur(raw, 60), blur(raw, 16)
        self.h = wide + (fine - wide) * smooth(wide, 25, 38) - GROUND0
        self.h *= smooth(rect_dist(GX, GY), 0, 90)
        self.ways = [e for e in json.load(open(f'{HERE}/data/osm.json'))['elements'] if 'tags' in e]

    def z(self, x, y):
        u, v = (np.clip(x, X0, X1 - .01) - X0) / STEP, (np.clip(y, Y0, Y1 - .01) - Y0) / STEP
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        u, v = u - i, v - j
        h = self.h
        return (h[j, i] * (1 - u) + h[j, i + 1] * u) * (1 - v) + (h[j + 1, i] * (1 - u) + h[j + 1, i + 1] * u) * v

    def rings(self, e):
        geoms = [e['geometry']] if 'geometry' in e else [m['geometry'] for m in e.get('members', []) if m.get('role') == 'outer' and 'geometry' in m]
        out = []
        for g in geoms:
            pts = [ll2l(q['lat'], q['lon']) for q in g if q]
            if len(pts) > 3 and pts[0] == pts[-1]:
                out.append(pts[:-1])
        return out

    def mask(self, test):
        m = np.zeros(GX.shape, bool)
        for e in self.ways:
            if test(e['tags']):
                for r in self.rings(e):
                    stamp(m, r)
        return m

    def carve(self, lines):
        """把路面壓進地形：路中心高度往兩側攤平，再接回原本的坡。"""
        top, tot, acc = np.zeros(GX.shape), np.zeros(GX.shape), np.zeros(GX.shape)
        for pts, half in lines:
            r = half + 11
            for x, y, z in pts[::2]:
                i0, i1 = np.searchsorted(xs, (x - r, x + r))
                j0, j1 = np.searchsorted(ys, (y - r, y + r))
                if i1 <= i0 or j1 <= j0:
                    continue
                w = 1 - smooth(np.hypot(GX[j0:j1, i0:i1] - x, GY[j0:j1, i0:i1] - y), half + 4, r)
                s = np.s_[j0:j1, i0:i1]
                top[s] = np.maximum(top[s], w); tot[s] += w ** 4; acc[s] += w ** 4 * z
        ok = tot > 1e-6
        self.h[ok] += (acc[ok] / tot[ok] - self.h[ok]) * top[ok]
        d = rect_dist(GX, GY)
        self.h[d == 0] = 0
        self.h[rect_dist(GX, GY, (RECT[0] + 5, RECT[1] - 5, RECT[2] + 5, RECT[3] - 5)) == 0] = -1.5
