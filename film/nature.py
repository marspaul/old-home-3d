import math
import random

import bpy
import numpy as np
from mathutils import Vector

from geo import GX, GY, RECT, X0, X1, Y0, Y1, dem, GROUND0, rect_dist, smooth, stamp, xs, ys

RES = 2.0


class Occupied:
    """2 公尺格子，記錄房子和路占到的地方。"""
    def __init__(self):
        self.m = np.zeros((int((Y1 - Y0) / RES), int((X1 - X0) / RES)), bool)
        self.disc(((RECT[0] + RECT[1]) / 2, (RECT[2] + RECT[3]) / 2), 0)
        self.m[int((RECT[2] - 4 - Y0) / RES):int((RECT[3] + 4 - Y0) / RES), int((RECT[0] - 4 - X0) / RES):int((RECT[1] + 4 - X0) / RES)] = True

    def disc(self, p, r):
        i0, i1 = int((p[0] - r - X0) / RES), int((p[0] + r - X0) / RES) + 1
        j0, j1 = int((p[1] - r - Y0) / RES), int((p[1] + r - Y0) / RES) + 1
        if i0 < 0 or j0 < 0 or i1 > self.m.shape[1] or j1 > self.m.shape[0]:
            return
        x, y = np.meshgrid(X0 + (np.arange(i0, i1) + .5) * RES, Y0 + (np.arange(j0, j1) + .5) * RES)
        self.m[j0:j1, i0:i1] |= np.hypot(x - p[0], y - p[1]) < r

    def poly(self, poly, pad=1.5):
        from geo import inside
        px, py = [p[0] for p in poly], [p[1] for p in poly]
        i0, i1 = max(0, int((min(px) - X0) / RES)), min(self.m.shape[1], int((max(px) - X0) / RES) + 1)
        j0, j1 = max(0, int((min(py) - Y0) / RES)), min(self.m.shape[0], int((max(py) - Y0) / RES) + 1)
        if i1 <= i0 or j1 <= j0:
            return
        x, y = np.meshgrid(X0 + (np.arange(i0, i1) + .5) * RES, Y0 + (np.arange(j0, j1) + .5) * RES)
        self.m[j0:j1, i0:i1] |= inside(poly, x, y)
        for a, b in zip(poly, poly[1:] + poly[:1]):
            n = int(math.dist(a, b) / 2) + 1
            for t in range(n):
                self.disc((a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n), pad)

    def at(self, x, y):
        i = np.clip(((x - X0) / RES).astype(int), 0, self.m.shape[1] - 1)
        j = np.clip(((y - Y0) / RES).astype(int), 0, self.m.shape[0] - 1)
        return self.m[j, i]


def tree_mesh(name, seed, mats, height, spread, clumps, leaves, leaf):
    rnd = random.Random(seed)
    v, f, mi = [], [], []

    def tube(p, q, r0, r1, n=6):
        p, q = Vector(p), Vector(q)
        d = (q - p).normalized()
        a = d.cross(Vector((.3, .9, .1))).normalized()
        b = d.cross(a)
        o = len(v)
        for c, r in ((p, r0), (q, r1)):
            v.extend(tuple(c + (a * math.cos(i * 6.283 / n) + b * math.sin(i * 6.283 / n)) * r) for i in range(n))
        for i in range(n):
            f.append((o + i, o + (i + 1) % n, o + n + (i + 1) % n, o + n + i)); mi.append(0)
    fork = height * .38
    tube((0, 0, -1), (0, 0, fork), .04 * height * .6, .03 * height * .6)
    rng = np.random.default_rng(seed)
    centres = []
    for i in range(clumps):
        a, r = i * 2.4 + rnd.uniform(-.4, .4), spread * math.sqrt((i + .5) / clumps)
        top = height * (1 - .34 * (r / spread) ** 2) - rnd.uniform(0, height * .22)
        c = Vector((r * math.cos(a), r * math.sin(a), max(top - spread * .3, height * .3)))
        if i % 2 == 0:
            tube((0, 0, fork), c, .012 * height, .003 * height, 4)
        centres.append((*c, spread * rnd.uniform(.24, .40)))
    n = clumps * leaves
    c = np.repeat(np.array(centres), leaves, 0)
    unit = lambda a: a / np.linalg.norm(a, axis=1, keepdims=True)
    d = unit(rng.normal((0, 0, .25), 1, (n, 3)))
    p = c[:, :3] + d * (1, 1, .72) * (c[:, 3] * rng.uniform(.62, 1.10, n))[:, None]
    q = unit(d + np.stack([rng.uniform(-.8, .8, n), rng.uniform(-.8, .8, n), rng.uniform(-.3, .9, n)], 1))
    t = unit(np.cross(q, rng.uniform(-1, 1, (n, 3))))
    s = np.cross(q, t)
    w, h = (leaf * rng.uniform(.35, .6, n))[:, None], (leaf * rng.uniform(.9, 1.5, n))[:, None]
    o = len(v)
    quad = np.stack([p - s * w * .5, p + t * h * .5 - q * h * .12, p + s * w * .5, p - t * h * .5 - q * h * .06], 1)
    v += quad.reshape(-1, 3).tolist()
    f += (np.arange(n * 4).reshape(-1, 4) + o).tolist()
    mi += [1] * n
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', mi)
    me.update()
    return me


