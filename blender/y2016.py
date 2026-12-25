"""2016 年版專屬的部分。依據 Google 街景 2016/8 的影像；跟 2009 或現在一樣的東西放在 y09_16、y16_24。"""
import math
import random

import rooftop
import street
from home import BASE, DROP, EAST, FRONT, LIFT, SHOP_Y, SIGN_X, SQUEEZE, WEST, both_sides, floor_z, light_box, scaled, small_sign, two_rows, umbrella_disc
from nextdoor import TEA, YELLOW
from street import car, main, on_lane, scooter, vertical_sign
from cars import truck as small_truck
from y2009 import blurry_signs, bush, pot_plant


def build(k):
    with k.part('y16'):
        with k.at(0, 0, LIFT):
            home(k)
            grey_mpv(k)
            with k.at(YELLOW, 0, 0):
                lunchbox(k)
            with k.at(TEA, 0, 0):
                tea_row(k)
        far_signs(k)
        vehicles(k)


# ---- 老家 ----
def home(k):
    x0, x1 = SIGN_X
    umbrella_disc(k, 'sign_red')
    small_sign(k, 'blank', 'blank_board')
    two_rows(k, x0, x1, .12, 1.33, 4.9, 5.56, ('婦女', '嬰兒'), '用品', .3, 'sign_ghost')
    small_sign(k, 'orange', 'rust_sheet')
    # 右柱上的告示和橘色條
    k.box(.02, .15, 0, .012, 1.2, 1.9, 'cloth_white')
    for i in range(4):
        k.box(.05, .12, .012, .015, 1.27 + i * .16, 1.36 + i * .16, 'black')
    for z in (.82, .97):
        k.box(.0, .16, 0, .012, z, z + .1, 'cloth_orange')
    # 玻璃門上兩張橘色春聯
    y = SHOP_Y
    for a, b in ((2.22, 2.47), (.67, .92)):
        k.box(a, b, y - .02, y - .012, 1.1, 1.63, 'cloth_orange')
        k.vtext('大吉', 'kai', .13, ((a + b) / 2, y - .006, 1.5), FRONT, 'black', 2)
    with k.at(3.02, -1.5, floor_z(-1.5), 183):
        scooter(k, 'car_silver')
    # 牆角的灰板
    k.box(-.35, .15, .55, .8, BASE, floor_z(.4) + .03, 'concrete_dark')
    with k.at(0, 0, DROP):
        plants(k)
        with scaled(k, y=SQUEEZE):
            rooftop.plants_2016(k)


def plants(k):
    rnd = random.Random(2016)
    u = rnd.uniform
    leaf = lambda: rnd.choice(['leaf', 'leaf', 'leaf_dark'])
    # 二樓：東側一大叢，往欄杆外長
    for i in range(16):
        bush(k, (u(3.35, 4.65), u(-.5, .35), 3.5 + u(.45, 1.6)), u(.2, .36), 3000 + i, leaf())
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
    # 沿著側牆頂往後長
    for i in range(16):
        bush(k, (u(.1, .7), u(-9.9, -4.7), 14.4 + u(-.1, .45)), u(.22, .42), 3130 + i, leaf(), .8)
    # 門口修成方形的盆樹，旁邊的草開著小花
    x, y, z = 4.6, .72, BASE - DROP + .04
    k.tube((x, y, z), (x, y, z + .48), .22, 'terracotta', 16, True, .31)
    for i in range(18):
        bush(k, (x + u(-.36, .36), y + u(-.32, .32), z + u(.7, 1.6)), u(.2, .3), 3200 + i, 'leaf_dark' if i % 3 else 'leaf')
    for i in range(16):
        bush(k, (5.45 + u(-.35, .75), .7 + u(-.3, .3), z + u(.05, .7)), u(.18, .32), 3220 + i)
        k.blob((5.4 + u(-.5, .7), .85 + u(-.2, .25), z + u(.4, .85)), .035, 'cloth_pink', 3240 + i, 1, .05)


# ---- 隔壁 ----
def grey_mpv(k):
    """便當店門口的灰色廂型車，車頭朝馬路。"""
    with k.at(YELLOW + 1.95, -.2, -.33, -6):
        car(k, 'car_grey', 'mpv')
        k.box(-.5, .5, 2.26, 2.3, .66, .71, 'steel')


