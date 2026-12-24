"""遠景：以老家為中心 6 公里見方的地形、建築、道路和八卦山大佛。

先輸出未壓縮的 blender/far_raw.glb，再到 web 跑 npm run far 壓成 web/public/model/far.glb。

用法：Blender -b --factory-startup --python-exit-code 1 --python blender/region.py
資料由 data/fetch_region.py 先抓好（data/terrain.npz、data/region.json）。

座標跟 street.py 一樣：老家牆角是原點、Z 朝上，平面再轉 20 度。高度以老家地面為 0。
中間 street.RECT 那塊挖空，留給原本細做的街角模型。
"""
import bisect
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)

from kit import Kit  # noqa: E402
from street import C, O, RECT, S, offset_line, w2l  # noqa: E402

LAT0, LON0 = 24.0838126, 120.5486522          # street.py 的街景原點
KX, KY = 111320 * math.cos(math.radians(LAT0)), 110750
HALF = 3000                                   # 地形是 ±3 公里的正方形
# 八卦山大佛：觀光署景點資料 120.54882, 24.078487；Overture 地點資料 24.078464, 120.548818
BUDDHA = (24.078487, 120.54882)
BUDDHA_FACE = 'W'                             # 大佛朝西望向彰化市區（推測）

# 名稱: (顏色 sRGB, 粗糙度, 金屬度, 貼圖每次重複的公尺數)
TABLE = {
    'far_ground': ('#ffffff', .95, 0, 1),     # 顏色在頂點色
    'far_base': ('#4a3b30', .95, 0, 1),
    'far_wall_1': ('#d9d4c8', .9, 0, 3.1),
    'far_wall_2': ('#cfc5ae', .9, 0, 3.1),
    'far_wall_3': ('#b8b3a8', .9, 0, 3.1),
    'far_wall_4': ('#e4e0d6', .9, 0, 3.1),
    'far_wall_5': ('#bfa98a', .9, 0, 3.1),
    'far_wall_6': ('#a9aaa6', .9, 0, 3.1),
    'far_roof': ('#9a958a', .95, 0, 1),
    'far_road': ('#6b6b6d', .95, 0, 1),
    'far_road_major': ('#5f5f62', .95, 0, 1),
    'far_rail': ('#5a4e44', .95, 0, 1),
    'far_stone': ('#bdb7aa', .9, 0, 1),
    'far_buddha': ('#3d2b28', .5, .35, 1),
    'far_gold': ('#c99b3b', .4, .65, 1),
}
WALLS = ['far_wall_1', 'far_wall_1', 'far_wall_2', 'far_wall_3', 'far_wall_4', 'far_wall_4', 'far_wall_5', 'far_wall_6']
ROAD_W = {'motorway': 24, 'trunk': 18, 'primary': 16, 'secondary': 12, 'tertiary': 9, 'residential': 6, 'unclassified': 5,
          'living_street': 4, 'unknown': 4, 'rail': 5}


def ll2l(lat, lon):
    return w2l(((lon - LON0) * KX, (lat - LAT0) * KY))


def l2ll(x, y):
    """老家座標 → 經緯度，可以吃 numpy 陣列。"""
    wx, wy = x * C - y * S + O[0], x * S + y * C + O[1]
    return LAT0 + wy / KY, LON0 + wx / KX


class Terrain:
    def __init__(self, path):
        d = np.load(path)
        self.h = d['elev_dm'].astype(np.float64) / 10
        self.urban = d['urban'].astype(np.float64) / 255
        self.z, self.px0, self.py0 = int(d['z']), int(d['px0']), int(d['py0'])

    def _px(self, lat, lon):
        n = 2 ** self.z * 256
        la = np.radians(lat)
        x = (lon + 180) / 360 * n
        y = (1 - np.log(np.tan(la) + 1 / np.cos(la)) / math.pi) / 2 * n
        return y - self.py0 - .5, x - self.px0 - .5

    def sample(self, grid, lat, lon):
        r, c = self._px(np.asarray(lat, float), np.asarray(lon, float))
        i = np.clip(np.floor(r).astype(int), 0, grid.shape[0] - 2)
        j = np.clip(np.floor(c).astype(int), 0, grid.shape[1] - 2)
        fy, fx = np.clip(r - i, 0, 1), np.clip(c - j, 0, 1)
        return (grid[i, j] * (1 - fx) * (1 - fy) + grid[i, j + 1] * fx * (1 - fy)
                + grid[i + 1, j] * (1 - fx) * fy + grid[i + 1, j + 1] * fx * fy)


