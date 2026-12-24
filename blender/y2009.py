"""2009 年版專屬的部分。依據 Google 街景 2009/6 與 2009/8 的影像；沒寫到的房子兩版共用。"""
import math
import random

from mathutils import Vector

import street
from home import EAST, FRONT, WEST, both_sides, light_box
from street import O, ROT, car, main, on_lane, scooter, vertical_sign, w2l


def build(k):
    with k.part('y09'):
        home(k)
        with k.at(4.8, 0, 0):
            hair_salon(k)
        with k.at(20.66, 0, 0):
            tea_row(k)
        lot(k)
        side_shops(k)
        tin_corner(k)
        fruit_stand(k)
        naming_center(k)
        cake_shop(k)
        far_signs(k)
        vehicles(k)


def front_sign(k, x0, x1, y, z0, z1, face, lines, frame='frame_white'):
    """掛在正面的招牌。lines: (文字, 字型, 字高, 高度比例, 顏色)"""
    k.box(x0, x1, y, y + .22, z0, z1, frame)
    k.box(x0 + .05, x1 - .05, y + .22, y + .235, z0 + .05, z1 - .05, face)
    for text, font, size, f, ink in lines:
        k.text(text, font, size, ((x0 + x1) / 2, y + .25, z0 + (z1 - z0) * f), FRONT, ink)


def bush(k, c, r, seed, mat='leaf', squash=.85):
    """一小團核心加一圈散開的葉片，比單顆圓球像植物。"""
    rnd = random.Random(seed)
    k.blob(c, r * .62, mat, seed, squash, .5)
    for _ in range(int(26 + r * 60)):
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        p = Vector(c) + Vector((d.x, d.y, d.z * squash)) * r * rnd.uniform(.55, 1.15)
        a = d.cross(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))).normalized()
        b = (d + a.cross(d) * rnd.uniform(-.6, .6)).normalized()
        s = rnd.uniform(.05, .1) * (1 + r)
        k.face([p, p + a * s * .5 + b * s, p + b * s * 2.1, p - a * s * .5 + b * s], mat, d)


def pot_plant(k, x, y, z, r, mat, seed):
    k.tube((x, y, z), (x, y, z + r * .9), r * .42, 'terracotta', 14, True, r * .55)
    rnd = random.Random(seed)
    for i in range(5):
        bush(k, (x + rnd.uniform(-.35, .35) * r, y + rnd.uniform(-.35, .35) * r, z + r * (1.3 + .3 * i)), r * rnd.uniform(.5, .8), seed * 10 + i, mat, 1)


# ---- 老家 ----
def home(k):
    # 騎樓前的鐵架雨遮，紅字店名
    k.box(-.12, 4.62, .06, 1.15, 2.8, 3.24, 'canopy_metal')
    k.box(-.16, 4.66, .06, 1.19, 3.24, 3.28, 'frame_dark')
    k.box(-.1, 4.6, 1.15, 1.165, 2.83, 3.21, 'plaster_grey')
    for i, ch in enumerate('三正中藥房'):
        k.text(ch, 'hei', .38, (3.75 - i * .74, 1.18, 3.02), FRONT, 'sign_lantern')
    for x in (-.06, 1.35, 4.5):
        k.box(x, x + .07, 1.05, 1.12, 0, 2.8, 'frame_dark')
    # 撐開的綠色遮雨棚
    k.face([(-.05, -.5, 3.2), (-.05, -4.4, 3.2), (-1.5, -4.4, 2.5), (-1.5, -.5, 2.5)], 'awning_green', (-.4, 0, 1))
    k.face([(-1.5, -.5, 2.5), (-1.5, -4.4, 2.5), (-1.5, -4.4, 2.32), (-1.5, -.5, 2.32)], 'awning_green', (-1, 0, 0))
    k.box(-1.515, -1.505, -1.5, -.8, 2.34, 2.48, 'cloth_white')
    for y in (-.55, -4.35):
        k.tube((-.02, y, 1.9), (-1.48, y, 2.46), .016, 'steel', 6)
    # 白色牆角柱，上面有褪色的「三」和藍字貼條
    with k.part('y09_16'):
        k.box(-.23, -.04, -.38, -.02, 1.75, 3.1, 'cloth_white')
        k.text('三', 'kai', .3, (-.245, -.2, 2.8), WEST, 'rust')
    k.box(-.24, -.23, -.3, -.1, 1.85, 2.5, 'paint_blue')
    signs(k)
    plants(k)
    # 騎樓裡的雜物
    k.tube((3.9, -.9, .12), (3.9, -.9, .95), .24, 'cloth_red', 12, True, .2)
    k.box(3.5, 3.95, -.55, -.4, .12, .85, 'plaster_tan')
    k.tube((3.65, -1.0, .12), (3.85, -.45, 1.5), .02, 'wood', 6)
    with k.at(2.6, -1.7, .12, 105):
        scooter(k, 'car_silver')
    k.box(-.35, -.3, -7.4, -5.0, 0, 1.6, 'metal_mint')


