"""中山國小、陽明國中、彰化高中。輪廓和操場照地圖與衛星影像，外牆照公開照片；沒照片的面和樓層是估的。"""
import math

import numpy as np

from city import frame, tidy
from geo import GX, GY, ll2l, smooth
from landmarks import arch_curve, cone, rail, roof

SITE = {'zs': (24.0817, 120.54713), 'ym': (24.0864, 120.5509), 'ch': (24.0722, 120.5508)}
OVALS = {  # 中心（東、北公尺）、長、寬、世界角度
    'zs': ('zs', 14, 8, 88, 47, -12.9), 'ym': ('ym', 22, -28, 98, 47, 13.4), 'ymn': ('ym', -40, 130, 92, 62, 13),
    'ch': ('ch', -56, -112, 130, 55, -1), 'vs': ('ch', 221, -72, 146, 68, -4)}


def spot(site, e, n):
    lat, lon = SITE[site]
    return ll2l(lat + n / 110750, lon + e / 101640)


# 地圖上彰化高中只有一個點，校園範圍用圍牆和街道圈出來
CHSH = [spot('ch', *p) for p in ((-171, -65), (-170, -145), (-63, -164), (116, -139), (332, -124), (334, -65), (333, 109), (67, 102), (70, 33), (25, 14), (-28, 19), (-176, 12))]


def stadium(L, W, n=18):
    r, s = W / 2, (L - W) / 2
    return [(s + r * math.cos(a), r * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, n)] + [(-s - r * math.cos(a), -r * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, n)]


def level(land):
    out = {}
    for name, (site, e, n, L, W, deg) in OVALS.items():
        x, y = spot(site, e, n)
        t = math.radians(deg - 20)
        u, v = (GX - x) * math.cos(t) + (GY - y) * math.sin(t), -(GX - x) * math.sin(t) + (GY - y) * math.cos(t)
        d = np.hypot(np.maximum(np.abs(u) - (L - W) / 2, 0), v) - W / 2
        z = float(np.median(land.h[d < 0]))
        land.h += (z - land.h) * (1 - smooth(d, 7, 17))
        out[name] = z
    land.fields = out


def reserve(occ):
    for site, e, n in (('zs', -121, 10), ('ym', -80, -20), ('ch', 114, -142)):
        occ.disc(spot(site, e, n), 17)
    for site, e, n, L, W, deg in OVALS.values():
        x, y = spot(site, e, n)
        t = math.radians(deg - 20)
        for s in np.linspace(-(L - W) / 2, (L - W) / 2, 12):
            occ.disc((x + s * math.cos(t), y + s * math.sin(t)), W / 2 + 2)


def outline(k, pts, z, w, mat):
    for a, b in zip(pts, pts[1:] + pts[:1]):
        ln = math.dist(a, b)
        if ln < .01:
            continue
        nx, ny = -(b[1] - a[1]) / ln * w / 2, (b[0] - a[0]) / ln * w / 2
        k.face([(a[0] + nx, a[1] + ny, z), (b[0] + nx, b[1] + ny, z), (b[0] - nx, b[1] - ny, z), (a[0] - nx, a[1] - ny, z)], mat, (0, 0, 1))


