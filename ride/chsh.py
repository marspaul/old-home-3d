"""彰化高中：中興路大門、華陽街校門和主要校舍。樣子照公開照片和街景，輪廓照地圖；看不到的面、樓層高和校內鋪面是推測。
座標都用校園自己的（東、北公尺），高度是絕對值。"""
import math
import random

import numpy as np

import clearway
import houses
import nature
import schools
from schools import spot

ORIGIN = spot('ch', 0, 0)
MATS = {
    'chsh_beige': ('#b9ad92', .9, 0, 'plaster', 4.0), 'chsh_teal': ('#5f9ea0', .5, 0, None, 1), 'chsh_rail': ('#a03c3c', .6, 0, None, 1), 'chsh_orange': ('#b9724a', .6, 0, 'tile_brown', 1.2),
    'chsh_rubble': ('#3f3d3a', .95, 0, 'concrete', 1.6), 'chsh_dome': ('#d8d2b8', .6, 0, None, 1), 'chsh_eave': ('#7f7a6e', .95, 0, 'concrete', 3.2), 'chsh_cone': ('#d9481c', .7, 0, None, 1), 'chsh_letter': ('#7a4a33', .6, 0, None, 1)}
OWN = {281748018, 281748026, 300188894, 986070603, 986071547, 383293728, 383293729, 986071190}     # 這幾棟由這裡重做
LAWNS = [(-31, -8, -33, -16.5), (-5.5, 16, -35.3, -16.2)]
PAVED = [(23.2, 31, -35.6, 18.2), (31, 48.6, -35.6, -2), (-104, 23.2, -16, -7.6), (-96, 48, -51.5, -35.6), (-96, -31, -35.6, -16), (-8, -5.5, -35.6, -16), (16, 23.2, -35.6, -16), (1.9, 47, -76, -51.5), (103, 125, -150, -139), (101, 124, -139, -100)]
SIDES = {'n': (0, 1, 0), 's': (0, -1, 180), 'e': (1, 0, -90), 'w': (-1, 0, 90)}
rnd = random.Random(8)


def site(k):
    return k.at(*ORIGIN, 0, -20)


def reserve(occ):
    for a, b, c, d in PAVED:
        for x in np.arange(a + 1, b, 3):
            for y in np.arange(c + 1, d, 3):
                occ.disc(spot('ch', x, y), 2.4)
    for x in np.arange(-64, 23, 3):
        occ.disc(spot('ch', x, 12), 4)
    for x in np.arange(97, 134, 3):
        occ.disc(spot('ch', x, -144), 5)


# ---- 牆面 ----
def side(k, r, s, z, back=0):
    """轉到某一面牆：x 沿牆、+y 朝外、z=0 是地坪。回傳 (座標環境, 牆長)。"""
    e0, e1, n0, n1 = r; dx, dy, deg = SIDES[s]
    e = (e0 + e1) / 2 + dx * ((e1 - e0) / 2 - back); n = (n0 + n1) / 2 + dy * ((n1 - n0) / 2 - back)
    return k.at(e, n, z, deg), (e1 - e0 if dy else n1 - n0)


def glazing(k, a, b, z0, z1, seed, y=0.):
    houses.pane(k, y, 1, a, b, z0, z1, seed)


def unit(k, x, y, z):
    """冷氣室外機。"""
    k.box(x, x + .84, y, y + .34, z, z + .58, 'pvc')
    houses.room(k, [(x + .01, y + .345, z + .01), (x + .83, y + .345, z + .01), (x + .83, y + .345, z + .57), (x + .01, y + .345, z + .57)], 'aircon', (0, 1, 0), .84, rnd)


def grid_wall(k, L, floors, fh, wall='chsh_beige', trim='concrete_light', bay=4.3, deep=.95, cold=True):
    """外露的柱子和水平板圍成一格一格，窗戶退在裡面，板子上放冷氣。"""
    n = max(1, round(L / bay)); g = L / n
    for i in range(n + 1):
        x = max(-L / 2 + .2, min(L / 2 - .2, -L / 2 + g * i)); k.box(x - .2, x + .2, 0, deep, -5, floors * fh + .1, wall)
    for f in range(floors + 1):
        z = f * fh
        k.box(-L / 2, L / 2, 0, deep + .06, z - .16, z, trim)
        k.face([(-L / 2, 0, z - .62), (L / 2, 0, z - .62), (L / 2, deep, z - .16), (-L / 2, deep, z - .16)], wall, (0, .5, -1))
    for f in range(floors):
        for i in range(n):
            x, z = -L / 2 + g * i, f * fh
            glazing(k, x + .34, x + g - .34, z + .98, z + fh - .72, i * 3 + f)
            if cold:
                for q in range(1 + (i * 7 + f * 3) % 2):
                    unit(k, x + .6 + q * 1.25, .3, z + .06)


