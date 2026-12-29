"""把 food/data/changhua.json（真實道路、建築、地形）和 food/shops.json（美食店家）做成騎車版的場景。

用一般 Python 跑（不用 Blender）：
    python3 -m pip install numpy scipy shapely mapbox-earcut pillow
    python3 food/build.py

產生 food_web/public/world/：
- w_*_*.glb   地形、道路（含標線、斑馬線）、房子（騎樓、店面、窗、招牌、頂樓水塔），每 1.2 公里見方一個檔；貼圖在 tex/
- world.json  路網（給導航和小地圖）、店家、地標、導覽路線、高度圖、樹的位置
- blocked.bin 每 1 公尺一格的碰撞格（房子、水），gzip 壓過

座標：老家牆角為原點，x 往東、y 往北、z 往上（公尺）。glTF 是 Y 朝上，所以寫檔時 (x, z, -y)。
"""
import gzip
import hashlib
import json
import math
import os
import struct
import sys
import time
from collections import defaultdict

import mapbox_earcut as earcut
import numpy as np
from PIL import Image
from scipy import ndimage
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon
from shapely.validation import make_valid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import textures  # noqa: E402

OUT = os.path.join(HERE, '..', 'food_web', 'public', 'world')
LAT0, LON0 = 24.0838126 - 1.6 / 110750, 120.5486522 + 20.6 / (111320 * math.cos(math.radians(24.0838126)))   # 老家牆角，跟 data/fetch_region.py 一樣
KX, KY = 111320 * math.cos(math.radians(LAT0)), 110750
t0 = time.time()
log = lambda *a: print(f'{time.time() - t0:6.1f}s', *a, flush=True)


def ll(lon, lat):
    return (lon - LON0) * KX, (lat - LAT0) * KY


def seed(*a):
    return int(hashlib.md5(repr(a).encode()).hexdigest()[:8], 16)


# ---------------------------------------------------------------- 地形
class Ground:
    """10 公尺一格的高度圖。DEM 是表面高度（含房子），先用最小值濾掉房子再抹平。每格沿同一條對角線切兩個三角形，網頁裡的高度也照這樣算。"""
    STEP = 10.0

    def __init__(self, dem, bbox):
        x0, y0 = ll(bbox[0], bbox[1]); x1, y1 = ll(bbox[2], bbox[3])
        self.x0, self.y0 = math.floor(x0 / 10) * 10, math.floor(y0 / 10) * 10
        self.nx, self.ny = int((x1 - self.x0) // 10) + 1, int((y1 - self.y0) // 10) + 1
        a = np.array(dem['dm'], float).reshape(dem['shape']) / 10
        xs = self.x0 + np.arange(self.nx) * 10; ys = self.y0 + np.arange(self.ny) * 10
        X, Y = np.meshgrid(xs, ys)
        lat = LAT0 + Y / KY; lon = LON0 + X / KX
        r = (dem['lat0'] - lat) / dem['step']; c = (lon - dem['lon0']) / dem['step']
        h = ndimage.map_coordinates(a, [r, c], order=1, mode='nearest')
        h = ndimage.minimum_filter(h, size=9)
        h = ndimage.gaussian_filter(h, 3.5)
        self.h = h - self.raw_at(h, 0, 0)

    def raw_at(self, h, x, y):
        i, j = (x - self.x0) / 10, (y - self.y0) / 10
        return float(ndimage.map_coordinates(h, [[j], [i]], order=1)[0])

    def z(self, x, y):
        """跟三角網一樣的內插：格子 (i,j) 從左下到右上切開。"""
        x = np.asarray(x, float); y = np.asarray(y, float)
        fx = np.clip((x - self.x0) / 10, 0, self.nx - 1.001); fy = np.clip((y - self.y0) / 10, 0, self.ny - 1.001)
        i = fx.astype(int); j = fy.astype(int); u = fx - i; v = fy - j
        h = self.h
        a, b, c, d = h[j, i], h[j, i + 1], h[j + 1, i], h[j + 1, i + 1]
        low = u >= v   # 右下三角 (a,b,d)
        return np.where(low, a + (b - a) * u + (d - b) * v, a + (d - c) * u + (c - a) * v)


# ---------------------------------------------------------------- glTF
class Mesh:
    def __init__(self):
        self.p, self.n, self.uv, self.col, self.i = [], [], [], [], []
        self.count = 0

    def add(self, pts, uvs, normal=None, col=None):
        """凸多邊形，pts 是 (x, y, z)。"""
        pts = np.asarray(pts, float); uvs = np.asarray(uvs, float)
        geo = np.cross(pts[1] - pts[0], pts[2] - pts[0]); ln = np.linalg.norm(geo)
        if normal is None:
            if ln < 1e-9:
                return
            normal = geo / ln
        elif ln > 1e-12 and np.dot(geo, normal) < 0:     # 繞的方向要跟法向一致，網頁只畫正面
            pts = pts[::-1]; uvs = uvs[::-1]
        k = self.count
        self.p.append(pts); self.uv.append(np.asarray(uvs, float)); self.n.append(np.repeat([normal], len(pts), 0))
        if col is not None:
            self.col.append(np.repeat([col], len(pts), 0))
        self.i.append(np.array([[k, k + t, k + t + 1] for t in range(1, len(pts) - 1)]))
        self.count += len(pts)

    def quad(self, a, b, c, d, uv):
        self.add([a, b, c, d], uv)

    def tris(self, pts, tri, uvs, normals, col=None):
        k = self.count
        pts = np.asarray(pts, float); tri = np.asarray(tri).reshape(-1, 3).copy(); normals = np.asarray(normals, float)
        geo = np.cross(pts[tri[:, 1]] - pts[tri[:, 0]], pts[tri[:, 2]] - pts[tri[:, 0]])
        flip = (geo * normals[tri[:, 0]]).sum(1) < 0
        tri[flip] = tri[flip][:, ::-1]
        self.p.append(np.asarray(pts, float)); self.uv.append(np.asarray(uvs, float)); self.n.append(np.asarray(normals, float))
        if col is not None:
            self.col.append(np.asarray(col, float))
        self.i.append(np.asarray(tri).reshape(-1, 3) + k)
        self.count += len(pts)

    def arrays(self):
        p = np.concatenate(self.p).astype(np.float32)
        return (np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1), (np.concatenate(self.n)[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32),
                np.concatenate(self.uv).astype(np.float32), np.concatenate(self.col).astype(np.float32) if self.col else None,
                np.concatenate(self.i).astype(np.uint32))


class Scene:
    TILE = 600.0

    def __init__(self):
        self.meshes = defaultdict(Mesh)
        self.mats = {}

    def m(self, mat, x, y):
        return self.meshes[(mat, int(x // self.TILE), int(y // self.TILE))]

    def write_split(self, folder, tex, block=2):
        """每 block×block 塊（預設 1.2 公里見方）存一個 glb，網頁先載騎士附近的。回傳各檔的範圍。"""
        groups = defaultdict(dict)
        for (mat, ti, tj), me in self.meshes.items():
            groups[(ti // block, tj // block)][(mat, ti, tj)] = me
        out = []
        for (bi, bj), ms in sorted(groups.items()):
            name = f'w_{bi}_{bj}.glb'
            sub = Scene(); sub.meshes = ms; sub.mats = {k: v for k, v in self.mats.items() if any(m == k for m, _, _ in ms)}
            sub.write(os.path.join(folder, name), tex)
            T = self.TILE * block
            out.append({'file': name, 'box': [bi * T, bj * T, (bi + 1) * T, (bj + 1) * T], 'mb': round(os.path.getsize(os.path.join(folder, name)) / 1e6, 1)})
        return out

    def write(self, path, tex):
        bin_, views, acc, meshes, nodes = bytearray(), [], [], [], []

        def view(data, target=None):
            while len(bin_) % 4:
                bin_.append(0)
            views.append({'buffer': 0, 'byteOffset': len(bin_), 'byteLength': len(data), **({'target': target} if target else {})})
            bin_.extend(data)
            return len(views) - 1

        def accessor(a, kind, comp, target, minmax=False):
            v = view(a.tobytes(), target)
            d = {'bufferView': v, 'componentType': comp, 'count': len(a), 'type': kind}
            if minmax:
                d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
            acc.append(d)
            return len(acc) - 1

        images, textures_, materials, mat_ix = [], [], [], {}
        for name, spec in self.mats.items():
            m = {'name': name, 'pbrMetallicRoughness': {'baseColorFactor': list(spec.get('color', (1, 1, 1))) + [1], 'metallicFactor': spec.get('metal', 0), 'roughnessFactor': spec.get('rough', .9)}}
            if spec.get('tex'):
                # 貼圖存成 tex/ 底下的檔案，各塊 glb 共用（網頁同名的材質也只留一份）
                name_ = spec['tex']; ext = 'png' if name_ in ('signs', 'stamp') else 'jpg'
                rel = f'tex/{name_}.{ext}'; full = os.path.join(os.path.dirname(path), rel)
                if not os.path.exists(full):
                    os.makedirs(os.path.dirname(full), exist_ok=True)
                    img = tex[name_][0] if isinstance(tex[name_], tuple) else tex[name_]
                    # glTF 的貼圖座標 v=0 在圖的上緣；這裡的座標都是從下往上算的，所以存檔時上下翻過來
                    img.convert('RGB').transpose(Image.FLIP_TOP_BOTTOM).save(full, 'PNG' if ext == 'png' else 'JPEG', quality=86)
                images.append({'uri': rel, 'mimeType': 'image/png' if ext == 'png' else 'image/jpeg', 'name': name_})
                textures_.append({'sampler': 1 if spec['tex'] in ('signs', 'stamp') else 0, 'source': len(images) - 1})
                m['pbrMetallicRoughness']['baseColorTexture'] = {'index': len(textures_) - 1}
            if spec.get('emit'):
                m['emissiveFactor'] = list(spec['emit'])
                if spec.get('tex'):
                    m['emissiveTexture'] = {'index': len(textures_) - 1}
            if spec.get('double'):
                m['doubleSided'] = True
            if spec.get('alpha'):
                m['alphaMode'] = 'BLEND'; m['pbrMetallicRoughness']['baseColorFactor'][3] = spec['alpha']
            m['extras'] = {k: v for k, v in spec.items() if k in ('layer', 'kind')}
            materials.append(m); mat_ix[name] = len(materials) - 1
        for (mat, ti, tj), me in sorted(self.meshes.items()):
            if not me.count:
                continue
            p, n, uv, col, i = me.arrays()
            attrs = {'POSITION': accessor(p, 'VEC3', 5126, 34962, True), 'NORMAL': accessor(n, 'VEC3', 5126, 34962), 'TEXCOORD_0': accessor(uv, 'VEC2', 5126, 34962)}
            if col is not None:
                attrs['COLOR_0'] = accessor(col, 'VEC3', 5126, 34962)
            prim = {'attributes': attrs, 'indices': accessor(i.ravel(), 'SCALAR', 5125, 34963), 'material': mat_ix[mat]}
            meshes.append({'name': f'{mat}_{ti}_{tj}', 'primitives': [prim]})
            nodes.append({'name': f'{mat}_{ti}_{tj}', 'mesh': len(meshes) - 1})
        gl = {'asset': {'version': '2.0', 'generator': 'old-home-3d food/build.py'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'meshes': meshes,
              'materials': materials, 'textures': textures_, 'images': images,
              'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}, {'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}],
              'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(bin_)}]}
        js = json.dumps(gl, ensure_ascii=False, separators=(',', ':')).encode()
        js += b' ' * (-len(js) % 4)
        while len(bin_) % 4:
            bin_.append(0)
        with open(path, 'wb') as f:
            f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bin_)))
            f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
            f.write(struct.pack('<II', len(bin_), 0x004E4942)); f.write(bin_)


# ---------------------------------------------------------------- 線段工具
TEX_M = {'asphalt': 4.0, 'concrete': 6.0, 'pavers': 2.0, 'ground': 8.0, 'gutter': 3.0, 'apron': 1.8, 'ballast': 2.0, 'water': 5.0, 'floor_tile': 2.0, 'white': 1, 'yellow': 1, 'red': 1, 'steel': 1}


def wuv(mat, x, y):
    """地面類材質的貼圖座標：照世界座標，一張貼圖代表幾公尺"""
    k = TEX_M.get(mat, 1.0)
    return (x / k, y / k)


def cross2(a, b):
    return a[0] * b[1] - a[1] * b[0]


def resample(pts, step):
    out = [pts[0]]
    for a, b in zip(pts[:-1], pts[1:]):
        d = math.dist(a, b); n = max(1, int(math.ceil(d / step)))
        for k in range(1, n + 1):
            out.append((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n))
    return out


def normals(pts):
    """每個點的左手法向（往左轉 90 度），轉角用兩邊方向的平均，斜接長度最多 2 倍。"""
    p = np.asarray(pts, float); n = len(p)
    d = np.diff(p, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1)[:, None], 1e-9)
    left = np.stack([-d[:, 1], d[:, 0]], 1)
    out = np.zeros((n, 2))
    out[0] = left[0]; out[-1] = left[-1]
    for k in range(1, n - 1):
        m = left[k - 1] + left[k]; ln = np.linalg.norm(m)
        m = left[k] if ln < 1e-6 else m / ln
        cos = max(.5, float(np.dot(m, left[k])))
        out[k] = m / cos
    return out


def lengths(pts):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.asarray(pts, float), axis=0), axis=1))])


