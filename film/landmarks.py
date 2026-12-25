"""八卦山大佛園區和兩座牌樓。位置、朝向用地圖和衛星影像，外型照公開照片；背面和內部看不到的是推測。"""
import math
import random

import bpy
import numpy as np

import buddha
import sculpt
from geo import GX, GY, ll2l, smooth
from city import frame, tidy

BUDDHA, BIG_ARCH, RED_ARCH = ll2l(24.0785735, 120.5488684), (-243.5, -696.6), (-578.1, -436.9)
TURN = -176.2  # 大佛正面：世界座標西南西
TEMPLE = {161777466: 'hall', 1054287144: 'corridor', 1054287145: 'corridor', 1054287146: 'corridor', 1054287147: 'corridor', 1054287142: 'pagoda'}
TOP, ROAD, PLAZA = 59.9, 49.6, 45.8
PC = (99.6, 2.6)
_c, _s = math.cos(math.radians(TURN)), math.sin(math.radians(TURN))


def to_uv(x, y):
    """園區座標：u 往大佛正前方，v 往參拜者的右手邊。"""
    dx, dy = x - BUDDHA[0], y - BUDDHA[1]
    return dx * _c + dy * _s, -dx * _s + dy * _c


def to_xy(u, v):
    return BUDDHA[0] + u * _c - v * _s, BUDDHA[1] + u * _s + v * _c


def world(e, n):
    return ll2l(24.0785735 + n / 110750, 120.5488684 + e / 101640)


WALK = [world(-55, -64), world(-49, -78), world(0, -147), world(6.6, -156.6)]


def zone(x, y, pad=0):
    u, v = to_uv(x, y)
    return ((u > -108 - pad) & (u < 16 + pad) & (np.abs(v) < 33 + pad)) | ((u >= 16) & (u < 84 + pad) & (np.abs(v) < 28 + pad)) | (np.hypot(u - PC[0], v - PC[1]) < 31 + pad)


def level(land):
    """先把地形修成園區的幾層平台。"""
    u, v = to_uv(GX, GY)
    side = np.abs(v) > 9
    want = np.interp(u, [-108, 14, 44, 56, 61, 76, 81], [TOP - .6, TOP - .6, 54.0, 51.5, ROAD - .8, ROAD - .8, PLAZA - .5])
    want = np.where(side, want, np.interp(u, [14, 40, 58, 76, 81], [TOP - .6, 53.6, ROAD - .8, ROAD - .8, PLAZA - .5]))
    want = np.where(np.hypot(u - PC[0], v - PC[1]) < 31, np.minimum(want, PLAZA - .5), want)
    box = lambda u0, u1, w: np.hypot(np.maximum(np.maximum(u0 - u, u - u1), 0), np.maximum(np.abs(v) - w, 0))
    d = np.minimum(np.minimum(box(-108, 16, 33), box(16, 82, 28)), np.maximum(np.hypot(u - PC[0], v - PC[1]) - 31, 0))
    land.h += (want - land.h) * (1 - smooth(d, 1, 15))
    x, y = arch_uv(GX, GY)
    d = np.hypot(np.maximum(np.abs(x) - 14, 0), np.maximum(np.maximum(-10 - y, y - 16), 0))
    land.h += (np.interp(y, [2, 9], [37.4, 35.3]) - land.h) * (1 - smooth(d, 1, 10))


def arch_uv(x, y, deg=-150.8):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    dx, dy = x - BIG_ARCH[0], y - BIG_ARCH[1]
    return dx * c + dy * s, -dx * s + dy * c


def clear(lines, land):
    """園區內的路自己做，把地圖上重疊的步道拿掉，再加上參拜步道。"""
    from street import resample
    walk = resample(WALK, 3.0) + [WALK[-1]]
    w = np.array(walk)
    out = []
    for kind, half, pts, t in lines:
        a = np.array(pts)
        bad = zone(a[:, 0], a[:, 1], 1)
        if kind in ('footway', 'pedestrian', 'steps', 'path'):
            bad |= np.hypot(a[:, None, 0] - w[None, :, 0], a[:, None, 1] - w[None, :, 1]).min(1) < 9
        run = []
        for p, b in [*zip(pts, bad), (None, True)]:
            if b:
                if len(run) > 2:
                    out.append((kind, half, run, t))
                run = []
            else:
                run.append(p)
    z = land.z(w[:, 0], w[:, 1])
    z = np.convolve(np.pad(z, 5, 'edge'), np.ones(11) / 11, 'valid')
    land.walk = [(x, y, h) for (x, y), h in zip(walk, z)]
    out.append(('pedestrian', 4.5, land.walk, {}))
    return out


def reserve(occ, masks=None):
    for u in np.arange(-108, 131, 3.0):
        for v in np.arange(-33, 34, 3.0):
            x, y = to_xy(u, v)
            if zone(x, y):
                occ.disc((x, y), 3)
    for x, y in WALK:
        occ.disc((x, y), 8)
    for (ax, ay), (bx, by) in zip(WALK, WALK[1:]):
        for t in np.linspace(0, 1, 40):
            occ.disc((ax + (bx - ax) * t, ay + (by - ay) * t), 8.5)
    occ.disc(BIG_ARCH, 23); occ.disc(RED_ARCH, 14)
    a = math.radians(140.4)
    for t in range(0, 32, 3):
        occ.disc((RED_ARCH[0] + t * math.cos(a), RED_ARCH[1] + t * math.sin(a)), 13)
    a = math.radians(-60.8)
    for t in range(0, 34, 3):
        occ.disc((BIG_ARCH[0] + t * math.cos(a), BIG_ARCH[1] + t * math.sin(a)), 12)


