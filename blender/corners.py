"""路口四個街角的房子。位置、樓高、窗的比例由 2009、2016、2024 街景量出（照片推估，不是實測）。"""
import math
import random
from contextlib import contextmanager

from mathutils import Vector

from home import EAST, FRONT, WEST, ac_unit, both_sides, light_box
from street import north_street

AD_NEAR, AD_FAR, AD_EAST, AD_TOP = (11.8, 16.3), (12.4, 28.6), (18.8, 15.95), 19.4
AD_LOW = 4.3  # 廣告牆下緣


@contextmanager
def facade(k, right, left):
    """立面座標：原點在觀看者的右端，X 往左端，+Y 朝外。"""
    dx, dy = left[0] - right[0], left[1] - right[1]
    with k.at(right[0], right[1], 0, math.degrees(math.atan2(dy, dx))):
        yield math.hypot(dx, dy)


def wavy(k, a0, a1, b0, b1, n, amp, mat):
    """浪板：a、b 是前後兩條邊，波紋沿著 a0→a1 起伏。"""
    a0, a1, b0, b1 = map(Vector, (a0, a1, b0, b1))
    up = (b0 - a0).cross(a1 - a0).normalized()
    flip = up.z < 0
    up = -up if flip else up
    vs, m = [], n * 4
    for i in range(m + 1):
        h = up * amp * (0, 1, 0, -1)[i % 4]
        vs += [a0.lerp(a1, i / m) + h, b0.lerp(b1, i / m) + h]
    fs = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(m)]
    k.solid(vs, [f[::-1] for f in fs] if flip else fs, mat)


def lattice(k, x, y, z0, z1, w=.42, mat='beam', step=.55, both=True):
    """四根角鐵加斜撐的小鐵塔。"""
    h = w / 2
    for sx in (-h, h):
        for sy in ((-h, h) if both else (0,)):
            k.tube((x + sx, y + sy, z0), (x + sx, y + sy, z1), .025, mat, 5)
    n = max(1, round((z1 - z0) / step))
    for i in range(n):
        a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        s = h if i % 2 else -h
        for sy in ((-h, h) if both else (0,)):
            k.tube((x - s, y + sy, a), (x + s, y + sy, b), .014, mat, 4)
            k.tube((x - h, y + sy, b), (x + h, y + sy, b), .014, mat, 4)
        if both:
            for sx in (-h, h):
                k.tube((x + sx, y - s, a), (x + sx, y + s, b), .014, mat, 4)


def build(k):
    with k.part('city'):
        old_house(k)
        behind_house(k)
        ad_house(k)
        nw_tower(k)
        nw_back(k)
        tin_shed(k)
        gable(k, 0, 20.0, 6.4, 8.2, 9.5, 7.6, 0, 6.9, 'metal_teal', 'metal_green')
        with hall_side(k, 0, 20):
            for a, b, c, d in ((1.15, 2.6, 6.25, 6.76), (4.3, 5.12, 6.3, 6.78), (9.77, 11.4, 7.1, 7.6)):
                k.window(a, b, c, d, .04, 'frame_dark', 'glass_lit_a', 8, (), .03)
            k.window(6.7, 7.97, 4.8, 6.95, .05, 'frame_dark', 'glass_lit_a', 2, (.5,), .06)
    nw_2009(k)
    nw_2016(k)
    nw_2024(k)
    tin_hall(k)
    sw_2009(k)
    sw_2016(k)
    sw_2024(k)
    old_house_2009(k)
    old_house_2016(k)
    old_house_2024(k)
    ad_2009(k)
    ad_2016(k)
    ad_2024(k)


# ---- 東北：石棉瓦老屋 ----
def old_house(k):
    k.flat_poly([(-3.4, 16.4), (11.8, 15.6), (12.1, 23.0), (-3.6, 21.0)], .035, 'slab')
    with facade(k, (12.05, 22.9), (-3.6, 20.9)) as ln:
        k.box(0, ln, -3.4, 0, 0, 3.6, 'concrete_old')
        # 右半是暗紅木板門，上排小玻璃
        k.box(.15, 6.1, 0, .05, .08, 2.6, 'wood_dark')
        for i in range(9):
            x = .15 + i * .74
            k.box(x - .03, x + .03, .05, .075, .08, 2.6, 'black' if i % 2 else 'wood')
        for z in (.75, 1.5, 2.25):
            k.box(.15, 6.1, .05, .065, z, z + .05, 'wood')
        for i in (1, 2, 5, 6):
            k.box(.24 + i * .74, .82 + i * .74, .05, .058, 1.6, 2.2, 'glass_lit_a')
        for x in (2.95, 4.35):
            k.box(x, x + .2, .075, .08, 2.05, 2.5, 'red_paper')
        k.box(6.05, 6.35, -.1, .16, 0, 3.4, 'concrete_light')
        # 中間灰牆上的幾何木窗
        a, b, c, d = 7.3, 9.15, 1.15, 2.6
        k.box(a, b, 0, .03, c, d, 'curtain')
        for p, q in (((a, c), (b, c)), ((a, d), (b, d)), ((a, c), (a, d)), ((b, c), (b, d)), ((a + .46, c), (a + .46, d - .45)), ((a + .92, c), (a + .92, d)), ((a + 1.39, c), (a + 1.39, d - .45)),
                     ((a, d - .1), (a + .46, d - .45)), ((a + .46, d - .45), (a + .92, d - .1)), ((a + .92, d - .1), (a + 1.39, d - .45)), ((a + 1.39, d - .45), (b, d - .1)), ((a, d - .4), (a + .46, d - .75)), ((a + 1.39, d - .75), (b, d - .4))):
            k.tube((p[0], .05, p[1]), (q[0], .05, q[1]), .028, 'wood_dark', 5)
        # 左半：白牆、貼春聯的木門、小窗
        k.box(10.6, ln, 0, .02, 0, 3.4, 'plaster_white')
        k.box(10.6, ln, .02, .035, 0, .95, 'plaster_cream')
        k.box(11.2, 12.3, .02, .06, .05, 2.25, 'wood_dark')
        k.box(11.3, 12.2, .06, .07, .9, 2.1, 'interior')
        for x in (10.98, 12.36):
            k.box(x, x + .16, .04, .05, .7, 2.05, 'red_paper')
        k.box(11.15, 12.35, .04, .05, 2.3, 2.46, 'red_paper')
        k.box(13.7, 15.0, .02, .05, 1.15, 2.35, 'interior')
        for x in (13.66, 14.32, 14.98):
            k.box(x, x + .05, .03, .08, 1.12, 2.4, 'wood_dark')
    # 左半石棉瓦上下兩片，右半黑瓦
    wavy(k, (-2.5, 16.8, 2.66), (5.85, 16.8, 2.66), (-3.45, 19.35, 3.64), (6.25, 19.35, 3.64), 30, .04, 'slate')
    wavy(k, (-3.36, 19.1, 3.66), (6.22, 19.1, 3.66), (-4.3, 21.5, 4.52), (6.7, 21.5, 4.52), 34, .04, 'slate')
    wavy(k, (6.7, 21.5, 4.52), (-4.3, 21.5, 4.52), (6.7, 25.2, 3.1), (-4.3, 25.0, 3.1), 34, .04, 'slate_dark')
    k.tube((-4.35, 21.5, 4.56), (6.7, 21.5, 4.56), .09, 'slate_dark', 7, True)
    for i in range(7):
        t0, t1 = i / 7, (i + 1.18) / 7
        z = lambda t: 4.46 - .98 * t
        y = lambda t: 21.65 - 2.0 * t
        lift = .035
        wavy(k, (6.55 - .12 * i / 7, y(t1), z(t1) + lift), (11.7 + .3 * i / 7, y(t1), z(t1) + lift), (6.55 - .12 * i / 7, y(t0), z(t0)), (11.7 + .3 * i / 7, y(t0), z(t0)), 17, .03, 'roof_tile')
    k.face([(6.6, 21.65, 4.44), (12.0, 21.65, 4.44), (12.0, 25.2, 3.1), (6.6, 25.2, 3.1)], 'roof_tile', (0, 0, 1))
    k.tube((6.5, 21.65, 4.5), (12.0, 21.65, 4.5), .1, 'roof_tile', 7, True)
    # 簷柱與簷桁
    k.tube((-2.4, 17.0, 2.58), (5.8, 17.05, 2.58), .045, 'wood_dark', 6)
    k.tube((5.72, 16.95, 0), (5.68, 16.95, 2.62), .065, 'wood_post', 8)
    k.box(7.8, 8.0, 17.0, 17.2, 0, 2.6, 'concrete_light')
    # 左前角和門前的鐵格塔，以前撐招牌用的
    lattice(k, -3.0, 17.5, 0, 6.5, .4)
    lattice(k, 1.55, 16.85, 0, 9.6, .4)
    for a, b in (((-2.8, 17.4, 5.2), (-1.9, 18.6, 3.5)), ((-3.2, 17.6, 5.0), (-4.2, 18.8, 3.3)), ((1.4, 16.9, 5.7), (-.9, 18.9, 3.6)), ((1.7, 16.9, 5.6), (3.4, 19.0, 3.7))):
        k.tube(a, b, .04, 'rust', 6)
    for x, y in ((5.7, 16.2), (8.7, 16.6), (-2.9, 15.7)):
        k.box(x - .42, x + .42, y - .2, y + .2, .03, .045, 'frame_dark')


def sign_frame(k):
    """簷口上的長方鐵架，2009 年掛著大招牌，後來只剩骨架。"""
    y, z0, z1 = 17.0, 2.7, 4.65
    for x in (-2.0, .82):
        k.box(x - .03, x + .03, y - .03, y + .03, 0 if x > 0 else z0, z1, 'beam')
    for z in (z0, z1):
        k.box(-2.0, .82, y - .03, y + .03, z - .03, z + .03, 'beam')
    k.box(-3.7, -2.0, y - .03, y + .03, z0 + .05, z0 + .11, 'beam')
    for x in (-.6,):
        k.box(x - .02, x + .02, y - .02, y + .02, z0, z1, 'beam')
    k.tube((-2.0, y, z0), (.8, y + .1, z1), .022, 'beam', 5)


def canopy_white(k):
    wavy(k, (6.75, 16.6, 2.7), (12.3, 15.9, 2.55), (6.4, 19.9, 3.46), (11.95, 19.9, 3.42), 26, .025, 'metal_white')
    k.tube((6.3, 16.75, 2.72), (12.25, 16.0, 2.55), .035, 'pvc', 6)
    k.tube((6.7, 16.9, 2.62), (11.7, 16.3, 2.5), .04, 'wood_post', 6)


