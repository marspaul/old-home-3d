"""遠景：以老家為中心 9 公里見方的地形、河流、建築、道路、樹，film/ 裡雕好的八卦山大佛園區，和國聲廣播電台的天線。

先輸出未壓縮的 blender/far_raw.glb，再到 web 跑 npm run far 壓成 web/public/model/far.glb。

用法：Blender -b --factory-startup --python-exit-code 1 --python blender/region.py
資料由 data/fetch_region.py 先抓好（data/terrain.npz、data/region.json）。

座標跟 street.py 一樣：老家牆角是原點、Z 朝上，平面再轉 20 度。高度跟 film/geo.py 一樣以老家路口海拔 20.5 公尺為 0。
中間 street.RECT 那塊挖空，留給原本細做的街角模型。
"""
import bisect
import glob
import json
import math
import os
import random
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, 'film')]
# 用 pip 裝的 bpy 模組時，openvdb 在 bpy 自己帶的 site-packages 裡
sys.path += glob.glob(os.path.join(bpy.utils.resource_path('LOCAL'), 'python', 'lib', 'python3*', 'site-packages'))

import buddha as statue  # noqa: E402
import landmarks  # noqa: E402
import look  # noqa: E402
import materials  # noqa: E402
import sculpt  # noqa: E402
from city import FLOOR, frame, gable, pick, split_row, tidy  # noqa: E402
from geo import GROUND0, WOODS, inside  # noqa: E402
import kit  # noqa: E402
from kit import Kit  # noqa: E402
from street import BACK_HALF, C, MAIN_HALF, O, RECT, S, SIDE_HALF, back, clip, main, offset_line, resample, side, w2l  # noqa: E402

# 牌樓匾額要中文字型；不在 macOS 上就用系統有的（例如文泉驛），字只在牌樓上，遠看差不多
for _key, _pat in kit.FONT_PATHS.items():
    if not glob.glob(_pat):
        kit.FONT_PATHS[_key] = next(iter(glob.glob('/usr/share/fonts/**/wqy-zenhei.ttc', recursive=True) + glob.glob('/usr/share/fonts/**/*CJK*', recursive=True)), _pat)

LAT0, LON0 = 24.0838126, 120.5486522          # street.py 的街景原點
KX, KY = 111320 * math.cos(math.radians(LAT0)), 110750
HALF = 4500                                   # 地形是 ±4.5 公里的正方形，北邊含大肚溪
# 國聲廣播電台：Overture 地點資料（24.079296, 120.548041），溫泉路 35 號。紅白相間的中波天線，高度是估的
RADIO = (24.079296, 120.548041)
MAST_H = 64.0
DETAIL = 700                                  # 這個距離內的房子才切成一間間、加店面、水塔、頂樓加蓋（再遠看不出來，檔案卻大很多）

# 名稱: (顏色 sRGB, 粗糙度, 金屬度, 貼圖每次重複的公尺數)；貼圖在 make_materials 裡畫
TABLE = {
    'far_ground': ('#ffffff', .95, 0, 1),     # 顏色在頂點色
    'far_base': ('#4a3b30', .95, 0, 1),
    'far_wall_1': ('#d9d4c8', .9, 0, 12.8),
    'far_wall_2': ('#cfc5ae', .9, 0, 12.8),
    'far_wall_3': ('#b8b3a8', .9, 0, 12.8),
    'far_wall_4': ('#e4e0d6', .9, 0, 12.8),
    'far_wall_5': ('#bfa98a', .9, 0, 12.8),
    'far_wall_6': ('#a9aaa6', .9, 0, 12.8),
    'far_wall_7': ('#c9b8b0', .9, 0, 12.8),
    'far_shop': ('#d6d0c4', .8, 0, 9.6),
    'far_roof': ('#9a958a', .95, 0, 1),
    'far_roof_dark': ('#7d796f', .95, 0, 1),
    'far_roofbox': ('#b7b1a5', .95, 0, 1),
    'far_sheet_blue': ('#5b7d9c', .55, .2, 1),
    'far_sheet_green': ('#6a8f78', .55, .2, 1),
    'far_sheet_red': ('#93594a', .6, .2, 1),
    'far_sheet_white': ('#cfd1cc', .55, .2, 1),
    'far_tank': ('#c9ccce', .35, .7, 1),
    'far_road': ('#6b6b6d', .95, 0, 1),
    'far_road_major': ('#5f5f62', .95, 0, 1),
    'far_rail': ('#5a4e44', .95, 0, 1),
    'far_canopy': ('#4f6e36', .9, 0, 1),
    'far_canopy_dark': ('#3d5a2e', .9, 0, 1),
    'far_canopy_light': ('#6f8a44', .9, 0, 1),
    'far_trunk': ('#5b4a38', .95, 0, 1),
    'far_mast_red': ('#c0392b', .6, .2, 1),
    'far_mast_white': ('#e9e7e1', .6, .2, 1),
}
WALLS = ['far_wall_1', 'far_wall_1', 'far_wall_2', 'far_wall_3', 'far_wall_4', 'far_wall_4', 'far_wall_5', 'far_wall_6', 'far_wall_7']
SHEETS = ['far_sheet_blue', 'far_sheet_blue', 'far_sheet_green', 'far_sheet_red', 'far_sheet_white']
# 鐵皮廠房的牆：波浪板，顏色跟 film/city.py 的 SHEETS 差不多
SHEET_WALLS = ['metal_grey', 'metal_grey', 'metal_cream', 'sheet_green', 'sheet_blue', 'sheet_white']
ROAD_W = {'motorway': 24, 'trunk': 18, 'primary': 16, 'secondary': 12, 'tertiary': 9, 'residential': 6, 'unclassified': 5,
          'living_street': 4, 'unknown': 4, 'rail': 5}


