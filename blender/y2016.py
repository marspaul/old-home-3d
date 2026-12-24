"""2016 年版專屬的部分。依據 Google 街景 2016/8 的影像；跟 2009 或現在一樣的東西放在 y09_16、y16_24。"""
import math
import random

import street
from home import EAST, FRONT, WEST, both_sides, light_box, umbrella_disc
from street import ROT, car, main, on_lane, scooter, vertical_sign, w2l
from y2009 import HALL, blurry_signs, bush, front_sign, pot_plant, small_truck, tin_frame, two_row_box, weeds

RIGHT = (1, 0, 0)
PETALS = ['sign_red', 'sign_orange', 'sign_yellow', 'sign_green', 'sign_blue', 'sign_purple', 'sign_plum', 'sign_pink']


def build(k):
    with k.part('y16'):
        home(k)
        with k.at(4.8, 0, 0):
            hair_salon(k)
        with k.at(20.66, 0, 0):
            tea_row(k)
        lot(k)
        side_street(k)
        tin_corner(k)
        fruit_stand(k)
        old_house(k)
        cake_shop(k)
        far_signs(k)
        vehicles(k)


def slab_text(k, x, y, z, text, font, size, ink, thick=.2):
    """南北兩面都看得到的橫招文字。"""
    k.text(text, font, size, (x, y + thick / 2 + .015, z), FRONT, ink)
    k.text(text, font, size, (x, y - thick / 2 - .015, z), RIGHT, ink)


# ---- 老家 ----
def home(k):
    umbrella_disc(k, 'sign_red')
    two_row_box(k, 4.95, 5.6, 'blank_board', ('婦女', '嬰兒'), '用品', .32, 'sign_ghost')
    light_box(k, 4.56, 4.76, .1, 1.3, 3.4, 4.08, 'rust_sheet')
    # 遮雨布下緣的紅色波浪邊
    for i in range(19):
        y = -.45 - i * 3.95 / 19
        k.face([(-.284, y - .104 + .104 * math.cos(math.pi * t / 8), 2.75 - .1 * math.sin(math.pi * t / 8)) for t in range(9)], 'cloth_red', (-1, 0, 0))
    # 騎樓口的鋁框、柱子上的告示和橘色條
    for x in (.42, 4.07):
        k.box(x, x + .05, .02, .08, .12, 2.72, 'frame_beige')
    k.box(.42, 4.12, .02, .07, 2.64, 2.72, 'steel')
    k.box(.1, .28, 0, .012, 1.35, 2.05, 'cloth_white')
    for i in range(4):
        k.box(.14, .24, .012, .015, 1.42 + i * .16, 1.51 + i * .16, 'black')
    for z in (1.05, 1.18):
        k.box(.06, .3, 0, .012, z, z + .09, 'cloth_orange')
    # 玻璃門上兩張橘色春聯
    for x in (1.41, 2.94):
        k.box(x, x + .19, -4.34, -4.31, 1.14, 1.96, 'cloth_orange')
        k.vtext('大吉', 'kai', .14, (x + .095, -4.3, 1.75), FRONT, 'black', 2)
    with k.at(2.9, -2.1, .12, 165):
        scooter(k, 'car_silver')
    # 牆角的黃色護柱、側門旁的鐵皮小門
    k.tube((-.45, .35, 0), (-.45, .35, .7), .14, 'cloth_yellow', 12, True)
    k.tube((-.45, .35, .7), (-.45, .35, 1.25), .06, 'cloth_white', 10, True)
    k.box(-.95, -.05, -5.0, -4.9, 0, 1.75, 'metal_dark')
    k.box(-1.2, -.95, -5.1, -4.85, 0, 1.95, 'concrete_dark')
    plants(k)