def behind_house(k):
    """老屋後面：白磁磚樓、黑舊水泥樓、灰陽台樓。"""
    k.box(-3.3, .66, 26, 37.5, 0, 15.4, 'tile_shell')
    k.box(.66, 3.2, 24.4, 37.5, 0, 19.0, 'tile_shell')
    k.box(3.2, 4.3, 27.5, 37.5, 0, 13.4, 'tile_shell')
    # 正面凹進去的一直條和假窗線
    k.box(-1.2, .1, 25.9, 26, 0, 14.4, 'shell_shade')
    for z in (4.6, 7.9, 11.2):
        k.box(-1.2, .1, 25.88, 25.9, z + 1.95, z + 2.0, 'trim_slate')
        # 西面的斜遮雨棚
        for y in (27.0, 31.0):
            k.face([(-3.3, y, z + 2.6), (-3.3, y + 2.6, z + 2.6), (-4.3, y + 2.6, z + 1.95), (-4.3, y, z + 1.95)], 'awning_teal', (-.5, 0, 1))
            for yy in (y, y + 2.6):
                k.tube((-3.3, yy, z + 1.7), (-4.3, yy, z + 1.95), .02, 'steel', 5)
            with k.at(-3.3, y + 2.5, 0, -90):
                pass
            k.box(-3.33, -3.3, y + .2, y + 2.4, z + .3, z + 1.8, 'glass_lit_a')
        for y in (25.4, 29.0, 32.2):
            x = 3.2 if y < 27.5 else 4.3
            k.box(x, x + .04, y, y + 1.0, z + .6, z + 1.8, 'glass_lit_a')
            for j in range(5):
                k.box(x + .28, x + .3, y - .05 + j * .27, y - .03 + j * .27, z + .5, z + 1.9, 'steel')
            k.box(x, x + .3, y - .06, y + 1.1, z + .48, z + .52, 'steel')
    # 屋頂左前角的採光棚
    for x in (-3.2, -.2):
        for y in (26.1, 28.4):
            k.box(x - .03, x + .03, y - .03, y + .03, 15.4, 17.3 if y > 27 else 16.8, 'frame_dark')
    k.face([(-3.4, 25.9, 16.8), (0, 25.9, 16.8), (0, 28.6, 17.35), (-3.4, 28.6, 17.35)], 'glass_shed', (0, 0, 1))
    for i in range(5):
        k.box(-3.4 + i * .84, -3.36 + i * .84, 25.9, 28.6, 16.86, 16.9, 'frame_dark')
    k.box(-3.3, .6, 26.02, 26.08, 15.4, 16.2, 'frame_dark', 'wesntb')
    # 黑舊水泥樓，頂樓紅邊鐵欄杆晾著東西
    k.box(5.2, 10.6, 28.4, 37, 0, 10.3, 'concrete_black')
    with facade(k, (10.6, 28.4), (5.2, 28.4)):
        for z in (4.7, 7.7):
            k.window(2.45, 3.85, z, z + 1.45, .05, 'frame_white', 'glass_lit_a', 2, (.68,))
            k.box(2.35, 3.95, 0, .3, z + 1.5, z + 1.58, 'concrete_dark')
        ac_unit(k, 2.9, .06, 5.0)
        for z in (10.35, 10.85):
            k.box(0, 5.4, -.05, .02, z, z + .05, 'rust')
        for i in range(19):
            k.box(.02 + i * .298, .05 + i * .298, -.04, 0, 10.3, 10.9, 'rust')
        for i, c in enumerate(('cloth_blue', 'cloth_white', 'cloth_red', 'goods_blue', 'cloth_white')):
            k.box(1.2 + i * .5, 1.55 + i * .5, -.4, -.38, 10.35, 10.8, c)
        k.box(-.1, 5.5, -1.2, .1, 11.35, 11.42, 'rust')
    k.box(10.7, 15, 31, 38, 0, 12.6, 'tile_grey')
    with facade(k, (15, 31), (10.7, 31)):
        for z in (4.0, 7.0, 10.0):
            k.box(.6, 4.2, 0, .9, z, z + .95, 'tile_grey')
            k.box(.7, 4.1, -.02, .02, z + .95, z + 2.5, 'interior')
            ac_unit(k, 3.2, .3, z + 1.0)
        k.box(2.2, 4.1, -1.5, -.4, 12.6, 14.0, 'concrete_dark')
    # 老屋左後的樹
    from y2009 import bush
    rnd = random.Random(31)
    k.tube((-5.2, 30.4, 0), (-5.0, 30.2, 3.6), .14, 'wood', 7)
    for i in range(16):
        bush(k, (-5.0 + rnd.uniform(-1.4, 1.1), 30 + rnd.uniform(-1.2, 1.2), 3.6 + rnd.uniform(0, 3.0)), rnd.uniform(.6, 1.0), 5000 + i, 'leaf_dark' if i % 3 else 'leaf')
    for i in range(12):
        bush(k, (6.4 + i * .52, 25.8 + rnd.uniform(-.4, .4), 3.6 + rnd.uniform(-.2, 1.1)), rnd.uniform(.45, .75), 5030 + i, 'leaf')


def old_house_2009(k):
    from y2009 import small_truck
    with k.part('y09'):
        wavy(k, (7.0, 16.6, 2.72), (12.5, 15.85, 2.5), (6.7, 18.5, 3.2), (11.9, 18.3, 3.1), 26, .035, 'slate')
        wavy(k, (6.75, 18.3, 3.18), (11.9, 18.1, 3.12), (6.4, 19.9, 3.56), (11.95, 19.9, 3.5), 26, .035, 'slate')
        k.tube((6.0, 17.1, 2.72), (8.0, 17.15, 2.62), .04, 'pvc', 6)
        naming_signs(k)
        # 舊白販賣機、牆邊的不鏽鋼料理台、三角錐
        with k.at(5.15, 16.65, .04, 38):
            k.box(-.42, .42, -.38, .38, 0, 2.05, 'cloth_white')
            k.box(-.3, .3, -.3, .3, 2.05, 2.09, 'frame_dark')
            k.box(-.12, .1, -.4, -.38, .1, .42, 'frame_dark')
            k.box(.12, .3, -.39, -.38, 1.1, 1.3, 'plaster_grey')
        k.box(11.0, 11.7, 17.4, 20.2, .3, 2.0, 'plaster_grey')
        k.box(10.98, 11.0, 17.55, 20.05, 1.05, 1.65, 'interior')
        k.box(11.6, 11.84, 16.5, 17.3, .05, 2.3, 'door_ink')
        cone(k, 2.9, 16.4, 'cone')
        # 紅色舊貨卡沿著路邊停，車尾一台酒紅色機車
        from cars import pickup, scooter
        from home import scaled
        with k.at(8.85, 14.4, .02, 90), scaled(k, .88, .92, .95):
            pickup(k, 'car_red')
        with k.at(12.5, 13.8, .02, 84):
            scooter(k, 'scooter_wine')
        for i in range(4):
            k.tube((3.6 + i * .06, 20.2, .1), (3.5 + i * .02, 20.6, 1.5), .015, 'wood_post', 4)


def naming_signs(k):
    """宛柒命名中心的四塊招牌，電話不放。"""
    y = 16.55
    right = (1, 0, 0)
    sign_frame(k)
    k.box(-1.75, 1.42, y - .1, y + .1, 2.3, 4.36, 'frame_dark')
    k.box(-1.7, 1.37, y - .115, y - .1, 2.35, 4.31, 'sign_green')
    k.vtext('與眾不同姓名學', 'kaib', .26, (1.08, y - .125, 4.14), right, 'sign_yellow', 1.02)
    for i, t in enumerate(('改換新名強身適職', '透視婚姻感情指數', '促使後天行運順利')):
        k.vtext(t, 'kaib', .25, (-.12 - i * .42, y - .125, 4.16), right, 'sign_yellow', .95)
    k.vtext('嬰兒擇日店名開運', 'kaib', .22, (.52, y - .125, 4.14), right, 'sign_yellow', 1.08)
    k.vtext('專業命名', 'kaib', .38, (-1.42, y - .125, 4.02), right, 'sign_yellow', 1.12)
    # 上面的小橫招和高直立燈箱
    k.box(-1.75, -.62, y - .06, y + .06, 4.5, 5.25, 'frame_dark')
    k.box(-1.7, -.67, y - .075, y - .06, 4.54, 5.21, 'sign_teal')
    k.text('宛柒命名中心', 'kai', .2, (-1.18, y - .085, 4.8), right, 'sign_white')
    k.text('姓名學', 'hei', .1, (-1.18, y - .085, 5.1), right, 'sign_white')
    with k.at(.05, y, 0, 28):
        k.box(-.62, .62, -.18, .18, 4.95, 9.3, 'frame_white')
        for s in (-1, 1):
            k.box(-.57, .57, s * .18, s * .195, 5.0, 9.25, 'sign_green')
        k.vtext('命名中心', 'kaib', .88, (0, -.21, 8.7), right, 'sign_yellow', .98)
        for i, t in enumerate(('擇日', '嬰兒命名', '服務項目')):
            k.vtext(t, 'hei', .15, (.34 - i * .3, -.21, 5.62), right, 'sign_yellow', 1.1)
        k.vtext('命名中心', 'kai', .82, (0, .21, 8.7), (-1, 0, 0), 'sign_yellow', 1.02)
    k.tube((-.4, y, 4.4), (-.4, y, 4.95), .04, 'beam', 6)
    k.tube((.5, y, 4.4), (.5, y, 4.95), .04, 'beam', 6)


def cone(k, x, y, mat='cone', h=.72):
    k.tube((x, y, .06), (x, y, h), .17, mat, 14, True, .03)
    k.box(x - .21, x + .21, y - .21, y + .21, .02, .06, mat)
    k.tube((x, y, h * .5), (x, y, h * .68), .098, 'cloth_white', 14, False, .072)


def old_house_2016(k):
    from street import scooter
    from y2016 import van
    with k.part('y16_24'):
        sign_frame(k)
        canopy_white(k)
    with k.part('y16'):
        k.tube((1.5, 17.0, 0), (1.5, 17.05, 2.6), .05, 'rust', 7)
        k.tube((4.6, 17.3, 0), (4.6, 17.2, 2.6), .06, 'wood_post', 7)
        # 綠色福斯廂型車橫停在店門口，車頭朝東
        with k.at(-.95, 17.85, .03, -92):
            van(k, 'van_green')
        # 橘色大聲公、鐵架、木板、蓋著的機車
        k.tube((3.95, 16.9, 1.05), (3.4, 16.75, .9), .05, 'cone', 14, False, .26)
        for x in (3.9, 4.5):
            k.tube((x, 17.0, .05), (x, 17.0, 1.15), .02, 'rust', 5)
            k.tube((x, 17.5, .05), (x, 17.5, 1.15), .02, 'rust', 5)
        for z in (.35, .75, 1.1):
            k.path([(3.9, 17.0, z), (4.5, 17.0, z), (4.5, 17.5, z), (3.9, 17.5, z), (3.9, 17.0, z)], .014, 'rust', 4)
        k.box(4.9, 6.3, 18.4, 18.9, .06, .1, 'wood_post')
        k.box(5.4, 6.6, 17.2, 17.8, .05, .3, 'rust')
        with k.at(7.2, 18.8, .04, 60):
            scooter(k, 'car_black')
            k.blob((0, -.1, .72), .5, 'goods_dark', 5100, .7, .2)
        with k.at(9.4, 18.5, .04, 75):
            scooter(k, 'car_silver')
        k.box(3.1, 3.4, 20.6, 20.63, 1.3, 2.0, 'cloth_white')
        k.box(8.5, 8.75, 17.4, 17.6, 2.1, 2.5, 'cloth_red')
        k.box(3.75, 4.2, 20.4, 20.8, .05, .5, 'cloth_white')