def ll2l(lat, lon):
    return w2l(((lon - LON0) * KX, (lat - LAT0) * KY))


def l2ll(x, y):
    """老家座標 → 經緯度，可以吃 numpy 陣列。"""
    wx, wy = x * C - y * S + O[0], x * S + y * C + O[1]
    return LAT0 + wy / KY, LON0 + wx / KX


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def srgb(hexcode):
    c = [int(hexcode[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return np.array([x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c])


def area(poly):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])) / 2


def gauss(a, sigma):
    n = max(1, int(3 * sigma))
    g = np.exp(-.5 * (np.arange(-n, n + 1) / sigma) ** 2)
    g /= g.sum()
    for ax in (0, 1):
        pad = np.pad(a, [(n, n) if i == ax else (0, 0) for i in (0, 1)], 'edge')
        a = np.apply_along_axis(lambda r: np.convolve(r, g, 'valid'), ax, pad)
    return a


class Terrain:
    """Copernicus GLO-30 的經緯度格網（1 弧秒）。"""

    def __init__(self, path):
        d = np.load(path)
        raw = d['elev_dm'].astype(np.float64) / 10
        self.lat0, self.lon0, self.step = float(d['lat0']), float(d['lon0']), float(d['step'])
        # 跟 film/geo.py 一樣：平地的高程混到房子高度，抹平得比山坡重
        px = self.step * 110750
        wide, fine = gauss(raw, 60 / px), gauss(raw, 16 / px)
        self.h = wide + (fine - wide) * smooth(25, 38, wide)
        self.urban = d['urban'].astype(np.float64) / 255

    def sample(self, grid, lat, lon):
        lat, lon = np.asarray(lat, float), np.asarray(lon, float)
        r, c = (self.lat0 - lat) / self.step, (lon - self.lon0) / self.step
        i = np.clip(np.floor(r).astype(int), 0, grid.shape[0] - 2)
        j = np.clip(np.floor(c).astype(int), 0, grid.shape[1] - 2)
        fy, fx = np.clip(r - i, 0, 1), np.clip(c - j, 0, 1)
        return (grid[i, j] * (1 - fx) * (1 - fy) + grid[i, j + 1] * fx * (1 - fy)
                + grid[i + 1, j] * (1 - fx) * fy + grid[i + 1, j + 1] * fx * fy)


def axis(edges, dense):
    """格線位置：中間每 10 公尺一條，往外越來越疏，最外面 80 公尺；大佛園區附近 6 公尺一條；街角模型的邊一定在格線上。"""
    def side(sign):
        out, t = [], 0.0
        while t < HALF:
            step = 10 if t < 650 else min(80, 10 + (t - 650) * .06)
            t = min(HALF, t + step)
            out.append(sign * t)
        return out
    xs = side(-1) + [0.0] + side(1)
    xs = [x for x in xs if not dense[0] <= x <= dense[1]] + list(np.arange(dense[0], dense[1] + .1, 6.0))
    xs = sorted(x for x in xs if all(abs(x - e) > 3 for e in edges)) + list(edges)
    return sorted(xs)