# ---------------------------------------------------------------- 道路
WIDTH = {'motorway': 24, 'trunk': 18, 'primary': 16, 'secondary': 13, 'tertiary': 10, 'unclassified': 7, 'residential': 6, 'living_street': 4.5,
         'service': 4, 'pedestrian': 4, 'track': 3, 'cycleway': 2.5, 'footway': 2.0, 'path': 1.8, 'steps': 2.4}
RANK = {'motorway': 9, 'trunk': 8, 'primary': 7, 'secondary': 6, 'tertiary': 5, 'unclassified': 4, 'residential': 3, 'living_street': 2, 'service': 2, 'track': 1,
        'pedestrian': 1, 'cycleway': 1, 'footway': 0, 'path': 0, 'steps': 0}
CAR = {'motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'unclassified', 'residential', 'living_street', 'service', 'track'}
RIDE = CAR | {'pedestrian', 'cycleway', 'footway', 'path'}


def load_roads(data):
    """把 Overture 的路段在共用的點切開成邊。回傳 edges：{k, n, pts, a, b, flags, level}，a/b 是節點編號。"""
    raw = []
    for r in data['roads']:
        f = set(r['f'])
        if 'is_under_construction' in f:
            continue
        c = r['p']; pts = [ll(c[i], c[i + 1]) for i in range(0, len(c), 2)]
        raw.append((r, pts))
    key = lambda p: (round(p[0] * 20), round(p[1] * 20))
    use = defaultdict(set)
    for n, (r, pts) in enumerate(raw):
        for k, p in enumerate(pts):
            use[key(p)].add(n)
    node_id, nodes = {}, []

    def node(p):
        k = key(p)
        if k not in node_id:
            node_id[k] = len(nodes); nodes.append(p)
        return node_id[k]
    edges = []
    for n, (r, pts) in enumerate(raw):
        cut = [0] + [k for k in range(1, len(pts) - 1) if len(use[key(pts[k])]) > 1] + [len(pts) - 1]
        for s, e in zip(cut[:-1], cut[1:]):
            seg = pts[s:e + 1]
            if lengths(seg)[-1] < .3:
                continue
            edges.append({'k': r['k'], 'n': r['n'], 'pts': seg, 'a': node(seg[0]), 'b': node(seg[-1]), 'flags': r['f'], 'level': r['l'], 'surface': r['s']})
    return edges, nodes


def measure(edges, tree, polys):
    """沿路每 6 公尺往兩邊量到房子的距離：路寬照兩邊房子之間的寬度估，中線往兩排房子的正中間挪。"""
    stat = defaultdict(int)
    for e in edges:
        k = e['k']; d = WIDTH.get(k, 6)
        e['w'] = d; e['shift'] = None
        if k in ('rail', 'steps') or e['level'] >= 1:
            continue
        pts = resample(e['pts'], 3.0); e['pts'] = pts
        L = lengths(pts); nor = normals(pts)
        samples = []
        for idx in range(len(pts)):
            if L[idx] < 4 or L[-1] - L[idx] < 4 or idx % 2:
                continue
            p = np.array(pts[idx]); nl = nor[idx] / np.linalg.norm(nor[idx])
            dist = []
            for sg in (1, -1):
                ray = LineString([p, p + sg * nl * 24])
                best = 99
                for j in tree.query(ray, predicate='intersects'):
                    x = ray.intersection(polys[j])
                    if not x.is_empty:
                        best = min(best, Point(p).distance(x))
                dist.append(best)
            if 0.3 < dist[0] < 24 and 0.3 < dist[1] < 24:
                samples.append((idx, dist[0], dist[1]))
        if len(samples) >= max(1, len(pts) // 8):
            c = float(np.median([a + b for _, a, b in samples]))
            m = .25 if c < 6 else .6 if c < 10 else 1.4 if c < 16 else 2.4 if c < 24 else 3.2
            if k in CAR:
                e['w'] = float(np.clip(c - 2 * m, .55 * d, 1.7 * d))
            e['w'] = min(e['w'], c - .3)
            e['corridor'] = c
            off = np.zeros(len(pts)); have = np.zeros(len(pts))
            for idx, a, b in samples:
                off[idx] = (a - b) / 2; have[idx] = 1
            xs = np.nonzero(have)[0]
            off = np.interp(np.arange(len(pts)), xs, ndimage.median_filter(off[xs], size=min(5, len(xs))))
            off = np.clip(off, -3, 3)
            taper = np.clip(np.minimum(L, L[-1] - L) / 14, 0, 1)
            e['shift'] = off * taper * taper * (3 - 2 * taper)
            stat['量到'] += 1
        else:
            stat['沒量到'] += 1
        e['w'] = max(e['w'], 1.6)
    # 短的路段量不到：同名的路取中位數，沒名字的照相連、同等級的路
    by_name = defaultdict(list)
    for e in edges:
        if 'corridor' in e and e['n'] and e['k'] in CAR:
            by_name[(e['n'], e['k'])].append(e['w'])
    at = defaultdict(list)
    for n, e in enumerate(edges):
        at[e['a']].append(n); at[e['b']].append(n)
    for e in edges:
        if 'corridor' in e or e['k'] not in CAR:
            continue
        if by_name.get((e['n'], e['k'])):
            e['w'] = float(np.median(by_name[(e['n'], e['k'])])); e['guess'] = 'name'; stat['同名'] += 1
    for _ in range(3):
        for e in edges:
            if 'corridor' in e or 'guess' in e or e['k'] not in CAR:
                continue
            nb = [edges[m]['w'] for v in (e['a'], e['b']) for m in at[v] if edges[m] is not e and edges[m]['k'] == e['k'] and ('corridor' in edges[m] or 'guess' in edges[m])]
            if nb:
                e['w'] = float(np.median(nb)); e['guess'] = 'near'; stat['照隔壁'] += 1
    log('路寬', dict(stat))


def shifted(e):
    pts = np.asarray(e['pts'], float)
    if e.get('shift') is None:
        return pts
    nor = normals(pts)
    nl = nor / np.linalg.norm(nor, axis=1)[:, None]
    return pts + nl * e['shift'][:, None]


def ribbon(sc, mat, pts, d0, d1, g, up, keep=None, uvmode='world', v0=0):
    """沿線兩條偏移線之間鋪面。keep(i) 決定第 i 段要不要畫。"""
    pts = np.asarray(pts, float); nor = normals(pts)
    a = pts + nor * d0; b = pts + nor * d1
    za = g.z(a[:, 0], a[:, 1]) + up; zb = g.z(b[:, 0], b[:, 1]) + up
    L = lengths(pts)
    for i in range(len(pts) - 1):
        if keep is not None and not keep(i):
            continue
        q = [(*a[i], za[i]), (*b[i], zb[i]), (*b[i + 1], zb[i + 1]), (*a[i + 1], za[i + 1])]
        if uvmode == 'world':
            uv = [wuv(mat, p[0], p[1]) for p in q]
        else:
            uv = [(d0, L[i] + v0), (d1, L[i] + v0), (d1, L[i + 1] + v0), (d0, L[i + 1] + v0)]
        mid = (pts[i] + pts[i + 1]) / 2
        sc.m(mat, *mid).add(q, uv, (0, 0, 1) if (d1 > d0) else (0, 0, 1))


def rect(sc, mat, c, u, w, l, g, up):
    """地上的長方形：中心 c、長邊方向 u、寬 w（橫）、長 l（沿 u）。"""
    c = np.asarray(c, float); u = np.asarray(u, float) / np.linalg.norm(u); v = np.array([-u[1], u[0]])
    q2 = [c - u * l / 2 - v * w / 2, c - u * l / 2 + v * w / 2, c + u * l / 2 + v * w / 2, c + u * l / 2 - v * w / 2]
    z = g.z([p[0] for p in q2], [p[1] for p in q2]) + up
    q = [(p[0], p[1], h) for p, h in zip(q2, z)]
    if cross2(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])) < 0:
        q = q[::-1]
    sc.m(mat, *c).add(q, [wuv(mat, p[0], p[1]) for p in q], (0, 0, 1))