def plants(k):
    rnd = random.Random(2016)
    u = rnd.uniform
    leaf = lambda: rnd.choice(['leaf', 'leaf', 'leaf_dark'])
    # 二樓：東側一大叢，往欄杆外長
    for i in range(14):
        bush(k, (u(3.35, 4.4), u(-.5, .35), 3.5 + u(.55, 1.55)), u(.2, .36), 3000 + i, leaf())
    # 三樓：沿欄杆一整排，冷氣前面最密
    for i in range(16):
        bush(k, (u(1.7, 4.2), u(-.45, .28), 6.8 + u(.75, 1.4)), u(.18, .32), 3030 + i, leaf())
    # 四樓：欄杆上矮矮一排，兩側有從天花板垂下來的
    for i in range(12):
        bush(k, (.5 + i * .33, u(-.4, .05), 10.1 + u(.75, 1.2)), u(.14, .24), 3060 + i, leaf())
    for x, n in ((3.85, 7), (.75, 5)):
        for i in range(n):
            bush(k, (x + u(-.3, .3), u(-.8, -.2), 10.1 + u(1.5, 2.7)), u(.18, .3), 3080 + i + int(x) * 10, leaf())
    # 頂樓女兒牆：西北角最高
    for i in range(18):
        x = u(.2, 4.2)
        bush(k, (x, u(-.5, .02), 14.1 + u(.1, .5) + (.5 * rnd.random() if x < 1.3 else 0)), u(.2, .36), 3100 + i, leaf())
    # 沿著側牆頂往後長，也從牆縫冒出來
    for i in range(16):
        bush(k, (u(.1, .7), u(-11.5, -5.5), 14.4 + u(-.1, .45)), u(.22, .42), 3130 + i, leaf(), .8)
    for y, z in ((-8.0, 13.7), (-11.6, 12.0), (-11.9, 9.0), (-4.5, 13.9)):
        for i in range(3):
            bush(k, (-.08 + u(-.15, .05), y + u(-.2, .2), z - i * .25), u(.14, .26), 3160 + i + int(-y * 10), leaf())
    # 門口修成方形的盆樹，旁邊的草開著小花
    k.tube((4.75, .72, .1), (4.75, .72, .55), .24, 'terracotta', 16, True, .33)
    for i in range(16):
        bush(k, (4.75 + u(-.36, .36), .72 + u(-.32, .32), u(.8, 1.75)), u(.2, .3), 3200 + i, 'leaf_dark' if i % 3 else 'leaf')
    for i in range(9):
        bush(k, (5.5 + u(-.35, .5), .68 + u(-.25, .25), u(.15, .6)), u(.18, .3), 3220 + i)
        k.blob((5.5 + u(-.5, .6), .8 + u(-.2, .25), u(.5, .85)), .035, 'sign_pink', 3240 + i, 1, .05)


# ---- 隔壁 ----
def petals(k, rnd, n, place, normal, r0, r1):
    for i in range(n):
        r = rnd.uniform(r0, r1)
        k.disc(place(i, r), r, PETALS[i % len(PETALS)], normal, 22)


def hair_salon(k):
    """魔髮梳子：白底，灑滿彩色圓點。"""
    w = 5.8
    front_sign(k, 2.9, w + .1, .1, 3.3, 4.65, 'sign_white', (), 'frame_brown')
    rnd = random.Random(5)
    petals(k, rnd, 11, lambda i, r: (3.0 + r + (2.75 - 2 * r) * ((i * .37) % 1), .338 + i * .0012, 3.4 + r + (1.15 - 2 * r) * rnd.random()), (0, 1, 0), .2, .42)
    k.box(3.7, 5.1, .352, .356, 3.7, 4.28, 'sign_white')
    k.text('魔髮梳子', 'kai', .34, (4.4, .37, 3.99), FRONT, 'sign_ink')
    x0, x1, y0, y1, z0, z1 = w - .2, w + .02, .25, 1.6, 4.95, 11.6
    light_box(k, x0, x1, y0, y1, z0, z1, 'sign_white', 'frame_dark')
    for z in (5.6, 8.2, 10.9):
        for dz in (0, .45):
            k.tube((w - .09, 0, z + dz), (w - .09, .25, z + dz), .03, 'frame_dark', 6)
    for x, nx in ((x0 - .012, -1), (x1 + .012, 1)):
        rnd = random.Random(9)
        petals(k, rnd, 14, lambda i, r: (x + nx * i * .0012, y0 + .06 + r + (1.23 - 2 * r) * rnd.random(), z0 + .08 + r + (3.4 - 2 * r) * ((i * .41) % 1)), (nx, 0, 0), .2, .42)
    for i, ch in enumerate('魔髮梳子'):
        both_sides(k, x0, x1, (y0 + y1) / 2, 11.0 - i * .72, ch, 'kai', .66, 'sign_ink')
    # 柱上的黃底紅點圓筒、騎樓口的黃色立牌
    k.tube((5.57, .2, 2.15), (5.57, .2, 3.15), .16, 'cloth_yellow', 16, True)
    for z in (2.15, 3.03):
        k.tube((5.57, .2, z), (5.57, .2, z + .12), .17, 'cloth_red', 16, True)
    for i in range(10):
        t = i * 1.1
        k.disc((5.57 + .162 * math.cos(t), .2 + .162 * math.sin(t), 2.36 + i * .065), .035, 'cloth_red', (math.cos(t), math.sin(t), 0), 8)
    for dx in (-.32, .32):
        k.tube((4.0 + dx, .55, .1), (4.0 + dx * .6, .3, 1.35), .02, 'steel', 6)
        k.tube((4.0 + dx, .02, .1), (4.0 + dx * .6, .3, 1.35), .02, 'steel', 6)
    k.face([(3.65, .43, .85), (4.35, .43, .85), (4.35, .33, 1.35), (3.65, .33, 1.35)], 'cloth_yellow', (0, 1, .2))
    # 停在騎樓裡的深藍色轎車，車頭朝老家
    with k.at(2.75, -1.45, .1, 90):
        car(k, 'car_blue')


