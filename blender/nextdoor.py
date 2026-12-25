"""老家東側的街屋：寵物店（早年是髮廊）、棕磚白陽台樓、黃綠樓、鹿谷那棟。
寬度以 2009、2016 兩張最正對的街景為準。各棟局部座標：x=0 在靠老家那端，+X 往東，+Y 朝馬路，馬路面在 BASE。"""
import math
import random

import street
from home import BASE, DROP, EAST, FRONT, LIFT, ac_unit, both_sides, light_box, meter, ramp, scaled
from cars import truck
from street import car, scooter, vertical_sign, water_tank

SALON, BRICK, YELLOW, TEA = 4.92, 12.14, 17.36, 21.68
SALON_W, BRICK_W, YELLOW_W, TEA_W = 7.2, 5.2, 4.3, 5.0
ROW_END = TEA + TEA_W + .02
# 寵物店的紅地板是平的，其他幾間再低一點
DECK, FLOOR = -.05, -.35
LIP = DECK - .05  # 紅地板前緣幾乎跟水泥斜坡接平
INNER = -3.2
LEVELS = [4.0, 7.2, 10.4, 13.6]
BAYS = ((1.68, 3.2), (3.63, 5.4))
NOOKS = ((.62, 1.45), (5.73, 6.63))


def build(k):
    for x, fn in ((SALON, pet_salon), (BRICK, brick_house), (YELLOW, yellow_house)):
        with k.at(x, 0, LIFT), k.part('city'):
            fn(k)
    for era, fns in {
        'y09': ((SALON, salon_2009), (BRICK, brick_2009)),
        'y09_16': ((SALON, drum_sign),),
        'y16': ((SALON, salon_2016), (BRICK, brick_2016)),
        'y24': ((SALON, salon_now), (BRICK, brick_now), (TEA, tea_house_now)),
    }.items():
        for x, fn in fns:
            with k.at(x, 0, LIFT), k.part(era):
                fn(k)


# ---- 寵物店 ----
def salon_window(k, a, b, c, e, glass, y=-.1):
    """四格：兩側窄的固定窗、中間兩片拉窗，上面一排氣窗。"""
    w, tr = b - a, c + (e - c) * .68
    k.face([(a, y - .03, c), (b, y - .03, c), (b, y - .03, e), (a, y - .03, e)], glass, FRONT_N)
    cuts = (0, .22, .5, .78, 1)
    for t in cuts:
        x = a + (w - .05) * t
        k.box(x, x + .05, y - .03, y + .025, c, e, 'frame_bronze', 'sb')
    for z0, z1 in ((c, c + .05), (e - .05, e), (tr - .03, tr + .03)):
        k.box(a, b, y - .03, y + .035, z0, z1, 'frame_bronze', 'swe')
    k.box(a + w * .22, a + w * .78, y - .03, y + .02, c + (tr - c) * .48, c + (tr - c) * .52, 'frame_bronze', 'swe')


FRONT_N = (0, 1, 0)