def build_roads(sc, edges, nodes, g):
    deg = defaultdict(list)
    for n, e in enumerate(edges):
        if e['k'] in RIDE and e['level'] < 1:
            deg[e['a']].append(n); deg[e['b']].append(n)
    rad = {}
    for v, es in deg.items():
        rad[v] = max(edges[n]['w'] / 2 for n in es)
    stat = defaultdict(int)
    for n, e in enumerate(edges):
        k = e['k']
        if k == 'rail':
            if e['level'] >= 1:
                continue
            pts = resample(e['pts'], 4.0)
            ribbon(sc, 'ballast', pts, -1.8, 1.8, g, .03)
            for s in (-.75, .75):
                ribbon(sc, 'steel', pts, s - .04, s + .04, g, .18)
            stat['鐵路'] += 1
            continue
        if k not in WIDTH:
            continue
        pts = shifted(e); h = e['w'] / 2
        if len(pts) > 2:
            pts = np.asarray(LineString(pts).simplify(.08).coords)
        if e['level'] >= 1:      # 高架：橋面和橋墩，騎不上去
            elevated(sc, pts, h, g); stat['高架'] += 1
            continue
        if k == 'steps':
            ribbon(sc, 'concrete', pts, -h, h, g, .05); continue
        mat = 'asphalt' if k in CAR else 'pavers' if k in ('footway', 'path', 'pedestrian', 'cycleway') else 'concrete'
        if k in ('service', 'living_street') and h < 2:
            mat = 'concrete'
        ribbon(sc, mat, pts, -h, h, g, .04 + .006 * RANK.get(k, 0))
        if k in CAR and h > 2.4 and k != 'track':     # 路邊的水溝蓋、水泥邊
            for sg in (-1, 1):
                ribbon(sc, 'gutter', pts, min(sg * (h - .38), sg * h), max(sg * (h - .38), sg * h), g, .045 + .006 * RANK.get(k, 0))
        stat[mat] += 1
        markings(sc, e, pts, h, g, rad.get(e['a'], 0) if len(deg[e['a']]) > 2 else 0, rad.get(e['b'], 0) if len(deg[e['b']]) > 2 else 0, n)
    # 路口：鋪一個圓把各條路的轉角補起來
    for v, es in deg.items():
        if len(es) < 2:
            continue
        car = [n for n in es if edges[n]['k'] in CAR]
        if not car:
            continue
        r = max(edges[n]['w'] / 2 for n in car)
        x, y = nodes[v]; ring = [(x + r * math.cos(t), y + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 20, endpoint=False)]
        z = g.z([p[0] for p in ring], [p[1] for p in ring]) + .04 + .006 * 8
        sc.m('asphalt', x, y).add([(p[0], p[1], h) for p, h in zip(ring, z)], [wuv('asphalt', *p) for p in ring], (0, 0, 1))
        if len(es) > 2:
            stat['路口'] += 1
            for n in car:
                crossing(sc, edges[n], v, r, g, nodes)
    log('道路', dict(stat))
    return deg, rad


def markings(sc, e, pts, h, g, ra, rb, n):
    """標線：雙黃線／黃線、白色邊線、車道虛線、紅黃線。路口附近不畫。"""
    k = e['k']; w = 2 * h
    L = lengths(pts); total = L[-1]
    ok = lambda i, pad=4.5: L[i] > ra + pad and L[i + 1] < total - rb - pad
    up = .04 + .006 * 9
    if k in ('primary', 'secondary', 'trunk') and w >= 9:
        for s in (-.17, .17):
            ribbon(sc, 'yellow', pts, s - .06, s + .06, g, up, ok)
    elif k == 'tertiary' and w >= 7.5:
        ribbon(sc, 'yellow', pts, -.07, .07, g, up, ok)
    if k in ('primary', 'secondary', 'tertiary', 'trunk') and w >= 8:
        for s in (-1, 1):
            a = s * (h - .45)
            ribbon(sc, 'white', pts, min(a, a + s * .12), max(a, a + s * .12), g, up, ok)
        if w >= 13:     # 快慢車道分隔虛線：畫 4 公尺、空 6 公尺
            fine = resample([tuple(q) for q in pts], 2.0); Lf = lengths(fine)
            okf = lambda i: Lf[i] > ra + 4.5 and Lf[i + 1] < total - rb - 4.5 and (Lf[i] % 10) < 4
            for s in (-1, 1):
                a = s * (h - 3.2)
                ribbon(sc, 'white', fine, a - .07, a + .07, g, up, okf)
    elif k in ('residential', 'unclassified') and w >= 6.5 and seed(n) % 10 < 4:   # 一些巷道邊上的紅線、黃線
        mat = 'red' if seed(n, 1) % 2 else 'yellow'
        for s in (-1, 1):
            a = s * (h - .25)
            ribbon(sc, mat, pts, min(a, a + s * .1), max(a, a + s * .1), g, up, lambda i: ok(i, 1.5))


CROSS_ZONES = []