def tea_row(k):
    """鹿谷、三陽、永新都還在，多了便當店和售屋布條。"""
    light_box(k, -1.0, -.78, .25, 2.35, 4.35, 5.85, 'sign_red', 'frame_dark')
    for x, nx in ((-1.02, -1), (-.76, 1)):
        k.disc((x, 1.3, 5.4), .27, 'sign_yellow', (nx, 0, 0), 20)
        k.disc((x + nx * .004, 1.3, 5.36), .18, 'sign_white', (nx, 0, 0), 18)
        u, s = (WEST, 1) if nx < 0 else (EAST, -1)
        k.text('徐師傅', 'hei', .4, (x + nx * .012, 1.3 + s * .42, 4.78), u, 'sign_white')
        k.text('便當', 'hei', .4, (x + nx * .012, 1.3 - s * .6, 4.78), u, 'sign_yellow')
    light_box(k, -.95, -.78, .5, 2.2, 3.5, 4.2, 'sign_red', 'frame_dark')
    both_sides(k, -.95, -.78, 1.35, 3.85, '徐師傅便當', 'hei', .28, 'sign_yellow')
    for x, z0, z1, c in ((-1.9, 5.6, 8.4, 'cloth_white'), (-1.4, 5.0, 7.3, 'cloth_pink')):
        k.box(x, x + .03, .15, .75, z0, z1, c)
    both_sides(k, -1.9, -1.87, .45, 8.05, '售', 'hei', .5, 'cloth_red')
    for i in range(5):
        k.box(-1.905, -1.865, .28, .62, 5.8 + i * .36, 6.02 + i * .36, 'cloth_green')
    light_box(k, 4.6, 4.82, .2, 1.7, 3.4, 4.15, 'sign_white', 'frame_dark')
    both_sides(k, 4.6, 4.82, .95, 3.78, '窗簾', 'hei', .5, 'sign_plum')
    for i, c in enumerate(('car_black', 'car_silver', 'scooter_red', 'car_black')):
        with k.at(1.0 + i * .7, .55, .1, 15):
            scooter(k, c)
    for x, r in ((.35, .5), (4.7, .45)):
        pot_plant(k, x, .5, .1, r, 'leaf', 330 + int(x))


# ---- 右邊空地 ----
def lot(k):
    weeds(k, 80, 2600, .6)
    rnd = random.Random(16)
    u = rnd.uniform
    # 爬藤和雜草長成一條一條，中間留兩個停車位
    for i in range(150):
        if i % 3 == 0:
            p = (u(-4.6, -.6), u(-2.6, -.2))
        elif i % 3 == 1:
            p = (u(-5.9, -4.7), u(-9.5, -1.6))
        else:
            q = w2l((u(11.6, 13.4), u(-14, -6.5)))
            p = (q[0], q[1])
        bush(k, (*p, .08), u(.25, .5), 2700 + i, 'leaf' if i % 4 else 'leaf_dark', .55)
    for i in range(85):
        x = u(-8.8, -1.0)
        top = 1.7 + .9 * math.sin(x * 1.3)
        bush(k, (x, -17.6 + u(-.9, .9), u(.2, top)), u(.28, .5), 2880 + i, 'leaf' if i % 3 else 'leaf_dark', .9)
    k.flat_poly([(-.1, -.1), (-4.8, -.1), (-6.0, -2.6), (-6.0, -10), (-4.7, -10), (-4.4, -2.8), (-.1, -2.8)], .135, 'grass')
    with k.at(-2.9, -5.8, .05, 6):
        car(k, 'car_black')
    with k.at(-7.7, -8.6, .05, 14):
        car(k, 'car_olive')


