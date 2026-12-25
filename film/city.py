"""地圖輪廓長出來的街區。輪廓是真的；沒標樓層的，樓高、外牆、屋頂加蓋都是估的。"""
import math
import random

import numpy as np

from geo import RECT, inside

MINE = {1272641026, 1328723382, 1441573646, 161777466, 1054287142, 1054287144, 1054287145, 1054287146, 1054287147}  # 大佛園區和牌樓另外做
WALLS = ['plaster_white'] * 4 + ['tile_white'] * 5 + ['plaster_cream'] * 3 + ['tile_grey'] * 3 + ['plaster_grey'] * 3 + ['concrete_light'] * 3 + ['concrete_old'] * 2 + ['plaster_tan', 'tile_brown', 'plaster_pink', 'plaster_yellow', 'tile_red']
SHEETS = ['sheet_green'] * 3 + ['sheet_blue'] * 3 + ['metal_grey'] * 4 + ['sheet_red'] * 3 + ['metal_cream'] * 2 + ['sheet_white'] * 3
FLOOR = 3.2


def half_plane(poly, nx, ny, d):
    """保留 n·p <= d 的一側。"""
    out = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        da, db = a[0] * nx + a[1] * ny - d, b[0] * nx + b[1] * ny - d
        if da <= 0:
            out.append(a)
        if (da < 0) != (db < 0) and da != db:
            t = da / (da - db)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def area(poly):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])) / 2


def tidy(poly):
    out = []
    for p in poly:
        if not out or math.dist(p, out[-1]) > .15:
            out.append(p)
    if len(out) > 1 and math.dist(out[0], out[-1]) <= .15:
        out.pop()
    return out[::-1] if len(out) > 2 and area(out) < 0 else out


def frame(poly):
    """最長邊方向的外框：角度、長、寬、最小值。"""
    a, b = max(zip(poly, poly[1:] + poly[:1]), key=lambda s: math.dist(*s))
    t = math.atan2(b[1] - a[1], b[0] - a[0])
    c, s = math.cos(t), math.sin(t)
    u, v = [p[0] * c + p[1] * s for p in poly], [-p[0] * s + p[1] * c for p in poly]
    return t, min(u), max(u), min(v), max(v)


def split_row(poly, rnd):
    """長條的連棟街屋切成一間一間，寬約 4.5 公尺。"""
    t, u0, u1, v0, v1 = frame(poly)
    a, b = (u1 - u0, v1 - v0)
    if a < b:
        t, u0, u1, a, b = t + math.pi / 2, v0, v1, b, a
    if a < 9.5 or b > 26 or area(poly) < 70 or area(poly) < .72 * a * b:
        return [poly]
    n = max(2, round(a / 4.7))
    c, s = math.cos(t), math.sin(t)
    cuts = [u0 + a * i / n + (rnd.uniform(-.3, .3) if 0 < i < n else 0) for i in range(n + 1)]
    out = []
    for lo, hi in zip(cuts, cuts[1:]):
        p = tidy(half_plane(half_plane(poly, c, s, hi), -c, -s, -lo))
        if len(p) > 2 and area(p) > 8:
            out.append(p)
    return out


def tank(k, x, y, z, rnd):
    r = rnd.uniform(.5, .7)
    for i in range(3):
        a = i * 2.1
        k.tube((x + r * .8 * math.cos(a), y + r * .8 * math.sin(a), z), (x + r * .8 * math.cos(a), y + r * .8 * math.sin(a), z + .8), .04, 'rust', 4)
    k.tube((x, y, z + .8), (x, y, z + 2.1), r, 'steel', 14, True)
    k.tube((x, y, z + 2.1), (x, y, z + 2.4), r, 'steel', 14, False, .1)