def court(k, x, y, w, h, z, floor, key):
    r = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    k.flat_poly(r(x - w / 2 - 1.2, x + w / 2 + 1.2, y - h / 2 - 1.2, y + h / 2 + 1.2), z, floor)
    for s in (-1, 1):
        q = y + s * h / 2
        k.flat_poly(r(x - 2.4, x + 2.4, min(q, q - s * 5.6), max(q, q - s * 5.6)), z + .015, key)
        outline(k, r(x - 2.4, x + 2.4, min(q, q - s * 5.6), max(q, q - s * 5.6)), z + .03, .09, 'mark_white')
        a = [(x + 6.4 * math.cos(t), q - s * (1.2 + 6.4 * math.sin(t))) for t in np.linspace(0, math.pi, 17)]
        for p0, p1 in zip(a, a[1:]):
            outline(k, [p0, p1], z + .03, .09, 'mark_white')
        k.tube((x, q + s * 1.0, z), (x, q + s * 1.0, z + 3.1), .09, 'frame_white', 8); k.tube((x, q + s * 1.0, z + 3.0), (x, q - s * .5, z + 3.2), .06, 'frame_white', 6)
        k.box(x - .9, x + .9, q - s * .5, q - s * .56, z + 2.8, z + 3.9, 'sign_white')
    outline(k, r(x - w / 2, x + w / 2, y - h / 2, y + h / 2), z + .03, .1, 'mark_white'); outline(k, [(x - w / 2, y), (x + w / 2, y)], z + .03, .1, 'mark_white')
    outline(k, [(x + 1.8 * math.cos(t), y + 1.8 * math.sin(t)) for t in np.linspace(0, 6.283, 21)[:-1]], z + .03, .09, 'mark_white')


def fields(k, land):
    for name, (site, e, n, L, W, deg) in OVALS.items():
        z = land.fields[name]
        with k.at(*spot(site, e, n), z, deg - 20):
            lanes = lambda m, band, inner: (k.flat_poly(stadium(L, W), .07, m), [outline(k, stadium(L - 2 * i * 1.2, W - 2 * i * 1.2), .10, .07, 'mark_white') for i in range(band + 1)], k.flat_poly(stadium(L - 2.4 * band, W - 2.4 * band), .09, inner))
            if name in ('zs', 'vs'):
                lanes('court_red', 5 if name == 'zs' else 6, 'infield')
            elif name == 'ym':
                k.flat_poly([(-L / 2 - 4, -W / 2 - 3), (L / 2 + 4, -W / 2 - 3), (L / 2 + 4, W / 2 + 3), (-L / 2 - 4, W / 2 + 3)], .05, 'court_sand')
                lanes('court_blue', 4, 'court_sand')
                for x in (-17, 17):
                    court(k, x, 0, 14, 25, .11, 'court_blue', 'court_red')
                k.flat_poly([(-4.5, -11), (4.5, -11), (4.5, 11), (-4.5, 11)], .11, 'court_blue'); outline(k, [(-3, -9), (3, -9), (3, 9), (-3, 9)], .13, .08, 'mark_white')
            elif name == 'ymn':
                lanes('court_red', 6, 'court_blue')
                for x in (-20, 0, 20):
                    court(k, x, 0, 14, 26, .11, 'court_blue', 'court_sand')
            else:
                k.flat_poly([(-L / 2 - 3, -W / 2 - 3), (L / 2 + 3, -W / 2 - 3), (L / 2 + 3, W / 2 + 3), (-L / 2 - 3, W / 2 + 3)], .05, 'court_sand')
                lanes('court_purple', 5, 'court_sand')
                for x in (-34, -12, 10, 32):
                    court(k, x, 0, 14, 25, .11, 'court_blue', 'court_purple')


def place(poly):
    t, u0, u1, v0, v1 = frame(poly)
    if u1 - u0 < v1 - v0:
        t, u0, u1, v0, v1 = t + math.pi / 2, v0, v1, -u1, -u0
    c, s = math.cos(t), math.sin(t)
    cx, cy = (u0 + u1) / 2, (v0 + v1) / 2
    return (cx * c - cy * s, cx * s + cy * c), math.degrees(t), u1 - u0, v1 - v0


def panels(k, w, d, z):
    for sg in (-1, 1):
        n = int((w - 4) / 6)
        for i in range(n):
            x = -w / 2 + 2 + (w - 4) * i / n
            k.face([(x, sg * d * .06, z + 2.5), (x + (w - 4) / n - .5, sg * d * .06, z + 2.5), (x + (w - 4) / n - .5, sg * d * .42, z + 2.0), (x, sg * d * .42, z + 2.0)], 'solar', (0, 0, 1))
            k.tube((x + 1, sg * d * .24, z), (x + 1, sg * d * .24, z + 2.2), .06, 'steel', 6)