def signs(k):
    x0, x1 = 4.56, 4.76
    with k.part('y09_16'):
        two_row_box(k, 4.2, 4.85, 'sign_green', ('性病', '補腎'), '特效藥', .24, 'sign_white')
    two_row_box(k, 4.95, 5.6, 'plaster_tan', ('婦女', '嬰兒'), '用品', .32, 'sign_white')
    light_box(k, x0, x1, .1, 1.3, 3.4, 4.08, 'sign_maroon')
    # 雨遮前緣的藍底白圓小燈箱
    light_box(k, x0, x1, 1.2, 1.82, 2.5, 3.3, 'sign_navy', 'frame_white')
    for x, nx in ((x0 - .02, -1), (x1 + .02, 1)):
        k.disc((x, 1.51, 2.98), .21, 'sign_white', (nx, 0, 0), 24)
        k.box(x - .004, x + .004, 1.29, 1.73, 2.56, 2.66, 'sign_white')
    # 西北角的燈箱只剩白框
    for a, b, c, d in ((.12, 1.5, 3.55, 3.63), (.12, 1.5, 4.6, 4.68), (.12, .2, 3.55, 4.68), (1.42, 1.5, 3.55, 4.68)):
        k.box(.14, .32, a, b, c, d, 'frame_white')
    # 門口的水泥電線桿和上面的廣告貼紙
    k.tube((5.05, 1.35, 0), (5.05, 1.35, 5.7), .14, 'concrete_light', 12, True, .12)
    k.box(4.88, 4.9, 1.2, 1.5, 1.9, 2.45, 'cloth_yellow')
    k.box(4.86, 4.88, 1.13, 1.57, .95, 1.75, 'cloth_white')
    for i, z in enumerate((1.6, 1.38, 1.18)):
        k.box(4.85, 4.86, 1.18, 1.52, z - .05, z + .05, ('paint_blue', 'cloth_blue', 'cloth_red')[i])


def two_row_box(k, z0, z1, face, rows, tail, size, ink):
    """小字燈箱：一邊兩行、一邊一行，兩面的左右相反。"""
    x0, x1 = 4.56, 4.76
    light_box(k, x0, x1, .1, 1.3, z0, z1, face)
    mid = (z0 + z1) / 2
    for x, u, s in ((x0 - .03, WEST, 1), (x1 + .03, EAST, -1)):
        for t, dz in zip(rows, (.14, -.14)):
            k.text(t, 'hei', .23, (x, .7 + s * .33, mid + dz), u, ink)
        k.text(tail, 'hei', size, (x, .7 - s * .24, mid), u, ink)


def plants(k):
    rnd = random.Random(2009)
    leaf = lambda: rnd.choice(['leaf', 'leaf', 'leaf_dark'])
    u = rnd.uniform
    # 二樓一小排、三樓整叢垂到欄杆外、四樓和頂樓沿著女兒牆
    for z, n, x0, x1, r, dry in ((3.5, 7, .5, 4.1, .24, .3), (6.8, 13, 2.4, 4.4, .34, 0), (10.1, 7, 2.6, 4.3, .24, 0), (13.4, 16, .4, 4.2, .27, .15)):
        for i in range(n):
            x = x0 + (x1 - x0) * i / (n - 1)
            bush(k, (x + u(-.1, .1), u(-.4, -.1), z + u(1.0, 1.35)), r * u(.8, 1.25), 900 + int(z) * 30 + i, 'leaf_dry' if rnd.random() < dry else leaf(), .8)
            if i % 2:
                k.tube((x, -.38, z), (x, -.38, z + .75), .12, 'terracotta', 10, True, .15)
    for i in range(12):
        bush(k, (u(3.0, 4.45), u(.05, .35), 7.9 - u(0, .95)), u(.15, .28), 1300 + i, leaf(), 1.0)
    for i in range(7):
        bush(k, (u(.5, 1.5), -7.6 + u(-.5, .5) - i * .1, 14.1 + u(0, .5)), u(.25, .4), 1340 + i, leaf(), .9)
    for i in range(6):
        bush(k, (.35 + u(-.1, .1), -8.3 - i * .6, 14.5 + u(-.1, .2)), u(.18, .3), 1350 + i, leaf(), .9)
    # 門口的石盆小樹
    k.tube((4.75, .72, .1), (4.75, .72, .35), .2, 'concrete_light', 14, True, .12)
    k.tube((4.75, .72, .35), (4.75, .72, .8), .15, 'concrete_light', 14, True, .32)
    for i in range(12):
        bush(k, (4.75 + u(-.45, .45), .72 + u(-.4, .4), u(.95, 2.2)), u(.17, .32), 1370 + i, leaf(), 1.0)