def corridor(k, L, floors, fh, depth=2.3, trim='concrete_light', wall='tile_white', bay=4.3):
    """走廊：樓板、女兒牆、柱子、教室的門窗。牆在 y=-depth。"""
    n = max(1, round(L / bay)); g = L / n
    for f in range(floors + 1):
        k.box(-L / 2, L / 2, -depth, .02, f * fh - (.42 if f else 4), f * fh, trim)
    for i in range(n + 1):
        x = max(-L / 2 + .22, min(L / 2 - .22, -L / 2 + g * i)); k.box(x - .22, x + .22, -.5, .06, -4, floors * fh, trim)
    for f in range(floors):
        for i in range(n):
            x, z = -L / 2 + g * i, f * fh; y = -depth
            if f:
                k.box(x + .22, x + g - .22, -.18, -.02, z, z + 1.02, wall); k.tube((x + .2, -.1, z + 1.16), (x + g - .2, -.1, z + 1.16), .028, 'steel', 6)
            if i % 2:
                k.face([(x + .4, y + .03, z + .02), (x + 1.35, y + .03, z + .02), (x + 1.35, y + .03, z + 2.15), (x + .4, y + .03, z + 2.15)], 'teal_dark', (0, 1, 0))
                k.box(x + 1.5, x + 1.54, y, y + .4, z + 2.25, z + 2.5, 'arch_white'); glazing(k, x + 1.7, x + g - .35, z + 1.0, z + 2.55, i + f, y)
            else:
                glazing(k, x + .4, x + g - .35, z + 1.0, z + 2.55, i + f, y)
            k.box(x + g * .3, x + g * .7, -1.3, -1.15, z + fh - .5, z + fh - .43, 'frame_white')


def plain_wall(k, L, floors, fh, bay=4.2, trim='concrete_light', seed=0, wide=2.2):
    n = max(1, round(L / bay)); g = L / n
    for f in range(floors):
        k.box(-L / 2, L / 2, 0, .08, f * fh + fh - .2, f * fh + fh, trim)
        for i in range(n):
            x = -L / 2 + g * (i + .5); glazing(k, x - wide / 2, x + wide / 2, f * fh + 1.0, f * fh + 2.6, i + f + seed)


def crown(k, r, z, wall, tanks=1, up=1.05):
    """屋頂：女兒牆、樓梯間、水塔。"""
    e0, e1, n0, n1 = r; t = .2
    k.box(e0 - .3, e1 + .3, n0 - .3, n1 + .3, z - .02, z + .2, 'concrete_light')
    for a in ((e0, e1, n0, n0 + t), (e0, e1, n1 - t, n1), (e0, e0 + t, n0, n1), (e1 - t, e1, n0, n1)):
        k.box(*a, z + .2, z + up, wall)
    for i in range(tanks):
        x, y = e0 + (e1 - e0) * (i + .5) / tanks, (n0 + n1) / 2; w = min(2.6, (n1 - n0) * .3)
        k.box(x - 2.6, x + 2.6, y - w, y + w, z, z + 2.9, wall, 'b'); k.box(x - 2.9, x + 2.9, y - w - .3, y + w + .3, z + 2.9, z + 3.08, 'concrete_light')
        for q in (4.0, 5.9):
            k.tube((x + q, y, z + .5), (x + q, y, z + 2.1), .75, 'steel', 16, True); k.box(x + q - .7, x + q + .7, y - .7, y + .7, z + .2, z + .5, 'concrete_old')


# ---- 校舍 ----
def classrooms(k):
    # 明德樓：朝華陽街這面是外露柱板的格子，中間一座樓梯間
    fh, z = 3.55, 22.2; r = (-104.3, -1.6, -7.2, 4.5)
    k.box(r[0], r[1], r[2] + 2.3, r[3] - .95, z - 7, z + 4 * fh, 'chsh_beige')
    for a, b in ((-104.3, -70.5), (-61.5, -1.6)):
        env, L = side(k, (a, b, r[2], r[3]), 'n', z, .95)
        with env:
            grid_wall(k, L, 4, fh)
    k.box(-70.5, -61.5, 2, r[3] + .5, z - 7, z + 4 * fh + 2.6, 'chsh_beige')
    for f in range(5):
        for x in (-68.6, -64.6):
            k.box(x, x + .9, r[3] + .5, r[3] + .54, z + f * fh + 1.2, z + f * fh + 2.1, 'frame_white'); k.box(x + .07, x + .83, r[3] + .54, r[3] + .56, z + f * fh + 1.27, z + f * fh + 2.03, 'glass')
        k.box(-70.6, -61.4, r[3] + .5, r[3] + .58, z + f * fh - .2, z + f * fh, 'concrete_light')
    env, L = side(k, r, 's', z)
    with env:
        corridor(k, L, 4, fh, wall='chsh_beige')
    for s in 'ew':
        env, L = side(k, (r[0], r[1], r[2] + 2.3, r[3] - .95), s, z)
        with env:
            plain_wall(k, L, 4, fh, 4.4, wide=1.4)
    crown(k, r, z + 4 * fh, 'chsh_beige', 3)
    # 弘道樓
    r, z = (-78.8, 1.7, -64.4, -52), 21.9
    k.box(r[0], r[1], r[2] + .95, r[3] - 2.3, z - 9, z + 4 * fh, 'tile_white')
    env, L = side(k, r, 'n', z)
    with env:
        corridor(k, L, 4, fh)
    env, L = side(k, r, 's', z, .95)
    with env:
        grid_wall(k, L, 4, fh, 'tile_white')
    for s in 'ew':
        env, L = side(k, (r[0], r[1], r[2] + .95, r[3] - 2.3), s, z)
        with env:
            plain_wall(k, L, 4, fh, 4.4, wide=1.4)
    crown(k, r, z + 4 * fh, 'tile_white', 2)
    # 科教大樓
    r, z = (-117, -96.8, -63.2, -15.2), 21.6
    k.box(r[0] + .95, r[1] - .95, r[2], r[3], z - 7, z + 5 * fh, 'chsh_beige')
    for s in 'ew':
        env, L = side(k, r, s, z, .95)
        with env:
            grid_wall(k, L, 5, fh)
    for s in 'ns':
        env, L = side(k, (r[0] + .95, r[1] - .95, r[2], r[3]), s, z)
        with env:
            plain_wall(k, L, 5, fh, 4.6)
    crown(k, r, z + 5 * fh, 'chsh_beige', 2)