def crossing(sc, e, v, r, g, nodes):
    """斑馬線和停止線：從路口往外 r+0.8 公尺起，3 公尺長。"""
    if e['k'] not in ('primary', 'secondary', 'tertiary', 'trunk', 'unclassified') or e['w'] < 6.5:
        return
    pts = np.asarray(e['pts'], float)
    if e['b'] == v:
        pts = pts[::-1]
    L = lengths(pts)
    if L[-1] < r + 8:
        return
    at = lambda d: np.array([np.interp(d, L, pts[:, 0]), np.interp(d, L, pts[:, 1])])
    d0 = r + .8; c = at(d0 + 1.5); u = at(d0 + 2.5) - at(d0 + .5); u /= np.linalg.norm(u)
    side = np.array([-u[1], u[0]])
    half = e['w'] / 2 - .5
    zone = Polygon([c - side * half - u * 1.6, c + side * half - u * 1.6, c + side * half + u * 3.2, c - side * half + u * 3.2])
    if any(zone.intersects(q) for q in CROSS_ZONES):     # 跟另一條路的斑馬線疊在一起（路口太小）就不畫
        return
    CROSS_ZONES.append(zone)
    for s in np.arange(-half + .25, half - .2, .9):
        rect(sc, 'white', c + side * s, u, .45, 3.0, g, .04 + .006 * 10)
    # 停止線在往路口來的那一側（靠右行駛：面向路口時的右邊，也就是 -side）
    stop = at(d0 + 4.2)
    rect(sc, 'white', stop - side * (e['w'] / 4), side, .4, e['w'] / 2 - .4, g, .04 + .006 * 10)


def elevated(sc, pts, h, g):
    pts = np.asarray(pts, float); nor = normals(pts); z = g.z(pts[:, 0], pts[:, 1]) + 7.5
    for i in range(len(pts) - 1):
        a0, a1 = pts[i] - nor[i] * h, pts[i + 1] - nor[i + 1] * h; b0, b1 = pts[i] + nor[i] * h, pts[i + 1] + nor[i + 1] * h
        m = sc.m('concrete', *pts[i])
        m.add([(*a0, z[i]), (*a1, z[i + 1]), (*b1, z[i + 1]), (*b0, z[i])], [(0, 0), (1, 0), (1, 1), (0, 1)], (0, 0, 1))
        m.add([(*b0, z[i] - 1.2), (*b1, z[i + 1] - 1.2), (*a1, z[i + 1] - 1.2), (*a0, z[i] - 1.2)], [(0, 0), (1, 0), (1, 1), (0, 1)], (0, 0, -1))
        for p, q in ((a0, a1), (b1, b0)):
            m.add([(*p, z[i] - 1.2), (*q, z[i + 1] - 1.2), (*q, z[i + 1]), (*p, z[i])], [(0, 0), (1, 0), (1, 1), (0, 1)])
    L = lengths(pts)
    for d in np.arange(15, L[-1] - 5, 30):
        c = np.array([np.interp(d, L, pts[:, 0]), np.interp(d, L, pts[:, 1])])
        box(sc, 'concrete', c, (1, 0), 1.6, 1.6, float(g.z(*c)) - .2, float(np.interp(d, L, z)) - 1.2)


def box(sc, mat, c, u, w, l, z0, z1, top=True):
    c = np.asarray(c, float); u = np.asarray(u, float) / np.linalg.norm(u); v = np.array([-u[1], u[0]])
    q = [c - u * l / 2 - v * w / 2, c + u * l / 2 - v * w / 2, c + u * l / 2 + v * w / 2, c - u * l / 2 + v * w / 2]
    m = sc.m(mat, *c)
    for i in range(4):
        p, r = q[i], q[(i + 1) % 4]; e = math.dist(p, r)
        m.add([(*p, z0), (*r, z0), (*r, z1), (*p, z1)], [(0, z0), (e, z0), (e, z1), (0, z1)])
    if top:
        m.add([(*p, z1) for p in q], [tuple(p) for p in q], (0, 0, 1))


# ---------------------------------------------------------------- 房子
WALLS = 8
SHOPS = 6


def floors_of(b, area, rnd):
    fl, h, cls = b[0], b[1], b[2]
    if fl:
        return int(fl)
    if h:
        return max(1, int(round(h / 3.2)))
    if cls in ('apartments', 'hotel', 'office', 'hospital'):
        return 7 + rnd % 6
    if cls in ('school', 'university', 'college', 'government', 'civic', 'public'):
        return 3 + rnd % 2
    if cls in ('temple', 'shrine', 'religious', 'church', 'roof', 'shed', 'garage', 'carport', 'kiosk', 'hut'):
        return 1
    if cls in ('industrial', 'warehouse', 'factory', 'train_station', 'transportation'):
        return 1 if area > 300 else 2
    if area < 14:
        return 1
    if area > 1500:
        return 2 + rnd % 3
    if area > 350:
        return 4 + rnd % 5
    return (2, 3, 3, 3, 4, 4, 5)[rnd % 7]


def build_houses(sc, data, g, edges):
    """每棟房子：外牆照輪廓往上拉，臨路的一樓做成店面和騎樓，臨路的樓上有窗和鐵窗，屋頂有水塔、頂樓加蓋。"""
    polys, info = [], []
    stat = defaultdict(int)
    road_polys = [LineString(shifted(e)).buffer(e['w'] / 2 - .2, cap_style='flat') for e in edges
                  if e['k'] in CAR and e['level'] < 1 and e['k'] not in ('track',) and len(e['pts']) > 1]
    road_tree = STRtree(road_polys)
    for b in data['buildings']:
        c = b[4]
        if len(c) < 6:
            continue
        pts = [ll(c[i], c[i + 1]) for i in range(0, len(c), 2)]
        try:
            p = Polygon(pts)
            if not p.is_valid:
                p = make_valid(p)
                p = max(getattr(p, 'geoms', [p]), key=lambda q: q.area if q.geom_type == 'Polygon' else 0)
            p = p.simplify(.15)
        except Exception:
            continue
        if p.geom_type != 'Polygon' or p.area < 4:
            continue
        # 房子輪廓壓到路的那一塊切掉（地圖上的路和房子沒對齊時，路優先，騎得過去）
        cut = [road_polys[j] for j in road_tree.query(p) if road_polys[j].intersects(p)]
        if cut:
            q = p
            for r in cut:
                q = q.difference(r)
            q = max(getattr(q, 'geoms', [q]), key=lambda g: g.area if g.geom_type == 'Polygon' else 0) if not q.is_empty else q
            if q.is_empty or q.geom_type != 'Polygon' or q.area < 4:
                stat['被路切掉'] += 1
                continue
            if q.area < p.area - .3:
                stat['被路切一角'] += 1
            p = q.simplify(.1)
        from shapely.geometry.polygon import orient
        p = orient(Polygon(p.exterior), 1)
        polys.append(p); info.append(b)
    tree = STRtree(polys)
    log('房子', len(polys))
    # 路的邊線：判斷牆是不是臨路
    road_lines, road_half, road_kind, road_name = [], [], [], []
    for e in edges:
        if e['k'] in RIDE and e['level'] < 1 and e['k'] not in ('footway', 'path', 'steps'):
            road_lines.append(LineString(shifted(e))); road_half.append(e['w'] / 2); road_kind.append(e['k']); road_name.append(e['n'])
    rtree = STRtree(road_lines)
    heights = []
    for p, b in zip(polys, info):
        heights.append(floors_of(b, p.area, seed(round(p.centroid.x, 1), round(p.centroid.y, 1))))
    fronts = []   # 臨路的牆：給店家招牌用
    tanks = []
    for n, (p, b, fl) in enumerate(zip(polys, info, heights)):
        rs = seed(n, round(p.centroid.x), round(p.centroid.y))
        ring = list(p.exterior.coords)[:-1]
        z0 = float(np.min(g.z([q[0] for q in ring], [q[1] for q in ring]))) - .3
        cls = b[2]
        temple = cls in ('temple', 'shrine', 'religious')
        big = fl == 1 and p.area > 300
        H = fl * 3.2 + (.6 if fl > 1 else .3)
        wall = rs % WALLS
        gf = 3.4
        near = list(tree.query(p.buffer(.5)))
        for i in range(len(ring)):
            A, B = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
            e = float(np.linalg.norm(B - A))
            if e < .2:
                continue
            u = (B - A) / e; out = np.array([u[1], -u[0]])     # 逆時針的外側在右手邊
            mid = (A + B) / 2
            # 跟隔壁共用的牆：隔壁比較高的那段不用畫
            cover = 0.0
            seg = LineString([A + u * min(.3, e / 3), B - u * min(.3, e / 3)]).buffer(.35)
            for j in near:
                if j != n and polys[j].intersects(seg) and polys[j].intersection(seg).area > seg.area * .45:
                    cover = max(cover, heights[j] * 3.2 + .3)
            if cover >= H + .85:
                stat['共用牆'] += 1
                continue
            if fl >= 2 and not big and cover < H + .9:     # 女兒牆：屋頂邊上高 90 公分的矮牆，外面一面加上緣
                parapet(sc, f'side_{wall}', A, B, out, e, z0 + max(H, cover), z0 + H + .9, z0)
            if cover >= H - .05:
                stat['共用牆'] += 1
                continue
            # 臨路：牆外 6 公尺內有路
            probe = Point(mid + out * 1.0)
            street = None
            for j in rtree.query(probe.buffer(7.5)):
                dd = road_lines[j].distance(probe) - road_half[j]
                if dd < 5.5 and (street is None or dd < street[0]):
                    street = (dd, j)
            m_side = f'side_{wall}'
            lo = max(cover, 0)
            if street is not None and e > 2.2 and not big and not temple:
                stat['臨路牆'] += 1
                if lo < gf:
                    shopfront(sc, A, B, u, out, e, z0, gf, rs + i, fl > 1 and e > 3 and road_kind[street[1]] in CAR)
                top = max(lo, gf)
                if H > top:
                    wall_face(sc, f'facade_{wall}', A, B, e, z0 + top, z0 + H, z0 + gf, 3.2)
                fronts.append({'a': A.tolist(), 'b': B.tolist(), 'out': out.tolist(), 'z0': z0, 'fl': fl, 'h': H, 'n': n, 'road': street[1], 'street': road_name[street[1]], 'rk': road_kind[street[1]], 'rw': road_half[street[1]] * 2, 'gap': street[0]})
                if fl >= 2 and (rs + i) % 5 < 3:
                    generic_sign(sc, A, B, u, out, e, z0, H, rs + i)
                if fl >= 3 and e > 4 and (rs + i) % 7 < 2:
                    generic_sign(sc, B - u * 1.4, B, u, out, 1.4, z0 + 3.2, H, rs + i + 1)
                for k in range(1, fl):     # 窗戶上的遮雨棚
                    if seed(n, i, k) % 100 < 45:
                        awning(sc, A, B, u, out, e, z0 + gf + (k - 1) * 3.2 + 2.85, seed(n, i, k) % 4)
                if street[0] > .3:          # 騎樓外到路邊的地磚
                    d_ = min(street[0] + .4, 5.0)
                    q = [A, B, B + out * d_, A + out * d_]
                    zq = g.z([c[0] for c in q], [c[1] for c in q]) + .06
                    sc.m('apron', *A).add([(*c, h_) for c, h_ in zip(q, zq)], [wuv('apron', *c) for c in q], (0, 0, 1))
            else:
                mat = 'roof_metal_white' if big else 'temple' if temple else m_side
                wall_face(sc, mat, A, B, e, z0 + lo, z0 + H, z0, 3.2)
        # 屋頂
        coords = np.array(ring)
        tri = earcut.triangulate_float64(coords, np.array([len(coords)], dtype=np.uint32))
        if len(tri):
            zz = np.full(len(coords), z0 + H)
            mat = 'roof_metal_blue' if big and rs % 2 else 'roof_metal_white' if big else 'roof_tile_red' if temple else ('roof', 'roof', 'roof_dark', 'roof_green', 'roof_red', 'roof_dark')[(rs >> 9) % 6]
            sc.m(mat, *coords[0]).tris(np.c_[coords, zz], np.asarray(tri).reshape(-1, 3), coords, np.tile([0, 0, 1], (len(coords), 1)))
        # 女兒牆、水塔、頂樓加蓋
        if fl >= 2 and p.area > 25:
            inner = p.buffer(-1.2)
            if not inner.is_empty and inner.geom_type == 'Polygon':
                if rs % 4 == 0 and inner.area > 30:
                    r = inner.minimum_rotated_rectangle
                    rc = np.array(r.exterior.coords)[:4]
                    cen = rc.mean(0); rc = cen + (rc - cen) * .75
                    if Polygon(rc).within(p):
                        prism(sc, 'roof_metal_blue' if rs % 3 else 'roof_metal_white', rc, z0 + H, z0 + H + 2.7)
                        stat['頂樓加蓋'] += 1
                if (rs >> 5) % 10 < 4:
                    q = Point(np.array(inner.exterior.coords)[(rs >> 3) % (len(inner.exterior.coords) - 1)])
                    if inner.buffer(.01).contains(q):
                        tanks.append((q.x, q.y, z0 + H, (rs >> 7) % 3))
    for x, y, z, kind in tanks:
        tank(sc, x, y, z, kind)
    log('房子牆面', dict(stat), '水塔', len(tanks))
    return polys, heights, fronts