def block(k, poly, z, floors, wall, trim, open_sides=(1,), solar=False, fh=3.6, accent=None, low=2):
    """教室大樓：走廊、欄杆、柱子一間一間排。"""
    pos, deg, w, d = place(poly)
    with k.at(*pos, z, deg):
        H = floors * fh
        inset = {s: (2.1 if s in open_sides and d > 7 else 0) for s in (-1, 1)}
        y0, y1 = -d / 2 + inset[-1], d / 2 - inset[1]
        k.box(-w / 2, w / 2, y0, y1, -low, H, wall, 'b')
        n = max(2, round(w / 4.2)); g = w / n
        for f in range(floors + 1):
            k.box(-w / 2, w / 2, -d / 2, d / 2, f * fh - (.38 if f else low), f * fh, trim if f else 'concrete_light', 'b' if not f else '')
        for s in (-1, 1):
            e = s * d / 2
            face = y1 if s > 0 else y0
            for i in range(n):
                x = -w / 2 + g * i
                for f in range(floors):
                    b = f * fh
                    q = face + s * .03
                    gl = lambda a, c, z0, z1, m, o=0: k.face([(a, q + s * o, z0), (c, q + s * o, z0), (c, q + s * o, z1), (a, q + s * o, z1)], m, (0, s, 0))
                    stair = accent and i % 9 == 4
                    if stair:
                        gl(x + .2, x + g - .2, b, b + fh, accent, .02)
                    if inset[s] and i % 3 == 0:
                        gl(x + .5, x + 1.5, b + .02, b + 2.2, 'teal_dark'); gl(x + 1.8, x + g - .4, b + 1.0, b + 2.6, 'frame_white'); gl(x + 1.9, x + g - .5, b + 1.1, b + 2.5, 'glass', .02)
                    else:
                        gl(x + .55, x + g - .55, b + .95, b + 2.75, 'frame_white')
                        for j in range(3):
                            a = x + .62 + (g - 1.24) * j / 3
                            gl(a + .03, a + (g - 1.24) / 3 - .03, b + 1.02, b + 2.68, ('glass', 'glass_lit_a', 'glass_lit_b')[(i + j + f) % 3], .02)
                    if inset[s] and f:
                        k.box(x + .2, x + g - .2, e - s * .16, e, b, b + 1.08, accent if stair else trim)
                    elif not inset[s]:
                        k.box(x + .4, x + g - .4, face, face + s * .55, b + 2.85, b + 2.97, trim)
            for i in range(n + 1):
                x = max(-w / 2 + .22, min(w / 2 - .22, -w / 2 + g * i))
                if inset[s]:
                    k.box(x - .22, x + .22, e - s * .45, e + s * .02, -low, H, trim)
                else:
                    k.box(x - .18, x + .18, face, face + s * .14, -low, H, trim)
        k.box(-w / 2 - .35, w / 2 + .35, -d / 2 - .35, d / 2 + .35, H - .05, H + .22, trim)
        for a in ((-w / 2, w / 2, -d / 2, -d / 2 + .18), (-w / 2, w / 2, d / 2 - .18, d / 2), (-w / 2, -w / 2 + .18, -d / 2, d / 2), (w / 2 - .18, w / 2, -d / 2, d / 2)):
            k.box(*a, H + .2, H + 1.15, wall)
        for sx in (-1, 1):
            f0 = sx * (w / 2 + .03)
            if floors > 5:
                m = max(2, round(d / 4))
                for f in range(floors):
                    for i in range(m):
                        a, c = -d / 2 + d * i / m + .6, -d / 2 + d * (i + 1) / m - .6
                        for o, e, mt in ((0, 0, 'frame_white'), (.02 * sx, .09, 'glass')):
                            k.face([(f0 + o, a + e, f * fh + .95 + e), (f0 + o, c - e, f * fh + .95 + e), (f0 + o, c - e, f * fh + 2.75 - e), (f0 + o, a + e, f * fh + 2.75 - e)], mt, (sx, 0, 0))
                continue
            for f in range(floors):
                k.face([(f0, -1.0, f * fh + 1), (f0, 1.0, f * fh + 1), (f0, 1.0, f * fh + 2.7), (f0, -1.0, f * fh + 2.7)], 'glass', (sx, 0, 0))
        for x in ((-w * .32, w * .32) if w > 45 else (w * .3,)):
            k.box(x - 2.4, x + 2.4, -d * .3, d * .3, H, H + 2.9, wall, 'b'); k.box(x - 2.7, x + 2.7, -d * .3 - .3, d * .3 + .3, H + 2.9, H + 3.1, trim)
            k.tube((x + 3.8, 0, H + .3), (x + 3.8, 0, H + 1.9), .75, 'steel', 14, True)
        if solar:
            panels(k, w, d, H + 1.0)