def auditorium(k):
    """中正堂：米黃牆、白柱、橘色壁柱，上面一圈暗窗，屋頂是淺淺的白色圓拱。"""
    r, z, H = (49.3, 95.6, -35, -3.6), 24.6, 11.6; e0, e1, n0, n1 = r
    k.box(e0, e1, n0, n1, z - 3, z + H, 'plaster_cream')
    for s in SIDES:
        env, L = side(k, r, s, z); n = round(L / 5.2); g = L / n
        with env:
            for i in range(n + 1):
                x = max(-L / 2 + .4, min(L / 2 - .4, -L / 2 + g * i)); k.box(x - .4, x + .4, 0, .55, -3, 7.9, 'chsh_orange'); k.box(x - .42, x + .42, 0, .6, 7.9, H - .1, 'arch_white')
            k.box(-L / 2, L / 2, 0, .7, 3.55, 4.0, 'arch_white'); k.box(-L / 2, L / 2, 0, .75, 7.55, 8.0, 'arch_white')
            for i in range(n):
                x = -L / 2 + g * i
                if not (s == 'w' and 1 <= i <= n - 2):
                    glazing(k, x + .8, x + g - .8, 1.1, 3.1, i)
                glazing(k, x + .8, x + g - .8, 4.9, 6.9, i + 3)
                k.box(x + .5, x + g - .5, 0, .06, 8.3, 10.5, 'frame_dark'); k.box(x + .58, x + g - .58, .06, .08, 8.4, 10.4, 'glass')
                for q in range(1, 4):
                    k.box(x + g * q / 4 - .03, x + g * q / 4 + .03, .08, .13, 8.4, 10.4, 'frame_white')
            k.box(-L / 2 - 1.1, L / 2 + 1.1, -.2, 1.1, H - .9, H + .9, 'sheet_white')
    # 屋頂圓拱
    cx, cy, a, b, m = (e0 + e1) / 2, (n0 + n1) / 2, (e1 - e0) / 2 + .8, (n1 - n0) / 2 + .8, 10
    p = lambda i, j: (cx + a * (2 * i / m - 1), cy + b * (2 * j / m - 1), z + H + .85 + 4.6 * math.sqrt(max(0, 1 - max(abs(2 * i / m - 1), abs(2 * j / m - 1)) ** 2 * .5 - ((2 * i / m - 1) ** 2 + (2 * j / m - 1) ** 2) * .25)))
    q = {(i, j): p(i, j) for i in range(m + 1) for j in range(m + 1)}; keys = list(q); at = {c: n for n, c in enumerate(keys)}
    for edge, out in zip(([(i, 0) for i in range(m + 1)], [(i, m) for i in range(m + 1)], [(0, j) for j in range(m + 1)], [(m, j) for j in range(m + 1)]), ((0, -1, 0), (0, 1, 0), (-1, 0, 0), (1, 0, 0))):     # 圓拱四邊的弧形牆
        u, v = q[edge[0]], q[edge[-1]]; k.face([(u[0], u[1], z + H - .2)] + [q[c] for c in edge] + [(v[0], v[1], z + H - .2)], 'sheet_white', out)
    k.solid([q[c] for c in keys], [(at[i, j], at[i + 1, j], at[i + 1, j + 1], at[i, j + 1]) for i in range(m) for j in range(m)], 'chsh_dome')
    # 正門門廳，面向校門車道
    env, L = side(k, r, 'w', z)
    with env:
        k.box(-8, 8, 0, 4.4, -2, .15, 'granite'); k.box(-8.4, 8.4, 0, 4.8, 3.6, 4.35, 'arch_white')
        for x in (-7.4, -2.6, 2.6, 7.4):
            k.box(x - .35, x + .35, 3.7, 4.4, .15, 3.6, 'chsh_orange')
        for x in (-5, 0, 5):
            k.box(x - 1.7, x + 1.7, .02, .1, .15, 3.0, 'frame_dark'); k.box(x - 1.6, x - .05, .1, .12, .25, 2.9, 'glass'); k.box(x + .05, x + 1.6, .1, .12, .25, 2.9, 'glass')
        k.text('中正堂', 'kaib', 1.15, (0, 1.12, H - .02), (-1, 0, 0), 'chsh_letter', stretch=1.5)


