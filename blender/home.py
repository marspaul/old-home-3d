"""老家本體。原點在面馬路的西側牆角，X 往東沿馬路，Y 往馬路為正，屋身在 -Y。
尺寸由 2009、2016、2024 三個街景點聯合反推鏡頭後量出，沒有實測。"""
import math
import random

from contextlib import contextmanager

from mathutils import Matrix

import rooftop

W = 4.82
FLOORS = [3.5, 6.8, 10.1]
ROOF = 13.4
PARAPET = 14.4
# 一樓比最早估的矮，二樓以上整組往下放
DROP = -.25
# 店裡地坪比馬路高半公尺，騎樓本身就是斜坡。局部座標的馬路面在 BASE
LIFT = .5
BASE = -LIFT
SHOP_Y, SHOP_Z, CURB_Z = -2.9, .03, -.43
WALL_Y = -.95
# 側牆進深照慈生街三張街景縮短；頂樓那組是照舊進深畫的，整組一起縮
SQUEEZE = .86
DEPTH = 12.1 * SQUEEZE
HOLES = (1.14, 2.39, 3.65)
PILASTERS = [d * SQUEEZE for d in (.97, 4.65, 8.13, 11.7)]
WEST, EAST, FRONT = (0, -1, 0), (0, 1, 0), (-1, 0, 0)


@contextmanager
def scaled(k, x=1, y=1, z=1):
    old = k.m
    k.m = old @ Matrix.Diagonal((x, y, z, 1))
    yield
    k.m = old


def floor_z(y):
    """騎樓地坪高度：店門到柱腳是斜的，再往外是一小段緩坡。"""
    if y < SHOP_Y:
        return SHOP_Z
    if y < 0:
        return SHOP_Z + (CURB_Z - SHOP_Z) * (y - SHOP_Y) / -SHOP_Y
    return max(BASE, CURB_Z - .04 * y)


def ramp(k, x0, x1, y0, z0, y1, z1, mat, base=BASE):
    """沿 Y 傾斜的地坪，y1 是靠馬路那端。"""
    k.face([(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)], mat, (0, 0, 1))
    k.face([(x0, y1, base), (x1, y1, base), (x1, y1, z1), (x0, y1, z1)], mat, (0, 1, 0))
    for x, n in ((x0, -1), (x1, 1)):
        k.face([(x, y0, base), (x, y1, base), (x, y1, z1), (x, y0, z0)], mat, (n, 0, 0))


def diamond(cx, cz, w=.25, h=.115):
    return [(cx - w, cz), (cx, cz - h), (cx + w, cz), (cx, cz + h)]


