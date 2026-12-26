"""讓東西不要壓到路、不要懸空：房子輪廓讓開馬路、停車場照地形鋪、圍牆沿著路邊走。"""
import math

import numpy as np

import geo
from city import area, frame, half_plane, tidy

CARS = ('primary', 'secondary', 'tertiary', 'unclassified', 'residential', 'living_street', 'service')
cells, segs, ends = {}, [], []
tally = dict(cut=0, split=0, gone=0, infill=0)


def reach(kind, half):
    """路中心到可以蓋東西的地方。大馬路要多留人行道。"""
    return half + (2.45 if kind in ('primary', 'secondary') else .3)


def setup(lines):
    for n, (kind, half, pts, _) in enumerate(lines):
        if kind not in CARS:
            continue
        r = reach(kind, half)
        for a, b in zip(pts, pts[1:]):
            if math.dist(a[:2], b[:2]) < .05:
                continue
            i = len(segs); segs.append((*a[:2], *b[:2], r, n)); m = r + 1
            for x in range(int((min(a[0], b[0]) - m) // 10), int((max(a[0], b[0]) + m) // 10) + 1):
                for y in range(int((min(a[1], b[1]) - m) // 10), int((max(a[1], b[1]) + m) // 10) + 1):
                    cells.setdefault((x, y), []).append(i)
        ends.append((n, kind, pts[0][:2], pts[-1][:2]))


def depth(p, near):
    """每個點壓進路裡多深，還有是哪一段路。"""
    s = np.array([segs[i][:5] for i in near]); d = s[:, 2:4] - s[:, :2]
    v = p[:, None] - s[None, :, :2]; t = np.clip((v * d).sum(2) / (d * d).sum(1), 0, 1)
    e = s[None, :, 4] - np.hypot(*np.moveaxis(v - t[..., None] * d, 2, 0)); k = e.argmax(1)
    return e[np.arange(len(p)), k], k


def around(poly):
    x, y = [p[0] for p in poly], [p[1] for p in poly]
    return sorted({i for a in range(int(min(x) // 10), int(max(x) // 10) + 1) for b in range(int(min(y) // 10), int(max(y) // 10) + 1) for i in cells.get((a, b), ())})


def samples(poly):
    out = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        m = int(math.dist(a, b) / .6) + 1; out += [(a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m) for i in range(m)]
    x, y = [p[0] for p in poly], [p[1] for p in poly]
    gx, gy = np.meshgrid(np.arange(min(x), max(x), 1.2), np.arange(min(y), max(y), 1.2)); ok = geo.inside(poly, gx, gy)
    return np.array(out + list(zip(gx[ok], gy[ok])))


def cut(poly):
    """把壓到路的部分切掉；路從中間穿過去就分成兩棟。"""
    near = around(poly)
    if near:     # 開進房子裡就停的小路（車庫、機關入口）不切
        dead = {n for n, kind, a, b in ends if kind in ('service', 'living_street') and any(bool(geo.inside(poly, np.array(p[0]), np.array(p[1]))) for p in (a, b))} if len(near) else ()
        near = [i for i in near if segs[i][5] not in dead]
    if near:     # 離得遠的路段先丟掉
        x, y = np.mean(poly, 0); far = max(math.dist((x, y), p) for p in poly); s = np.array([segs[i][:5] for i in near]); d = s[:, 2:4] - s[:, :2]
        t = np.clip(((x - s[:, 0]) * d[:, 0] + (y - s[:, 1]) * d[:, 1]) / (d * d).sum(1), 0, 1); gap = np.hypot(x - s[:, 0] - t * d[:, 0], y - s[:, 1] - t * d[:, 1]) - s[:, 4]
        near = [i for i, g in zip(near, gap) if g < far]
    if not near:
        return [poly]
    todo, done, whole = [(poly, 0)], [], area(poly)
    while todo:
        p, n = todo.pop(); q = samples(p); e, k = depth(q, near); w = int(e.argmax())
        if e[w] < .12:
            done.append(p); continue
        if n > 9:
            continue
        x0, y0, x1, y1, r, _ = segs[near[k[w]]]; ln = math.hypot(x1 - x0, y1 - y0); nx, ny = -(y1 - y0) / ln, (x1 - x0) / ln; c = nx * x0 + ny * y0
        for s in (half_plane(p, nx, ny, c - r - .02), half_plane(p, -nx, -ny, -c - r - .02)):
            s = tidy(s)
            if len(s) > 2 and area(s) > 9:
                _, u0, u1, v0, v1 = frame(s)
                if min(u1 - u0, v1 - v0) > 2.4:
                    todo.append((s, n + 1))
    big = max((area(p) for p in done), default=0)
    done = [p for p in done if area(p) == big or area(p) > 40]
    if not done: tally['gone'] += 1
    elif len(done) > 1: tally['split'] += 1
    elif area(done[0]) < whole - .5: tally['cut'] += 1
    return done


def rings(found):
    return [p for r in found for q in [tidy(r)] if len(q) > 2 for p in ([q] if geo.rect_dist(*np.mean(q, 0)) == 0 else cut(q))]


def fit(poly):
    """補的街屋：小碰到就修掉，碰太多就不蓋。"""
    was = dict(tally); p = cut(poly); tally.update(was)
    if len(p) == 1 and area(p[0]) > .6 * area(poly):
        return p[0]
    tally['infill'] += 1


def push(p, extra=0.):
    """點在路上就推到路邊。"""
    for _ in range(12):
        near = cells.get((int(p[0] // 10), int(p[1] // 10)), ())
        if not near:
            break
        e, k = depth(np.array([p]), near)
        if e[0] + extra < .02:
            break
        x0, y0, x1, y1, r, _ = segs[near[k[0]]]; t = max(0, min(1, ((p[0] - x0) * (x1 - x0) + (p[1] - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2)))
        dx, dy = p[0] - x0 - (x1 - x0) * t, p[1] - y0 - (y1 - y0) * t; d = math.hypot(dx, dy) or 1e-6
        p = (p[0] + dx / d * (e[0] + extra), p[1] + dy / d * (e[0] + extra))
    return p


def blocked(p, q):
    a = np.linspace(p, q, 9); near = around([p, q])
    return bool(near) and bool((depth(a, near)[0] > .25).any())


def drape(k, land, ring, mat, up=.07):
    """沿著地形的三角形鋪，不會一邊懸空一邊埋住車。"""
    ring = tidy(ring); S = geo.STEP
    i0, i1 = int((min(p[0] for p in ring) - geo.X0) // S), int((max(p[0] for p in ring) - geo.X0) // S)
    j0, j1 = int((min(p[1] for p in ring) - geo.Y0) // S), int((max(p[1] for p in ring) - geo.Y0) // S)
    H, W = land.h.shape
    for j in range(max(j0, 0), min(j1, H - 2) + 1):
        for i in range(max(i0, 0), min(i1, W - 2) + 1):
            x, y = geo.X0 + i * S, geo.Y0 + j * S; h = land.h; a, b, c, d = (float(h[j, i]), float(h[j, i + 1]), float(h[j + 1, i + 1]), float(h[j + 1, i]))
            cell = half_plane(half_plane(half_plane(half_plane(ring, 1, 0, x + S), -1, 0, -x), 0, 1, y + S), 0, -1, -y) if ring else []
            if len(cell) < 3:
                continue
            for part, f in ((half_plane(cell, -1, 1, y - x), lambda u, v: a + (b - a) * u + (c - b) * v), (half_plane(cell, 1, -1, x - y), lambda u, v: a + (c - d) * u + (d - a) * v)):
                part = [p for n, p in enumerate(part) if math.dist(p, part[n - 1]) > .001]
                if len(part) > 2 and abs(area(part)) > .01:
                    surface(k, part, lambda p: f((p[0] - x) / S, (p[1] - y) / S) + up, mat)


def surface(k, poly, z, mat):
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    for t in tessellate_polygon([[Vector((*p, 0)) for p in poly]]):
        k.face([(*poly[i], z(poly[i])) for i in t], mat, (0, 0, 1))


def perimeter(k, land, ring, gap, mat, h=1.3, top=None):
    """圍牆沿著路邊走，有路穿過的地方留開口。"""
    room = 28 if mat == 'brick' else 15
    for a, b in zip(ring, ring[1:] + ring[:1]):
        n = max(1, round(math.dist(a, b) / 3)); row = [push((a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n), .15) for t in range(n + 1)]
        for p, q in zip(row, row[1:]):
            ln = math.dist(p, q)
            if ln < .2 or ln > 6 or min(math.dist(p, gap), math.dist(q, gap)) < room or blocked(p, q):
                continue
            wall(k, land, p, q, mat, h, top)


def gate_spot(x, y, deg, box, line):
    """校門沿著車道往裡退，退到整個門座都不壓到馬路。line 是車道方向，box 是門座在自己座標裡的範圍。"""
    t = math.radians(deg); c, s = math.cos(t), math.sin(t)
    for m in range(140):
        px, py = x + line[0] * m * .2, y + line[1] * m * .2
        pts = np.array([(px + u * c - v * s, py + u * s + v * c) for u in np.linspace(box[0], box[1], 7) for v in np.linspace(box[2], box[3], 3)])
        near = [i for i in around([tuple(p) for p in pts]) if segs[i][4] > 5]
        if not near or depth(pts, near)[0].max() < 0:
            return px, py
    raise AssertionError('校門放不下')


def side_fence(k, land, p, d, length, rail):
    """校門兩邊的矮磚牆加欄杆，跟著馬路轉彎。"""
    row = [push((p[0] + d[0] * t, p[1] + d[1] * t), .3) for t in np.arange(0, length + .1, 2.0)]
    for a, b in zip(row, row[1:]):
        if .2 < math.dist(a, b) < 5 and not blocked(a, b):
            wall(k, land, a, b, 'brick', 1.0, half=.2); rail(k, (*a, float(land.z(*a)) + 1.0), (*b, float(land.z(*b)) + 1.0), 'frame_dark', .9, .5, 2, .025)


def wall(k, land, p, q, mat, h, top=None, half=.1):
    z0, z1 = float(land.z(*p)), float(land.z(*q)); t0, t1 = (max(top, z0 + .4), max(top, z1 + .4)) if top else (z0 + h, z1 + h); ln = math.dist(p, q)
    nx, ny = -(q[1] - p[1]) / ln * half, (q[0] - p[0]) / ln * half
    for s in (-1, 1):
        k.face([(p[0] + nx * s, p[1] + ny * s, z0 - 2), (q[0] + nx * s, q[1] + ny * s, z1 - 2), (q[0] + nx * s, q[1] + ny * s, t1), (p[0] + nx * s, p[1] + ny * s, t0)], mat, (nx * s, ny * s, 0))
    k.face([(p[0] - nx, p[1] - ny, t0), (q[0] - nx, q[1] - ny, t1), (q[0] + nx, q[1] + ny, t1), (p[0] + nx, p[1] + ny, t0)], 'concrete_old', (0, 0, 1))