def zhongxing(k):
    """中興樓：白牆、青綠色橫條窗、外挑的斜屋簷，後面一座白色高塔。"""
    z, fh = 26.4, 3.7; r = (48.8, 95, -71, -48.4)
    for q in (r, (65.5, 77.4, -48.4, -38.8)):
        k.box(*q, z - 9, z + 4 * fh, 'tile_white')
    for q, faces in ((r, 'nsew'), ((65.5, 77.4, -48.4, -38.8), 'new')):
        for s in faces:
            env, L = side(k, q, s, z)
            with env:
                for f in range(4):
                    k.box(-L / 2 + .5, L / 2 - .5, 0, .16, f * fh + .35, f * fh + 1.0, 'chsh_teal'); n = max(2, round((L - 1) / 3.2))
                    for i in range(n):
                        a = -L / 2 + .5 + (L - 1) * i / n; glazing(k, a + .04, a + (L - 1) / n - .04, f * fh + 1.0, f * fh + 2.65, i + f)
    e0, e1, n0, n1 = r; H = z + 4 * fh
    a, b, c = [(e0, n0), (e1, n0), (e1, n1), (e0, n1)], [(e0 - 2.2, n0 - 2.2), (e1 + 2.2, n0 - 2.2), (e1 + 2.2, n1 + 2.2), (e0 - 2.2, n1 + 2.2)], [(e0 + 3, n0 + 3), (e1 - 3, n0 + 3), (e1 - 3, n1 - 3), (e0 + 3, n1 - 3)]
    for i in range(4):
        j = (i + 1) % 4; out = (a[i][0] + a[j][0] - e0 - e1, a[i][1] + a[j][1] - n0 - n1)
        k.face([(*a[i], H - .4), (*a[j], H - .4), (*b[j], H), (*b[i], H)], 'concrete_light', (0, 0, -1)); k.face([(*b[i], H), (*b[j], H), (*b[j], H + .35), (*b[i], H + .35)], 'arch_white', (*out, 0)); k.face([(*b[i], H + .35), (*b[j], H + .35), (*c[j], H + 2.6), (*c[i], H + 2.6)], 'roof_tile', (*out, 40))
    k.box(e0 + 3, e1 - 3, n0 + 3, n1 - 3, H, H + 2.6, 'concrete_light')
    k.box(74, 83, -56, -48.4, H, H + 10, 'tile_white')
    env, L = side(k, (74, 83, -56, -48.4), 'n', H)
    with env:
        for x in (-2.2, 2.2):
            k.box(x - .5, x + .5, 0, .05, 1.5, 8.8, 'glass')


def arts(k):
    """藝能大樓：紅磚色七層，白色窗格一整排。"""
    z, fh = 23.0, 3.7
    for r, faces in (((24.6, 43, -145.4, -109.5), 'sew'), ((22.7, 43.2, -109.5, -78), 'new')):
        k.box(*r, z - 8, z + 7 * fh, 'brick_tower')
        for s in faces:
            env, L = side(k, r, s, z); n = max(2, round(L / 4.6)); g = L / n
            with env:
                for f in range(7):
                    k.box(-L / 2, L / 2, 0, .1, (f + 1) * fh - .22, (f + 1) * fh, 'trim_tan')
                    for i in range(n):
                        x = -L / 2 + g * i; k.box(x + .5, x + g - .5, 0, .07, f * fh + .55, f * fh + 3.1, 'frame_white'); glazing(k, x + .55, x + g - .55, f * fh + 1.25, f * fh + 3.05, i + f, .04)
                        for q in range(3):
                            k.box(x + .6 + (g - 1.2) * q / 3, x + .5 + (g - 1.2) * (q + 1) / 3, .07, .1, f * fh + .63, f * fh + 1.12, 'glass')
        crown(k, r, z + 7 * fh, 'brick_tower', 1)


def yuxian(k):
    """雨賢館：清水混凝土，直條紋和斜線條的牆，厚重往上翹的屋簷。"""
    z = 19.5; r = (47.3, 99.6, -142.8, -100); e0, e1, n0, n1 = r; H = 9.4
    k.box(*r, z - 8, z + H, 'raw_concrete')
    for s in SIDES:
        env, L = side(k, r, s, z)
        with env:
            for i in range(int(L / .95)):     # 直條紋，長短不一
                x = -L / 2 + .3 + .95 * i; lo = rnd.choice((-6, -6, .4, 2.2)); k.box(x, x + .34, 0, .16, lo, H - rnd.choice((1.3, 1.3, 3.2)), 'raw_concrete')
            for i in range(int(L / 4.5)):     # 斜的凸線
                x = -L / 2 + 2 + 4.5 * i; w = rnd.uniform(-1.6, 1.6); a, b = rnd.uniform(-1, 2), rnd.uniform(5, 8); k.face([(x, .24, a), (x + .3, .24, a), (x + w + .3, .24, b), (x + w, .24, b)], 'chsh_eave', (0, 1, 0))
            for i in range(int(L / 4.4)):     # 屋簷下一圈高窗；東面朝校門再多兩排
                x = -L / 2 + 1.2 + 4.4 * i; k.box(x, x + 3.5, .1, .22, H - 1.25, H - .1, 'concrete_dark'); k.box(x + .1, x + 3.4, .22, .24, H - 1.15, H - .2, 'glass')
                if s == 'e':
                    for h in (.9, 4.4):
                        k.box(x - .1, x + 3.6, .1, .2, h - .1, h + 1.9, 'concrete_dark'); glazing(k, x, x + 3.5, h, h + 1.8, i, .2)
            k.box(-L / 2, L / 2, .1, .3, 3.3, 3.7, 'raw_concrete')

    def eave(e0, e1, n0, n1, h, out, lift, thick):
        a, b = [(e0, n0), (e1, n0), (e1, n1), (e0, n1)], [(e0 - out, n0 - out), (e1 + out, n0 - out), (e1 + out, n1 + out), (e0 - out, n1 + out)]
        for i in range(4):
            j = (i + 1) % 4; o = (a[i][0] + a[j][0] - e0 - e1, a[i][1] + a[j][1] - n0 - n1)
            k.face([(*a[i], h), (*a[j], h), (*b[j], h + lift), (*b[i], h + lift)], 'chsh_eave', (0, 0, -1)); k.face([(*b[i], h + lift), (*b[j], h + lift), (*b[j], h + lift + thick), (*b[i], h + lift + thick)], 'chsh_eave', (*o, 0))
        k.flat_poly(b, h + lift + thick, 'roof_old')
    eave(*r, z + H, 3.4, .9, .75)
    # 中間高起來的觀眾廳和舞台塔，正面掛館名
    k.box(56, 84, -136, -108, z + H, z + H + 4.6, 'raw_concrete'); eave(56, 84, -136, -108, z + H + 4.6, 1.2, .4, .5)
    k.box(60, 76, -126, -108, z + H + 4, z + H + 8.4, 'brick_tower'); k.box(59.6, 76.4, -126.4, -107.6, z + H + 8.4, z + H + 8.75, 'concrete_light')
    k.box(83, 96, -146.1, -142.8, z - 3, z + H + 3.4, 'raw_concrete')
    for i in range(14):
        k.box(83.2 + i * .93, 83.5 + i * .93, -146.25, -146.1, z - 3, z + H + 3.2 - (i % 3) * .8, 'raw_concrete')
    k.text('雨賢館', 'kaib', 1.5, (89.5, -146.3, z + H + 1.9), (1, 0, 0), 'chsh_letter', stretch=1.35)


