"""騎車高度看得到的街屋：騎樓、鐵捲門、招牌、冷氣、鐵窗。輪廓來自地圖，店家和外觀都是推測，招牌只寫行業不寫店名。"""
import math
import random

import numpy as np

import city
from geo import inside

ARC = 2.5
SIGNS = 48          # 招牌文字圖集：一格一種，由網頁畫出來
SIGN_MATS = ['sgn_red', 'sgn_navy', 'sgn_green', 'sgn_yellow', 'sgn_white', 'sgn_white', 'sgn_orange', 'sgn_teal', 'sgn_cream']
scooters = []       # (x, y, z, deg)，交給 life 的機車模型
old_house = city.house


def sign_uv(k, pts, mat, normal, n, tall):
    """pts 依序是左下、右下、右上、左上。圖集左半是橫式、右半是直式，uv 直接給。"""
    if (pts[1][0] - pts[0][0]) * -normal[1] + (pts[1][1] - pts[0][1]) * normal[0] < 0:  # 從正面看要由左往右
        pts = [pts[1], pts[0], pts[3], pts[2]]
    k.face(pts, mat, normal)
    v, f, u = k.flat[(k.group, mat)]
    if tall:
        c, r = n % 24, n // 24
        u0, u1, v0, v1 = (c) / 24, (c + 1) / 24, .5 - (r + 1) / 4, .5 - r / 4
    else:
        c, r = n % 4, n // 4
        u0, u1, v0, v1 = c / 4, (c + 1) / 4, 1 - (r + 1) / 24, 1 - r / 24
    # face() 可能為了朝向把點倒過來，照實際座標對回去
    want = {tuple(round(q, 4) for q in k.place(p)): c for p, c in zip(pts, ((u0, v0), (u1, v0), (u1, v1), (u0, v1)))}
    got = [want[tuple(round(q, 4) for q in v[i])] for i in f[-1]]
    u[-4:] = got


ROOMS = 12
near_cells, tally = set(), dict(fine=0, plain=0)