def gym(k, poly, z, H, wall, trim, solar):
    pos, deg, w, d = place(poly)
    with k.at(*pos, z, deg):
        k.box(-w / 2, w / 2, -d / 2, d / 2, -2, H, wall, 'b')
        n, m = round(w / 5), round(d / 5)
        for s in (-1, 1):
            for i in range(n):
                x = -w / 2 + w * i / n
                f = s * (d / 2 + .03)
                k.box(x - .3, x + .3, s * d / 2, s * (d / 2 + .5), -2, H, trim)
                for z0, z1 in ((1, 3.2), (H - 3.4, H - 1.2)):
                    k.face([(x + .7, f, z0), (x + w / n - .7, f, z0), (x + w / n - .7, f, z1), (x + .7, f, z1)], 'glass', (0, s, 0))
            for i in range(m):
                y = -d / 2 + d * i / m
                f = s * (w / 2 + .03)
                k.face([(f, y + .8, H - 3.4), (f, y + d / m - .8, H - 3.4), (f, y + d / m - .8, H - 1.2), (f, y + .8, H - 1.2)], 'glass', (s, 0, 0))
        arc = [(-d / 2 - .8 + (d + 1.6) * j / 10, H + 2.6 * math.sin(math.pi * j / 10)) for j in range(11)]
        for (a, za), (b, zb) in zip(arc, arc[1:]):
            k.face([(-w / 2 - .8, a, za), (w / 2 + .8, a, za), (w / 2 + .8, b, zb), (-w / 2 - .8, b, zb)], 'sheet_white', (0, 0, 1))
            for sx in (-1, 1):
                k.face([(sx * w / 2, a, H - .1), (sx * w / 2, b, H - .1), (sx * w / 2, b, zb), (sx * w / 2, a, za)], wall, (sx, 0, 0))
        if solar:
            for (a, za), (b, zb) in list(zip(arc, arc[1:]))[1:-1]:
                for i in range(n):
                    x = -w / 2 + w * i / n
                    k.face([(x + .3, a + .15, za + .3), (x + w / n - .3, a + .15, za + .3), (x + w / n - .3, b - .15, zb + .3), (x + .3, b - .15, zb + .3)], 'solar', (0, 0, 1))