# ---- 零件 ----
def roof(k, length, depth, rise, mat, under='beam_red', ridge=.72, lift=.5, pitch=.34, ornament=True):
    """中式屋頂：凹曲屋面、起翹的簷角、筒瓦。原點在簷口高度的中心，屋脊沿 X。"""
    R, L, D = length * ridge / 2, length / 2, depth / 2
    curve = lambda t: rise * max(0, 1 - t) ** 1.45
    up = lambda q, t: lift * abs(q) ** 5 * t ** 2
    long_side = lambda sg: (lambda q, t: (q * (R + (L - R) * t), sg * D * t, curve(t) + up(q, t)))
    end_side = lambda sg: (lambda q, t: (sg * (R + (L - R) * t), q * D * t, curve(t) + up(q, t)))
    for fn, n in ((long_side(1), 24), (long_side(-1), 24), (end_side(1), 12), (end_side(-1), 12)):
        rows = 7
        v = [fn(-1 + 2 * i / n, j / rows) for j in range(rows + 1) for i in range(n + 1)]
        f = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(rows) for i in range(n)]
        k.solid(v, f, mat)
        edge = [fn(-1 + 2 * i / n, 1) for i in range(n + 1)]
        for a, b in zip(edge, edge[1:]):
            k.face([a, b, (b[0], b[1], b[2] - .16), (a[0], a[1], a[2] - .16)], mat)
            q = .72
            k.face([(a[0], a[1], a[2] - .16), (b[0], b[1], b[2] - .16), (b[0] * q, b[1] * q, -.55), (a[0] * q, a[1] * q, -.55)], under)
    if pitch:
        for fn, half, r0 in ((long_side(1), L, R), (long_side(-1), L, R), (end_side(1), D, 0), (end_side(-1), D, 0)):
            m = int(half / pitch)
            for i in range(-m, m + 1):
                w = i * pitch
                t0 = 0 if abs(w) <= r0 else (abs(w) - r0) / (half - r0)
                pts = []
                for j in range(5):
                    t = t0 + (1.01 - t0) * j / 4
                    span = r0 + (half - r0) * t
                    p = fn(max(-1, min(1, w / span)) if span > .01 else 0, t)
                    pts.append((p[0], p[1], p[2] + .03))
                k.path(pts, pitch * .24, mat, 5)
    b = min(.22, depth * .05)
    k.box(-R, R, -b, b, rise - .1, rise + b * 2.6, mat)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.path([(p[0], p[1], p[2] + .08) for p in (long_side(sy)(sx, j / 6) for j in range(7))], b * .8, mat, 6)
        if ornament:
            curl = [(sx * (R - b * 2.5), 0, rise + b * 2), (sx * R, 0, rise + b * 3.2), (sx * (R + b * 1.4), 0, rise + b * 5), (sx * (R + b * .6), 0, rise + b * 6.6), (sx * (R - b * .8), 0, rise + b * 6.4)]
            for p, q, r0, r1 in zip(curl, curl[1:], (1.3, 1.2, .9, .55), (1.2, .9, .55, .15)):
                k.tube(p, q, b * r0, mat, 8, False, b * r1)
            for sy in (-1, 1):
                p, q = long_side(sy)(sx, .8), long_side(sy)(sx, 1)
                k.tube((p[0], p[1], p[2] + b), (q[0], q[1], q[2] + b * 2.2), b * .8, mat, 6, False, b * .2)


def brackets(k, length, depth, z, mat, step=.62):
    n = max(2, int(length / step))
    for i in range(n + 1):
        x = -length / 2 + length * i / n
        for o, h in ((0, .0), (.28, .2), (.55, .4)):
            k.box(x - .11, x + .11, -depth / 2 - o, depth / 2 + o, z + h, z + h + .2, mat)