class Ground:
    """地形網格。三角形切法固定，height() 算出來的高度跟畫出來的面完全一樣，建築和道路才貼得住。"""

    def __init__(self, terrain, areas):
        x0, x1, y0, y1 = RECT
        bx, by = landmarks.BUDDHA
        # 園區沿著大佛正面往西南西排開，加上大牌樓
        self.xs = np.array(axis((x0, x1), (bx - 400, bx + 60)))
        self.ys = np.array(axis((y0, y1), (by - 180, by + 90)))
        X, Y = self.X, self.Y = np.meshgrid(self.xs, self.ys)
        lat, lon = l2ll(X, Y)
        raw = terrain.sample(terrain.h, lat, lon)
        self.elev = raw
        self.urban = terrain.sample(terrain.urban, lat, lon)
        z = raw - GROUND0
        # 靠近街角模型的地面慢慢壓回 0，接上模型的地台
        near = smooth(0, 90, np.hypot(np.maximum(np.maximum(x0 - X, X - x1), 0), np.maximum(np.maximum(y0 - Y, Y - y1), 0)))
        z = -.06 + (z + .06) * near
        # 大佛園區和大牌樓前的平台，照 film/landmarks.py 修
        landmarks.GX, landmarks.GY = X, Y
        self.h = z
        landmarks.level(self)
        self.woods = np.zeros(X.shape, bool)
        for w in WOODS:
            self.woods |= inside(w, X, Y)
        self.paint(areas)
        self.z = self.h

    def cells(self, poly):
        """多邊形外框裡的格點範圍，和其中落在多邊形內的格點。"""
        px, py = [p[0] for p in poly], [p[1] for p in poly]
        i0, i1 = np.searchsorted(self.xs, (min(px), max(px)))
        j0, j1 = np.searchsorted(self.ys, (min(py), max(py)))
        if i1 <= i0 or j1 <= j0:
            return None, None
        sl = np.s_[j0:j1, i0:i1]
        return sl, inside(poly, self.X[sl], self.Y[sl])

    def paint(self, areas):
        """地面顏色：田、草坡、樹林、河床、市區，資料來自 Overture 的地表和土地使用；河和池塘把地面壓低，上面另外鋪水面。"""
        rnd = random.Random(4)
        crops = [srgb(c) for c in ('#7f9a4e', '#8fa457', '#76904a', '#9a9c62', '#86985a')]
        flat = {'crop': srgb('#83994f'), 'grass': srgb('#6f8c45'), 'shrub': srgb('#6d8048'), 'forest': srgb('#41602f'), 'barren': srgb('#aaa596'),
                'urban': srgb('#a39d92'), 'use_orchard': srgb('#6f8a4a'), 'use_grass': srgb('#7d9450'), 'use_park': srgb('#6f8f4c'),
                'use_cemetery': srgb('#9c9a86'), 'use_pitch': srgb('#7f9a55'), 'use_forest': srgb('#41602f')}
        X = self.X
        self.cover = np.zeros(X.shape + (3,))
        self.cover[:] = srgb('#7f9150')
        self.forest = self.woods.copy()
        self.water = []
        order = ['urban', 'crop', 'grass', 'shrub', 'barren', 'forest', 'use_crop', 'use_orchard', 'use_grass', 'use_park', 'use_pitch', 'use_cemetery', 'use_forest']
        polys, holes = {}, {}
        to_l = lambda f: [ll2l(f[i + 1], f[i]) for i in range(0, len(f), 2)]
        for kind, flat_ll, inner in areas:
            poly = to_l(flat_ll)
            if len(poly) >= 3:
                polys.setdefault(kind, []).append(poly)
                holes.setdefault(kind, []).append([to_l(h) for h in inner if len(h) >= 6])
        self.urban_mask = np.zeros(X.shape, bool)
        self.green = np.zeros(X.shape, bool)   # 地圖上標了田、果園、公園、墓地的地方，不塗成市區色
        for kind in order:
            for poly, inner in zip(polys.get(kind, []), holes.get(kind, [])):
                sl, m = self.cells(poly)
                if sl is None or not m.any():
                    continue
                for h in inner:
                    m &= ~inside(h, self.X[sl], self.Y[sl])
                col = rnd.choice(crops) if kind in ('crop', 'use_crop') else flat[kind]
                self.cover[sl][m] = col * rnd.uniform(.95, 1.05)
                if kind in ('forest', 'use_forest'):
                    self.forest[sl] |= m
                if kind == 'urban':
                    self.urban_mask[sl] |= m
                if kind.startswith('use_'):
                    self.green[sl] |= m
        self.forest |= self.woods
        # 河、池塘：水面高度取範圍內偏低的地面，裡面的地面再壓低一點
        for poly in polys.get('water', []):
            poly = clip(poly, (-HALF + 1, HALF - 1, -HALF + 1, HALF - 1))
            if any(RECT[0] - 10 < p[0] < RECT[1] + 10 and RECT[2] - 10 < p[1] < RECT[3] + 10 for p in poly):
                continue
            if len(poly) < 3 or abs(area(poly)) < 150:
                continue
            sl, m = self.cells(poly)
            if sl is None or not m.any():
                continue
            sub = self.h[sl]
            level = float(np.percentile(sub[m], 20))
            sub[m] = np.minimum(sub[m], level - 1.2)
            self.h[sl] = sub
            self.water.append((poly, level))
        self.wet = np.zeros(X.shape, bool)
        for poly, _ in self.water:
            sl, m = self.cells(poly)
            self.wet[sl] |= m

    def inside_rect(self, cx, cy):
        x0, x1, y0, y1 = RECT
        return x0 < cx < x1 and y0 < cy < y1

    def height(self, x, y):
        i = min(max(bisect.bisect_right(self.xs, x) - 1, 0), len(self.xs) - 2)
        j = min(max(bisect.bisect_right(self.ys, y) - 1, 0), len(self.ys) - 2)
        u = (x - self.xs[i]) / (self.xs[i + 1] - self.xs[i])
        v = (y - self.ys[j]) / (self.ys[j + 1] - self.ys[j])
        u, v = min(max(u, 0), 1), min(max(v, 0), 1)
        z = self.z
        z00, z10, z11, z01 = z[j, i], z[j, i + 1], z[j + 1, i + 1], z[j + 1, i]
        if u >= v:
            return z00 + u * (z10 - z00) + v * (z11 - z10)
        return z00 + v * (z01 - z00) + u * (z11 - z01)

    def z_at(self, x, y):
        """給 film/landmarks.py 用：可以吃單一點或陣列。"""
        if np.ndim(x) == 0:
            return self.height(float(x), float(y))
        return np.array([self.height(a, b) for a, b in zip(np.ravel(x), np.ravel(y))]).reshape(np.shape(x))

    def build(self, k):
        nx, ny = len(self.xs), len(self.ys)
        X, Y = self.X, self.Y
        verts = np.stack([X, Y, self.z], -1).reshape(-1, 3)
        idx = lambda i, j: j * nx + i
        faces = []
        for j in range(ny - 1):
            cy = (self.ys[j] + self.ys[j + 1]) / 2
            for i in range(nx - 1):
                if self.inside_rect((self.xs[i] + self.xs[i + 1]) / 2, cy):
                    continue
                a, b, c, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
                faces += [(a, b, c), (a, c, d)]
        # 顏色：地表分類為底，再依房子密度混市區色、山林加深，靠近街角接到人行道色；再加一點斑駁
        rnd = np.random.default_rng(3)
        town, forest, walk, wet = srgb('#a39d92'), srgb('#41602f'), srgb('#b3ada2'), srgb('#4b5e58')
        col = self.cover.copy()
        # 市區色只看房子有多密（每公頃 5 到 9 棟以上），Overture 的市區範圍太粗，連田一起包進去，不拿來上色
        dense = smooth(.6, 1.0, self.urban) * (1 - self.forest) * (1 - .85 * self.green)
        col = col + (town - col) * dense[..., None]
        col = col + (forest - col) * (self.forest * .85)[..., None]
        col = np.where(self.wet[..., None], wet, col)
        col *= (1 + .05 * rnd.standard_normal(X.shape))[..., None]
        x0, x1, y0, y1 = RECT
        dist = np.hypot(np.maximum(np.maximum(x0 - X, X - x1), 0), np.maximum(np.maximum(y0 - Y, Y - y1), 0))
        col = walk + (col - walk) * smooth(0, 120, dist)[..., None]
        col = np.clip(col, 0, 1).reshape(-1, 3)
        me = bpy.data.meshes.new('far__far_ground__smooth')
        me.from_pydata(verts.tolist(), [], faces)
        attr = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        attr.data.foreach_set('color', np.hstack([col, np.ones((len(col), 1))]).ravel().tolist())
        me.polygons.foreach_set('use_smooth', [True] * len(faces))
        me.update()
        self.mesh = me
        # 地台側面，跟街角模型一樣的深色土
        bottom = float(self.z.min()) - 8
        rim = ([(x, self.ys[0]) for x in self.xs] + [(self.xs[-1], y) for y in self.ys[1:]]
               + [(x, self.ys[-1]) for x in self.xs[::-1][1:]] + [(self.xs[0], y) for y in self.ys[::-1][1:]])
        for a, b in zip(rim, rim[1:]):
            n = (b[1] - a[1], a[0] - b[0], 0)
            k.face([(a[0], a[1], bottom), (b[0], b[1], bottom), (b[0], b[1], self.height(*b)), (a[0], a[1], self.height(*a))], 'far_base', n)