def windows(k, a, b, z, floors, rnd, rate, wide):
    ln = math.dist(a, b)
    if ln < 1.8:
        return
    dx, dy = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln
    nx, ny = dy, -dx
    n = max(1, round(ln / wide))
    g = ln / n
    w = min(g * .62, 1.9)
    frame_mat, bars = rnd.choice(['frame_white', 'frame_white', 'frame_beige', 'frame_dark']), rnd.random() < .45

    def quad(s0, s1, z0, z1, out, mat):
        k.face([(a[0] + dx * s + nx * out, a[1] + dy * s + ny * out, h) for s, h in ((s0, z0), (s1, z0), (s1, z1), (s0, z1))], mat, (nx, ny, 0))
    for f in range(1, floors):
        base = z + .4 + FLOOR * f
        for j in range(n):
            if rnd.random() > rate:
                continue
            c = g * (j + .5)
            quad(c - w / 2 - .06, c + w / 2 + .06, base + .75, base + 2.3, .03, frame_mat)
            for sg in (0, 1):
                quad(c - w / 2 + sg * w / 2 + .02, c - w / 2 + (sg + 1) * w / 2 - .02, base + .82, base + 2.23, .05, rnd.choice(['glass', 'glass_lit_a', 'glass_lit_b']))
            if bars and rnd.random() < .5:
                p = lambda s, o, h: (a[0] + dx * s + nx * o, a[1] + dy * s + ny * o, h)
                s0, s1, zb = c - w / 2 - .1, c + w / 2 + .1, base + 2.4
                k.face([p(s0, .02, zb + .1), p(s1, .02, zb + .1), p(s1, .7, zb - .1), p(s0, .7, zb - .1)], rnd.choice(['metal_cream', 'metal_green', 'sheet_white', 'metal_grey']), (0, 0, 1))
            elif rnd.random() < .22:
                s0 = c + w / 2 + .1
                p = lambda s, o, h: (a[0] + dx * s + nx * o, a[1] + dy * s + ny * o, h)
                z0, z1 = base + .6, base + 1.15
                q = [p(s0, .45, z0), p(s0 + .75, .45, z0), p(s0 + .75, .45, z1), p(s0, .45, z1)]
                k.face(q, 'plaster_white', (nx, ny, 0))
                k.face([p(s0, 0, z1), p(s0 + .75, 0, z1), p(s0 + .75, .45, z1), p(s0, .45, z1)], 'plaster_white', (0, 0, 1))
                for s, sg in ((s0, -1), (s0 + .75, 1)):
                    k.face([p(s, 0, z0), p(s, .45, z0), p(s, .45, z1), p(s, 0, z1)], 'plaster_white', (dx * sg, dy * sg, 0))


def shed(k, poly, z, rnd):
    """屋頂鐵皮加蓋。"""
    t, u0, u1, v0, v1 = frame(poly)
    c, s = math.cos(t), math.sin(t)
    m = .35
    if min(u1 - u0, v1 - v0) < 2.6:
        return False
    v1 = v0 + (v1 - v0) * rnd.uniform(.5, 1)
    h0, h1 = rnd.uniform(2.3, 2.7), rnd.uniform(2.9, 3.6)
    P = lambda u, v, h: (u * c - v * s, u * s + v * c, z + h)
    wall, roof = rnd.choice(SHEETS + ['metal_cream', 'sheet_white']), rnd.choice(SHEETS)
    u0, u1, v0, v1 = u0 + m, u1 - m, v0 + m, v1 - m
    if v1 - v0 < 1.5 or not all(inside(poly, np.array(P(u, v, 0)[0]), np.array(P(u, v, 0)[1])) for u in (u0, u1) for v in (v0, v1)):
        return False
    k.face([P(u0, v0, 0), P(u1, v0, 0), P(u1, v0, h0), P(u0, v0, h0)], wall, (s, -c, 0))
    k.face([P(u0, v1, 0), P(u1, v1, 0), P(u1, v1, h1), P(u0, v1, h1)], wall, (-s, c, 0))
    k.face([P(u0, v0, 0), P(u0, v1, 0), P(u0, v1, h1), P(u0, v0, h0)], wall, (-c, -s, 0))
    k.face([P(u1, v0, 0), P(u1, v1, 0), P(u1, v1, h1), P(u1, v0, h0)], wall, (c, s, 0))
    e = .3
    k.face([P(u0 - e, v0 - e, h0), P(u1 + e, v0 - e, h0), P(u1 + e, v1 + e, h1 + .05), P(u0 - e, v1 + e, h1 + .05)], roof, (0, 0, 1))
    return True