def pet_salon(k):
    """緊鄰的白磁磚五層樓：兩排窗、兩側內凹、二樓下面一道弧帶。"""
    w, d, top = SALON_W, 13.5, 16.9
    street.shell(k, w, d, top, 'tile_salon', 'concrete_old', z0=BASE, arcade=-INNER)
    with k.at(0, 0, DROP):
        street.party_wall(k)
    k.wall(0, w, 3.25, top, 0, [(a, b, z + .95, z + 2.45) for z in LEVELS for a, b in BAYS + NOOKS], 'tile_salon', .42)
    for n, z in enumerate(LEVELS):
        c, e = z + .95, z + 2.45
        for i, (a, b) in enumerate(BAYS):
            salon_window(k, a, b, c, e, 'glass_lit_b' if (n * 2 + i) % 5 == 1 else 'glass_lit_a')
            if n:
                k.box(a - .12, b + .12, 0, .075, c - .2, c - .05, 'tile_pink')
        for i, (a, b) in enumerate(NOOKS):
            k.box(a, b, -.44, -.42, c, e, 'tile_salon')
            k.box(a + .04, b - .04, -.42, -.41, z + 1.96, e - .06, 'interior')
            for j in range(1, 4):
                x = a + (b - a) * j / 4
                k.box(x - .015, x + .015, -.41, -.39, z + 1.96, e - .06, 'frame_bronze')
            k.box(a, b, -.42, .03, z + 1.84, z + 1.91, 'plaster_white')
            if i == 1 and n != 2:
                k.box(a + .1, b - .12, -.3, .1, z + 1.93, z + 2.33, 'pvc')
                k.box(a + .14, b - .16, .1, .11, z + 1.97, z + 2.29, 'frame_dark')
    # 二樓窗下整條粉褐色橫帶，掛著一排方塊，再下面是弧帶
    k.box(0, w, 0, .09, 4.88, 5.08, 'tile_pink')
    for a, b in ((.86, 1.19), (2.09, 2.41), (3.06, 3.46), (4.1, 4.45), (5.05, 5.4), (6.0, 6.34)):
        k.box(a, b, 0, .09, 3.95, 4.88, 'tile_pink')
    n = 28
    arc = [(w * i / n, 3.32 + .62 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for (x0, z0), (x1, z1) in zip(arc, arc[1:]):
        lo, hi = -.05, .06
        k.face([(x0, .11, z0 + lo), (x1, .11, z1 + lo), (x1, .11, z1 + hi), (x0, .11, z0 + hi)], 'trim_tan', FRONT_N)
        k.face([(x0, 0, z0 + lo), (x1, 0, z1 + lo), (x1, .11, z1 + lo), (x0, .11, z0 + lo)], 'trim_tan', (0, 0, -1))
        k.face([(x0, 0, z0 + hi), (x1, 0, z1 + hi), (x1, .11, z1 + hi), (x0, .11, z0 + hi)], 'trim_tan', (0, 0, 1))
        k.face([(x0, .03, z0 + hi), (x1, .03, z1 + hi), (x1, .03, 3.96), (x0, .03, 3.96)], 'tile_pink', FRONT_N)
    # 樓頂的弧形女兒牆
    crown = [(w * i / 18, top + .5 + .75 * math.sin(math.pi * i / 18)) for i in range(19)]
    for a, b in zip(crown, crown[1:]):
        m = (a[1] + b[1]) / 2
        k.box(a[0], b[0], -.2, .04, top, m, 'tile_salon')
        k.box(a[0], b[0], -.24, .1, m, m + .1, 'trim_tan')
    k.box(0, .04, 0, .04, 3.25, top, 'pvc')
    salon_arcade(k, w)


# 裡牆（退到 INNER）由老家這端數過去：鐵捲門、信箱、窄門、大開口；再過去的門開在隔壁棟下面
SIDE_DOOR, NARROW, WIDE = (-.2, 2.95), (3.5, 4.12), (4.2, 6.8)


def salon_arcade(k, w):
    # 紅褐色地板是平的，跟老家那邊越靠馬路差越多；往老家多鋪了半公尺
    k.box(-.58, w, INNER, -.42, BASE, DECK, 'floor_red')
    k.box(0, w, -.42, .52, BASE, DECK, 'floor_red')
    ramp(k, 0, w, .52, LIP, 1.45, BASE + .015, 'slab')
    k.box(0, .5, -.6, 0, BASE, 3.25, 'tile_salon')
    k.box(w - .57, w, -.6, 0, BASE, 3.25, 'tile_salon')
    k.box(0, w, -.42, -.02, 3.2, 3.26, 'tile_salon')
    k.box(-.1, w, INNER, -.42, 3.2, 3.3, 'ceiling')
    # 兩邊騎樓相通，天花板高低差的地方是一根樑
    k.box(-.06, .04, INNER, -.42, 2.6, 3.3, 'concrete_dark')
    for x in (.16, w - .15):
        for z in (1.77, 1.45):
            meter_box(k, x, 0, z)
        k.tube((x, .05, 1.91), (x, .05, 3.2), .014, 'pvc', 6)
    y = INNER
    a, b = SIDE_DOOR
    k.wall(-.3, w + .13, DECK, 3.2, y, [(a, b, DECK, 2.6), (NARROW[0], WIDE[1], DECK, 2.6)], 'tile_salon', .12)
    k.box(a, b, y - .12, y - .08, DECK, 2.6, 'shutter_bronze', 's')
    k.box(a, b, y - .08, y - .03, DECK, DECK + .09, 'frame_bronze')
    for x0, x1 in ((.3, .39), (NARROW[1], WIDE[0])):
        k.box(x0, x1, y - .1, y - .01, DECK, 2.6, 'frame_bronze')
    k.box(3.03, 3.4, y, y + .13, 1.18, 1.6, 'mailbox')
    k.box(3.09, 3.34, y + .13, y + .134, 1.5, 1.53, 'black')
    k.box(3.46, 3.72, y, y + .01, 2.7, 2.82, 'interior')
    for x in (.3, 2.9, 5.6):
        k.tube((x, -1.5, 3.2), (x, -1.5, 3.12), .09, 'cloth_white', 12, True)


def meter_box(k, x, y, z):
    """水電表的灰綠鐵盒，中間一個深色圓窗。"""
    k.box(x - .115, x + .115, y, y + .1, z - .14, z + .14, 'meter_green')
    k.disc((x, y + .104, z + .01), .08, 'frame_dark', FRONT_N, 14)
    k.disc((x, y + .107, z + .01), .05, 'black', FRONT_N, 12)


def salon_board(k, x0, x1, z0, z1, face, frame):
    """騎樓上方的橫招牌底板，字各年代自己放。"""
    k.box(x0, x1, .1, .4, z0, z1, frame)
    k.box(x0 + .05, x1 - .05, .4, .415, z0 + .05, z1 - .05, face)


def salon_blade(k, face, frame):
    """離牆八十公分的直招牌，靠四組小鐵架撐著。2009 和 2016 是同一個框。"""
    x0, x1, y0, y1, z0, z1 = 6.72, 6.99, .78, 1.76, 5.1, 9.7
    light_box(k, x0, x1, y0, y1, z0, z1, face, frame)
    k.box(x0 - .02, x1 + .02, y1 + .03, y1 + .045, z0 - .03, z1 + .03, frame)
    for z in (5.3, 6.65, 8.0, 9.2):
        for x in (x0 + .05, x1 - .05):
            for p, q in (((0, z), (y0, z)), ((0, z + .36), (y0, z + .36)), ((0, z + .36), (y0, z)), ((y0 / 2, z), (y0 / 2, z + .36))):
                k.tube((x, *p), (x, *q), .014, 'frame_dark', 5)
    return x0, x1, (y0 + y1) / 2, z0, z1


def drum_sign(k):
    """左柱上的黃色圓筒：上下兩圈紅邊，身上一點一點的。"""
    x, y = 6.78, .26
    k.tube((x, 0, 2.55), (x, y, 2.55), .02, 'frame_dark', 6)
    k.tube((x, y, 2.18), (x, y, 2.94), .19, 'sign_drum', 18)
    for z0, z1, r, c in ((2.08, 2.13, .27, 'sign_brick'), (2.13, 2.18, .25, 'sign_drum'), (2.94, 2.99, .25, 'sign_drum'), (2.99, 3.03, .26, 'sign_brick')):
        k.tube((x, y, z0), (x, y, z1), r, c, 18, True)
    rnd = random.Random(8)
    for i in range(16):
        t = i * 1.95
        n = (math.cos(t), math.sin(t), 0)
        k.disc((x + .193 * n[0], y + .193 * n[1], 2.24 + i * .043), rnd.uniform(.022, .042), 'sign_maroon', n, 9)


def easel(k, x, y, deg, face, edge, ink, seed):
    """木畫架上斜靠一塊告示，字小到看不清。"""
    from lane import scribble
    with k.at(x, y, DECK, deg):
        for s in (-1, 1):
            k.tube((s * .33, .2, 0), (s * .19, -.02, 1.33), .016, 'wood_pale', 5)
        k.tube((0, -.42, 0), (0, -.05, 1.3), .016, 'wood_pale', 5)
        k.tube((-.3, .14, .38), (.3, .14, .38), .014, 'wood_pale', 5)
        lean = lambda z: .11 - .16 * (z - .8)
        for w, lo, hi, mat, d in ((.35, .82, 1.3, edge, 0), (.31, .86, 1.26, face, .004)):
            k.face([(-w, lean(lo) + d, lo), (w, lean(lo) + d, lo), (w, lean(hi) + d, hi), (-w, lean(hi) + d, hi)], mat, (0, 1, .16))
        k.face([(-.35, lean(.82) - .012, .82), (.35, lean(.82) - .012, .82), (.35, lean(1.3) - .012, 1.3), (-.35, lean(1.3) - .012, 1.3)], 'goods_tan', (0, -1, 0))
        for i, z in enumerate((1.18, 1.06, .94)):
            scribble(k, -.25, .25, lean(z) + .01, z, .06, ink, seed + i)


def slope(y):
    """紅地板外那段水泥斜坡的高度。"""
    return LIP + (BASE + .015 - LIP) * min(1, max(0, (y - .52) / .93))


def ramp_grate(k, x, y, frame, bars, w=.72, d=.6):
    """斜坡上的水溝鐵柵蓋，順著坡度躺。"""
    def plate(a, b, c, e, up, mat):
        k.face([(p, q, slope(q) + up) for p, q in ((a, c), (b, c), (b, e), (a, e))], mat, (0, 0, 1))
    plate(x - w / 2, x + w / 2, y - d / 2, y + d / 2, .008, frame)
    for i in range(9):
        a = x - w / 2 + .05 + i * (w - .1) / 9
        plate(a, a + .035, y - d / 2 + .05, y - .02, .013, bars)
        plate(a, a + .035, y + .02, y + d / 2 - .05, .013, bars)


def shop_flag(k, foot, top, lo, side, width, seed):
    """圓座廣告旗：紅頭、黃綠底。foot 是桿腳 (x, y)，top 是桿頂 (x, z)，side 是旗面往哪邊飄。"""
    (x0, y0), (x1, z1) = foot, top
    z0 = slope(y0) if y0 > .52 else DECK
    k.tube((x0, y0, z0), (x0, y0, z0 + .06), .2, 'frame_dark', 16, True)
    k.tube((x0, y0, z0 + .06), (x1, y0, z1), .014, 'steel', 6)

    def at(u, z, lift=0):
        return x0 + (x1 - x0) * (z - z0) / (z1 - z0) + side * u, y0 + .02 + lift + .035 * math.sin(4.5 * z + 5 * u + seed), z - .12 * u
    hi = z1 - .03
    head = hi - .27
    zs = [hi, head] + [head + (lo - head) * i / 5 for i in range(1, 6)]
    for i, (a, b) in enumerate(zip(zs, zs[1:])):
        for j in range(3):
            u, v = width * j / 3, width * (j + 1) / 3
            k.face([at(u, a), at(v, a), at(v, b), at(u, b)], 'cloth_maroon' if i == 0 else 'cloth_lime', FRONT_N)
    for u, ch in ((.3, '女'), (.72, '男')) if side < 0 else ((.28, '男'), (.7, '女')):
        k.text(ch, 'heib', .2, at(width * u, hi - .13, .03), FRONT, 'cloth_yellow')
    step = (head - lo - .1) / 4
    for i in range(4):
        z = head - .06 - step * (i + .5)
        k.text('快速剪髮'[i], 'heib', min(.23, step * .9), at(width * (.72 if side < 0 else .3), z, .03), FRONT, 'cloth_maroon')
        x, y, _ = at(width * (.3 if side < 0 else .72), z, .03)
        for dz in (.05, -.03):
            k.box(x - .075, x + .075, y, y + .003, z + dz - .02, z + dz + .02, 'cloth_maroon')


def lantern(k, x, y, z, seed, r=.2):
    """暗紅的長燈籠，底下用線再吊一顆小紅球。"""
    with k.at(x, y, z), scaled(k, z=1.32):
        k.blob((0, 0, 0), r, 'sign_lantern', seed, 1, .015)
    h = r * 1.32
    for dz in (-h - .015, h - .02):
        k.tube((x, y, z + dz), (x, y, z + dz + .035), r * .42, 'frame_dark', 10, True)
    k.tube((x, y, z + h), (x, y, 3.2), .005, 'black', 4)
    k.tube((x, y, z - h - .2), (x, y, z - h), .005, 'black', 4)
    k.blob((x, y, z - h - .26), .075, 'sign_lantern', seed + 40, 1, .01)


def salon_2009(k):
    """特色8 髮型工作室。"""
    ramp_grate(k, 2.78, 1.12, 'frame_dark', 'black')
    salon_board(k, 3.75, 6.88, 3.22, 4.42, 'sign_amber', 'frame_oxblood')
    k.box(3.8, 6.83, .415, .42, 4.05, 4.37, 'sign_lavender')
    k.text('特色8 男·幼', 'heix', .3, (5.3, .435, 4.21), FRONT, 'sign_violet')
    k.text('速剪·燙染', 'kaiy', .6, (5.3, .435, 3.64), FRONT, 'sign_red')
    x0, x1, y, z0, z1 = salon_blade(k, 'sign_lavender', 'frame_oxblood')
    for ch, z, size in (('特', 9.33, .56), ('色', 8.8, .56), ('8', 8.12, .8), ('髮', 7.4, .58), ('型', 6.88, .56), ('工', 6.38, .56), ('作', 5.9, .56), ('室', 5.4, .56)):
        both_sides(k, x0, x1, y, z, ch, 'kaiy', size, 'sign_red', 1.25)
    for x in (x0 - .032, x1 + .032):
        s = -1 if x < x0 else 1
        k.face([(x, y + s * .1, 8.12), (x, y + s * .22, 8.16), (x, y + s * .38, 7.72), (x, y + s * .26, 7.68)], 'sign_blue', (s, 0, 0))
    k.tube((3.1, -.2, 2.98), (6.3, -.2, 2.98), .012, 'frame_dark', 5)
    for i, x in enumerate((6.19, 5.63, 5.15, 4.74, 4.36, 4.01, 3.66, 3.24)):
        big = i in (0, 7)
        lantern(k, x, -.2, 2.74 if big else 2.57 + .01 * (i % 3), 1400 + i, .235 if big else .19)
    # 白磁磚柱上的黃海報、畫架、兩支旗，還有一支沒掛旗的空桿
    k.box(6.68, 7.05, 0, .012, 1.32, 1.86, 'cloth_yellow')
    from lane import scribble
    for i in range(5):
        scribble(k, 6.72, 7.01, .012, 1.78 - i * .09, .045, 'goods_tan', 70 + i)
    easel(k, 5.62, .02, 4, 'cloth_white', 'cloth_red', 'black', 60)
    shop_flag(k, (6.73, .5), (6.98, 1.78), .58, -1, .62, 1)
    shop_flag(k, (3.23, 1.36), (2.96, 1.72), .2, -1, .56, 3)
    k.tube((6.42, .36, DECK), (6.42, .36, DECK + .05), .18, 'frame_dark', 14, True)
    k.tube((6.42, .36, DECK), (6.2, .36, 1.35), .013, 'pvc', 6)
    salon_glass_2009(k)
    # 右邊那格停一台藍色小貨車，車斗朝馬路；騎樓口三台機車都是車尾朝外
    with k.at(1.72, -1.52, DECK, 180), scaled(k, 1, .76, .92):
        truck(k)
    for x, y, c, d in ((4.8, -.48, 'car_white', 195), (4.2, -.79, 'car_white', 190), (3.0, -1.12, 'car_black', 197)):
        with k.at(x, y, DECK, d):
            scooter(k, c)


def salon_glass_2009(k):
    """鐵捲門全開，裡面是深色玻璃店面，旁邊一扇木門。"""
    y, (a, b) = INNER, WIDE
    k.box(NARROW[0], b, y - .7, y - .65, DECK, 2.6, 'interior')
    k.box(a, b, y - .09, y - .07, DECK + .1, 2.28, 'glass_shop')
    for i in range(5):
        x = a + (b - a - .05) * i / 4
        k.box(x, x + .05, y - .1, y - .04, DECK, 2.6, 'frame_dark')
    for z0, z1 in ((DECK, DECK + .1), (2.28, 2.34)):
        k.box(a, b, y - .1, y - .04, z0, z1, 'frame_dark')
    k.box(a, b, y - .1, y - .06, 2.34, 2.6, 'goods_dark')
    rnd = random.Random(44)
    for i in range(9):
        x, z = rnd.uniform(4.4, 6.5), rnd.uniform(1.2, 2.0)
        k.box(x, x + rnd.uniform(.08, .2), y - .068, y - .064, z, z + rnd.uniform(.1, .25), rnd.choice(('goods_blue', 'paint_rust', 'goods_white', 'goods_tan')))
    k.box(NARROW[0], NARROW[1], y - .1, y - .05, DECK, 2.3, 'wood')
    k.box(NARROW[0], NARROW[1], y - .1, y - .05, 2.3, 2.6, 'goods_dark')


VIVID = ['sign_red', 'sign_orange', 'sign_yellow', 'sign_green', 'sign_blue', 'sign_purple', 'sign_plum', 'sign_pink']
PALE = ['sign_ice', 'sign_lavender', 'sign_lilac', 'sign_blue', 'sign_green', 'sign_ice']


def petals(k, rnd, n, place, normal, r0, r1, colors=VIVID):
    for i in range(n):
        r = rnd.uniform(r0, r1)
        k.disc(place(i, r), r, colors[i % len(colors)], normal, 22)


def salon_2016(k):
    """魔髮梳子：整面彩色花瓣，白字。"""
    ramp_grate(k, 3.0, 1.0, 'rust', 'rust_plate')
    from lane import outlined
    x0, x1, z0, z1 = 3.6, 6.86, 3.3, 4.6
    salon_board(k, x0, x1, z0, z1, 'sign_white', 'frame_oxblood')
    rnd = random.Random(5)
    spread = lambda a, b: lambda i, r: (a + r + (b - a - 2 * r) * ((i * .382) % 1), .418 + i * .0012, z0 + .07 + r + (z1 - z0 - .14 - 2 * r) * rnd.random())
    petals(k, rnd, 12, spread(x0 + .07, x1 - .07), FRONT_N, .24, .42, PALE)
    base = .418 + 12 * .0012
    for i, (x, z, r, c) in enumerate(((5.75, 4.05, .36, 'sign_green'), (5.45, 4.24, .26, 'cloth_lime'), (5.15, 4.2, .3, 'sign_yellow'), (4.85, 4.18, .32, 'sign_orange'), (4.5, 4.17, .35, 'sign_red'), (4.3, 3.88, .36, 'sign_plum'), (4.7, 3.72, .3, 'sign_maroon'), (5.6, 3.72, .26, 'sign_teal'), (3.92, 4.08, .26, 'sign_green'))):
        k.disc((x, base + i * .0012, z), r, c, FRONT_N, 24)
    outlined(k, '魔髮梳子', 'kai', .42, (5.05, base + .03, 3.98), FRONT, 'sign_white', 'sign_ink')
    k.box(4.2, 5.9, base + .014, base + .017, 3.5, 3.55, 'sign_coral')
    x0, x1, y, z0, z1 = salon_blade(k, 'sign_white', 'frame_oxblood')
    for x, nx in ((x0 - .012, -1), (x1 + .012, 1)):
        rnd = random.Random(9)
        zone = lambda lo, hi: lambda i, r: (x + nx * i * .0012, y - .46 + r + (.92 - 2 * r) * rnd.random(), lo + r + (hi - lo - 2 * r) * ((i * .41) % 1))
        petals(k, rnd, 9, zone(8.95, 9.66), (nx, 0, 0), .16, .28, PALE)
        petals(k, rnd, 9, zone(6.3, 7.45), (nx, 0, 0), .2, .34, ['sign_green', 'sign_red', 'sign_blue', 'sign_yellow', 'sign_plum', 'sign_navy'])
        petals(k, rnd, 8, zone(5.14, 5.8), (nx, 0, 0), .15, .27, PALE)
        k.disc((x, y, 6.05), .15, 'sign_red', (nx, 0, 0), 18)
        for dy in (-.32, .32):
            k.box(x, x + nx * .004, y + dy - .08, y + dy + .08, 5.98, 6.12, 'sign_ink')
    for i, ch in enumerate('魔髮梳子'):
        both_sides(k, x0, x1, y, 8.68 - i * .41, ch, 'kai', .44, 'sign_ink')
    easel(k, 3.95, .02, 20, 'cloth_yellow', 'cloth_yellow', 'goods_tan', 80)
    # 深藏青轎車停在右格，車尾朝馬路
    with k.at(1.82, -1.24, DECK, 178), scaled(k, .86, .83, .86):
        car(k, 'car_midnight')
    salon_window_2016(k)


def salon_window_2016(k):
    """大開口裝了整片玻璃，鐵捲門只放下上面一截；玻璃邊貼白底花瓣直條。"""
    from lane import scribble
    y, (a, b) = INNER, WIDE
    k.box(NARROW[0], b, y - .7, y - .65, DECK, 2.6, 'interior')
    for c, d in (NARROW, WIDE):
        k.box(c, d, y - .1, y - .05, 2.1, 2.6, 'shutter_dark', 's')
        k.box(c, d, y - .11, y - .04, 2.06, 2.12, 'frame_dark')
    k.box(6.56, b, y - .1, y - .04, DECK, 2.1, 'frame_dark')
    k.box(a, 6.56, y - .09, y - .07, DECK + .1, 2.1, 'glass_shop')
    for x in (a, 5.42, 6.52):
        k.box(x, x + .05, y - .1, y - .05, DECK, 2.1, 'frame_dark')
    for z0, z1 in ((DECK, DECK + .1), (.95, 1.0)):
        k.box(a, b, y - .1, y - .05, z0, z1, 'frame_dark')
    rnd = random.Random(16)
    x = 4.6
    while x < 6.4:
        w, h = rnd.uniform(.07, .2), rnd.uniform(.12, .55)
        k.box(x, x + w, y - .068, y - .064, 1.0, 1.0 + h, rnd.choice(('goods_white', 'goods_dark', 'paint_rust', 'goods_blue', 'goods_tan')))
        x += w + rnd.uniform(.02, .12)
    for i in range(5):
        scribble(k, 4.6, 6.4, y - .068, .82 - i * .13, .05, 'goods_white', 90 + i)
    k.box(4.7, 5.2, y - .063, y - .058, 1.43, 1.84, 'cloth_yellow')
    k.box(4.3, 4.5, y - .045, y - .04, 1.1, 2.06, 'cloth_white')
    petals(k, random.Random(3), 10, lambda i, r: (4.4, y - .038 + i * .001, (1.17 if i < 4 else 1.72) + i % 6 * .06), FRONT_N, .04, .07)
    k.vtext('魔髮梳子', 'kai', .09, (4.4, y - .024, 1.62), FRONT, 'sign_ink', 1.1)


def salon_now(k):
    ramp_grate(k, 3.28, 1.12, 'rust_plate', 'black')
    x0, x1, z0, z1 = 3.6, 6.86, 3.35, 4.6
    salon_board(k, x0, x1, z0, z1, 'cloth_ice', 'frame_white')
    k.disc((6.36, .42, 4.0), .3, 'awning_cream', FRONT_N, 28)
    k.disc((6.36, .424, 4.0), .2, 'cloth_white', FRONT_N, 24)
    k.text('亞呼寵物沙龍', 'hei', .36, (4.86, .43, 4.16), FRONT, 'cloth_white')
    k.text('YAHU PET SALON', 'hei', .23, (4.86, .43, 3.72), FRONT, 'cloth_white')
    salon_shutters(k)
    # 三角錐、垂下來的淡紫旗、紫拖鞋
    for x, y, c in ((2.58, .32, 'cone_faded'), (1.28, .32, 'cone')):
        k.box(x - .18, x + .18, y - .18, y + .18, DECK, DECK + .035, c)
        k.tube((x, y, DECK), (x, y, DECK + .66), .13, c, 14, False, .028)
        k.tube((x, y, DECK + .38), (x, y, DECK + .54), .074, 'cloth_white', 14, False, .051)
    y, z0, z1 = .36, DECK, 2.08
    pole = lambda z: 3.46 - .32 * (z - z0) / (z1 - z0)
    k.tube((3.46, y, z0), (3.46, y, z0 + .06), .19, 'concrete_light', 16, True)
    k.tube((3.46, y, z0), (3.14, y, z1), .016, 'pvc', 6)
    # 沒有風，布順著旗桿垂成三道摺
    folds = [(2.05, .03, .06, .1), (1.7, .08, .15, .2), (1.35, .1, .19, .25), (1.0, .11, .2, .25), (.78, .16, .22, .24)]
    for i, (p, q) in enumerate(zip(folds, folds[1:])):
        for j in range(3):
            u = lambda f, n: 0 if n == 0 else f[n]
            d = (0, .05, -.03, .04)
            quad = [(pole(f[0]) - u(f, n), y + .02 + d[n], f[0]) for f, n in ((p, j), (p, j + 1), (q, j + 1), (q, j))]
            k.face(quad, 'cloth_purple' if j == 2 and i < 2 else 'cloth_lilac', FRONT_N)
    for x in (1.18, 1.3, .88):
        k.box(x, x + .09, .85, 1.08, -.33, -.29, 'cloth_purple')


def salon_shutters(k):
    y = INNER
    for a, b in (NARROW, WIDE):
        k.box(a, b, y - .12, y - .08, DECK, 2.6, 'shutter_bronze', 's')
        k.box(a, b, y - .08, y - .03, DECK, DECK + .09, 'frame_bronze')


# ---- 棕磚白陽台樓 ----
def brick_house(k):
    w, d, top = BRICK_W, 13, 13.5
    street.shell(k, w, d, top, 'plaster_white', 'concrete_old', z0=BASE, arcade=3.4)
    # 右緣一根髒髒的水泥柱、左三分之一直條棕磚、最左邊是水管和白邊
    k.box(0, .55, -.35, .04, 3.27, top + .4, 'concrete_front')
    k.box(3.75, 3.95, -.35, .06, 3.87, top, 'tile_white')
    k.box(3.95, 4.85, -.35, 0, 3.87, top, 'tile_brown')
    k.box(4.85, w, -.35, .05, 3.27, top + .3, 'concrete_light')
    k.box(0, w, -.4, .05, 3.27, 3.87, 'tile_white')
    k.box(.55, 3.75, -.02, .0, 3.87, 4.3, 'tile_brown')
    k.tube((5.1, .1, BASE), (5.1, .1, top), .05, 'pvc', 8)
    for n in range(3):
        z = 4.26 + 3.1 * n
        k.box(.55, 3.75, -1.2, 0, z - .1, z, 'plaster_white')
        k.box(.55, 3.75, -.12, .06, z, z + .74, 'tile_white')
        k.wall(.55, 3.75, z, z + 2.75, -1.2, [(.8, 3.5, z + .55, z + 2.1)], 'plaster_white', .1)
        k.box(.7, 3.6, -1.2, -1.06, z + 2.1, z + 2.36, 'trim_orange')
        k.window(.8, 3.5, z + .55, z + 2.1, -1.26, 'frame_dark', ('glass_lit_b', 'glass_lit_a', 'glass_lit_a')[n], 4, (.72,))
        k.box(1.7, 1.9, -1.24, -1.2, z + .6, z + 2.05, 'curtain')
        k.box(.55, 3.75, -1.2, 0, z + 2.75, z + 2.8, 'ceiling')
        with k.at(.0, 0, 0):
            ac_unit(k, .75, -.6, z + .78)
        # 棕磚帶上的小冷氣口
        k.box(4.02, 4.78, -.06, .12, z + 1.72, z + 1.8, 'plaster_white')
        k.box(4.02, 4.78, -.06, .1, z + 2.42, z + 2.5, 'plaster_white')
        k.box(4.12, 4.66, -.1, .16, z + 1.82, z + 2.26, 'pvc')
        k.box(4.16, 4.62, .16, .17, z + 1.86, z + 2.22, 'frame_dark')
    k.box(0, w, -.12, .05, top - .05, top + .5, 'tile_white')
    # 一樓
    for a, b in ((0, .5), (4.72, w)):
        k.box(a, b, -.5, .02, BASE, 3.27, 'tile_oxblood')
    k.box(.5, 4.72, -.35, -.05, 2.82, 3.27, 'concrete_front')
    k.box(.5, 4.72, -.08, -.02, 2.76, 2.84, 'frame_dark')
    k.box(0, w, -3.4, .7, BASE, FLOOR, 'slab')
    ramp(k, 0, w, .7, FLOOR, 1.45, BASE + .015, 'slab')
    k.box(0, w, -3.4, -.35, 3.2, 3.3, 'ceiling')
    k.wall(.1, w, FLOOR, 3.2, -3.3, [(.13, 1.73, FLOOR, 2.72), (*GARAGE, FLOOR, 2.7)], 'plaster_grey', .1)
    side_door(k)
    k.tube((4.95, .14, BASE), (4.95, .14, 2.6), .03, 'pvc', 6)
    k.box(4.84, 5.06, .06, .16, 1.5, 1.8, 'steel')
    water_tank(k, 2.4, -8, top)


GARAGE = (1.95, 4.5)


def side_door(k):
    """髮廊（寵物店）的入口其實開在這棟下面：墊高的水泥地、深綠鋁框兩片玻璃門，門邊一根木柱。"""
    y, z0 = -3.3, DECK - .02
    k.box(0, 1.8, y, -.55, FLOOR, z0, 'slab')
    k.box(.13, 1.73, y - .7, y - .65, z0, 2.72, 'interior')
    k.box(.24, 1.73, y - .07, y - .05, z0 + .08, 2.72, 'glass_shop')
    for x in (.23, .93, .99, 1.68):
        k.box(x, x + .055, y - .09, y - .03, z0, 2.3, 'door_green')
    for z in (z0, 2.22, 2.66):
        k.box(.23, 1.73, y - .09, y - .03, z, z + .08, 'door_green')
    k.box(.13, .23, y - .1, y + .06, z0, 2.6, 'wood_jamb')
    k.box(1.73, 1.95, y, y + .35, FLOOR, 3.2, 'tile_oxblood')


def side_door_now(k):
    y = -3.3
    k.box(.14, .22, y + .06, y + .064, 1.6, 2.55, 'red_paper')
    for i in range(4):
        k.box(.16, .2, y + .064, y + .066, 1.7 + i * .22, 1.8 + i * .22, 'gold')
    for x0, x1, z0, z1, c in ((1.5, 1.62, 1.35, 1.88, 'red_paper'), (1.08, 1.2, 1.38, 1.85, 'cloth_orange'), (.42, .6, 2.35, 2.6, 'cloth_red'), (.68, .74, 2.35, 2.6, 'cloth_white')):
        k.box(x0, x1, y - .048, y - .044, z0, z1, c)


def brick_shutter(k, mat='shutter_cream'):
    a, b = GARAGE
    k.box(a, b, -3.4, -3.36, FLOOR, 2.7, mat, 's')
    k.box(3.2, 3.3, -3.36, -3.3, FLOOR, 2.7, 'frame_dark')


def brick_now(k):
    side_door_now(k)
    brick_shutter(k)
    for x, c, d in ((3.5, 'car_black', 190), (4.1, 'car_black', 176)):
        with k.at(x, -1.5, FLOOR, d):
            scooter(k, c)


def brick_2009(k):
    k.box(*GARAGE, -3.4, -3.38, FLOOR, 2.7, 'interior')
    for x in (2.55, 3.2, 3.85):
        k.box(x, x + .06, -3.38, -3.3, FLOOR, 2.7, 'frame_dark')
    from y2009 import bush
    x, y, z = 4.95, .35, FLOOR
    k.tube((x, y, z), (x, y, z + .4), .2, 'terracotta', 14, True, .27)
    rnd = random.Random(90)
    for i in range(16):
        bush(k, (x + rnd.uniform(-.28, .28), y + rnd.uniform(-.25, .25), z + rnd.uniform(.55, 1.65)), rnd.uniform(.14, .24), 900 + i, 'leaf_gold' if i % 3 else 'leaf', 1)
    # 墨綠色轎車順著路邊停，車頭朝東
    with k.at(1.76, 1.95, BASE + .02, -91):
        car(k, 'van_green')
    with k.at(6.9, -1.0, FLOOR, 183):
        car(k, 'car_black')


def brick_2016(k):
    """一樓空著，鐵門拉起來，裡面堆了些木板。"""
    k.box(*GARAGE, -3.4, -3.38, FLOOR, 2.7, 'interior')
    k.box(.5, .62, -.4, -.05, FLOOR, 2.78, 'cloth_red')
    k.box(4.4, 4.52, -.4, -.05, FLOOR, 2.78, 'cloth_red')
    k.box(4.1, 4.3, -3.3, -3.25, 1.2, 2.5, 'cloth_yellow')
    for i, (a, b, h) in enumerate(((3.0, 4.3, .9), (2.2, 3.4, .55), (3.4, 4.4, .6))):
        k.face([(a, -2.6 + i * .3, FLOOR + .01), (b, -2.6 + i * .3, FLOOR + .01), (b - .1, -3.2, FLOOR + h), (a + .1, -3.2, FLOOR + h * .9)], ('goods_white', 'plaster_tan', 'cloth_white')[i], FRONT_N)
    k.box(2.1, 2.8, -3.2, -2.7, FLOOR, .25, 'wood')
    k.face([(4.6, .5, FLOOR), (5.5, .7, FLOOR), (5.35, .3, .17), (4.8, .2, .25)], 'cloth_white', FRONT_N)
    for z, c in ((1.7, 'cloth_lime'), (1.25, 'cloth_white'), (.9, 'cloth_yellow')):
        k.box(4.84, 5.1, .165, .17, z, z + .36, c)


# ---- 黃綠樓 ----
def yellow_house(k):
    w, d = YELLOW_W, 14
    street.shell(k, w, d, 10.8, 'plaster_olive', 'plaster_tan', z0=BASE, arcade=3.5)
    lower, upper = (.25, 4.05, 4.75, 6.15), (.25, 4.05, 7.75, 9.35)
    k.wall(0, w, 3.4, 11.4, 0, [lower, upper], 'plaster_olive', .15)
    a, b, c, e = lower
    k.window(a, b, c, e, -.1, 'frame_white', 'glass_lit_a', 5, (.68,))
    a, b, c, e = upper
    k.window(a, b, c, e, -.1, 'frame_brown', 'glass_lit_a', 6, (.62,))
    for n in (0, 2, 4):
        x = a + (b - a) * n / 6
        k.box(x + .05, x + (b - a) / 6 - .03, -.128, -.122, c + .05, e - .05, 'curtain_brown')
    for z in (3.45, 6.55, 7.35, 9.7, 11.3):
        k.box(0, w, 0, .05, z, z + .12, 'trim_teal')
    k.box(w - .12, w, -.1, .06, 3.4, 11.4, 'plaster_olive')
    for era in ('y09', 'y24'):  # 2016 年這裡被大招牌蓋住
        with k.part(era):
            k.box(1.2, 2.0, -.08, .3, 4.8, 5.35, 'pvc')
            k.disc((1.6, .305, 5.08), .2, 'frame_dark', FRONT_N, 16)
    with k.part('y09'):
        k.face([(-.05, .02, 6.75), (w + .05, .02, 6.75), (w + .05, .8, 6.35), (-.05, .8, 6.35)], 'metal_grey', (0, .4, 1))
    # 頂樓加蓋的鐵皮
    k.box(0, w, -d, -2.6, 10.8, 13.0, 'metal_cream')
    k.face([(-.1, -2.2, 12.6), (w + .1, -2.2, 12.6), (w + .1, -d / 2, 13.7), (-.1, -d / 2, 13.7)], 'metal_grey', (0, 0, 1))
    k.face([(-.1, -d - .3, 12.6), (w + .1, -d - .3, 12.6), (w + .1, -d / 2, 13.7), (-.1, -d / 2, 13.7)], 'metal_grey', (0, 0, 1))
    for x in (0, w - .4):
        k.box(x, x + .4, -.45, 0, BASE, 3.4, 'concrete_old')
    k.box(0, w, -3.5, .7, BASE, FLOOR, 'slab')
    ramp(k, 0, w, .7, FLOOR, 1.45, BASE + .015, 'slab')
    k.box(0, w, -3.5, 0, 3.2, 3.45, 'concrete_old')
    with k.at(0, 0, FLOOR - .1):
        street.shop_shutters(k, w, -3.4, 3.65, 2, 'shutter_cream')
    k.box(4.0, 4.28, 0, .04, 1.0, 2.6, 'sign_cream')


def low_arcade(k, w, wall, n):
    """通用騎樓，往下接到馬路面、往上撐到二樓底。"""
    with k.at(0, 0, BASE), scaled(k, z=1.17):
        street.arcade(k, w, wall, n)


# ---- 鹿谷那棟，現在的樣子（早年版本在 y2009.tea_house） ----
def tea_house_now(k):
    w, d = TEA_W, 14
    street.shell(k, w, d, 11.0, 'plaster_blush', 'plaster_tan', z0=BASE, arcade=3.5)
    big = [(1.1, 3.7, z, z + 1.65) for z in (4.7, 7.9)]
    small = [(.3, .8, z + .35, z + 1.0) for z in (4.7, 7.9)]
    k.wall(0, w, 3.4, 11.6, 0, big + small, 'plaster_blush', .15)
    for a, b, c, e in big:
        k.window(a, b, c, e, -.1, 'frame_white', 'glass_lit_a', 3, (.7,))
    for a, b, c, e in small:
        k.window(a, b, c, e, -.1, 'frame_white', 'glass_lit_a', 1, ())
    for z in (4.2, 6.75, 7.45, 9.95):
        k.box(0, w, 0, .05, z, z + .22, 'trim_slate')
    # 頂樓鐵皮，屋簷往外斜
    k.box(0, w, -d, -.4, 11.0, 14.0, 'metal_cream')
    for x in (.8, 2.8):
        k.window(x, x + 1.0, 12.0, 13.2, -.36, 'frame_white', 'glass_lit_a', 4, (.33, .66), .03)
    k.face([(-.1, .25, 13.9), (w + .1, .25, 13.9), (w + .1, -d / 2, 15.2), (-.1, -d / 2, 15.2)], 'metal_dark', (0, 0, 1))
    k.box(-.1, w + .1, .2, .28, 13.75, 13.95, 'frame_beige')
    low_arcade(k, w, 'concrete_old', 3)
    # 騎樓裡的銀色休旅車，車頭朝馬路
    with k.at(1.34, -.1, .12 + BASE, 8):
        car(k, 'car_silver', 'suv')
    vertical_sign(k, 4.7, 3.9, 10.6, 1.25, 'sign_red', '活力養生館', .95, 'sign_white')
    light_box(k, 4.7, 4.92, .25, 1.5, 3.2, 3.85, 'sign_cream', 'frame_dark')
    both_sides(k, 4.7, 4.92, .87, 3.52, '窗簾', 'hei', .4, 'sign_red')