class Land:
    """film/landmarks.py 要的 land：高度、殿堂輪廓、參拜步道。"""

    def __init__(self, g, temples):
        self.g = g
        self.ways = [{'id': osm, 'poly': poly} for osm, poly in temples]
        self.h = g.z

    def z(self, x, y):
        return self.g.z_at(x, y)

    def rings(self, e):
        return [e['poly']]


def walls(k, poly, z0, z1, mat):
    for a, b in zip(poly, poly[1:] + poly[:1]):
        k.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], mat, (b[1] - a[1], a[0] - b[0], 0))


def shrink(poly, f):
    cx, cy = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
    return [(cx + (p[0] - cx) * f, cy + (p[1] - cy) * f) for p in poly]


def house(k, poly, zs, floors, rnd, near, wall, roof='flat'):
    """一棟遠景房子，樓高照 film/city.py 每層 3.2 公尺：一樓店面、上面一層層窗；平屋頂的近處再加水塔、樓梯間、頂樓加蓋。"""
    a = abs(area(poly))
    h = floors * FLOOR + .5
    ox, oy = poly[0]
    z0 = min(zs) - .6
    ground = max(zs) - z0
    top = ground + h
    p = [(q[0] - ox, q[1] - oy) for q in poly]
    if area(p) < 0:
        p = p[::-1]
    with k.at(ox, oy, z0):
        # 貼圖從路面起算，窗才會一層對一層；埋在地下的那截跟一樓接成同一面牆，省一圈面
        if near and floors >= 2 and a < 600 and rnd.random() < .8:
            with k.at(0, 0, ground):
                walls(k, p, -ground, FLOOR, 'far_shop')
            with k.at(0, 0, ground + FLOOR):
                walls(k, p, 0, h - FLOOR, wall)
        else:
            with k.at(0, 0, ground):
                walls(k, p, -ground, h, wall)
        # 斜屋頂是蓋在外框上的；L 形或斜邊的大輪廓外框會蓋到隔壁好幾棟（鳥瞰看到的白色楔形），這種改平頂
        t, u0, u1, v0, v1 = frame(p)
        if roof == 'gable' and a < (u1 - u0) * (v1 - v0) * .85:
            # 鐵皮廠房就蓋平的鐵皮屋頂，從上面看才不會跟地面一個顏色；特別大片的用深灰，彩色在鳥瞰時太搶眼
            sheet = rnd.choice(['far_sheet_blue', 'far_sheet_green', 'far_sheet_red'])
            k.flat_poly(p, top, 'far_roof_dark' if a > 1000 else sheet)
            return
        if roof == 'gable':
            gable(k, p, top, rnd.choice(['roof_tile'] * 2 + SHEETS), 1.6 if a < 300 else 2.2)
            return
        k.flat_poly(p, top, 'far_roof' if rnd.random() < .7 else 'far_roof_dark')
        if not near or a < 30:
            return
        cx, cy = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
        r = rnd.random()
        if r < .28 and a > 60:
            # 頂樓加蓋的鐵皮屋
            s = shrink(p, .82)
            sheet = rnd.choice(SHEETS)
            walls(k, s, top, top + 2.6, sheet)
            k.flat_poly(s, top + 2.6, sheet)
        elif floors >= 3 and r < .7:
            w, d = rnd.uniform(2.2, 3.2), rnd.uniform(2.6, 3.6)
            k.box(cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, top, top + 2.7, 'far_roofbox', 'b')
        if rnd.random() < .35:
            tx, ty = cx + rnd.uniform(-1.5, 1.5), cy + rnd.uniform(-1.5, 1.5)
            for i in range(rnd.choice([1, 1, 2])):
                k.tube((tx + i * 1.7, ty, top + .3), (tx + i * 1.7, ty, top + 1.8), .68, 'far_tank', 7)
                k.disc((tx + i * 1.7, ty, top + 1.8), .68, 'far_tank', (0, 0, 1), 7)