# ---- 中興路大門 ----
def bent(k, e, n, z, h, bend, rise, w=.36, d=.5):
    """折角水泥柱：下面直的，上面往旁邊折。"""
    k.prism([(e - w, n - d), (e + w, n - d), (e + w, n + d), (e - w, n + d)], z - 2, z + h, 'raw_concrete')
    t = e + bend; q = w * .72; v = [(e - w, n - d, z + h), (e + w, n - d, z + h), (e + w, n + d, z + h), (e - w, n + d, z + h), (t - q, n - d, z + h + rise), (t + q, n - d, z + h + rise * .86), (t + q, n + d, z + h + rise * .86), (t - q, n + d, z + h + rise)]
    if bend < 0:
        v[4:] = [(t - q, n - d, z + h + rise * .86), (t + q, n - d, z + h + rise), (t + q, n + d, z + h + rise), (t - q, n + d, z + h + rise * .86)]
    c = np.mean(v, 0)
    for f in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)):
        k.face([v[i] for i in f], 'raw_concrete', tuple(np.mean([v[i] for i in f], 0) - c))


def lattice(k, a, b, h=1.45, unit_w=.5):
    """不鏽鋼伸縮門：一節一節的門字框，中間交叉。"""
    n = max(1, round(math.dist(a[:2], b[:2]) / unit_w)); p = lambda t, up: tuple(a[i] + (b[i] - a[i]) * t for i in (0, 1)) + (a[2] + (b[2] - a[2]) * t + up,)
    for i in range(n):
        t, m, u = i / n, (i + .5) / n, (i + 1) / n
        k.path([p(t, .08), p(t, h - .12), p((t + m) / 2, h), p(m, h - .12), p(m, .08)], .02, 'steel', 5); k.tube(p(t, .2), p(u, h - .3), .012, 'steel', 4); k.tube(p(u, .2), p(t, h - .3), .012, 'steel', 4)
        k.box(p(t, 0)[0] - .05, p(t, 0)[0] + .05, a[1] - .06, a[1] + .06, p(t, 0)[2], p(t, .1)[2], 'black')


def south_gate(k, g):
    N = -143.2; z = lambda e, n=N: g(e, n)
    # 左邊：校名牆接在雨賢館轉角，牆腳一個圓拱洞
    z0 = z(101)
    k.box(99.6, 104.2, N - .5, N + .3, z0 - 2, z0 + 4.6, 'plaster_white'); k.box(99.4, 104.4, N - .6, N + .4, z0 + 4.6, z0 + 4.8, 'concrete_light')
    k.box(96.4, 99.6, N - 3.6, N - .4, z0 - 2, z0 + 3.0, 'raw_concrete'); k.box(97.1, 98.9, N - 3.63, N - 3.6, z0 - .1, z0 + 1.1, 'black'); k.disc((98, N - 3.62, z0 + 1.1), .9, 'black', (0, -1, 0), 24, False)
    k.text('彰化高中', 'kaib', .74, (101.9, N - .52, z0 + 3.7), (1, 0, 0), 'chsh_letter')
    for i in range(3):
        k.box(100.4 + i * 1.1, 101.1 + i * 1.1, N - .54, N - .5, z0 + .8, z0 + 2.3, ('sgn_teal', 'sgn_cream', 'sgn_navy')[i])
    bent(k, 105, N, z(105), 2.3, 1.7, 1.9); bent(k, 110.6, N, z(110.6), 2.5, -1.9, 2.1)
    lattice(k, (105.5, N, z(105.5)), (110.1, N, z(110.1)))
    # 警衛亭：白磁磚，三層水泥板疊起來的屋頂
    zb = z(112.8); b = (111.2, 114.6, N - 1.5, N + 1.9)
    k.box(*b, zb - 2, zb + 2.95, 'tile_white'); m = ((b[0] + b[1]) / 2, (b[2] + b[3]) / 2)
    for s in 'swe':
        env, L = side(k, b, s, zb)
        with env:
            glazing(k, -.1, 1.35, 1.0, 2.2, 3)
    k.box(b[0] + .15, b[0] + 1.3, b[2] - .04, b[2], zb + .9, zb + 2.2, 'sgn_navy'); k.box(b[0] - .04, b[0], b[2] + .3, b[2] + .8, zb + .6, zb + 2.7, 'sgn_orange'); k.vtext('彰化高中', 'kaib', .36, (b[0] - .05, b[2] + .55, zb + 2.42), (0, -1, 0), 'arch_white')
    for w, h0, h1 in ((2.5, 2.95, 3.2), (2.1, 4.0, 4.28), (1.6, 4.28, 4.5)):
        k.box(m[0] - w, m[0] + w, m[1] - w, m[1] + w, zb + h0, zb + h1, 'chsh_eave')
    k.box(m[0] - 1.3, m[0] + 1.3, m[1] - 1.3, m[1] + 1.3, zb + 3.2, zb + 4.0, 'glass')
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box(m[0] + sx * 1.45 - .14, m[0] + sx * 1.45 + .14, m[1] + sy * 1.45 - .14, m[1] + sy * 1.45 + .14, zb + 3.2, zb + 4.0, 'chsh_eave')
    # 右邊：大折角柱一對，後面兩根最高的對著折
    bent(k, 115.7, N, z(115.7), 4.6, 2.5, 3.3, .42, .55); bent(k, 125.4, N, z(125.4), 4.4, -2.5, 3.0, .42, .55)
    lattice(k, (116.2, N, z(116.2)), (124.9, N, z(124.9)))
    bent(k, 119.4, N + 9, z(119.4, N + 9), 12.4, .5, 1.0, .29, .5); bent(k, 122.0, N + 9, z(122, N + 9), 12.4, -.7, 1.0, .29, .5)
    k.box(117.6, 124, N + 7.6, N + 10.6, z(121, N + 9) - 2, z(121, N + 9) + .45, 'granite'); hedge(k, [(118 + i * .8, N + 9.1) for i in range(8) if i not in (1, 2, 5)], g, .55, .45)
    # 黑石擋土牆
    zw = z(127, N); k.box(126.1, 133, N - 1.8, N - .6, zw - 3, zw + 4.8, 'chsh_rubble'); k.box(126.1, 127.2, N - .6, N + 12, zw - 3, zw + 4.8, 'chsh_rubble'); k.box(126, 133.1, N - 1.9, N - .5, zw + 4.8, zw + 4.95, 'concrete_old')
    for i in range(60):
        x, h = 126.3 + rnd.random() * 6.2, zw + rnd.random() * 4.4; w = rnd.uniform(.2, .5); k.box(x, x + w, N - 1.88, N - 1.8, h, h + rnd.uniform(.15, .35), 'chsh_rubble')