def scatter(name, mesh, pts):
    """每棵樹一個小三角形，用面實例化：面積決定大小，方向決定轉向。"""
    pts = np.asarray(pts)
    n = len(pts)
    if not n:
        return
    a = pts[:, 4, None] + np.array([0, 2.0944, 4.18879])
    r = pts[:, 3, None] * math.sqrt(4 / (3 * math.sqrt(3)))
    v = np.stack([pts[:, 0, None] + r * np.cos(a), pts[:, 1, None] + r * np.sin(a), np.repeat(pts[:, 2, None], 3, 1)], 2).reshape(-1, 3)
    me = bpy.data.meshes.new('spots_' + name)
    me.from_pydata(v.tolist(), [], np.arange(n * 3).reshape(-1, 3).tolist())
    holder = bpy.data.objects.new('spots_' + name, me)
    child = bpy.data.objects.new('tree_' + name, mesh)
    for o in (holder, child):
        bpy.context.scene.collection.objects.link(o)
    child.parent = holder
    holder.instance_type, holder.use_instance_faces_scale = 'FACES', True
    holder.show_instancer_for_render = False


def forest(land, occ, masks, roads, mats):
    rng = np.random.default_rng(5)
    # 高、寬、葉團數、每團葉數、葉長
    shapes = ((10, 4.2, 34, 420, .30), (12, 4.9, 40, 420, .32), (8.5, 3.6, 28, 420, .28), (11.5, 3.0, 30, 400, .26), (7, 3.2, 26, 400, .28), (9, 4.6, 24, 520, .24), (13, 4.0, 44, 380, .30))
    kinds = [tree_mesh(f'broad{i}', 20 + i, (mats['bark'], mats['foliage']), *a) for i, a in enumerate(shapes)]
    step = 5.0
    gx, gy = np.meshgrid(np.arange(X0 + 10, X1 - 10, step), np.arange(Y0 + 10, Y1 - 10, step))
    x, y = (gx + rng.uniform(-2.2, 2.2, gx.shape)).ravel(), (gy + rng.uniform(-2.2, 2.2, gx.shape)).ravel()
    i, j = ((x - X0) / 5 + .5).astype(int), ((y - Y0) / 5 + .5).astype(int)
    p = np.where(masks['wood'][j, i], .97, np.where(masks['park'][j, i], .22, np.where(masks['open'][j, i], 0, np.where(masks['school'][j, i], .15, np.where(masks['hill'][j, i], .35, .05)))))
    keep = (rng.random(x.shape) < p) & ~occ.at(x, y)
    x, y = x[keep], y[keep]
    wild = masks['wood'][j[keep], i[keep]]
    size = np.where(wild, rng.uniform(.75, 1.3, x.shape), rng.uniform(.5, .85, x.shape))
    row = []
    for kind, half, pts, _ in roads:
        if kind in ('primary', 'secondary', 'tertiary'):
            for a, b in zip(pts[1::4], pts[2::4]):
                ln = math.dist(a[:2], b[:2]) or 1
                nx, ny = -(b[1] - a[1]) / ln, (b[0] - a[0]) / ln
                for sg in (-1, 1):
                    if rng.random() < .45:
                        row.append((a[0] + sg * nx * (half + 2), a[1] + sg * ny * (half + 2), rng.uniform(.42, .68)))
    row = np.array(row)
    free = ~occ.at(row[:, 0], row[:, 1])
    row = row[free]
    x, y, size = np.concatenate([x, row[:, 0]]), np.concatenate([y, row[:, 1]]), np.concatenate([size, row[:, 2]])
    pts = np.stack([x, y, land.z(x, y) - .2, size, rng.uniform(0, 6.283, x.shape)], 1)
    which = rng.integers(0, len(kinds), len(pts))
    for n, me in enumerate(kinds):
        scatter(f'broad{n}', me, pts[which == n])
    # 灌木：樹林邊、公園、校園、空地
    bushes = [tree_mesh(f'bush{i}', 60 + i, (mats['bark'], mats['foliage']), h, w, c, 260, .16) for i, (h, w, c) in enumerate(((1.5, 1.1, 12), (1.0, 1.3, 12), (2.2, 1.2, 14)))]
    step = 3.6
    gx, gy = np.meshgrid(np.arange(X0 + 10, X1 - 10, step), np.arange(Y0 + 10, Y1 - 10, step))
    x, y = (gx + rng.uniform(-1.6, 1.6, gx.shape)).ravel(), (gy + rng.uniform(-1.6, 1.6, gx.shape)).ravel()
    i, j = ((x - X0) / 5 + .5).astype(int), ((y - Y0) / 5 + .5).astype(int)
    p = np.where(masks['open'][j, i], 0, np.where(masks['wood'][j, i], .30, np.where(masks['park'][j, i], .12, np.where(masks['school'][j, i], .07, np.where(masks['hill'][j, i], .30, .02)))))
    keep = (rng.random(x.shape) < p) & ~occ.at(x, y)
    x, y = x[keep], y[keep]
    low = np.stack([x, y, land.z(x, y) - .1, rng.uniform(.6, 1.3, x.shape), rng.uniform(0, 6.283, x.shape)], 1)
    which = rng.integers(0, 3, len(low))
    for n, me in enumerate(bushes):
        scatter(f'bush{n}', me, low[which == n])
    return len(pts), len(low)