def place(k, g, poly, floors, height, cls, rnd):
    """照 film/city.py 的估法決定樓層和樣子：連棟街屋切成約 4.5 公尺一間、大的一層樓是鐵皮廠房、roof 是鐵皮棚子。"""
    size = abs(area(poly))
    near = math.hypot(*[sum(c) / len(poly) for c in zip(*poly)]) < DETAIL
    kind = cls or 'yes'
    tags = {'building': kind}
    if floors:
        tags['building:levels'] = floors
    elif height:
        tags['building:levels'] = max(1, round((height - .5) / FLOOR))
    f0 = pick(tags, size, rnd)
    zs = [g.height(*q) for q in poly]
    if kind in ('roof', 'carport'):
        z = max(zs) + 4
        sheet = rnd.choice(SHEETS)
        k.flat_poly(poly if area(poly) > 0 else poly[::-1], z, sheet)
        for q in poly[::max(1, len(poly) // 6)]:
            k.tube((q[0], q[1], g.height(*q) - .2), (q[0], q[1], z), .1, 'metal_grey', 5)
        return 1
    # 連棟街屋只在近處切開；遠處切了也看不出來，檔案卻會大一倍
    split = near and kind in ('yes', 'residential', 'terrace', 'house', 'commercial', 'retail') and f0 < 6
    same = rnd.random() < .45
    wall = rnd.choice(WALLS)
    n = 0
    for part in split_row(poly, rnd) if split else [poly]:
        f = f0 if same or not split else max(1, f0 + rnd.choice([-1, 0, 0, 1]))
        w = wall if same else rnd.choice(WALLS)
        roof = 'gable' if f == 1 and size < 300 and rnd.random() < .6 else 'flat'
        if f == 1 and size > 250:
            w, roof = rnd.choice(SHEET_WALLS), 'gable'
        house(k, part, [g.height(*q) for q in part], f, rnd, near, w, roof)
        n += 1
    return n


def buildings(k, g, items):
    """Overture 的房子；大佛園區裡的殿堂留給 film/landmarks.py。"""
    n, temples = 0, []
    for bid, floors, height, flat, osm, cls in items:
        poly = [ll2l(flat[i + 1], flat[i]) for i in range(0, len(flat), 2)]
        clean = []
        for p in poly:
            if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > .6:
                clean.append(p)
        if len(clean) > 3 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < .6:
            clean.pop()
        if len(clean) < 3 or abs(area(clean)) < 8:
            continue
        if osm in landmarks.TEMPLE:
            temples.append((osm, tidy(clean)))
            continue
        x0, x1, y0, y1 = RECT
        if any(x0 - .5 < p[0] < x1 + .5 and y0 - .5 < p[1] < y1 + .5 for p in clean):
            continue
        xs, ys = np.array([p[0] for p in clean]), np.array([p[1] for p in clean])
        if landmarks.zone(xs, ys, 4).any() or min(math.dist(p, landmarks.BIG_ARCH) for p in clean) < 22 or min(math.dist(p, landmarks.RED_ARCH) for p in clean) < 14:
            continue
        n += place(k, g, clean, floors, height, cls, random.Random(bid))
    print('FAR_BUILDINGS', n, 'TEMPLES', len(temples))
    return temples


def densify(line, step):
    """保留原本的轉折點，太長的段落中間補點，路才會順著地形起伏。"""
    out = [line[0]]
    for a, b in zip(line, line[1:]):
        n = max(1, math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / step))
        out += [(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n) for t in range(1, n + 1)]
    return out


# 街角模型自己的三條路（中正路、慈生街、中山路二段）都伸出模型外面；外面這段照同一條中線鋪，路才接得上
STREETS = ((main, MAIN_HALF), (side, SIDE_HALF), (back, BACK_HALF))


def covered(p, pad=6.0):
    """這個點落在街角三條路的範圍裡（只算中線兩端之間，過了端點就交給 Overture 的路）。"""
    for line, half in STREETS:
        for a, b in zip(line, line[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)
            if 0 <= t <= 1 and math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy) < half + pad:
                return True
    return False


def outside(poly):
    """多邊形落在街角模型外面的部分（切成北、南、西、東四塊，不重疊）。"""
    x0, x1, y0, y1 = RECT
    big = 1e5
    bands = ((-big, big, y1, big), (-big, big, -big, y0), (-big, x0, y0, y1), (x1, big, y0, y1))
    return [q for q in (clip(poly, b) for b in bands) if len(q) >= 3]


def street_ends(k, g):
    for line, half in STREETS:
        m = resample(line, 1.0)
        a, b = offset_line(m, -half), offset_line(m, half)
        for i in range(len(m) - 1):
            quad = [a[i], a[i + 1], b[i + 1], b[i]]
            for q in outside(quad):
                k.face([(x, y, g.height(x, y) + .14) for x, y in q], 'far_road_major' if half > 5 else 'far_road', (0, 0, 1))


def roads(k, g, items):
    x0, x1, y0, y1 = RECT
    street_ends(k, g)
    order = ['unknown', 'living_street', 'unclassified', 'residential', 'tertiary', 'secondary', 'primary', 'trunk', 'motorway', 'rail']
    for cls, flat in items:
        if cls not in ROAD_W:
            continue
        line = [ll2l(flat[i + 1], flat[i]) for i in range(0, len(flat), 2)]
        line = [p for i, p in enumerate(line) if i == 0 or math.hypot(p[0] - line[i - 1][0], p[1] - line[i - 1][1]) > .3]
        if len(line) < 2:
            continue
        major = ROAD_W[cls] >= 9
        line = densify(line, 8 if major else 14)
        w = ROAD_W[cls] / 2
        a, b = offset_line(line, -w), offset_line(line, w)
        lift = .12 + .01 * order.index(cls)
        mat = 'far_rail' if cls == 'rail' else 'far_road_major' if major else 'far_road'
        # 一條路一個共用頂點的長條，相鄰兩格共用邊，省一半頂點；園區裡的路由園區自己做
        keep = []
        for i in range(len(line) - 1):
            cx, cy = (a[i][0] + b[i + 1][0]) / 2, (a[i][1] + b[i + 1][1]) / 2
            keep.append(not (x0 - 2 < cx < x1 + 2 and y0 - 2 < cy < y1 + 2) and max(abs(cx), abs(cy)) < HALF - 5 and not covered((cx, cy))
                        and not landmarks.zone(np.array(cx), np.array(cy), 2))
        if not any(keep):
            continue
        verts = [(p[0], p[1], g.height(*p) + lift) for pair in zip(a, b) for p in pair]
        faces = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(line) - 1) if keep[i]]
        k.solid(verts, faces, mat)