def old_house_2024(k):
    from street import scooter
    from y2009 import bush
    with k.part('y24'):
        rnd = random.Random(24)
        u = rnd.uniform
        # 屋脊、鐵塔和牆角的藤蔓
        for i in range(30):
            bush(k, (u(1.2, 7.4), 21.4 + u(-.7, .5), 4.55 + u(-.05, .3)), u(.18, .36), 5200 + i, rnd.choice(['leaf', 'leaf', 'leaf_gold']), .7)
        for i in range(20):
            bush(k, (u(5.6, 7.0), u(18.6, 20.8), 3.7 + u(-.2, .5)), u(.14, .28), 5240 + i, rnd.choice(['leaf', 'leaf_gold']), .6)
        for i in range(44):
            t = i / 43
            bush(k, (1.6 + u(-.25, .3), 16.85 + u(-.2, .2), 4.7 + 4.9 * t), u(.14, .28) + .06 * t, 5270 + i, rnd.choice(['leaf_gold', 'leaf', 'leaf_dry']), 1.1)
        for i in range(34):
            bush(k, (-4.5 + u(-1.0, .8), 19.4 + u(-1.3, 1.5), .25 + abs(rnd.gauss(0, .5))), u(.26, .44), 5320 + i, 'leaf' if i % 3 else 'leaf_dark')
        # 收攤的攤車：不鏽鋼台、黃紅綠條紋篷
        x0, x1, y0, y1 = .15, 1.55, 15.35, 16.15
        k.box(x0, x1, y0, y1, .35, .95, 'steel')
        k.box(x0 + .05, x1 - .05, y0 - .005, y0, .45, .88, 'cloth_white')
        for x in (x0 + .03, x1 - .03):
            for y in (y0 + .03, y1 - .03):
                k.tube((x, y, .1), (x, y, 2.05), .022, 'steel', 6)
        k.face([(x0 - .15, y0 - .15, 2.08), (x1 + .15, y0 - .15, 2.08), (x1, (y0 + y1) / 2, 2.32), (x0, (y0 + y1) / 2, 2.32)], 'awning_green', (0, -.3, 1))
        k.face([(x0 - .15, y1 + .15, 2.08), (x1 + .15, y1 + .15, 2.08), (x1, (y0 + y1) / 2, 2.32), (x0, (y0 + y1) / 2, 2.32)], 'awning_green', (0, .3, 1))
        for i in range(12):
            a = x0 - .15 + i * (x1 - x0 + .3) / 12
            k.box(a, a + (x1 - x0 + .3) / 12, y0 - .16, y0 - .15, 1.86, 2.08, ('cloth_red', 'cloth_yellow', 'awning_green')[i % 3])
            k.box(a, a + (x1 - x0 + .3) / 12, y1 + .15, y1 + .16, 1.86, 2.08, ('cloth_red', 'cloth_yellow', 'awning_green')[i % 3])
        for x in (x0 + .15, x1 - .15):
            k.tube((x - .03, y0 + .1, .1), (x + .03, y0 + .1, .1), .1, 'tyre', 10, True)
        # 圓桶爐、舊冰箱、木箱
        k.tube((-1.34, 17.3, .05), (-1.34, 17.3, .3), .42, 'cloth_white', 18, True)
        k.tube((-1.34, 17.3, .3), (-1.34, 17.3, 1.42), .34, 'sign_cream', 18, True)
        for z in (.35, .85, 1.36):
            k.tube((-1.34, 17.3, z), (-1.34, 17.3, z + .05), .352, 'frame_dark', 18)
        k.box(-1.45, -1.23, 16.93, 16.97, .45, .7, 'frame_dark')
        k.box(10.85, 11.75, 17.4, 18.0, .05, 1.9, 'cloth_white')
        k.box(10.9, 11.7, 17.38, 17.4, .9, 1.7, 'interior')
        with k.at(10.3, 16.5, 0, -8):
            for z in (.12, .32, .52, .72):
                k.box(0, .75, 0, .04, z, z + .15, 'wood_post')
                k.box(0, .75, .51, .55, z, z + .15, 'wood_post')
                k.box(0, .04, 0, .55, z, z + .15, 'wood_post')
                k.box(.71, .75, 0, .55, z, z + .15, 'wood_post')
        cone(k, 3.6, 15.9, 'cone_faded', .85)
        with k.at(2.6, 17.55, .04, 52):
            scooter(k, 'car_black')
        with k.at(5.1, 20.0, .04, 100):
            scooter(k, 'car_mint')


# ---- 廣告牆那棟 ----
def ad_wall(k):
    return facade(k, AD_NEAR, AD_FAR)


def ad_house(k):
    top = AD_TOP
    k.prism([AD_NEAR, AD_EAST, (19.3, 28.4), AD_FAR], 3.6, top, 'tile_white', 'concrete_dark')
    with ad_wall(k) as ln:
        k.box(0, ln, 0, .02, AD_LOW, top, 'wall_ad', 's')
        for a, b in ((0, .36), (ln - .16, ln)):
            k.box(a, b, .02, .026, AD_LOW, top, 'ad_edge')
        k.box(0, ln, .02, .026, top - .16, top, 'ad_edge')
        k.box(0, ln, -.2, .03, top, top + .12, 'plaster_white')
        # 牆腳：浪板、磁磚柱
        k.box(.0, .55, -.1, .06, 0, AD_LOW, 'tile_brown')
        k.box(0, .55, .06, .07, 2.75, 3.0, 'tile_white')
        k.box(.55, ln, -.1, 0, 2.7, AD_LOW, 'metal_ice')
        k.box(.55, ln, -.1, 0, 0, 2.7, 'goods_dark')
        for i in range(6):
            k.box(.7 + i * 1.3, 1.85 + i * 1.3, 0, .03, .08, 2.4, 'door_ink' if i % 3 else 'wood_dark')
        for x, green, blue in ((5.5, '訂婚禮餅', '鹹素芋泥'), (7.5, '彌月蛋糕', '廣東魯味'), (9.5, '生日蛋糕', '鳳凰酥')):
            k.vtext(green, 'heib', 1.42, (x, .035, 18.65), FRONT, 'ad_green', .985)
            k.disc((x, .035, 13.15), .17, 'ad_green', (0, 1, 0), 14)
            k.vtext(blue, 'heib', 1.32, (x - .4, .035, 12.1), FRONT, 'ad_blue', .94 if len(blue) == 4 else 1.27)
        k.text('上宜廣告', 'heib', .34, (1.9, .035, 5.6), FRONT, 'ad_blue')
        # 鐵鏽往下流的痕跡
        rnd = random.Random(18)
        for i in range(84):
            x, z = rnd.uniform(.2, ln - .2), top - .16 - rnd.random() ** 2 * 11
            w = rnd.uniform(.015, .05)
            k.box(x, x + w, .02, .029, max(AD_LOW + .1, z - rnd.uniform(.5, 2.6)), z, 'ad_rust', 'sb')
    with facade(k, AD_EAST, AD_NEAR) as d:
        ad_front(k, d)
        k.box(0, d, -6, -5.8, 0, 3.7, 'concrete_old')
        k.box(0, .3, -6, -.3, 0, 3.7, 'plaster_tan')
        k.box(d - .3, d, -8, -.3, 0, 3.7, 'tile_brown')
        # 店裡地坪墊高一階
        k.box(0, d, -6, .25, 0, .36, 'slab')
        k.box(0, d, .25, .6, 0, .18, 'slab')
        for x, m in ((0, 'plaster_tan'), (d - .55, 'tile_brown')):
            k.box(x, x + .55, -.5, 0, 0, 3.7, m)
        k.box(0, d, -6, 0, 3.45, 3.7, 'ceiling')
        # 屋頂水塔與樓梯間
        k.box(2.0, 4.8, -7, -3.5, AD_TOP, AD_TOP + 2.5, 'tile_white')
        # 東側柱子上的白色直立燈箱，字看不清楚只留筆畫
        light_box(k, -.14, .06, .12, .72, 1.3, 2.85, 'sign_white', 'frame_white')
        for i in range(6):
            k.box(.076, .08, .34, .5, 1.5 + i * .2, 1.62 + i * .2, 'sign_green')
    transformer(k, 11.95, 14.72)


def ad_front(k, d):
    """正面每層：左端一扇拱窗、中間五格連續窗、右端一扇，窗下一條粉褐色線。"""
    f = d / 8.02
    for i, (z0, z1) in enumerate(((5.5, 7.4), (9.3, 11.1), (12.8, 14.6), (16.0, 18.2))):
        for a, b, n in ((.35 * f, 1.55 * f, 2), (1.95 * f, 6.05 * f, 5)):
            k.window(a, b, z0, z1, .05, 'frame_white', 'glass_lit_b' if (i + n) % 3 == 0 else 'glass_lit_a', n, (.3,))
        a, b, r = 6.5 * f, 7.6 * f, .55 * f
        k.window(a, b, z0, z1 - .35, .05, 'frame_white', 'glass_lit_a', 2, (.4,))
        c = (a + b) / 2
        k.disc((c, .035, z1 - .35), r, 'glass_lit_a', (0, 1, 0), 14)
        k.path([(c + r * math.cos(math.pi * t / 10), .05, z1 - .35 + r * .9 * math.sin(math.pi * t / 10)) for t in range(11)], .035, 'frame_white', 5)
        k.box(0, d, 0, .3, z0 - .42, z0 - .22, 'sill_pink')
        k.box(0, d, 0, .22, z1 + .3, z1 + .42, 'plaster_white')
    ac_unit(k, 4.6 * f, .3, 9.4)


def transformer(k, x, y):
    """人行道上的綠色變電箱平台，柱腳外撇，下段黃黑條紋。箱體顏色各年不同，另外畫。"""
    c, w, h, z0 = 'pole_green', 1.32, .78, 5.0
    with k.at(x, y, 0, -4):
        k.box(-.24, .24, -.24, .24, .5, 4.6, c)
        half = lambda z: .24 + .2 * max(0, 1 - z / .75) ** 1.6  # 柱腳往外撇
        zs = [i * .06 for i in range(39)]
        for a, b in zip(zs, zs[1:]):
            p, q = half(a) + .006, half(b) + .006
            for nx, ny in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for j in range(8):
                    t0, t1 = -1 + j / 4, -1 + (j + 1) / 4
                    band = int((a + (t0 + 1) * .13) / .23) % 2
                    pt = lambda t, r, z: (nx * r - ny * t * r, ny * r + nx * t * r, z)
                    k.face([pt(t0, p, a), pt(t1, p, a), pt(t1, q, b), pt(t0, q, b)], 'mark_yellow' if band else 'black', (nx, ny, 0))
        k.box(-w, w, -h, h, z0, z0 + .16, c)
        lo, hi = [(-.24, -.24), (.24, -.24), (.24, .24), (-.24, .24)], [(-w + .04, -h + .03), (w - .04, -h + .03), (w - .04, h - .03), (-w + .04, h - .03)]
        for i, n in enumerate(((0, -1, -.6), (1, 0, -.6), (0, 1, -.6), (-1, 0, -.6))):
            j = (i + 1) % 4
            k.face([(*lo[i], 4.3), (*lo[j], 4.3), (*hi[j], z0), (*hi[i], z0)], c, n)
        for z in (z0 + .5, z0 + .92):
            k.path([(-w, -h, z), (w, -h, z), (w, h, z), (-w, h, z), (-w, -h, z)], .025, c, 5)
        for px in (-w, -w / 3, w / 3, w):
            for s in (-h, h):
                k.tube((px, s, z0 + .16), (px, s, z0 + .92), .025, c, 5)