# ---- 華陽街校門 ----
def hedge(k, spots, g, r, up):
    for i, (e, n) in enumerate(spots):
        k.blob((e, n, g(e, n) + up), r, 'hedge', i % 7, .8, .25)


def wave(t):
    """波浪磚牆的高度：一個大弧、兩個小弧輪著來。"""
    u = t % 5.4; bump = lambda c, w, h: h * (1 - abs((u - c) / w) ** 2.3) ** 1.6 if abs(u - c) < w else 0
    return .42 + bump(1.35, 1.35, .98) + bump(3.35, .75, .42) + bump(4.7, .7, .34)


def north_wall(k, g):
    a, b = (21.8, 14.2), (-62, 11.2); L = math.dist(a, b); at = lambda t: (a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L)
    base = lambda t: max(g(*at(t)) + .35, float(np.interp(at(t)[0], [-62, 0, 22], [21.1, 23.4, 24.0])))
    street = lambda t: g(at(t)[0], at(t)[1] + 2) - .5
    n = int(L / .22); row = [(at(L * i / n), base(L * i / n), wave(L * i / n), street(L * i / n)) for i in range(n + 1)]
    for (p, z0, h0, s0), (q, z1, h1, s1) in zip(row, row[1:]):
        for s, o in ((1, .11), (-1, -.11)):
            k.face([(p[0], p[1] + o, z0), (q[0], q[1] + o, z1), (q[0], q[1] + o, z1 + h1), (p[0], p[1] + o, z0 + h0)], 'brick', (0, s, 0))
        # 白色的波浪壓頂
        for o, d in ((.17, 1), (-.17, -1)):
            k.face([(p[0], p[1] + o, z0 + h0 - .1), (q[0], q[1] + o, z1 + h1 - .1), (q[0], q[1] + o, z1 + h1 + .09), (p[0], p[1] + o, z0 + h0 + .09)], 'arch_white', (0, d, 0))
        k.face([(p[0], p[1] - .17, z0 + h0 + .09), (q[0], q[1] - .17, z1 + h1 + .09), (q[0], q[1] + .17, z1 + h1 + .09), (p[0], p[1] + .17, z0 + h0 + .09)], 'arch_white', (0, 0, 1)); k.face([(p[0], p[1] + .11, z0 + h0 - .1), (q[0], q[1] + .11, z1 + h1 - .1), (q[0], q[1] + .17, z1 + h1 - .1), (p[0], p[1] + .17, z0 + h0 - .1)], 'arch_white', (0, 0, -1))
    m = int(L / 2.2)
    for i in range(m):
        (t, u) = (L * i / m, L * (i + 1) / m); p, q = at(t), at(u); z0, z1 = base(t), base(u); s0, s1 = min(street(t), z0 - .3), min(street(u), z1 - .3); w0, w1 = .3 + (z0 - s0) * .16, .3 + (z1 - s1) * .16
        k.face([(p[0], p[1] + .3, z0), (q[0], q[1] + .3, z1), (q[0], q[1] + w1, s1), (p[0], p[1] + w0, s0)], 'concrete_old', (0, 1, .3))     # 往外斜的擋土牆
        k.face([(p[0], p[1] - .3, z0), (q[0], q[1] - .3, z1), (q[0], q[1] + .3, z1), (p[0], p[1] + .3, z0)], 'arch_white', (0, 0, 1)); k.face([(p[0], p[1] - .3, z0 - 4), (q[0], q[1] - .3, z1 - 4), (q[0], q[1] - .3, z1), (p[0], p[1] - .3, z0)], 'concrete_old', (0, -1, 0))
        k.face([(p[0], p[1] + .3, z0 - .16), (q[0], q[1] + .3, z1 - .16), (q[0], q[1] + .31, z1), (p[0], p[1] + .31, z0)], 'arch_white', (0, 1, 0))
        # 紅欄杆和一對一對的圓環
        for h in (1.28, 1.72):
            k.tube((p[0], p[1], z0 + h), (q[0], q[1], z1 + h), .025, 'chsh_rail', 6)
        for j in range(5):
            v = t + (u - t) * j / 5; c = at(v); zz = base(v); k.tube((c[0], c[1], zz + wave(v) - .1), (c[0], c[1], zz + 1.76), .016, 'chsh_rail', 5)
        for j in (1.5, 3.5):
            v = t + (u - t) * j / 5; c = at(v); zz = base(v)
            for h in (1.5, 1.06):
                if h - .16 > wave(v):
                    k.path([(c[0] + .15 * math.cos(x), c[1], zz + h + .15 * math.sin(x)) for x in np.linspace(0, 2 * math.pi, 13)], .018, 'chsh_rail', 5)
    for i in range(31):     # 修剪過的長條樹籬
        e, n = 21 - i * 1.5, 15.75 - i * .054; h = g(e - .75, n); k.box(e - 1.5, e, n - .5, n + .5, h - .3, h + .74 + .05 * (i % 3), 'hedge')
        hedge(k, [(e - .3 - .5 * q, n + (.36 if q % 2 else -.3)) for q in range(3)], g, .3, .7)
    e, n = b; k.box(e - .35, e + .25, n - .35, n + .35, base(L) - 4, base(L) + 2.1, 'arch_white')
    for i in range(24):
        e = 21 - i * 2; k.box(e - 2, e, 16.6 - (21 - e) * .036, 16.75 - (21 - e) * .036, g(e, 16.6) - .5, g(e, 16.6) + .13, 'concrete_old')
    # 再往西是水泥擋土牆
    for i in range(20):
        e = -62 - i * 2.1; k.box(e - 2.1, e, 10.6 - i * .076, 10.9 - i * .076, g(e, 11) - 2, g(e, 12) + 2.5, 'raw_concrete')