def gable(k, poly, z, mat, rise):
    t, u0, u1, v0, v1 = frame(poly)
    if u1 - u0 < v1 - v0:
        t, u0, u1, v0, v1 = t + math.pi / 2, v0, v1, -u1, -u0
    c, s = math.cos(t), math.sin(t)
    P = lambda u, v, h: (u * c - v * s, u * s + v * c, z + h)
    vm, e = (v0 + v1) / 2, .5
    k.face([P(u0 - e, v0 - e, -.2), P(u1 + e, v0 - e, -.2), P(u1 + e, vm, rise), P(u0 - e, vm, rise)], mat, (0, 0, 1))
    k.face([P(u0 - e, vm, rise), P(u1 + e, vm, rise), P(u1 + e, v1 + e, -.2), P(u0 - e, v1 + e, -.2)], mat, (0, 0, 1))
    for u, sg in ((u0, -1), (u1, 1)):
        k.face([P(u, v0, 0), P(u, v1, 0), P(u, vm, rise)], 'plaster_white', (c * sg, s * sg, 0))


def house(k, poly, z0, zmin, h, floors, wall, rnd, front, rate=.62, roof='flat'):
    top = z0 + h
    for a, b in zip(poly, poly[1:] + poly[:1]):
        n = (b[1] - a[1], a[0] - b[0], 0)
        ln = math.dist(a, b)
        k.face([(*a, zmin - 1), (*b, zmin - 1), (*b, top), (*a, top)], wall, n)
        face_road = front(((a[0] + b[0]) / 2 + n[0] / ln * 5, (a[1] + b[1]) / 2 + n[1] / ln * 5))
        windows(k, a, b, z0, floors, rnd, .93 if face_road else rate, rnd.uniform(2.2, 3.2))
        if face_road and ln > 2.5:
            q = lambda s, o, hh: (a[0] + (b[0] - a[0]) * s / ln + n[0] / ln * o, a[1] + (b[1] - a[1]) * s / ln + n[1] / ln * o, z0 + hh)
            for j in range(max(1, round(ln / 4.6))):
                g = ln / max(1, round(ln / 4.6))
                k.face([q(g * j + .25, .04, .05), q(g * (j + 1) - .25, .04, .05), q(g * (j + 1) - .25, .04, 2.8), q(g * j + .25, .04, 2.8)], rnd.choice(['shutter', 'shutter', 'shutter_dark', 'glass_shop', 'interior']), n)
                if rnd.random() < .5:
                    m = rnd.choice(['sign_red', 'sign_navy', 'sign_green', 'sign_yellow', 'sign_white', 'sign_orange', 'sign_cream', 'sign_teal'])
                    k.face([q(g * j + .2, .14, 3.0), q(g * (j + 1) - .2, .14, 3.0), q(g * (j + 1) - .2, .14, 3.8), q(g * j + .2, .14, 3.8)], m, n)
            m = rnd.choice(SHEETS)
            k.face([q(.05, 0, 3.0), q(ln - .05, 0, 3.0), q(ln - .05, 1.3, 2.75), q(.05, 1.3, 2.75)], m, (0, 0, 1))
    if roof == 'temple':
        gable(k, poly, top, 'roof_temple', 2.4)
        return
    if roof == 'gable':
        gable(k, poly, top, rnd.choice(['roof_tile'] * 2 + SHEETS), 1.6)
        return
    k.flat_poly(poly, top, rnd.choice(['roof_old', 'roof_old', 'concrete_dark', 'concrete_old', 'roof_green']))
    p = rnd.uniform(.5, 1.1)
    cx, cy = sum(q[0] for q in poly) / len(poly), sum(q[1] for q in poly) / len(poly)
    size = area(poly)
    for a, b in zip(poly, poly[1:] + poly[:1]):
        ln = math.dist(a, b)
        nx, ny = (b[1] - a[1]) / ln * .15, (a[0] - b[0]) / ln * .15
        i0, i1 = (a[0] - nx, a[1] - ny), (b[0] - nx, b[1] - ny)
        k.face([(*a, top), (*b, top), (*b, top + p), (*a, top + p)], wall, (nx, ny, 0))
        k.face([(*i0, top), (*i1, top), (*i1, top + p), (*i0, top + p)], wall, (-nx, -ny, 0))
        k.face([(*a, top + p), (*b, top + p), (*i1, top + p), (*i0, top + p)], 'concrete_old', (0, 0, 1))
    if size < 14:
        return
    if size < 420 and rnd.random() < .5:
        covered = shed(k, poly, top, rnd)
        if rnd.random() < .5 and inside(poly, np.array(cx), np.array(cy)):
            tank(k, cx, cy, top + (2.6 if covered else 0), rnd)
    else:
        with k.at(cx, cy, top, math.degrees(frame(poly)[0])):
            w = min(2.6, math.sqrt(size) * .3)
            k.box(-w / 2, w / 2, -w * .7, w * .7, 0, 2.5, wall, 'b')
            k.box(-w / 2 - .2, w / 2 + .2, -w * .7 - .2, w * .7 + .2, 2.5, 2.65, 'concrete_old')
            k.box(w / 2, w / 2 + .03, -.45, .45, .1, 2.0, 'teal_dark')
        for _ in range(1 + (size > 150) + (size > 500)):
            r = math.sqrt(size) * .28
            x, y = cx + rnd.uniform(-r, r), cy + rnd.uniform(-r, r)
            if inside(poly, np.array(x), np.array(y)):
                tank(k, x, y, top, rnd)