def tea_row(k):
    """鹿谷、三陽、永新都還在，多了便當店和售屋布條。"""
    for x, z0, z1, c in ((-1.55, 5.6, 8.4, 'cloth_white'), (-1.1, 5.0, 7.3, 'cloth_pink')):
        k.box(x, x + .03, .15, .75, z0, z1, c)
    both_sides(k, -1.55, -1.52, .45, 8.05, '售', 'hei', .5, 'cloth_red')
    for i in range(5):
        k.box(-1.555, -1.515, .28, .62, 5.8 + i * .36, 6.02 + i * .36, 'cloth_green')
    light_box(k, 4.6, 4.82, .2, 1.7, 3.4, 4.15, 'sign_white', 'frame_dark')
    both_sides(k, 4.6, 4.82, .95, 3.78, '窗簾', 'hei', .5, 'sign_plum')
    for i, c in enumerate(('car_black', 'scooter_red', 'car_black')):
        with k.at(3.15 + i * .6, .25, -.38, 15):
            scooter(k, c)
    for x, r in ((2.5, .4), (4.85, .42)):
        pot_plant(k, x, .2, -.38, r, 'leaf', 330 + int(x))
    # 銀色轎車車頭朝店裡，車尾朝馬路
    with k.at(1.36, -.3, -.36, 174):
        car(k, 'car_silver')


def chef_badge(k, c, n, r):
    """便當店的廚師圓標：白圈、綠底、戴高帽的臉。"""
    x, y, z = c
    u = (-n[1], n[0])
    def dot(du, dz, rr, mat, lift):
        k.disc((x + u[0] * du * r + n[0] * lift, y + u[1] * du * r + n[1] * lift, z + dz * r), rr * r, mat, n, 24)
    dot(0, 0, 1, 'sign_white', 0)
    dot(0, 0, .9, 'sign_red', .003)
    dot(0, 0, .82, 'sign_green', .006)
    dot(0, -.2, .5, 'sign_cream', .009)
    for du, dz in ((-.36, .42), (.36, .42), (-.12, .54), (.14, .54)):
        dot(du, dz, .24, 'cloth_white', .012)
    for du in (-.3, -.1, .1, .3):
        dot(du, .24, .13, 'cloth_white', .013)
    for du in (-.18, .18):
        dot(du, -.12, .07, 'black', .015)
        dot(du * 1.75, -.3, .1, 'cloth_red', .015)
    for du, dz in ((-.12, -.42), (-.04, -.46), (.04, -.46), (.12, -.42)):
        dot(du, dz, .045, 'black', .015)


def lunchbox(k):
    """徐師傅便當：正面大橫招牌，右側一支伸出來的方招牌。電話號碼不放。"""
    x0, x1, z0, z1 = .3, 4.1, 3.4, 4.7
    k.box(x0, x1, .1, .36, z0, z1, 'frame_dark')
    k.box(x0 + .05, x1 - .05, .36, .375, z0 + .05, z1 - .05, 'sign_red')
    chef_badge(k, (3.55, .38, 4.05), (0, 1, 0), .48)
    k.text('徐師傅', 'hei', .62, (2.15, .39, 4.05), FRONT, 'sign_white')
    k.text('便當', 'hei', .47, (.85, .39, 4.02), FRONT, 'sign_yellow')
    a, b, y0, y1, z0, z1 = .2, .42, .45, 2.4, 3.92, 5.42
    light_box(k, a, b, y0, y1, z0, z1, 'sign_red', 'frame_dark')
    for z in (4.3, 5.1):
        k.tube((.31, 0, z), (.31, y0, z), .03, 'frame_dark', 6)
    for x, nx in ((a - .02, -1), (b + .02, 1)):
        chef_badge(k, (x, 1.42, 5.02), (nx, 0, 0), .32)
        u, s = (WEST, 1) if nx < 0 else (EAST, -1)
        k.text('徐師傅', 'hei', .36, (x + nx * .012, 1.42 + s * .37, 4.32), u, 'sign_white')
        k.text('便當', 'hei', .34, (x + nx * .012, 1.42 - s * .55, 4.32), u, 'sign_yellow')


# ---- 電器行那個角 ----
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