def circle(cx, cz, r=.1, n=18):
    return [(cx + r * math.cos(2 * math.pi * i / n), cz + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def light_box(k, x0, x1, y0, y1, z0, z1, face, frame='rust', edge=None):
    k.box(x0, x1, y0, y1, z0, z1, face)
    e = .035
    for a, b in ((y0 - e, y0 + e), (y1 - e, y1 + e)):
        k.box(x0 - .015, x1 + .015, a, b, z0 - e, z1 + e, frame)
    for a, b in ((z0 - e, z0 + e), (z1 - e, z1 + e)):
        k.box(x0 - .015, x1 + .015, y0, y1, a, b, frame)
    if edge:
        k.box(x0 - .02, x1 + .02, y1 + e, y1 + e + .012, z0 - e, z1 + e, edge)
        k.box(x0 - .02, x1 + .02, y0, y1, z0 - e - .012, z0 - e, edge)


def both_sides(k, x0, x1, y, z, text, font, size, mat, stretch=1.0):
    k.text(text, font, size, (x0 - .03, y, z), WEST, mat, stretch=stretch)
    k.text(text, font, size, (x1 + .03, y, z), EAST, mat, stretch=stretch)


def two_rows(k, x0, x1, y0, y1, z0, z1, rows, tail, size, ink, row_size=.21):
    """小字燈箱：一邊兩行、一邊一行，兩面的左右相反。"""
    mid, c, w = (z0 + z1) / 2, (y0 + y1) / 2, y1 - y0
    for x, u, s in ((x0 - .03, WEST, 1), (x1 + .03, EAST, -1)):
        for t, dz in zip(rows, (.13, -.13)):
            k.text(t, 'hei', row_size, (x, c + s * w * .27, mid + dz), u, ink)
        k.text(tail, 'hei', size, (x, c - s * w * .2, mid), u, ink)


def ac_unit(k, x, y, z):
    k.box(x, x + .8, y, y + .32, z, z + .58, 'pvc')
    k.disc((x + .3, y + .335, z + .29), .22, 'frame_dark', (0, 1, 0))
    for r in (.08, .15, .21):
        k.path([(x + .3 + r * math.cos(t * math.pi / 8), y + .345, z + .29 + r * math.sin(t * math.pi / 8)) for t in range(17)], .006, 'pvc', 3)


def pot_plant(k, x, y, z, r, mat, seed, pot='terracotta'):
    k.tube((x, y, z), (x, y, z + r * .9), r * .42, pot, 14, True, r * .55)
    rnd = random.Random(seed)
    for i in range(5):
        a = rnd.uniform(0, 6.28)
        k.blob((x + math.cos(a) * r * .45, y + math.sin(a) * r * .45, z + r * (1.3 + .28 * i)), r * rnd.uniform(.45, .65), mat, seed * 10 + i)


def build(k):
    with k.at(0, 0, LIFT):
        with k.part('home'):
            ground_floor(k)
            shop_front(k)
            side_opening(k)
            with k.at(0, 0, DROP):
                for i, z in enumerate(FLOORS):
                    balcony(k, i, z)
                shell(k)
                roof_front(k)
                with scaled(k, y=SQUEEZE):
                    rooftop.build(k)
                stacked_ac(k)
            clutter(k)
            signs(k)
        with k.part('y16_24'):
            faded_name(k)
            folded_awning(k)
            west_signs(k)
        with k.part('y24'):
            signs_now(k)
            clutter_now(k)
            with k.at(0, 0, DROP):
                plants_now(k)


# ---- 一樓 ----
def ground_floor(k):
    k.box(0, W, -DEPTH, SHOP_Y, BASE, SHOP_Z, 'slab')
    ramp(k, 0, 4.36, SHOP_Y, SHOP_Z, 0, CURB_Z, 'slab')
    ramp(k, -.3, 4.95, 0, CURB_Z, 1.5, BASE + .015, 'slab')
    for y, w, m in ((-1.2, .03, 'mark_worn'), (-.02, .016, 'crack'), (.42, .012, 'crack')):
        on_floor(k, [(.2, y - w), (4.2, y - w * .7), (4.2, y + w * .7), (.2, y + w)], m, .003)
    cracks(k)
    for a, b in ((0, .16), (4.42, W)):
        k.box(a, b, -.42, 0, BASE, 2.87, 'concrete_old')
    # 鐵捲門的門柱、軌道和門楣
    for a, b in ((.16, .34), (4.3, 4.42)):
        k.box(a, b, -.14, .05, BASE, 2.42, 'frame_bronze')
        k.box(a + .05, b - .05, .05, .055, CURB_Z, 2.3, 'frame_dark')
    k.box(.16, 4.42, -.05, .06, 2.3, 2.38, 'steel')
    k.box(.16, 4.42, -.3, .04, 2.38, 2.87, 'board_faded')
    k.box(-.13, 5.1, -.3, .1, 2.87, 3.05, 'concrete_front')
    k.box(0, W, SHOP_Y, -.3, 2.62, 2.72, 'concrete_dark')
    k.box(0, W, -.42, -.3, 2.42, 2.72, 'concrete_dark')
    # 左柱上的藍字直招
    k.box(4.42, 4.86, 0, .03, .75, 2.86, 'cloth_white')
    k.vtext('三原西藥房', 'hei', .38, (4.64, .045, 2.6), FRONT, 'cloth_blue', 1.12)


def on_floor(k, pts, mat, lift=.002):
    k.face([(x, y, floor_z(y) + lift) for x, y in pts], mat, (0, 0, 1))


def cracks(k):
    rnd = random.Random(41)
    for i in range(13):
        x, y = rnd.uniform(.6, 4.0), rnd.uniform(-2.5, 1.0)
        a = rnd.uniform(0, 6.28)
        for _ in range(rnd.randint(4, 9)):
            a += rnd.uniform(-.7, .7)
            ln, w = rnd.uniform(.12, .3), rnd.uniform(.003, .009)
            q = (x + math.cos(a) * ln, y + math.sin(a) * ln)
            if not (.4 < q[0] < 4.2 and -2.8 < q[1] < 1.2) or q[1] * y < 0:
                break
            nx, ny = -math.sin(a) * w, math.cos(a) * w
            on_floor(k, [(x - nx, y - ny), (q[0] - nx, q[1] - ny), (q[0] + nx, q[1] + ny), (x + nx, y + ny)], 'crack')
            x, y = q


def shop_front(k):
    """六片古銅色鋁門，裡面堆滿藥櫃和雜物。"""
    y, z0, waist, top = SHOP_Y, SHOP_Z, .39, 2.02
    edges = [.1, .77, 1.4, 2.02, 2.66, 3.27, 3.9]
    k.box(.05, 3.94, y - .12, y + .05, top, 2.64, 'beam')
    k.box(.05, 3.94, y - .5, y - .42, z0, 2.6, 'interior')
    for a, b in zip(edges, edges[1:]):
        k.box(a, b, y - .05, y - .03, waist, top - .04, 'glass_shop')
        k.box(a + .03, b - .03, y - .045, y - .008, z0 + .04, waist, 'panel_bronze')
        for x in (a, b - .035):
            k.box(x, x + .035, y - .05, y + .02, z0, top, 'frame_bronze')
        for c, d in ((z0, z0 + .05), (waist - .03, waist + .02), (top - .05, top)):
            k.box(a, b, y - .05, y + .015, c, d, 'frame_bronze')
    k.tube((1.92, y, .98), (1.92, y + .05, .98), .035, 'gold', 12, True)
    # 玻璃後面的層架與貨
    rnd = random.Random(58)
    f = y - .028
    for a, b in zip(edges, edges[1:]):
        for z in (1.16, 1.44, 1.72):
            k.box(a + .04, b - .04, f, f + .002, z, z + .018, 'wood')
            x = a + .06
            while x < b - .14:
                w, h = rnd.uniform(.05, .11), rnd.uniform(.07, .19)
                if rnd.random() < .7:
                    k.box(x, x + w, f, f + .003, z + .018, z + .018 + h, rnd.choice(['wood', 'goods_dark', 'goods_dark', 'goods_tan', 'goods_blue', 'goods_white']))
                x += w + rnd.uniform(.01, .05)
        x = a + .05
        while x < b - .2:
            w, h = rnd.uniform(.12, .26), rnd.uniform(.12, .5)
            k.box(x, min(x + w, b - .05), f, f + .003, waist + .03, waist + .03 + h, rnd.choice(['goods_tan', 'goods_dark', 'goods_blue', 'goods_white', 'goods_tan', 'wood']))
            x += w + rnd.uniform(.0, .08)
    # 左邊：深藍鐵柱、暗縫、白磁磚柱，再過去就通到隔壁騎樓
    k.box(3.94, 4.14, y - .05, y + .15, z0 - .02, 2.62, 'post_navy')
    k.box(4.14, 4.36, y - .25, y - .05, z0 - .02, 2.62, 'interior')
    k.box(4.36, 4.68, y - .35, y + .05, z0 - .08, 2.75, 'tile_salon')
    for z in (1.42, 1.72):
        k.box(4.48, 4.54, y + .05, y + .06, z, z + .06, 'black')


def meter(k, x, y, z):
    k.box(x - .075, x + .075, y, y + .05, z - .11, z + .1, 'frame_dark')
    k.tube((x, y + .05, z), (x, y + .13, z), .072, 'steel', 16, True)
    k.disc((x, y + .133, z), .056, 'cloth_white', (0, 1, 0), 16)
    k.box(x - .03, x + .03, y + .134, y + .136, z - .005, z + .025, 'black')


def side_opening(k):
    """面空地那側：前半段是通的，後面才有牆。"""
    pier = -2.55
    k.box(-.02, .2, -3.45, pier, BASE, 2.95, 'concrete_old')
    k.box(-.035, -.02, -3.4, pier - .1, BASE, 1.9, 'concrete_dark')
    k.box(0, .2, -DEPTH, -3.45, BASE, 2.95, 'beige_wall')
    for z in (1.77, 1.45):
        meter(k, .08, pier, z)
    k.path([(.15, pier + .06, 1.33), (.18, pier + .06, 1.9), (.13, pier + .06, 2.62)], .014, 'pvc', 6)
    k.tube((.02, pier + .06, -.05), (.02, pier + .06, 2.62), .012, 'black', 5)
    k.tube((-.06, pier - .12, BASE), (-.06, pier - .12, 2.6), .03, 'steel', 8)
    k.box(-.05, 0, -4.03, -3.78, 1.92, 2.85, 'wood')
    # 舊屋拆掉後留下的山牆痕，下半截比樓上的牆還往後多出一截
    side = [(-10.25, 3.72), (-11.4, 3.86), (-13.05, 4.28), (-15.95, 3.5)]
    for (y0, z0), (y1, z1) in zip(side, side[1:]):
        k.face([(-.075, y0, BASE), (-.075, y1, BASE), (-.075, y1, z1), (-.075, y0, z0)], 'beige_wall', (-1, 0, 0))
        k.face([(-.075, y0, z0), (-.075, y1, z1), (0, y1, z1 + .03), (0, y0, z0 + .03)], 'beige_wall', (0, 0, 1))
    k.box(-.074, .1, -15.95, -15.4, BASE, 3.48, 'beige_wall', 'w')
    k.box(-.079, -.074, -15.9, -10.3, 1.86, 1.885, 'trim_tan')


def faded_name(k):
    """門楣上褪到快看不見的店名。"""
    for i, ch in enumerate('三正中藥房'):
        k.text(ch, 'kai', .3, (3.6 - i * .635, .05, 2.63), FRONT, 'paint_wisp' if i else 'paint_ghost')


def folded_awning(k):
    """側面那片綠帆布，收起來只剩一條邊。"""
    y0, y1 = -.62, -3.5
    k.face([(-.03, y0, 3.12), (-.03, y1, 3.12), (-.3, y1, 3.04), (-.3, y0, 3.04)], 'awning_teal', (-1, 0, .7))
    k.face([(-.3, y0, 3.04), (-.3, y1, 3.04), (-.3, y1, 2.82), (-.3, y0, 2.82)], 'awning_teal', (-1, 0, 0))
    for y in (-.98, -3.1):
        for j, w in enumerate((.36, .44)):
            k.box(-.306, -.302, y - w / 2, y + w / 2, 2.96 - j * .06, 2.985 - j * .06, 'cloth_white')
    n = 20
    r = (y0 - y1) / n / 2
    for i in range(n):
        y = y0 - r * (2 * i + 1)
        k.face([(-.301, y + r * math.cos(math.pi * t / 8), 2.825 - .075 * math.sin(math.pi * t / 8)) for t in range(9)], 'cloth_red', (-1, 0, 0))
    side_fence(k, 'rust_sheet')


def side_fence(k, mat):
    """側牆前的浪板圍籬，頂上一排尖刺。"""
    y0, y1, top = -3.68, -5.66, 1.8
    k.box(-.34, -.3, y1, y0, BASE + .1, top, mat)
    k.box(-.36, -.22, y0, y0 + .42, BASE, top, 'concrete_dark')
    for z in (top + .02, 1.15):
        k.tube((-.33, y0, z), (-.33, y1, z), .014, 'frame_dark', 5)
    for i in range(14):
        y = y0 - (y0 - y1) * i / 13
        k.tube((-.33, y, top), (-.33, y, top + .17), .008, 'frame_dark', 4)


# ---- 二樓以上 ----
def balcony(k, i, z):
    k.box(.12, W, WALL_Y, 0, z - .38, z, 'concrete_old')
    lo, hi, cz, top = z - .38, z + .66, z + .36, z + 2.92
    k.holed_panel(0, W, lo, hi, -.13, 0, [diamond(HOLES[0], cz), circle(HOLES[1], cz), diamond(HOLES[2], cz)], 'concrete_front')
    k.box(0, W, -.16, .025, hi, hi + .045, 'concrete_light')
    railing(k, z)
    if i == 0:
        second_floor(k, z, top)
    else:
        upper_floor(k, i, z, top)
    k.box(.12, W, WALL_Y, -.13, top - .02, top + .01, 'ceiling')
    k.tube((2.39, -.5, top), (2.39, -.5, top - .05), .07, 'frame_dark', 12, True)
    k.blob((2.39, -.5, top - .09), .055, 'cloth_white', 7, .8, .02)
    k.box(W - .1, W, WALL_Y, -.13, z, top, 'concrete_old')
    # 右牆角的黑色礙子
    if i == 1:
        for j in range(5):
            x, zz = .3 - .07 * j, z - .22 + .085 * j
            k.tube((x, 0, zz), (x, .07, zz + .02), .032, 'black', 8, True)


def railing(k, z):
    top, low = z + 1.06, z + .73
    for zz, r in ((top, .021), (low, .01)):
        k.tube((.04, -.07, zz), (W - .04, -.07, zz), r, 'rail', 8)
    n = 11
    w = (W - .1) / n
    for j in range(n + 1):
        x = .05 + j * w
        if j % 3 == 0 or j == n:
            k.tube((x, -.07, z + .7), (x, -.07, top), .013, 'rail', 5)
        if j < n:
            a, b, m = x + .02, x + w - .02, (top + low) / 2
            loop = [(a, m), (a + .1, top - .035), (b - .1, top - .035), (b, m), (b - .1, low + .02), (a + .1, low + .02), (a, m)]
            k.path([(px, -.07, pz) for px, pz in loop], .008, 'rail', 4)


def panes(k, a, b, c, d, cols, transom, bars=()):
    k.window(a, b, c, d, WALL_Y - .06, 'teal', 'glass_home', cols, ((transom - c) / (d - c),), .06)
    for z in bars:
        k.box(a, b, WALL_Y - .09, WALL_Y - .045, z - .013, z + .013, 'teal', 'swe')


def second_floor(k, z, top):
    sill, head, tr = z + 1.26, z + 2.87, z + 2.33
    wins = [(3.2, 4.45, sill, head), (1.8, 2.86, z + .01, head), (.12, 1.51, sill, head)]
    k.wall(.12, W, z, top, WALL_Y, wins, 'concrete_dark', .12)
    for a, b in ((2.88, 3.18), (1.53, 1.78)):
        k.box(a, b, WALL_Y, WALL_Y + .09, z, top, 'concrete_old')
        peel(k, a, b, WALL_Y + .092, z + 1.4, z + 2.2, int(a * 100))
    for a, b in ((3.2, 4.45), (.12, 1.51)):
        k.box(a, b, WALL_Y, WALL_Y + .012, z, sill - .05, 'block_wall')
        k.box(a - .03, b + .03, WALL_Y, WALL_Y + .06, sill - .05, sill, 'concrete_light')
        panes(k, a, b, sill, head, 2, tr, (sill + .37, sill + .72))
    # 中間雙開門：上半玻璃、下半實心綠板
    k.window(1.8, 2.86, z + .02, head, WALL_Y - .06, 'teal', 'glass_home', 2, ((2.33 - .02) / 2.85,), .075)
    for a, b in ((1.87, 2.3), (2.36, 2.79)):
        k.box(a, b, WALL_Y - .09, WALL_Y - .055, z + .08, z + 1.2, 'teal')
        for j in range(1, 4):
            x = a + (b - a) * j / 4
            k.box(x - .006, x + .006, WALL_Y - .055, WALL_Y - .048, z + .16, z + 1.12, 'teal_dark')
        for zz in (z + .3, z + .64, z + .98):
            k.box(a + .03, b - .03, WALL_Y - .055, WALL_Y - .047, zz - .006, zz + .006, 'teal_dark')
        for zz in (z + 1.24, z + 1.6):
            k.box(a, b, WALL_Y - .09, WALL_Y - .045, zz - .016, zz + .016, 'teal')
    for era, paper, ink in (('y09_16', 'paper_old', 'paint_rust'), ('y24', 'red_paper', 'gold')):
        with k.part(era):
            for x in (2.085, 2.575):
                k.box(x - .15, x + .15, WALL_Y - .055, WALL_Y - .044, z + 1.68, z + 2.24, paper)
                k.text('恭賀', 'kai', .12, (x, WALL_Y - .038, z + 2.1), FRONT, ink)
                k.text('福', 'kai', .19, (x, WALL_Y - .038, z + 1.86), FRONT, ink)


def peel(k, a, b, y, z0, z1, seed):
    """柱子上剝落的白漆。"""
    rnd = random.Random(seed)
    for _ in range(16):
        x, z = rnd.uniform(a + .02, b - .05), rnd.uniform(z0, z1)
        w, h = rnd.uniform(.015, .05), rnd.uniform(.04, .16)
        pts = [(x, y, z), (x + w, y, z + rnd.uniform(-.02, .03)), (x + w * rnd.uniform(.5, 1), y, z + h), (x + w * rnd.uniform(-.2, .3), y, z + h * rnd.uniform(.7, 1.1))]
        k.face(pts, 'paint_peel', (0, 1, 0))


def upper_floor(k, i, z, top):
    head, tr = z + 2.87, z + 2.31
    wins = [(1.3, 3.95, z + .75, head), (.12, 1.0, z + .01, head)]
    k.wall(.12, W, z, top, WALL_Y, wins, 'concrete_dark', .12)
    k.box(1.02, 1.28, WALL_Y, WALL_Y + .08, z, top, 'concrete_old')
    k.box(1.3, 3.95, WALL_Y, WALL_Y + .012, z, z + .7, 'block_wall')
    panes(k, 1.3, 3.95, z + .75, head, 4, tr, (z + 1.55, z + 1.95))
    k.window(.12, 1.0, z + .02, head, WALL_Y - .06, 'teal', 'glass_home', 1, ((tr - z - .02) / 2.85,), .075)
    k.box(.545, .585, WALL_Y - .09, WALL_Y - .035, tr, head, 'teal')
    k.box(.19, .93, WALL_Y - .09, WALL_Y - .055, z + .08, z + 1.83, 'teal')
    for j in range(5):
        zz = z + .5 + j * .26
        k.path([(.22 + t * .085, WALL_Y - .05, zz + (.018 if t % 2 else -.012)) for t in range(9)], .007, 'teal_dark', 3)


def stacked_ac(k):
    """三樓東端兩台直疊的冷氣，上面搭一小片浪板。"""
    for z in (8.25, 8.98):
        ac_unit(k, 3.97, WALL_Y + .06, z)
        for x in (4.05, 4.65):
            k.box(x, x + .035, WALL_Y, WALL_Y + .4, z - .05, z, 'rust')
    k.face([(4.78, WALL_Y, 9.78), (3.72, WALL_Y, 9.78), (3.62, -.22, 9.58), (4.7, -.22, 9.58)], 'metal_grey', (0, .2, 1))
    k.face([(4.78, WALL_Y, 9.76), (3.72, WALL_Y, 9.76), (3.62, -.22, 9.56), (4.7, -.22, 9.56)], 'metal_grey', (0, -.2, -1))


def shell(k):
    # 西側整面米色牆，連陽台側面一起包住
    k.box(0, .12, WALL_Y, .035, 3.15, PARAPET, 'beige_wall')
    k.box(0, .2, -DEPTH, WALL_Y, 3.15, PARAPET, 'beige_wall')
    for d in PILASTERS:
        k.box(-.045, .19, -d - .34, -d, BASE - DROP if d > 3 else 3.2, PARAPET, 'beige_wall')
        k.box(-.02, .24, -d - .3, -d - .04, PARAPET, PARAPET + 1.8, 'concrete_light')
    rnd = random.Random(3)
    # 每層樓預留的鋼筋，成對戳出牆面
    for z in (3.6, 6.9, 10.2, 13.2):
        for d in PILASTERS:
            for j in (0, 1):
                y, zz = -d - .1 - j * .16, z + j * .22
                k.tube((0, y, zz), (-.55 - rnd.uniform(0, .25), y + rnd.uniform(-.2, .1), zz + rnd.uniform(-.05, .18)), .012, 'rebar', 5)
    # 牆面分割縫與電線
    for z in (2.2, 3.72, 6.98):
        k.box(-.006, 0, -DEPTH, -.42, z, z + .022, 'trim_tan')
    k.wire((-.06, -3.95, 6.85), (-.06, -6.8, 6.6), .18, .012)
    k.wire((-.06, -6.8, 6.6), (-.06, -10.3, 6.8), .12, .012)
    k.wire((-.12, -10.3, 6.8), (-.12, -15.1, 7.75), .3, .012)
    k.path([(-.05, -4.0, 3.85), (-.05, -4.35, 4.65), (-.05, -5.0, 5.5)], .01, 'wire', 4)
    # 騎樓跟隔壁相通，一樓的側牆從店門才開始
    k.box(W - .02, W, -DEPTH, SHOP_Y, BASE - DROP, 3.12, 'concrete_old')
    k.box(W - .02, W, -DEPTH, WALL_Y, 3.12, ROOF, 'concrete_old')
    k.box(W - .02, W, -18.0 * SQUEEZE, -DEPTH, BASE - DROP, 9.7, 'concrete_old')


def roof_front(k):
    cz = 13.76
    k.holed_panel(0, W, ROOF - .38, 14.05, -.13, 0, [diamond(HOLES[0], cz), circle(HOLES[1], cz), diamond(HOLES[2], cz)], 'concrete_front')
    k.box(0, W, -.17, .03, 14.05, 14.1, 'concrete_light')
    for z in (14.14, 14.56):
        k.tube((.1, -.07, z), (W - .05, -.07, z), .018, 'frame_white', 6)
    for j in range(12):
        x = .28 + j * (W - .5) / 11
        k.path([(x + .17 * math.cos(t * math.pi / 6), -.07, 14.35 + .2 * math.sin(t * math.pi / 6)) for t in range(13)], .009, 'frame_white', 4)


# ---- 招牌 ----
SIGN_X = (4.89, 5.09)
# 由上到下：三、原、醫療、器材，再來是空白、綠、橘三個小的
SIGN_Z = {'san': (8.88, 9.72), 'yuan': (7.8, 8.66), 'medical': (6.82, 7.64), 'gear': (5.78, 6.7), 'blank': (4.9, 5.56), 'green': (4.04, 4.7), 'orange': (3.16, 3.82)}


def small_sign(k, key, face, edge='rust_edge'):
    light_box(k, *SIGN_X, .12, 1.33, *SIGN_Z[key], face, 'frame_white', edge)


def signs(k):
    x0, x1 = SIGN_X
    # 「三」現在其實只剩空框，照 Paul 的意思固定掛著
    for y, r in ((.16, .035), (1.12, .022)):
        k.tube((4.99, y, 3.05), (4.99, y, 9.85), r, 'rust', 6)
    for key, txt, face, size in (('san', '三', 'sign_blue', .74), ('yuan', '原', 'sign_blue', .74), ('medical', '醫療', 'sign_navy', .43), ('gear', '器材', 'sign_navy', .45)):
        z0, z1 = SIGN_Z[key]
        light_box(k, x0, x1, .26, 1.24, z0, z1, face, 'frame_white', 'rust_edge')
        both_sides(k, x0, x1, .75, (z0 + z1) / 2, txt, 'kai', size, 'sign_white')
    small_sign(k, 'green', 'sign_green')
    two_rows(k, x0, x1, .12, 1.33, *SIGN_Z['green'], ('性病', '補腎'), '特效藥', .24, 'sign_white')


def signs_now(k):
    x0, x1 = SIGN_X
    small_sign(k, 'blank', 'blank_board')
    small_sign(k, 'orange', 'sign_lavender')
    for x in (x0 - .022, x1 + .017):
        k.box(x, x + .005, .16, 1.29, 3.2, 3.36, 'sign_cream')
    both_sides(k, x0, x1, .73, 3.5, '西藥', 'kai', .47, 'sign_orange')
    umbrella_disc(k, 'sign_coral')


def umbrella_disc(k, mat):
    for x, nx in ((.075, -1), (.385, 1)):
        k.disc((x, .71, 4.66), .4, mat, (nx, 0, 0), 32)


def west_signs(k):
    """西側：三把雨傘燈箱與綠黃燈箱。圓底早年是紅的，後來褪色。"""
    a, b = .1, .36
    light_box(k, a, b, .12, 1.3, 4.21, 5.11, 'sign_navy', 'frame_white')
    for x, nx in ((a - .025, -1), (b + .025, 1)):
        for dy, dz in ((0, .14), (-.17, -.1), (.17, -.1)):
            umbrella(k, x + nx * .012, .71 + dy, 4.64 + dz, nx)
    light_box(k, a, b, .12, 1.75, 3.26, 4.14, 'sign_yellow', 'frame_white')
    k.box(a - .012, b + .012, .15, 1.72, 3.72, 4.11, 'sign_green')
    both_sides(k, a - .012, b + .012, .93, 3.915, '生達健康廣場', 'hei', .225, 'sign_white')
    both_sides(k, a, b, .93, 3.49, '龜鹿二仙膠', 'kai', .3, 'sign_ink')
    for z in (3.4, 4.0, 4.4, 4.95):
        k.tube((.23, 0, z), (.23, .14, z), .025, 'rust', 6)


def umbrella(k, x, y, z, nx):
    k.disc((x, y, z), .125, 'sign_white', (nx, 0, 0), 14, True)
    k.box(x - .003, x + .003, y - .009, y + .009, z - .11, z, 'sign_white')


# ---- 雜物 ----
def camera(k, x, y, z, dx):
    k.tube((x, y - .1, z + .05), (x, y, z), .018, 'frame_white', 6)
    k.tube((x, y, z), (x + dx * .2, y + .2, z - .07), .045, 'frame_white', 12, True)
    k.disc((x + dx * .203, y + .203, z - .071), .034, 'black', (dx, 1, -.3), 12)


def clutter(k):
    # 右牆角的白色粗管，下段一圈黃
    k.path([(-.03, .06, 2.86), (-.1, .13, 2.62), (-.12, .13, BASE)], .075, 'pvc', 12)
    k.tube((-.12, .13, .45), (-.12, .13, .76), .081, 'mark_yellow', 12)
    k.tube((-.12, -.3, BASE), (-.12, -.3, 2.9), .04, 'pvc', 10)
    for z0, z1, c in ((1.5, 1.72, 'cloth_white'), (1.34, 1.48, 'cloth_red'), (1.12, 1.3, 'cloth_white')):
        k.box(.02, .14, 0, .006, z0, z1, c)
    for i in range(3):
        k.face([(.18, .056, .4 + i * .2), (.32, .056, .47 + i * .2), (.32, .056, .54 + i * .2), (.18, .056, .47 + i * .2)], ('cloth_orange', 'mark_yellow', 'cloth_orange')[i], (0, 1, 0))
    # 女兒牆上的電箱、監視器和垂下來的電線
    for x in (4.6, .16):
        k.box(x, x + .15, 0, .1, 3.5, 3.79, 'frame_beige')
        k.tube((x + .075, .05, 3.05), (x + .075, .05, 3.5), .012, 'pvc', 6)
    camera(k, 4.84, .12, 3.44, .4)
    camera(k, 4.6, .12, 3.36, -.5)
    camera(k, .3, .12, 3.27, .5)
    for a, b, sag in (((4.75, .03, 3.12), (3.1, .03, 3.2), .1), ((3.1, .03, 3.2), (1.7, .03, 3.18), .07), ((1.7, .03, 3.18), (.12, .03, 3.24), .12)):
        k.wire(a, b, sag, .015, 'black')
        k.wire((a[0], .045, a[2] + .02), (b[0], .045, b[2] + .01), sag * 1.6, .008, 'black')


def clutter_now(k):
    from street import scooter
    # 門上的春聯、海報和白捲簾
    y = SHOP_Y
    for x0, x1 in ((2.7, 2.96), (1.11, 1.36)):
        k.box(x0, x1, y - .02, y - .012, 1.04, 1.62, 'red_paper')
        k.disc(((x0 + x1) / 2, y - .008, 1.52), .045, 'gold', (0, 1, 0), 12)
        k.vtext('恭賀新禧', 'kai', .085, ((x0 + x1) / 2, y - .006, 1.41), FRONT, 'black', 1.12)
    x0, x1 = 3.34, 3.82
    k.box(x0, x1, y - .02, y - .014, 1.04, 1.72, 'cloth_ice')
    k.box(x0, x1, y - .014, y - .012, 1.04, 1.3, 'cloth_green')
    for i in range(4):
        k.box(x0 + .06 + i * .1, x0 + .13 + i * .1, y - .012, y - .01, 1.1, 1.26 + .02 * (i % 2), ('cloth_white', 'goods_dark', 'cloth_red', 'goods_blue')[i])
    k.box(x0, x1, y - .02, y - .014, .79, 1.02, 'awning_green')
    k.box(x0 + .02, x1 - .14, y - .014, y - .012, .82, .96, 'cloth_white')
    k.box(2.24, 2.57, y - .02, y - .014, .57, .99, 'cloth_white')
    for j in range(5):
        for i in range(6):
            k.box(2.27 + i * .047, 2.3 + i * .047, y - .014, y - .013, .61 + j * .065, .64 + j * .065, 'goods_white')
    k.box(.2, .7, y - .02, y - .014, 1.21, 1.97, 'awning_cream')
    for i in range(9):
        k.box(.2, .7, y - .014, y - .012, 1.25 + i * .078, 1.256 + i * .078, 'goods_white')
    # 腳踏車、紙板、舊機車，都靠左停在斜坡上
    with k.at(4.0, -1.35, floor_z(-1.8) - .02, 4):
        bicycle(k, 0, 0, 'black')
        k.blob((0, -.12, 1.06), .13, 'cloth_white', 91, .5, .3)
        k.blob((-.16, -.14, 1.1), .12, 'cloth_lime', 92, .7, .3)
    k.box(3.42, 3.64, -1.62, -1.56, floor_z(-1.6), floor_z(-1.6) + .72, 'plaster_tan')
    with k.at(2.93, -1.65, floor_z(-1.65), 175):
        scooter(k, 'car_grey')
    # 門口那盆樹
    from y2009 import bush
    x, y, z = 4.62, .95, floor_z(.95)
    k.tube((x, y, z), (x, y, z + .52), .24, 'terracotta', 16, True, .33)
    k.box(x - .5, x + .45, y - .5, y + .42, BASE, z + .03, 'concrete_old')
    rnd = random.Random(24)
    for i in range(24):
        bush(k, (x + rnd.uniform(-.42, .42), y + rnd.uniform(-.38, .38), z + rnd.uniform(.72, 1.7)), rnd.uniform(.2, .3), 2400 + i, 'leaf_dark' if i % 3 else 'leaf', 1)


def plants_now(k):
    from y2009 import bush
    rnd = random.Random(2024)
    u = rnd.uniform
    # 二樓左邊一大叢，三樓兩叢比較稀疏，四樓和頂樓零星幾盆
    for i in range(24):
        bush(k, (u(3.35, 4.65), u(-.55, .1), 3.5 + u(.6, 1.85) - abs(u(-.3, .3))), u(.16, .3), 2430 + i, 'leaf_dark' if i % 3 else 'leaf', .95)
    for x in (3.3, 3.75, 4.3):
        k.tube((x, -.4, 3.5), (x, -.4, 4.2), .15, 'pvc', 14, True, .19)
    for i in range(13):
        a = i % 2
        bush(k, (u(3.1, 3.9) if a else u(1.75, 2.35), u(-.4, 0), 6.8 + u(.8, 1.75)), u(.12, .24), 2460 + i, rnd.choice(['leaf_dry', 'leaf', 'leaf']) if a else 'leaf', 1)
    for i in range(8):
        bush(k, (u(2.6, 4.4), u(-.5, -.1), 10.1 + u(.75, 1.4)), u(.14, .24), 2480 + i, rnd.choice(['leaf', 'leaf_dry']), 1)
    for i in range(9):
        bush(k, (u(.4, 4.3), u(-.5, -.15), 14.1 + u(0, .45)), u(.14, .26), 2495 + i, rnd.choice(['leaf', 'leaf_dark', 'leaf_dry']), 1)
    k.tube((.62, -.3, 3.5), (.62, -.3, 4.26), .1, 'terracotta', 12, True, .13)
    bush(k, (.62, -.3, 4.33), .11, 2510, 'leaf_dry', .6)


def bicycle(k, x, y, paint='cloth_blue'):
    for dy in (0, 1.02):
        k.path([(x, y - dy + .33 * math.cos(t * math.pi / 8), .47 + .33 * math.sin(t * math.pi / 8)) for t in range(17)], .018, 'tyre', 5)
        for t in range(8):
            c, s = math.cos(t * math.pi / 8), math.sin(t * math.pi / 8)
            k.tube((x, y - dy - .32 * c, .47 - .32 * s), (x, y - dy + .32 * c, .47 + .32 * s), .003, 'steel', 3)
    pts = [(x, y, .47), (x, y - .15, .98), (x, y - .7, .92), (x, y - .55, .42), (x, y - .15, .92)]
    k.path(pts, .015, paint, 6)
    k.path([(x, y - .7, .92), (x, y - 1.02, .47), (x, y - .55, .42)], .012, paint, 6)
    k.tube((x - .24, y - .12, 1.08), (x + .24, y - .12, 1.08), .013, 'steel', 6)
    k.box(x - .07, x + .07, y - .82, y - .58, .96, 1.02, 'black')