def transformer_boxes(k, mat):
    """平台上一大一小兩個箱子：2009、2016 深綠，後來換成橄欖色。"""
    with k.at(11.95, 14.72, 0, -4):
        for a, b, top in ((-1.12, .16, 6.42), (.42, 1.18, 6.2)):
            k.box(a, b, -.5, .5, 5.16, top, mat)
            k.box(a - .03, b + .03, -.53, .53, top, top + .05, mat)
            for z in (5.4, 5.8):
                k.box(a + .1, b - .1, -.512, -.5, z, z + .02, 'frame_dark')


def ad_red(k, upper, lower):
    with ad_wall(k):
        k.vtext('加樂麗西點', 'kaib', 2.1, (1.95, .036, 18.3), FRONT, upper, 1.02)
        k.text('麵包', 'heib', 1.5, (1.95, .036, 7.0), FRONT, lower, v=(0, 0, 1))


def ad_2009(k):
    from home import pot_plant
    from street import vertical_sign
    from y2009 import front_sign
    with k.part('y09'):
        ad_red(k, 'ad_red', 'ad_red')
        transformer_boxes(k, 'box_green')
        with facade(k, AD_EAST, AD_NEAR) as d:
            front_sign(k, .1, d - .1, .1, 3.85, 5.0, 'sign_wine', (('加樂麗蛋糕喜餅', 'kai', .72, .62, 'sign_cream'), ('彌月蛋糕·生日蛋糕·訂婚喜餅', 'hei', .25, .16, 'sign_cream')))
            k.face([(.1, .1, 3.6), (d - .1, .1, 3.6), (d - .1, 1.8, 2.9), (.1, 1.8, 2.9)], 'awning_char', (0, .4, 1))
            n = round((d - .2) / .22)
            for i in range(n):
                a, b = .1 + i * (d - .2) / n, .1 + (i + 1) * (d - .2) / n
                k.face([(a, 1.8, 2.9), (b, 1.8, 2.9), (b, 1.82, 2.66), ((a + b) / 2, 1.82, 2.56), (a, 1.82, 2.66)], 'awning_cream', (0, 1, 0))
            y = -1.2
            k.box(.4, d - .4, y - .04, y, .4, 3.4, 'glass_cake')
            for i in range(9):
                x = .4 + i * (d - .86) / 8
                k.box(x, x + .06, y, y + .06, .36, 3.45, 'steel')
            rnd = random.Random(5)
            for z in (.75, 1.15, 1.55, 1.95):
                k.box(.5, d - 2.4, y, y + .25, z, z + .03, 'steel')
                for i in range(int((d - 3.1) / .28)):
                    k.box(.6 + i * .28, .8 + i * .28, y + .04, y + .2, z + .03, z + rnd.uniform(.1, .2), rnd.choice(['gold', 'cloth_white', 'sign_pink', 'wood']))
            pot_plant(k, d + .2, .9, .05, .5, 'leaf_dark', 210)
            vertical_sign(k, d - .7, 5.75, 14.0, 1.4, 'sign_lilac', '加樂麗蛋糕喜餅', 1.05, 'sign_white')


def ad_2016(k):
    from street import scooter
    from y2009 import pot_plant
    with k.part('y16'):
        ad_red(k, 'ad_red', 'ad_red')
        transformer_boxes(k, 'box_green')
        north_street(k, 'cover_grey', 'scooter_orange')
        with facade(k, AD_EAST, AD_NEAR) as d:
            # 二樓下段粉褐磁磚，跟雨棚之間一條白磁磚
            for a, b, m in ((3.75, 4.15, 'tile_white'), (4.15, 6.0, 'tile_pink')):
                k.box(.02, d - .4, .0, .03, a, b, m)
            y = -1.2
            k.box(.4, d - .4, y - .04, y, .1, 3.4, 'interior')
            for i in range(5):
                x = .4 + i * (d - 1.0) / 4
                k.box(x, x + .2, y, y + .1, .1, 3.4, 'tile_white')
            arc = [(.05 + 1.7 * math.sin(math.pi / 2 * t / 6), 2.75 + 1.0 * math.cos(math.pi / 2 * t / 6)) for t in range(7)]
            for (y0, z0), (y1, z1) in zip(arc, arc[1:]):
                k.face([(.1, y0, z0), (d - .1, y0, z0), (d - .1, y1, z1), (.1, y1, z1)], 'awning_cocoa', (0, .5, 1))
            k.box(.1, d - .1, 1.73, 1.76, 2.5, 2.76, 'awning_cream')
            x0, x1 = d - .45, d - .23
            light_box(k, x0, x1, .3, 3.5, 7.6, 9.0, 'sign_indigo', 'frame_white')
            for x, u, s in ((x0 - .03, WEST, 1), (x1 + .03, EAST, -1)):
                k.text('加樂麗', 'kai', .62, (x, 1.9 + s * .45, 8.38), u, 'sign_white')
                for t, z in (('蛋糕', 8.65), ('麵包', 8.12)):
                    k.text(t, 'hei', .38, (x, 1.9 - s * 1.08, z), u, 'sign_white')
            for z in (7.8, 8.95):
                k.tube((x0 + .1, 0, z), (x0 + .1, .3, z), .04, 'steel', 6)
        pot_plant(k, 11.1, 15.15, .03, .48, 'leaf_dark', 357)
        pot_plant(k, 12.75, 14.85, .03, .42, 'leaf_dark', 359)
        with k.at(13.9, 14.95, .03, -80):  # 蓋著綠帆布的機車
            scooter(k, 'car_black')
            k.blob((0, -.2, .62), .5, 'cloth_green', 361, .8, .15)


def ad_2024(k):
    """紅漆剝得只剩邊，店也收了。"""
    with k.part('y24'):
        with ad_wall(k):
            k.vtext('加樂麗西點', 'kaib', 2.1, (1.95, .036, 18.3), FRONT, 'ad_red_worn', 1.02)
            k.vtext('加樂麗西點', 'kai', 2.1, (1.95, .04, 18.3), FRONT, 'wall_ad_flat', 1.02)
            k.text('麵包', 'heib', 1.5, (1.95, .036, 7.0), FRONT, 'ad_red')
            k.text('麵包', 'hei', 1.5, (1.95, .04, 7.0), FRONT, 'wall_ad_flat')
        transformer_boxes(k, 'box_olive')
        north_street(k, 'cover_dark', 'car_black')
        with facade(k, AD_EAST, AD_NEAR) as d:
            y = -1.2
            k.box(.4, d - .4, y - .04, y, .1, 3.4, 'interior')
            for i in range(4):
                x = .5 + i * (d - 1.0) / 4
                k.box(x + .05, x + (d - 1.0) / 4 - .05, y, y + .05, .1, 2.9, 'shutter_dark' if i % 2 else 'glass_shop')
            k.box(.1, d - .1, .02, .2, 3.75, 4.9, 'panel_bronze')
            k.box(.1, d - .1, .2, .22, 3.85, 4.8, 'plaster_tan')


# ---- 西北：切角的四樓水泥樓 ----
NW_N, NW_E, NW_S, NW_W = (-16.2, 31.2), (-19.0, 19.9), (-21.0, 17.4), (-28.6, 19.8)


def nw_east(k):
    return facade(k, NW_N, NW_E)


def old_window(k, a, b, c, d, cols=2):
    """淺框六格窗：左邊兩格貼了褐色，下排半截白簾。"""
    k.box(a - .07, b + .07, -.02, .03, c - .07, d + .07, 'trim_tan')
    k.window(a, b, c, d, .05, 'frame_beige', 'glass_lit_a', cols, (.3, .72), .05)
    m, z = b - (b - a) / cols, lambda f: c + (d - c) * f
    for z0, z1 in ((.32, .7), (.74, .97)):
        k.box(m + .02, b - .05, .025, .034, z(z0), z(z1), 'pane_brown')
    k.box(a + .05, m - .02, .025, .034, z(.36), z(.7), 'curtain')
    for x0, x1 in ((a + .05, m - .02), (m + .02, b - .05)):
        k.box(x0, x1, .025, .034, z(.03), z(.2), 'curtain')


def stains(k, x0, x1, z1, y, seed, n, reach, mats=('stain_a', 'stain_a', 'stain_b'), wide=(.04, .26)):
    """牆頂往下流的水漬：上寬下尖的長條，靠近牆頂最密。"""
    rnd = random.Random(seed)
    for _ in range(n):
        x, w, h = rnd.uniform(x0, x1), rnd.uniform(*wide), reach * rnd.uniform(.15, 1) ** 1.6
        a, b = max(x0, x - w), min(x1, x + w)
        yy = y + rnd.uniform(.001, .006)
        k.face([(a, yy, z1), (b, yy, z1), (b, yy, z1 - h * .45), (x + w * .1, yy, z1 - h), (x - w * .1, yy, z1 - h), (a, yy, z1 - h * .45)], rnd.choice(mats), (0, 1, 0))


def white_bay(k, a, b, c, d, out=.12):
    """轉角的白框凸窗。"""
    k.box(a, b, 0, out, c - .1, d + .1, 'frame_white')
    n = max(2, round((b - a) / .62))
    k.window(a + .06, b - .06, c, d, out + .04, 'frame_white', 'glass_lit_b', n, (.72,), .06)
    k.box(a + .15, b - .15, out + .012, out + .016, c + .1, c + (d - c) * .68, 'curtain_green')
    k.box(a + .15, b - .15, out + .012, out + .016, c + (d - c) * .77, d - .09, 'curtain_green')