def zs_north(k, poly, z):
    """北棟教室：二樓一排圓拱，中間有圓環。"""
    pos, deg, w, d = place(poly)
    south = 1 if math.sin(math.radians(deg + 90)) < 0 else -1
    with k.at(*pos, z, deg + (0 if south == 1 else 180)):
        k.box(-w / 2, w / 2, -d / 2, d / 2 - 2.4, -2, 7.6, 'school_cream', 'b')
        k.box(-w / 2, w / 2, d / 2 - 2.4, d / 2, -2, .3, 'granite', 'b'); k.box(-w / 2, w / 2, d / 2 - 2.4, d / 2 + .5, 3.5, 3.85, 'concrete_old')
        n = round(w / 3.7); g = w / n
        holes = [arch_curve(-w / 2 + g * (i + .5), g - .8, 6.0, 4.95, 0, 12) for i in range(n)]
        for a in range(0, n, 6):
            b = min(n, a + 6)
            k.holed_panel(-w / 2 + g * a, -w / 2 + g * b, 3.85, 7.6, d / 2 - .3, d / 2, holes[a:b], 'school_cream')
        for i in range(n + 1):
            x = max(-w / 2 + .35, min(w / 2 - .35, -w / 2 + g * i))
            k.box(x - .35, x + .35, d / 2 - .6, d / 2 + .02, 1.1, 3.5, 'school_cream'); k.box(x - .38, x + .38, d / 2 - .63, d / 2 + .05, .3, 1.1, 'granite')
            if i < n:
                f = d / 2 - 2.37
                for b in (.3, 3.85):
                    k.face([(x + .5, f, b + .9), (x + g - .6, f, b + .9), (x + g - .6, f, b + 2.5), (x + .5, f, b + 2.5)], 'glass', (0, 1, 0))
                    q = -d / 2 - .03
                    k.face([(x + .5, q, b + .9), (x + g - .6, q, b + .9), (x + g - .6, q, b + 2.6), (x + .5, q, b + 2.6)], 'glass', (0, -1, 0))
        k.box(-w / 2 - .6, w / 2 + .6, -d / 2 - .6, d / 2 + .6, 7.6, 7.95, 'concrete_old')
        with k.at(0, 0, 7.95):
            roof(k, w + .6, d + .6, 2.0, 'roof_slate', under='concrete_old', ridge=.9, lift=0, pitch=None, ornament=False)
        ring = [(.85 * math.cos(a), d / 2 - .2, 9.7 + .85 * math.sin(a)) for a in np.linspace(0, 6.283, 9)]
        k.path(ring, .2, 'concrete_dark', 8); k.box(-.9, .9, d / 2 - .6, d / 2 + .2, 7.9, 8.8, 'concrete_dark')


def zs_admin(k, poly, z):
    """行政大樓：兩層、中央八角塔樓，面向中山路。"""
    pos, deg, w, d = place(poly)
    west = math.cos(math.radians(deg + 90 + 20))
    with k.at(*pos, z, deg + (0 if west < 0 else 180)):
        k.box(-w / 2, w / 2, -d / 2, d / 2 - 2, -2, 7.4, 'school_cream', 'b')
        n = round(w / 4.1); g = w / n
        for f in (0, 3.7):
            k.box(-w / 2, w / 2, d / 2 - 2, d / 2, f - (.35 if f else 2), f, 'plaster_tan')
            for i in range(n):
                x = -w / 2 + g * i
                for q, sg in ((d / 2 - 1.97, 1), (-d / 2 - .03, -1)):
                    k.face([(x + .6, q, f + .9), (x + g - .6, q, f + .9), (x + g - .6, q, f + 2.7), (x + .6, q, f + 2.7)], 'glass' if (i + f) % 3 else 'frame_brown', (0, sg, 0))
                if f:
                    k.box(x, x + g, d / 2 - .2, d / 2, f, f + 1, 'plaster_tan')
        for i in range(n + 1):
            x = max(-w / 2 + .28, min(w / 2 - .28, -w / 2 + g * i))
            k.box(x - .28, x + .28, d / 2 - .55, d / 2 + .02, -2, 7.4, 'school_cream')
        k.box(-w / 2 - .9, w / 2 + .9, -d / 2 - .9, d / 2 + .9, 7.4, 7.8, 'plaster_tan')
        with k.at(0, 0, 7.8):
            roof(k, w + 1.2, d + 1.2, 2.2, 'roof_slate', under='plaster_tan', ridge=.86, lift=0, pitch=None, ornament=False)
        # 紅白門廳
        k.box(-5.6, 5.6, d / 2, d / 2 + 4.6, 3.5, 4.0, 'arch_white'); k.box(-5.6, 5.6, d / 2, d / 2 + 4.6, 4.0, 5.1, 'terracotta'); k.box(-6, 6, d / 2, d / 2 + 5, -1, .25, 'granite', 'b')
        for x in (-5.1, -1.9, 1.9, 5.1):
            k.box(x - .4, x + .4, d / 2 + 3.7, d / 2 + 4.5, 0, 3.5, 'terracotta')
        k.tube((0, 0, 7.4), (0, 0, 12.4), 3.7, 'school_cream', 8, True)
        for i in range(8):
            a = math.pi * (i + .5) / 4
            c, s = math.cos(a), math.sin(a)
            r = 3.7 * math.cos(math.pi / 8) + .03
            k.face([(c * r - s * q, s * r + c * q, h) for q, h in ((-.95, 10.2), (.95, 10.2), (.95, 11.8), (-.95, 11.8))], 'glass', (c, s, 0))
        cone(k, 0, 0, 12.4, 4.6, 1.7, 'roof_slate'); k.tube((0, 0, 13.4), (0, 0, 15.0), 1.3, 'school_cream', 8, True); cone(k, 0, 0, 15.0, 1.9, .9, 'roof_slate')