def side_street(k):
    """慈生街：加水站隔壁還是鐵捲門，對面有一支二手電腦的招牌。"""
    a, b = w2l((19.6, -48)), w2l((15.4, -22.4))
    ln = math.hypot(b[0] - a[0], b[1] - a[1])
    with k.at(a[0], a[1], 0, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))):
        y1, y2 = ln - 11.4, ln - 5.7
        k.face([(y1, .1, 2.8), (y2, .1, 2.8), (y2, 1.5, 2.35), (y1, 1.5, 2.35)], 'awning_green', (0, .4, 1))
        for i in range(2):
            k.box(y1 + .1 + i * 2.8, y1 + 2.7 + i * 2.8, .02, .06, .05, 2.7, 'shutter_dark')
    p = w2l((5.4, -30))
    with k.at(p[0], p[1], 0, -ROT):
        for x in (0, .45):
            k.tube((x, 0, 0), (x, 0, 8.8), .045, 'rust', 6)
        for i in range(11):
            k.tube((.45 * (i % 2), 0, .4 + i * .75), (.45 * (1 - i % 2), 0, 1.15 + i * .75), .02, 'rust', 5)
        for z0, z1, c in ((7.15, 8.65, 'sign_brick'), (5.55, 7.05, 'sign_green')):
            k.box(.5, 3.3, -.1, .1, z0, z1, c)
            for z in (z0, z1):
                k.box(.46, 3.34, -.12, .12, z - .04, z + .04, 'rust')
        slab_text(k, 1.9, 0, 8.15, '二 手', 'hei', .72, 'sign_white')
        slab_text(k, 1.9, 0, 7.5, '電腦·液晶螢幕', 'hei', .3, 'sign_white')
        slab_text(k, 1.9, 0, 6.68, '快速修理', 'hei', .44, 'sign_white')
        slab_text(k, 1.9, 0, 5.98, '液晶電視', 'hei', .58, 'sign_cream')
    for (x, y), c, kind in (((12.7, -17.2), 'car_silver', 'wagon'), ((14.1, -25.5), 'car_black', 'sedan'), ((15.3, -32), 'car_silver', 'sedan')):
        p = w2l((x, y))
        with k.at(p[0], p[1], .02, 188 - ROT):
            car(k, c, kind)