# ---- 隔壁 ----
def hair_salon(k):
    w = 5.8
    front_sign(k, 2.9, w + .1, .1, 3.3, 4.65, 'sign_yellow', (('速剪·燙染', 'kai', .62, .32, 'sign_red'),), 'frame_dark')
    k.box(2.95, w + .05, .335, .34, 4.12, 4.6, 'sign_lavender')
    k.text('特色8 男·幼', 'hei', .36, (4.38, .355, 4.36), FRONT, 'sign_purple')
    vertical_sign(k, w - .2, 4.95, 11.6, 1.3, 'sign_lavender', '特色8髮型工作室', .84, 'sign_plum')
    # 一整排紅燈籠
    for i in range(6):
        x = 2.75 + i * .5
        k.blob((x, .2, 2.7), .23, 'sign_lantern', 1400 + i, 1.05, .02)
        for z in (2.45, 2.93):
            k.tube((x, .2, z), (x, .2, z + .04), .1, 'gold', 10, True)
        k.tube((x, .2, 1.98), (x, .2, 2.45), .035, 'cloth_red', 6)
    k.tube((2.5, .2, 3.0), (5.5, .2, 3.0), .012, 'wire', 5)
    # 黃底紅點的轉角燈與柱上海報
    k.box(5.42, 5.72, .12, .42, 2.0, 3.15, 'sign_yellow')
    rnd = random.Random(8)
    for i in range(12):
        k.disc((5.42 + rnd.uniform(.05, .25), .425, 2.1 + i * .085), .035, 'sign_red', (0, 1, 0), 10)
    k.box(5.42, 5.74, .005, .02, 1.05, 1.75, 'cloth_yellow')
    pot_plant(k, 5.55, .55, .1, .5, 'leaf_dark', 77)
    # 畫架與夜市風直旗
    for dx in (-.28, .28):
        k.tube((3.2 + dx, .15, .1), (3.2, -.05, 1.6), .025, 'wood', 6)
    k.box(2.95, 3.45, .12, .15, .6, 1.3, 'cloth_white')
    k.tube((1.9, .55, .0), (1.9, .55, 2.5), .015, 'steel', 6)
    k.box(1.58, 1.88, .54, .55, .7, 2.4, 'cloth_yellow')
    k.vtext('剪髮燙染', 'hei', .26, (1.73, .565, 2.18), FRONT, 'cloth_red', 1.4)
    for x, c, d in ((4.2, 'car_white', 15), (4.75, 'car_black', 8)):
        with k.at(x, -.9, .1, d):
            scooter(k, c)


def tea_row(k):
    with k.part('y09_16'):
        tea_house(k)
    front_sign(k, .35, 2.5, .08, 3.3, 4.2, 'sign_blue', (('阿里山茶 杉林溪茶', 'hei', .23, .7, 'sign_yellow'), ('陳年老茶', 'hei', .3, .3, 'sign_white')))
    tea_stall(k)
    light_box(k, 4.6, 4.82, .2, 1.7, 3.4, 4.2, 'sign_white', 'frame_dark')
    both_sides(k, 4.6, 4.82, .95, 3.98, '窗簾 地毯', 'hei', .26, 'sign_red')
    both_sides(k, 4.6, 4.82, .95, 3.62, '地磚 百葉窗', 'hei', .23, 'sign_navy')
    for i, c in enumerate(('car_white', 'scooter_red', 'car_black')):
        with k.at(2.9 + i * .65, .6, .1, 12):
            scooter(k, c)


def tea_house(k):
    """鹿谷製茶廠、三陽機車、永新裝潢行：同一排淺黃磁磚三樓街屋，灰綠色飾條。"""
    w, d, bays = 5.0, 13, 2
    street.shell(k, w, d, 10.6, 'plaster_yellow', 'concrete_old')
    b = w / bays
    for i in range(bays):
        x0, x1 = i * b, (i + 1) * b
        for z in (3.5, 6.9):
            k.box(x0, x1, -1.0, 0, z - .3, z, 'plaster_yellow')
            k.box(x0 + .1, x1 - .1, -.12, .06, z, z + 1.0, 'plaster_yellow')
            for c in (z + .02, z + .88):
                k.box(x0 + .1, x1 - .1, .06, .075, c, c + .1, 'trim_teal')
            k.wall(x0, x1, z, z + 3.1, -1.0, [(x0 + .3, x1 - .3, z + .5, z + 2.4)], 'plaster_yellow', .1)
            k.window(x0 + .3, x1 - .3, z + .5, z + 2.4, -1.06, 'frame_dark', 'glass_lit_b' if (i + (z > 5)) % 2 else 'glass_lit_a', 4, (.7,))
        k.box(x0, x0 + .12, -1.0, .05, 3.2, 10.6, 'plaster_yellow')
        k.box(x0 + .02, x0 + .1, .05, .065, 3.2, 10.6, 'trim_teal')
    k.box(0, w, -1.0, .03, 9.95, 10.6, 'plaster_yellow')
    k.box(0, w, .03, .05, 9.95, 10.1, 'trim_teal')
    k.box(.2, w - .2, -d + .3, -6.5, 10.6, 14.4, 'metal_mint')
    street.arcade(k, w, 'plaster_tan', 3)
    # 鹿谷製茶廠：一支高招牌、橫幅茶單、騎樓招牌
    vertical_sign(k, .05, 5.0, 11.6, 1.5, 'sign_green', '鹿谷製茶廠', 1.15, 'sign_white')
    light_box(k, .05, .27, .25, 1.75, 11.65, 12.75, 'sign_white', 'frame_dark')
    both_sides(k, .05, .27, 1.0, 12.2, '茶', 'kai', .95, 'sign_green')
    light_box(k, .05, .27, .35, 1.65, 3.75, 4.9, 'sign_green', 'frame_dark')
    both_sides(k, .05, .27, 1.0, 4.6, '彰化', 'hei', .42, 'sign_white')
    both_sides(k, .05, .27, 1.0, 4.08, '推廣中心', 'hei', .27, 'sign_yellow')
    k.box(.45, 2.4, -.05, .03, 2.7, 3.15, 'teal_dark')
    k.text('鹿谷製茶廠', 'kai', .33, (1.42, .045, 2.93), FRONT, 'sign_cream')
    # 三陽機車、永新裝潢行
    vertical_sign(k, 2.5, 3.4, 7.8, 1.0, 'sign_red', '三陽機車', .82, 'sign_cream')
    light_box(k, 2.5, 2.72, .25, 1.25, 7.85, 8.4, 'sign_cream', 'frame_dark')
    both_sides(k, 2.5, 2.72, .75, 8.12, 'SYM', 'hei', .36, 'sign_navy')
    vertical_sign(k, 4.6, 4.3, 9.0, 1.1, 'sign_blue', '永新裝潢行', .84, 'sign_white')