def axis(lo, hi, edges):
    """格線位置：中間每 10 公尺一條，往外越來越疏，最外面 80 公尺；街角模型的邊一定在格線上。"""
    def side(sign):
        out, t = [], 0.0
        while t < HALF:
            step = 10 if t < 650 else min(80, 10 + (t - 650) * .06)
            t = min(HALF, t + step)
            out.append(sign * t)
        return out
    xs = sorted(side(-1) + [0.0] + side(1))
    xs = [x for x in xs if all(abs(x - e) > 3 for e in edges)] + list(edges)
    return sorted(xs)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def srgb(hexcode):
    c = [int(hexcode[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return np.array([x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c])


class Ground:
    """地形網格。三角形切法固定，height() 算出來的高度跟畫出來的面完全一樣，建築和道路才貼得住。"""

    def __init__(self, terrain, buddha_xy):
        self.t = terrain
        x0, x1, y0, y1 = RECT
        self.xs = np.array(axis(-HALF, HALF, (x0, x1)))
        self.ys = np.array(axis(-HALF, HALF, (y0, y1)))
        X, Y = np.meshgrid(self.xs, self.ys)
        lat, lon = l2ll(X, Y)
        self.h0 = float(terrain.sample(terrain.h, *l2ll(0.0, 0.0)))
        z = terrain.sample(terrain.h, lat, lon) - self.h0
        self.urban = terrain.sample(terrain.urban, lat, lon)
        self.elev = z + self.h0
        # 靠近街角模型的地面慢慢壓回 0，接上模型的地台
        dx = np.maximum(np.maximum(x0 - X, X - x1), 0)
        dy = np.maximum(np.maximum(y0 - Y, Y - y1), 0)
        near = smooth(0, 90, np.hypot(dx, dy))
        z = -.06 + (z + .06) * near
        # 大佛底下整平成平台
        bx, by = self.buddha_xy = buddha_xy
        self.buddha_z = float(terrain.sample(terrain.h, *l2ll(bx, by))) - self.h0
        r = np.hypot(X - bx, Y - by)
        flat = smooth(28, 55, r)
        z = (self.buddha_z - .4) * (1 - flat) + z * flat
        self.z = z
        self.inside = lambda cx, cy: x0 < cx < x1 and y0 < cy < y1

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

    def build(self, k):
        nx, ny = len(self.xs), len(self.ys)
        X, Y = np.meshgrid(self.xs, self.ys)
        verts = np.stack([X, Y, self.z], -1).reshape(-1, 3)
        idx = lambda i, j: j * nx + i
        faces = []
        for j in range(ny - 1):
            cy = (self.ys[j] + self.ys[j + 1]) / 2
            for i in range(nx - 1):
                if self.inside((self.xs[i] + self.xs[i + 1]) / 2, cy):
                    continue
                a, b, c, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
                faces += [(a, b, c), (a, c, d)]
        # 顏色：田、山上的樹、市區，靠近街角接到人行道色
        field, forest, town, walk = srgb('#8d9663'), srgb('#4d6a3a'), srgb('#a7a196'), srgb('#b3ada2')
        green = field + (forest - field) * smooth(35, 75, self.elev)[..., None]
        col = green + (town - green) * smooth(.15, .7, self.urban)[..., None]
        x0, x1, y0, y1 = RECT
        dist = np.hypot(np.maximum(np.maximum(x0 - X, X - x1), 0), np.maximum(np.maximum(y0 - Y, Y - y1), 0))
        col = walk + (col - walk) * smooth(0, 120, dist)[..., None]
        col = col.reshape(-1, 3)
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
        with k.part('far'):
            for a, b in zip(rim, rim[1:]):
                n = (b[1] - a[1], a[0] - b[0], 0)
                k.face([(a[0], a[1], bottom), (b[0], b[1], bottom), (b[0], b[1], self.height(*b)), (a[0], a[1], self.height(*a))], 'far_base', n)


def buildings(k, g, items):
    n = 0
    for bid, floors, height, flat in items:
        poly = [ll2l(flat[i + 1], flat[i]) for i in range(0, len(flat), 2)]
        clean = []
        for p in poly:
            if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > .6:
                clean.append(p)
        if len(clean) > 3 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < .6:
            clean.pop()
        if len(clean) < 3:
            continue
        area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(clean, clean[1:] + clean[:1]))) / 2
        if area < 8:
            continue
        x0, x1, y0, y1 = RECT
        if any(x0 - .5 < p[0] < x1 + .5 and y0 - .5 < p[1] < y1 + .5 for p in clean):
            continue
        # 大佛四周是廣場，那裡的建築輪廓讓給大佛
        if any(math.hypot(p[0] - g.buddha_xy[0], p[1] - g.buddha_xy[1]) < 40 for p in clean):
            continue
        rnd = random.Random(bid)
        if height:
            h = height
        else:
            f = floors or (rnd.choice([1, 2]) if area < 45 else rnd.choice([2, 3, 3, 4, 4, 5]))
            h = 3.4 + 3.1 * (f - 1)
        zs = [g.height(*p) for p in clean]
        # 以第一個角為原點畫，牆面貼圖座標才不會大到壓縮後失真
        ox, oy = clean[0]
        with k.part('far'), k.at(ox, oy, 0):
            k.prism([(p[0] - ox, p[1] - oy) for p in clean], min(zs) - .6, max(zs) + h + .8, rnd.choice(WALLS), 'far_roof')
        n += 1
    print('FAR_BUILDINGS', n)


def densify(line, step):
    """保留原本的轉折點，太長的段落中間補點，路才會順著地形起伏。"""
    out = [line[0]]
    for a, b in zip(line, line[1:]):
        n = max(1, math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / step))
        out += [(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n) for t in range(1, n + 1)]
    return out