def north_gate(k, g):
    # 校門柱：右邊一對白的，左邊一根直式校名
    z = g(22.6, 14)
    for e, n, w, h in ((22.6, 14.3, .55, 2.7), (23.3, 12.4, .4, 3.4)):
        k.box(e - w, e + w, n - w, n + w, z - 1, z + h, 'arch_white'); k.box(e - w - .08, e + w + .08, n - w - .08, n + w + .08, z + h, z + h + .12, 'concrete_light')
    lattice(k, (23.4, 10.6, z), (23.4 + .01, 7.6, z))
    k.box(20.4, 22.8, 5.0, 5.3, z - 1, z + 3.6, 'arch_white'); k.disc((21.6, 5.31, z + 2.5), .82, 'frame_dark', (0, 1, 0), 32); k.disc((21.6, 5.33, z + 2.5), .76, 'sign_white', (0, 1, 0), 32)
    for i in range(12):
        a = i * math.pi / 6; k.tube((21.6 + .62 * math.sin(a), 5.35, z + 2.5 + .62 * math.cos(a)), (21.6 + .7 * math.sin(a), 5.35, z + 2.5 + .7 * math.cos(a)), .02, 'black', 4)
    for a, r, w in ((-.9, .36, .03), (.95, .56, .02)):
        k.tube((21.6, 5.37, z + 2.5), (21.6 + r * math.sin(-a), 5.37, z + 2.5 + r * math.cos(a)), w, 'black', 4)
    zp = g(31.6, 10); k.box(31.1, 32.3, 8.9, 10.1, zp - 1, zp + 6.6, 'arch_white'); k.box(32.4, 32.9, 8.6, 9.6, zp - 1, zp + 7.4, 'arch_white')
    k.vtext('國立彰化高級中學', 'kaib', .58, (31.7, 10.12, zp + 5.1), (-1, 0, 0), 'chsh_letter', 1.08); k.vtext('國立彰化高級中學', 'kaib', .58, (31.08, 9.5, zp + 5.1), (0, -1, 0), 'chsh_letter', 1.08)
    for c, nrm in (((31.7, 10.12, zp + 5.95), (0, 1, 0)), ((31.08, 9.5, zp + 5.95), (-1, 0, 0))):
        k.disc(c, .36, 'letter_gold', nrm, 24)
    # 警衛室
    r = (32.6, 39.2, -1.4, 7.8); zg = g(33, 6); k.box(*r, zg - 2, zg + 3.0, 'arch_white'); k.box(r[0] - .9, r[1] + .4, r[2] - .4, r[3] + .9, zg + 3.0, zg + 3.35, 'arch_white')
    for s in 'nw':
        env, L = side(k, r, s, zg)
        with env:
            for i in range(3):
                a = -L / 2 + .6 + (L - 1.2) * i / 3; glazing(k, a + .05, a + (L - 1.2) / 3 - .05, 1.05, 2.35, i)
            k.box(-L / 2, L / 2, 0, .05, 0, .5, 'granite')
    k.box(35, 36.4, 3, 4.4, zg + 3.35, zg + 4.2, 'pvc'); unit(k, 37, 6.4, zg + 3.4)
    # 公布欄、交通錐
    zc = g(42, 11); k.box(40.4, 44.2, 10.0, 10.3, zc - 1, zc + 2.5, 'arch_white'); k.box(40.9, 43.7, 10.3, 10.34, zc + .7, zc + 2.1, 'teal_dark'); k.box(40.2, 44.4, 9.7, 10.8, zc + 2.5, zc + 2.65, 'arch_white')
    for e, n in ((33.4, 12.4), (34.9, 13.4), (36.6, 14.2), (30.9, 7.6)):
        h = g(e, n) + .05; k.box(e - .2, e + .2, n - .2, n + .2, h, h + .04, 'black'); k.tube((e, n, h + .04), (e, n, h + .7), .15, 'chsh_cone', 12, True, .03); k.tube((e, n, h + .34), (e, n, h + .48), .099, 'sign_white', 12, False, .07)
    # 圍牆後的鐵皮棚和白鐵櫃
    zs = g(14, 11) + .1
    for e in (8, 12.3, 16.6, 20.6):
        k.tube((e, 12.6, zs - 1), (e, 12.6, zs + 3.1), .05, 'rust', 8); k.tube((e, 9.6, zs - 1), (e, 9.6, zs + 2.7), .05, 'rust', 8)
    k.face([(7.4, 9.1, zs + 2.68), (21.2, 9.1, zs + 2.68), (21.2, 13.1, zs + 3.2), (7.4, 13.1, zs + 3.2)], 'sheet_green', (0, 0, 1)); k.face([(7.4, 9.1, zs + 2.6), (21.2, 9.1, zs + 2.6), (21.2, 13.1, zs + 3.12), (7.4, 13.1, zs + 3.12)], 'rust', (0, 0, -1))
    for i in range(7):
        e = 8.4 + i * 1.7; k.box(e, e + 1.6, 9.7, 10.4, zs - .6, zs + 2.0, 'pvc'); k.box(e + .78, e + .82, 10.4, 10.42, zs + .1, zs + 1.9, 'metal_grey')