def arch_curve(cx, w, spring, z0, grow=0, n=26):
    r = w / 2 + grow
    return [(cx - r, z0)] + [(cx - r * math.cos(math.pi * i / n), spring + r * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(cx + r, z0)]


def big_arch(k, land):
    T = .85
    x, y = BIG_ARCH
    z = 37.9
    low = [float(land.z(x + d * math.cos(math.radians(-60.8)), y + d * math.sin(math.radians(-60.8)))) for d in (13, 16)]
    with k.at(x, y, z, -150.8):
        bays = ((0, 5.2, 2.9, 6.35, -4.0, 4.0), (-7.3, 3.5, 2.75, 5.6, -10.6, -4.0), (7.3, 3.5, 2.75, 5.6, 4.0, 10.6))
        for cx, w, spring, top, x0, x1 in bays:
            k.holed_panel(x0, x1, -1.0, top, -T, T, [arch_curve(cx, w, spring, -.6)], 'arch_red')
            a, b = arch_curve(cx, w, spring, 0), arch_curve(cx, w, spring, 0, .48)
            for sg in (-1, 1):
                f = sg * (T + .1)
                for i in range(len(a) - 1):
                    k.face([(a[i][0], f, a[i][1]), (a[i + 1][0], f, a[i + 1][1]), (b[i + 1][0], f, b[i + 1][1]), (b[i][0], f, b[i][1])], 'arch_white', (0, sg, 0))
                    k.face([(b[i][0], f, b[i][1]), (b[i + 1][0], f, b[i + 1][1]), (b[i + 1][0], sg * T, b[i + 1][1]), (b[i][0], sg * T, b[i][1])], 'arch_white')
            for i in range(len(a) - 1):
                k.face([(a[i][0], -T - .1, a[i][1]), (a[i + 1][0], -T - .1, a[i + 1][1]), (a[i + 1][0], T + .1, a[i + 1][1]), (a[i][0], T + .1, a[i][1])], 'arch_white')
            # 上方白牆和一排方格
            t2 = top + 1.35
            k.box(x0, x1, -T - .06, T + .06, top, t2, 'arch_white')
            for sg in (-1, 1):
                n = 8 if cx == 0 else 6
                g = (x1 - x0 - 1.4) / n
                for i in range(n):
                    p = x0 + .7 + g * i
                    q = sg * (T + .062)
                    k.face([(p + .05, q, top + .55), (p + g - .05, q, top + .55), (p + g - .05, q, top + 1.05), (p + .05, q, top + 1.05)], 'concrete_light', (0, sg, 0))
        for px in (-10.65, -4.0, 4.0, 10.65):
            tall = 7.7 if abs(px) < 5 else 6.95
            k.box(px - .42, px + .42, -T - .2, T + .2, -1, tall, 'arch_white')
            for sg in (-1, 1):
                k.box(px - .62, px + .62, sg * (T + .1), sg * (T + 1.3), -1, .45, 'granite')
                k.tube((px - .3, sg * (T + .75), 1.0), (px + .3, sg * (T + .75), 1.0), .68, 'arch_white', 20, True)
                k.box(px - .33, px + .33, sg * (T + .2), sg * (T + .75), .4, 1.6, 'granite')
            for s2 in (-1, 1):
                if abs(px + s2) < 10.6:
                    for sg in (-1, 1):
                        h = 6.35 if abs(px + s2) < 4 else 5.6
                        k.face([(px + s2 * .42, sg * (T + .14), h), (px + s2 * 1.25, sg * (T + .14), h), (px + s2 * .42, sg * (T + .14), h - .55)], 'arch_white', (0, sg, 0))
        # 三塊匾牆＋大屋頂
        for cx, half, z0, z1, rl, rd, rise, words, size in ((0, 3.05, 7.7, 10.2, 8.6, 5.0, 1.75, '佛大山卦八', .92), (-6.7, 1.85, 6.95, 9.4, 6.5, 4.4, 1.5, '和祥', .78), (6.7, 1.85, 6.95, 9.4, 6.5, 4.4, 1.5, '盈富', .78)):
            k.box(cx - half, cx + half, -T, T, z0, z1, 'arch_white')
            k.box(cx - half - .15, cx + half + .15, -T - .15, T + .15, z1 - .2, z1, 'arch_white')
            for sg in (-1, 1):
                f = sg * (T + .02)
                for a, b, c, d in ((-half + .35, half - .35, z0 + .45, z0 + .52), (-half + .35, half - .35, z1 - .55, z1 - .48), (-half + .35, -half + .42, z0 + .45, z1 - .48), (half - .42, half - .35, z0 + .45, z1 - .48)):
                    k.box(cx + a, cx + b, sg * T, f + sg * .04, c, d, 'concrete_light')
                word = words if sg < 0 else ('佛大山卦八' if cx == 0 else ('盈富' if cx < 0 else '和祥'))
                k.text(word, 'kai', size, (cx, f + sg * .02, (z0 + z1) / 2), (-sg, 0, 0), 'letter')
            brackets(k, half * 2 + .8, T * 2, z1, 'beam_red')
            with k.at(cx, 0, z1 + .75):
                roof(k, rl, rd, rise, 'roof_jade', ridge=.8, lift=.45, pitch=.3)
        for cx, w, z0 in ((-9.95, 3.0, 7.4), (9.95, 3.0, 7.4), (-3.95, 2.5, 8.0), (3.95, 2.5, 8.0)):
            for sg in (-1, 1):
                k.box(cx - .95 + (.0 if sg > 0 else 0), cx + .95, -T * .8, T * .8, z0 - .5, z0 + .2, 'arch_white')
            k.box(cx - .9, cx + .9, -T - .5, T + .5, z0 + .2, z0 + .5, 'beam_red')
            with k.at(cx, 0, z0 + .75):
                roof(k, w, 3.4, .95, 'roof_jade', ridge=.76, lift=.3, pitch=.3)
        # 門前石階
        z1 = min(low) - z
        n = max(6, round(-z1 / .17))
        for i in range(n):
            y0 = 3.4 + (9.0 / n) * i
            k.box(-13 - i * .1, 13 + i * .1, y0, y0 + 9.0 / n + .05, z1 - 1.5, z1 * i / n, 'granite', 'b')
        k.box(-13, 13, -4.5, 3.4, -2.5, .0, 'granite', 'b')
        for sx in (-1, 1):
            k.box(sx * 13, sx * 14.2, 1.0, 9.5, -4, .55, 'granite_dark')
            k.box(sx * 14.4, sx * 18.5, 0, 8, -4, 1.0, 'hedge'); k.box(sx * 14.4, sx * 18.5, 8, 11, -4, .1, 'hedge_gold')


def red_arch(k, land):
    x, y = RED_ARCH
    z = float(land.z(x, y))
    with k.at(x, y, z, 50.4):
        for px in (-6.5, -3.9, 3.9, 6.5):
            tall = 6.6 if abs(px) < 5 else 5.5
            for sy in (-.0,):
                k.box(px - .5, px + .5, -.5, .5, -1, .35, 'granite')
                k.tube((px, 0, .3), (px, 0, 1.35), .42, 'arch_white', 16, True)
                k.tube((px, 0, 1.35), (px, 0, tall), .33, 'column_red', 16)
            k.tube((px, -.3, .5), (px, -1.7, 0), .12, 'granite', 8); k.tube((px, .3, .5), (px, 1.7, 0), .12, 'granite', 8)
        for x0, x1, z0, z1, m in ((-3.9, 3.9, 5.0, 5.5, 'beam_blue'), (-3.9, 3.9, 5.5, 5.62, 'column_red'), (-3.9, 3.9, 6.45, 6.95, 'beam_blue')):
            k.box(x0, x1, -.3, .3, z0, z1, m)
        for sx in (-1, 1):
            k.box(sx * 3.9, sx * 6.5, -.28, .28, 4.1, 4.55, 'beam_blue'); k.box(sx * 3.9, sx * 6.5, -.28, .28, 5.05, 5.5, 'beam_blue')
            k.box(sx * 4.4, sx * 6.0, -.12, .12, 4.55, 5.05, 'roof_jade')
        for i in range(12):
            q = -3.6 + 7.2 * i / 11
            if abs(q) > 1.7:
                k.box(q - .2, q + .2, -.14, .14, 5.62, 6.45, 'beam_blue' if i % 2 else 'jade')
        for sg in (-1, 1):
            k.box(-1.65, 1.65, sg * .3, sg * .44, 5.35, 6.65, 'gold'); k.box(-1.52, 1.52, sg * .44, sg * .48, 5.47, 6.53, 'column_red')
            k.text('山卦八', 'kai', .82, (0, sg * .5, 6.0), (-sg, 0, 0), 'letter_gold')
        brackets(k, 8.2, .7, 6.95, 'beam_blue', .55)
        with k.at(0, 0, 7.6):
            roof(k, 10.4, 3.4, 1.35, 'roof_orange', under='beam_blue', ridge=.84, lift=.5, pitch=.26)
        for sx in (-1, 1):
            with k.at(sx * 5.75, 0, 0):
                brackets(k, 2.6, .6, 5.5, 'beam_blue', .5)
            with k.at(sx * 5.9, 0, 6.05):
                roof(k, 4.7, 3.0, 1.1, 'roof_orange', under='beam_blue', ridge=.8, lift=.45, pitch=.26)


def petals(k, r, z0, height, n, width, bulge, lean, mat, edge, shift=0.0, down=False, tip=None):
    """一圈蓮瓣。lean 是瓣尖往外張的量，tip 是瓣尖翻邊的顏色。"""
    for i in range(n):
        a = 2 * math.pi * (i + shift) / n
        half = width * math.pi * r / n
        rows, cols = 12, 12
        pts = []
        for j in range(rows + 1):
            t = j / rows
            w = half * (1 if t < .5 else math.sqrt(max(0, 1 - ((t - .5) / .5) ** 2.6))) * (.86 + .14 * math.sin(math.pi * min(t / .7, 1)))
            for c in range(cols + 1):
                s = -1 + 2 * c / cols
                rr = r + lean * t ** 3 + bulge * math.sqrt(max(0, 1 - s * s)) * math.sin(math.pi * min(.12 + t * .8, 1)) ** .7
                b = a + s * w / r
                pts.append((rr * math.cos(b), rr * math.sin(b), z0 + height * (1 - t if down else t)))
        m = cols + 1
        k.solid(pts, [(j * m + c, j * m + c + 1, (j + 1) * m + c + 1, (j + 1) * m + c) for j in range(rows) for c in range(cols)], mat)
        left, right = [pts[j * m] for j in range(rows + 1)], [pts[j * m + cols] for j in range(rows, -1, -1)]
        k.path(left + right, .045, edge, 6)
        if tip:
            k.path(left[-4:] + right[:4], .13, tip, 8)


def lathe(k, profile, mat, n=64):
    """輪廓 (半徑, 高) 繞一圈。"""
    v = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z) for r, z in profile for i in range(n)]
    k.solid(v, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(profile) - 1) for i in range(n)], mat)