def roads(k, g, items):
    x0, x1, y0, y1 = RECT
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
        # 一條路一個共用頂點的長條，相鄰兩格共用邊，省一半頂點
        keep = []
        for i in range(len(line) - 1):
            cx, cy = (a[i][0] + b[i + 1][0]) / 2, (a[i][1] + b[i + 1][1]) / 2
            keep.append(not (x0 - 2 < cx < x1 + 2 and y0 - 2 < cy < y1 + 2) and max(abs(cx), abs(cy)) < HALF - 5)
        if not any(keep):
            continue
        verts = [(p[0], p[1], g.height(*p) + lift) for pair in zip(a, b) for p in pair]
        faces = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(line) - 1) if keep[i]]
        with k.part('far'):
            k.solid(verts, faces, mat)


def ellipsoid(k, c, r, mat, rot=(0, 0, 0), seg=(18, 10)):
    m = Euler([math.radians(a) for a in rot]).to_matrix()
    nu, nv = seg
    verts = []
    for j in range(nv + 1):
        t = math.pi * j / nv
        for i in range(nu):
            p = 2 * math.pi * i / nu
            v = Vector((math.sin(t) * math.cos(p) * r[0], math.sin(t) * math.sin(p) * r[1], math.cos(t) * r[2]))
            verts.append(tuple(Vector(c) + m @ v))
    faces = [(j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i) for j in range(nv) for i in range(nu)]
    k.solid(verts, faces, mat)


def buddha(k, g, xy):
    """八卦山大佛的簡化造型：蓮花座加坐佛，自蓮座底到頭頂約 22 公尺（觀光署：七丈二尺）。"""
    face = {'W': (-1, 0), 'S': (0, -1)}[BUDDHA_FACE]
    fx, fy = face[0] * C + face[1] * S, -face[0] * S + face[1] * C
    deg = math.degrees(math.atan2(fy, fx)) - 90
    z0 = g.buddha_z + 1.0
    with k.part('far'), k.at(xy[0], xy[1], z0, deg):
        # 平台
        oct8 = [(14 * math.cos(math.pi / 8 + i * math.pi / 4), 14 * math.sin(math.pi / 8 + i * math.pi / 4)) for i in range(8)]
        k.prism(oct8, -3.5, 0, 'far_stone')
        # 蓮花座
        drum = [(7.0 * math.cos(i * math.pi / 12), 7.0 * math.sin(i * math.pi / 12)) for i in range(24)]
        k.prism(drum, 0, 1.1, 'far_gold')
        for ring, (n, rad, z, tilt, size) in enumerate(((16, 6.6, 2.0, 32, (1.7, .9, 1.7)), (16, 6.0, 3.1, 48, (1.5, .8, 1.5)))):
            for i in range(n):
                a = 360 * (i + ring * .5) / n
                ar = math.radians(a)
                ellipsoid(k, (rad * math.cos(ar), rad * math.sin(ar), z), size, 'far_gold', (0, tilt, a), (10, 6))
        top = [(6.6 * math.cos(i * math.pi / 12), 6.6 * math.sin(i * math.pi / 12)) for i in range(24)]
        k.prism(top, 3.4, 4.0, 'far_gold')
        # 盤腿、身體
        m = 'far_buddha'
        ellipsoid(k, (0, 1.0, 5.6), (6.6, 4.0, 2.0), m)
        for sx in (-1, 1):
            ellipsoid(k, (sx * 4.6, 2.4, 5.4), (2.2, 2.1, 1.8), m)
        ellipsoid(k, (0, -.3, 9.2), (4.3, 3.0, 3.8), m)
        ellipsoid(k, (0, -.4, 12.6), (4.5, 2.7, 3.3), m)
        for sx in (-1, 1):
            ellipsoid(k, (sx * 3.6, -.4, 14.2), (1.9, 1.8, 1.6), m)
            k.tube((sx * 4.4, -.4, 14.0), (sx * 5.0, .6, 10.2), 1.3, m, 12, r1=1.2)
            ellipsoid(k, (sx * 5.0, .6, 10.2), (1.25, 1.25, 1.25), m, seg=(12, 8))
            k.tube((sx * 5.0, .6, 10.2), (sx * 1.6, 2.6, 8.0), 1.15, m, 12, r1=1.0)
        ellipsoid(k, (0, 2.7, 7.9), (2.4, 1.4, .8), m)
        # 頭
        k.tube((0, -.4, 14.6), (0, -.3, 16.5), 1.35, m, 12)
        ellipsoid(k, (0, 0, 17.9), (1.95, 2.15, 2.45), m, seg=(20, 12))
        ellipsoid(k, (0, -.25, 18.9), (2.02, 2.1, 1.95), m, seg=(20, 10))
        ellipsoid(k, (0, -.25, 20.6), (1.1, 1.1, 1.25), m, seg=(14, 8))
        ellipsoid(k, (0, 2.1, 17.8), (.3, .35, .6), m, seg=(8, 6))
        for sx in (-1, 1):
            ellipsoid(k, (sx * 2.0, -.2, 17.4), (.35, .6, 1.45), m, seg=(10, 8))


