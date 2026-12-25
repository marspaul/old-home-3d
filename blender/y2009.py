"""2009 年版專屬的部分。依據 Google 街景 2009/6 與 2009/8 的影像；沒寫到的房子兩版共用。"""
import math
import random

from mathutils import Vector

import rooftop
import street
from cars import truck as small_truck
from home import bicycle, BASE, DROP, FRONT, LIFT, SHOP_Y, SIGN_X, SQUEEZE, WEST, both_sides, floor_z, light_box, scaled, side_fence, small_sign, two_rows
from nextdoor import TEA, low_arcade
from street import car, main, on_lane, scooter, vertical_sign


def build(k):
    with k.part('y09'):
        with k.at(0, 0, LIFT):
            home(k)
            with k.at(TEA, 0, 0):
                tea_row(k)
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
    # 騎樓前的鐵架雨遮：兩根深灰方柱、一整條灰招牌，上面一片浪板斜回牆面
    for x, y in ((4.34, .5), (.3, .52), (.5, .26)):
        k.box(x, x + .13, y, y + .13, floor_z(y + .13), 2.42, 'frame_dark')
    k.box(-.04, 4.75, .62, .7, 2.4, 2.8, 'canopy_metal')
    k.box(-.02, 4.73, .7, .706, 2.42, 2.78, 'plaster_grey')
    for z in (2.4, 2.77):
        k.box(-.06, 4.77, .6, .72, z, z + .03, 'frame_dark')
    for n, dz in ((1, 0), (-1, -.02)):
        k.face([(-.08, .8, 2.82 + dz), (4.79, .8, 2.82 + dz), (4.79, .05, 3.03 + dz), (-.08, .05, 3.03 + dz)], 'metal_cream', (0, .2 * n, n))
    for i, ch in enumerate('三正中藥房'):
        k.text(ch, 'kaib', .36, (3.6 - i * .6, .715, 2.6), FRONT, 'cloth_red')
    for x in (-.02, 4.69):
        k.box(x, x + .05, .05, .62, 2.42, 2.46, 'frame_dark')
    open_awning(k)
    side_fence(k, 'fence_ice')
    # 圍籬上的塗鴉
    for j, (y, z, w, h) in enumerate(((-4.05, 1.32, .34, .05), (-4.05, 1.12, .05, .4), (-4.3, 1.1, .3, .05), (-4.72, 1.3, .05, .32), (-4.85, 1.16, .28, .05), (-5.1, 1.36, .06, .3))):
        k.box(-.348, -.342, y - w / 2, y + w / 2, z - h / 2, z + h / 2, 'cloth_white')
    signs(k)
    with k.at(0, 0, DROP):
        plants(k)
        with scaled(k, y=SQUEEZE):
            rooftop.plants_2009(k)
    # 門上褪成粉紅的春聯和右邊那片的海報
    y = SHOP_Y
    for x0, x1 in ((2.68, 2.93), (1.08, 1.34)):
        k.box(x0, x1, y - .02, y - .012, .9, 1.46, 'paint_rust')
        k.text('福', 'kai', .16, ((x0 + x1) / 2, y - .006, 1.18), FRONT, 'paper_old')
    k.box(.18, .66, y - .02, y - .014, .42, 1.58, 'blank_board')
    for j in range(6):
        k.box(.23, .61, y - .014, y - .012, .5 + j * .18, .6 + j * .18, ('goods_blue', 'paint_red', 'goods_tan')[j % 3])
    # 騎樓裡：機車、紅桶、靠牆的長傘
    with k.at(3.05, -1.62, floor_z(-1.6), 172):
        scooter(k, 'car_grey')
    z = floor_z(-.45)
    k.tube((4.1, -.45, z), (4.1, -.45, z + .48), .15, 'bucket_red', 14, True, .18)
    with k.at(0, 0, floor_z(-2.2) - .13):
        bicycle(k, 3.88, -1.75, 'black')
    k.box(3.55, 3.95, -2.55, -2.2, floor_z(-2.3), .75, 'plaster_tan')
    k.tube((3.72, -2.1, floor_z(-2.1)), (3.86, -1.9, 1.15), .02, 'wood', 6)
    # 右牆角外的生鏽鐵蓋
    k.face([(.3, .72, BASE + .06), (.34, .3, BASE + .1), (-.4, .32, BASE + .1), (-.42, .74, BASE + .06)], 'rust', (0, 0, 1))


