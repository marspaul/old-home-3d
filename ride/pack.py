"""把 Blender 場景裡的網格切塊、量化、壓縮。每塊三種細緻度，另外算出能不能騎的格子和地面高度。"""
import gzip
import json
import math
import os
import time
from concurrent.futures import ThreadPoolExecutor

import bpy
import numpy as np

import detail
import geo
import houses
import landmarks
import lights
import look
import materials
import surfaces
from street import RECT

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ride_web', 'public', 'world')
T = 100
NX, NY = (geo.X1 - geo.X0) // T, math.ceil((geo.Y1 - geo.Y0) / T)
UVS = 1024
LAYERS = []
GLOW = {'glass_lit_a': 1, 'glass_lit_b': 1, 'glass_home': 1, 'glass_shop': 2, 'glass_cake': 2, 'lamp_glow': 4, 'light_red': 5, 'light_green': 6}


def linear(h):
    return np.array([(lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5)])


def style(name):
    """顏色（開根號存）、粗糙度、貼圖層、類別。"""
    if name == 'foliage':
        return np.array([.26, .34, .15]), .7, 0, 9
    if name == 'ground_cover':
        return np.array([.4, .4, .4]), .95, LAYERS.index('ground') + 1, 0
    if name.startswith('room_'):   # 顏色只當亂數用：第幾種房間
        i = int(name[9:]); return np.array([(i + .5) / 16, .5, .5]), .08, 0, 13 if name[5:9] == 'shop' else 14
    if name == 'aircon':
        return np.array([1., 1., 1.]), .6, LAYERS.index('aircon') + 1, 0
    if name == 'prop':
        return np.array([.5, .5, .5]), .72, 0, 15
    if name.startswith('decal_'):
        return np.sqrt(linear(materials.TABLE['asphalt'][0])), .95, LAYERS.index(name[6:]) + 1, 11
    hexcode, rough, metal, tex, _ = materials.TABLE[name]
    if name.startswith('mark_'):
        return np.sqrt(linear(hexcode)), .8, LAYERS.index('asphalt') + 1, 12
    tex = surfaces.layer_of(name, tex)[0]
    if tex and tex not in LAYERS:
        LAYERS.append(tex)
    kind = GLOW.get(name, 7 if name.startswith('sgn_') else 3 if name.startswith(('sign_', 'sgp_')) else 8 if name.startswith(('glass', 'car_glass')) else 10 if name.startswith('leaf') or name in ('weed', 'hedge', 'lawn') else 0)
    return np.sqrt(linear(hexcode)), rough + (0 if metal < .25 else -.12), (LAYERS.index(tex) + 1 if tex else 0), kind


class Soup:
    """一堆三角形：每個角落有位置、法線、uv、顏色、參數；每個面有所屬多邊形面積。"""
    def __init__(self):
        self.parts = []

    def add(self, p, n, uv, c, par, size):
        self.parts.append([np.asarray(a, np.float32) for a in (p, n, uv, c, par, size)])

    def join(self):
        self.a = [np.concatenate([q[i] for q in self.parts]) for i in range(6)]
        return self