def lotus_base(k):
    k.tube((0, 0, -1.5), (0, 0, .22), 9.5, 'granite', 72, True); k.tube((0, 0, .22), (0, 0, .52), 8.7, 'jade_pale', 72, True); k.tube((0, 0, .5), (0, 0, .66), 8.55, 'petal_pink', 72, True)
    skirt = [(8.45, .64), (8.38, .95), (8.15, 1.3), (7.75, 1.62), (7.3, 1.7)]
    lathe(k, skirt, 'lotus_light', 96)
    for i in range(14):
        a = 2 * math.pi * (i + .5) / 14
        k.path([((r + .03) * math.cos(a + .10 * (1 - t) ** 2), (r + .03) * math.sin(a + .10 * (1 - t) ** 2), z) for t, (r, z) in zip((0, .25, .55, .85, 1), skirt)], .045, 'lotus_dark', 6)
    lathe(k, [(7.15, 1.5), (7.15, 4.7)], 'lotus_dark')
    petals(k, 7.12, 1.62, 3.0, 16, .98, .40, .42, 'lotus', 'lotus_dark', .5, tip='petal_pink')
    petals(k, 7.18, 1.62, 2.86, 16, .97, .62, .30, 'lotus', 'lotus_dark', 0, tip='petal_pink')
    petals(k, 7.62, 4.45, .50, 52, 1.0, .13, .16, 'jade', 'jade', 0, True); k.tube((0, 0, 4.72), (0, 0, 5.0), 7.72, 'jade', 72, True)
    for deg in (22.5, 56, 90, 124, 157.5, -22.5, -56, -90, -124, -157.5):
        a = math.radians(deg)
        c, s = math.cos(a), math.sin(a)
        out = 7.92 if abs(deg) in (22.5, 90, 157.5) else 7.72
        at = lambda r, q, z: (c * r - s * q, s * r + c * q, z)
        k.tube(at(7.1, 0, 2.95), at(out, 0, 2.95), .62, 'lotus_dark', 24); k.disc(at(out - .05, 0, 2.95), .60, 'interior', (c, s, 0), 24)
        for h in (.14, .36):
            for p, q in (((-h, -h), (h, -h)), ((h, -h), (h, h)), ((h, h), (-h, h)), ((-h, h), (-h, -h))):
                k.tube(at(out, p[0], 2.95 + p[1]), at(out, q[0], 2.95 + q[1]), .035, 'granite_dark', 4)
    k.box(9.0, 10.6, -2.6, 2.6, -1, .2, 'granite')


CENSER = 13.0


def censer(k):
    """大佛正前方的銅爐：三足鼎、燈室、兩層塔頂。"""
    m = 'bronze'
    for i in range(3):
        a = 2 * math.pi * i / 3
        k.path([(.42 * math.cos(a), .42 * math.sin(a), .55), (.52 * math.cos(a), .52 * math.sin(a), .25), (.44 * math.cos(a), .44 * math.sin(a), 0)], .1, m, 8)
    lathe(k, [(.05, .4), (.55, .48), (.78, .75), (.80, 1.0), (.66, 1.18), (.74, 1.28), (.05, 1.3)], m, 28)
    for sv in (-1, 1):
        k.path([(0, sv * .72, 1.0), (0, sv * .98, 1.05), (0, sv * 1.0, 1.45), (0, sv * .78, 1.5)], .07, m, 8)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.tube((sx * .32, sy * .32, 1.28), (sx * .32, sy * .32, 2.2), .075, m, 8)
    k.box(-.42, .42, -.42, .42, 1.28, 1.38, m); k.box(-.42, .42, -.42, .42, 2.12, 2.24, m)
    for z, r in ((2.22, .78), (2.78, .62)):
        cone(k, 0, 0, z, r, .42, m, 6)
        k.tube((0, 0, z + .3), (0, 0, z + .62), .26, m, 12, True)
    lathe(k, [(.24, 3.2), (.16, 3.35), (.2, 3.42), (.12, 3.52), (.16, 3.6), (.08, 3.7), (.1, 3.78), (.01, 4.05)], m, 16)


FLIGHT, RISERS, TREAD = 29 / 3, 10, .62


def stair_z(u):
    """大佛前石階的高度：三段，每段十階，中間有平台。"""
    if u <= 15:
        return TOP
    f, r = divmod(min(u, 43.99) - 15, FLIGHT)
    return TOP - (TOP - 55) / 30 * (f * RISERS + min(RISERS, int(r / TREAD) + 1))


def seat(u):
    """往前找最近的一個階緣讓人坐。"""
    f, r = divmod(u - 15, FLIGHT)
    n = min(RISERS - 1, max(1, int(r / TREAD)))
    a = 15 + f * FLIGHT + n * TREAD
    return a - .06, stair_z(a + .1)


def stairs(k, u0, u1, z0, z1, v0, v1, n, mat):
    for i in range(n):
        a = u0 + (u1 - u0) * i / n
        k.box(a, a + (u1 - u0) / n + .02, v0, v1, min(z0, z1) - 1.6, z0 + (z1 - z0) * i / n, mat, 'b')


def rail(k, a, b, mat, h=1.0, step=1.5, bars=3, r=.04):
    a, b = np.array(a, float), np.array(b, float)
    n = max(1, round(float(np.linalg.norm(b - a)) / step))
    for i in range(n + 1):
        p = a + (b - a) * i / n
        k.tube(p, p + (0, 0, h), r * 1.3, mat, 6)
    for j in range(bars):
        o = np.array((0, 0, h * (j + 1) / bars))
        k.tube(a + o, b + o, r, mat, 6)


def balustrade(k, x0, x1, y, z, mat='arch_white', h=1.0):
    n = max(1, round(abs(x1 - x0) / 1.9))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        k.box(x - .11, x + .11, y - .11, y + .11, z, z + h + .15, mat)
    k.box(x0, x1, y - .07, y + .07, z + h - .15, z + h, mat); k.box(x0, x1, y - .05, y + .05, z, z + h * .6, mat)


def corridor(k, land, poly):
    t, u0, u1, v0, v1 = frame(poly)
    w, d = u1 - u0, v1 - v0
    c, s = math.cos(t), math.sin(t)
    cx, cy = (u0 + u1) / 2, (v0 + v1) / 2
    with k.at(cx * c - cy * s, cx * s + cy * c, TOP, math.degrees(t)):
        k.box(-w / 2, w / 2, -d / 2, d / 2, -1.5, .45, 'granite', 'b')
        k.box(-w / 2 + .6, w / 2 - .6, -d / 2 + 2, d / 2 - 2, .45, 4.3, 'plaster_cream', 'b')
        n = round(w / 3.9)
        for sg in (-1, 1):
            for i in range(n + 1):
                x = -w / 2 + .5 + (w - 1) * i / n
                k.tube((x, sg * (d / 2 - .5), .45), (x, sg * (d / 2 - .5), 4.2), .2, 'column_red', 10)
                if i < n:
                    g = (w - 1) / n
                    f = sg * (d / 2 - 1.98)
                    k.face([(x + .7, f, .5), (x + g - .7, f, .5), (x + g - .7, f, 3.3), (x + .7, f, 3.3)], 'glass' if i % 3 else 'column_red', (0, sg, 0))
            k.box(-w / 2 + .3, w / 2 - .3, sg * (d / 2 - .65), sg * (d / 2 - .35), 3.85, 4.35, 'beam_blue')
        with k.at(0, 0, 4.75):
            roof(k, w + 1.8, d + 1.8, 2.7, 'roof_orange', ridge=.84, lift=.45, pitch=.55)