def zs_gate(k, land, palms):
    x, y = spot('zs', -121, 10)
    z = float(land.z(x, y))
    with k.at(x, y, z, 70):
        k.box(1.2, 2.9, -.85, .85, 3.3, 10.2, 'brick', 'b'); k.box(1.0, 3.1, -1.05, 1.05, 10.2, 10.7, 'granite'); k.box(1.3, 2.8, -.75, .75, 10.7, 11.5, 'granite')
        k.box(.6, 4.2, -1.8, 1.4, -.5, 3.2, 'brick', 'b'); k.box(.3, 4.5, -2.1, 1.7, 3.2, 3.65, 'granite')
        k.vtext('中山國民小學', 'kai', .82, (2.05, .88, 9.5), (-1, 0, 0), 'letter_gold')
        k.face([(1.5, 1.42, .8), (3.3, 1.42, .8), (3.3, 1.42, 2.6), (1.5, 1.42, 2.6)], 'glass', (0, 1, 0))
        for a, b in ((4.2, 26), (-7.5, -30)):
            k.box(a, b, -.2, .2, -.5, 1.0, 'brick', 'b')
            rail(k, (a, 0, 1.0), (b, 0, 1.0), 'frame_dark', .9, .5, 2, .025)
        k.box(-7.5, -6.3, -.6, .6, -.5, 3.4, 'brick', 'b'); k.blob((-6.9, 0, 3.6), .6, 'granite', 1, .7, .02)
        rail(k, (-6.3, 0, 0), (-3.4, -1.5, 0), 'frame_dark', 1.7, .25, 2, .025)
    for i in range(14):
        e, n = -112 + (i % 7) * 5.0, (19 if i < 7 else -2) + (i % 2) * 2
        px, py = spot('zs', e, n)
        palms.plant(px, py, float(land.z(px, py)))


def ym_gate(k, land):
    x, y = spot('ym', -80, -20)
    z = float(land.z(x, y))
    with k.at(x, y, z, 83):
        for sx in (-4.6, 4.6):
            k.box(sx - .6, sx + .6, -.6, .6, -.5, 6.2, 'plaster_grey', 'b')
        k.box(-6.4, 6.4, -.8, .8, 5.3, 6.1, 'concrete_light'); k.box(4.2, 5.0, .6, .66, .9, 4.9, 'sign_red')
        k.vtext('陽明國中', 'kai', .72, (4.6, .68, 4.35), (-1, 0, 0), 'letter_gold')
        k.box(-12, -6.6, -3.4, .4, -.5, 3.1, 'plaster_white', 'b'); k.box(-12.6, -6, -4, 1, 3.1, 3.35, 'roof_green'); k.box(-11, -7.6, .42, .6, 3.5, 5.3, 'black')