def make_materials():
    mats = {}
    facade = None
    for name, (hexcode, rough, metal, rep) in TABLE.items():
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Roughness'].default_value = rough
        b.inputs['Metallic'].default_value = metal
        col = list(srgb(hexcode)) + [1]
        m.diffuse_color = col
        if name == 'far_ground':
            ca = nt.nodes.new('ShaderNodeVertexColor')
            ca.layer_name = 'Col'
            nt.links.new(ca.outputs['Color'], b.inputs['Base Color'])
        elif name.startswith('far_wall'):
            facade = facade or facade_image()
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = facade
            mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
            mix.inputs['Factor'].default_value = 1
            a, bb = [s for s in mix.inputs if s.type == 'RGBA']
            nt.links.new(t.outputs['Color'], a); bb.default_value = col
            nt.links.new([s for s in mix.outputs if s.type == 'RGBA'][0], b.inputs['Base Color'])
        else:
            b.inputs['Base Color'].default_value = col
        mats[name] = m
    return mats


def facade_image(n=128):
    """一層樓一格的窗戶貼圖：灰階，顏色由牆的材質決定。"""
    y, x = np.mgrid[0:n, 0:n] / n
    win = (x > .16) & (x < .84) & (y > .32) & (y < .82)
    v = np.where(win, .42 + .08 * (y > .57), .97)
    v = np.where((y > .26) & (y < .32) & (x > .1) & (x < .9), .8, v)
    img = bpy.data.images.new('far_facade', n, n)
    img.pixels.foreach_set(np.dstack([v, v, v, np.ones_like(v)]).ravel().tolist())
    img.pack()
    return img


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    terrain = Terrain(os.path.join(ROOT, 'data', 'terrain.npz'))
    data = json.load(open(os.path.join(ROOT, 'data', 'region.json')))
    uv = {k: v[3] for k, v in TABLE.items()}
    k = Kit(uv)
    bxy = ll2l(*BUDDHA)
    g = Ground(terrain, bxy)
    print('HOME_ELEV', round(g.h0, 1), 'BUDDHA_XY', [round(c, 1) for c in bxy], 'BUDDHA_Z', round(g.buddha_z, 1),
          'DIST', round(math.hypot(*bxy)), 'BEARING', round(math.degrees(math.atan2(*ll_delta(BUDDHA)))) % 360)
    g.build(k)
    buildings(k, g, data['buildings'])
    roads(k, g, data['roads'])
    buddha(k, g, bxy)
    mats = make_materials()
    k.flush(mats)
    me = g.mesh
    me.materials.append(mats['far_ground'])
    ob = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(ob)
    return g


def ll_delta(ll):
    """從老家看過去的 (東, 北) 公尺，用來算方位角。"""
    hx, hy = l2ll(0.0, 0.0)
    return (ll[1] - hy) * KX, (ll[0] - hx) * KY


def export(path):
    for o in bpy.data.objects:
        o.select_set(o.type == 'MESH')
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=True, export_apply=True, export_image_format='WEBP', export_image_quality=82,
        export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
        export_draco_position_quantization=18, export_draco_normal_quantization=10,
        export_draco_texcoord_quantization=12, export_draco_color_quantization=10,
    )
    print('GLB far TRIS', tris, 'MB', round(os.path.getsize(path) / 1e6, 1))


if __name__ == '__main__':
    build()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'far.blend'))
    export(os.path.join(HERE, 'far_raw.glb'))