def hall(k, land, poly):
    a = np.array(poly).mean(0)
    u, v = to_uv(*a)
    W, D, F = 38.0, 25.0, 4.7
    # 正面朝大佛
    with k.at(*to_xy(u, v), TOP, TURN - 90):
        k.box(-W / 2 - 3, W / 2 + 3, -D / 2 - 2, D / 2 + 3, -2, 2.4, 'granite_dark', 'b')
        stairs(k, 0, 1, 0, 0, 0, 0, 0, 'granite')
        for sx in (-1, 1):
            for i in range(12):
                k.box(sx * 2.8, sx * 6.6, D / 2 + 3 + .42 * i, D / 2 + 3 + .42 * (i + 1) + .02, -1, 2.4 - .2 * i, 'granite', 'b')
            balustrade(k, sx * 6.8, sx * (W / 2 + 2.8), D / 2 + 2.8, 2.4)
        k.face([(-2.6, D / 2 + 3.05, 2.4), (2.6, D / 2 + 3.05, 2.4), (2.6, D / 2 + 7.6, 0), (-2.6, D / 2 + 7.6, 0)], 'granite', (0, 0, 1))
        k.box(-W / 2 + 2, W / 2 - 2, -D / 2, D / 2 - 3, 2.4, 2.4 + 3 * F, 'brick_tower', 'b')
        cols = [-W / 2 + 2.4 + (W - 4.8) * i / 9 for i in range(10)]
        for x in cols:
            k.tube((x, D / 2 - .4, 2.4), (x, D / 2 - .4, 2.4 + 3 * F), .34, 'column_red', 14)
        for f in range(3):
            z = 2.4 + F * f
            k.box(-W / 2 + 1.6, W / 2 - 1.6, D / 2 - 3.2, D / 2, z + F - 1.0, z + F - .25, 'beam_blue'); k.box(-W / 2 + 1.4, W / 2 - 1.4, D / 2 - 3.2, D / 2 + .3, z + F - .25, z + F, 'column_red')
            if f:
                balustrade(k, -W / 2 + 2, W / 2 - 2, D / 2 - .4, z)
            for i in range(9):
                x = (cols[i] + cols[i + 1]) / 2
                w = 1.2 if i in (3, 4, 5) else .95
                k.face([(x - w, D / 2 - 2.97, z + .1), (x + w, D / 2 - 2.97, z + .1), (x + w, D / 2 - 2.97, z + 3.1), (x - w, D / 2 - 2.97, z + 3.1)], 'interior' if i in (3, 4, 5) else 'glass', (0, 1, 0))
            for sx in (-1, 1):
                for i in range(5):
                    y = -D / 2 + 3 + i * 4
                    f0 = sx * (W / 2 - 1.97)
                    k.face([(f0, y - .8, z + 1), (f0, y + .8, z + 1), (f0, y + .8, z + 3), (f0, y - .8, z + 3)], 'glass', (sx, 0, 0))
        top = 2.4 + 3 * F
        with k.at(0, -.2, top + .3):
            roof(k, W + 2.6, D + 3.2, 2.2, 'roof_orange', ridge=.85, lift=.7, pitch=.6, ornament=False)
        k.box(-W / 2 + 6, W / 2 - 6, -D / 2 + 4, D / 2 - 4, top + .5, top + 3.0, 'column_red', 'b')
        for i in range(5):
            x = -W / 2 + 9 + i * 5
            k.box(x - 1.7, x + 1.7, D / 2 - 4.02, D / 2 - 3.9, top + 1.9, top + 2.8, 'jade')
        with k.at(0, 0, top + 3.2):
            roof(k, W - 7, D - 4, 4.0, 'roof_orange', ridge=.82, lift=.7, pitch=.6)
        for sx in (-1, 1):
            x, y = sx * (W / 2 - .2), D / 2 - 1.6
            # 圓塔身，上面是開敞的八角亭
            k.tube((x, y, 0), (x, y, top - 2.2), 3.1, 'brick_tower', 32, True)
            for z in (4.5, 9.0):
                for a in (math.pi / 2, math.pi / 2 - sx * 1.1):
                    d = (math.cos(a), math.sin(a), 0)
                    k.disc((x + d[0] * 3.12, y + d[1] * 3.12, z), .55, 'arch_white', d, 20); k.disc((x + d[0] * 3.14, y + d[1] * 3.14, z), .44, 'jade_pale', d, 20)
            cone(k, x, y, top - 2.3, 4.1, .8, 'roof_orange'); k.tube((x, y, top - 1.9), (x, y, top - 1.3), 3.0, 'arch_white', 8, True)
            for i in range(8):
                a = math.pi * (i + .5) / 4
                b = a + math.pi / 4
                p, q = (x + 2.6 * math.cos(a), y + 2.6 * math.sin(a)), (x + 2.6 * math.cos(b), y + 2.6 * math.sin(b))
                k.tube((*p, top - 1.3), (*p, top + 1.9), .17, 'column_red', 10)
                for z, r, m in ((top - .5, .06, 'arch_white'), (top + 1.45, .16, 'beam_blue'), (top + 1.75, .16, 'column_red')):
                    k.tube((*p, z), (*q, z), r, m, 6)
            cone(k, x, y, top + 1.8, 4.2, 2.8, 'roof_orange')


def cone(k, x, y, z, r, h, mat, n=8):
    """多角攢尖頂，簷角微翹。"""
    rows = 5
    v = []
    for j in range(rows + 1):
        t = j / rows
        for i in range(n * 2):
            a = math.pi * i / n
            corner = i % 2 == 0
            v.append((x + r * t * (1 if corner else .95) * math.cos(a), y + r * t * (1 if corner else .95) * math.sin(a), z + h * (1 - t) ** 1.5 + (.25 * t ** 3 if corner else 0)))
    m = n * 2
    k.solid(v, [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for j in range(rows) for i in range(m)], mat)
    k.tube((x, y, z + h - .1), (x, y, z + h + 1.1), .22, mat, 8, False, .05); k.blob((x, y, z + h + .5), .3, mat, 1, 1, .05)