def tea_stall(k):
    with k.at(.5, .15, .1):
        for x in (0, 1.9):
            for y in (0, 1.0):
                k.tube((x, y, 0), (x, y, 2.2), .025, 'steel', 6)
        k.box(-.1, 2.0, -.1, 1.15, 2.2, 2.26, 'metal_green')
        k.box(-.1, 2.0, 1.1, 1.13, 1.85, 2.2, 'cloth_white')
        k.text('烏龍茶', 'kai', .28, (.95, 1.145, 2.03), FRONT, 'paint_blue')
        k.box(0, 1.9, .3, 1.0, 0, .85, 'cloth_green')
        k.text('台灣好茶', 'hei', .3, (.95, 1.015, .45), FRONT, 'cloth_yellow')
        rnd = random.Random(6)
        for i in range(10):
            k.tube((.15 + i * .18, .5 + (i % 2) * .22, .85), (.15 + i * .18, .5 + (i % 2) * .22, 1.12), .07, rnd.choice(['cloth_red', 'gold', 'cloth_green', 'steel']), 10, True)
        k.box(-.1, -.06, .2, 1.1, .1, 1.3, 'cloth_white')
        k.text('茶', 'kai', .7, (-.115, .65, .75), WEST, 'cloth_green')


# ---- 右邊空地 ----
def lot(k):
    with k.part('y09_16'):
        lot_frame(k)
    weeds(k, 70, 1500, .5)
    for x, yy, deg, c in ((-3.2, -3.9, 62, 'car_silver'), (-7.6, -7.4, 70, 'car_maroon')):
        with k.at(x, yy, .05, deg):
            car(k, c)


def weeds(k, n, seed, size):
    """雜草沿牆長，越靠牆越高。"""
    rnd = random.Random(seed)
    u = rnd.uniform
    for i in range(n):
        t = rnd.random()
        bush(k, (-.5 - 1.9 * t ** 1.5, u(-17.5, -.6) if i % 4 else u(-2.4, -.4), .1 + .1 * (1 - t)), u(.22, size), seed + i, 'leaf' if i % 3 else 'leaf_dark', .6)


def lot_frame(k):
    rnd = random.Random(12)
    u = rnd.uniform
    # 後面爬滿藤蔓的矮牆
    for i in range(44):
        bush(k, (u(-6.4, -.8), -18.5 + u(-.4, .5), u(.4, 2.9)), u(.5, .9), 1600 + i, 'leaf_dark' if i % 3 else 'leaf', .9)
    # 只剩骨架的生鏽拱架
    y = -9.8
    for x in (-1.3, -6.6):
        for dx in (0, .3):
            k.tube((x + dx, y, 0), (x + dx, y, 2.6), .035, 'rust', 6)
        for i in range(6):
            k.tube((x + .3 * (i % 2), y, .2 + i * .4), (x + .3 * (1 - i % 2), y, .6 + i * .4), .015, 'rust', 5)
        k.tube((x + .15, y, 2.6), (x + .15, y - 5.0, 2.6), .03, 'rust', 6)
        k.tube((x + .15, y - 5.0, 0), (x + .15, y - 5.0, 2.6), .035, 'rust', 6)
    top = lambda t: 2.75 + .75 * (1 - abs(2 * t - 1))
    n = 10
    for i in range(n):
        a, b = i / n, (i + 1) / n
        xa, xb = -1.15 - 5.3 * a, -1.15 - 5.3 * b
        k.tube((xa, y, top(a)), (xb, y, top(b)), .03, 'rust', 6)
        k.tube((xa, y, 2.55), (xb, y, 2.55), .03, 'rust', 6)
        k.tube((xa, y, 2.55), (xb, y, top(b)), .014, 'rust', 5)
        k.tube((xb, y, 2.55), (xb, y, top(b)), .014, 'rust', 5)
    # 路口的藍色電信箱和貼滿廣告的垃圾
    p = w2l((13.3, -6.0))
    with k.at(p[0], p[1], 0, 70 - ROT):
        k.box(-.45, .45, -.35, .35, 0, 1.75, 'paint_blue')
        k.box(-.5, .5, -.4, .4, 1.75, 1.85, 'steel')
        k.box(-.3, .3, .35, .36, .9, 1.5, 'cloth_white')
        for i in range(3):
            k.blob((.9 + i * .3, .1 * i, .25), .32, 'teal_dark', 1700 + i, .8, .4)