def grounds(k, land):
    c = lambda a, b, n0, n1: [spot('ch', *p) for p in ((a, n0), (b, n0), (b, n1), (a, n1))]
    for i, (a, b, n0, n1) in enumerate(PAVED):
        clearway.drape(k, land, c(a, b, n0, n1), 'asphalt' if i in (0, 8, 9) else 'paver', .07)
    for a, b, n0, n1 in LAWNS:
        clearway.drape(k, land, c(a, b, n0, n1), 'lawn', .1)
    g = lambda e, n: float(land.z(*spot('ch', e, n)))
    with site(k):
        for a, b, n0, n1 in LAWNS:
            for i in range(int((b - a) / 2)):
                x = a + 2 * i
                for n in (n0, n1):
                    k.box(x, x + 2, n - .1, n + .1, g(x + 1, n) - .3, g(x + 1, n) + .22, 'granite')
        # 司令台
        z = land.fields['ch']; k.box(-63.5, -50.5, -80, -71.5, z - 1, z + 1.2, 'concrete_light'); k.box(-63.5, -50.5, -72, -71.5, z + 1.2, z + 5.2, 'plaster_white'); k.box(-64.3, -49.7, -81, -71, z + 5.2, z + 5.6, 'sheet_white')
        for e in (-62.8, -51.2):
            k.box(e - .2, e + .2, -79.7, -79.3, z + 1.2, z + 5.2, 'arch_white')
    row = lambda name, pts: nature.scatter(name, None, [(*spot('ch', e, n), g(e, n) - .15, s, rnd.uniform(0, 6.28)) for e, n, s in pts])
    row('broad1', [(2.5, 7.6, 1.0), (-3.5, 9, .8), (46, 4.5, .8), (129, -139, .8)]); row('broad4', [(46.5, 14.5, 1.0), (43.5, 16.8, .8), (50, 15, 1.0), (131, -141.5, 1.0), (128.8, -134, 1.05)])
    row('broad0', [(-26, -24, .7), (-13, -22, .75), (0, -22, .7), (10, -29, .75), (-22, 9, .6), (-36, 8.6, .6)]); row('broad3', [(-66, 13, .95), (-78, 12.4, .85), (-91, 12, .9), (95, -147.4, .4), (88, -147.6, .42), (80, -147.8, .4)])


def build(k, land):
    grounds(k, land); g = lambda e, n: float(land.z(*spot('ch', e, n)))
    with site(k):
        classrooms(k); auditorium(k); zhongxing(k); arts(k); yuxian(k); south_gate(k, g); north_wall(k, g); north_gate(k, g)


def gate_free(p):
    """兩個校門口前面不停車。"""
    if not p[0].startswith(('car', 'scooter')):
        return True
    x, y = p[1] - ORIGIN[0], p[2] - ORIGIN[1]; c, s = math.cos(math.radians(20)), math.sin(math.radians(20)); e, n = x * c - y * s, x * s + y * c
    return not ((-6 < e < 40 and -36 < n < 25) or (94 < e < 132 and -157 < n < -100))


def install():
    """接進原本的學校模組：這幾棟和大門改由這裡做。"""
    for i in OWN:
        schools.STYLE[i] = lambda k, r, z: None
    schools.ch_gate = build; old = schools.reserve

    def both(occ):
        old(occ); reserve(occ)
    schools.reserve = both