def nw_tower(k):
    back = (-25.2, 33.4)
    k.prism([NW_E, NW_N, back, NW_W, NW_S], 3.9, 16.0, 'tower_brown', 'concrete_dark')
    cut = (-18.33, 22.62)
    k.prism([cut, NW_N, back, NW_W, (-24.2, 18.4), (-23.2, 23.2)], 0, 3.9, 'tower_cream', 'concrete_dark')
    # 轉角內縮的騎樓：地坪、天花、方柱
    k.flat_poly([NW_E, cut, (-23.2, 23.2), (-24.2, 18.4), NW_S], .1, 'slab')
    k.face([(*NW_E, 3.88), (*cut, 3.88), (-23.2, 23.2, 3.88), (-24.2, 18.4, 3.88), (*NW_S, 3.88)], 'ceiling', (0, 0, -1))
    for x, y in ((-20.35, 19.5), (-23.9, 18.7)):
        with k.at(x, y, 0, 52):
            k.box(-.27, .27, -.27, .27, 0, 3.9, 'tower_cream')
    with facade(k, cut, (-23.2, 23.2)) as ln:
        k.box(.2, ln - .1, .01, .05, .1, 3.4, 'interior')
    with facade(k, (-23.2, 23.2), (-24.2, 18.4)) as ln:
        k.box(.1, ln - .4, .01, .05, .1, 3.2, 'shutter_dark')
    with nw_east(k) as ln:
        at = lambda f: ln * (1 - f)
        for c, d in ((5.4, 7.3), (9.0, 11.0), (12.7, 14.6)):
            old_window(k, at(.44), at(.276), c, d)
            old_window(k, at(.66), at(.55), c, d)
            old_window(k, at(.963), at(.876), c - .1, d - .1)
            white_bay(k, at(.105), ln + .02, c, d)
        for z in (3.9, 7.75, 11.45):
            k.box(0, ln, 0, .07, z, z + .12, 'tower_brown')
        stains(k, .05, ln - .05, 15.98, .012, 41, 260, 1.5, ('stain_ash', 'stain_ash', 'stain_soot'), (.015, .085))
        for z in (11.4, 7.7):
            stains(k, .05, ln - .1, z, .012, int(z), 80, .8, ('stain_ash', 'stain_ash', 'stain_soot'), (.015, .085))
        # 一樓：電表、兩扇窗、鐵門
        k.box(0, at(.24), 0, .04, 0, .5, 'concrete_dark')
        for f0, f1 in ((.44, .3), (.66, .54)):
            k.window(at(f0), at(f1), 1.4, 2.5, .05, 'frame_brown', 'glass_lit_a', 2, (.7,))
        k.box(at(.80), at(.735), 0, .05, .05, 2.25, 'wood_dark')
        for i in range(3):
            k.box(at(.27) - .05 + i * .24, at(.27) + .13 + i * .24, 0, .16, 1.6, 1.9, 'paint_blue' if i else 'pvc')
        k.box(at(.93), at(.9), 0, .18, 1.4, 1.95, 'cloth_red')
        for x, z in ((at(.12), 5.9), (at(.08), 9.6)):
            ac_unit(k, x - .9, .02, z - 1.3)
        # 頂樓的斜頂小閣樓和樓梯間
        roof = [(at(.28), 16.0), (at(.485), 18.6), (at(.92), 18.25), (at(.92), 16.0)]
        k.face([(x, .02, z) for x, z in roof], 'tower_brown', (0, 1, 0))
        k.face([(x, -4.2, z) for x, z in roof], 'tower_brown', (0, -1, 0))
        for (x0, z0), (x1, z1) in zip(roof[:2], roof[1:3]):
            k.face([(x0, .35, z0 + .06), (x1, .35, z1 + .06), (x1, -4.4, z1 + .06), (x0, -4.4, z0 + .06)], 'concrete_dark', (0, 0, 1))
            k.face([(x0, .35, z0 - .12), (x1, .35, z1 - .12), (x1, .35, z1 + .06), (x0, .35, z0 + .06)], 'concrete_dark', (0, 1, 0))
        k.face([(roof[2][0], .02, 16), (roof[2][0], -4.2, 16), (roof[2][0], -4.2, 18.25), (roof[2][0], .02, 18.25)], 'tower_brown', (-1, 0, 0))
        k.face([(at(.31), .03, 16.12), (at(.47), .03, 16.12), (at(.47), .03, 18.15)], 'interior', (0, 1, 0))
        k.box(at(.47) - .06, at(.47) + .06, .0, .06, 16.0, 18.3, 'tower_brown')
        old_window(k, at(.645), at(.54), 16.4, 17.9)
        stains(k, at(.9), at(.5), 18.2, .03, 43, 80, 1.1, ('stain_ash', 'stain_ash', 'stain_soot'), (.015, .085))
        k.box(0, at(.925), -3.4, .01, 16, 17.7, 'tower_brown')
    with facade(k, NW_E, NW_S) as ln:
        k.box(-.02, ln + .02, 0, .02, 3.9, 16.02, 'tile_tan', 's')
        for c, d in ((5.4, 7.3), (9.0, 11.0), (12.7, 14.6)):
            white_bay(k, -.02, 1.28, c, d)
            white_bay(k, 1.95, 2.95, c - .55, d - .25)
        for z in (7.75, 11.45):
            k.box(0, ln, .02, .06, z, z + .1, 'trim_tan')
    with facade(k, NW_S, NW_W) as ln:
        for z in (4.4, 8.0, 11.7):
            k.box(.3, ln - .2, 0, 1.1, z, z + .12, 'concrete_dark')
            k.box(.3, ln - .2, 1.0, 1.1, z, z + 1.0, 'tile_brown')
            k.box(.3, .4, 0, 1.1, z, z + 1.0, 'tile_brown')
            k.box(.5, ln - .4, .01, .05, z + .1, z + 2.7, 'interior')
            for i in range(4):
                k.box(.5 + i * 1.8, .58 + i * 1.8, .04, .1, z + .1, z + 2.7, 'frame_brown')
        k.box(2.9, ln - .1, 0, .05, .1, 3.0, 'shutter')
    # 往西的街屋
    from street import generic_row
    x, y = NW_W[0] - .15, NW_W[1] + .1
    for i, fl in enumerate((4, 3, 4)):
        a = (x - 4.75 * i, y + 1.51 * i)
        with facade(k, a, (a[0] - 4.7, a[1] + 1.49)) as ln:
            generic_row(k, ln, fl, 710 + i, 8)


def nw_back(k):
    """北邊的白鐵皮小屋、白煙囪和後面的粉紅樓。更後面的十層大樓會擋住鳥瞰，不放。"""
    with facade(k, (-12.7, 39.5), (-16.0, 32.4)) as ln:
        d = 3.6
        k.box(0, ln, -d, 0, 0, 4.2, 'metal_shed', 'b')
        k.face([(0, 0, 4.2), (ln, 0, 4.2), (ln / 2, 0, 5.9)], 'metal_shed', (0, 1, 0))
        k.face([(0, -d, 4.2), (ln, -d, 4.2), (ln / 2, -d, 5.9)], 'metal_shed', (0, -1, 0))
        for a, b in (((-.25, 4.1), (ln / 2, 5.98)), ((ln / 2, 5.98), (ln + .25, 4.1))):
            k.face([(a[0], .3, a[1]), (b[0], .3, b[1]), (b[0], -d, b[1]), (a[0], -d, a[1])], 'metal_grey', (0, 0, 1))
            k.tube((a[0], .3, a[1]), (b[0], .3, b[1]), .07, 'cloth_yellow', 6)
        for x in (4.2, 5.2):
            ac_unit(k, x, .1, 2.9)
        k.box(.8, 2.6, 0, .05, .05, 2.4, 'shutter')
        k.box(5.9, 6.8, 0, .05, .05, 2.1, 'cloth_white')
    k.tube((-17.2, 34.6, 0), (-17.2, 34.6, 26.4), .36, 'plaster_white', 14)
    k.tube((-17.2, 34.6, 26.4), (-17.2, 34.6, 27.4), .4, 'black', 14, True)
    k.prism([(-23.4, 36.6), (-16.1, 38.3), (-16.1, 39.7), (-23.4, 39.7)], 0, 18.4, 'tile_pale', 'concrete_dark')
    with facade(k, (-16.1, 38.3), (-23.4, 36.6)) as ln:
        for z in (6.6, 9.2, 11.8, 14.4, 17.0):
            for x in (1.5, 4.1, 6.2):
                k.box(x - .05, x + .85, 0, .05, z - .05, z + .55, 'trim_tan')
                for i in range(5):
                    k.box(x, x + .8, .05, .07, z + .02 + i * .1, z + .07 + i * .1, 'pane_brown')
        k.box(0, .75, 0, .03, 0, 18.4, 'cloth_ice')
        stains(k, .8, ln, 18.35, .012, 44, 34, 1.6, ('trim_tan',))


def crate(k, x, y, n, c, w=.56, d=.42):
    for i in range(n):
        z = .1 + i * .3
        k.box(x, x + w, y, y + d, z, z + .26, c)
        k.box(x + .02, x + w - .02, y + .02, y + d - .02, z + .26, z + .3, 'interior')
        for a in (.12, .28, .44):
            k.box(x + a - .04, x + a + .04, y + d, y + d + .004, z + .07, z + .2, 'interior')