def side_shops(k):
    """慈生街：紅邊鐵皮屋當年是一整排拉下的鐵捲門。"""
    a, b = w2l((19.6, -48)), w2l((15.4, -22.4))
    ln = math.hypot(b[0] - a[0], b[1] - a[1])
    with k.at(a[0], a[1], 0, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))):
        for i in range(5):
            x = ln - 3.9 - i * 3.75
            k.box(x, x + 3.4, .02, .07, .05, 2.75, 'shutter' if i % 2 else 'shutter_dark')
        k.box(ln - 19, ln, .02, .12, 2.85, 3.05, 'frame_dark')
        k.box(ln - 4.8, ln - 2.6, .05, .12, 3.7, 4.5, 'wood')
        k.box(ln - 14.5, ln - 11.2, .1, .3, 2.9, 3.6, 'paint_blue')
        k.face([(ln - 19, .1, 2.8), (ln - 15.4, .1, 2.8), (ln - 15.4, 1.5, 2.35), (ln - 19, 1.5, 2.35)], 'plaster_tan', (0, .4, 1))


# ---- 油漆行那個角 ----
def tin_corner(k):
    with k.part('y09_16'):
        tin_sheds(k)
    with tin_frame(k):
        appliance_shop(k)


def tin_frame(k):
    p = w2l((1.6, -5.0))
    return k.at(p[0], p[1], 0, 184 - ROT)


def tin_sheds(k):
    with tin_frame(k):
        # 局部 +X 往西、+Y 往南，門面朝 -Y 的中正路
        k.box(0, 3.2, .4, 6.0, 0, 2.5, 'metal_green')
        k.face([(-.3, 0, 2.55), (3.5, 0, 2.55), (3.5, 6.3, 3.3), (-.3, 6.3, 3.3)], 'metal_cream', (0, 0, 1))
        k.box(1.9, 2.8, .36, .4, 0, 2.0, 'steel')
        for x, z, c in ((.4, 1.7, 'cloth_yellow'), (.9, 1.6, 'sign_pink'), (1.3, 1.75, 'cloth_white')):
            k.box(x, x + .35, .37, .4, z, z + .45, c)
        # 朝慈生街的油桶窗
        k.box(-.04, 0, 1.5, 4.6, .55, 2.15, 'interior')
        for zz in (.6, 1.3, 2.0):
            k.box(-.12, -.04, 1.5, 4.6, zz, zz + .06, 'wood')
        for i in range(6):
            k.tube((-.12, 1.8 + i * .5, .7), (-.12, 1.8 + i * .5, 1.25), .16, 'steel' if i % 2 else 'plaster_white', 12, True)
        for i in range(3):
            k.path([(-.15, 2.0 + i * .8, .9), (-.4, 2.1 + i * .8, .4), (-.35, 2.5 + i * .8, .12), (-.2, 2.9 + i * .8, .5)], .025, 'black', 6)
        # 鐵皮棚
        k.box(3.5, 7.4, 5.6, 5.8, 0, 3.0, 'interior')
        for x in (3.45, 7.35):
            k.box(x, x + .08, .4, 5.8, 0, 2.9, 'interior')
            k.box(x - .03, x + .11, .1, .24, 0, 2.7, 'rust')
        k.face([(3.2, -.5, 2.7), (7.8, -.5, 2.7), (7.8, 6.2, 3.7), (3.2, 6.2, 3.7)], 'metal_grey', (0, 0, 1))
        k.box(3.2, 7.8, -.5, -.46, 2.4, 2.72, 'plaster_tan')
        k.blob((5.6, 4.0, .6), 1.0, 'cloth_blue', 1800, .75, .3)
        for i, x in enumerate((7.1, 7.6, 8.0)):
            pot_plant(k, x, -.75, 0, .42, 'leaf' if i % 2 else 'leaf_dark', 180 + i)
        # 只剩空殼的直立燈箱
        for y in (.2, .5):
            k.tube((3.3, y, 0), (3.3, y, 8.4), .035, 'rust', 6)
        for i in range(5):
            z = 3.5 + i * .98
            k.box(3.22, 3.42, -.55, .15, z, z + .85, 'rust')
            k.box(3.2, 3.44, -.49, .09, z + .07, z + .78, 'blank_board')
        appliance_hall(k)


HALL = (8.3, 16.9, 10.5)


def appliance_hall(k):
    """中古電器行：綠色鐵皮兩層樓，前面一支大招牌。"""
    x0, x1, d = HALL
    k.box(x0, x1, 0, d, 0, 6.2, 'metal_green')
    mid = (x0 + x1) / 2
    for y in (0, d):
        k.face([(x0, y, 6.2), (x1, y, 6.2), (mid, y, 7.5)], 'metal_green', (0, -1 if y == 0 else 1, 0))
    for x in (x0 - .25, x1 + .25):
        k.face([(x, -.3, 6.12), (x, d + .3, 6.12), (mid, d + .3, 7.56), (mid, -.3, 7.56)], 'metal_grey', (0, 0, 1))
    with k.at(x1, 0, 0, 180):
        # 轉過來之後 +Y 朝馬路，x=0 在西端
        w = x1 - x0
        for x in (1.0, 6.2):
            k.window(x, x + 1.4, 4.2, 5.2, .04, 'frame_dark', 'glass_lit_a', 6, (), .03)
        for y in (.35, 1.75):
            k.tube((w - 1.4, y, 2.9), (w - 1.4, y, 9.6), .05, 'frame_dark', 6)