def pagoda(k, land, poly):
    x, y = np.array(poly).mean(0)
    with k.at(x, y, TOP - .5):
        k.tube((0, 0, -2), (0, 0, .9), 5.2, 'granite', 8, True)
        z, r = .9, 3.9
        for i in range(4):
            k.tube((0, 0, z), (0, 0, z + 3.4), r, 'plaster_cream', 8, True)
            for j in range(8):
                a = math.pi * (j + .5) / 4
                d = (math.cos(a), math.sin(a))
                q, f = r * .30, r * math.cos(math.pi / 8) + .03
                k.face([(d[0] * f - d[1] * q * s, d[1] * f + d[0] * q * s, z + h) for s, h in ((-1, .4), (1, .4), (1, 2.6), (-1, 2.6))], 'interior' if j % 2 else 'glass', (*d, 0))
            cone(k, 0, 0, z + 3.3, r + 1.3, 1.5 if i < 3 else 3.0, 'roof_orange')
            z, r = z + 3.9, r - .35


def palm_mesh(name, seed, mats, height):
    rnd = random.Random(seed)
    v, f, mi = [], [], []

    def ring_tube(rows, mat, n=9):
        o = len(v)
        for x, z, r in rows:
            v.extend((x + r * math.cos(6.2832 * i / n), r * math.sin(6.2832 * i / n), z) for i in range(n))
        for j in range(len(rows) - 1):
            for i in range(n):
                f.append((o + j * n + i, o + j * n + (i + 1) % n, o + (j + 1) * n + (i + 1) % n, o + (j + 1) * n + i)); mi.append(mat)
    ring_tube([(0, -.5, .34), (.02, height * .1, .27), (.05, height * .45, .29), (.1, height * .83, .19)], 0)
    ring_tube([(.1, height * .83, .2), (.1, height * .88, .22), (.1, height, .1)], 1)
    for i in range(16):
        a, up = i * 2.4 + rnd.uniform(-.2, .2), 1.15 - 1.5 * i / 16
        L = rnd.uniform(3.3, 4.3)
        spine, p, e = [], [.1, 0, height - .15], up
        for j in range(9):
            spine.append(tuple(p))
            p = [p[0] + math.cos(e) * math.cos(a) * L / 8, p[1] + math.cos(e) * math.sin(a) * L / 8, p[2] + math.sin(e) * L / 8]
            e -= .2 + .02 * j
        for j in range(8):
            for q in range(3):
                t = q / 3
                c = [spine[j][n] + (spine[j + 1][n] - spine[j][n]) * t for n in range(3)]
                wide = 1.15 * math.sin(math.pi * min(1, (j + t + 1.2) / 9.2)) ** .6
                for sg in (-1, 1):
                    o = len(v)
                    tip = (c[0] - math.sin(a) * sg * wide + math.cos(a) * .3, c[1] + math.cos(a) * sg * wide + math.sin(a) * .3, c[2] - wide * rnd.uniform(.35, .75))
                    v.extend([tuple(c), (c[0] + math.cos(a) * .13, c[1] + math.sin(a) * .13, c[2] + .02), tip]); f.append((o, o + 1, o + 2)); mi.append(2)
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', mi)
    me.polygons.foreach_set('use_smooth', [True] * len(f))
    return me


class Palms:
    def __init__(self, mats):
        self.mesh = [palm_mesh(f'palm{i}', i, (mats['palm_trunk'], mats['palm_shaft'], mats['foliage']), h) for i, h in enumerate((9.5, 11, 12.5, 8))]
        self.rnd = random.Random(8)

    def plant(self, x, y, z, i=None, scale=1):
        ob = bpy.data.objects.new('palm', self.mesh[self.rnd.randrange(4) if i is None else i])
        ob.location, ob.rotation_euler = (x, y, z), (0, 0, self.rnd.uniform(0, 6.28))
        s = scale * self.rnd.uniform(.92, 1.08)
        ob.scale = (s, s, s)
        bpy.context.scene.collection.objects.link(ob)


def put(name, mesh, x, y, z, deg, scale=1):
    ob = bpy.data.objects.new(name, mesh)
    ob.location, ob.rotation_euler, ob.scale = (x, y, z), (0, 0, math.radians(deg)), (scale,) * 3
    bpy.context.scene.collection.objects.link(ob)


def fountain(k):
    k.tube((0, 0, -.3), (0, 0, .55), 7.0, 'granite', 56); k.tube((0, 0, -.3), (0, 0, .5), 6.4, 'granite', 56)
    ring = lambda r, z: [(r * math.cos(6.2832 * i / 56), r * math.sin(6.2832 * i / 56), z) for i in range(56)]
    for a, b, c, d in zip(ring(6.4, .55), ring(7, .55), ring(7, .55)[1:] + ring(7, .55)[:1], ring(6.4, .55)[1:] + ring(6.4, .55)[:1]):
        k.face([a, b, c, d], 'granite', (0, 0, 1))
    k.flat_poly([p[:2] for p in ring(6.4, 0)], .3, 'water')
    k.tube((0, 0, 0), (0, 0, .75), 4.0, 'plaster_cream', 48, True)
    rnd = random.Random(4)
    for i in range(110):
        a, r = i * 2.4, 3.5 * math.sqrt(i / 110)
        k.blob((r * math.cos(a), r * math.sin(a), .9 + 1.3 * (1 - r / 3.4)), rnd.uniform(.32, .6), 'rock_red', i, .9, .55)
    for i in range(9):
        a = 6.2832 * i / 9
        pts = []
        for j in range(40):
            t = j / 39
            r = 3.4 - 2.0 * math.sin(t * 2.6) + .5 * math.sin(t * 9)
            b = a + .55 * math.sin(t * 7)
            pts.append((r * math.cos(b), r * math.sin(b), 1.0 + 2.0 * t ** 1.6 + .35 * math.sin(t * 8)))
        for p, q, r0, r1 in zip(pts, pts[1:], np.linspace(.05, .17, 39), np.linspace(.053, .173, 39)):
            k.tube(p, q, r0, 'dragon', 8, False, r1)
        h = pts[-1]
        d = (math.cos(a), math.sin(a))
        k.blob(h, .3, 'dragon', i, .85, .35); k.blob((h[0] + d[0] * .32, h[1] + d[1] * .32, h[2] - .05), .2, 'dragon', i + 9, .7, .2)
        for j in range(3, 38, 2):
            p = pts[j]; k.tube(p, (p[0], p[1], p[2] + .3), .07, 'dragon', 4, False, .01)
        for sg in (-1, 1):
            k.tube((h[0] - d[1] * sg * .15, h[1] + d[0] * sg * .15, h[2] + .25), (h[0] - d[0] * .5 - d[1] * sg * .4, h[1] - d[1] * .5 + d[0] * sg * .4, h[2] + .8), .06, 'dragon', 5, False, .01)
    k.tube((0, 0, 2), (0, 0, 3.2), .7, 'rock_red', 10, True, .5); k.tube((0, 0, 3.1), (0, 0, 3.3), .75, 'dragon', 16, True)