def place_bush(mats, spots):
    """大佛石階兩側修成圓球的樹。"""
    me = tree_mesh('ball_tree', 90, (mats['bark'], mats['foliage']), 3.6, 1.9, 26, 700, .22)
    for x, y, z, s in spots:
        ob = bpy.data.objects.new('ball_tree', me)
        ob.location, ob.scale = (x, y, z), (s, s, s)
        bpy.context.scene.collection.objects.link(ob)


def grid_mesh(name, x, y, z, colour, mat, skip=None):
    h, w = z.shape
    v = np.stack([x, y, z], 2).reshape(-1, 3)
    i = np.arange((h - 1) * w).reshape(h - 1, w)[:, :-1].ravel()
    f = np.stack([i, i + 1, i + w + 1, i + w], 1)
    if skip is not None:
        f = f[~skip.reshape(-1)[f].all(1)]
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel())
    me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel().astype(np.int32))
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 4, dtype=np.int32))
    at = me.color_attributes.new('cover', 'FLOAT_COLOR', 'POINT')
    at.data.foreach_set('color', np.concatenate([colour, np.ones((*z.shape, 1))], 2).astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
    me.materials.append(mat)
    me.update(calc_edges=True)
    me.validate()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)


COVER = {'city': (.17, .165, .155), 'hill': (.10, .125, .045), 'school': (.20, .19, .16), 'wood': (.045, .06, .022), 'park': (.11, .16, .045), 'grass': (.13, .19, .05), 'farm': (.16, .19, .07), 'bare': (.30, .25, .18)}


def ground(land, masks, mat):
    c = np.zeros((*GX.shape, 3)) + COVER['city']
    for name in ('hill', 'school', 'farm', 'bare', 'park', 'grass', 'wood'):
        c[masks[name]] = COVER[name]
    grid_mesh('film_ground', GX, GY, land.h, c, mat)