def open_awning(k):
    """側面撐開的綠帆布，兩塊白字、紅色波浪邊。"""
    y0, y1, x1 = -.58, -3.42, -1.32
    for n in (1, -1):
        k.face([(-.03, y0, 3.03), (-.03, y1, 3.03), (x1, y1, 2.5), (x1, y0, 2.36)], 'awning_teal', (-.4 * n, 0, n))
    k.face([(x1, y0, 2.36), (x1, y1, 2.5), (x1, y1, 2.27), (x1, y0, 2.13)], 'awning_teal', (-1, 0, 0))
    k.face([(-.03, y0, 3.03), (x1, y0, 2.36), (x1, y0, 2.13)], 'awning_teal', (0, 1, 0))
    k.face([(-.03, y1, 3.03), (x1, y1, 2.5), (x1, y1, 2.27)], 'awning_teal', (0, -1, 0))
    rim = lambda y: 2.36 + .14 * (y - y0) / (y1 - y0)
    for y in (-.98, -3.05):
        for j, w in enumerate((.36, .44)):
            k.box(x1 - .008, x1 - .003, y - w / 2, y + w / 2, rim(y) - .1 - j * .055, rim(y) - .075 - j * .055, 'cloth_white')
    n = 18
    r = (y0 - y1) / n / 2
    for i in range(n):
        y = y0 - r * (2 * i + 1)
        k.face([(x1 - .002, y + r * math.cos(math.pi * t / 8), rim(y) - .225 - .07 * math.sin(math.pi * t / 8)) for t in range(9)], 'cloth_red', (-1, 0, 0))
    for y in (y0 - .04, y1 + .04):
        k.tube((-.02, y, 1.95), (x1 + .02, y, rim(y) - .02), .016, 'steel', 6)


def signs(k):
    x0, x1 = SIGN_X
    small_sign(k, 'blank', 'plaster_tan')
    two_rows(k, x0, x1, .12, 1.33, 4.9, 5.56, ('婦女', '嬰兒'), '用品', .3, 'sign_white')
    small_sign(k, 'orange', 'sign_maroon')
    # 鐵架前緣的藍底白圓小燈箱
    light_box(k, x0, x1, .72, 1.34, 2.36, 3.1, 'sign_navy', 'frame_white')
    for x, nx in ((x0 - .02, -1), (x1 + .02, 1)):
        k.disc((x, 1.03, 2.82), .2, 'sign_white', (nx, 0, 0), 24)
        k.box(x - .004, x + .004, .82, 1.24, 2.42, 2.52, 'sign_white')
    # 西側的燈箱只剩白框
    for a, b, c, d in ((.12, 1.5, 3.24, 3.32), (.12, 1.5, 4.11, 4.19), (.12, .2, 3.24, 4.19), (1.42, 1.5, 3.24, 4.19)):
        k.box(.12, .34, a, b, c, d, 'frame_white')
    for z in (3.4, 4.0):
        k.tube((.23, 0, z), (.23, .14, z), .025, 'rust', 6)
    # 門口的水泥電線桿和上面的廣告貼紙
    x, y = 5.32, .95
    k.tube((x, y, BASE), (x, y, 5.45), .14, 'concrete_light', 12, True, .12)
    for z0, z1, c in ((1.84, 2.38, 'cloth_yellow'), (.8, 1.66, 'cloth_yellow')):
        k.box(x - .13, x + .13, y + .135, y + .145, z0, z1, c)
        for j in range(int((z1 - z0) / .15)):
            k.box(x - .1, x + .1, y + .145, y + .148, z0 + .05 + j * .15, z0 + .1 + j * .15, 'cloth_red' if j % 2 else 'black')


def plants(k):
    rnd = random.Random(2009)
    leaf = lambda: rnd.choice(['leaf', 'leaf', 'leaf_dark'])
    u = rnd.uniform
    # 二樓兩端各一叢、三樓整排垂到欄杆外、四樓和頂樓沿著女兒牆
    for x0, x1, n, mats in ((3.75, 4.6, 8, ('leaf', 'leaf_dark')), (.35, .95, 9, ('leaf_gold', 'leaf', 'leaf_dry'))):
        for i in range(n):
            bush(k, (u(x0, x1), u(-.42, -.05), 3.5 + u(.62, 1.35)), u(.13, .22), 900 + i + int(x0 * 9), rnd.choice(mats), 1)
        x = (x0 + x1) / 2
        k.tube((x, -.38, 3.5), (x, -.38, 4.2), .13, 'terracotta', 12, True, .16)
    for z, n, x0, x1, r, dry in ((6.8, 15, 1.3, 4.5, .28, 0), (10.1, 7, 2.6, 4.3, .24, 0), (13.4, 16, .4, 4.2, .27, .15)):
        for i in range(n):
            x = x0 + (x1 - x0) * i / (n - 1)
            bush(k, (x + u(-.1, .1), u(-.4, -.1), z + u(1.0, 1.35)), r * u(.8, 1.25), 930 + int(z) * 30 + i, 'leaf_dry' if rnd.random() < dry else leaf(), .8)
            if i % 2:
                k.tube((x, -.38, z), (x, -.38, z + .75), .12, 'terracotta', 10, True, .15)
    for i in range(12):
        bush(k, (u(3.0, 4.45), u(.05, .35), 7.9 - u(0, .8)), u(.15, .28), 1300 + i, leaf(), 1.0)
    for i in range(7):
        bush(k, (u(.5, 1.5), -6.5 + u(-.5, .5) - i * .1, 14.1 + u(0, .5)), u(.25, .4), 1340 + i, leaf(), .9)
    for i in range(6):
        bush(k, (.35 + u(-.1, .1), -7.1 - i * .5, 14.5 + u(-.1, .2)), u(.18, .3), 1350 + i, leaf(), .9)
    # 門口的石盆小樹
    x, y, z = 4.95, .5, BASE - DROP + .06
    k.tube((x, y, z), (x, y, z + .25), .2, 'concrete_light', 14, True, .12)
    k.tube((x, y, z + .25), (x, y, z + .66), .15, 'concrete_light', 14, True, .3)
    for i in range(14):
        bush(k, (x + u(-.36, .36), y + u(-.34, .34), z + u(.8, 1.95)), u(.15, .28), 1370 + i, leaf(), 1.0)