def precinct(k, land, mats):
    rnd = random.Random(21)
    with k.at(*BUDDHA, 0, TURN):
        # 上層平台
        k.box(-108, 15, -32, 32, TOP - 3, TOP - .06, 'pavement', 'b')
        k.flat_poly([(-23, -21), (15, -21), (15, 21), (-23, 21)], TOP - .02, 'lawn')
        k.flat_poly([(12.6 * math.cos(a), 12.6 * math.sin(a)) for a in np.linspace(0, 6.2832, 65)[:-1]], TOP, 'paver')
        k.flat_poly([(11, -5), (15, -5), (15, 5), (11, 5)], TOP + .01, 'paver'); k.flat_poly([(-23, -3), (-11, -3), (-11, 3), (-23, 3)], TOP + .01, 'paver')
        k.flat_poly([(-63, -18), (-23, -18), (-23, 18), (-63, 18)], TOP, 'paver_warm')
        for r, m in ((9, 'paver'), (8.2, 'paver_warm'), (4, 'terracotta'), (3.4, 'paver_warm')):
            k.flat_poly([(-43 + r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, 6.2832, 49)[:-1]], TOP + .02 + (9 - r) * .004, m)
        for u in (-17, 11):
            for sv in (-1, 1):
                for a, b, c, d in ((0, 5, 0, .8), (0, .8, 0, 5), (2, 5, 2, 2.8), (2, 2.8, 2, 5)):
                    k.box(u + a - 2, u + b - 2, sv * (12.5 + c), sv * (12.5 + d), TOP - .1, TOP + .75, 'hedge')
        with k.at(0, 0, TOP):
            lotus_base(k)
        for f in range(3):
            for i in range(RISERS):
                a = 15 + f * FLIGHT + i * TREAD
                z = stair_z(a + .1)
                k.box(a, a + TREAD + .01 if i < RISERS - 1 else 15 + (f + 1) * FLIGHT + .01, -9.6, 9.6, z - 1.5, z, 'granite', 'b')
                k.box(a + TREAD - .05, a + TREAD, -9.6, 9.6, z, z + .004, 'granite_dark', 'b')
        with k.at(CENSER, 0, TOP):
            censer(k)
        # 兩側一階一階的草坡
        n = 10
        for i in range(n):
            a, z = 15 + 2.9 * i, TOP - (TOP - 55.0) * i / n
            for sv in (-1, 1):
                k.box(a, a + 2.92, sv * 9.6, sv * 16.5, z - 2.5, z, 'stone_warm', 'b'); k.box(a + .3, a + 2.7, sv * 10.3, sv * 16.2, z, z + .05, 'lawn', 'b'); k.box(a, a + 2.92, sv * 9.5, sv * 10.1, z - 2.5, z + .5, 'stone_warm', 'b')
        for sv in (-1, 1):
            z = TOP - (TOP - 55) * .5
            k.box(26.8, 33.4, sv * 10.6, sv * 14.4, z - 2, z + 1.15, 'stone_warm', 'b')
            k.box(44, 55.6, sv * 8.6, sv * 28, 46, 55, 'stone_warm', 'b')
            k.box(44.5, 55.5, sv * 9.2, sv * 27.6, 55, 55.06, 'lawn', 'b')
            k.box(55.6, 62.4, sv * 8.6, sv * 28, 46, 52.2, 'stone_warm', 'b')
            k.face([(55.6, sv * 8.7, 55), (55.6, sv * 27.9, 55), (61.9, sv * 27.9, 52.3), (61.9, sv * 8.7, 52.3)], 'lawn', (0, 0, 1))
            for v in (8.7, 27.9):
                k.face([(55.6, sv * v, 55), (61.9, sv * v, 52.3), (61.9, sv * v, 52), (55.6, sv * v, 52)], 'stone_warm')
            for i in range(22):
                k.blob((57.0 + .5 * math.sin(i * 1.7), sv * (9.8 + i * .82), 54.9), rnd.uniform(.55, .85), 'hedge_gold' if i % 4 else 'hedge', i, .8, .3)
            with k.at(0, 0, 0, 90):
                balustrade(k, sv * 8.8, sv * 27.8, -55.3, 55, h=1.25)
            for i in range(5):
                k.box(44 + 4 * i, 48.02 + 4 * i, sv * 7.5, sv * 8.7, 46, 55.8 - 1.12 * i, 'stone_warm', 'b')
            for u in (20, 34):
                z = TOP - (TOP - 55) * (u - 15) / 29
                k.tube((u, sv * 17.4, z - 1), (u, sv * 17.4, z + 4.6), .07, 'frame_dark', 8); k.blob((u, sv * 17.4, z + 4.8), .3, 'sign_white', 2, 1, .02)
        stairs(k, 44, 64, 55, ROAD, -7.5, 7.5, 32, 'granite')
        # 馬路和下層廣場
        k.box(63.5, 82, -30, 30, 42, ROAD, 'paver', 'b')
        rail(k, (81.7, -19.5, ROAD), (81.7, 19.5, ROAD), 'arch_white')
        k.box(82, 82.4, -20, 20, 42, ROAD + .1, 'granite')
        for i in range(9):
            v = -17.6 + 4.4 * i
            k.box(82.4, 82.5, v - 1.5, v + 1.5, PLAZA + .8, PLAZA + 2.7, 'arch_white')
        k.box(82.4, 83.4, -19, 19, PLAZA - .5, PLAZA + .5, 'granite')
        for i in range(5):
            v0 = -16 + 6.4 * i
            top = [(82.4, v0 + 6.4 * j / 10, PLAZA + 3.0 + .75 * math.sin(math.pi * j / 10)) for j in range(11)]
            for a, b in zip(top, top[1:]):
                for dz, nz in ((.22, 1), (0, -1)):
                    k.face([(82.4, a[1], a[2] + dz), (82.4, b[1], b[2] + dz), (85.4, b[1], b[2] + dz), (85.4, a[1], a[2] + dz)], 'arch_white', (0, 0, nz))
                k.face([(85.4, a[1], a[2]), (85.4, b[1], b[2]), (85.4, b[1], b[2] + .22), (85.4, a[1], a[2] + .22)], 'arch_white', (1, 0, 0))
        for i in range(6):
            v = -16 + 6.4 * i
            k.box(84.8, 85.2, v - .2, v + .2, PLAZA - .5, PLAZA + 3.1, 'arch_white'); k.box(85.2, 85.45, v - .42, v + .42, PLAZA + 2.95, PLAZA + 3.8, 'arch_red')
        for sv in (-1, 1):
            stairs(k, 82, 91, ROAD, PLAZA, sv * 20.4, sv * 29.6, 20, 'granite')
            k.prism([(82, sv * 19.9), (91.5, sv * 19.9), (91.5, sv * 20.4), (82, sv * 20.4)], 42, PLAZA + 1.0, 'granite')
            rail(k, (82, sv * 20.1, ROAD), (91.5, sv * 20.1, PLAZA + .3), 'arch_white')
        k.flat_poly([(82, -28), (100, -28), (100, 30), (82, 30)], PLAZA - .01, 'paver_warm')
        k.flat_poly([(PC[0] + 25.5 * math.cos(a), PC[1] + 25.5 * math.sin(a)) for a in np.linspace(0, 6.2832, 73)[:-1]], PLAZA, 'paver_warm')
        for u in range(86, 124, 4):
            w = math.sqrt(max(0, 24.5 ** 2 - (u - PC[0]) ** 2))
            k.box(u, u + .07, PC[1] - w, PC[1] + w, PLAZA, PLAZA + .012, 'paver', 'b')
        for v in range(-20, 26, 4):
            w = math.sqrt(max(0, 24.5 ** 2 - (v - PC[1]) ** 2))
            k.box(max(86, PC[0] - w), PC[0] + w, v, v + .07, PLAZA, PLAZA + .012, 'paver', 'b')
        with k.at(PC[0] + .8, PC[1], PLAZA):
            fountain(k)
        # 環抱廣場的弧形建築，屋頂是看台
        A = [math.radians(-104 + 200 * i / 50) for i in range(51)]
        P = lambda r, a, z: (PC[0] + r * math.cos(a), PC[1] + r * math.sin(a), z)
        for i, (a, b) in enumerate(zip(A, A[1:])):
            z0, z1 = PLAZA - 3, PLAZA + 4.0
            k.face([P(29.6, a, z0), P(29.6, b, z0), P(29.6, b, z1 + 1), P(29.6, a, z1 + 1)], 'concrete_light', (math.cos(a), math.sin(a), 0))
            k.face([P(29.3, a, z1), P(29.3, b, z1), P(29.3, b, z1 + 1), P(29.3, a, z1 + 1)], 'concrete_light', (-math.cos(a), -math.sin(a), 0))
            k.face([P(29.3, a, z1 + 1), P(29.3, b, z1 + 1), P(29.6, b, z1 + 1), P(29.6, a, z1 + 1)], 'concrete_light', (0, 0, 1))
            k.face([P(24.4, a, z1), P(24.4, b, z1), P(29.3, b, z1), P(29.3, a, z1)], 'granite', (0, 0, 1))
            k.face([P(24.4, a, z1 - .7), P(24.4, b, z1 - .7), P(24.4, b, z1), P(24.4, a, z1)], 'arch_white', (-math.cos(a), -math.sin(a), 0))
            k.face([P(24.4, a, z1 - .7), P(24.4, b, z1 - .7), P(27, b, z1 - .7), P(27, a, z1 - .7)], 'concrete_light', (0, 0, -1))
            k.face([P(26.8, a, z0), P(26.8, b, z0), P(26.8, b, z1), P(26.8, a, z1)], 'glass' if i % 5 in (1, 2, 3) else 'plaster_cream', (-math.cos(a), -math.sin(a), 0))
            k.tube(P(24.6, a, z1 + 1), P(24.6, b, z1 + 1), .04, 'arch_white', 6); k.tube(P(24.6, a, z1 + .5), P(24.6, b, z1 + .5), .03, 'arch_white', 6)
            if i % 2 == 0:
                k.tube(P(24.7, a, PLAZA - .5), P(24.7, a, z1), .2, 'arch_white', 10); k.tube(P(24.6, a, z1), P(24.6, a, z1 + 1), .04, 'arch_white', 6)
        for a in (A[0], A[-1]):
            k.face([P(24.4, a, PLAZA - 3), P(29.6, a, PLAZA - 3), P(29.6, a, PLAZA + 4), P(24.4, a, PLAZA + 4)], 'concrete_light')
    for e in land.ways:
        if e['id'] in TEMPLE:
            globals()[TEMPLE[e['id']]](k, land, tidy(land.rings(e)[0]))
    # 雕像和椰子樹是獨立物件
    put('buddha', sculpt.make_object('buddha', 'buddha', mats['buddha'], buddha.curls()), *BUDDHA, TOP + 5.0, TURN)
    lion = sculpt.make_object('lion', 'lion', mats['lion_stone'], sculpt.lion_curls())
    for v in (-12.5, 12.5):
        put('lion', lion, *to_xy(30, v), TOP - (TOP - 55) * .5 + 1.15, TURN - (8 if v > 0 else -8))
    palms = Palms(mats)
    for sv, count in ((-1, 5), (1, 7)):
        for i in range(count):
            palms.plant(*to_xy(59 + (i % 2) * 1.2, sv * (11 + 16 * i / (count - 1))), 53.3, (1, 2, 1, 2, 0, 2, 1)[i], 1.05)
    saint = sculpt.make_object('saint', 'saint', mats['saint_stone'])
    put('saint_fountain', sculpt.make_object('saint_gold', 'saint', mats['dragon']), *to_xy(PC[0] + .8, PC[1]), PLAZA + 3.3, TURN, 1.15)
    walk(k, land, saint)
    return palms