def read(me, matrix=None):
    me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    if not nt:
        return None
    loops, vi, poly = np.empty(nt * 3, np.int32), np.empty(nt * 3, np.int32), np.empty(nt, np.int32)
    me.loop_triangles.foreach_get('loops', loops); me.loop_triangles.foreach_get('vertices', vi); me.loop_triangles.foreach_get('polygon_index', poly)
    co, nr = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.loops) * 3, np.float32)
    me.vertices.foreach_get('co', co); me.corner_normals.foreach_get('vector', nr)
    mi, area = np.empty(len(me.polygons), np.int32), np.empty(len(me.polygons), np.float32)
    me.polygons.foreach_get('material_index', mi); me.polygons.foreach_get('area', area)
    p, n = co.reshape(-1, 3)[vi], nr.reshape(-1, 3)[loops]
    names = [m.name for m in me.materials]
    info = [style(m) for m in names]
    m = mi[poly]
    c = np.array([i[0] for i in info])[m]
    par = np.array([i[1:] for i in info])[m]
    if me.uv_layers:
        q = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', q)
        q = q.reshape(-1, 2)[loops]
    else:
        s = np.array([materials.TABLE[x][4] if x in materials.TABLE else 4 for x in names])[np.repeat(m, 3)]
        q = np.where(np.abs(n[:, 2:]) > .7, p[:, :2], np.stack([p[:, 0] + p[:, 1], p[:, 2]], 1)) / s[:, None]
    # 手繪貼圖和實拍的一張涵蓋的公尺數不同，照比例換算
    rate = []
    for x in names:
        t = materials.TABLE.get(x); real = surfaces.layer_of(x, t[3])[1] if t else None
        rate.append(t[4] / real if real else 1)
    q = q * np.array(rate)[np.repeat(m, 3)][:, None]
    c, par = np.repeat(c, 3, 0), np.repeat(par, 3, 0)
    if 'cover' in me.color_attributes:
        k = np.empty(len(me.vertices) * 4, np.float32); me.color_attributes['cover'].data.foreach_get('color', k)
        c = np.sqrt(k.reshape(-1, 4)[vi, :3] * 1.15)
    if matrix is not None:
        w = np.array(matrix)
        p = p @ w[:3, :3].T + w[:3, 3]
        n = n @ w[:3, :3].T
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    return p.reshape(-1, 3, 3), n.reshape(-1, 3, 3), q.reshape(-1, 3, 2), c.reshape(-1, 3, 3), par.reshape(-1, 3, 3)[:, 0], area[poly]


def thin(ob_or_mesh, ratio):
    ob = bpy.data.objects.new('thin', ob_or_mesh.copy())
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = ratio
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    return me


def encode(soup, origin):
    """→ 去重後的頂點和索引，各欄位分開放，gzip 壓得比較小。"""
    p, n, uv, c, par, _ = soup
    if not len(p):
        return b'', dict(v=0, i=0)
    lo, hi = p.reshape(-1, 3).min(0), p.reshape(-1, 3).max(0)
    span = np.maximum(hi - lo, .01)
    qp = np.round((p - lo) / span * 65535).astype(np.uint16).reshape(-1, 3)
    qn = np.round(n * 127).astype(np.int8).reshape(-1, 3)
    sign = np.isin(par[:, 2], (7, 13, 14))   # uv 是絕對位置，不能平移
    shift = np.where(sign[:, None], 0, np.round(uv.mean(1)))
    qu = np.clip(np.round((uv - shift[:, None]) * UVS), -32767, 32767).astype(np.int16).reshape(-1, 2)
    qc = np.clip(np.round(c * 255), 0, 255).astype(np.uint8).reshape(-1, 3)
    qq = np.repeat(np.stack([par[:, 0] * 255, par[:, 1], par[:, 2]], 1).round().astype(np.uint8), 3, 0)
    row = np.concatenate([qp.view(np.uint8).reshape(-1, 6), qn.view(np.uint8).reshape(-1, 3), qu.view(np.uint8).reshape(-1, 4), qc, qq], 1)
    key = np.ascontiguousarray(row).view(np.dtype((np.void, row.shape[1]))).ravel()
    _, first, inv = np.unique(key, return_index=True, return_inverse=True)
    order = np.argsort(first); rank = np.empty_like(order); rank[order] = np.arange(len(order))
    first, idx = first[order], rank[inv.ravel()].astype(np.int64)
    bad = idx.reshape(-1, 3)
    idx = bad[(bad[:, 0] != bad[:, 1]) & (bad[:, 1] != bad[:, 2]) & (bad[:, 0] != bad[:, 2])].ravel()
    d = np.diff(idx, prepend=0)
    z = ((d << 1) ^ (d >> 63)).astype(np.uint32)
    v = len(first)
    cols = [z.view(np.uint8).reshape(-1, 4).T, qp[first].T.copy().view(np.uint8), qu[first].T.copy().view(np.uint8), qn[first].T, qc[first].T, qq[first].T]
    return b''.join(np.ascontiguousarray(a).tobytes() for a in cols), dict(v=v, i=len(idx), lo=[round(float(x), 4) for x in lo], span=[round(float(x), 5) for x in span])


def save(name, head, blobs):
    h = json.dumps(head, separators=(',', ':'), ensure_ascii=False).encode()
    data = np.uint32(len(h)).tobytes() + h + b''.join(blobs)
    path = os.path.join(OUT, name)
    with open(path, 'wb') as f:
        f.write(gzip.compress(data, 9, mtime=0))
    return os.path.getsize(path)