def fruit_boxes(k, seed, n, colors):
    rnd = random.Random(seed)
    for i in range(n):
        x, y = .15 + (i % 5) * .74, .1 + (i // 5) * .62
        k.box(x, x + .62, y, y + .46, .1, .1 + .3 * (1 + i % 2), rnd.choice(colors))
        c = rnd.choice(['gold', 'cloth_orange', 'cloth_red', 'leaf', 'cloth_yellow'])
        for j in range(8):
            k.blob((x + .1 + (j % 4) * .14, y + .13 + (j // 4) * .2, .14 + .3 * (1 + i % 2)), .085, c, 5500 + seed + i * 9 + j, 1, .05)


def foundation_sign(k):
    with facade(k, NW_S, NW_W):
        light_box(k, 5.1, 5.35, .4, 3.0, 5.0, 6.7, 'sign_navy', 'frame_white')
        both_sides(k, 5.1, 5.35, 1.7, 6.25, '財團法人金生', 'hei', .37, 'sign_white')
        both_sides(k, 5.1, 5.35, 1.7, 5.45, '文教獎助基金會', 'hei', .33, 'sign_white')


def nw_2009(k):
    with k.part('y09'):
        with nw_east(k) as ln:
            for i, (f, n, c) in enumerate(((.27, 2, 'cloth_yellow'), (.33, 3, 'cloth_yellow'), (.39, 2, 'cloth_blue'), (.45, 4, 'cloth_blue'), (.51, 2, 'cloth_red'), (.57, 3, 'cloth_blue'), (.63, 1, 'cloth_yellow'), (.69, 2, 'cloth_red'))):
                crate(k, ln * (1 - f), .3 + .3 * (i % 2), n, c)
        with facade(k, NW_E, NW_S):
            for i in range(5):
                crate(k, -.6 + i * .7, -.9, 1 + i % 3, ('cloth_yellow', 'cloth_red', 'cloth_yellow')[i % 3])
            fruit_boxes(k, 44, 5, ['paint_blue', 'cloth_green'])
        with facade(k, NW_S, NW_W):
            light_box(k, 5.1, 5.25, .3, 2.5, 4.6, 6.6, 'sign_white', 'frame_white')
            both_sides(k, 5.1, 5.25, 1.4, 5.85, '人間福報', 'kai', .5, 'sign_red')
            both_sides(k, 5.1, 5.25, 1.4, 5.05, '訂閱專線', 'hei', .28, 'sign_navy')


def nw_2016(k):
    from street import car
    with k.part('y16_24'):
        foundation_sign(k)
    with k.part('y16'):
        with nw_east(k) as ln:
            rnd = random.Random(61)
            for i in range(13):
                f = .26 + i * .052
                if .52 < f < .58:
                    continue
                crate(k, ln * (1 - f), .15, rnd.randint(3, 7), 'cloth_green' if i in (2, 3, 6, 7) else 'cloth_red')
                if i % 2:
                    crate(k, ln * (1 - f) + .1, .7, rnd.randint(1, 4), 'cloth_red' if i % 3 else 'cloth_green')
        with facade(k, NW_E, NW_S):
            fruit_boxes(k, 62, 10, ['cloth_red', 'cloth_yellow', 'cloth_green'])
            k.box(-1.2, -.5, -.4, .2, .05, 1.3, 'cloth_green')
        # 過路口的黑色賓士、對向等紅燈的白色廂型車
        with k.at(-7.9, 21.0, .02, -16):
            car(k, 'car_black')
        from y2016 import van
        with k.at(-10.7, 28.4, .02, 166):
            van(k, 'car_white', True)


def nw_2024(k):
    from street import car, scooter
    with k.part('y24'):
        with facade(k, NW_E, NW_S) as ln:
            # 亮綠帆布從切角包到東面
            for y0, z0, y1, z1 in ((.05, 3.75, .5, 3.7), (.5, 3.7, 1.0, 3.45), (1.0, 3.45, 1.12, 2.75)):
                k.face([(-.4, y0, z0), (ln + .6, y0, z0), (ln + .7, y1, z1), (-.5, y1, z1)], 'tarp_green', (0, .5, .5))
            fruit_boxes(k, 21, 10, ['cloth_yellow', 'paint_blue', 'awning_green', 'cloth_white'])
        with nw_east(k) as ln:
            for y0, z0, y1, z1 in ((.05, 3.75, .5, 3.7), (.5, 3.7, .95, 3.4), (.95, 3.4, 1.02, 2.8)):
                k.face([(ln - 2.3, y0, z0), (ln + .4, y0, z0), (ln + .5, y1, z1), (ln - 2.35, y1, z1)], 'tarp_green', (0, .5, .5))
            for x, n in ((ln * .69, 2), (ln * .62, 1), (ln * .56, 1)):
                crate(k, x, 1.2, n, 'awning_green', .7, .5)
            for x in (ln * .2, ln * .16):
                k.tube((x, .6, .02), (x, .6, .6), .13, 'cone', 12, True, .03)
        for x, y, d, c in ((-19.6, 18.2, 200, 'car_black'), (-20.6, 16.9, 215, 'car_white'), (-17.4, 21.6, 110, 'car_black'), (-16.9, 23.0, 100, 'scooter_red'), (-13.6, 32.6, 80, 'scooter_red')):
            with k.at(x, y, .03, d):
                scooter(k, c)
        # 老屋西側空地停的兩台灰車
        for x, y, d, c in ((-6.0, 23.6, -10, 'car_grey'), (-5.6, 29.0, -10, 'car_silver')):
            with k.at(x, y, .02, d):
                car(k, c)


# ---- 西南：綠鐵皮屋與後面的大棚 ----
P0, P1, P2, PS = (-19.9, -5.6), (-20.2, -1.7), (-22.0, 1.5), (-19.9, -9.4)
HALL_F, HALL_U, HALL_W = (-30.9, 6.1), (-.31, -.95), (-.95, .31)


def hall_at(s, t=0.0):
    """大棚座標：s 往南（離馬路越遠越大）、t 往西。"""
    return (HALL_F[0] + HALL_U[0] * s + HALL_W[0] * t, HALL_F[1] + HALL_U[1] * s + HALL_W[1] * t)


def tin_shed(k):
    """路口邊的綠鐵皮小屋，三個年代都在。"""
    c = 'metal_moss'
    k.prism([PS, P0, P1, P2, (-25.6, 1.9), (-26.0, -9.4)], 0, 2.85, c, c)
    top = lambda y: 3.85 if y < -1.7 else 3.85 - (y + 1.7) * .27
    for a, b in ((PS, P0), (P0, P1), (P1, P2)):
        k.face([(*a, 2.8), (*b, 2.8), (*b, top(b[1])), (*a, top(a[1]))], c, (1, .3, 0))
    out = lambda p, d: (p[0] + d, p[1] + (d * .7 if p is P2 else 0))
    a, b, d, e = out(PS, .3), out(P1, .35), out(P2, .45), (-26.2, 2.6)
    k.face([(*a, 3.95), (*b, 3.95), (-26.4, -1.7, 3.95), (-26.4, -9.4, 3.95)], 'metal_lime', (0, 0, 1))
    k.face([(*b, 3.95), (*d, 2.98), (*e, 2.85), (-26.4, -1.7, 3.95)], 'metal_lime', (0, 0, 1))
    k.tube((*a, 3.9), (*b, 3.9), .05, 'metal_dark', 5)
    k.tube((*b, 3.9), (*d, 2.93), .05, 'metal_dark', 5)
    k.tube((*d, 2.93), (*e, 2.8), .05, 'metal_dark', 5)
    with facade(k, P2, P1):
        k.box(.3, 1.35, 0, .05, .05, 2.0, 'plaster_grey')
        k.box(.26, 1.39, .02, .04, .02, 2.05, 'frame_dark')
        k.box(1.2, 1.27, .05, .1, 1.0, 1.1, 'steel')
        # 鐵架大窗，窗台下還有一排橫鐵條
        a, b = 1.7, 3.45
        k.box(a, b, 0, .03, .15, 2.35, 'interior')
        k.box(a - .1, b + .1, 0, .35, 2.35, 2.42, 'metal_white')
        for x in (a, a + .58, a + 1.17, b - .05):
            k.box(x, x + .05, .03, .08, 1.3, 2.35, 'frame_white')
        k.box(a, b, .03, .08, 1.28, 1.34, 'wood_post')
        k.box(a, a + .5, .035, .04, 1.4, 2.2, 'glass_lit_a')
        k.box(a + 1.2, b - .08, .035, .045, 1.75, 2.3, 'curtain')
        rnd = random.Random(12)
        for i in range(9):
            x = a + .08 + i * .18
            k.box(x, x + .12, .05, .2, 1.34, 1.34 + rnd.uniform(.12, .3), rnd.choice(['goods_white', 'goods_dark', 'goods_tan', 'goods_blue']))
        for z in (.25, .45, .65, .85, 1.05):
            k.box(a - .05, b + .05, .1, .14, z, z + .035, 'rust')
        for x in (a - .05, a + .85, b):
            k.box(x, x + .05, .08, .15, .02, 1.28, 'rust')
        for i in range(3):
            k.path([(a + .5 + i * .45, .16, .95), (a + .45 + i * .4, .3, .4), (a + .7 + i * .4, .36, .1), (a + 1.0 + i * .3, .2, .7)], .018, 'pole_green', 5)
        # 門上褪掉的漆字痕
        for x in (.5, .78, 1.1, 1.42):
            k.box(x, x + .16, .005, .012, 2.32, 2.55, 'cloth_white')
        k.box(3.5, 3.58, .02, .1, 0, 3.55, 'cloth_red')
    with facade(k, P1, P0) as ln:
        for x, z, c in ((.25, 1.3, 'goods_blue'), (.6, 1.15, 'cloth_white'), (.85, 1.6, 'cloth_white'), (.3, 2.0, 'goods_white')):
            k.box(x, x + .3, 0, .01, z, z + .42, c)
        # 鐵捲格柵，看得到裡面堆的東西
        a, b = 1.25, ln - .05
        k.box(a, b, 0, .02, .08, 2.45, 'interior')
        for i in range(8):
            k.box(a + .1 + i * .31, a + .3 + i * .31, .02, .03, .1, .6 + .25 * (i % 4), ('goods_tan', 'goods_white', 'goods_dark')[i % 3])
        for i in range(17):
            z = .15 + i * .14
            k.box(a, b, .05, .07, z, z + .03, 'steel')
        for x in (a, (a + b) / 2, b - .05):
            k.box(x, x + .05, .04, .09, .05, 2.5, 'frame_white')


def gable(k, s0, s1, ridge, z0, zr, z1, t0, t1, wall, roof):
    """山牆朝東的鐵皮大棚：s0/s1 前後簷、ridge 屋脊位置。"""
    for t, n in ((t0, 1), (t1, -1)):
        k.face([(*hall_at(s0, t), 0), (*hall_at(s1, t), 0), (*hall_at(s1, t), z1), (*hall_at(ridge, t), zr), (*hall_at(s0, t), z0)], wall, (n, -.3 * n, 0))
    for a, za, b, zb in ((s0 - .3, z0 - .05, ridge, zr + .05), (ridge, zr + .05, s1 + .3, z1 - .05)):
        k.face([(*hall_at(a, t0 - .25), za), (*hall_at(b, t0 - .25), zb), (*hall_at(b, t1 + .1), zb), (*hall_at(a, t1 + .1), za)], roof, (0, 0, 1))
        k.tube((*hall_at(a, t0 - .25), za), (*hall_at(b, t0 - .25), zb), .07, 'trim_slate', 5)


def hall_side(k, s0, s1):
    """大棚東面山牆的立面座標，X 從北端往南。"""
    return facade(k, hall_at(s0), hall_at(s1))


def hall_front(k):
    """大棚朝中正路的門面，X 從西端往東。"""
    return facade(k, hall_at(0, 6.9), hall_at(0))


def tin_hall(k):
    """2009、2016 的綠色大鐵皮屋、旁邊的開放棚子、兩支鐵格塔。"""
    with k.part('y09_16'):
        with hall_front(k) as w:
            k.wall(0, w, 0, 8.2, 0, [(.2, w - .2, 0, 3.7)], 'metal_teal', 2.4)
            k.box(.2, w - .2, -2.45, -2.4, 0, 3.7, 'interior')
            k.box(0, w, -2.4, 0, 0, .1, 'slab')
            k.window(1.6, 2.8, 5.6, 7.0, .04, 'frame_dark', 'glass_lit_a', 5, (), .03)
            k.window(4.6, 5.8, 5.6, 7.0, .04, 'frame_dark', 'glass_lit_a', 5, (), .03)
        # 招牌旁的鐵梯塔、屋頂水塔
        x, y = hall_at(.6, -.35)
        lattice(k, x, y, 3.6, 8.9, .5, 'beam', .6)
        x, y = hall_at(4.8, 2.5)
        k.tube((x, y, 9.0), (x, y, 11.0), .9, 'steel', 16, True)
        k.tube((x + 1.5, y + .4, 9.0), (x + 1.5, y + .4, 10.8), .8, 'steel', 16, True)
        gable_house(k)
        # 開放棚子
        fr = ((-23.3, 3.1), (-29.6, 5.7))
        bk = ((-25.4, -3.0), (-32.2, -.6))
        k.face([(*fr[0], 2.95), (*fr[1], 2.95), (*bk[1], 4.15), (*bk[0], 4.15)], 'metal_green', (0, 0, 1))
        k.face([(*fr[1], 2.97), (-30.4, 6.0, 2.97), (-32.6, .4, 4.15), (*bk[1], 4.15)], 'metal_white', (0, 0, 1))
        k.tube((*fr[0], 2.9), (*fr[1], 2.9), .05, 'metal_dark', 5)
        for x, y in ((-23.6, 3.0), (-26.3, 4.15), (-29.2, 5.35)):
            k.tube((x, y, 0), (x, y, 2.9), .06, 'pvc', 7)
        k.flat_poly([(-23.2, 3.1), (-30.2, 6.0), (-32.2, -.6), (-25.4, -3.0)], .06, 'slab')
        k.face([(*bk[0], 0), (*bk[1], 0), (*bk[1], 4.1), (*bk[0], 4.1)], 'metal_grey', (0, 1, 0))
        for i, (x, y, w, h, c) in enumerate(((-25.6, .4, 1.4, 1.2, 'goods_dark'), (-27.4, .8, 1.2, .8, 'wood_post'), (-28.6, 1.6, 1.0, 1.6, 'goods_white'), (-24.6, 1.0, .8, 1.7, 'goods_tan'))):
            k.box(x - w / 2, x + w / 2, y - .4, y + .4, .06, h, c)
        k.box(-23.2, -22.7, 2.3, 2.7, 1.2, 1.75, 'sign_cream')
        k.box(-23.15, -22.75, 2.72, 2.74, .5, 1.1, 'cloth_yellow')
        lattice(k, -25.0, -.2, 3.4, 8.7, .55, 'beam', .55)
        # 只剩空框的直立燈箱
        lattice(k, -23.9, 1.7, 2.9, 7.9, .3, 'beam', .5)
        with k.at(-23.4, 1.9, 0, 20):
            for i in range(5):
                z = 3.05 + i * .95
                k.box(-.1, .1, -.52, .52, z, z + .82, 'rust')
                for s in (-1, 1):
                    k.box(s * .1, s * .108, -.44, .44, z + .08, z + .74, 'blank_board' if i % 2 else 'paint_ghost')
        # 棚前的盆栽
        from y2009 import pot_plant
        for i, (x, y) in enumerate(((-28.0, 5.7), (-28.7, 6.0), (-29.4, 6.3))):
            pot_plant(k, x, y, .02, .46, 'leaf' if i % 2 else 'leaf_dark', 180 + i)


def gable_house(k):
    """棚子後面露出山牆的矮房：前面一截紅磚，後面白鐵皮、暗紅收邊。"""
    with facade(k, (-28.0, -3.2), (-28.0, -6.2)) as ln:
        for y, zs, m in ((0, (6.1, 6.85), 'metal_shed'), (.35, (4.5, 5.8), 'brick')):
            k.face([(0, y, 0), (ln, y, 0), (ln, y, zs[0]), (ln / 2, y, zs[1]), (0, y, zs[0])], m, (0, 1, 0))
        for x, n in ((0, -1), (ln, 1)):
            k.face([(x, 0, 0), (x, -5, 0), (x, -5, 6.1), (x, 0, 6.1)], 'metal_shed', (n, 0, 0))
            k.box(x, x + n * .02, 0, .35, 0, 4.5, 'brick')
        for a, c in ((-.3, 6.03), (ln + .3, 6.03)):
            k.face([(a, .3, c), (a, -5, c), (ln / 2, -5, 6.95), (ln / 2, .3, 6.95)], 'metal_grey', (0, 0, 1))
            for z in (0, -.1):
                k.tube((a, .3, c + z), (ln / 2, .3, 6.95 + z), .07, 'awning_maroon', 5)


def shop_goods(k, w):
    """電器行門口一整排舊家電。"""
    rnd = random.Random(31)
    for i in range(7):
        x = .4 + i * .86
        h = rnd.choice([.75, .85, 1.5])
        k.box(x, x + .62, -.9, -.3, .1, .1 + h, rnd.choice(['frame_white', 'frame_white', 'pvc', 'steel']))
        if h < 1:
            k.disc((x + .31, -.29, .1 + h * .5), .2, 'car_glass', (0, 1, 0), 16)


def sw_2009(k):
    from street import scooter, vertical_sign
    with k.part('y09'):
        with facade(k, P1, P0) as ln:
            k.box(1.2, ln, .02, .1, 2.55, 3.6, 'cloth_blue')
            for i in range(5):
                k.box(1.4 + i * .48, 1.75 + i * .48, .1, .105, 2.9, 3.3, 'cloth_white')
        with facade(k, P2, P1):
            for i, (x, z) in enumerate(((.5, .9), (.62, 1.2), (.85, .75), (.95, 1.35), (1.05, 1.05))):
                k.box(x, x + .2, .05, .056, z, z + .06, 'cloth_white')
                k.box(x + .05, x + .1, .05, .056, z - .15, z + .2, 'cloth_white')
        with k.at(-25.6, 4.4, .06, 60):
            scooter(k, 'car_white')
        with hall_front(k) as w:
            shop_goods(k, w)
            k.face([(.2, .05, 4.05), (w - .2, .05, 4.05), (w - .2, 1.4, 3.6), (.2, 1.4, 3.6)], 'cloth_red', (0, .4, 1))
            k.box(.2, w - .2, 0, 1.0, 0, .14, 'paint_blue')
            sx = w - 1.2
            vertical_sign(k, sx, 5.1, 10.0, 1.5, 'sign_white', '專業電器修理', .84, 'sign_red')
            k.box(sx - .012, sx + .232, .27, .5, 5.12, 9.98, 'sign_navy')
            light_box(k, sx, sx + .22, .1, 2.9, 10.05, 10.75, 'sign_lavender', 'frame_white')
            both_sides(k, sx, sx + .22, 1.5, 10.4, '中古電器', 'hei', .5, 'sign_red')
            light_box(k, sx, sx + .22, .2, 2.6, 4.15, 4.95, 'sign_blue', 'frame_white')
            both_sides(k, sx, sx + .22, 1.4, 4.55, '液晶電視', 'hei', .48, 'sign_yellow')
            k.box(w + .1, w + .75, .5, .58, .3, 2.9, 'cloth_red')
            k.vtext('大小家電回收', 'hei', .36, (w + .42, .595, 2.62), FRONT, 'cloth_white', 1.15)
            k.box(w - .75, w + .05, .5, .58, .3, 2.9, 'cloth_blue')
            for i, t in enumerate(('電腦', '電視', '冷氣', '洗衣機', '電冰箱')):
                k.text(t, 'hei', .3 if len(t) == 2 else .24, (w - .35, .595, 2.6 - i * .5), FRONT, 'cloth_white')
            k.box(.1, .6, .5, .58, .3, 2.9, 'cloth_yellow')
            k.vtext('冷氣安裝', 'hei', .36, (.35, .595, 2.5), FRONT, 'cloth_red', 1.25)
        west_shop(k, 3)
        with facade(k, hall_at(0, 12.6), hall_at(0, 7.0)) as w:
            for y in (.3, 1.6):
                k.tube((3.4, y, 0), (3.4, y, 10.6), .05, 'steel', 6)
            vertical_sign(k, 3.3, 5.4, 10.9, 1.35, 'sign_navy', '龍谷寵物水族館', .74, 'sign_white')
            light_box(k, 3.3, 3.52, .1, 2.9, 4.1, 5.25, 'sign_blue', 'frame_white')
            both_sides(k, 3.3, 3.52, 1.5, 4.68, '水族館', 'kai', .8, 'sign_white')


def west_shop(k, floors):
    """大棚西邊的街屋，到模型邊界為止。"""
    from street import generic_row
    with facade(k, hall_at(0, 12.5), hall_at(0, 7.0)) as w:
        generic_row(k, w, floors, 733, 9)


def sw_2016(k):
    from y2016 import appliance_front, carver_and_paint
    with k.part('y16'):
        with facade(k, P1, P0) as ln:
            k.box(1.2, ln, .02, .06, 2.5, 3.6, 'cloth_ice')
            for i, (x, r) in enumerate(((1.6, .28), (2.1, .36), (2.7, .3), (3.2, .34))):
                k.disc((x, .07, 2.95 + .1 * (i % 2)), r, 'cloth_white', (0, 1, 0), 16)
        k.tube((-24.9, 4.0, .06), (-24.9, 4.0, .38), .15, 'cloth_pink', 14, True, .19)
        with hall_front(k) as w:
            appliance_front(k, w)
        with facade(k, hall_at(0, 13.2), hall_at(0, 7.0)):
            k.m = k.m @ __import__('mathutils').Matrix.Translation((6.2, 0, 0))
            carver_and_paint(k)
        west_shop(k, 2)


PAINT = (-21.9, -6.7), (-22.0, 1.6), (-28.4, 3.7), (-26.6, -5.1)  # 油漆行四角：東南、東北、西北、西南


def sw_2024(k):
    """小屋後面新蓋了油漆行，舊大棚還在它背後，門面改成燒烤店；再後面是包鷹架的樓。"""
    from cars import car
    from y2009 import pot_plant
    with k.part('y24'):
        with facade(k, P1, P0) as ln:
            k.box(.95, ln + .1, .03, .1, 2.35, 3.62, 'cloth_white')
            rnd = random.Random(3)
            for i in range(9):
                k.blob((1.2 + i * .33, .08, 2.55 + rnd.uniform(0, .9)), rnd.uniform(.1, .2), rnd.choice(['cloth_ice', 'cloth_ice', 'paint_peel']), 5600 + i, .8, .2)
            for x, t in ((1.6, '泉'), (2.15, '松')):
                k.text(t, 'kaib', .42, (x, .3, 3.0), FRONT, 'paint_rust')
        paint_house(k)
        paint_signs(k)
        grill_shop(k)
        canopy_shop(k)
        for i, (x, y, r) in enumerate(((-20.3, 2.2, .42), (-20.7, 2.8, .5), (-21.1, 3.35, .46))):
            pot_plant(k, x, y, .02, r, 'leaf' if i % 2 else 'leaf_gold', 187 + i)
        with k.at(-23.7, 4.75, .02, -108):
            car(k, 'car_slate', 'suv')
        scaffold(k)
        # 白色階梯狀的樓
        x0, x1 = -43.6, -40.6
        for y0, y1, z in ((2.6, 6.6, 22.8), (6.6, 8.6, 20.0), (8.6, 10.6, 15.5)):
            k.box(x0, x1, y0, y1, 0, z, 'plaster_white')
        for z in (17.0, 19.6):
            k.box(x1, x1 + .02, 4.9, 6.0, z, z + 1.5, 'glass_lit_a')


def paint_house(k):
    """米黃橫板的油漆行：二樓蓋在小屋上方，一樓朝馬路敞開。"""
    se, ne, nw, sw = PAINT
    lo, eave, top = 3.4, 7.95, 8.9
    mid = lambda p, q: ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    e, w = mid(se, ne), mid(sw, nw)
    with facade(k, ne, se) as ln:
        r = ln / 2
        k.face([(0, 0, lo), (ln, 0, lo), (ln, 0, eave), (r, 0, top), (0, 0, eave)], 'panel_cream', (0, 1, 0))
        for i in range(1, 12):
            z = lo + i * .45
            cut = max(0, (z - eave) / (top - eave) * r)
            k.box(cut, ln - cut, 0, .004, z, z + .02, 'panel_line')
        k.box(r - .06, r + .06, 0, .06, lo, top - .06, 'trim_slate')
        for x in (0, ln - .1):
            k.box(x, x + .1, 0, .07, lo, eave, 'trim_slate')
        k.box(0, ln, 0, .07, lo - .1, lo + .04, 'trim_slate')
        # 轉角邊生鏽的鐵梯架
        lattice(k, .75, .3, 3.3, 7.1, .38, 'rust', .55)
    with facade(k, se, sw) as ln:
        k.wall(0, ln, 0, eave, 0, [(3.25, 4.5, 6.05, 7.35)], 'panel_cream', .12)
        k.window(3.25, 4.5, 6.05, 7.35, -.08, 'frame_dark', 'glass_lit_a', 2, ())
        for i in range(1, 17):
            k.box(0, ln, 0, .004, i * .45, i * .45 + .02, 'panel_line')
        k.box(2.4, 3.3, .05, .5, 6.8, 7.75, 'frame_dark')
        for i in range(5):
            k.box(2.46, 3.24, .5, .52, 6.88 + i * .17, 7.0 + i * .17, 'frame_white')
    k.face([(*sw, 0), (*nw, 0), (*nw, eave), (*w, top), (*sw, eave)], 'metal_grey', (-1, 0, 0))
    # 屋頂：靠馬路那側多挑出一截
    out = lambda p, q, d: (p[0] + (p[0] - q[0]) * d, p[1] + (p[1] - q[1]) * d)
    for a, b in ((out(ne, se, .04), out(nw, sw, .05)), (out(se, ne, .03), out(sw, nw, .03))):
        k.face([(*a, eave - .02), (*b, eave - .02), (*w, top + .05), (*e, top + .05)], 'metal_grey', (0, 0, 1))
        k.tube((*a, eave), (*e, top + .06), .07, 'trim_slate', 5)
    with facade(k, nw, ne) as ln:
        k.wall(0, ln, lo, eave, 0, [(.95, 3.4, 5.45, 7.15)], 'plaster_olive', .12)
        k.box(.95, 3.4, -.13, -.1, 5.45, 7.15, 'glass_lit_b')
        for x in (.95, 1.75, 2.57, 3.35):
            k.box(x, x + .05, -.1, -.05, 5.45, 7.15, 'frame_dark')
        k.box(0, ln, 0, .06, lo - .12, lo + .05, 'trim_slate')
        k.box(.62, .7, 0, .03, lo, eave, 'trim_slate')
        k.box(-.05, ln + .1, .0, .42, eave - .12, eave + .02, 'trim_slate')
        k.box(-1.9, .1, -.5, .3, eave - .22, eave + .04, 'frame_dark')
        # 一樓：柱子、深色裡間、疊成牆的油漆桶
        k.box(.1, ln, -2.9, -2.8, 0, lo, 'interior')
        k.box(0, ln, -2.9, 0, lo - .06, lo, 'ceiling')
        k.box(-.1, ln + .1, -2.9, .7, 0, .08, 'slab')
        for x in (1.75, ln - .3):
            k.box(x, x + .38, -.42, -.02, .08, lo, 'concrete_light')
        rnd = random.Random(9)
        for i in range(40):
            x, r = 3.55 + (i % 8) * .34, i // 8
            k.tube((x, -.75 - .06 * r, .08 + r * .41), (x, -.75 - .06 * r, .47 + r * .41), .16, rnd.choice(['cloth_white', 'paint_blue', 'cloth_red', 'cloth_green', 'cloth_blue', 'sign_teal']), 10, True)


def paint_signs(k):
    """油漆行門口的直招和圓牌。電話不放。"""
    with k.at(-21.6, 2.45):
        light_box(k, -.13, .13, -.62, .62, 3.7, 7.65, 'sign_white', 'cloth_red')
        k.box(-.14, .14, .5, .64, 3.7, 7.65, 'cloth_red')
        for i, ch in enumerate('品牌油漆行'):
            both_sides(k, -.13, .13, -.02, 6.55 - i * .58, ch, 'heib', .52, 'sign_red')
        for s in (-1, 1):
            for i in range(6):
                t = i * math.pi / 3
                k.disc((s * .145, -.02 + .13 * math.cos(t), 7.2 + .13 * math.sin(t)), .07, 'sign_red', (s, 0, 0), 6)
            k.disc((s * .2, -.2, 3.05), .52, 'sign_navy', (s, 0, 0), 24)
            k.disc((s * .205, -.2, 3.05), .47, 'sign_white', (s, 0, 0), 24)
            k.disc((s * .21, -.2, 3.05), .44, 'sign_navy', (s, 0, 0), 24)
            for j, w in enumerate((.5, .66, .5)):
                k.box(s * .212, s * .216, -.2 - w / 2, -.2 + w / 2, 3.18 - j * .19, 3.28 - j * .19, 'sign_yellow' if j else 'sign_white')
        k.tube((0, .1, 2.5), (0, .1, 7.9), .05, 'steel', 7)
        k.tube((0, .1, 7.6), (-.9, .1, 7.9), .03, 'steel', 5)


def grill_shop(k):
    """舊大棚的門面：褐色牆、深色帆布棚和紙燈籠，牆角一支紅色油漆直招、一支黑色店招。"""
    with hall_front(k) as w:
        k.wall(0, w, 3.3, 8.2, 0, [], 'plaster_tan')
        k.box(0, w, -3.0, -2.9, 0, 3.3, 'interior')
        k.box(0, w, -3.0, 0, 0, .1, 'slab')
        k.box(-.1, w + .1, 0, .3, 8.05, 8.25, 'trim_slate')
        k.box(w - 5.4, w, 0, .75, 3.25, 3.42, 'concrete_light')
        k.box(w - 4.6, w - .8, 0, .02, 3.75, 4.1, 'sign_yellow')
        a, b = w - 6.6, w - 1.0
        prof = [(.05, 3.2), (.9, 3.12), (1.7, 2.8), (2.1, 2.45), (2.12, 2.2)]
        for (y0, z0), (y1, z1) in zip(prof, prof[1:]):
            for n in (1, -1):
                k.face([(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)], 'awning_char', (0, n * (z0 - z1), n * (y1 - y0)))
        k.face([(b, 0, 2.2)] + [(b, y, z) for y, z in prof], 'awning_char', (1, 0, 0))
        k.box(a, a + 2.6, 2.0, 2.05, .05, 2.4, 'awning_char')
        k.box(a, a + .05, 0, 2.05, .05, 3.1, 'awning_char')
        for i in range(4):
            x = a + 1.0 + i * .52
            k.tube((x, 2.16, 1.98), (x, 2.16, 2.3), .15, 'goods_white', 10, True)
            k.box(x - .03, x + .03, 2.31, 2.315, 2.04, 2.24, 'black')
        k.box(b - 1.4, b - .4, 1.95, 2.0, 1.85, 2.4, 'sign_cream')
        k.box(b - 1.2, b - .2, .4, 1.0, .1, 1.0, 'goods_dark')
        k.box(w - .78, w - .1, .3, .38, .35, 3.0, 'frame_white')
        k.box(w - .74, w - .14, .38, .39, .4, 2.95, 'sign_ink')
        antlers(k, w - .44, .395, 2.55, .2, FRONT)
        for i in range(4):
            k.box(w - .56, w - .32, .39, .396, 1.95 - i * .32, 2.13 - i * .32, 'goods_white')
    with hall_side(k, 0, 6):
        # 側牆下半的綠帆布、上半外掛的鐵架
        k.box(.7, 5.2, 0, .12, 0, 3.15, 'tarp_dark')
        k.box(.2, 5.4, 0, .5, 3.15, 3.3, 'trim_slate')
        for x in (1.75, 2.45, 3.15):
            k.tube((x, .35, 3.6), (x, .35, 8.7), .035, 'beam', 5)
        for i in range(7):
            z = 3.8 + i * .75
            k.tube((1.75, .35, z), (3.15, .35, z), .025, 'beam', 4)
        for p, q in (((1.75, 5.3), (3.15, 6.8)), ((3.15, 5.3), (1.75, 6.8)), ((1.75, 3.8), (3.15, 5.3)), ((3.15, 3.8), (1.75, 5.3))):
            k.tube((p[0], .35, p[1]), (q[0], .35, q[1]), .02, 'beam', 4)
        # 虹牌油漆：上紅下黃，斜弧分界。電話不放
        a, b, y, z0, z1 = .1, 1.68, .45, 4.25, 10.5
        k.box(a, b, y - .22, y, z0, z1, 'sign_red')
        for x in (a - .04, b):
            k.box(x, x + .04, y - .24, y + .02, z0, z1 + .04, 'frame_dark')
        k.box(a, b, y - .24, y + .02, z1, z1 + .04, 'frame_dark')
        curve = [(b + (a - b) * t, 5.5 + 1.35 * t ** 1.6) for t in [i / 8 for i in range(9)]]
        k.face([(b, y + .004, z0), (a, y + .004, z0)] + [(x, y + .004, z) for x, z in curve[::-1]], 'sign_yellow', (0, 1, 0))
        c = (a + b) / 2
        k.text('RAINBOW', 'heib', .24, (c, y + .01, 10.1), FRONT, 'sign_white')
        for i, ch in enumerate('虹牌油漆'):
            k.text(ch, 'heib', .78, (c, y + .01, 9.35 - i * .92), FRONT, 'sign_white')
        k.text('品牌油漆行', 'heib', .25, (c, y + .01, 5.05), FRONT, 'cloth_red')
        for z in (4.75, 4.5):
            k.box(a + .2, b - .2, y + .004, y + .008, z, z + .07, 'cloth_red')
        lattice(k, .9, .2, 3.3, 4.3, .5)
        # 黑底店招，只看得清「日常」
        a, b, y, z0, z1 = -1.15, -.2, .1, 4.8, 8.9
        k.box(a, b, y - .2, y, z0, z1, 'sign_ink')
        k.box(a - .06, a, y - .22, y + .02, z0, z1, 'awning_cream')
        antlers(k, (a + b) / 2, y + .01, 8.2, .3, FRONT)
        for ch, z in (('日', 6.35), ('常', 5.75)):
            k.text(ch, 'heib', .42, ((a + b) / 2, y + .01, z), FRONT, 'sign_white')


def antlers(k, x, y, z, s, u):
    """店招上的紅色鹿角圖案。"""
    for d in (-1, 1):
        for p in ([(0, -.5), (.35, .1), (.8, .55)], [(.35, .1), (.45, .8)], [(.55, .3), (1.0, .2)]):
            k.path([(x + d * a * s, y, z + b * s) for a, b in p], s * .1, 'sign_red', 4)
    k.disc((x, y + .004, z - .45 * s), s * .3, 'sign_red', (0, 1, 0), 10)


def canopy_shop(k):
    """再往西：白浪板橫楣、綠邊、紅柱子的店面，到模型邊界為止。"""
    with facade(k, hall_at(0, 12.5), hall_at(0, 7.0)) as w:
        k.box(0, w, -7, -3, 0, 6.4, 'plaster_white')
        k.box(0, w, -3.02, -2.98, 0, 4.0, 'interior')
        k.box(0, w, -3, 0, 0, .1, 'slab')
        for y in (0, .9):
            k.box(0, w, y, y + .05, 4.3, 5.9, 'metal_shed')
        k.box(-.05, w + .05, 0, 1.0, 5.9, 5.98, 'awning_maroon')
        k.box(-.05, w + .05, .85, 1.05, 4.2, 4.42, 'cloth_green')
        k.box(0, w, -3, .9, 4.18, 4.24, 'ceiling')
        for x in (.9, 2.7):
            k.box(x, x + .42, .3, .7, .1, 4.2, 'cloth_red')
        k.tube((w - .6, .3, 0), (w - .6, .3, 4.2), .12, 'paint_rust', 8)
        for x in (w - .3, w - 1.6):
            k.tube((x, 1.0, 4.4), (x - 1.1, .5, 7.0), .04, 'frame_dark', 5)
        light_box(k, 1.2, 1.4, 1.1, 2.7, 4.5, 5.6, 'sign_cream', 'frame_white')


def scaffold(k):
    x0, x1, y0, y1, top = -43.4, -39.4, -5.8, 2.2, 20.0
    k.box(x0, x1 - .8, y0 + .4, y1 - .3, 0, top - 1.2, 'net_tan', 'b')
    for i in range(9):
        y = y0 + (y1 - y0) * i / 8
        k.tube((x1, y, 0), (x1, y, top + .3 * (i % 2)), .035, 'steel', 5)
    for i in range(11):
        z = 1.8 * i + 1
        k.tube((x1, y0, z), (x1, y1, z), .03, 'steel', 5)
        if i % 2:
            k.box(x1 - .8, x1, y0, y1, z - .04, z, 'wood_post')