# ---- 隔壁 ----
def tea_row(k):
    with k.part('y09_16'):
        tea_house(k)
    front_sign(k, .35, 2.5, .08, 3.3, 4.2, 'sign_blue', (('阿里山茶 杉林溪茶', 'hei', .23, .7, 'sign_yellow'), ('陳年老茶', 'hei', .3, .3, 'sign_white')))
    tea_stall(k)
    light_box(k, 4.6, 4.82, .2, 1.7, 3.4, 4.2, 'sign_white', 'frame_dark')
    both_sides(k, 4.6, 4.82, .95, 3.98, '窗簾 地毯', 'hei', .26, 'sign_red')
    both_sides(k, 4.6, 4.82, .95, 3.62, '地磚 百葉窗', 'hei', .23, 'sign_navy')
    for i, c in enumerate(('car_white', 'scooter_red', 'car_black')):
        with k.at(2.9 + i * .65, .3, -.38, 12):
            scooter(k, c)


def tea_house(k):
    """鹿谷製茶廠、三陽機車、永新裝潢行：同一排淺黃磁磚三樓街屋，灰綠色飾條。"""
    w, d, bays = 5.0, 13, 2
    street.shell(k, w, d, 10.6, 'plaster_yellow', 'concrete_old', z0=BASE, arcade=3.5)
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
    low_arcade(k, w, 'plaster_tan', 3)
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
    with k.at(.5, -.1, -.38):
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


def far_signs(k):
    """街道兩側更遠的招牌；看得清楚的寫字，看不清楚的只放空白色塊。"""
    south, north = street.SOUTH, street.NORTH
    keep = k.m
    k.m = south[2]
    vertical_sign(k, 1.5, 3.6, 7.3, .95, 'sign_red', '刁師傅', .8, 'sign_white')
    k.m = south[1]
    light_box(k, 3.6, 3.82, .3, 2.0, 3.5, 4.7, 'sign_yellow', 'frame_dark')
    both_sides(k, 3.6, 3.82, 1.15, 4.1, '牛肉麵', 'hei', .46, 'sign_red')
    k.m = north[1]
    vertical_sign(k, .1, 5.6, 9.3, 1.2, 'sign_yellow', '樂山洗衣', .95, 'sign_navy')
    light_box(k, .1, .32, .25, 2.0, 3.9, 5.5, 'sign_navy', 'frame_dark')
    both_sides(k, .1, .32, 1.12, 5.05, '24H', 'hei', .5, 'sign_yellow')
    both_sides(k, .1, .32, 1.12, 4.32, '自助洗衣', 'hei', .38, 'sign_yellow')
    rnd = random.Random(77)
    for m in south[4:] + north[2:]:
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


def vehicles(k):
    for near, off, rev, c in (
        ((21.8, 8), 1.6, True, 'car_silver'), ((43, 8), 1.7, True, 'car_navy'), ((53, 8), 1.9, False, 'car_silver'),
        ((31, 8), 5.0, True, 'car_maroon'), ((38, 9), 5.0, True, 'car_blue'), ((-24, 14), 4.8, True, 'car_white'),
    ):
        (x, y), deg = on_lane(main, near, off, rev)
        with k.at(x, y, .02, deg):
            car(k, c)
    # 騎樓裡的暗紅廂型車，車頭朝馬路
    with k.at(TEA + 3.55, -.9, .12, 8):
        car(k, 'car_maroon', 'mpv')
    for near, off, rev in (((-34, 14), 4.8, False), ((-38, 14), 1.9, True)):
        (x, y), deg = on_lane(main, near, off, rev)
        with k.at(x, y, .02, deg):
            small_truck(k)