def van(k, paint, tall=False):
    """福斯那種方頭廂型車，車頭朝 +Y。"""
    from cars import loft, wheel
    top = 2.35 if tall else 1.94
    prof = [(-2.36, .5, .8, 1.02), (-2.33, .38, .88, 1.05), (-1.2, .34, .91, 1.06), (.6, .34, .91, 1.06), (1.35, .34, .9, 1.05), (1.9, .34, .88, 1.0), (2.2, .36, .82, .9), (2.36, .42, .72, .72)]
    ring = ((0, 1), (.7, .995), (.93, .96), (1, .84), (1, .4), (.97, .12), (.86, 0), (0, 0))
    n = len(prof)
    lamp = lambda i, j: 'tail_red' if i == 0 and j in (2, 3) else 'lamp_clear' if i >= n - 3 and j == 3 else 'trim_slate' if j >= 4 else paint
    loft(k, [[(w * a, y, lo + (hi - lo) * b) for a, b in ring] for y, lo, w, hi in prof], lamp)
    k.face([(s * .8, -2.36, z) for s, z in ((-1, .5), (1, .5), (1, 1.02), (-1, 1.02))], paint, (0, -1, 0))
    k.face([(s * .72, 2.36, z) for s, z in ((-1, .42), (1, .42), (1, .72), (-1, .72))], 'trim_slate', (0, 1, 0))
    k.box(-.5, .5, 2.2, 2.33, .72, .84, 'black')
    cab = [(-2.33, 1.05, 1.1), (-2.24, 1.06, top - .12), (-2.05, 1.06, top - .02), (-.9, 1.06, top), (.55, 1.06, top - .01), (.95, 1.05, top - .08), (1.72, 1.02, 1.05)]
    rows = [[(.89, y, zb), (.88, y, zb + (zt - zb) * .1), (.835, y, zb + (zt - zb) * .8), (.79, y, zb + (zt - zb) * .93), (.68, y, zt), (0, y, zt + .02)] for y, zb, zt in cab]
    loft(k, rows, lambda i, j: 'car_glass' if j == 1 and i > 0 or i == len(cab) - 2 and j >= 3 or i == 0 and j >= 3 else paint)
    for s in (-1, 1):
        for y in (-1.02, .3, .98):
            k.box(s * .8, s * .885, y - .05, y + .05, 1.06, top - .1, paint)
        for y in (-1.45, 1.42):
            k.disc((s * .912, y, .36), .39, 'black', (s, 0, 0), 20)
            wheel(k, s * .83, y, .32)
        k.box(s * .88, s * 1.02, 1.3, 1.42, 1.08, 1.34, 'black')
        for y in (-.98, .34):
            k.box(s * .9, s * .914, y - .004, y + .004, .42, 1.02, 'black')


def far_signs(k):
    south, north = street.SOUTH, street.NORTH
    keep = k.m
    k.m = north[1]
    vertical_sign(k, .1, 5.2, 9.3, 1.2, 'sign_white', '樂山洗衣', .95, 'sign_navy')
    light_box(k, .1, .32, .25, 2.1, 3.7, 5.1, 'sign_cream', 'frame_dark')
    both_sides(k, .1, .32, 1.18, 4.72, '24H', 'hei', .4, 'sign_red')
    both_sides(k, .1, .32, 1.18, 4.12, '自助洗衣', 'hei', .4, 'sign_navy')
    k.m = north[2]
    vertical_sign(k, .1, 4.4, 10.0, 1.0, 'sign_navy', '皇嘉水電材料行', .74, 'sign_white')
    rnd = random.Random(116)
    for m in south[4:] + north[3:]:
        k.m = m
        blurry_signs(k, rnd)
    k.m = keep


def vehicles(k):
    for near, off, rev, c, kind in (
        ((56, 8), 1.8, True, 'car_white', 'sedan'), ((44, 8), 1.9, False, 'van_green', 'suv'), ((47, 10), 4.8, True, 'car_blue', 'wagon'),
        ((-26, 14), 4.9, True, 'car_black', 'wagon'), ((-37, 14), 4.8, False, 'car_white', 'sedan'),
    ):
        (x, y), deg = on_lane(main, near, off, rev)
        with k.at(x, y, .02, deg):
            car(k, c, kind)
    for near in ((-26.5, 14), (-33, 14)):
        (x, y), deg = on_lane(main, near, 4.8, False)
        with k.at(x, y, .02, deg):
            small_truck(k)
    with k.at(40.2, 1.5, .02, 38):
        car(k, 'car_black')
    for i, c in enumerate(('car_black', 'cloth_blue', 'car_black', 'scooter_red', 'car_grey', 'car_black')):
        with k.at(31.4 + i * .85, 1.0, .02, 18):
            scooter(k, c)