# ---- 樹 ----
def tree_mesh(name, seed, canopy):
    """低面數的樹：一根樹幹、兩三團樹冠。"""
    import bmesh
    rnd = random.Random(seed)
    bm = bmesh.new()
    trunk = bmesh.ops.create_cone(bm, segments=5, radius1=.32, radius2=.22, depth=2.6)['verts']
    for v in trunk:
        v.co.z += 1.3
    for i in range(rnd.choice([2, 3])):
        ball = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1)['verts']
        r, cx, cy, cz = rnd.uniform(2.0, 2.8), rnd.uniform(-1.1, 1.1), rnd.uniform(-1.1, 1.1), rnd.uniform(3.6, 5.0)
        for v in ball:
            n = v.co.normalized()
            bump = 1 + .16 * math.sin(n.x * 5 + seed) * math.cos(n.y * 4 + i)
            v.co.x, v.co.y, v.co.z = cx + n.x * r * bump, cy + n.y * r * bump, cz + n.z * r * .78 * bump
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials['far_trunk'])
    me.materials.append(bpy.data.materials[canopy])
    for p in me.polygons:
        p.material_index = 1 if min(me.vertices[i].co.z for i in p.vertices) > 2.0 else 0
        p.use_smooth = True
    return me


def trees(g, occupied):
    """樹林（film/geo.py 手描的山林加上 Overture 地表的森林）種密一點，其他沒蓋房子的坡地種疏一點。"""
    kinds = [tree_mesh(f'far_tree_{i}', i, m) for i, m in enumerate(('far_canopy', 'far_canopy_dark', 'far_canopy_light', 'far_canopy'))]
    rnd = random.Random(5)
    holder = bpy.data.objects.new('far_trees', None)
    bpy.context.scene.collection.objects.link(holder)
    pts = []
    for step, test, reach in ((10.0, 'woods', 3600), (15.0, 'hill', 2600)):
        for x in np.arange(-HALF + 20, HALF - 20, step):
            for y in np.arange(-HALF + 20, HALF - 20, step):
                px, py = x + rnd.uniform(-.45, .45) * step, y + rnd.uniform(-.45, .45) * step
                d = math.hypot(px, py)
                # 越遠種得越疏，遠處看起來還是一片林子
                if d > reach or g.inside_rect(px, py) or rnd.random() > (1300 / max(d, 1300)) ** 2:
                    continue
                j = min(bisect.bisect_right(g.ys, py), len(g.ys) - 1)
                i = min(bisect.bisect_right(g.xs, px), len(g.xs) - 1)
                wood, urb, elev = g.forest[j, i], g.urban[j, i], g.elev[j, i]
                if g.wet[j, i] or test == 'woods' and not wood or test == 'hill' and (wood or urb > .05 or elev < 32):
                    continue
                if landmarks.zone(np.array(px), np.array(py), 3) or occupied(px, py):
                    continue
                pts.append((px, py))
    for px, py in pts:
        ob = bpy.data.objects.new('far_tree', rnd.choice(kinds))
        s = rnd.uniform(.75, 1.25)
        ob.location, ob.rotation_euler, ob.scale = (px, py, g.height(px, py) - .3), (0, 0, rnd.uniform(0, 6.28)), (s, s, s * rnd.uniform(.85, 1.15))
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = holder
    print('FAR_TREES', len(pts))