def pick(t, size, rnd):
    kind = t.get('building')
    try:
        return max(1, int(float(t['building:levels'])))
    except (KeyError, ValueError):
        pass
    if kind in ('apartments', 'dormitory'): return rnd.choice([5, 6, 7, 9, 12]) if size > 250 else 5
    if kind in ('school', 'university', 'hospital', 'office'): return rnd.choice([3, 4, 4, 5]) if size > 180 else 2
    if kind in ('temple', 'toilets', 'garage', 'shed', 'industrial', 'warehouse'): return 1
    if kind == 'commercial': return rnd.choice([3, 4, 5, 6])
    if size < 30: return 1
    if size > 900: return rnd.choice([1, 2, 3])
    return rnd.choice([2, 2, 3, 3, 3, 4, 4, 5])


def build(k, land, front):
    taken = np.zeros(land.h.shape, bool)
    count = 0
    from geo import stamp
    for e in land.ways:
        t = e['tags']
        if 'building' not in t or e['id'] in MINE or t['building'] in ('no', 'construction', 'cellar'):
            continue
        for ring in land.rings(e):
            poly = tidy(ring)
            if len(poly) < 3:
                continue
            cx, cy = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
            if RECT[0] < cx < RECT[1] and RECT[2] < cy < RECT[3]:
                continue
            stamp(taken, poly)
            rnd = random.Random(e['id'])
            size = area(poly)
            floors = pick(t, size, rnd)
            zs = land.z(np.array([p[0] for p in poly]), np.array([p[1] for p in poly]))
            z0, zmin = float(np.median(zs)), float(zs.min())
            if t['building'] in ('roof', 'carport'):
                k.flat_poly(poly, z0 + 4, rnd.choice(SHEETS))
                for p in poly[::max(1, len(poly) // 6)]:
                    k.tube((*p, zmin), (*p, z0 + 4), .1, 'metal_grey', 5)
                count += 1
                continue
            rim = sum(math.dist(a, b) for a, b in zip(poly, poly[1:] + poly[:1]))
            if size > 300 and len(poly) > 10 and size / rim ** 2 > .074:
                k.prism(poly, zmin - 1, z0 + 9, 'plaster_white', 'roof_old')
                count += 1
                continue
            split = t['building'] in ('yes', 'residential', 'terrace', 'house', 'commercial', 'retail') and floors < 6
            same = rnd.random() < .45
            wall = rnd.choice(WALLS)
            for part in split_row(poly, rnd) if split else [poly]:
                f = floors if same or not split else max(1, floors + rnd.choice([-1, 0, 0, 1]))
                w = wall if same else rnd.choice(WALLS)
                roof = 'temple' if t['building'] == 'temple' or t.get('amenity') == 'place_of_worship' else 'gable' if f == 1 and size < 300 and rnd.random() < .6 else 'flat'
                if t['building'] in ('school', 'university', 'dormitory'):
                    w = rnd.choice(['plaster_white', 'tile_white', 'plaster_cream', 'tile_brown'])
                if f == 1 and size > 250 and roof == 'flat':
                    w, roof = rnd.choice(SHEETS), 'gable'
                house(k, part, z0, zmin, f * FLOOR + .5, f, w, rnd, front, .88 if f > 5 or t['building'] in ('school', 'university') else .55, roof)
                count += 1
    return taken, count


def infill(k, land, lines, occ, open_land, front):
    """地圖沒畫房子、衛星上卻是滿的街區：沿路補連棟街屋。位置和樣子都是推測。"""
    from geo import STEP, X0, Y0
    count = 0
    for n, (kind, half, pts, _) in enumerate(lines):
        if kind not in ('primary', 'secondary', 'tertiary', 'unclassified', 'residential', 'living_street', 'service'):
            continue
        rnd = random.Random(900 + n)
        for sg in (-1, 1):
            for row in (0, 1):
                step, wall, floors = 0, rnd.choice(WALLS), rnd.choice([2, 3, 3, 4])
                near, deep = half + 2.2 + row * 14.5, rnd.uniform(9.5, 12.5)
                travelled, want = 0, 0
                for a, b in zip(pts, pts[1:]):
                    ln = math.dist(a[:2], b[:2])
                    travelled += ln
                    if ln < .5 or travelled < want:
                        continue
                    ux, uy = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln
                    nx, ny = -uy * sg, ux * sg
                    w = rnd.uniform(4.4, 5.6)
                    P = lambda s, d: (a[0] + ux * s + nx * d, a[1] + uy * s + ny * d)
                    test = np.array([P(s, near + d) for s in (-w / 2 + .6, 0, w / 2 - .6) for d in (.8, deep / 2, deep - .8)])
                    i, j = ((test[:, 0] - X0) / STEP + .5).astype(int), ((test[:, 1] - Y0) / STEP + .5).astype(int)
                    if i.min() < 6 or j.min() < 6 or i.max() > land.h.shape[1] - 7 or j.max() > land.h.shape[0] - 7:
                        continue
                    if open_land[j, i].any() or occ.at(test[:, 0], test[:, 1]).any():
                        continue
                    zs = land.z(test[:, 0], test[:, 1])
                    if zs.max() - zs.min() > 3.5:
                        continue
                    if rnd.random() < .3:
                        wall, floors, deep = rnd.choice(WALLS), rnd.choice([1, 2, 2, 3, 3, 4, 5]), rnd.uniform(9.5, 13)
                    poly = tidy([P(-w / 2, near), P(w / 2, near), P(w / 2, near + deep), P(-w / 2, near + deep)])
                    house(k, poly, float(np.median(zs)), float(zs.min()), floors * FLOOR + .5, floors, wall, rnd, front, .5, 'gable' if floors == 1 else 'flat')
                    occ.poly([P(-w / 2 + .5, near + .5), P(w / 2 - .5, near + .5), P(w / 2 - .5, near + deep - .5), P(-w / 2 + .5, near + deep - .5)], .1)
                    want = travelled + w - 1.5
                    count += 1
    return count