def far(land, mat, mats):
    """外圍：公開高程做的遠山和平原，加上隨機的遠處房子。只當背景。"""
    step = 80
    x, y = np.meshgrid(np.arange(-9000, 9001, step), np.arange(-11000, 9001, step))
    h = dem(x, y, 11) - GROUND0
    inner = (x > X0 + 60) & (x < X1 - 60) & (y > Y0 + 60) & (y < Y1 - 60)
    h = np.where(h < 12, h * .5, h) - 1.0
    edge = np.maximum(np.maximum(X0 - x, x - X1), np.maximum(Y0 - y, y - Y1))
    near = land.z(x, y)
    h = np.where(inner, near - 12, near + (h - near) * smooth(edge, 0, 500) - 1.5)
    green = smooth(h, 14, 40)[..., None]
    rng = np.random.default_rng(3)
    patch = rng.random(x.shape)[..., None]
    flat = np.array(COVER['city']) * (.75 + .4 * patch) * (patch < .6) + np.array(COVER['farm']) * (patch >= .6)
    grid_mesh('film_far', x, y, h, flat * (1 - green) + np.array(COVER['wood']) * 1.5 * green, mat)
    n = 26000
    px, py = rng.uniform(-4200, 4200, n), rng.uniform(-5200, 4000, n)
    out = ~((px > X0 - 10) & (px < X1 + 10) & (py > Y0 - 10) & (py < Y1 + 10))
    px, py = px[out], py[out]
    i, j = ((px + 9000) / step).astype(int), ((py + 11000) / step).astype(int)
    low = h[j, i] < 14
    px, py, pz = px[low], py[low], h[j, i][low]
    n = len(px)
    w, d = rng.uniform(5, 14, n), rng.uniform(9, 24, n)
    t = rng.uniform(4, 15, n) + (rng.random(n) < .03) * rng.uniform(12, 34, n)
    a = rng.integers(0, 2, n) * math.pi / 2 + rng.normal(.2, .15, n)
    cx, cy = np.array([-1, 1, 1, -1]) / 2, np.array([-1, -1, 1, 1]) / 2
    bx, by = w[:, None] * cx, d[:, None] * cy
    qx, qy = px[:, None] + bx * np.cos(a)[:, None] - by * np.sin(a)[:, None], py[:, None] + bx * np.sin(a)[:, None] + by * np.cos(a)[:, None]
    v = np.concatenate([np.stack([qx, qy, np.repeat(pz[:, None] - 4, 4, 1)], 2), np.stack([qx, qy, np.repeat((pz + t)[:, None], 4, 1)], 2)], 1).reshape(-1, 3)
    f = (np.arange(n)[:, None, None] * 8 + np.array([(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)])).reshape(-1, 4)
    me = bpy.data.meshes.new('film_far_city')
    me.from_pydata(v.tolist(), [], f.tolist())
    names = ['plaster_white', 'tile_grey', 'concrete_light', 'plaster_cream', 'sheet_white', 'metal_grey', 'sheet_green', 'sheet_blue', 'sheet_red']
    for m in names:
        me.materials.append(mats[m])
    wall, roof = rng.integers(0, 5, n), rng.integers(2, 9, n)
    me.polygons.foreach_set('material_index', np.stack([wall] * 4 + [roof], 1).ravel().astype(np.int32))
    ob = bpy.data.objects.new('film_far_city', me)
    bpy.context.scene.collection.objects.link(ob)
    # 到地平線的大圓盤
    a = np.linspace(0, 2 * math.pi, 97)[:-1]
    me = bpy.data.meshes.new('film_horizon')
    r = np.array([0, 9000, 20000, 60000])[:, None]
    ring = np.stack([(r * np.cos(a)).ravel(), (r * np.sin(a)).ravel(), np.repeat([-30, -30, -30, -90], 96)], 1)
    me.from_pydata(ring.tolist(), [], [(i * 96 + j, i * 96 + (j + 1) % 96, (i + 1) * 96 + (j + 1) % 96, (i + 1) * 96 + j) for i in (1, 2) for j in range(96)])
    me.materials.append(mats['lot'])
    ob = bpy.data.objects.new('film_horizon', me)
    bpy.context.scene.collection.objects.link(ob)