def occupancy(items, roads_items):
    """房子和路佔掉的格子（6 公尺一格），樹不要種在上面。"""
    res = 6.0
    grid = set()
    for _, _, _, flat, *_ in items:
        poly = [ll2l(flat[i + 1], flat[i]) for i in range(0, len(flat), 2)]
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        for i in range(int(min(xs) // res), int(max(xs) // res) + 1):
            for j in range(int(min(ys) // res), int(max(ys) // res) + 1):
                cx, cy = (i + .5) * res, (j + .5) * res
                if inside(poly, np.array(cx), np.array(cy)) or any(i == int(x // res) and j == int(y // res) for x, y in poly):
                    grid.add((i, j))
    for cls, flat in roads_items:
        for x, y in densify([ll2l(flat[i + 1], flat[i]) for i in range(0, len(flat), 2)], 4):
            grid.add((int(x // res), int(y // res)))
    return lambda x, y: any((int(x // res) + a, int(y // res) + b) in grid for a in (-1, 0, 1) for b in (-1, 0, 1))


# ---- 大佛園區 ----
def buddha_mesh(mat):
    """film/buddha.py 的雕像，格子放粗一點給網頁用，螺髻用低面數的球。"""
    v, tri, quad = statue.buddha(voxel=.09, head_voxel=.06)
    faces = [f[::-1] for f in tri.tolist()] + [f[::-1] for f in quad.tolist()]
    v = v.tolist()
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1)
    bv, bf = [tuple(p.co) for p in bm.verts], [[p.index for p in f.verts] for f in bm.faces]
    bm.free()
    for x, y, z, r in statue.curls():
        o = len(v)
        v += [(x + a * r, y + b * r, z + c * r) for a, b, c in bv]
        faces += [[o + i for i in f] for f in bf]
    me = bpy.data.meshes.new('buddha')
    me.from_pydata(v, [], faces)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.materials.append(mat)
    me.update()
    return me


def decimate(ob, ratio):
    """把物件的網格減面後換成新的網格；共用同一個網格的物件一起換。"""
    if ratio >= 1:
        return
    old = ob.data
    mod = ob.modifiers.new('dec', 'DECIMATE')
    mod.ratio = ratio
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.remove(mod)
    for o in bpy.data.objects:
        if o.data == old:
            o.data = me
    me.name = old.name


def precinct(k, g, temples, mats):
    """八卦山大佛園區、兩座牌樓：直接用 film/landmarks.py，雕像換成網頁用的面數。"""
    land = Land(g, temples)
    landmarks.clear([], land)
    real = sculpt.make_object
    sculpt.make_object = lambda name, key, mat, extra=(): buddha_mesh(mat) if key == 'buddha' else real(name, key, mat, extra)
    try:
        landmarks.precinct(k, land, mats)
        landmarks.big_arch(k, land)
        landmarks.red_arch(k, land)
    finally:
        sculpt.make_object = real
    # 雕像、石獅、立像、椰子樹：同一個網格的物件掛在同一個空物件下，匯出成 GPU instancing
    targets = {'buddha': 70000, 'lion': 2500, 'saint': 500, 'saint_gold': 3000}
    done = set()
    groups = {}
    for ob in list(bpy.data.objects):
        if ob.type != 'MESH' or ob.name.startswith('far') or ob.data.name in done:
            continue
        done.add(ob.data.name)
        key = ob.data.name.split('.')[0]
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        want = targets.get(key, 900 if key.startswith('palm') else None)
        if want and tris > want:
            decimate(ob, want / tris)
    for ob in list(bpy.data.objects):
        if ob.type == 'MESH' and not ob.name.startswith('far'):
            groups.setdefault(ob.data.name, []).append(ob)
    for name, obs in groups.items():
        if len(obs) > 1:
            holder = bpy.data.objects.new(f'far_{name}s', None)
            bpy.context.scene.collection.objects.link(holder)
            for ob in obs:
                ob.parent = holder


# ---- 國聲廣播電台 ----
def mast(k, g):
    """拉線式三角鐵塔：每 9 公尺換一次紅白，三個方向、三層拉線，頂上一盞航空障礙燈。"""
    x, y = ll2l(*RADIO)
    z0 = g.height(x, y)
    w = .9   # 三角形中心到腳的距離
    legs = [(w * math.cos(a), w * math.sin(a)) for a in (math.pi / 2, math.pi / 2 + 2.094, math.pi / 2 + 4.189)]
    band = 9.14
    with k.at(x, y, z0):
        k.box(-1.6, 1.6, -1.6, 1.6, -1, .6, 'concrete_light')
        z, n = .6, 0
        while z < MAST_H - .01:
            z1 = min(MAST_H, z + 1.5)
            mat = 'far_mast_red' if int(z // band) % 2 == 0 else 'far_mast_white'
            for i, (ax, ay) in enumerate(legs):
                bx, by = legs[(i + 1) % 3]
                k.tube((ax, ay, z), (ax, ay, z1), .07, mat, 5)
                k.tube((ax, ay, z), (bx, by, z1), .035, mat, 4)
                k.tube((ax, ay, z1), (bx, by, z1), .035, mat, 4)
            z, n = z1, n + 1
        k.blob((0, 0, MAST_H + .35), .35, 'light_red', 7, 1, .02)
        for h in (MAST_H * .3, MAST_H * .6, MAST_H * .92):
            for a in (math.pi / 2 + .3, math.pi / 2 + 2.394, math.pi / 2 + 4.489):
                r = MAST_H * .55
                ex, ey = r * math.cos(a), r * math.sin(a)
                k.tube((0, 0, h), (ex, ey, g.height(x + ex, y + ey) - z0 + .3), .025, 'wire', 4)
                k.box(ex - .5, ex + .5, ey - .5, ey + .5, g.height(x + ex, y + ey) - z0 - .5, g.height(x + ex, y + ey) - z0 + .4, 'concrete_light')
    print('RADIO_MAST', round(x, 1), round(y, 1), 'BASE_Z', round(z0, 1), 'TOP_Z', round(z0 + MAST_H, 1))


# ---- 材質 ----
def texture(name, n, draw):
    v = draw(*(np.mgrid[0:n, 0:n] / n)[::-1])
    img = bpy.data.images.new(name, n, n)
    img.pixels.foreach_set(np.dstack([v, v, v, np.ones_like(v)]).ravel().tolist())
    img.pack()
    return img


def facade(x, y):
    """4 間 × 4 層窗的立面，一格 12.8 公尺（每層 3.2）。灰階，顏色由牆的材質決定。窗的位置要跟網頁的夜燈貼圖一樣。"""
    fx, fy = (x * 4) % 1, (y * 4) % 1
    win = (fx > .14) & (fx < .86) & (fy > .30) & (fy < .80)
    v = np.where(win, .40 + .07 * (fy > .55), .96)
    v = np.where((fy > .24) & (fy < .30) & (fx > .08) & (fx < .92), .78, v)
    return v - .05 * ((np.floor(x * 4) + np.floor(y * 4) * 3) % 4 == 0) * win


def shopfront(x, y):
    """一樓店面：一格 9.6 公尺三間，一樓 3.2 公尺高只用到下面三分之一：鐵捲門或玻璃、上緣招牌。"""
    fx = (x * 3) % 1
    bay = np.floor(x * 3) % 3
    v = np.full(x.shape, .9)
    v = np.where((y > .01) & (y < .25) & (fx > .06) & (fx < .94), np.where(bay == 1, .62 + .08 * ((y * 120) % 1 > .5), .32), v)
    v = np.where((y > .265) & (y < .32) & (fx > .03) & (fx < .97), .55 + .3 * (bay == 2), v)
    return v


def facade_glow(x, y):
    """晚上亮著的窗：跟 facade 同樣的格子，三成多的窗亮，亮度不一。"""
    fx, fy = (x * 4) % 1, (y * 4) % 1
    cell = np.floor(x * 4) + np.floor(y * 4) * 4
    lit = np.random.default_rng(11).random(16)[cell.astype(int) % 16]
    win = (fx > .14) & (fx < .86) & (fy > .30) & (fy < .80)
    return np.where(win & (lit > .62), .3 + .7 * lit, 0)


def shop_glow(x, y):
    fx = (x * 3) % 1
    bay = np.floor(x * 3) % 3
    v = np.where((y > .01) & (y < .25) & (fx > .06) & (fx < .94) & (bay != 0), .9, 0)
    return np.where((y > .265) & (y < .32) & (fx > .03) & (fx < .97), 1.0, v)


def make_materials():
    """遠景自己的材質，加上 film/look.py 和 materials.py 的顏色（園區用）。名稱跟 base 一樣的，網頁會改用 base 的。"""
    images = {'far_wall': texture('far_facade', 256, facade), 'far_shop': texture('far_shopfront', 256, shopfront)}
    # 夜燈貼圖接在發光上；亮度由網頁依時段調，白天是 0
    glows = {'far_wall': texture('far_facade_glow', 128, facade_glow), 'far_shop': texture('far_shop_glow', 128, shop_glow)}
    table = {k: (v[0], v[1], v[2]) for k, v in materials.TABLE.items()}
    table.update({k: (v[0], v[1], v[2]) for k, v in look.EXTRA.items()})
    table['foliage'] = ('#4f6e36', .9, 0)
    table.update({k: (v[0], v[1], v[2]) for k, v in TABLE.items()})
    mats = {}
    for name, (hexcode, rough, metal) in table.items():
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Roughness'].default_value = rough
        b.inputs['Metallic'].default_value = metal
        col = list(srgb(hexcode)) + [1]
        m.diffuse_color = col
        img = next((im for pre, im in images.items() if name.startswith(pre)), None)
        if name == 'far_ground':
            ca = nt.nodes.new('ShaderNodeVertexColor')
            ca.layer_name = 'Col'
            nt.links.new(ca.outputs['Color'], b.inputs['Base Color'])
        elif img:
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
            mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
            mix.inputs['Factor'].default_value = 1
            a, bb = [s for s in mix.inputs if s.type == 'RGBA']
            nt.links.new(t.outputs['Color'], a); bb.default_value = col
            nt.links.new([s for s in mix.outputs if s.type == 'RGBA'][0], b.inputs['Base Color'])
            glow = next(im for pre, im in glows.items() if name.startswith(pre))
            e = nt.nodes.new('ShaderNodeTexImage'); e.image = glow
            nt.links.new(e.outputs['Color'], b.inputs['Emission Color'])
            b.inputs['Emission Strength'].default_value = 1.0
        else:
            b.inputs['Base Color'].default_value = col
        mats[name] = m
    uv = dict(materials.UV_SCALE)
    uv.update({k: v[4] for k, v in look.EXTRA.items()})
    uv.update({k: v[3] for k, v in TABLE.items()})
    return mats, uv


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    terrain = Terrain(os.path.join(ROOT, 'data', 'terrain.npz'))
    data = json.load(open(os.path.join(ROOT, 'data', 'region.json')))
    mats, uv = make_materials()
    k = Kit(uv)
    g = Ground(terrain, data['areas'])
    bx, by = landmarks.BUDDHA
    print('BUDDHA_XY', round(bx, 1), round(by, 1), 'SEAT_Z', landmarks.TOP + 5.0, 'DIST', round(math.hypot(bx, by)))
    with k.part('far'):
        g.build(k)
        temples = buildings(k, g, data['buildings'])
        roads(k, g, data['roads'])
        precinct(k, g, temples, mats)
        for poly, level in g.water:
            k.flat_poly(poly if area(poly) > 0 else poly[::-1], level, 'water')
        mast(k, g)
    trees(g, occupancy(data['buildings'], data['roads']))
    k.flush(mats)
    me = g.mesh
    me.materials.append(mats['far_ground'])
    ob = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(ob)
    return g


def export(path):
    for o in bpy.data.objects:
        o.select_set(True)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH' and o.parent is None)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=True, export_apply=True, export_image_format='WEBP', export_image_quality=82,
        export_gpu_instances=True,
    )
    print('GLB far TRIS(不含 instancing)', tris, 'MB', round(os.path.getsize(path) / 1e6, 1))


if __name__ == '__main__':
    build()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'far.blend'))
    export(os.path.join(HERE, 'far_raw.glb'))