def ch_gate(k, land):
    """中興門：一對高聳的折角水泥柱，兩旁低柱往外折。"""
    x, y = spot('ch', 114, -142)
    z = float(land.z(x, y))
    with k.at(x, y, z, 160):
        for sx in (-1, 1):
            for off, h, bend, w in ((1.4, 11.5, .9, .42), (6.6, 5.2, 2.6, .5), (10.8, 3.6, 2.0, .45)):
                a = sx * off
                b = a + sx * bend
                k.prism([(a - w, -.6), (a + w, -.6), (a + w, .6), (a - w, .6)], -1, h, 'raw_concrete')
                v = [(a - w, -.6, h), (a + w, -.6, h), (a + w, .6, h), (a - w, .6, h), (b - w * .5, -.6, h + bend * 1.2), (b + w * .5, -.6, h + bend * 1.2), (b + w * .5, .6, h + bend * 1.2), (b - w * .5, .6, h + bend * 1.2)]
                for f in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)):
                    k.face([v[i] for i in f], 'raw_concrete')
            rail(k, (sx * 2, 0, 0), (sx * 6, 0, 0), 'frame_white', 1.5, .3, 3, .025)


def yuxian(k, poly, z):
    """雨賢館：清水混凝土，大片外挑的厚屋簷。"""
    pos, deg, w, d = place(poly)
    with k.at(*pos, z, deg):
        k.box(-w / 2, w / 2, -d / 2, d / 2, -9, 9.6, 'raw_concrete', 'b')
        for s in (-1, 1):
            for i in range(int(w / 1.1)):
                x = -w / 2 + 1.1 * i
                k.box(x, x + .4, s * d / 2, s * (d / 2 + .22), -9, 9.6, 'raw_concrete')
            for i in range(int(d / 6)):
                y = -d / 2 + 6 * i
                f = s * (w / 2 + .03)
                k.box(s * w / 2, s * (w / 2 + .5), y, y + .7, -9, 9.6, 'raw_concrete')
                for z0 in (1.2, 5.6):
                    k.face([(f, y + 1.2, z0), (f, y + 5.5, z0), (f, y + 5.5, z0 + 2.3), (f, y + 1.2, z0 + 2.3)], 'glass', (s, 0, 0))
        a, b = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], [(-w / 2 - 3.6, -d / 2 - 3.6), (w / 2 + 3.6, -d / 2 - 3.6), (w / 2 + 3.6, d / 2 + 3.6), (-w / 2 - 3.6, d / 2 + 3.6)]
        for i in range(4):
            j = (i + 1) % 4
            k.face([(*a[i], 9.0), (*a[j], 9.0), (*b[j], 10.4), (*b[i], 10.4)], 'raw_concrete')
        k.prism(b, 10.4, 11.3, 'raw_concrete', 'roof_old')
        k.box(-w * .3, w * .3, -d * .28, d * .28, 11.3, 15.2, 'raw_concrete', 'b'); k.box(-w * .12, w * .24, -d * .29, d * .29, 13, 14.6, 'brick_tower')


def tower(k, poly, z):
    """藝能大樓：紅磚色七層。"""
    pos, deg, w, d = place(poly)
    block(k, poly, z, 7, 'brick_tower', 'trim_tan', (), False, 3.7, None, 4)
    with k.at(*pos, z, deg):
        k.box(-w / 2 + 4, w / 2 - 14, -d / 2 + 2, d / 2 - 2, 7 * 3.7, 8 * 3.7, 'brick_tower', 'b')