def walk(k, land, saint):
    """步道兩側的立像。數量是估的。"""
    import roads
    roads.strip(k, land.walk, -4.4, 4.4, .28, 'paver')
    for d in (-4.6, 4.4):
        roads.strip(k, land.walk, d, d + .2, .4, 'granite')
    seg = [(a, b) for a, b in zip(WALK[1:], WALK[2:3])]
    for (ax, ay), (bx, by) in seg:
        ln = math.dist((ax, ay), (bx, by))
        dx, dy = (bx - ax) / ln, (by - ay) / ln
        for i in range(int(ln / 5.2)):
            s = 4 + i * 5.2
            for sg in (-1, 1):
                x, y = ax + dx * s - dy * sg * 6.1, ay + dy * s + dx * sg * 6.1
                z = float(land.z(x, y))
                deg = math.degrees(math.atan2(dx * -sg, -dy * -sg))
                with k.at(x, y, z, deg):
                    k.box(-.62, .62, -.62, .62, -.6, .85, 'saint_stone', 'b'); k.box(-.72, .72, -.72, .72, .72, .85, 'saint_stone')
                    k.box(.62, .64, -.3, .3, .15, .6, 'terracotta')
                put('saint', saint, x, y, z + .85, deg, .95 + .1 * ((i * 7 + sg) % 3) / 3)


def build(k, land, mats):
    with k.part('film_buddha'):
        palms = precinct(k, land, mats)
    with k.part('film_arches'):
        big_arch(k, land); red_arch(k, land)
    return palms