def base_z(land, x, y):
    return np.where(geo.rect_dist(x, y) == 0, 0, land.z(x, y))


def walk_maps(land, soup):
    """地面高度（1 公尺一點）和擋路的格子（0.5 公尺一格）。"""
    p, n, par = soup[0], soup[1], soup[4]
    W, H = NX * T, NY * T
    gx, gy = np.meshgrid(geo.X0 + np.arange(W + 1), geo.Y0 + np.arange(H + 1))
    base = base_z(land, gx.astype(float), np.minimum(gy, geo.Y1).astype(float)).astype(np.float32)
    height = base.copy()
    up = (n[:, :, 2].mean(1) > .6) & (par[:, 2] < 9)
    tri = p[up]
    size = np.maximum(np.ptp(tri[:, :, 0], 1), np.ptp(tri[:, :, 1], 1))
    for top in (1, 3, 8, 25, 200):
        low = {1: 0, 3: 1, 8: 3, 25: 8, 200: 25}[top]
        t = tri[(size > low) & (size <= top)]
        m = int(min(top, 60) / .45) + 1
        a, b = np.meshgrid(np.arange(m + 1) / m, np.arange(m + 1) / m)
        keep = a + b <= 1.0001
        a, b = a[keep], b[keep]
        for s in range(0, len(t), max(1, 3000000 // len(a))):
            q = t[s:s + max(1, 3000000 // len(a))]
            pts = (q[:, None, 0] * (1 - a - b)[None, :, None] + q[:, None, 1] * a[None, :, None] + q[:, None, 2] * b[None, :, None]).reshape(-1, 3)
            i, j = np.round(pts[:, 0] - geo.X0).astype(int), np.round(pts[:, 1] - geo.Y0).astype(int)
            ok = (i >= 0) & (j >= 0) & (i <= W) & (j <= H)
            i, j, z = i[ok], j[ok], pts[ok, 2]
            ok = (z > base[j, i] - .7) & (z < base[j, i] + .75)
            np.maximum.at(height, (j[ok], i[ok]), z[ok])
    a, b = landmarks.arch_uv(gx, gy); G = landmarks.GATE; deck = (np.abs(a) < 13) & (b > -7.4) & (b < G[1])   # 大牌樓的平台和坡道
    height[deck] = np.interp(b[deck], G[:2], G[2:])
    u, v = landmarks.to_uv(gx, gy); d = np.hypot(u - landmarks.pool.CU, v - landmarks.pool.CV)     # 九龍池廣場和凹下去的池底
    plaza = (np.hypot(u - landmarks.PC[0], v - landmarks.PC[1]) < 25) | (np.abs(v) < 27) & (u > 86) & (u < 100)
    height[plaza & (u > 86.9)] = landmarks.PLAZA; height[(np.abs(v) < 18.6) & (u > 85.9) & (u <= 86.9)] = landmarks.PLAZA + .46; height[(np.abs(v) < 18.6) & (u > 82.5) & (u <= 85.9)] = landmarks.PLAZA + .92; height[d < landmarks.pool.PIT - .5] = landmarks.PLAZA - landmarks.pool.DEEP
    solid = np.zeros((H * 2, W * 2), bool)
    q = p[(par[:, 2] != 9) & (par[:, 2] != 10)]
    mid = q.mean(1)
    i, j = np.clip(np.round(mid[:, 0] - geo.X0).astype(int), 0, W), np.clip(np.round(mid[:, 1] - geo.Y0).astype(int), 0, H)
    g = height[j, i]
    for h in (.45, .9, 1.45):
        c = (g + h)[:, None]
        d = q[:, :, 2] - c
        cut = (d.min(1) < 0) & (d.max(1) > 0)
        t, e = q[cut], d[cut]
        pts = np.full((len(t), 3, 2), np.nan, np.float32)
        for s in range(3):
            a, b = e[:, s], e[:, (s + 1) % 3]
            x = (a < 0) != (b < 0)
            f = np.where(x, a / np.where(x, a - b, 1), 0)[:, None]
            v = t[:, s, :2] + (t[:, (s + 1) % 3, :2] - t[:, s, :2]) * f
            pts[x, s] = v[x]
        order = np.argsort(np.isnan(pts[:, :, 0]), 1, kind='stable')
        a, b = pts[np.arange(len(t)), order[:, 0]], pts[np.arange(len(t)), order[:, 1]]
        ln = np.hypot(*(b - a).T)
        steps = np.ceil(np.nan_to_num(ln) / .2).astype(int) + 1
        r = np.repeat(np.arange(len(t)), steps)
        o = np.arange(len(r)) - np.repeat(np.cumsum(steps) - steps, steps)
        f = (o / np.maximum(steps[r] - 1, 1))[:, None]
        v = a[r] + (b[r] - a[r]) * f
        v = v[~np.isnan(v[:, 0])]
        i, j = ((v[:, 0] - geo.X0) * 2).astype(int), ((v[:, 1] - geo.Y0) * 2).astype(int)
        ok = (i >= 0) & (j >= 0) & (i < W * 2) & (j < H * 2)
        solid[j[ok], i[ok]] = True
    x, y = np.meshgrid(geo.X0 + (np.arange(W * 2) + .5) / 2, geo.Y0 + (np.arange(H * 2) + .5) / 2); u, v = landmarks.to_uv(x, y)
    solid[np.hypot(u - landmarks.pool.CU, v - landmarks.pool.CV) < landmarks.pool.PIT + .1] = True     # 池子不能騎下去
    return height, solid


def textures(images):
    def drawn(name):
        out = []
        for slot in ('t_', 'n_'):
            im = images[slot + name]; w, h = im.size
            a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)
            n = min(w, h); out.append(a[:n, :n, :3])
        return out
    surfaces.bake(LAYERS, drawn, OUT)


LEVEL = set()     # 騎樓裡的機車，地板是平的
MOVES = ('car', 'scooter', 'dock_bike')


def shape(p, size, slack=0):
    w, l = next(v for q, v in size.items() if p[0].startswith(q)); w, l = w - slack, l - slack
    if p[0].startswith('car'):
        l = 2.35 - slack
    if p[0].startswith('scooter'):
        w, l = .37 - slack, .94 - slack
    c, s = math.cos(math.radians(p[4])), math.sin(math.radians(p[4]))
    return [(p[1] + a * w * c - b * l * s, p[2] + a * w * s + b * l * c) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def cross(A, B):
    for P in (A, B):
        for i in (0, 1):
            u = (P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]); a, b = [q[0] * u[0] + q[1] * u[1] for q in A], [q[0] * u[0] + q[1] * u[1] for q in B]
            if max(a) <= min(b) or max(b) <= min(a):
                return False
    return True


def clashes(puts, size, keep=None):
    """找出互相穿過的車。給 keep 就照順序放，只留放得下的。"""
    grid, bad = {}, []
    for p in puts:
        if not p[0].startswith(MOVES):
            continue
        q = shape(p, size); i, j = int(p[1] // 5), int(p[2] // 5)
        hit = any(abs(p[3] - o[3]) < 2 and cross(q, r) for a in (-1, 0, 1) for b in (-1, 0, 1) for o, r in grid.get((i + a, j + b), ()))
        if hit:
            bad.append(p)
        if keep is None or not hit:
            grid.setdefault((i, j), []).append((p, q))
        if keep is not None and not hit:
            keep.append(p)
    return bad


def lane_edge(kind, half, oneway):
    """路中心往兩邊多寬是行車線。跟網頁 traffic.js 的 lane() 同一組數字。"""
    if kind == 'primary':
        return 4.3 if oneway else 6.5
    if kind in ('secondary', 'tertiary'):
        return 1.1 if oneway else half * .36 + 1.05
    return .9 if kind in ('residential', 'unclassified') and half >= 2.6 else 0


def in_lane(lines, size):
    grid = {}
    for kind, half, pts, t in lines:
        e = lane_edge(kind, half, t.get('oneway') == 'yes')
        for a, b in zip(pts, pts[1:]) if e else ():
            n = int(math.dist(a[:2], b[:2]) // 8) + 1
            for c in {(int((a[0] + (b[0] - a[0]) * i / n) // 8), int((a[1] + (b[1] - a[1]) * i / n) // 8)) for i in range(n + 1)}:
                grid.setdefault(c, []).append((a, b, e))

    def hit(p):
        q = shape(p, size); i, j = int(p[1] // 8), int(p[2] // 8)
        for a, b, e in (s for u in (-1, 0, 1) for v in (-1, 0, 1) for s in grid.get((i + u, j + v), ())):
            ln = math.dist(a[:2], b[:2])
            if ln < .01:
                continue
            nx, ny = -(b[1] - a[1]) / ln * e, (b[0] - a[0]) / ln * e
            if cross(q, [(a[0] + nx, a[1] + ny), (a[0] - nx, a[1] - ny), (b[0] - nx, b[1] - ny), (b[0] + nx, b[1] + ny)]):
                return True
        return False
    return hit


def park(puts, size, solid, lines):
    """老家手擺的車和站點單車先放，再來轎車、機車；疊到別台或卡進牆裡的就不放。"""
    own = lambda n: n == 'dock_bike' or '_' in n
    def free(p):
        q = np.array(shape(p, size, .3 if p[0].startswith('car') else .2)); g = np.linspace(0, 1, 9)
        a = q[0] + (q[1] - q[0]) * g[:, None, None] + (q[3] - q[0]) * g[None, :, None]
        i, j = ((a[..., 0] - geo.X0) * 2).astype(int), ((a[..., 1] - geo.Y0) * 2).astype(int)
        return not solid[np.clip(j, 0, solid.shape[0] - 1), np.clip(i, 0, solid.shape[1] - 1)].any()
    busy = in_lane(lines, size)
    cars = [p for p in puts if p[0].startswith(MOVES)]; rest = [p for p in puts if not p[0].startswith(MOVES) and not (p[0].startswith('person') and landmarks.in_gate(p[1], p[2]))]   # 路人不要站在門道裡
    cars = [p for p in cars if own(p[0]) or (not landmarks.in_gate(p[1], p[2]) and not busy(p) and free(p))]
    keep = []; clashes(sorted(cars, key=lambda p: (not own(p[0]), p[0] != 'dock_bike', not p[0].startswith('car'))), size, keep)
    return rest + keep


def slope(land, x, y):
    return [np.clip((base_z(land, x + a, y + b) - base_z(land, x - a, y - b)) / 2.4, -.3, .3) for a, b in ((1.2, 0), (0, 1.2))]


def grounded(p, land, height):
    """車頭車尾都要貼著地，差超過 20 公分的不放。"""
    if not p[0].startswith(('car', 'scooter')):
        return True
    a, r = math.radians(p[4]), 1.4 if p[0].startswith('car') else .6; x, y = np.array(p[1:3], float); gx, gy = (0, 0) if (p[1], p[2]) in LEVEL else map(float, slope(land, x, y))
    for f in (-r, 0, r):
        dx, dy = -math.sin(a) * f, math.cos(a) * f; u, v = x + dx - geo.X0, y + dy - geo.Y0; i, j = int(u), int(v); u -= i; v -= j
        if not (0 <= i < height.shape[1] - 1 and 0 <= j < height.shape[0] - 1):
            return False
        h = (height[j, i] * (1 - u) + height[j, i + 1] * u) * (1 - v) + (height[j + 1, i] * (1 - u) + height[j + 1, i + 1] * u) * v
        if abs(p[3] + gx * dx + gy * dy - h) > .2:
            return False
    return True


def clear_prop(p, solid):
    """路邊的箱子、花台不能卡在牆裡、車裡；門口的雜物本來就靠牆，不查。"""
    if (p[1], p[2]) not in detail.loose:
        return True
    i, j = int((p[1] - geo.X0) * 2), int((p[2] - geo.Y0) * 2); return not solid[j - 1:j + 2, i - 1:i + 2].any()


def run(land, lines, near, puts, trees, ball, mats, masks, extras, log):
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f != 'tex':
            os.remove(os.path.join(OUT, f))
    LAYERS.extend(['ground', 'asphalt', 'asphalt_crack', 'grass', *surfaces.SPECIAL])   # 網頁程式認得這幾層的順序
    full, mid, low, far = Soup(), Soup(), Soup(), Soup()

    def put_in(s, a, keep=None):
        if a is None:
            return
        k = slice(None) if keep is None else keep
        s.add(a[0][k], a[1][k], a[2][k], a[3][k], a[4][k], a[5][k])
    heavy = {}
    bpy.context.view_layer.update()
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        me, w = o.data, o.matrix_world
        name = o.name.split('__')[0].split('.')[0]
        if not len(me.polygons):
            continue
        if name in ('film_far', 'film_far_city', 'film_horizon'):
            a = read(me, w)
            keep = None
            if name == 'film_far_city':
                keep = np.repeat(np.random.default_rng(1).random(len(a[0]) // 10 + 1) < .45, 10)[:len(a[0])]
            put_in(far, a, keep)
            continue
        if name == 'film_ground':
            put_in(full, read(me, w)); put_in(mid, read(me, w))
            continue
        nt = sum(len(q.vertices) - 2 for q in me.polygons) if me.users < 3 else 0
        if nt > 25000 and not name.startswith(('film_', 'city', 'home', 'y')) or name == 'film_buddha' and nt > 12000 or name in ('buddha', 'pool_rock'):
            if me.name not in heavy:
                heavy[me.name] = [read(thin(me, min(1, q / nt))) for q in ((150000, 30000, 6000) if name.startswith('pool_') else (60000, 16000, 4000))]
            for s, a in zip((full, mid, low), heavy[me.name]):
                m = np.array(w)
                put_in(s, (a[0] @ m[:3, :3].T + m[:3, 3], *a[1:]))
            continue
        a = read(me, w)
        if name == 'film_wire':
            put_in(full, a)
            continue
        put_in(full, a)
        big = np.array(a[5])
        put_in(mid, a, big > (.10 if name in ('film_arches', 'film_buddha', 'palm') else .42))
        if name not in ('film_road', 'film_marks', 'film_station'):
            put_in(low, a, big > (1.0 if name in ('film_arches', 'film_buddha') else 11))
    log('objects')
    names = sorted({p[0] for p in puts} | {'lamp_park'})
    models = {}
    for n in names:
        me = bpy.data.meshes[n]
        if n.startswith('prop'):     # 遠一點只留大片的
            a = read(me); keep = a[5] > np.quantile(a[5], .6); models[n] = [a, tuple(x[keep] for x in a)]; continue
        models[n] = [read(thin(me, .3) if n.startswith('person') else me), read(thin(me, .12 if n.startswith('person') else .2))]
    log('模型', {n: [len(a[0]) for a in m] for n, m in models.items()})
    full.join(); mid.join(); far.join()
    # 最遠的地面：10 公尺一格，馬路用顏色帶過
    xs, ys = geo.xs[::2], geo.ys[::2]
    gx, gy = np.meshgrid(xs, ys)
    c = np.zeros((*gx.shape, 3)) + look_cover('city')
    for name in ('hill', 'school', 'farm', 'bare', 'park', 'grass', 'wood'):
        c[masks[name][::2, ::2]] = look_cover(name)
    h = land.h[::2, ::2] - .25
    h[geo.rect_dist(gx, gy) == 0] = -.3
    for kind, half, pts, _ in lines:
        if half > 2.9 and kind != 'steps':
            q = np.array(pts)
            i, j = np.round((q[:, 0] - geo.X0) / 10).astype(int), np.round((q[:, 1] - geo.Y0) / 10).astype(int)
            c[np.clip(j, 0, len(ys) - 1), np.clip(i, 0, len(xs) - 1)] = (.115, .115, .12)
    v = np.stack([gx, gy, h], 2)
    quad = lambda a: np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, 1:], a[1:, :-1]], 2).reshape(-1, 4, *a.shape[2:])
    q, cc = quad(v), quad(np.sqrt(c * 1.15))
    tri = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); tc = np.concatenate([cc[:, [0, 1, 2]], cc[:, [0, 2, 3]]])
    nr = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); nr /= np.linalg.norm(nr, axis=1, keepdims=True)
    low.add(tri, np.repeat(nr[:, None], 3, 1), tri[:, :, :2] / 4, tc, np.tile([.95, LAYERS.index('ground') + 1, 0], (len(tri), 1)), np.full(len(tri), 50.))
    low.join()
    log('三角形 近/中/遠/背景', *(len(s.a[0]) for s in (full, mid, low, far)))
    height, solid = walk_maps(land, full.a)
    starts = [s['start'][:2] for s in extras.stations]
    puts = [p for p in puts if p[0] == 'dock_bike' or p[0].startswith(('lamp', 'pole')) or (all(math.dist(p[1:3], s) > 6 for s in starts) and all(math.dist(p[1:3], s) > 3.4 for s in extras.exits))]  # 起騎的地方不能停車
    before = puts
    size = {'car': (.95, 2.2), 'scooter': (.35, .85), 'dock_bike': (.85, .2), 'person': (.25, .25), 'lamp': (.2, .2), 'pole': (.2, .2), 'prop': (.2, .2)}
    LEVEL.update((p[0], p[1]) for p in houses.scooters); was = len(puts); own = lambda p: '_' in p[0]
    puts = [p for p in puts if own(p) or grounded(p, land, height)]; log('高度不對剔除', was - len(puts))
    hung = [p for p in puts if p[0] == 'lamp_pole']; puts = [p for p in puts if p[0] != 'lamp_pole']; puts = park(puts, size, solid, lines); posts = {(int(p[1] // 2) + i, int(p[2] // 2) + j) for p in puts if p[0] in ('lamp', 'pole') for i in (-1, 0, 1) for j in (-1, 0, 1)}
    puts = [p for p in puts if not p[0].startswith('prop') or clear_prop(p, solid) and not ((p[1], p[2]) in detail.loose and (int(p[1] // 2), int(p[2] // 2)) in posts)]
    kept = {p[1:3] for p in puts if p[0] == 'pole'}; hung = [p for p in hung if p[1:3] in kept]; puts += hung; puts += lights.beside_paths(puts, lines, solid, geo.X0, geo.Y0, near, [*starts, *extras.exits]); log('路燈', {k: sum(p[0] == k for p in puts) for k in ('lamp', 'lamp_pole', 'lamp_park')})
    log('停車', was, '→', len(puts), '重疊', len(clashes(puts, size)), '（剔除前', len(clashes(before, size)), '）')
    for n, x, y, z, deg, s in puts:
        w, l = next(v for q, v in size.items() if n.startswith(q))
        u, v = np.meshgrid(np.arange(-w, w + .01, .24), np.arange(-l, l + .01, .24))
        c, d = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        i, j = ((x + u * c - v * d - geo.X0) * 2).astype(int), ((y + u * d + v * c - geo.Y0) * 2).astype(int)
        ok = (i >= 0) & (j >= 0) & (i < solid.shape[1]) & (j < solid.shape[0])
        solid[j[ok], i[ok]] = True
    log('可騎的格子')

    def tile_of(s):
        m = s.a[0].mean(1)
        i = np.clip(((m[:, 0] - geo.X0) // T).astype(int), 0, NX - 1); j = np.clip(((m[:, 1] - geo.Y0) // T).astype(int), 0, NY - 1)
        return j * NX + i
    kinds = sorted({t[0] for t in trees})
    tr = np.array([[kinds.index(t[0]), *t[1:]] for t in trees], np.float32)
    tr = np.concatenate([tr, np.array([[kinds.index('bush0') + 0, x, y, z, 2.2 * s, 0] for x, y, z, s in ball], np.float32)])
    ti = np.clip(((tr[:, 1] - geo.X0) // T).astype(int), 0, NX - 1) + NX * np.clip(((tr[:, 2] - geo.Y0) // T).astype(int), 0, NY - 1)
    sizes, tiles = [0, 0], {}
    for level, s in ((0, full), (1, mid)):
        t = tile_of(s); order = np.argsort(t, kind='stable'); cut = np.searchsorted(t[order], np.arange(NX * NY + 1))
        def one(n):
            sel = order[cut[n]:cut[n + 1]]
            i, j = n % NX, n // NX
            blob, head = encode([a[sel] for a in s.a], None)
            blobs = [blob]
            if level == 0:
                hh = height[j * T:(j + 1) * T + 1, i * T:(i + 1) * T + 1]
                z0 = float(hh.min())
                blobs += [np.round((hh - z0) * 100).astype(np.uint16).tobytes(), np.packbits(solid[j * 2 * T:(j + 1) * 2 * T, i * 2 * T:(i + 1) * 2 * T], bitorder='little').tobytes()]
                head['z0'] = z0
            return save(f'{level}_{i}_{j}.bin', head, blobs)
        with ThreadPoolExecutor(6) as pool:
            sizes[level] = sum(pool.map(one, range(NX * NY)))
        log('level', level, round(sizes[level] / 1e6, 1), 'MB')
    # 最遠的一層合成幾大塊，每個頂點記住自己是哪一塊，近處的細版出現時就藏起來
    t = tile_of(low); block = (t % NX) // 7 + 4 * (t // NX // 9)
    chunks = []
    for b in np.unique(block):
        sel = np.flatnonzero(block == b); sel = sel[np.argsort(t[sel], kind='stable')]
        a = [x[sel] for x in low.a]
        # 塊號塞進 uv：遠處不需要貼圖
        a[2] = np.stack([np.repeat((t[sel] % NX)[:, None], 3, 1), np.repeat((t[sel] // NX)[:, None], 3, 1)], 2) / UVS
        a[4] = a[4].copy(); a[4][:, 1] = 0
        a[4][a[4][:, 2] == 7, 2] = 3
        a = a[:2] + [a[2]] + a[3:]
        blob, head = encode_raw(a)
        sizes.append(save(f'2_{b}.bin', head, [blob])); chunks.append(int(b))
    blob, head = encode(far.a, None)
    sizes.append(save('far.bin', head, [blob]))
    order = np.argsort(ti, kind='stable'); tr = tr[order]
    cut = np.searchsorted(ti[order], np.arange(NX * NY + 1))
    save('trees.bin', dict(kinds=kinds, n=len(tr), cut=cut.tolist()), [np.round((tr[:, 1:4] - (geo.X0, geo.Y0, -40)).T * np.array([[20], [18], [200]])).astype(np.uint16).tobytes(), np.round(np.clip(tr[:, 4], 0, 3.9) * 64).astype(np.uint8).tobytes(), np.round(tr[:, 5] % 6.2832 * 40).astype(np.uint8).tobytes(), tr[:, 0].astype(np.uint8).tobytes()])
    textures(bpy.data.images)
    rows = [dict(n=t.get('name', ''), k=kind, w=round(half, 1), o=t.get('oneway') == 'yes', p=[[round(x, 1), round(y, 1), round(z, 2)] for x, y, z in pts]) for kind, half, pts, t in lines if kind != 'steps']
    json.dump(dict(version=int(time.time()), x0=geo.X0, y0=geo.Y0, nx=NX, ny=NY, tile=T, layers=LAYERS, far=chunks, roads=rows, stations=extras.stations, places=extras.places, rect=RECT, lights=lights.HOME),
              open(os.path.join(OUT, 'world.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    put = np.array([[names.index(p[0]), *p[1:]] for p in puts], np.float32)
    # 停著的車跟著路面傾斜：每往東、往北一公尺高多少
    tilt = np.zeros((len(put), 2), np.float32); on = np.array([p[0].startswith(MOVES) and not p[0].startswith('dock') and (p[1], p[2]) not in LEVEL for p in puts]); X, Y = put[on, 1].astype(float), put[on, 2].astype(float)
    tilt[on, 0], tilt[on, 1] = slope(land, X, Y)
    put = np.concatenate([put, tilt], 1)
    pt = np.clip(((put[:, 1] - geo.X0) // T).astype(int), 0, NX - 1) + NX * np.clip(((put[:, 2] - geo.Y0) // T).astype(int), 0, NY - 1)
    order = np.argsort(pt, kind='stable'); put = put[order]
    save('puts.bin', dict(kinds=names, n=len(put), cut=np.searchsorted(pt[order], np.arange(NX * NY + 1)).tolist()), [put[:, 1:].T.astype(np.float32).tobytes(), put[:, 0].astype(np.uint8).tobytes()])
    blobs, heads = [], {}
    for n, m in models.items():
        for q, a in zip(('', '~'), m):
            blob, head = encode(a, None); blobs.append(blob); heads[n + q] = head
    save('models.bin', heads, blobs)
    log('完成', 'MB', round(sum(sizes) / 1e6, 1), extras.stations)


def encode_raw(a):
    global UVS
    old, a4 = UVS, a[4]
    # 讓 encode 不去平移 uv
    fake = a4.copy(); fake[:, 2] = 7
    blob, head = encode([a[0], a[1], a[2], a[3], fake, a[5]], None)
    v = head['v']
    # 最後一欄是類別，沒有燈光差別的遠景統一當 0
    blob = blob[:-v] + bytes(v)
    return blob, head


def look_cover(name):
    import nature
    return np.array(nature.COVER[name])