# ---- 電器行那個角 ----
def tin_corner(k):
    x0, x1, _ = HALL
    with tin_frame(k):
        # 鐵皮棚口的盆栽、水桶和雜物；局部 +X 往西，門面朝 -Y
        for i, x in enumerate((7.0, 7.5, 8.0)):
            pot_plant(k, x, -.75, 0, .5, 'leaf' if i % 2 else 'leaf_dark', 340 + i)
        k.tube((5.9, -.4, 0), (5.9, -.4, .32), .15, 'cloth_pink', 14, True, .19)
        k.tube((4.0, -.45, 0), (4.0, -.45, .3), .16, 'cloth_blue', 14, True, .2)
        k.box(4.2, 5.4, 1.2, 1.9, 0, .8, 'wood')
        rnd = random.Random(20)
        for i in range(8):
            x = 4.25 + (i % 4) * .29
            k.box(x, x + .24, 1.3 + (i // 4) * .28, 1.52 + (i // 4) * .28, .8, .8 + rnd.uniform(.15, .4), rnd.choice(['steel', 'plaster_tan', 'cloth_blue', 'rust']))
        k.box(.2, 1.4, .36, .39, 1.55, 2.1, 'cloth_white')
        with k.at(x1, 0, 0, 180):
            appliance_front(k, x1 - x0)
            carver_and_paint(k)


def appliance_front(k, w):
    """電器行：鐵門拉下，招牌褪到快看不見。+Y 朝馬路，x=0 在西端。"""
    for a, b in ((.3, 4.0), (4.5, w - .3)):
        k.box(a, b, .02, .07, .05, 2.8, 'shutter_dark')
    k.box(4.0, 4.5, 0, .1, 0, 2.9, 'concrete_old')
    k.face([(5.2, .05, 3.1), (w - .1, .05, 3.1), (w - .1, 1.1, 2.8), (5.2, 1.1, 2.8)], 'cloth_green', (0, .4, 1))
    sx = w - 1.5
    vertical_sign(k, sx, 4.45, 8.9, 1.5, 'blank_board', '專業電器修理', .72, 'sign_ghost')
    light_box(k, sx, sx + .22, .1, 2.5, 9.0, 9.9, 'blank_board', 'frame_white')
    k.box(sx - .01, sx + .23, .14, 2.46, 9.05, 9.3, 'paint_blue')
    light_box(k, sx, sx + .22, .2, 2.6, 3.15, 4.35, 'sign_cream', 'frame_white')
    k.box(sx - .012, sx + .232, .24, 2.56, 3.55, 4.31, 'sign_blue')
    for x, u, s in ((sx - .03, WEST, 1), (sx + .25, EAST, -1)):
        k.text('精', 'hei', .28, (x, 1.4 + s * .98, 4.1), u, 'sign_white')
        k.text('修', 'hei', .28, (x, 1.4 + s * .98, 3.77), u, 'sign_white')
        k.text('液晶電視', 'hei', .47, (x, 1.4 - s * .16, 3.93), u, 'sign_white')
    # 路邊兩片直立看板
    k.box(w + .1, w + .75, .5, .58, .2, 3.0, 'sign_brick')
    k.vtext('各廠牌大小家電', 'hei', .32, (w + .42, .595, 2.76), FRONT, 'cloth_white', 1.18)
    for i, (t, c) in enumerate((('回收', 'cloth_yellow'), ('電腦', 'cloth_blue'), ('電視', 'cloth_red'), ('冷氣', 'cloth_green'), ('洗衣機', 'sign_plum'), ('電冰箱', 'cloth_blue'))):
        z = 2.55 - i * .465
        k.box(w - .75, w + .05, .5, .58, z, z + .45, c)
        k.text(t, 'hei', .3 if len(t) == 2 else .23, (w - .35, .595, z + .225), FRONT, 'cloth_red' if i == 0 else 'cloth_white')


def carver_and_paint(k):
    """往西是木匾雕刻社和油漆行，三支高招牌擠在一起。"""
    k.box(-.35, .15, .4, .48, .2, 2.7, 'cloth_yellow')
    k.vtext('精緻', 'hei', .34, (-.1, .495, 2.4), FRONT, 'cloth_red')
    k.box(-.8, -.38, .4, .48, .2, 2.7, 'cloth_blue')
    k.vtext('冷凍空調', 'hei', .28, (-.59, .495, 2.42), FRONT, 'cloth_white', 1.4)
    for y in (.3, 1.7):
        k.tube((-1.5, y, 0), (-1.5, y, 6.6), .045, 'rust', 6)
    for z0, z1, t in ((5.25, 6.5, '木'), (3.9, 5.15, '匾')):
        light_box(k, -1.6, -1.38, .3, 1.65, z0, z1, 'sign_blue', 'frame_white')
        both_sides(k, -1.6, -1.38, .975, (z0 + z1) / 2, t, 'kai', 1.02, 'sign_white')
    light_box(k, -1.6, -1.38, .2, 2.0, 3.15, 3.8, 'sign_blue', 'frame_dark')
    both_sides(k, -1.6, -1.38, 1.1, 3.48, '楷松雕刻社', 'kai', .32, 'sign_white')
    # 油漆行：鐵架上疊了好幾家油漆的牌子
    for y in (-.1, .35):
        k.tube((-4.4, y, 0), (-4.4, y, 11.6), .05, 'rust', 6)
    for i in range(15):
        k.tube((-4.4, -.1 + .45 * (i % 2), .3 + i * .75), (-4.4, .35 - .45 * (i % 2), 1.05 + i * .75), .022, 'rust', 5)
    x0, x1 = -4.5, -4.28
    light_box(k, x0, x1, .5, 1.8, 6.4, 11.3, 'sign_white', 'frame_white')
    k.box(x0 - .012, x1 + .012, .54, 1.76, 6.44, 7.9, 'sign_navy')
    for i, ch in enumerate('虹牌油漆'):
        both_sides(k, x0, x1, 1.15, 10.65 - i * .78, ch, 'hei', .72, 'sign_red')
    both_sides(k, x0 - .012, x1 + .012, 1.15, 7.55, 'DIY產品', 'hei', .25, 'sign_white')
    both_sides(k, x0 - .012, x1 + .012, 1.15, 7.15, '防水塗料', 'hei', .25, 'sign_white')
    both_sides(k, x0 - .012, x1 + .012, 1.15, 6.75, '品牌油漆行', 'hei', .22, 'sign_yellow')
    light_box(k, x0, x1, .4, 2.7, 4.75, 6.3, 'sign_red', 'frame_dark')
    both_sides(k, x0, x1, 1.55, 5.7, '立邦', 'hei', .72, 'sign_white')
    k.box(x0 - .012, x1 + .012, .44, 2.66, 4.79, 5.2, 'sign_navy')
    both_sides(k, x0 - .012, x1 + .012, 1.55, 5.0, '調色中心', 'hei', .28, 'sign_white')
    light_box(k, x0, x1, .4, 2.4, 3.5, 4.65, 'sign_yellow', 'frame_dark')
    both_sides(k, x0, x1, 1.4, 4.28, 'U.耐漏', 'kai', .46, 'sign_maroon')
    k.box(x0 - .012, x1 + .012, .44, 2.36, 3.54, 3.9, 'sign_maroon')
    both_sides(k, x0 - .012, x1 + .012, 1.4, 3.72, '防水防熱專賣', 'hei', .26, 'sign_white')
    vertical_sign(k, -6.6, 5.3, 9.0, 1.2, 'sign_white', '九鼎油漆', .78, 'sign_ink')
    light_box(k, -6.6, -6.38, .25, 1.45, 4.5, 5.25, 'sign_red', 'frame_dark')
    both_sides(k, -6.6, -6.38, .85, 4.88, '品牌油漆行', 'hei', .2, 'sign_white')
    for y in (.3, 1.4):
        k.tube((-6.49, y, 0), (-6.49, y, 4.5), .045, 'rust', 6)
    for x in (-7.0, -4.9):
        k.box(x, x + .4, .3, .7, 0, 3.0, 'cloth_red')
    k.box(-7.1, -4.4, .1, .9, 3.0, 3.45, 'cloth_red')


# ---- 對面兩個角 ----
def crates(k, x, y, seed, cols, rows, colors, top):
    rnd = random.Random(seed)
    for i in range(cols):
        for j in range(rows):
            c = rnd.choice(colors)
            for z in range(rnd.randint(2, top)):
                a, b = x - j * .64, y - i * .82
                k.box(a - .57, a, b - .74, b, z * .32, z * .32 + .26, c if rnd.random() < .8 else rnd.choice(colors))
                k.box(a - .55, a - .02, b - .72, b - .02, z * .32 + .26, z * .32 + .3, 'interior')


def fruit_stand(k):
    a, b = w2l((-9.5, 9.9)), w2l((-2.0, 12.0))
    deg = math.degrees(math.atan2(a[1] - b[1], a[0] - b[0]))
    ln = math.hypot(b[0] - a[0], b[1] - a[1])
    rnd = random.Random(61)
    with k.at(b[0], b[1], 0, deg):
        k.box(.05, ln - .1, .02, .07, .1, 2.8, 'interior')
        k.tube((.6, .75, 0), (.6, .75, 3.1), .24, 'tile_white', 18, True)
        # 門口一籃一籃的水果，籃子疊在塑膠箱上
        for i in range(8):
            x, y = 1.7 + (i % 5) * .85, .8 + (i // 5) * .75
            k.box(x, x + .7, y, y + .5, 0, .34, rnd.choice(['cloth_red', 'cloth_yellow', 'cloth_red', 'cloth_green']))
            k.tube((x + .35, y + .25, .34), (x + .35, y + .25, .52), .24, 'plaster_tan', 14, True, .31)
            c = rnd.choice(['gold', 'cloth_orange', 'cloth_yellow', 'cloth_red', 'leaf'])
            for j in range(9):
                t = j * 2.4
                r = .05 + .06 * math.sqrt(j)
                k.blob((x + .35 + r * math.cos(t), y + .25 + r * math.sin(t), .62 - r * .25), .085, c, 3300 + i * 10 + j, 1, .05)
        crates(k, -1.0, -2.6, 70, 4, 2, ['cloth_green', 'cloth_red', 'cloth_green', 'cloth_red'], 7)
        crates(k, -1.7, -.6, 71, 2, 2, ['cloth_yellow', 'cloth_red', 'cloth_green'], 3)
        # 路燈桿上的兩條廣告布
        k.tube((4.9, 1.9, 0), (4.9, 1.9, 5.8), .07, 'steel', 10)
        k.box(4.05, 4.8, 1.88, 1.9, 2.1, 4.1, 'cloth_red')
        k.vtext('名牌運動鞋', 'hei', .26, (4.43, 1.915, 3.88), FRONT, 'cloth_white', 1.15)
        k.text('390', 'hei', .38, (4.43, 1.915, 2.33), FRONT, 'cloth_white')
        k.box(5.0, 5.7, 1.88, 1.9, 2.1, 4.1, 'cloth_yellow')
        for x in (5.17, 5.35, 5.53):
            k.box(x - .035, x + .035, 1.9, 1.905, 2.3, 3.9, 'cloth_red')


def van(k, paint):
    """方頭廂型車，車頭朝 +Y。"""
    k.box(-.88, .88, -2.35, 2.2, .35, 1.05, paint)
    k.box(-.84, .84, -2.3, 1.35, 1.05, 1.82, 'car_glass')
    k.face([(-.84, 1.35, 1.82), (.84, 1.35, 1.82), (.86, 2.1, 1.05), (-.86, 2.1, 1.05)], 'car_glass', (0, 1, .6))
    for s in (-1, 1):
        k.face([(s * .85, 1.35, 1.05), (s * .85, 2.1, 1.05), (s * .84, 1.35, 1.82)], 'car_glass', (s, 0, 0))
    k.box(-.86, .86, -2.33, 1.4, 1.8, 1.92, paint)
    for y in (-2.33, -1.0, .2, 1.28):
        for s in (-1, 1):
            k.box(s * .8, s * .87, y, y + .11, 1.05, 1.82, paint)
    for s in (-1, 1):
        for y in (-1.45, 1.45):
            street.wheel(k, s * .8, y, .33)
        k.box(s * .55, s * .82, 2.2, 2.23, .62, .85, 'lamp_glow')
        k.box(s * .62, s * .86, -2.39, -2.35, .7, 1.0, 'tail_red')
    for y in (-2.45, 2.2):
        k.box(-.86, .86, y, y + .1, .32, .5, 'steel')


def old_house(k):
    """喜餅牆前面的老磚房：命名中心收了，剩下生鏽的鐵架。"""
    p = w2l((14.2, 13.6))
    with k.at(p[0], p[1], 0, 4):
        for x in (5.0, 7.4, 9.8, 12.6):
            k.tube((x, -.9, 0), (x, -.9, 4.5), .035, 'rust', 6)
        for z in (2.95, 4.45):
            k.tube((5.0, -.9, z), (12.6, -.9, z), .03, 'rust', 6)
        k.tube((4.6, -.7, 2.7), (3.2, .8, 8.6), .06, 'rust', 6)
        k.tube((12.2, -.7, 3.2), (9.0, .6, 7.8), .05, 'rust', 6)
        k.box(4.7, 6.0, -.72, -.64, 2.85, 4.0, 'metal_cream')
        k.face([(9.3, -.6, 2.75), (13.6, -.6, 2.75), (13.6, -2.4, 2.35), (9.3, -2.4, 2.35)], 'metal_cream', (0, -.2, 1))
        for x in (9.5, 13.4):
            k.tube((x, -2.3, 0), (x, -2.3, 2.37), .05, 'concrete_light', 8)
        k.box(5.4, 12.4, -.06, -.02, .05, 2.7, 'interior')
        # 橘色大聲公、舊機車和木板
        k.tube((7.7, -1.9, .75), (7.15, -2.1, .55), .06, 'cone', 14, False, .32)
        k.box(7.6, 8.3, -1.95, -1.4, 0, .7, 'rust')
        with k.at(10.6, -1.5, 0, 200):
            scooter(k, 'car_black')
        for i in range(3):
            k.box(12.5 + i * .16, 12.6 + i * .16, -.55, -.35, 0, 1.7 - i * .2, 'wood')
        with k.at(3.1, -2.2, .02, -84):
            van(k, 'van_green')
        for i in range(6):
            bush(k, (-.8 + random.Random(i).uniform(-.5, .8), .2, .15), .32, 3400 + i, 'leaf', .6)
    # 路口燈桿旁的直立廣告
    p = w2l((8.6, 16.4))
    with k.at(p[0], p[1], 0, -42):
        k.box(-.55, .55, -.05, .05, .25, 3.6, 'cloth_orange')
        k.box(-.55, .55, -.055, .055, .25, .75, 'cloth_red')
        k.vtext('豐川傳家', 'kai', .62, (-.08, -.07, 3.15), RIGHT, 'black', 1.08)
        for s in (-.5, .5):
            k.tube((s, .07, 0), (s, .07, 3.6), .025, 'steel', 6)


def cake_shop(k):
    """加樂麗：牆上紅字生鏽斑駁，店面改成褐色雨棚。"""
    a, b = w2l((32.3, 19.4)), w2l((28.5, 29.8))
    ln, h, d = math.hypot(b[0] - a[0], b[1] - a[1]), 18.4, 6.2
    with k.at(a[0], a[1], 0, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))):
        k.vtext('加樂麗西點', 'kai', 1.75, (ln * .16, .03, h - 1.5), FRONT, 'paint_rust', 1.1)
        k.text('麵包', 'kai', 1.75, (ln * .165, .03, h - 11.7), FRONT, 'paint_red')
        rnd = random.Random(18)
        for i in range(46):
            x, z = ln * rnd.uniform(.05, .29), h - rnd.uniform(.4, 11.5)
            w = rnd.uniform(.012, .04)
            k.box(x, x + w, 0, .012, z - rnd.uniform(.4, 1.7), z, 'paint_rust')
        with k.at(0, -d, 0, 90):
            # x=d 是靠廣告牆的那一端，+Y 朝馬路
            k.box(.15, d - .15, .01, .05, .05, 2.75, 'interior')
            for x in (.1, 2.1, 4.1, d - .3):
                k.box(x, x + .2, .02, .12, 0, 2.9, 'tile_white')
            arc = [(.05 + 1.6 * math.sin(math.pi / 2 * t / 6), 2.35 + .95 * math.cos(math.pi / 2 * t / 6)) for t in range(7)]
            for (y0, z0), (y1, z1) in zip(arc, arc[1:]):
                k.face([(.1, y0, z0), (d - .1, y0, z0), (d - .1, y1, z1), (.1, y1, z1)], 'awning_maroon', (0, .5, 1))
            k.box(.1, d - .1, 1.63, 1.66, 2.1, 2.36, 'awning_cream')
            x0, x1 = d - .35, d - .13
            light_box(k, x0, x1, .3, 3.5, 7.2, 8.75, 'sign_purple', 'frame_white')
            for x, u, s in ((x0 - .03, WEST, 1), (x1 + .03, EAST, -1)):
                k.text('加樂麗', 'kai', .62, (x, 1.9 + s * .45, 7.98), u, 'sign_white')
                for t, z in (('蛋糕', 8.25), ('麵包', 7.72)):
                    k.text(t, 'hei', .38, (x, 1.9 - s * 1.08, z), u, 'sign_white')
            for z in (7.4, 8.55):
                k.tube((x0 + .1, 0, z), (x0 + .1, .3, z), .04, 'steel', 6)
            transformer(k, d + .7, 2.3)
            for x in (d - .3, d + 1.7):
                pot_plant(k, x, 2.1, 0, .62, 'leaf_dark', 350 + int(x))


def transformer(k, x, y):
    """人行道上的綠色變電箱平台。"""
    k.tube((x, y, 0), (x, y, 5.2), .24, 'cloth_green', 14)
    for i in range(8):
        k.tube((x, y, .1 + i * .26), (x, y, .36 + i * .26), .25, 'mark_yellow' if i % 2 else 'black', 14)
    k.tube((x, y, 4.7), (x, y, 5.4), .24, 'cloth_green', 4, False, 1.0)
    k.box(x - 1.3, x + 1.3, y - .75, y + .75, 5.4, 5.55, 'cloth_green')
    k.box(x - .7, x + .7, y - .5, y + .5, 5.55, 6.85, 'cloth_green')
    for z in (6.0, 6.4):
        for s in (-1, 1):
            k.tube((x - 1.28, y + s * .73, z), (x + 1.28, y + s * .73, z), .02, 'cloth_green', 5)
            k.tube((x + s * 1.28, y - .73, z), (x + s * 1.28, y + .73, z), .02, 'cloth_green', 5)
    for dx in (-1.28, -.43, .43, 1.28):
        for s in (-1, 1):
            k.tube((x + dx, y + s * .73, 5.5), (x + dx, y + s * .73, 6.4), .02, 'cloth_green', 5)


def far_signs(k):
    south, north = street.ROWS[:7], street.ROWS[7:]
    keep = k.m
    k.m = north[0]
    front_sign(k, .6, 4.7, .08, 3.3, 4.2, 'sign_teal', (('王厚坤診所', 'kai', .58, .5, 'sign_white'),), 'frame_dark')
    k.m = north[1]
    vertical_sign(k, .1, 5.2, 9.3, 1.2, 'sign_white', '樂山洗衣', .95, 'sign_navy')
    light_box(k, .1, .32, .25, 2.1, 3.7, 5.1, 'sign_cream', 'frame_dark')
    both_sides(k, .1, .32, 1.18, 4.72, '24H', 'hei', .4, 'sign_red')
    both_sides(k, .1, .32, 1.18, 4.12, '自助洗衣', 'hei', .4, 'sign_navy')
    k.m = north[2]
    vertical_sign(k, .1, 4.4, 10.0, 1.0, 'sign_navy', '皇嘉水電材料行', .74, 'sign_white')
    vertical_sign(k, 2.7, 4.6, 10.4, 1.1, 'sign_white', '協全冷氣工程', .85, 'sign_navy')
    rnd = random.Random(116)
    for m in south[1:] + north[3:]:
        k.m = m
        blurry_signs(k, rnd)
    k.m = keep


def vehicles(k):
    for near, off, rev, c, kind in (
        ((15.2, 8), 4.8, False, 'car_silver', 'wagon'), ((21, 8), 5.0, False, 'car_white', 'sedan'), ((30, 8), 5.0, False, 'car_black', 'sedan'),
        ((27, 8), 1.9, True, 'car_white', 'sedan'), ((37, 9), 1.9, False, 'van_green', 'wagon'), ((47, 10), 4.8, True, 'car_blue', 'wagon'),
        ((-26, 14), 4.9, True, 'car_black', 'wagon'), ((-37, 14), 4.8, False, 'car_white', 'sedan'),
    ):
        (x, y), deg = on_lane(main, near, off, rev)
        with k.at(x, y, .02, deg):
            car(k, c, kind)
    for near in ((-26.5, 14), (-33, 14)):
        (x, y), deg = on_lane(main, near, 4.8, False)
        with k.at(x, y, .02, deg):
            small_truck(k)
    p = w2l((3.6, 24))
    with k.at(p[0], p[1], .02, 172 - ROT):
        van(k, 'car_white')
    for near, off, rev, c in (((-6, 10), 3.0, False, 'car_white'), ((8, 8), 2.6, False, 'scooter_red'), ((11, 8), 2.9, False, 'car_silver'), ((24, 8), 2.8, True, 'cloth_blue'), ((33, 8), 5.2, True, 'cone')):
        (x, y), deg = on_lane(main, near, off, rev)
        with k.at(x, y, .02, deg):
            scooter(k, c)