def appliance_shop(k):
    x0, x1, d = HALL
    with k.at(x1, 0, 0, 180):
        w = x1 - x0
        k.box(.3, w - .3, 0, .04, .05, 2.9, 'interior')
        k.face([(.2, .05, 3.35), (w - .2, .05, 3.35), (w - .2, 1.5, 2.9), (.2, 1.5, 2.9)], 'cloth_red', (0, .4, 1))
        rnd = random.Random(31)
        for i in range(9):
            x = .5 + i * .82
            h = rnd.choice([.75, .85, 1.5])
            k.box(x, x + .62, .1, .7, .15, .15 + h, rnd.choice(['frame_white', 'frame_white', 'pvc', 'steel']))
            if h < 1:
                k.disc((x + .31, .71, .15 + h * .5), .2, 'car_glass', (0, 1, 0), 16)
        k.box(.2, w - .2, 0, .9, 0, .15, 'paint_blue')
        # 直招與頂上的橫招，面向東西兩側來車
        sx = w - 1.5
        vertical_sign(k, sx, 4.1, 8.9, 1.5, 'sign_white', '專業電器修理', .8, 'sign_red')
        light_box(k, sx, sx + .22, .1, 2.5, 9.0, 9.9, 'sign_lavender', 'frame_white')
        both_sides(k, sx, sx + .22, 1.3, 9.45, '中古電器', 'hei', .52, 'sign_red')
        light_box(k, sx, sx + .22, .2, 2.4, 3.2, 4.0, 'sign_blue', 'frame_white')
        both_sides(k, sx, sx + .22, 1.3, 3.6, '液晶電視', 'hei', .46, 'sign_yellow')
        # 路邊的直立看板
        k.box(w + .1, w + .75, .5, .58, .3, 2.9, 'cloth_red')
        k.vtext('大小家電回收', 'hei', .36, (w + .42, .595, 2.62), FRONT, 'cloth_white', 1.15)
        k.box(w - .75, w + .05, .5, .58, .3, 2.9, 'cloth_blue')
        for i, t in enumerate(('電腦', '電視', '冷氣', '洗衣機', '電冰箱')):
            k.text(t, 'hei', .3 if len(t) == 2 else .24, (w - .35, .595, 2.6 - i * .5), FRONT, 'cloth_white')
        # 再過去的水族館招牌
        for y in (.3, 1.6):
            k.tube((-1.2, y, 0), (-1.2, y, 11.0), .05, 'steel', 6)
        vertical_sign(k, -1.3, 5.6, 11.4, 1.35, 'sign_navy', '龍谷寵物水族館', .78, 'sign_white')
        light_box(k, -1.3, -1.08, .1, 2.9, 4.2, 5.4, 'sign_blue', 'frame_white')
        both_sides(k, -1.3, -1.08, 1.5, 4.8, '水族館', 'kai', .82, 'sign_white')