def set_fine(lines, stations):
    """主要道路兩側和車站附近的房子做全套細節，其他做簡單版，不然記憶體和下載量都撐不住。"""
    x0, x1 = min(p[0] for p in stations) - 250, max(p[0] for p in stations) + 250
    y0, y1 = min(p[1] for p in stations) - 250, max(p[1] for p in stations) + 250
    spots = [(p, 45) for p in stations]
    for kind, half, pts, *_ in lines:
        if kind not in ('primary', 'secondary', 'tertiary'):
            continue
        for a, b in zip(pts, pts[1:]):
            m = max(1, int(math.dist(a[:2], b[:2]) / 6))
            spots += [((a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m), 12 + half) for i in range(m + 1)]
    for (x, y, *_), r in spots:
        if x0 < x < x1 and y0 < y < y1:
            c = int(r // 6) + 1; near_cells.update((int(x // 6) + i, int(y // 6) + j) for i in range(-c, c + 1) for j in range(-c, c + 1) if math.hypot(i, j) * 6 <= r + 3)


def is_fine(p):
    return (int(p[0] // 6), int(p[1] // 6)) in near_cells


def room(k, pts, kind, normal, width, rnd, part=(0, 1)):
    """玻璃：uv 是在房間裡的位置，室內由網頁算出來。同一間的幾片玻璃共用一間房。"""
    if (pts[1][0] - pts[0][0]) * -normal[1] + (pts[1][1] - pts[0][1]) * normal[0] < 0:
        pts, part = [pts[1], pts[0], pts[3], pts[2]], (1 - part[1], 1 - part[0])
    k.face(pts, kind, normal)
    v, f, u = k.flat[(k.group, kind)]
    want = {tuple(round(q, 4) for q in k.place(p)): c for p, c in zip(pts, ((part[0], 0), (part[1], 0), (part[1], 1), (part[0], 1)))}
    u[-4:] = [want[tuple(round(q, 4) for q in v[i])] for i in f[-1]]


def slab(k, q, n, s0, s1, o0, o1, z0, z1, mat, back=False):
    """貼在牆上的方塊：正面、兩側、上下。"""
    d = (n[1], -n[0], 0)
    k.face([q(s0, o1, z0), q(s1, o1, z0), q(s1, o1, z1), q(s0, o1, z1)], mat, n)
    for s, sg in ((s0, -1), (s1, 1)):
        k.face([q(s, o0, z0), q(s, o1, z0), q(s, o1, z1), q(s, o0, z1)], mat, tuple(-c * sg for c in d))
    for z, sg in ((z0, -1), (z1, 1)):
        k.face([q(s0, o0, z), q(s1, o0, z), q(s1, o1, z), q(s0, o1, z)], mat, (0, 0, sg))


def window(k, q, n, a, b, z0, z1, trim, rnd, split=True):
    """一樘窗：窗框凸出牆面，玻璃退在裡面。"""
    d, e, deep = (n[1], -n[0], 0), .055, .13
    if not is_fine(q((a + b) / 2, 0, 0)):
        tally['plain'] += 1; k.face([q(a - e, .03, z0 - e), q(b + e, .03, z0 - e), q(b + e, .03, z1 + e), q(a - e, .03, z1 + e)], trim, n)
        cut = (a + b) / 2; kind = f'room_home{rnd.randrange(ROOMS)}'
        for s0, s1, part in ((a, cut - .025, (0, .49)), (cut + .025, b, (.51, 1))):
            room(k, [q(s0, .05, z0), q(s1, .05, z0), q(s1, .05, z1), q(s0, .05, z1)], kind, n, b - a, rnd, part)
        return
    tally['fine'] += 1
    F = lambda s0, s1, o, y0, y1, m: k.face([q(s0, o, y0), q(s1, o, y0), q(s1, o, y1), q(s0, o, y1)], m, n)
    for s0, s1, y0, y1 in ((a - e, a, z0 - e, z1 + e), (b, b + e, z0 - e, z1 + e), (a, b, z0 - e, z0), (a, b, z1, z1 + e)):
        F(s0, s1, deep, y0, y1, trim)
    for s, sg in ((a, 1), (b, -1), (a - e, -1), (b + e, 1)):   # 內外側面
        k.face([q(s, .015, z0 - e), q(s, deep, z0 - e), q(s, deep, z1 + e), q(s, .015, z1 + e)], trim, tuple(-c * sg for c in d))
    k.face([q(a, .015, z0), q(b, .015, z0), q(b, deep, z0), q(a, deep, z0)], trim, (0, 0, 1)); k.face([q(a, .015, z1), q(b, .015, z1), q(b, deep, z1), q(a, deep, z1)], trim, (0, 0, -1))
    k.face([q(a - e, .015, z1 + e), q(b + e, .015, z1 + e), q(b + e, deep, z1 + e), q(a - e, deep, z1 + e)], trim, (0, 0, 1))
    room(k, [q(a, .03, z0), q(b, .03, z0), q(b, .03, z1), q(a, .03, z1)], f'room_home{rnd.randrange(ROOMS)}', n, b - a, rnd)
    parts = max(2, round((b - a) / .85)); top = z0 + (z1 - z0) * .7
    for i in range(1, parts):
        s = a + (b - a) * i / parts; F(s - .028, s + .028, .07 if i % 2 else .085, z0, z1, trim)
    if split and z1 - z0 > 1.2:
        F(a, b, .09, top - .025, top + .025, trim)


def pane(k, y, s, a, b, z0, z1, seed):
    """學校教室的推窗：牆在 y、朝 s，框凸出來、玻璃後面是教室。"""
    e = .07; o = lambda d: y + s * d
    for x0, x1, h0, h1 in ((a, a + e, z0, z1), (b - e, b, z0, z1), (a, b, z0, z0 + e), (a, b, z1 - e, z1), (a, b, z0 + (z1 - z0) * .68, z0 + (z1 - z0) * .68 + .05)):
        k.box(x0, x1, y, o(.11), h0, h1, 'frame_white')
    k.box(a - .08, b + .08, y, o(.2), z0 - .08, z0, 'concrete_light')
    n = max(2, round((b - a) / .85))
    for i in range(1, n):
        x = a + (b - a) * i / n; k.box(x - .025, x + .025, y, o(.08 if i % 2 else .06), z0, z1, 'frame_white')
    room(k, [(a, o(.03), z0), (b, o(.03), z0), (b, o(.03), z1), (a, o(.03), z1)], f'room_home{seed % ROOMS}', (0, s, 0), b - a, None)


def aircon(k, q, n, s, z, rnd):
    """分離式冷氣室外機：格柵風扇貼圖，加架子和一條管子。"""
    if not is_fine(q(s, 0, 0)):
        return
    w, h, o0, o1 = .82, .56, .12, .44
    slab(k, q, n, s, s + w, o0, o1, z, z + h, 'pvc')
    room(k, [q(s + .01, o1 + .004, z + .01), q(s + w - .01, o1 + .004, z + .01), q(s + w - .01, o1 + .004, z + h - .01), q(s + .01, o1 + .004, z + h - .01)], 'aircon', n, w, rnd)
    for x in (s + .1, s + w - .14):
        slab(k, q, n, x, x + .04, 0, o1, z - .05, z, 'rust')
    slab(k, q, n, s + w + .04, s + w + .09, 0, .05, z + .1, z + 1.1 + rnd.random(), 'pvc')


def bars(k, q, n, a, b, z0, z1, o, rnd):
    """台式鐵窗：直條、橫條、兩側、底板和小雨棚，裡面有時放盆栽。"""
    if not is_fine(q((a + b) / 2, 0, 0)):
        return
    m = rnd.choice(['metal_grey', 'steel', 'frame_white', 'frame_green'])
    F = lambda s0, s1, oo, y0, y1: k.face([q(s0, oo, y0), q(s1, oo, y0), q(s1, oo, y1), q(s0, oo, y1)], m, n)
    d = (n[1], -n[0], 0)
    for i in range(int((b - a) / .13) + 1):
        s = min(a + i * .13, b - .018); F(s, s + .018, o, z0, z1)
    for z in (z0, z0 + (z1 - z0) * .36, z0 + (z1 - z0) * .7, z1):
        slab(k, q, n, a, b, o - .015, o + .015, z - .014, z + .014, m)
    for s, sg in ((a, -1), (b, 1)):
        for i in range(4):
            x = .03 + (o - .06) * i / 3; k.face([q(s, x, z0), q(s, x + .02, z0), q(s, x + .02, z1), q(s, x, z1)], m, tuple(-c * sg for c in d))
        for z in (z0, z1):
            k.face([q(s, 0, z - .014), q(s, o, z - .014), q(s, o, z + .014), q(s, 0, z + .014)], m, tuple(-c * sg for c in d))
    k.face([q(a, 0, z0), q(b, 0, z0), q(b, o, z0), q(a, o, z0)], 'metal_grey', (0, 0, 1)); k.face([q(a, 0, z0 - .01), q(b, 0, z0 - .01), q(b, o, z0 - .01), q(a, o, z0 - .01)], 'metal_grey', (0, 0, -1))
    if rnd.random() < .45:
        for _ in range(rnd.randint(1, 3)):
            s, r = rnd.uniform(a + .2, b - .2), rnd.uniform(.11, .2)
            slab(k, q, n, s - .09, s + .09, o - .3, o - .1, z0, z0 + .16, 'terracotta'); x, y, zz = q(s, o - .2, z0 + .16)
            k.blob((x, y, zz + r * .7), r, rnd.choice(['leaf_a', 'leaf_b', 'leaf_c']), rnd.randrange(999))


def awning(k, q, n, a, b, z, o, mat):
    """遮雨棚：斜板、前緣、兩支撐桿。"""
    d = (n[1], -n[0], 0); y = z - o * .3
    k.face([q(a, 0, z), q(b, 0, z), q(b, o, y), q(a, o, y)], mat, (0, 0, 1))
    if not is_fine(q(a, 0, 0)):
        return
    k.face([q(a, 0, z - .015), q(b, 0, z - .015), q(b, o, y - .015), q(a, o, y - .015)], mat, (0, 0, -1))
    k.face([q(a, o, y - .09), q(b, o, y - .09), q(b, o, y), q(a, o, y)], mat, n)
    for s, sg in ((a + .04, -1), (b - .04, 1)):
        k.face([q(s, 0, z - .5), q(s, 0, z - .46), q(s, o - .04, y), q(s, o - .04, y - .04)], 'metal_grey', tuple(-c * sg for c in d))


def side_windows(k, a, b, z, floors, rnd, rate, wide):
    """側面和背面的窗，取代空拍版貼平的窗。"""
    ln = math.dist(a, b)
    if ln < 1.8:
        return
    n = ((b[1] - a[1]) / ln, (a[0] - b[0]) / ln, 0)
    q = lambda s, o, h: (a[0] + (b[0] - a[0]) * s / ln + n[0] * o, a[1] + (b[1] - a[1]) * s / ln + n[1] * o, h)
    c = max(1, round(ln / wide)); g = ln / c; w = min(g * .62, 1.9)
    trim, cage = rnd.choice(['frame_white', 'frame_white', 'frame_beige', 'frame_dark']), rnd.random() < .45
    for f in range(1, floors):
        base = z + .4 + city.FLOOR * f
        for j in range(c):
            if rnd.random() > rate:
                continue
            m = g * (j + .5); s0, s1 = m - w / 2, m + w / 2
            if max(ground(a, b, n, ln, s0, s1, (.2,))) > base + .7:     # 埋在坡裡的窗不畫
                continue
            window(k, q, n, s0, s1, base + .82, base + 2.23, trim, rnd)
            r = rnd.random()
            if cage and r < .28:
                bars(k, q, n, s0 - .08, s1 + .08, base + .7, base + 2.35, .42, rnd)
            elif r < .55:
                awning(k, q, n, s0 - .12, s1 + .12, base + 2.52, .62, rnd.choice(['metal_cream', 'metal_green', 'sheet_white', 'metal_grey']))
            if r > .8 and s1 + 1.0 < ln:
                aircon(k, q, n, s1 + .08, base + .3, rnd)


def front_bay(k, up, n, s0, s1, floors, wall, rnd, b0, foot):
    """一間店面：up(s, o, h) 是沿牆 s、往外 o、高 h。b0 是這一間的地面比整棟低多少，foot 是地基要做到多深。"""
    w, top = s1 - s0, 3.35 - b0
    q = lambda s, o, h: up(s, o, h + b0)     # 一樓的東西跟著這一間的地面
    F = lambda a, b, o, z0, z1, m: k.face([q(a, o, z0), q(b, o, z0), q(b, o, z1), q(a, o, z1)], m, n)
    d = (n[1], -n[0], 0)
    # 騎樓地板、天花板、柱子
    k.face([q(s0, .05, .16), q(s1, .05, .16), q(s1, -ARC, .16), q(s0, -ARC, .16)], rnd.choice(['tile_floor_a', 'tile_floor_b', 'pavement']), (0, 0, 1))
    F(s0, s1, .05, foot - b0, .16, 'concrete_light')
    for s, sg in ((s0, -1), (s1, 1)):     # 隔壁地面比較低的時候，側面也要封起來
        k.face([q(s, .05, foot - b0), q(s, .05, .16), q(s, -ARC, .16), q(s, -ARC, foot - b0)], 'concrete_light', tuple(-c * sg for c in d))
    k.face([q(s0, 0, top), q(s1, 0, top), q(s1, -ARC, top), q(s0, -ARC, top)], 'ceiling', (0, 0, -1))
    post = rnd.choice([wall, wall, 'tile_white', 'concrete_light'])
    for a, b in ((s0, s0 + .24), (s1 - .24, s1)):
        F(a, b, 0, .16, top, post)
        for s, sg in ((a, -1), (b, 1)):
            k.face([q(s, 0, .16), q(s, -.45, .16), q(s, -.45, top), q(s, 0, top)], post, tuple(-c * sg for c in d))
    # 店面
    fine = detail.on_route(q((s0 + s1) / 2, 0, 0)); kind = rnd.random() * (.93 if fine else 1) + (.07 if fine else 0)
    a, b, o = s0 + .12, s1 - .12, -ARC + .02
    F(s0, s1, -ARC, .16, top, wall)
    if kind < (.24 if is_fine(q((a + b) / 2, 0, 0)) else .42):
        F(a, b, o, .16, 2.85, rnd.choice(['shutter', 'shutter', 'shutter_dark', 'shutter_slate']))
        F(a, b, o + .05, 2.85, 3.15, 'frame_dark')
    elif kind < .88:
        room(k, [q(a, o, .16), q(b, o, .16), q(b, o, 2.9), q(a, o, 2.9)], f'room_shop{rnd.randrange(ROOMS)}', n, b - a, rnd)
        trim = rnd.choice(['frame_white', 'steel', 'steel', 'frame_dark'])
        for i in range(4):
            s = a + (b - a) * i / 3
            slab(k, q, n, s - .035, s + .035, o, o + .08, .16, 2.9, trim)
        slab(k, q, n, a, b, o, o + .07, 2.3, 2.38, trim); slab(k, q, n, a, b, o, o + .09, .16, .3, rnd.choice([trim, 'metal_grey', 'tile_brown'])); slab(k, q, n, a, b, o, o + .08, 2.88, 3.0, trim)
        for _ in range(0 if fine else rnd.randint(0, 3)):  # 門口的貨架、冰箱、紙箱
            s, ww, hh = rnd.uniform(a + .3, max(a + .31, b - .9)), rnd.uniform(.5, .9), rnd.uniform(.5, 1.5)
            m = rnd.choice(['cloth_red', 'cloth_blue', 'plaster_white', 'cardboard', 'metal_grey', 'cloth_green', 'cloth_yellow'])
            F(s, s + ww, o + .5, .16, .16 + hh, m)
            k.face([q(s, o + .5, .16 + hh), q(s + ww, o + .5, .16 + hh), q(s + ww, o, .16 + hh), q(s, o, .16 + hh)], m, (0, 0, 1))
            for e, sg in ((s, -1), (s + ww, 1)):
                k.face([q(e, o + .5, .16), q(e, o, .16), q(e, o, .16 + hh), q(e, o + .5, .16 + hh)], m, tuple(-c * sg for c in d))
    else:
        F(a, b, o, .16, 2.3, 'teal_dark'); F((a + b) / 2 - .03, (a + b) / 2 + .03, o + .03, .16, 2.3, 'frame_white')
        F(a, b, o, 2.4, 3.0, 'glass')
    if fine:
        F(s0, s1, .03, top + .01, top + .09, 'concrete_light')
        for i in range(2):     # 騎樓天花板的燈管
            c = s0 + w * (i + .5) / 2; k.face([q(c - .6, -ARC * .5 - .05, top - .03), q(c + .6, -ARC * .5 - .05, top - .03), q(c + .6, -ARC * .5 + .05, top - .03), q(c - .6, -ARC * .5 + .05, top - .03)], 'lamp_glow', (0, 0, -1))
        detail.doorway(q, n, s0, s1, -ARC, rnd)
        if .24 < kind < .88 and rnd.random() < .22:
            detail.flag(k, q, n, s0 + .3, rnd, sign_uv, rnd.choice(['sgn_red', 'sgn_yellow', 'sgn_orange', 'sgn_navy']), rnd.randrange(SIGNS))
    if rnd.random() < .42 and w > 3:
        lean = rnd.uniform(-10, 10)
        for i in range(rnd.randint(1, 3)):
            x, y, z = q(s0 + .8 + i * .84, -1.15, .17)
            if s0 + .8 + i * .84 < s1 - .6:
                scooters.append((x, y, z, math.degrees(math.atan2(n[1], n[0])) - 90 + lean + rnd.uniform(-1.5, 1.5)))
    q = up     # 招牌以上跟整棟對齊
    shop = kind < .88 and rnd.random() < (.94 if fine else .82)
    if shop:
        z0, z1 = 3.45, 3.45 + rnd.uniform(.75, 1.05)
        m, t = rnd.choice(SIGN_MATS), rnd.randrange(SIGNS)
        e, f, o = s0 + .12, s1 - .12, .22
        mid, half = (e + f) / 2, min((f - e) / 2, (z1 - z0) * 2.9)
        sign_uv(k, [q(mid - half, o, z0), q(mid + half, o, z0), q(mid + half, o, z1), q(mid - half, o, z1)], m, n, t, False)
        plain = m.replace('sgn_', 'sgp_')
        for x0, x1 in ((e, mid - half), (mid + half, f)):
            if x1 - x0 > .02:
                F(x0, x1, o, z0, z1, plain)
        if fine:     # 招牌鋁框和上面的投射燈
            for a0, a1, h0, h1 in ((e, f, z0, z0 + .045), (e, f, z1 - .045, z1), (e, e + .045, z0, z1), (f - .045, f, z0, z1)):
                slab(k, q, n, a0, a1, o, o + .035, h0, h1, 'steel')
            for i in range(3):
                c = e + (f - e) * (i + .5) / 3; k.tube(q(c, 0, z1 + .12), q(c, .62, z1 + .2), .012, 'metal_dark', 5); slab(k, q, n, c - .11, c + .11, .56, .68, z1 + .1, z1 + .2, 'metal_dark'); k.face([q(c - .1, .57, z1 + .095), q(c + .1, .57, z1 + .095), q(c + .1, .67, z1 + .095), q(c - .1, .67, z1 + .095)], 'lamp_glow', (0, 0, -1))
        for z, nz in ((z0, -1), (z1, 1)):
            k.face([q(e, 0, z), q(f, 0, z), q(f, o, z), q(e, o, z)], 'metal_grey', (0, 0, nz))
        for s, sg in ((e, -1), (f, 1)):
            k.face([q(s, 0, z0), q(s, o, z0), q(s, o, z1), q(s, 0, z1)], 'metal_grey', tuple(-c * sg for c in d))
        if floors > 1 and rnd.random() < .5:
            tall = min(rnd.uniform(2.2, 3.6), floors * 3.2 - 3.0)
            wide, z0 = tall / 5.4, 4.6
            s, m = rnd.choice((s0 + .2, s1 - .2)), rnd.choice(SIGN_MATS)
            p = lambda x, o, h: q(s + x, .25 + o, z0 + h)
            for x, sg in ((-.09, 1), (.09, -1)):
                o0, o1 = (0, wide) if sg < 0 else (wide, 0)
                sign_uv(k, [p(x, o0, 0), p(x, o1, 0), p(x, o1, tall), p(x, o0, tall)], m, tuple(c * sg for c in d), t, True)
            k.face([p(-.09, wide, 0), p(.09, wide, 0), p(.09, wide, tall), p(-.09, wide, tall)], 'metal_grey', n)
            k.face([p(-.09, 0, tall), p(.09, 0, tall), p(.09, wide, tall), p(-.09, wide, tall)], 'metal_grey', (0, 0, 1))
            k.face([p(-.09, 0, 0), p(.09, 0, 0), p(.09, wide, 0), p(-.09, wide, 0)], 'metal_grey', (0, 0, -1))
    elif rnd.random() < .5:
        m = rnd.choice(city.SHEETS)
        k.face([q(s0 + .05, 0, 3.6), q(s1 - .05, 0, 3.6), q(s1 - .05, 1.1, 3.25), q(s0 + .05, 1.1, 3.25)], m, (0, 0, 1))


def upstairs(k, q, n, s0, s1, floors, rnd):
    """二樓以上：整排窗、陽台、鐵窗、冷氣。"""
    w, d = s1 - s0, (n[1], -n[0], 0)
    F = lambda a, b, o, z0, z1, m: k.face([q(a, o, z0), q(b, o, z0), q(b, o, z1), q(a, o, z1)], m, n)
    style, trim = rnd.random(), rnd.choice(['frame_white', 'frame_white', 'frame_beige', 'frame_dark', 'frame_green'])
    for f in range(1, floors):
        z = .4 + city.FLOOR * f
        if style < .3:  # 陽台
            m, g, o = rnd.choice(['tile_white', 'concrete_light', 'plaster_cream']), rnd.random(), .9
            window(k, q, n, s0 + .3, s1 - .3, z + .12, z + 2.3, trim, rnd, False)
            F(s0 + .05, s1 - .05, o, z - .12, z + .95, m)
            k.face([q(s0 + .05, 0, z - .12), q(s1 - .05, 0, z - .12), q(s1 - .05, o, z - .12), q(s0 + .05, o, z - .12)], 'ceiling', (0, 0, -1))
            k.face([q(s0 + .05, o - .12, z + .95), q(s1 - .05, o - .12, z + .95), q(s1 - .05, o, z + .95), q(s0 + .05, o, z + .95)], 'concrete_old', (0, 0, 1))
            for s, sg in ((s0 + .05, -1), (s1 - .05, 1)):
                k.face([q(s, 0, z - .12), q(s, o, z - .12), q(s, o, z + .95), q(s, 0, z + .95)], m, tuple(-c * sg for c in d))
            if g < .35:  # 鐵窗
                for i in range(int(w / .14)):
                    s = s0 + .1 + i * .14
                    F(s, s + .02, o - .02, z + .95, z + 2.6, 'steel')
                for h in (1.35, 1.95, 2.58):
                    slab(k, q, n, s0 + .05, s1 - .05, o - .035, o - .005, z + h, z + h + .03, 'steel')
                k.face([q(s0, 0, z + 2.75), q(s1, 0, z + 2.75), q(s1, o + .25, z + 2.55), q(s0, o + .25, z + 2.55)], rnd.choice(city.SHEETS), (0, 0, 1))
            elif g < .7:
                for i in range(rnd.randint(2, 5)):
                    s, r = rnd.uniform(s0 + .3, s1 - .3), rnd.uniform(.16, .3)
                    x, y, zz = q(s, o - .1, z + 1.05)
                    k.blob((x, y, zz + r * .4), r, rnd.choice(['leaf_a', 'leaf_b', 'leaf_c']), rnd.randrange(999))
        else:
            c = max(1, round(w / 2.4)) if style < .8 else 1
            g = w / c
            for j in range(c):
                a, b = s0 + g * j + g * .14, s0 + g * (j + 1) - g * .14
                window(k, q, n, a, b, z + .84, z + 2.31, trim, rnd)
                k.face([q(a - .15, 0, z + .76), q(b + .15, 0, z + .76), q(b + .15, .2, z + .74), q(a - .15, .2, z + .74)], 'concrete_light', (0, 0, 1)); k.face([q(a - .15, .2, z + .68), q(b + .15, .2, z + .68), q(b + .15, .2, z + .74), q(a - .15, .2, z + .74)], 'concrete_light', n)
                r = rnd.random()
                if r < .27:
                    bars(k, q, n, a - .05, b + .05, z + .7, z + 2.42, .46, rnd); awning(k, q, n, a - .1, b + .1, z + 2.62, .62, rnd.choice(city.SHEETS))
                elif r < .5:
                    awning(k, q, n, a - .1, b + .1, z + 2.68, .75, rnd.choice(['metal_cream', 'metal_green', 'sheet_white', 'metal_grey']))
                if .42 < r < .74 and f > 1:     # 二樓的位置是招牌
                    aircon(k, q, n, b - .85, z + .1, rnd)
    if rnd.random() < .5:  # 落水管
        slab(k, q, n, s1 - .13, s1 - .05, 0, .09, .2, floors * city.FLOOR + .3, 'pvc')
    if rnd.random() < .6:  # 外露的水管、電線管
        for _ in range(rnd.randint(1, 3)):
            s, t = rnd.uniform(s0 + .1, s1 - .2), rnd.uniform(.5, 1) * (floors * city.FLOOR - 3.6)
            slab(k, q, n, s, s + .035, 0, .04, 3.4, 3.4 + max(.5, t), rnd.choice(['pvc', 'metal_grey', 'wire']))
    if rnd.random() < .5:  # 電錶箱
        s = s0 + rnd.uniform(.3, .8); slab(k, q, n, s, s + .34, 0, .14, 3.55, 4.0, 'meter_green')


land = None


def ground(a, b, n, ln, s0, s1, outs):
    """牆邊 s0～s1 這一段的地面高度。"""
    s = np.linspace(s0, s1, max(2, int((s1 - s0) / 1.5) + 2)); return [float(z) for o in outs for z in land.z(a[0] + (b[0] - a[0]) * s / ln + n[0] * o, a[1] + (b[1] - a[1]) * s / ln + n[1] * o)]


def house(k, poly, z0, zmin, h, floors, wall, rnd, front, rate=.62, roof='flat'):
    """面馬路的那一側換成騎樓店面，其他牆面和屋頂沿用空拍版。"""
    sides, rim, face_road = [], [], []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        ln = math.dist(a, b)
        n = ((b[1] - a[1]) / ln, (a[0] - b[0]) / ln, 0); here = ground(a, b, n, ln, 0, ln, (.3,)); rim += here
        if ln > 2.5 and front(((a[0] + b[0]) / 2 + n[0] * 5, (a[1] + b[1]) / 2 + n[1] * 5)):
            face_road += ground(a, b, n, ln, 0, ln, (.3, -ARC) if floors > 1 else (.3,))
        road = ln > 3.2 and floors > 1 and front(((a[0] + b[0]) / 2 + n[0] * 5, (a[1] + b[1]) / 2 + n[1] * 5))
        back = ((a[0] + b[0]) / 2 - n[0] * (ARC + 1), (a[1] + b[1]) / 2 - n[1] * (ARC + 1))
        sides.append((a, b, ln, n, bool(road and inside(poly, np.array(back[0]), np.array(back[1])))))
    # 面路的房子以路邊最高的地面為準，其他取中間；地基一律做到最低點以下
    z0, zmin = (max(face_road) + .12 if face_road else float(np.median(rim))), min(rim + face_road)
    # 同一面牆前面落差太大（懸崖邊），不開店面，直接一道牆到地
    sides = [(a, b, ln, n, road and min(ground(a, b, n, ln, 0, ln, (.3,))) + .12 - z0 > -2.2) for a, b, ln, n, road in sides]
    if roof != 'temple':
        for a, b, ln, n, road in sides:
            mid = ((a[0] + b[0]) / 2 + n[0] * 1.2, (a[1] + b[1]) / 2 + n[1] * 1.2)
            if not road and ln > 2 and detail.on_route(mid):
                detail.side_wall(k, lambda s, o, hh, a=a, b=b, ln=ln, n=n: (a[0] + (b[0] - a[0]) * s / ln + n[0] * o, a[1] + (b[1] - a[1]) * s / ln + n[1] * o, z0 + hh), n, ln, floors, random.Random(int(abs(a[0] * 31 + a[1] * 17) * 10)), h, lambda s, a=a, b=b, ln=ln, n=n: max(ground(a, b, n, ln, s, s, (.3,))) - z0, zmin - z0)
    if not any(s[4] for s in sides) or roof == 'temple' or floors > 12:
        return old_house(k, poly, z0, zmin, h, floors, wall, rnd, front, rate, roof)
    walls = {}

    def hook(a, b):
        return next(s for s in sides if s[0] == a and s[1] == b)
    old_face, old_windows = k.face, city.windows

    def face(pts, mat, normal=None):
        # 原本整面牆和一樓店面由下面重畫，屋頂照舊
        if len(pts) == 4 and mat == wall and pts[0][2] == zmin - 1 and pts[2][2] == z0 + h:
            s = hook(tuple(pts[0][:2]), tuple(pts[1][:2]))
            if s[4]:
                return walls.setdefault(s[0], s)
        old_face(pts, mat, normal)

    def windows(kk, a, b, z, fl, r, rt, wide):
        if not hook(a, b)[4]:
            old_windows(kk, a, b, z, fl, r, rt, wide)
    k.face, city.windows = face, windows
    try:
        old_house(k, poly, z0, zmin, h, floors, wall, rnd, lambda p: False, rate, roof)
    finally:
        k.face, city.windows = old_face, old_windows
    for a, b, ln, n, road in sides:
        if not road:
            continue
        q = lambda s, o, hh, a=a, b=b, ln=ln, n=n: (a[0] + (b[0] - a[0]) * s / ln + n[0] * o, a[1] + (b[1] - a[1]) * s / ln + n[1] * o, z0 + hh)
        k.face([q(0, 0, 3.35), q(ln, 0, 3.35), q(ln, 0, h), q(0, 0, h)], wall, n)
        m = max(1, round(ln / 4.8))
        for j in range(m):
            s0, s1 = ln * j / m, ln * (j + 1) / m; b0 = min(0, max(-3., max(ground(a, b, n, ln, s0, s1, (.3, -ARC))) + .12 - z0))
            front_bay(k, q, n, s0, s1, floors, wall, rnd, b0, zmin - 1 - z0)
            upstairs(k, q, n, ln * j / m, ln * (j + 1) / m, floors, rnd)


city.house, city.windows = house, side_windows
import detail  # noqa: E402  互相會用到