def parapet(sc, mat, A, B, out, e, za, zb, zbase):
    if zb - za < .05:
        return
    wall_face(sc, mat, A, B, e, za, zb, zbase, 3.2)
    a, b = A - out * .2, B - out * .2
    sc.m(mat, *A).add([(*A, zb), (*B, zb), (*b, zb), (*a, zb)], [(0, 0), (e / 3.6, 0), (e / 3.6, .05), (0, .05)], (0, 0, 1))
    sc.m(mat, *A).add([(*b, za), (*a, za), (*a, zb), (*b, zb)], [(0, 0), (e / 3.6, 0), (e / 3.6, .3), (0, .3)])


def awning(sc, A, B, u, out, e, z, kind):
    """鐵皮遮雨棚：從牆上往外斜 0.75 公尺"""
    a, b = A + u * .25, B - u * .25
    if np.linalg.norm(b - a) < .8:
        return
    mat = f'awning_{kind}'
    m = sc.m(mat, *A)
    m.add([(*a, z), (*b, z), (*(b + out * .75), z - .32), (*(a + out * .75), z - .32)], [(0, 0), (e / 2, 0), (e / 2, 1), (0, 1)])
    m.add([(*(a + out * .75), z - .32), (*(b + out * .75), z - .32), (*b, z), (*a, z)], [(0, 0), (e / 2, 0), (e / 2, 1), (0, 1)])
    m.add([(*(a + out * .75), z - .46), (*(b + out * .75), z - .46), (*(b + out * .75), z - .32), (*(a + out * .75), z - .32)], [(0, 0), (e / 2, 0), (e / 2, .2), (0, .2)])


def wall_face(sc, mat, A, B, e, za, zb, zbase, fh, bay=3.6):
    if zb - za < .05:
        return
    m = sc.m(mat, *A)
    u0, u1 = 0, e / bay
    v0, v1 = (za - zbase) / fh, (zb - zbase) / fh
    m.add([(*A, za), (*B, za), (*B, zb), (*A, zb)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])


def shopfront(sc, A, B, u, out, e, z0, gf, rs, arcade):
    """一樓：騎樓往內退 2.6 公尺，騎樓天花板、柱子、地磚；店面貼在退進去的牆上。"""
    mat = f'shop_{rs % SHOPS}'
    n = max(1, round(e / 4.0))
    if not arcade:
        m = sc.m(mat, *A)
        m.add([(*A, z0), (*B, z0), (*B, z0 + gf), (*A, z0 + gf)], [(0, 0), (n, 0), (n, 1), (0, 1)])
        return
    d = 2.6
    a, b = A - out * d, B - out * d
    m = sc.m(mat, *A)
    m.add([(*a, z0), (*b, z0), (*b, z0 + gf), (*a, z0 + gf)], [(0, 0), (n, 0), (n, 1), (0, 1)])
    c = sc.m('arcade', *A)
    c.add([(*A, z0 + gf), (*B, z0 + gf), (*b, z0 + gf), (*a, z0 + gf)], [(0, 0), (e / 2, 0), (e / 2, 1), (0, 1)], (0, 0, -1))
    c.add([(*A, z0 + gf), (*B, z0 + gf), (*B, z0 + gf + .5), (*A, z0 + gf + .5)], [(0, 0), (e / 2, 0), (e / 2, .2), (0, .2)])   # 騎樓樑
    f = sc.m('floor_tile', *A)
    f.add([(*a, z0 + .45), (*b, z0 + .45), (*B, z0 + .45), (*A, z0 + .45)], [wuv('floor_tile', *c) for c in (a, b, B, A)], (0, 0, 1))
    f.add([(*A, z0 + .45), (*B, z0 + .45), (*B, z0), (*A, z0)], [(0, 0), (e, 0), (e, .2), (0, .2)])
    k = max(1, round(e / 3.8))
    for t in np.linspace(0, 1, k + 1)[:-1]:     # 最後一根跟隔壁的第一根同一個位置
        c = A + (B - A) * t - out * .3 + u * (.3 if t == 0 else 0)
        pillar(sc, c, u, out, z0, z0 + gf)


def pillar(sc, c, u, out, z0, z1):
    """騎樓柱子：只畫面向街的三面"""
    m = sc.m('pillar', *c); r = .25
    q = [c - u * r + out * r, c + u * r + out * r, c + u * r - out * r, c - u * r - out * r]
    for p, s_ in ((q[0], q[1]), (q[1], q[2]), (q[3], q[0])):
        m.add([(*p, z0), (*s_, z0), (*s_, z1), (*p, z1)], [(0, 0), (.5, 0), (.5, z1 - z0), (0, z1 - z0)])


SIGN_CELLS = {}