# ---- 對面兩個角 ----
def fruit_stand(k):
    a, b = w2l((-9.5, 9.9)), w2l((-2.0, 12.0))
    deg = math.degrees(math.atan2(a[1] - b[1], a[0] - b[0]))
    ln = math.hypot(b[0] - a[0], b[1] - a[1])
    rnd = random.Random(44)
    with k.at(b[0], b[1], 0, deg):
        k.box(.8, .92, .15, 2.35, 4.2, 6.2, 'sign_white')
        for a0, a1, c0, c1 in ((.1, .18, 4.15, 6.25), (2.32, 2.4, 4.15, 6.25), (.1, 2.4, 4.15, 4.22), (.1, 2.4, 6.18, 6.25)):
            k.box(.78, .94, a0, a1, c0, c1, 'frame_white')
        both_sides(k, .8, .92, 1.25, 5.45, '人間福報', 'kai', .52, 'sign_red')
        both_sides(k, .8, .92, 1.25, 4.65, '訂閱專線', 'hei', .28, 'sign_navy')
        k.box(-.2, 3.4, 1.0, 1.02, 2.5, 3.1, 'cloth_red')
        k.text('國小 國中', 'hei', .36, (1.6, 1.035, 2.8), FRONT, 'cloth_white')
        k.box(3.4, ln, .02, .07, .1, 2.8, 'shutter')
        k.box(1.2, 1.7, .2, .7, 0, 3.0, 'tile_grey')
        # 一箱箱水果
        for i in range(6):
            x, y = 1.9 + i * .95, .55 + (i % 2) * .55
            k.box(x, x + .75, y, y + .5, 0, .32 + .3 * (i % 3 == 0), rnd.choice(['paint_blue', 'cloth_blue', 'cloth_green']))
            for j in range(6):
                k.blob((x + .14 + (j % 3) * .23, y + .14 + (j // 3) * .22, .4 + .3 * (i % 3 == 0)), .12, rnd.choice(['cloth_red', 'gold', 'cloth_orange']), 1900 + i * 9 + j, 1, .05)
        # 轉角疊高的塑膠籃
        for i in range(5):
            for j in range(3):
                for z in range(rnd.randint(2, 5)):
                    c = rnd.choice(['cloth_yellow', 'cloth_yellow', 'cloth_yellow', 'cloth_blue', 'cloth_red'])
                    x, y = -.9 - j * .62, -1.0 - i * .8
                    k.box(x - .55, x, y - .7, y, z * .32, z * .32 + .26, c)
                    k.box(x - .53, x - .02, y - .68, y - .02, z * .32 + .26, z * .32 + .3, 'interior')
        with k.part('y09_16'):
            light_box(k, ln + 5.0, ln + 5.2, .2, 2.6, 4.2, 5.8, 'sign_red', 'frame_white')
            both_sides(k, ln + 5.0, ln + 5.2, 1.4, 5.0, '慈生', 'kai', .95, 'sign_white')


def naming_center(k):
    """喜餅牆前面的宛柒命名中心。"""
    p = w2l((14.2, 13.6))
    right = (1, 0, 0)
    with k.at(p[0], p[1], 0, 4):
        k.box(5.0, 12.7, -.75, -.6, 2.95, 4.35, 'sign_green')
        k.box(4.95, 12.75, -.6, -.52, 2.9, 4.4, 'frame_dark')
        k.text('宛柒命名中心', 'kai', .86, (8.85, -.77, 3.62), right, 'sign_white', stretch=1.25)
        k.text('【姓名學】', 'hei', .24, (8.85, -.77, 4.2), right, 'sign_yellow')
        k.text('命名·嬰兒·擇日·店名·住家·開運·設計', 'hei', .2, (8.85, -.77, 3.1), right, 'sign_white')
        k.box(5.3, 12.4, -.08, -.02, .05, 2.75, 'interior')
        for x, z0, z1, w, size in ((5.0, 4.9, 6.6, 1.8, 0), (12.6, 4.6, 9.4, 1.3, .74)):
            y0 = -1.0 - w
            light_box(k, x, x + .2, y0, y0 + w, z0, z1, 'sign_green', 'frame_dark')
            for z in (z0 + .2, z1 - .2):
                k.tube((x + .1, y0 + w, z), (x + .1, -.4, z), .04, 'rust', 6)
            if size:
                for i, ch in enumerate('宛柒命名中心'):
                    both_sides(k, x, x + .2, y0 + w / 2, z1 - .55 - i * .72, ch, 'kai', size, 'sign_white')
            else:
                both_sides(k, x, x + .2, y0 + w / 2, 5.7, '宛柒命名', 'kai', .43, 'sign_white')
                both_sides(k, x, x + .2, y0 + w / 2, 6.3, '姓名學', 'hei', .2, 'sign_yellow')
            for y in (-.4, -.75):
                k.tube((x + .1, y, 2.8), (x + .1, y, z1 + .5), .04, 'rust', 6)
        for x0, x1 in ((5.1, 8.6), (12.7, 9.0)):
            k.tube((x0, -.5, 7.0), (x1, -.3, 3.9), .05, 'steel', 6)
        rnd = random.Random(3)
        for i in range(9):
            bush(k, (-.5 + rnd.uniform(-.6, .9), -.3 + rnd.uniform(-.5, .5), rnd.uniform(.3, 1.7)), rnd.uniform(.35, .6), 2000 + i)
        k.face([(1.6, .42, .1), (3.9, .42, .05), (3.3, .4, 1.2), (2.0, .4, 1.6)], 'cloth_orange', (0, -1, 0))


def cake_shop(k):
    """老家正對面的加樂麗蛋糕喜餅，以及側牆完整的紅字店名。"""
    a, b = w2l((32.3, 19.4)), w2l((28.5, 29.8))
    ln, h, d = math.hypot(b[0] - a[0], b[1] - a[1]), 18.4, 6.2
    with k.at(a[0], a[1], 0, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))):
        k.vtext('加樂麗西點', 'kai', 1.75, (ln * .16, .03, h - 1.5), FRONT, 'paint_red', 1.1)
        k.text('麵包', 'kai', 1.75, (ln * .165, .03, h - 11.7), FRONT, 'paint_red')
        with k.at(0, -d, 0, 90):
            front_sign(k, .1, d - .1, .5, 3.05, 4.3, 'sign_purple', (('加樂麗蛋糕喜餅', 'kai', .72, .62, 'sign_cream'), ('彌月蛋糕·生日蛋糕·訂婚喜餅', 'hei', .23, .16, 'sign_cream')))
            k.face([(.1, .1, 3.05), (d - .1, .1, 3.05), (d - .1, 1.7, 2.6), (.1, 1.7, 2.6)], 'awning_maroon', (0, .4, 1))
            k.face([(.1, 1.7, 2.6), (d - .1, 1.7, 2.6), (d - .1, 1.72, 2.35), (.1, 1.72, 2.35)], 'cloth_white', (0, 1, 0))
            k.box(.15, d - .15, .01, .05, .2, 2.7, 'glass_cake')
            k.box(.15, d - .15, 0, .5, 0, .35, 'frame_dark')
            for i in range(7):
                x = .15 + i * (d - .36) / 6
                k.box(x, x + .06, .05, .1, .2, 2.7, 'steel')
            rnd = random.Random(5)
            for z in (.75, 1.15, 1.55, 1.95):
                k.box(.2, d - 1.7, .05, .3, z, z + .03, 'steel')
                for i in range(15):
                    k.box(.3 + i * .28, .5 + i * .28, .09, .27, z + .03, z + rnd.uniform(.1, .2), rnd.choice(['gold', 'cloth_white', 'sign_pink', 'wood']))
            pot_plant(k, d + .5, 1.0, 0, .55, 'leaf_dark', 210)
            vertical_sign(k, d - .4, 5.2, 12.8, 1.3, 'sign_lilac', '加樂麗蛋糕喜餅', 1.0, 'sign_white')


def far_signs(k):
    """街道兩側更遠的招牌；看得清楚的寫字，看不清楚的只放空白色塊。"""
    south, north = street.ROWS[:7], street.ROWS[7:]
    keep = k.m
    for part, m, args in (
        ('y09', south[0], (1.4, 4.0, 7.4, .95, 'sign_red', '刁師傅', .8, 'sign_white')),
        ('y09_16', south[0], (3.9, 4.0, 11.4, 1.0, 'sign_orange', '犁記餅店', .85, 'sign_ink')),
        ('y09_16', north[0], (.1, 5.0, 12.0, 1.4, 'sign_teal', '王厚坤診所', 1.05, 'sign_white')),
    ):
        k.m = m
        with k.part(part):
            vertical_sign(k, *args)
    k.m = south[0]
    light_box(k, 1.4, 1.62, .2, 1.25, 3.2, 3.95, 'sign_yellow', 'frame_dark')
    both_sides(k, 1.4, 1.62, .72, 3.58, '牛肉麵', 'hei', .3, 'sign_red')
    rnd = random.Random(77)
    for m in south[1:] + north[1:]:
        k.m = m
        blurry_signs(k, rnd)
    k.m = keep


FACES = ['sign_blue', 'sign_teal', 'sign_red', 'sign_yellow', 'sign_green', 'sign_white', 'sign_purple']


def blurry_signs(k, rnd, xs=(.1, 2.6)):
    for x in xs:
        if rnd.random() < .65:
            n, w = rnd.randint(3, 6), rnd.uniform(.7, 1.0)
            z, face = rnd.uniform(3.6, 5.0), rnd.choice(FACES)
            ink = 'sign_navy' if face in ('sign_yellow', 'sign_white') else 'sign_white'
            light_box(k, x, x + .2, .2, .2 + w, z, z + n * .75 + .2, face, 'frame_dark')
            for i in range(n):
                smudge(k, rnd, x, .2 + w / 2, z + .47 + i * .75, w * .3, ink)


def smudge(k, rnd, x, y, z, r, ink):
    """遠到看不清的字：幾道筆畫，不假裝是哪家店。"""
    for xx, s in ((x - .02, -1), (x + .22, 1)):
        for i in range(3):
            zz = z - r * .7 + i * r * .7
            k.box(xx, xx + s * .004, y - r * rnd.uniform(.6, 1), y + r * rnd.uniform(.6, 1), zz - .03, zz + .03, ink)
        yy = y + r * rnd.uniform(-.4, .4)
        k.box(xx, xx + s * .004, yy - .03, yy + .03, z - r, z + r, ink)


def small_truck(k):
    """車頭朝 +Y 的小貨車。"""
    p = 'cloth_blue'
    k.box(-.75, .75, .75, 2.05, .4, 1.15, p)
    k.box(-.72, .72, .8, 1.85, 1.15, 1.75, 'car_glass')
    k.box(-.74, .74, .75, 1.7, 1.75, 1.82, p)
    for x in (-.74, .68):
        for y in (.75, 1.65):
            k.box(x, x + .06, y, y + .06, 1.15, 1.78, p)
    k.box(-.8, .8, -2.1, .65, .62, .72, p)
    for a, b, c, e in ((-.8, -.75, -2.1, .65), (.75, .8, -2.1, .65), (-.8, .8, -2.1, -2.05), (-.8, .8, .6, .65)):
        k.box(a, b, c, e, .72, 1.08, p)
    for sx in (-1, 1):
        for y in (-1.4, 1.35):
            street.wheel(k, sx * .66, y, .29)
        k.box(sx * .4, sx * .68, 2.04, 2.08, .62, .78, 'lamp_glow')
        k.box(sx * .5, sx * .74, -2.13, -2.09, .66, .78, 'tail_red')


def vehicles(k):
    for near, off, rev, c in (
        ((16.5, 8), 4.9, False, 'car_black'), ((26, 8), 4.9, False, 'car_silver'), ((33, 8), 1.9, False, 'car_silver'),
        ((41, 9), 1.9, False, 'car_black'), ((50, 11), 1.9, True, 'car_white'), ((38, 9), 4.9, True, 'car_blue'), ((-24, 14), 4.8, True, 'car_white'),
    ):
        (x, y), deg = on_lane(main, near, off, rev)
        with k.at(x, y, .02, deg):
            car(k, c)
    for near, off, rev in (((-34, 14), 4.8, False), ((-38, 14), 1.9, True)):
        (x, y), deg = on_lane(main, near, off, rev)
        with k.at(x, y, .02, deg):
            small_truck(k)
    for near, off, rev, c in (((-9, 10), 2.4, False, 'car_white'), ((-10.5, 10), 3.0, False, 'cloth_blue'), ((22, 8), 3.0, True, 'scooter_red')):
        (x, y), deg = on_lane(main, near, off, rev)
        with k.at(x, y, .02, deg):
            scooter(k, c)
    p = w2l((13.4, -20.5))
    with k.at(p[0], p[1], .02, 188 - ROT + 180):
        car(k, 'car_black', 'wagon')