def perimeter(k, land, ring, gap, mat, h=1.3, top=None):
    """圍牆，校門附近留空。"""
    for a, b in zip(ring, ring[1:] + ring[:1]):
        n = max(1, round(math.dist(a, b) / 6))
        for i in range(n):
            p, q = [(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n) for t in (i, i + 1)]
            if min(math.dist(p, gap), math.dist(q, gap)) < 15:
                continue
            z0, z1 = float(land.z(*p)), float(land.z(*q))
            t0, t1 = (max(top, z0 + .4), max(top, z1 + .4)) if top else (z0 + h, z1 + h)
            ln = math.dist(p, q)
            nx, ny = -(q[1] - p[1]) / ln * .1, (q[0] - p[0]) / ln * .1
            for s in (-1, 1):
                k.face([(p[0] + nx * s, p[1] + ny * s, z0 - 2), (q[0] + nx * s, q[1] + ny * s, z1 - 2), (q[0] + nx * s, q[1] + ny * s, t1), (p[0] + nx * s, p[1] + ny * s, t0)], mat, (nx * s, ny * s, 0))
            k.face([(p[0] - nx, p[1] - ny, t0), (q[0] - nx, q[1] - ny, t1), (q[0] + nx, q[1] + ny, t1), (p[0] + nx, p[1] + ny, t0)], 'concrete_old', (0, 0, 1))


W, G = 'plaster_white', 'concrete_light'
STYLE = {
    383993520: zs_admin, 383468089: zs_north,
    1386956796: (3, W, 'school_cream', (-1,), True), 383998681: (4, 'school_cream', W, (1,), True), 383998710: (4, 'school_cream', W, (1,), True), 383998773: (3, 'school_cream', W, (-1,), True), 535145193: (2, 'tile_grey', G, (1,), False),
    383998312: ('gym', 11.5, 'tile_white', 'plaster_pink', True),
    340606956: (4, W, G, (-1, 1), True, 'court_red'), 340606968: (4, W, G, (-1, 1), True, 'court_red'), 340606971: (4, W, G, (-1, 1), True, 'court_red'), 340606972: (4, W, G, (-1, 1), True, 'court_red'),
    340606958: ('gym', 13.5, 'tile_white', 'plaster_grey', True),
    281748018: (4, 'tile_white', G, (1,), False), 281748026: (4, 'tile_white', G, (1,), False), 300188894: (5, 'tile_white', 'plaster_grey', (1,), False), 300188958: (2, 'tile_grey', G, (1,), False), 281748038: (4, 'tile_white', G, (1,), False),
    383293723: (4, 'plaster_cream', W, (1,), False), 383293725: (3, 'plaster_cream', W, (1,), False), 986071547: (4, 'tile_white', G, (1,), False), 986070603: ('gym', 11, 'tile_white', 'concrete_light', False), 383291893: (2, 'arch_white', 'arch_white', (1,), False),
    383293728: tower, 383293729: yuxian}


def build(k, land, palms):
    fields(k, land)
    rings = {e['id']: tidy(land.rings(e)[0]) for e in land.ways if e['id'] in STYLE or e['id'] in (277513452, 340608242)}
    for i, how in STYLE.items():
        r = rings[i]
        a = np.array(r)
        z = float(np.median(land.z(a[:, 0], a[:, 1])))
        if callable(how):
            how(k, r, z)
        elif how[0] == 'gym':
            gym(k, r, z, *how[1:])
        else:
            block(k, r, z, *how[:4], how[4], accent=how[5] if len(how) > 5 else None, low=4)
    zs_gate(k, land, palms); ym_gate(k, land); ch_gate(k, land)
    perimeter(k, land, rings[340608242], spot('ym', -80, -20), 'plaster_grey')
    zs = rings[277513452]
    perimeter(k, land, zs, spot('zs', -121, 10), 'brick', 1.1)
    # 彰中南側沿中興路的擋土牆
    e = next(e for e in land.ways if e['id'] == 208935923)
    pts = [ll2l(q['lat'], q['lon']) for q in e['geometry']]
    lat, lon = SITE['ch']
    south = [p for p, q in zip(pts, e['geometry']) if (q['lat'] - lat) * 110750 < -130]
    perimeter(k, land, south, spot('ch', 114, -142), 'raw_concrete', top=land.fields['ch'] + .7)