def sign_quad(sc, mat, P, right, up, w, h, cell, z):
    """一塊有字的板子，兩面都貼。P 是左下角（往 right 寬 w、往上 h）。"""
    u0, v0, u1, v1 = cell
    P = np.array([P[0], P[1], z]); r = np.array([*right, 0]) * w; t = np.array([0, 0, h])
    n = np.cross(r, t); n = n / np.linalg.norm(n) * .03     # 兩面分開 6 公分，只畫正面，才不會互相蓋來蓋去、字變反的
    m = sc.m(mat, P[0], P[1])
    m.add([P + n, P + r + n, P + r + t + n, P + t + n], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    m.add([P + r - n, P - n, P + t - n, P + r + t - n], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    for a, b in ((P, P + t), (P + r + t, P + r)):     # 板子的側邊
        m.add([a - n, a + n, b + n, b - n], [(u0, v0), (u0, v0), (u0, v0), (u0, v0)])


def generic_sign(sc, A, B, u, out, e, z0, H, rs):
    cells = SIGN_CELLS
    nf = cells['food']
    if rs % 2 and H > 7:     # 直立招牌，從牆面伸出來
        k = nf + (rs >> 2) % (len(cells['v']) - nf)
        h = min(H - 4.2, 3.0 + (rs >> 4) % 3)
        P = A + u * .5 + out * .15
        sign_quad(sc, 'signs', P, out, None, .75, h, cells['v'][k], z0 + 4.0)
    else:                    # 騎樓上方的橫招牌
        k = nf + (rs >> 2) % (len(cells['h']) - nf)
        w = min(e - .4, 4.2)
        P = A + u * (e - w) / 2 + out * .06
        sign_quad(sc, 'signs', P, u, None, w, 1.0, cells['h'][k], z0 + 3.95)


def prism(sc, mat, ring, z0, z1):
    ring = np.asarray(ring, float)
    m = sc.m(mat, *ring[0])
    for i in range(len(ring)):
        A, B = ring[i], ring[(i + 1) % len(ring)]; e = math.dist(A, B)
        m.add([(*A, z0), (*B, z0), (*B, z1), (*A, z1)], [(0, 0), (e / 4, 0), (e / 4, (z1 - z0) / 4), (0, (z1 - z0) / 4)])
    if cross2(ring[1] - ring[0], ring[2] - ring[0]) < 0:
        ring = ring[::-1]
    m.add([(*p, z1) for p in ring], [tuple(p / 4) for p in ring], (0, 0, 1))


def tank(sc, x, y, z, kind):
    """頂樓水塔：不鏽鋼圓桶、藍色塑膠桶，放在鐵架上。"""
    mat = ('steel', 'tank_blue', 'steel')[kind]
    r, hh = (.6, 1.4) if kind != 1 else (.55, 1.2)
    box(sc, 'steel_dark', (x, y), (1, 0), 1.3, 1.3, z, z + .5, False)
    N = 8
    ring = [(x + r * math.cos(t), y + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, N, endpoint=False)]
    m = sc.m(mat, x, y)
    for i in range(N):
        A, B = ring[i], ring[(i + 1) % N]
        m.add([(*A, z + .5), (*B, z + .5), (*B, z + .5 + hh), (*A, z + .5 + hh)], [(i / N, 0), ((i + 1) / N, 0), ((i + 1) / N, 1), (i / N, 1)])
    m.add([(*p, z + .6 + hh) for p in ring], [(p[0], p[1]) for p in ring], (0, 0, 1))


# ---------------------------------------------------------------- 地面
def build_ground(sc, g, polys, data):
    """地形三角網：市區鋪水泥色、其他是草地色（頂點顏色），公園、學校另外塗綠。"""
    from PIL import Image, ImageDraw
    nx, ny = g.nx, g.ny
    img = Image.new('L', (nx * 2, ny * 2), 0); d = ImageDraw.Draw(img)
    to = lambda p: ((p[0] - g.x0) / 5, (p[1] - g.y0) / 5)
    for p in polys:
        d.polygon([to(q) for q in p.exterior.coords], fill=255)
    dens = ndimage.gaussian_filter(np.asarray(img, float) / 255, 6)[::2, ::2]
    urban = np.clip(dens * 3.2, 0, 1)
    green = Image.new('L', (nx, ny), 0); dg = ImageDraw.Draw(green)
    for kind, c in data['areas']:
        if kind in ('park', 'garden', 'grass', 'pitch', 'meadow', 'forest', 'wood', 'farmland', 'cemetery'):
            dg.polygon([tuple((np.array(ll(c[i], c[i + 1])) - (g.x0, g.y0)) / 10) for i in range(0, len(c), 2)], fill=255)
    gr = ndimage.gaussian_filter(np.asarray(green, float) / 255, 1)
    urban = np.clip(urban - gr, 0, 1)
    xs = g.x0 + np.arange(nx) * 10; ys = g.y0 + np.arange(ny) * 10
    X, Y = np.meshgrid(xs, ys)
    pts = np.c_[X.ravel(), Y.ravel(), g.h.ravel()]
    city = np.array([.78, .77, .74]); grass = np.array([.46, .58, .34]); hill = np.array([.33, .45, .26])
    steep = np.clip((g.h - 15) / 30, 0, 1)
    col = (urban[..., None] * city + (1 - urban[..., None]) * (grass * (1 - steep[..., None]) + hill * steep[..., None])).reshape(-1, 3)
    # 法向
    gy, gx = np.gradient(g.h, 10)
    nor = np.stack([-gx, -gy, np.ones_like(gx)], -1); nor /= np.linalg.norm(nor, axis=-1)[..., None]
    T = 40   # 每 40 格（400 公尺）切一塊，跟其他東西同一個切法
    for tj in range(0, ny - 1, T):
        for ti in range(0, nx - 1, T):
            i1, j1 = min(ti + T, nx - 1), min(tj + T, ny - 1)
            ii, jj = np.meshgrid(np.arange(ti, i1 + 1), np.arange(tj, j1 + 1))
            idx = (jj * nx + ii).ravel()
            w = i1 - ti + 1
            loc = lambda a, b: (b - tj) * w + (a - ti)
            tris = []
            for j in range(tj, j1):
                for i in range(ti, i1):
                    a, b, c, dd = loc(i, j), loc(i + 1, j), loc(i, j + 1), loc(i + 1, j + 1)
                    tris += [a, b, dd, a, dd, c]
            P = pts[idx]
            sc.m('ground', P[0, 0] + 1, P[0, 1] + 1).tris(P, np.array(tris), P[:, :2] / TEX_M['ground'], nor.reshape(-1, 3)[idx], col[idx])
    # 水
    frame = Polygon([(g.x0, g.y0), (g.x0 + (nx - 1) * 10, g.y0), (g.x0 + (nx - 1) * 10, g.y0 + (ny - 1) * 10), (g.x0, g.y0 + (ny - 1) * 10)])
    for coords in water_polys(data, frame):
        tri = earcut.triangulate_float64(coords, np.array([len(coords)], dtype=np.uint32))
        if len(tri):
            z = g.z(coords[:, 0], coords[:, 1]) + .03
            sc.m('water', *coords[0]).tris(np.c_[coords, z], np.asarray(tri).reshape(-1, 3), coords / 5, np.tile([0, 0, 1], (len(coords), 1)))
    return urban


def water_polys(data, frame):
    """水域裁到範圍內（Overture 的大片水域會延伸到幾十公里外）"""
    for kind, c in data['areas']:
        if kind != 'water':
            continue
        p = make_valid(Polygon([ll(c[i], c[i + 1]) for i in range(0, len(c), 2)])).intersection(frame)
        for q in getattr(p, 'geoms', [p]):
            if q.geom_type == 'Polygon' and q.area > 1:
                yield np.array(q.exterior.coords)[:-1]


# ---------------------------------------------------------------- 路網、店家、導覽
def nav_graph(edges, nodes, polys):
    """騎得到的路：節點、邊（含路名、路寬、長度、簡化過的線）。"""
    use = [n for n, e in enumerate(edges) if e['k'] in RIDE and e['level'] < 1]
    out_nodes = {}
    ed = []
    for n in use:
        e = edges[n]; pts = shifted(e)
        if len(pts) > 2:
            pts = np.asarray(LineString(pts).simplify(.4).coords)
        for v in (e['a'], e['b']):
            out_nodes.setdefault(v, len(out_nodes))
        ed.append({'a': out_nodes[e['a']], 'b': out_nodes[e['b']], 'k': e['k'], 'n': e['n'], 'w': round(e['w'], 1), 'p': [round(c, 1) for q in pts for c in q], 'len': round(float(lengths(pts)[-1]), 1)})
    # 穿過房子的路（地圖上常把騎樓、穿堂畫成步道）：還是畫，但導航不走
    shrunk = [p.buffer(-.4) for p in polys]
    tree = STRtree(shrunk)
    for e in ed:
        line = LineString(np.array(e['p']).reshape(-1, 2))
        if any(shrunk[j].intersects(line) for j in tree.query(line)):
            e['shut'] = 1
    nd = [None] * len(out_nodes)
    for v, i in out_nodes.items():
        nd[i] = [round(nodes[v][0], 1), round(nodes[v][1], 1)]
    return nd, ed


def dijkstra(nd, ed, src):
    import heapq
    adj = defaultdict(list)
    slow = {'footway': 1.6, 'path': 2, 'pedestrian': 1.2, 'service': 1.3, 'primary': 1.05, 'track': 1.5}
    for i, e in enumerate(ed):
        if e.get('shut'):
            continue
        c = e['len'] * slow.get(e['k'], 1) * (3 if e['w'] < 2.6 else 1)
        adj[e['a']].append((e['b'], c, i)); adj[e['b']].append((e['a'], c, i))
    dist = {src: 0}; prev = {}
    q = [(0, src)]
    while q:
        d, v = heapq.heappop(q)
        if d > dist.get(v, 1e18):
            continue
        for w, c, i in adj[v]:
            if d + c < dist.get(w, 1e18):
                dist[w] = d + c; prev[w] = (v, i); heapq.heappush(q, (d + c, w))
    return dist, prev


def place_shops(shops, nd, ed, fronts, polys, sc, g, landmarks):
    """每家店找最近的臨路牆，掛直立招牌和橫招牌；門口畫黃色圓圈；接到路網最近的節點。"""
    from shapely.geometry import LineString as LS
    lines = [LS(np.array(e['p']).reshape(-1, 2)) for e in ed]
    open_ = [i for i, e in enumerate(ed) if not e.get('shut')]
    etree = STRtree([lines[i] for i in open_])
    ftree = STRtree([LS([f['a'], f['b']]) for f in fronts])
    out = []
    cells = SIGN_CELLS
    for k, s in enumerate(shops):
        x, y = ll(s['lon'], s['lat'])
        p = Point(x, y)
        # 店門：地址那條路上、40 公尺內最近的臨路牆；找不到就用最近的臨路牆
        import re
        road = re.match(r'彰化市(.+?[路街](?:[一二三四]段)?)', s['address']).group(1).replace('一段', '一段')
        cand = [j for j in ftree.query(p.buffer(40)) if fronts[j]['street'] and (fronts[j]['street'] in road or road in fronts[j]['street'])]
        j = min(cand, key=lambda j: LS([fronts[j]['a'], fronts[j]['b']]).distance(p)) if cand else ftree.nearest(p)
        f = fronts[j]
        A, B = np.array(f['a']), np.array(f['b']); out_ = np.array(f['out'])
        seg = LS([A, B])
        if seg.distance(p) < 42:
            t = seg.project(p); u = (B - A) / np.linalg.norm(B - A)
            t = float(np.clip(t, .4, seg.length - .4))
            door = A + u * t
            z0 = f['z0']
            # 直立招牌：伸出騎樓外面一點，從 4 公尺高起
            hgt = 4.4 if f['h'] > 9 else max(2.2, f['h'] - 4.0)
            sign_quad(sc, 'signs_food', door + out_ * .2 - u * .5, out_, None, .95, hgt, cells['v'][k], z0 + 4.0)
            w = min(seg.length - .2, 5.5)
            P = A + u * float(np.clip(t - w / 2, 0, seg.length - w)) + out_ * .08
            sign_quad(sc, 'signs_food', P, u, None, w, 1.25, cells['h'][k], z0 + 3.7)
            spot = door + out_ * 3.2
            moved = float(np.linalg.norm(door - (x, y)))
        else:
            spot = np.array([x, y]); moved = 0; door = spot
        ring = [(spot[0] + 1.3 * math.cos(a), spot[1] + 1.3 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)]
        z = g.z([q[0] for q in ring], [q[1] for q in ring]) + .11
        sc.m('stamp', *spot).add([(*q, h) for q, h in zip(ring, z)], [(.5 + .5 * math.cos(a), .5 + .5 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)], (0, 0, 1))
        # 接到路網
        ej = open_[etree.nearest(Point(spot))]
        e = ed[ej]; pa, pb = nd[e['a']], nd[e['b']]
        node = e['a'] if math.dist(pa, spot) < math.dist(pb, spot) else e['b']
        out.append({**{kk: s[kk] for kk in ('id', 'name', 'kind', 'dish', 'address', 'sources', 'coord')}, 'x': round(float(spot[0]), 1), 'y': round(float(spot[1]), 1),
                    'door': [round(float(door[0]), 1), round(float(door[1]), 1)], 'z': round(float(g.z(*spot)), 2), 'node': node, 'street': e['n'], 'moved': round(moved, 1)})
    marks = []
    car = [i for i, e in enumerate(ed) if e['k'] in CAR and not e.get('shut')]
    ctree = STRtree([lines[i] for i in car])
    for m in landmarks:
        x, y = ll(m['lon'], m['lat'])
        ej = car[ctree.nearest(Point(x, y))]; e = ed[ej]
        q = lines[ej].interpolate(lines[ej].project(Point(x, y)))     # 地標本身常在房子裡，終點放在最近的路上
        node = min((e['a'], e['b']), key=lambda v: math.dist(nd[v], (q.x, q.y)))
        marks.append({'name': m['name'], 'en': m['en'], 'x': round(q.x, 1), 'y': round(q.y, 1), 'at': [round(x, 1), round(y, 1)], 'node': node})
    return out, marks


def path_between(nd, ed, a, b, tree=None):
    """a 到 b 沿路的折線"""
    dist, prev = tree or dijkstra(nd, ed, a)
    if b not in dist:
        return []
    steps = []; v = b
    while v != a:
        u, i = prev[v]; steps.append((u, v, i)); v = u
    out = []
    for u, v, i in reversed(steps):
        p = ed[i]['p']; seg = [(p[k], p[k + 1]) for k in range(0, len(p), 2)]
        if ed[i]['a'] != u:
            seg = seg[::-1]
        out += seg if not out else seg[1:]
    return out


def tour(nd, ed, shops, start, end):
    """導覽路線：從車站出發逛完所有店再回老家，最近鄰居加 2-opt。"""
    stops = [start] + [s['node'] for s in shops] + [end]
    D = {}
    P = {}
    for v in set(stops):
        D[v], P[v] = dijkstra(nd, ed, v)
    n = len(stops)
    cost = lambda a, b: D[stops[a]].get(stops[b], 1e9)
    order = [0]; left = set(range(1, n - 1))
    while left:
        j = min(left, key=lambda j: cost(order[-1], j)); order.append(j); left.remove(j)
    order.append(n - 1)
    better = True
    while better:
        better = False
        for i in range(1, n - 2):
            for j in range(i + 1, n - 1):
                a, b, c, d = order[i - 1], order[i], order[j], order[j + 1]
                if cost(a, c) + cost(b, d) < cost(a, b) + cost(c, d) - .5:
                    order[i:j + 1] = order[i:j + 1][::-1]; better = True
    total = sum(cost(order[i], order[i + 1]) for i in range(n - 1))
    legs = [path_between(nd, ed, stops[order[i]], stops[order[i + 1]], (D[stops[order[i]]], P[stops[order[i]]])) for i in range(n - 1)]
    return [o - 1 for o in order[1:-1]], total, [[round(c, 1) for q in leg for c in q] for leg in legs]


def trees(g, urban, polys_tree, polys, data, edges):
    """樹：公園、學校、山坡上沒房子的地方；中山路、中華路這類大路的路邊也種一排。"""
    rnd = np.random.default_rng(5)
    out = []
    pts = rnd.uniform([g.x0, g.y0], [g.x0 + (g.nx - 1) * 10, g.y0 + (g.ny - 1) * 10], (90000, 2))
    i = ((pts[:, 0] - g.x0) / 10).astype(int); j = ((pts[:, 1] - g.y0) / 10).astype(int)
    u = urban[j, i]; h = g.h[j, i]
    want = (u < .25) & (rnd.random(len(pts)) < np.clip((h - 4) / 25, .04, .9))
    road_lines = STRtree([LineString(shifted(e)) for e in edges if e['k'] in RIDE or e['k'] == 'rail'])
    for x, y in pts[want]:
        q = Point(x, y)
        if polys_tree.query(q.buffer(2.5)).size or road_lines.query(q.buffer(4)).size:
            continue
        out.append([round(x, 1), round(y, 1), round(float(g.z(x, y)), 2), int(rnd.integers(0, 3))])
    for e in edges:
        if e['k'] not in ('primary', 'secondary') or e['level'] >= 1 or e.get('corridor', 0) < e['w'] + 5:
            continue
        pts_ = shifted(e); L = lengths(pts_); nor = normals(pts_)
        for d in np.arange(6, L[-1] - 6, 11):
            k = np.searchsorted(L, d) - 1
            for s in (-1, 1):
                c = pts_[k] + (pts_[k + 1] - pts_[k]) * (d - L[k]) / max(L[k + 1] - L[k], 1e-6) + s * nor[k] / np.linalg.norm(nor[k]) * (e['w'] / 2 + 1.0)
                q = Point(c)
                if polys_tree.query(q.buffer(1.2)).size:
                    continue
                out.append([round(c[0], 1), round(c[1], 1), round(float(g.z(*c)), 2), 3])
    return out


def props(g, fronts, edges, polys_tree):
    """路邊停的機車（一排排垂直於騎樓）、電線桿。網頁用 InstancedMesh 擺。[種類, x, y, z, 朝向(度)]"""
    out = []
    rnd = np.random.default_rng(11)
    for f in fronts:
        if f['rk'] not in CAR or f['rw'] < 5.5 or f['gap'] < -.5 or rnd.random() > .55:
            continue
        A, B, o = np.array(f['a']), np.array(f['b']), np.array(f['out'])
        e = np.linalg.norm(B - A); u = (B - A) / e
        head = math.degrees(math.atan2(-o[1], -o[0]))   # 車頭朝店
        t = rnd.uniform(0, .6)
        while t < e - .4:
            if rnd.random() < .82:
                c = A + u * t + o * (1.15 + rnd.uniform(-.1, .1))
                out.append([int(rnd.integers(0, 6)), round(c[0], 2), round(c[1], 2), round(float(g.z(*c)), 2), round(head + rnd.uniform(-8, 8), 1)])
            t += .78
    for e in edges:
        if e['k'] not in ('residential', 'unclassified', 'tertiary', 'living_street') or e['level'] >= 1:
            continue
        pts = shifted(e); L = lengths(pts); nor = normals(pts)
        side = 1 if seed(e['a'], e['b']) % 2 else -1
        prev = None
        for d in np.arange(12, L[-1] - 6, 34):
            k = int(np.searchsorted(L, d)) - 1
            nl = nor[k] / np.linalg.norm(nor[k]); dirv = pts[k + 1] - pts[k]
            c = pts[k] + dirv * (d - L[k]) / max(L[k + 1] - L[k], 1e-6) + side * nl * (e['w'] / 2 + .35)
            if polys_tree.query(Point(c).buffer(.4)).size:
                prev = None
                continue
            out.append([10, round(c[0], 2), round(c[1], 2), round(float(g.z(*c)), 2), round(math.degrees(math.atan2(dirv[1], dirv[0])), 1)])
            if prev is not None and math.dist(prev, c) < 45:
                WIRES.append([round(prev[0], 2), round(prev[1], 2), round(float(g.z(*prev)), 2), round(c[0], 2), round(c[1], 2), round(float(g.z(*c)), 2)])
            prev = c
    return out


WIRES = []


def blocked_grid(g, polys, data, edges):
    from PIL import Image, ImageDraw
    W = int((g.nx - 1) * 10); Hh = int((g.ny - 1) * 10)
    img = Image.new('1', (W, Hh), 0); d = ImageDraw.Draw(img)
    frame = Polygon([(g.x0, g.y0), (g.x0 + W, g.y0), (g.x0 + W, g.y0 + Hh), (g.x0, g.y0 + Hh)])
    for coords in water_polys(data, frame):
        d.polygon([(x - g.x0, y - g.y0) for x, y in coords], fill=1)
    for e in edges:      # 過水溝、過河的路（橋、涵洞）要騎得過去
        if e['k'] in RIDE and e['level'] < 1:
            q = LineString(shifted(e)).buffer(e['w'] / 2, cap_style='flat')
            for r in getattr(q, 'geoms', [q]):
                if r.geom_type == 'Polygon':
                    d.polygon([(x - g.x0, y - g.y0) for x, y in r.exterior.coords], fill=0)
    for p in polys:      # 房子最後畫，蓋過路
        q = p.buffer(-.25)
        if q.is_empty or q.geom_type != 'Polygon':
            continue
        d.polygon([(x - g.x0, y - g.y0) for x, y in q.exterior.coords], fill=1)
    return W, Hh, np.packbits(np.asarray(img, np.uint8), axis=1)


MATS = {
    'ground': dict(tex='ground', rough=.95, kind='ground'), 'asphalt': dict(tex='asphalt', rough=.92), 'concrete': dict(tex='concrete', rough=.9), 'pavers': dict(tex='pavers', rough=.9),
    'ballast': dict(tex='ballast'), 'steel': dict(color=(.75, .76, .78), metal=.8, rough=.35), 'steel_dark': dict(color=(.3, .3, .32), metal=.6, rough=.5),
    'white': dict(color=(.92, .92, .9), rough=.7), 'yellow': dict(color=(.95, .72, .12), rough=.7), 'red': dict(color=(.75, .12, .1), rough=.7),
    'roof': dict(tex='roof'), 'roof_green': dict(tex='roof_green'), 'roof_red': dict(tex='roof_red'), 'roof_dark': dict(tex='roof_dark'), 'roof_metal_blue': dict(tex='roof_metal_blue', metal=.3, rough=.6), 'roof_metal_white': dict(tex='roof_metal_white', metal=.3, rough=.6),
    'roof_tile_red': dict(tex='roof_tile_red', rough=.8), 'temple': dict(color=(.78, .3, .22), rough=.8),
    'arcade': dict(tex='concrete', color=(.66, .64, .6), rough=.9), 'pillar': dict(tex='tile', color=(.86, .82, .76), rough=.85), 'floor_tile': dict(tex='pavers', color=(.85, .75, .7), rough=.8),
    'tank_blue': dict(color=(.15, .35, .7), rough=.5), 'apron': dict(tex='tile', rough=.8), 'gutter': dict(tex='gutter', rough=.9),
    'awning_0': dict(tex='awning_0', rough=.5, metal=.2, double=True), 'awning_1': dict(tex='awning_1', rough=.5, metal=.2, double=True),
    'awning_2': dict(tex='awning_2', rough=.5, metal=.2, double=True), 'awning_3': dict(tex='awning_3', rough=.6, metal=.3, double=True), 'water': dict(color=(.25, .38, .42), rough=.15),
    'signs': dict(tex='signs', rough=.6, kind='sign'), 'signs_food': dict(tex='signs', rough=.5, emit=(.35, .35, .35), kind='sign'),
    'stamp': dict(tex='stamp', rough=.6, emit=(.25, .2, 0)),
    **{f'facade_{i}': dict(tex=f'facade_{i}', rough=.85) for i in range(WALLS)}, **{f'side_{i}': dict(tex=f'side_{i}', rough=.9) for i in range(WALLS)},
    **{f'shop_{i}': dict(tex=f'shop_{i}', rough=.8) for i in range(SHOPS)},
}


def main():
    data = json.load(open(os.path.join(HERE, 'data', 'changhua.json')))
    meta = json.load(open(os.path.join(HERE, 'shops.json')))
    tex, _ = textures.make_all(meta['shops'])
    SIGN_CELLS.update(tex['signs'][1])
    tex['signs'] = (tex['signs'][0], 1, 1)
    g = Ground(data['dem'], data['bbox'])
    log('地形', g.nx, g.ny, round(float(g.h.min()), 1), round(float(g.h.max()), 1))
    sc = Scene(); sc.mats = MATS
    edges, nodes = load_roads(data)
    log('路段', len(edges), '節點', len(nodes))
    # 先量路寬要用房子輪廓
    bp = []
    for b in data['buildings']:
        c = b[4]
        if len(c) >= 6:
            try:
                p = Polygon([ll(c[i], c[i + 1]) for i in range(0, len(c), 2)])
                if p.is_valid and p.area > 4:
                    bp.append(p)
            except Exception:
                pass
    measure(edges, STRtree(bp), bp)
    build_roads(sc, edges, nodes, g)
    polys, heights, fronts = build_houses(sc, data, g, edges)
    urban = build_ground(sc, g, polys, data)
    nd, ed = nav_graph(edges, nodes, polys)
    shops, marks = place_shops(meta['shops'], nd, ed, fronts, polys, sc, g, meta['landmarks'])
    station = next(m for m in marks if m['name'] == '臺鐵彰化車站'); home = next(m for m in marks if m['name'] == '老家')
    order, total, legs = tour(nd, ed, shops, station['node'], home['node'])
    log('導覽', [shops[i]['name'] for i in order], round(total), '公尺')
    tr = trees(g, urban, STRtree(polys), polys, data, edges)
    pr = props(g, fronts, edges, STRtree(polys))
    log('樹', len(tr), '機車、電線桿', len(pr))
    os.makedirs(OUT, exist_ok=True)
    import shutil
    for f in os.listdir(OUT):
        if f.endswith('.glb'):
            os.remove(os.path.join(OUT, f))
    shutil.rmtree(os.path.join(OUT, 'tex'), ignore_errors=True)
    chunks = sc.write_split(OUT, tex)
    log('場景分成', len(chunks), '個檔，最大', max(c['mb'] for c in chunks), 'MB')
    W, H, bits = blocked_grid(g, polys, data, edges)
    with open(os.path.join(OUT, 'blocked.bin'), 'wb') as f:
        f.write(gzip.compress(bits.tobytes(), 9))
    world = {'version': time.strftime('%Y%m%d%H%M'), 'source': data['source'], 'origin': [LAT0, LON0],
             'ground': {'x0': g.x0, 'y0': g.y0, 'nx': g.nx, 'ny': g.ny, 'step': 10, 'dm': np.round(g.h * 10).astype(int).ravel().tolist()},
             'blocked': {'x0': g.x0, 'y0': g.y0, 'w': W, 'h': H, 'row': int(bits.shape[1])},
             'nodes': nd, 'edges': ed, 'shops': shops, 'landmarks': marks, 'tour': order, 'tour_m': round(total), 'legs': legs, 'trees': tr, 'props': pr, 'wires': WIRES, 'chunks': chunks}
    with open(os.path.join(OUT, 'world.json'), 'w') as f:
        json.dump(world, f, ensure_ascii=False, separators=(',', ':'))
    for n in ('world.json', 'blocked.bin'):
        log(n, round(os.path.getsize(os.path.join(OUT, n)) / 1e6, 1), 'MB')


if __name__ == '__main__':
    main()
