"""慈生街西側：三個年代變最多的一段。2009 是鐵架屋和瓦房，2016 拆成瓦礫地，2024 蓋了新樓。
位置由街景幾個站位的視線交會算出，高度從路面起算；都是照片推估，不是實測。"""
import math
import random

from cars import car
from corners import facade, lattice, stains, wavy
from home import EAST, FRONT, WEST, ac_unit, bicycle, light_box
from lane import bar, ivy, leaf_quad, mesh, scallops, tuft
from mathutils import Vector
from street import RECT, clip, scooter


def along(s, back=0.0):
    """西側建築線：s 是從深灰樓東北角往南的距離，back 是往裡退多少。"""
    return -20.88 - .136 * s - .991 * back, -19.04 - .991 * s + .136 * back


GARAGE = ((-19.42, -9.95), (-20.32, -18.22))
FRAME = along(.52), along(7.7)
FIVE = along(0), along(7.85)
THREE = along(7.9), along(19.0)
HOUSE = ((-24.6, -26.4), (-26.9, -39.6))  # 瓦房簷線
FENCE = (-24.0, -40.6)
FLOOR = .35  # 這一側的地坪比馬路高一截


def build(k):
    with k.part('city'):
        garage(k)
        cement_block(k)
        far_houses(k)
    with k.part('y09_16'):
        garage_front(k)
        tile_house(k)
        tin_fence(k)
    with k.part('y09'):
        garage_2009(k)
        frame_shed(k)
        garden_2009(k)
        cars_2009(k)
    with k.part('y16'):
        garage_2016(k)
        rubble_2016(k)
        cars_2016(k)
    with k.part('y24'):
        brick_front(k)
        five_storey(k)
        three_storey(k)
        cars_2024(k)


# ---- 植物和小零件 ----
def hedge(k, x0, x1, y0, y1, z0, z1, seed, mats=('leaf_a', 'leaf_b', 'leaf_b'), size=.075, density=95):
    """修成方形的樹籬：深色方塊外面密密一層葉子。"""
    rnd = random.Random(seed)
    k.box(x0 + .04, x1 - .04, y0 + .04, y1 - .04, z0, z1 - .04, 'leaf_shade', 'b')
    faces = (((x0, x1), (y1, y1), (z0, z1), (0, 1, 0)), ((x0, x1), (y0, y0), (z0, z1), (0, -1, 0)), ((x0, x0), (y0, y1), (z0, z1), (-1, 0, 0)), ((x1, x1), (y0, y1), (z0, z1), (1, 0, 0)), ((x0, x1), (y0, y1), (z1, z1), (0, 0, 1)))
    for xs, ys, zs, n in faces:
        dims = sorted((xs[1] - xs[0], ys[1] - ys[0], zs[1] - zs[0]))
        for _ in range(int(dims[1] * dims[2] * density)):
            p = Vector((rnd.uniform(*xs), rnd.uniform(*ys), rnd.uniform(*zs)))
            leaf_quad(k, p - Vector(n) * .03, Vector(n), size * rnd.uniform(.7, 1.3), rnd.choice(mats), rnd)


def crown(k, c, r, seed, count, size=.2, squash=.8, mats=('leaf_a', 'leaf_b', 'leaf_b')):
    """樹冠：幾顆疊起來的深色團塊，外面撒葉片。"""
    rnd = random.Random(seed)
    lumps = [(Vector(c), r)] + [(Vector(c) + Vector((rnd.uniform(-.7, .7) * r, rnd.uniform(-.7, .7) * r, rnd.uniform(-.3, .4) * r)), r * rnd.uniform(.5, .7)) for _ in range(4)]
    for i, (p, q) in enumerate(lumps):
        k.blob(p, q * .9, 'leaf_shade', seed * 7 + i, squash, .4)
    for _ in range(count):
        p, q = rnd.choice(lumps)
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        leaf_quad(k, p + Vector((d.x, d.y, d.z * squash)) * q * rnd.uniform(.82, 1.08), d, size * rnd.uniform(.6, 1.2), rnd.choice(mats), rnd)


def umbrella(k, x, y, z, h, seed, n, r=.4, reach=.7, mats=('leaf_a', 'leaf_a', 'leaf_c')):
    """木瓜、馬拉巴栗那種：細莖頂上攤開一圈掌狀葉。"""
    rnd = random.Random(seed)
    k.tube((x, y, z), (x + .06, y + .04, z + h), .03, 'bark', 6)
    for i in range(n):
        a, f = i * 2.4 + rnd.uniform(-.3, .3), rnd.uniform(.45, 1)
        t = Vector((x + math.cos(a) * reach * f, y + math.sin(a) * reach * f, z + h * rnd.uniform(.72, 1.12)))
        k.tube((x + .05, y + .03, z + h * .93), t, .009, 'leaf', 3)
        m = rnd.choice(mats)
        for j in range(7):
            b = a + (j - 3) * .62
            tip = lambda q, off: t + Vector((math.cos(b + off) * r * q, math.sin(b + off) * r * q, -r * .32 * q * q))
            k.face([t, tip(.6, -.2), tip(1, 0), tip(.6, .2)], m, (0, 0, 1))


def blades(k, rnd, x, y, z, n, size, w=.03, mats=('leaf_a', 'leaf_b', 'leaf_c')):
    """劍形長葉，一叢往外彎。"""
    for _ in range(n):
        a, s, up = rnd.uniform(0, 6.28), size * rnd.uniform(.6, 1.1), rnd.uniform(.45, .98)
        c, d = math.cos(a), math.sin(a)
        far = 1.25 - up
        p, q, t = [Vector((x + c * s * f, y + d * s * f, z + s * h)) for f, h in ((.04, 0), (.12 + .35 * far, up * .75), (.3 + .8 * far, up * .72))]
        e = Vector((-d, c, 0)) * w
        m = rnd.choice(mats)
        k.face([p + e, p - e, q - e, q + e], m, (c, d, .5))
        k.face([q + e, q - e, t], m, (c * .3, d * .3, 1))


def lathe(k, x, y, prof, mat, n=20):
    vs = [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z) for r, z in prof for i in range(n)]
    k.solid(vs, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(prof) - 1) for i in range(n)], mat)


def palm(k, x, y, h):
    """檳榔樹：細直的幹，頂上一圈下垂的羽葉。"""
    k.tube((x, y, 0), (x, y, h), .09, 'bark_pale', 7)
    for i in range(9):
        a, e = i * 2.4, .5 + .5 * (i % 3) / 2
        c, d = math.cos(a), math.sin(a)
        pts = [Vector((x + c * r, y + d * r, h + z)) for r, z in ((0, 0), (.5, .55 * e), (1.0, .55 * e), (1.5, .15 * e - .2))]
        for p, q in zip(pts, pts[1:]):
            for s in (-1, 1):
                w = Vector((-d * s, c * s, -.45)) * .3
                k.face([p, q, q + w * .8, p + w], 'leaf_b', (0, 0, 1))


def drum(k, x, y, z, r, h, legs=.7):
    """不鏽鋼水塔：桶身一圈圈凸箍，站在鐵腳架上。"""
    for s in (1, -1):
        for t in (1, -1):
            k.tube((x + s * r * .8, y + t * r * .8, z - legs), (x + s * r * .55, y + t * r * .55, z + .02), .025, 'steel', 5)
    prof = [(r * .55, z), (r * .93, z + .05)]
    for i in range(5):
        a, b = z + .05 + (h - .2) * i / 5, z + .05 + (h - .2) * (i + 1) / 5
        prof += [(r * .97, a + .02), (r, a + .06), (r, b - .06), (r * .97, b - .01)]
    lathe(k, x, y, prof + [(r * .9, z + h - .1), (r * .3, z + h), (.01, z + h)], 'steel')


def apron(k, x0, x1, out, z=FLOOR, mat='slab'):
    """門口斜下馬路的水泥坡。"""
    k.face([(x0, 0, z), (x1, 0, z), (x1, out, .03), (x0, out, .03)], mat, (0, z, out))
    for x, n in ((x0, -1), (x1, 1)):
        k.face([(x, 0, 0), (x, 0, z), (x, out, .03), (x, out, 0)], mat, (n, 0, 0))


# ---- 轉角進來第一間：矮鐵皮屋。2024 年把前面一截改成紅磚平頂 ----
W0, W1, PEAK, RIDGE, EAVE, CUT, BACK = .4, 8.2, 4.66, 4.72, 3.02, -2.4, -8.6


def garage_body(k, y0, y1):
    for x, n in ((W0, -1), (W1, 1)):
        k.face([(x, y0, 0), (x, y1, 0), (x, y1, EAVE), (x, y0, EAVE)], 'metal_sand', (n, 0, 0))
    for x, n in ((W0 - .2, -1), (W1 + .2, 1)):
        k.face([(x, y0 + .14, EAVE - .07), (x, y1, EAVE - .07), (PEAK, y1, RIDGE + .03), (PEAK, y0 + .14, RIDGE + .03)], 'awning_dust', (n * .35, 0, 1))
        bar(k, (x, y0 + .1, EAVE - .1), (PEAK, y0 + .1, RIDGE - .03), .1, .2, 'awning_dust')
    k.tube((PEAK, y0 + .14, RIDGE + .05), (PEAK, y1, RIDGE + .05), .06, 'awning_dust', 6)


def garage(k):
    with facade(k, *GARAGE):
        garage_body(k, CUT, BACK)
        for y, n in ((CUT, 1), (BACK, -1)):
            k.face([(W0, y, 0), (W1, y, 0), (W1, y, EAVE), (PEAK, y, RIDGE), (W0, y, EAVE)], 'metal_sand', (0, n, 0))
        # 車庫背後靠北的矮鐵皮棚
        k.box(-3.2, 2.6, -7.5, -3.3, 0, 4.9, 'metal_sand')
        k.box(-3.3, 2.7, -7.6, -3.05, 4.9, 5.05, 'awning_dust')
        ac_unit(k, -2.9, -4.2, 5.05)


def garage_front(k):
    """2009、2016 的正面：三角形山牆、捲門、旁邊一扇花玻璃門。"""
    with facade(k, *GARAGE):
        garage_body(k, 0, CUT)
        k.wall(W0, W1, 0, EAVE, 0, [(3.17, 5.9, FLOOR, 2.83)], 'metal_sand', .1)
        k.face([(W0, 0, EAVE), (W1, 0, EAVE), (PEAK, 0, RIDGE)], 'metal_sand', (0, 1, 0))
        for a, b in ((W0, 3.07), (6.0, W1)):
            k.box(a, b, 0, .04, 0, 1.22, 'concrete_light')
        for x in (3.07, 5.9):
            k.box(x, x + .1, -.08, .06, FLOOR, 2.92, 'awning_dust')
        k.box(3.07, 6.0, -.08, .06, 2.83, 2.92, 'awning_dust')
        apron(k, 3.0, 6.05, 1.1)
        k.box(1.2, 2.2, .02, .1, .3, 2.72, 'frame_white')
        k.box(1.28, 2.12, .1, .106, .38, 2.64, 'glass_smoke')
        for f in (.21, .14, .07):
            k.path([(1.7 + f * math.cos(math.pi * i / 10), .11, 2.08 + f * 1.1 * math.sin(math.pi * i / 10)) for i in range(11)], .006, 'frame_beige', 3)
        for x in (1.36, 1.49, 1.7, 1.91, 2.04):
            k.tube((x, .11, .5), (x, .11, 2.08), .005, 'frame_beige', 3)
        k.box(1.36, 2.04, .1, .112, 2.07, 2.085, 'frame_beige')


def lattice_door(k, x0, x1, z0, z1):
    k.box(x0, x1, -.4, -.36, z0, z1, 'interior')
    n = 4
    w = (x1 - x0) / n
    for i in range(n):
        a, b = x0 + i * w, x0 + (i + 1) * w
        k.box(a, a + .05, -.36, -.3, z0, z1, 'frame_bronze')
        k.box(a, b, -.36, -.3, z0, z0 + .1, 'frame_bronze')
        if i in (1, 2):
            mesh(k, a + .05, b, z0 + .1, z1, -.31, .12)


def garage_2009(k):
    with facade(k, *GARAGE):
        k.box(3.17, 5.9, -.1, -.05, 1.12, 2.83, 'shutter_slate')
        k.box(3.17, 5.9, -.11, -.03, 1.06, 1.14, 'steel')
        lattice_door(k, 3.17, 5.9, FLOOR, 1.7)


def garage_2016(k):
    """平國資訊：綠白波浪棚、黃底招牌、伸到街上的二手電腦。"""
    with facade(k, *GARAGE):
        k.box(3.17, 5.9, -.1, -.05, FLOOR, 2.83, 'shutter_slate')
        # 圓弧的綠棚面，下面一片米色簾子
        a, b, lo, hi = 2.72, 6.7, 2.92, 3.24
        prof = [(.03, 3.84), (.3, 3.84), (.58, 3.74), (.8, 3.52), (.9, hi)]
        n = 14
        for (y0, z0), (y1, z1) in zip(prof, prof[1:]):
            for i in range(n):
                x0, x1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
                sag = lambda x: -.045 * abs(math.sin((x - a) * math.pi / (b - a) * n / 2)) if y0 > .1 else 0
                k.face([(x0, y0, z0 + sag(x0)), (x1, y0, z0 + sag(x1)), (x1, y1, z1 + sag(x1)), (x0, y1, z1 + sag(x0))], 'awning_grass', (0, z0 - z1, y1 - y0))
        for x, m in ((a, -1), (b, 1)):
            k.face([(x, y, z) for y, z in prof] + [(x, .9, lo), (x, .03, 3.0)], 'awning_dirty', (m, 0, 0))
        k.box(a, b, .892, .905, lo, hi, 'awning_dirty')
        scallops(k, a, b, .906, lo, .24, 'awning_dirty', 'awning_grass')
        for x, ch in zip((5.44, 4.98, 4.53, 4.07), '平國資訊'):
            k.text(ch, 'kaib', .25, (x, .91, 3.07), FRONT, 'cloth_red')
        # 黃底招牌
        k.box(2.11, 3.13, .05, .1, 1.38, 2.94, 'frame_white')
        k.box(2.14, 3.1, .1, .106, 1.41, 2.52, 'sign_yellow')
        k.box(2.14, 3.1, .1, .106, 2.52, 2.91, 'sign_navy')
        k.text('快速修理', 'heib', .225, (2.62, .112, 2.715), FRONT, 'sign_yellow')
        for i, (no, t) in enumerate(zip('一二三四', ('電腦主機', '電腦螢幕', '液晶電視', '大小筆電'))):
            x, ink = 2.98 - i * .24, 'sign_navy' if i % 2 else 'teal_dark'
            k.text(no, 'heib', .1, (x, .112, 2.44), FRONT, ink)
            k.vtext(t, 'heib', .195, (x, .112, 2.22), FRONT, ink, 1.12)
        # 電表、雨水管
        k.box(7.38, 7.7, .02, .17, 2.07, 2.38, 'post_navy')
        k.disc((7.6, .18, 2.22), .1, 'glass_lit_b', (0, 1, 0), 14)
        k.path([(7.62, .05, 2.38), (7.5, .05, 2.75), (7.6, .05, 3.05)], .012, 'black', 4)
        k.path([(7.6, .05, 2.05), (7.75, .05, 1.2)], .012, 'black', 4)
        # 黑鐵格塔撐出去的兩塊牌
        lattice(k, .97, .3, 0, 7.1, .36)
        t = 1.24
        for z0, z1, c in ((5.75, 6.9, 'sign_brick'), (4.58, 5.66, 'sign_green')):
            light_box(k, t - .13, t + .13, .52, 2.92, z0, z1, c, 'frame_white')
        for x, u in ((t - .155, WEST), (t + .155, EAST)):
            k.text('二手電腦', 'heib', .52, (x, 1.72, 6.49), u, 'sign_white')
            k.text('液晶螢幕', 'hei', .34, (x, 1.72, 6.01), u, 'sign_white')
            k.text('快速修理', 'hei', .3, (x, 1.72, 5.43), u, 'sign_white')
            k.text('液晶電視', 'heib', .5, (x, 1.72, 4.97), u, 'sign_cream')
        for z in (6.95, 5.71, 4.55):
            bar(k, (t, .3, z), (t, 2.9, z), .05, .05, 'beam')
        bar(k, (3.2, -1.2, 3.95), (1.0, .3, 6.4), .05, .05, 'beam')
        bar(k, (1.9, -1.9, 3.6), (1.0, .3, 5.3), .05, .05, 'rust')
        drum(k, 1.22, -1.7, 4.55, .46, 1.55, .9)
        crown(k, (6.0, .75, .98), .5, 716, 1300, .09, 1.75)
        hedge(k, -.95, .1, .9, 1.6, 0, 1.15, 717)
        umbrella(k, 7.85, .55, 0, 1.25, 78, 10, .36, .45)
        umbrella(k, 7.2, .8, 0, .75, 79, 8, .32, .42)
        rnd = random.Random(80)
        for i in range(8):
            tuft(k, rnd, rnd.uniform(1.2, 2.9), rnd.uniform(.2, .6), 0, rnd.uniform(.25, .6), 9, ('leaf_a', 'leaf_c', 'grass'))


def brick_front(k):
    """2024 前半截改成紅色細橫磚的平頂，門前有鐵櫃和花木。門牌與電話不放。"""
    with facade(k, *GARAGE):
        a, b, x0, x1, top = 2.65, 5.4, -.1, 8.18, 3.5
        k.wall(x0, x1, 0, top, .02, [(a, b, FLOOR - .08, 2.8)], 'brick_thin', .2)
        for x, n in ((x0, -1), (x1, 1)):
            k.face([(x, .02, 0), (x, CUT, 0), (x, CUT, top), (x, .02, top)], 'brick_thin', (n, 0, 0))
        for x in (x0, a - .14, b + .23, x1 - .1):
            k.box(x, x + .1, .02, .06, 0, top, 'trim_brick')
        k.box(a - .14, b + .33, .02, .06, 2.84, 2.93, 'trim_brick')
        # 封起來的舊門框
        for p, q, c, e in ((.28, 1.55, 2.28, 2.35), (.28, .35, .62, 2.35), (1.48, 1.55, .62, 2.35), (.5, .56, .62, 2.28)):
            k.box(p, q, .02, .05, c, e, 'trim_brick')
        # 平頂和米白收邊
        k.box(-.35, 8.5, CUT - .3, .4, top, top + .03, 'metal_white')
        k.box(-.35, 8.5, .36, .42, top - .01, top + .17, 'awning_cream')
        for x in (-.35, 8.46):
            k.box(x, x + .04, CUT - .3, .4, top, top + .17, 'awning_cream')
        # 漆成綠色的牆腳
        for p, q in ((x0, a - .14), (b + .33, x1)):
            k.box(p, q, .02, .06, 0, .6, 'paint_lime')
            k.box(p, q, .02, .08, .6, .68, 'trim_brick')
        # 落地門：上面三格氣窗、中間兩扇菱格、兩側毛玻璃
        z0, z1, zt = FLOOR - .08, 2.4, 2.8
        cuts = (a, 3.38, (a + b) / 2, 4.67, b)
        k.box(a, b, -.3, -.26, z0, zt, 'curtain_brown')
        for i, (p, q) in enumerate(zip(cuts, cuts[1:])):
            if i in (1, 2):
                mesh(k, p + .05, q - .05, z0 + .4, z1, -.15, .11)
            else:
                k.box(p, q, -.2, -.17, z0 + .4, z1, 'glass_frost')
            k.box(p, q, -.22, -.15, z0 + .04, z0 + .4, 'panel_bronze')
        k.box(a, b, -.2, -.17, z1 + .06, zt, 'glass_frost')
        for x in cuts:
            k.box(x - .035, x + .035, -.24, -.1, z0, z1 + .06, 'frame_bronze')
        for x in (a + .93, b - .93):
            k.box(x - .03, x + .03, -.24, -.1, z1, zt, 'frame_bronze')
        for z in (z0, z0 + .4, z1, zt - .05):
            k.box(a, b, -.24, -.1, z, z + .06, 'frame_bronze')
        k.box((a + b) / 2 - .03, (a + b) / 2 + .03, -.1, -.07, 1.15, 1.35, 'black')
        apron(k, a - .1, b + .2, .75, FLOOR - .08, 'concrete_light')
        # 灰鐵櫃與紅斜頂
        p, m, q, y = 5.6, 6.62, 7.66, 1.15
        k.box(p, q, .2, y, .08, 1.65, 'plaster_grey')
        for x in (p, m, q - .02):
            k.box(x, x + .02, y, y + .006, .08, 1.65, 'frame_dark')
        k.box(p, m, y, y + .006, 1.22, 1.235, 'frame_dark')
        k.text('請勿停停車', 'kaib', .235, ((p + m) / 2, y + .01, .96), FRONT, 'cloth_red')
        k.text('重貨出入', 'kaib', .22, (7.2, y + .01, 1.26), FRONT, 'cloth_red')
        k.text('謝謝您', 'kaib', .16, (7.08, y + .01, 1.03), FRONT, 'cloth_red')
        for x, z in ((5.85, 1.42), (6.1, 1.44), (5.9, .66), (6.1, .68), (7.15, .86), (7.35, .87)):
            k.box(x, x + .16, y + .004, y + .04, z, z + .03, 'steel')
            k.box(x, x + .05, y + .004, y + .05, z - .09, z, 'steel')
        for n in (1, -1):
            k.face([(5.45, .05, 2.3), (7.7, .05, 2.3), (7.85, 1.32, 2.02), (5.5, 1.32, 2.02)], 'awning_rose', (0, .2 * n, n))
        for x in (5.68, 6.4, 7.05, 7.58):
            for yy, z in ((.28, 2.24), (1.08, 2.06)):
                k.tube((x, yy, 1.65), (x, yy, z), .018, 'steel', 5)
        k.box(5.42, 5.58, .5, .95, 1.1, 1.55, 'cloth_ice')
        # 牆邊的馬拉巴栗
        for i, (x, y, h, n) in enumerate(((2.15, .45, .95, 9), (1.75, .7, .8, 9), (1.25, .5, .7, 8), (.55, .55, .75, 7), (.1, .8, .95, 7))):
            umbrella(k, x, y, 0, h, 2400 + i, n, .38, .5)
        # 雨水管
        k.path([(-.02, .45, top + .15), (-.02, .2, top - .1), (-.02, .16, top - .45), (-.02, .16, 0)], .055, 'pvc', 8)
        k.path([(x1 + .05, .45, top + .15), (x1 + .05, .2, top - .1), (x1 + .05, .12, top - .3)], .05, 'pvc', 8)
        paint_sign(k)


def paint_sign(k):
    """屋頂上油漆行的厚燈箱：白底灰字，上下各一塊紅三角，靠鐵格塔和兩支斜撐撐住。電話不放。"""
    x0, x1, a, b, z0, z1 = .3, .8, -.45, .6, 4.75, 8.4
    k.box(x0, x1, a, b, z0, z1, 'sign_white')
    lo, hi = z0 + .55, z0 + 1.3
    d = Vector((0, b - a, hi - lo)).normalized()
    for x, s in ((x0, -1), (x1, 1)):
        f = lambda y, z, lift=.004: (x + s * lift, y, z)
        n = (s, 0, 0)
        k.face([f(a, z0), f(b, z0), f(b, hi), f(a, lo)], 'sign_red', n)
        k.face([f(a, lo), f(b, hi), f(b, hi + .035), f(a, lo + .035)], 'sign_blue', n)
        k.face([f(a, z1), f(b, z1), f(b, z1 - .06), f(a, z1 - .5)], 'sign_red', n)
        u, v = d * s, Vector((0, -d.z, d.y))
        k.text('品牌油漆行', 'hei', .17, f(.02, z0 + .8, .008), u, 'sign_white', v)
        k.disc(f(.05, z1 - .62, .006), .16, 'sign_red', n, 18)
        for i in range(6):
            t = i * math.pi / 3
            k.disc(f(.05 + .085 * math.cos(t), z1 - .62 + .085 * math.sin(t), .009), .032, 'sign_white', n, 8)
        for i, ch in enumerate('九鼎油漆'):
            k.text(ch, 'kaib', .5, f(-.02, z1 - 1.06 - i * .47, .008), (0, s, 0), 'sign_ash')
    lattice(k, .6, -.95, 3.7, 8.35, .42)
    for y in (-.75, -.1):
        for x in (.4, .8):
            k.tube((x, y, 3.7), (x, y, z0), .022, 'beam', 5)
    for p, q in (((3.2, -.7, 3.75), (.78, -1.0, 8.1)), ((2.6, -.7, 3.75), (.75, -.95, 6.6)), ((2.12, -.85, 5.7), (.7, -.85, 5.75))):
        k.tube(p, q, .05, 'pole_steel', 8)


# ---- 遠一點、三個年代都在的房子 ----
def cement_block(k):
    """灰水泥四層樓，頂樓加蓋綠鐵皮往外挑。位置由 2009、2016 兩邊的視線交會。"""
    ne, west, south = (-32.4, -40.7), (-43.6, -38.3), (-34.2, -48.4)
    top, roof = 15.8, 18.4
    back = (west[0] + south[0] - ne[0], west[1] + south[1] - ne[1])
    k.prism(clip([ne, west, back, south], (RECT[0] + .3, 0, -99, 0)), 0, top, 'concrete_tower', 'concrete_dark')
    # 比較低的後段，掛著綠網
    far = (south[0] - 1.9, south[1] - 7.4)
    far_b = (back[0] - 1.9, back[1] - 7.4)
    k.prism(clip([south, back, far_b, far], (RECT[0] + .3, 0, -99, 0)), 0, 14.4, 'concrete_old', 'concrete_dark')
    with facade(k, west, ne) as ln:
        # 北面：靠街那頭一直排凹進去的陽台窗，其餘整面水泥
        for z in (1.0, 4.3, 7.6, 10.9):
            k.box(ln - 2.6, ln - .7, .0, .02, z + .45, z + 2.4, 'interior')
            k.box(ln - 2.5, ln - 1.0, .02, .04, z + .6, z + 2.0, 'glass_lit_a')
            for x in (ln - 2.5, ln - 1.77, ln - 1.05):
                k.box(x, x + .05, .04, .07, z + .6, z + 2.0, 'frame_dark')
            k.box(ln - 3.1, ln - .4, -.02, .5, z + 2.5, z + 2.65, 'concrete_dark')
        for z in (4.9, 8.2, 11.4):
            k.box(ln - 4.6, ln - 3.7, 0, .03, z + .3, z + 1.2, 'glass_lit_a')
        ac_unit(k, ln - 3.2, .02, 8.6)
        stains(k, 1.0, ln - .1, 14.9, .012, 52, 170, 3.4, ('stain_ash', 'stain_ash', 'stain_soot'), (.015, .085))
        tin_top(k, .3, ln + .75, .75, -3.0, top - .3, roof, (3.4, 8.6))
    with facade(k, ne, south) as ln:
        for z in (2.0, 5.55, 9.1, 12.6):
            for x in (3.3, 6.95):
                k.box(x, x + 1.3, 0, .03, z, z + 1.15, 'glass_lit_a')
                k.box(x + .62, x + .68, .02, .05, z, z + 1.15, 'frame_dark')
                k.box(x - .1, x + 1.4, 0, .07, z - .1, z, 'concrete_light')
        stains(k, .1, ln - .1, 14.9, .012, 51, 190, 3.4, ('stain_ash', 'stain_ash', 'stain_soot'), (.015, .085))
        for z in (3.9, 7.4, 11.0):
            stains(k, .1, ln - .1, z, .012, int(z * 7), 60, 1.5, ('stain_ash', 'stain_ash', 'stain_soot'), (.015, .085))
        k.box(6.1, 6.7, 0, .5, 0, 17.6, 'concrete_old')
        tin_top(k, -.75, 6.0, .75, -3.0, top - .3, roof, (2.4,))
    with facade(k, south, far) as ln:
        k.face([(1.2, .06, 1), (ln, .06, 1), (ln, .06, 14.9), (1.2, .06, 14.9)], 'net_green', (0, 1, 0))
        for i in range(6):
            k.tube((1.2, .1, 2 + i * 2.4), (ln, .1, 2 + i * 2.4), .03, 'steel', 5)


def tin_top(k, x0, x1, out, back, z0, z1, windows):
    k.box(x0, x1, back, out, z0, z1, 'metal_teal')
    for x in (x0, x1 - .12):
        k.box(x, x + .12, out - .05, out + .03, z0, z1, 'cloth_red')
    k.box(x0 - .1, x1 + .1, back - .1, out + .12, z1, z1 + .1, 'beam')
    for x in windows:
        k.window(x, x + 1.1, z0 + 1.2, z0 + 2.0, out + .04, 'frame_white', 'glass_lit_a', 2, ())


def far_houses(k):
    """瓦房後面露出來的幾棟：東面貼粉紅磁磚的四樓、紫磚三樓、白樓。深度看不到，用估的。"""
    ne, se, wn, ws = (-35.5, -18.9), (-36.7, -22.7), (-43.9, -15.6), (-43.9, -20.0)
    top = 14.1
    k.prism([ne, se, ws, wn], 0, top, 'plaster_sand', 'concrete_light')
    with facade(k, ne, se) as ln:
        k.box(0, ln, 0, .06, 0, top, 'tile_blush')
        for c in (4.7, 8.0, 11.3):
            grille(k, .15, ln - .1, c, c + 1.45, .06, .5)
    with facade(k, wn, ne) as ln:
        # 朝北的灰泥牆：X 從西端起，靠街那頭是花窗和冷氣
        grille(k, ln - 3.9, ln - 1.9, 8.6, 10.1, 0, .42)
        ac_unit(k, ln - 1.7, .04, 8.3)
        for x, z in ((.7, 11.3), (.7, 8.2), (.7, 5.0), (2.4, 11.3)):
            k.box(x, x + .9, 0, .03, z, z + 1.0, 'glass_lit_a')
            for i in range(5):
                k.box(x + i * .22, x + .025 + i * .22, .06, .09, z - .05, z + 1.05, 'frame_white')
        for i, (x, y) in enumerate(((1.0, -1.2), (2.3, -1.0), (3.4, -1.4), (6.3, -1.8))):
            k.tube((x, y, top), (x, y, top + 1.0), .48, 'steel' if i % 2 else 'pvc', 12, True)
        k.path([(4.6, -.6, top), (4.6, -.6, top + 1.7), (4.0, -.6, top + 1.7)], .025, 'steel', 4)
    with facade(k, (-37.4, -30.6), (-37.4, -36.2)) as ln:
        k.box(0, ln, -5.5, 0, 0, 7.6, 'tile_plum')
        k.box(.7, 1.9, 0, .04, 5.0, 6.4, 'glass_lit_a')
        k.box(2.8, ln + .2, 0, 1.0, 5.4, 7.0, 'plaster_white')
        for n in (1, -1):
            k.face([(-.2, .8, 7.7), (2.6, .8, 9.0), (2.6, -4, 9.0), (-.2, -4, 7.7)], 'beam', (-.3 * n, 0, n))
            k.face([(2.6, .8, 9.0), (4.7, .8, 8.2), (4.7, -4, 8.2), (2.6, -4, 9.0)], 'beam', (.3 * n, 0, n))
            k.face([(4.1, .9, 7.5), (ln + .1, .9, 7.5), (ln + .1, -.6, 8.1), (4.1, -.6, 8.1)], 'roof_brick', (0, .4 * n, n))
        for x, z in ((-.1, 7.8), (2.6, 9.0), (4.6, 8.2)):
            for y in (.7, -3.8):
                k.tube((x, y, 7.4), (x, y, z), .03, 'rail', 5)
    k.box(-43.6, -41.0, -39.4, -35.6, 0, 10.0, 'plaster_white', 'b')
    for x, y, h in ((-39.4, -38.2, 9.4), (-38.9, -37.4, 8.6)):
        palm(k, x, y, h)


def grille(k, a, b, c, e, y, out):
    """外凸的白鐵窗：直條、扇形花樣，上面一小片綠棚。"""
    k.box(a, b, y, y + .02, c, e, 'glass_lit_a')
    n = max(4, round((b - a) / .16))
    for i in range(n + 1):
        x = a + (b - a) * i / n
        k.box(x - .011, x + .011, y + out, y + out + .02, c, e, 'frame_white')
    for z in (c, c + (e - c) * .72, e):
        k.box(a, b, y + out - .01, y + out + .03, z - .025, z + .025, 'frame_white')
    for x in (a, b):
        for z in (c, e):
            k.box(x - .02, x + .02, y, y + out, z - .02, z + .02, 'frame_white')
    m = max(2, round((b - a) / .6))
    for i in range(m):
        x, w = a + (b - a) * (i + .5) / m, (b - a) / m
        for t in (.3, .55, .8, 1.05):
            k.tube((x, y + out + .02, c + (e - c) * .74), (x + w * .45 * math.cos(t * 1.57 + .35), y + out + .02, e - .05 * abs(math.cos(t * 1.57 + .35))), .012, 'frame_white', 3)
    for q in (1, -1):
        k.face([(a - .1, y, e + .22), (b + .1, y, e + .22), (b + .1, y + out + .15, e + .06), (a - .1, y + out + .15, e + .06)], 'awning_teal', (0, .16 * q, q))


def tin_fence(k):
    """瓦房再往南的白浪板圍牆：一面朝北，轉角之後順著街走。"""
    west, south = (-32.2, -41.95), (-25.6, -52.0)
    for a, b in ((west, FENCE), (FENCE, south)):
        with facade(k, a, b) as ln:
            k.box(0, ln, -.06, 0, 0, 3.05, 'metal_shed')
            k.box(-.05, ln + .05, -.1, .05, 3.05, 3.13, 'metal_white')


# ---- 瓦房 ----
KEPT = 6.6  # 2016 年只剩這個距離以南
EAVES, TOP, REAR = (0, 3.1), (-3.5, 4.65), (-7.0, 3.1)
HOUSE_POSTS = {
    'y09': ((.63, 'concrete_light'), (2.6, 'wood_post'), (4.61, 'concrete_light'), (5.33, 'concrete_light'), (7.9, 'wood_post'), (10.38, 'wood_dark'), (11.41, 'concrete_old'), (12.9, 'wood_post')),
    'y16': ((6.75, 'concrete_light'), (8.7, 'wood_post'), (11.25, 'wood_dark'), (12.1, 'concrete_old'), (13.3, 'wood_post')),
}


def tile_house(k):
    """灰瓦平房，簷下一排柱子，門口貼春聯。2016 年北半截已經拆掉。"""
    with facade(k, *HOUSE) as ln:
        for era, x0 in (('y09', -.1), ('y16', KEPT)):
            with k.part(era):
                n = round((ln + .3 - x0) / .3)
                for (y0, z0), (y1, z1) in ((EAVES, TOP), (TOP, REAR)):
                    wavy(k, (x0, y0, z0), (ln + .3, y0, z0), (x0, y1, z1), (ln + .3, y1, z1), n, .045, 'tile_roof')
                k.tube((x0, TOP[0], TOP[1] + .07), (ln + .3, TOP[0], TOP[1] + .07), .1, 'slate_dark', 8, True)
                for x, m in HOUSE_POSTS[era]:
                    k.box(x - .09, x + .09, -.45, -.27, 0, 3.1, m)
                bar(k, (x0, -.36, 3.0), (ln + .1, -.36, 3.0), .14, .16, 'wood_dark')
                k.face([(x0, -.04, 3.02), (ln, -.04, 3.02), (ln, -2.6, 4.12), (x0, -2.6, 4.12)], 'wood_dark', (0, .4, -1))
                k.box(x0, ln, -6.8, -.1, 0, .42, 'slab')
        y = -2.6
        k.box(8.0, ln, y - .15, y, .42, 3.95, 'brick')
        k.box(ln - .1, ln, -6.8, y, .42, 3.6, 'brick')
        k.box(12.2, 13.2, y, y + .05, 1.35, 2.5, 'door_teal')
        k.box(12.27, 13.13, y + .05, y + .06, 1.42, 2.43, 'interior')
        for i in range(7):
            k.box(12.3 + i * .125, 12.32 + i * .125, y + .06, y + .07, 1.42, 2.43, 'frame_beige')


def house_door_2009(k, y):
    """白框對開玻璃門，兩邊春聯、上面橫批。"""
    a, b = 9.43, 10.5
    k.box(a, b, y, y + .05, .45, 2.5, 'frame_white')
    for x in (a + .06, a + .59):
        for z0, z1 in ((1.1, 1.5), (1.55, 1.9), (1.95, 2.38)):
            k.box(x, x + .45, y + .05, y + .058, z0, z1, 'glass_lit_a')
        k.box(x, x + .45, y + .05, y + .058, .78, 1.02, 'goods_blue')
    for x in (a - .32, b + .1):
        k.box(x, x + .2, y, y + .012, .95, 2.35, 'red_paper')
    k.box(a - .1, b + .1, y, y + .012, 2.62, 2.85, 'red_paper')


# ---- 2009 ----
def frame_shed(k):
    """兩層的鐵架屋：樓下全開放停車堆雜物，樓上圍浪板，雙斜屋頂往街上挑出一公尺。"""
    with facade(k, *FRAME) as ln:
        d, lo, hi = 7.4, 2.95, 6.1
        front, ridge, rear = (1.0, 6.8), (-4.2, 8.25), (-7.9, 6.5)
        at = lambda y: front[1] + (ridge[1] - front[1]) * (front[0] - y) / (front[0] - ridge[0])
        k.face([(0, 0, lo - .05), (ln, 0, lo - .05), (ln, 0, hi), (0, 0, hi)], 'metal_zinc', (0, 1, 0))
        k.face([(0, -.25, hi - .1), (ln, -.25, hi - .1), (ln, -.25, at(-.25)), (0, -.25, at(-.25))], 'interior', (0, 1, 0))
        for x, n in ((0, -1), (ln, 1)):
            k.face([(x, 0, lo), (x, 0, at(0) - .1), (x, ridge[0], ridge[1] - .1), (x, -d, 6.6), (x, -d, lo)], 'metal_zinc' if n > 0 else 'metal_sand', (n, 0, 0))
            k.box(x - .03 if n < 0 else x, x if n < 0 else x + .03, -.36, .01, lo - .05, 6.6, 'metal_white')
        k.box(0, ln, -d, -d + .1, 0, lo, 'concrete_old')
        for p, q in ((front, ridge), (ridge, rear)):
            wavy(k, (-.45, *p), (ln + .45, *p), (-.45, *q), (ln + .45, *q), 20, .025, 'slate_dark')
            for x in (-.45, ln + .45):
                bar(k, (x, p[0], p[1] - .1), (x, q[0], q[1] - .1), .05, .18, 'beam')
        for i in range(6):
            x = ln * i / 5
            bar(k, (x, -.2, at(-.2) - .12), (x, front[0] - .05, front[1] - .12), .05, .1, 'beam')
        # 二樓底下一整排桁架
        for y in (-.1, -3.7, -d + .15):
            for z in (lo - .06, lo - .4):
                k.tube((0, y, z), (ln, y, z), .028, 'beam', 5)
            n = 14
            for i in range(n):
                a, b = ln * i / n, ln * (i + 1) / n
                k.tube((a, y, lo - (.06 if i % 2 else .4)), (b, y, lo - (.4 if i % 2 else .06)), .014, 'beam', 4)
            for x in (.1, 3.35, ln - .1):
                for s in (-1, 1):
                    k.box(x + s * .07 - .012, x + s * .07 + .012, y - .1, y + .1, 0, lo, 'pole_steel')
                k.box(x - .07, x + .07, y - .012, y + .012, 0, lo, 'pole_steel')
        k.box(0, ln, -d, 0, lo - .03, lo, 'beam')
        k.box(0, ln, -d, 0, 0, FLOOR, 'slab')
        apron(k, 0, ln, 1.3)
        k.box(3.27, 3.43, .001, .012, 1.55, 2.3, 'cloth_pink')
        # 北面的小窗：鐵花格，上面斜遮一片浪板
        y0, y1, z0, z1 = -3.2, -1.95, 4.5, 5.9
        k.box(-.03, 0, y0, y1, z0, z1, 'glass_lit_a')
        for i in range(6):
            y = y0 + (y1 - y0) * i / 5
            k.box(-.1, -.07, y - .012, y + .012, z0 - .05, z1 + .05, 'beam')
        for z in (z0, z0 + .45, z0 + .9, z1):
            k.box(-.1, -.07, y0, y1, z - .012, z + .012, 'beam')
        k.box(-.12, 0, y0 - .05, y1 + .05, z0 - .16, z0 - .06, 'plaster_grey')
        for n in (1, -1):
            k.face([(0, y0 - .5, z1 + .5), (0, y1 + .5, z1 + .5), (-.62, y1 + .5, z1 + .18), (-.62, y0 - .5, z1 + .18)], 'canopy_metal', (-.4 * n, 0, n))
        # 東南角的浪板一路垂到半人高，下面墊一截水泥墩
        k.box(ln - .36, ln, -.02, .01, 1.25, lo, 'metal_zinc')
        k.box(ln - .34, ln - .06, -.34, -.04, 0, 1.3, 'concrete_old')
        a, b = ln - 1.0, ln - .55
        for x in (a, b):
            for y in (-.62, -.3):
                k.box(x - .025, x + .025, y - .025, y + .025, FLOOR, 2.0, 'wood_dark')
        shelf = random.Random(17)
        for z in (.5, .88, 1.26, 1.64):
            k.box(a, b, -.62, -.3, z, z + .03, 'wood_dark')
            x = a + .04
            while x < b - .1:
                w = shelf.uniform(.08, .18)
                k.box(x, x + w, -.56, -.36, z + .03, z + .03 + shelf.uniform(.08, .24), shelf.choice(('goods_white', 'goods_tan', 'awning_teal', 'goods_dark', 'cloth_ice')))
                x += w + .02
        for n in (1, -1):
            k.face([(ln - 2.6, -1.35, FLOOR), (ln - 1.25, -1.05, FLOOR), (ln - 1.25, -1.45, 1.75), (ln - 2.6, -1.75, 1.75)], 'slate_dark', (0, n, .2 * n))
        # 南面後段凸出來的小棚：舊帆布、白框窗、綠黃板，上面斜遮一片浪板
        k.box(ln, ln + .5, -4.5, -3.0, 4.2, 5.95, 'metal_zinc')
        for a, b, c, e, m in ((-3.65, -3.05, 4.95, 5.9, 'cloth_green'), (-3.65, -3.05, 4.25, 4.95, 'cloth_yellow'), (-4.1, -3.7, 4.25, 5.9, 'frame_white'), (-4.06, -3.74, 4.3, 4.75, 'glass_lit_a'), (-4.06, -3.74, 4.8, 5.3, 'glass_lit_b'), (-4.06, -3.74, 5.35, 5.85, 'glass_lit_a')):
            k.box(ln + .5, ln + (.53 if m.startswith('glass') else .52), a, b, c, e, m)
        k.box(ln, ln + .42, -6.85, -4.5, 4.1, 5.9, 'awning_maroon')
        k.box(ln, ln + .44, -6.95, -6.3, 4.3, 5.7, 'awning_char')
        for n in (1, -1):
            k.face([(ln, -6.9, 6.5), (ln, -2.4, 6.35), (ln + 1.0, -2.4, 5.95), (ln + 1.0, -6.9, 6.1)], 'canopy_metal', (.3 * n, 0, n))
        # 斜靠的圓木和掛下來的破浪板
        k.tube((ln + .25, -4.4, 3.0), (ln + .3, -.6, 2.42), .11, 'bark', 8, True)
        for a, b, z in ((-3.35, -2.65, 2.3), (-2.3, -1.4, 2.72)):
            k.face([(ln + .1, a, 2.98), (ln + .1, b, 3.05), (ln + .42, b, z + .08), (ln + .42, a, z)], 'metal_zinc', (1, 0, .4))
            k.face([(ln + .1, a, 2.98), (ln + .1, b, 3.05), (ln + .42, b, z + .08), (ln + .42, a, z)], 'metal_zinc', (-1, 0, -.4))
        # 樓下的東西
        with k.at(5.25, -2.75, FLOOR, 180):
            car(k, 'car_black')
        with k.at(2.3, -1.35, FLOOR, 176):
            scooter(k, 'car_black')
        k.box(1.1, 1.75, -2.75, -2.1, FLOOR, 2.05, 'cloth_white')
        k.box(1.1, 1.75, -2.1, -2.08, 1.5, 1.52, 'frame_dark')
        rnd = random.Random(29)
        for i in range(16):
            x, w = rnd.uniform(.1, 1.6), rnd.uniform(.25, .5)
            z = FLOOR + (i % 4) * .42
            k.box(x, x + w, -d + .9, -d + 1.4, z, z + rnd.uniform(.2, .4), rnd.choice(('goods_tan', 'goods_blue', 'goods_dark', 'goods_white', 'cloth_yellow')))
        k.tube((.55, .35, .02), (.55, .35, .3), .17, 'terracotta', 12, True, .2)
        blades(k, rnd, .55, .35, .3, 34, .8, .035)
        k.tube((-.35, -.4, .02), (-.35, -.4, .3), .17, 'terracotta', 12, True, .2)
        blades(k, rnd, -.35, -.4, .3, 26, .7, .03)


def garden_2009(k):
    """瓦房前的院子：榕樹、大灌木、木瓜、磚矮牆、簷下雜物。"""
    z = .3
    edge, inner = [(-21.95, -27.6), (-22.5, -31.5), (-23.3, -37.2), (-23.65, -40.4)], [(-22.5, -27.5), (-23.0, -31.6), (-23.8, -37.3), (-24.1, -40.5)]
    for a, b, c, d in zip(edge, edge[1:], inner[1:], inner):
        k.face([(*a, .03), (*b, .03), (*c, z), (*d, z)], 'soil', (.5, 0, 1))
    k.flat_poly(inner + [(-27.1, -41.0), (-24.9, -26.9)], z, 'soil')
    # 沿街一截舊磚牆，北端是斷面；牆腳擺了幾盆植物
    p, q = Vector((-21.95, -26.45)), Vector((-22.67, -29.45))
    rnd = random.Random(35)
    for i in range(15):
        a, b = p.lerp(q, i / 15), p.lerp(q, (i + 1) / 15)
        top = 1.5 + .42 * i / 14 + rnd.uniform(-.05, .05)
        k.prism([(a.x, a.y), (b.x, b.y), (b.x - .24, b.y), (a.x - .24, a.y)], 0, top, 'brick_old', 'brick_old')
    for i, (x, y, r) in enumerate(((-21.72, -26.75, .24), (-21.8, -27.25, .3), (-21.95, -27.9, .34), (-22.1, -28.6, .28))):
        k.tube((x, y, .02), (x, y, .26), r * .62, 'terracotta' if i % 2 else 'plaster_grey', 12, True, r * .74)
        crown(k, (x, y, .26 + r), r, 351 + i, 190, .1, 1.0, ('leaf_a', 'leaf_b', 'leaf_c'))
    k.tube((-21.55, -26.6, .02), (-21.98, -26.55, 1.32), .014, 'wood', 5)
    # 榕樹：盤在一起的灰白氣根，樹冠像一頂帽子蓋在上面
    rnd = random.Random(36)
    cx, cy = -24.1, -38.95
    k.tube((cx, cy, z - .1), (cx, cy, z + 1.9), 1.0, 'bark_core', 14, False, .3)
    for i in range(30):
        a, r = i * 2.4, rnd.uniform(.85, 1.4)
        turn = lambda f, t, h: (cx + math.cos(a + t) * r * f, cy + math.sin(a + t) * r * f, z + h)
        w, v = rnd.uniform(.04, .125), rnd.uniform(-.25, .25)
        pts = [turn(1, 0, -.05), turn(.9, .1 + v, .35), turn(.74, .22, .95), turn(.45, .4 + v, 1.6), turn(.18, .6, 2.2)]
        for (p, q), t in zip(zip(pts, pts[1:]), (1.25, 1.0, .85, .75)):
            k.tube(p, q, w * t, ('bark_pale', 'bark_mid')[i % 2], 7, False, w * t * .82)
    crown(k, (cx + .05, cy + .05, 2.95), 1.32, 361, 3000, .085, .78)
    for x, y, h, r in ((-23.05, -39.75, 1.95, .45), (-22.95, -38.95, 1.7, .4), (-23.3, -38.2, 2.2, .4)):
        crown(k, (x, y, h), r, int(h * 100), 420, .085, 1.0)
    with k.at(-23.05, -37.75, 0, 60):
        k.box(-.24, .24, -.02, .02, z - .05, 1.5, 'wood_dark')
    # 圓圓一大叢灌木，腳邊是長葉草
    crown(k, (-23.45, -34.5, 1.62), 1.34, 380, 3000, .11, 1.1, ('leaf_a', 'leaf_b', 'leaf_b', 'leaf_c'))
    for i, (x, y, r, h) in enumerate(((-23.9, -32.2, .85, 1.45), (-23.7, -31.0, .85, 1.35), (-23.7, -29.5, .68, 1.1), (-23.6, -28.2, .5, .8))):
        crown(k, (x, y, h), r, 381 + i, 620, .16, 1.0)
    for x, y, n, s in ((-22.75, -35.6, 60, .95), (-22.7, -34.2, 50, .85), (-22.75, -32.5, 60, 1.15), (-22.7, -31.2, 40, .75), (-23.0, -37.0, 24, .5)):
        blades(k, rnd, x, y, z - .05, n, s, .028)
    umbrella(k, -23.0, -33.05, z, 2.0, 77, 9, .42, .7, ('leaf_c',))
    k.flat_poly([(-22.75, -36.95), (-22.65, -36.1), (-25.7, -35.6), (-25.85, -36.6)], z + .01, 'lot_slab')
    for i in range(40):
        tuft(k, rnd, rnd.uniform(-24.2, -23.2), rnd.uniform(-38.6, -37.0), z, rnd.uniform(.12, .3), 7)
    with facade(k, *HOUSE):
        y = -2.6
        k.box(0, 8.0, y - .15, y, .42, 3.95, 'brick')
        for x in (1.2, 3.4, 6.6):
            k.box(x, x + 1.2, y, y + .03, .45, 2.5, 'interior')
        house_door_2009(k, y)
        for i in range(30):
            x, w, h = rnd.uniform(10.9, 12.7), rnd.uniform(.2, .5), rnd.uniform(.15, .45)
            zz, yy = .42 + (i % 3) * .3, rnd.uniform(-1.9, -.7)
            k.box(x, x + w, yy, yy + w, zz, zz + h, rnd.choice(('goods_tan', 'cloth_blue', 'goods_dark', 'cloth_red', 'goods_white', 'cloth_ice', 'wood')))
        k.tube((11.2, -.15, .3), (11.2, -.15, .95), .25, 'teal_dark', 14, True)
        k.tube((11.2, -.15, .93), (11.2, -.15, 1.0), .28, 'cloth_red', 14, True)
        for x, m in ((11.55, 'goods_tan'), (10.7, 'wood_sign')):
            k.box(x, x + .7, -.75, -.72, .42, 1.35, m)


def cars_2009(k):
    # 紅色方尾小廂車停在鐵皮屋前，其餘沿路邊
    for x, y, c, kind in ((-19.2, -18.0, 'car_red', 'mpv'), (-21.6, -32.4, 'car_silver', 'wagon'), (-22.75, -42.4, 'car_maroon', 'sedan'), (-23.5, -48.2, 'car_black', 'sedan')):
        with k.at(x, y, .02, 172):
            car(k, c, kind)


# ---- 2016 ----
def barrier(k, x, y, deg, w=1.55):
    """黃色塑膠護欄。"""
    with k.at(x, y, 0, deg):
        lo, hi, h = .28, .11, .9
        for s in (-1, 1):
            k.face([(-w / 2, s * lo, 0), (w / 2, s * lo, 0), (w / 2, s * lo, .24), (-w / 2, s * lo, .24)], 'cloth_yellow', (0, s, 0))
            k.face([(-w / 2, s * lo, .24), (w / 2, s * lo, .24), (w / 2, s * hi, h), (-w / 2, s * hi, h)], 'cloth_yellow', (0, s, .3))
            k.box(-w * .3, w * .3, s * lo * .72, s * (lo * .72 + .03), .42, .56, 'awning_sand')
        for x0, n in ((-w / 2, -1), (w / 2, 1)):
            k.face([(x0, -lo, 0), (x0, lo, 0), (x0, lo, .24), (x0, hi, h), (x0, -hi, h), (x0, -lo, .24)], 'cloth_yellow', (n, 0, 0))
        k.box(-w / 2, w / 2, -hi, hi, h - .01, h, 'cloth_yellow')


def rubble_2016(k):
    rnd = random.Random(2016)
    # 拆完的空地：靠街一段舊水泥地坪，後面灰白粉塵和碎磚堆
    k.flat_poly([(-21.0, -19.3), (-22.9, -33.2), (-25.8, -33.2), (-33.0, -34.2), (-33.0, -19.3)], .03, 'lot_dust')
    k.flat_poly([(-21.0, -19.6), (-22.2, -28.2), (-24.6, -28.0), (-24.0, -19.6)], .045, 'concrete_light')
    for cx, cy, rx, ry, h, n in ((-27.4, -30.6, 2.0, 2.9, .95, 260), (-28.6, -25.6, 2.6, 2.4, .7, 170), (-25.0, -31.8, 1.1, 1.3, .45, 80)):
        ring = 9
        vs = [(cx, cy, h)] + [(cx + rx * f * math.cos(t), cy + ry * f * math.sin(t), h * z * rnd.uniform(.8, 1.15)) for f, z in ((.5, .68), (1, 0)) for t in [2 * math.pi * i / ring for i in range(ring)]]
        fs = [(0, 1 + i, 1 + (i + 1) % ring) for i in range(ring)] + [(1 + i, 1 + ring + i, 1 + ring + (i + 1) % ring, 1 + (i + 1) % ring) for i in range(ring)]
        k.solid(vs, fs, 'lot_dust')
        for i in range(n):
            a, r = rnd.uniform(0, 6.28), math.sqrt(rnd.random())
            z = h * (1 - r) ** .8
            s = rnd.uniform(.07, .2)
            with k.at(cx + rx * r * math.cos(a), cy + ry * r * math.sin(a), z, rnd.uniform(0, 180)):
                k.box(-s, s, -s * .55, s * .55, -.05, s * rnd.uniform(.5, 1.0), rnd.choice(('brick', 'brick', 'concrete_light', 'tile_red', 'goods_white', 'concrete_old')), 'b')
    # 北端敞開的木屋架，後面露出屋裡的牆
    with facade(k, *HOUSE):
        for x in (KEPT + .08, 8.7):
            bar(k, (x, -.2, 3.02), (x, -6.8, 3.02), .14, .18, 'wood_dark')
            for y in (-.1, -6.9):
                bar(k, (x, y, 3.05), (x, TOP[0], 4.55), .12, .16, 'wood_dark')
            bar(k, (x, TOP[0], 3.1), (x, TOP[0], 4.5), .1, .1, 'wood_dark')
            for y in (-1.9, -5.1):
                bar(k, (x, TOP[0], 3.15), (x, y, 3.85), .08, .1, 'wood_dark')
            for y in (-3.4, -6.7):
                k.box(x - .1, x + .1, y - .1, y + .1, 0, 3.0, 'wood_post')
        bar(k, (KEPT, -.36, 2.05), (8.7, -.36, 2.05), .07, .07, 'wood_dark')
        y = -2.6
        k.box(KEPT, 8.0, y - .15, y, .42, 3.4, 'plaster_grey')
        k.box(6.75, 7.65, y, y + .04, 1.3, 2.5, 'frame_white')
        k.box(6.82, 7.58, y + .04, y + .05, 1.37, 2.43, 'interior')
        for i in range(8):
            k.box(6.86 + i * .1, 6.875 + i * .1, y + .05, y + .06, 1.37, 2.43, 'frame_white')
        k.box(8.15, 8.75, y, y + .03, .45, 2.4, 'interior')
        for a, b in ((9.0, 9.75), (10.2, 11.3)):
            k.box(a, b, y, y + .04, .45, 2.75, 'door_teal')
            for i in range(1, 3):
                x = a + (b - a) * i / 3
                k.box(x - .02, x + .02, y + .04, y + .05, .45, 2.75, 'teal_dark')
        with k.at(7.5, .75, .05, 200):
            scooter(k, 'car_black')
        for i in range(14):
            x, w = rnd.uniform(7.0, 11.0), rnd.uniform(.2, .5)
            k.box(x, x + w, -1.4, -1.0, .42, .42 + rnd.uniform(.15, .6), rnd.choice(('goods_white', 'goods_tan', 'goods_dark', 'wood_post')))
    barrier(k, -23.35, -23.75, 23, 2.0)
    for x, y, d in ((-23.8, -27.8, 85), (-24.0, -30.6, 80)):
        barrier(k, x, y, d)
    # 拉起來的橘白警示帶
    pts = [(-20.95, -19.2), (-24.3, -26.4), (-26.1, -32.9), (-29.4, -32.4)]
    for p, q in zip(pts, pts[1:]):
        n = 14
        for i in range(n):
            a, b = Vector(p).lerp(Vector(q), i / n), Vector(p).lerp(Vector(q), (i + 1) / n)
            k.face([(*a, 1.12), (*b, 1.12), (*b, 1.2), (*a, 1.2)], 'cloth_orange' if i % 2 else 'cloth_white', (1, 0, 0))
    k.tube((*pts[1], 0), (*pts[1], 1.25), .02, 'steel', 6)
    for i in range(40):
        tuft(k, rnd, rnd.uniform(-32, -22.6), rnd.uniform(-33, -19.8), .03, rnd.uniform(.15, .4), 6)
    ivy(k, lambda u, v: (-25.75 + .5 * u, -36.6 + .9 * u, 2.7 * v), 3, 6, 150, .14, 1609, bump=.12)


def cars_2016(k):
    for x, y, d, c, kind in ((-20.9, -26.2, 172, 'car_black', 'suv'), (-22.5, -37.8, 172, 'car_white', 'sedan'), (-24.75, -37.2, 172, 'car_slate', 'sedan'), (-23.0, -44.2, 172, 'car_navy', 'sedan'), (-25.3, -22.0, 264, 'car_ink', 'sedan')):
        with k.at(x, y, .02, d):
            car(k, c, kind)


# ---- 2024 ----
def white_rail(k, p, q, z, h=1.1, step=.24):
    """頂樓白欄杆。"""
    p, q = Vector((*p, 0)), Vector((*q, 0))
    for t in (.12, h * .55, h):
        bar(k, p + Vector((0, 0, z + t)), q + Vector((0, 0, z + t)), .045, .045, 'frame_white')
    n = max(1, round((q - p).length / step))
    for i in range(n + 1):
        c = p.lerp(q, i / n)
        k.tube((c.x, c.y, z), (c.x, c.y, z + h), .014, 'frame_white', 4)


def five_storey(k):
    """深灰新樓：五層加頂樓露台，北面細橫磚、掛一排室外機。"""
    with facade(k, *FIVE) as ln:
        d, top = 8.9, 19.8
        levels, slots = (4.0, 7.25, 10.5, 13.75), ((.6, 2.5), (3.0, 3.7), (4.37, 5.1), (5.5, 7.25))
        deck, head = 17.05, 18.75
        k.box(0, ln, -d, 0, 0, top, 'tile_dark', 'nbw')
        holes = [(a, b, z, z + 2.6) for z in levels for a, b in slots]
        holes += [(.6, 7.25, deck, head), (.5, 5.5, FLOOR, 2.8), (5.8, 7.35, FLOOR, 2.9)]
        k.wall(0, ln, 0, top, 0, holes, 'dark_panel', .55)
        with k.at(0, 0, 0, 90):
            k.wall(-1.05, 0, 0, top, 0, [], 'dark_panel')
            k.wall(-d, -1.05, 0, top, 0, [(-8.4, -1.7, deck, head)], 'tile_dark', .4)
        for n, z in enumerate(levels):
            for i, (a, b) in enumerate(slots):
                k.box(a, b, -.6, -.55, z, z + 2.6, 'glass_lit_b' if (n + i) % 3 == 0 else 'interior')
                if i in (0, 3):
                    k.box(a + .05, b - .05, -.14, -.11, z + .08, z + .95, 'glass_frost')
                    for zz in (.98, 1.12):
                        k.box(a, b, -.15, -.1, z + zz, z + zz + .035, 'black')
                    k.box((a + b) / 2 - .03, (a + b) / 2 + .03, -.56, -.5, z, z + 2.6, 'frame_dark')
                else:
                    for j in range(5):
                        k.box(a, b, -.12, -.09, z + .2 + j * .5, z + .23 + j * .5, 'black')
        # 頂樓露台：東、北兩面開口，裡面看得到米色天花板
        k.box(.4, ln - .3, -d + .3, -.55, deck - .02, deck, 'plaster_grey')
        k.box(.4, ln - .3, -d + .3, -.55, head, head + .02, 'plaster_tan')
        k.box(.4, ln - .3, -d + .28, -d + .3, deck, head, 'plaster_grey')
        k.box(ln - .32, ln - .3, -d + .3, -.55, deck, head, 'plaster_grey')
        # 一樓：銀灰捲門、門廳、捲門邊的電表箱
        k.box(.5, 5.5, -.35, -.3, FLOOR, 2.8, 'shutter_cream')
        k.box(.5, 5.5, -.3, -.24, FLOOR, FLOOR + .09, 'steel')
        k.box(5.8, 7.35, -.56, -.5, FLOOR, 2.9, 'interior')
        k.box(5.95, 7.2, -.5, -.47, FLOOR, 2.5, 'frame_dark')
        k.box(6.05, 7.1, -.47, -.46, .6, 2.4, 'glass_lit_a')
        k.box(.08, .42, .0, .06, 1.35, 2.75, 'cloth_white')
        for z in (1.6, 1.95, 2.25, 2.5):
            k.disc((.25 + (.05 if z > 2 else -.05), .064, z), .055, 'black', (0, 1, 0), 12)
        k.box(0, ln, -.5, 0, 0, FLOOR, 'slab')
        apron(k, 0, ln, 1.25)
        # 白色招牌只畫小樹圖案
        k.box(3.0, 5.56, .02, .32, 3.36, 4.02, 'sign_white')
        trees_logo(k, 4.3, .325, 3.7, .24)
        k.box(7.42, 7.57, .08, 1.15, 2.95, 3.35, 'sign_white')
        for x, n in ((7.415, -1), (7.575, 1)):
            k.box(min(x, x + n * .004), max(x, x + n * .004), .3, .95, 3.08, 3.22, 'sign_ink')
        # 北面：白水管、三疊室外機、往外突的樓梯間
        k.tube((-.08, -1.35, 3.6), (-.08, -1.35, 9.6), .055, 'pvc', 8)
        k.box(-1.1, ln, -15, -d, 0, top - .1, 'tile_dark', 'b')
        k.box(-1.13, -1.1, -14.2, -13.7, 12.4, 13.4, 'trim_teal')
        k.box(-.03, 0, -8.6, -8.2, 9.4, 11.0, 'interior')
        with k.at(0, 0, 0, 90):
            for x, n, tall in ((-2.75, 3, False), (-4.15, 2, False), (-5.55, 1, True)):
                for i in range(n):
                    big_fan(k, x, 4.4 + i * .98, tall)
        for p, q in (((0, -.06), (ln, -.06)), ((.04, -.06), (.04, -d)), ((ln - .04, -.06), (ln - .04, -d)), ((.04, -d), (-1.06, -d)), ((-1.06, -d), (-1.06, -15))):
            white_rail(k, p, q, top)


def big_fan(k, x, z, tall=False):
    """大樓用的方形室外機，tall 是上下兩顆風扇的。"""
    h = 1.8 if tall else .9
    k.box(x, x + .95, .08, .45, z, z + h, 'pvc')
    k.box(x, x + .95, .04, .48, z - .06, z, 'steel')
    for c in ((.45, 1.32) if tall else (.45,)):
        k.disc((x + .44, .455, z + c), .34, 'frame_dark', (0, 1, 0), 20)
        for r in (.1, .19, .28, .34):
            k.path([(x + .44 + r * math.cos(t * math.pi / 8), .465, z + c + r * math.sin(t * math.pi / 8)) for t in range(17)], .008, 'pvc', 3)


def trees_logo(k, x, y, z, s):
    k.disc((x + s * 2.1, y, z), s * .85, 'sign_ink', (0, 1, 0), 22)
    k.disc((x + s * 2.3, y + .004, z + s * .1), s * .6, 'sign_white', (0, 1, 0), 18)
    for i, h in enumerate((1.0, .75, 1.15)):
        c = x + s * (.55 - i * .8)
        for j in range(3):
            zz = z - s * .5 + j * s * .38 * h
            k.face([(c - s * (.36 - j * .08), y, zz), (c + s * (.36 - j * .08), y, zz), (c, y, zz + s * .55 * h)], 'sign_ink', (0, 1, 0))
    k.box(x - s * 1.6, x + s * 1.2, y - .001, y + .001, z - s * .95, z - s * .78, 'sign_ink')


BAYS = ((.35, 3.23, 1.2, 2.9), (3.43, 5.3, 3.65, 5.2), (5.98, 7.97, 6.13, 7.64), (8.15, 10.85, 8.45, 10.2))  # 板子左右、窗左右


def three_storey(k):
    """米色細橫磚、灰石框的三樓雙併住宅。"""
    with facade(k, *THREE) as ln:
        d, inner, roof, floors = 8.0, -3.15, 10.05, (3.35, 6.7)
        k.box(0, ln, -d, inner, 0, 3.35, 'tile_beige', 'b')
        k.box(0, ln, -d, -.9, 3.35, roof, 'tile_beige')
        k.box(0, ln, inner, 0, 3.24, 3.35, 'plaster_grey')
        # 騎樓地磚一路鋪到馬路邊：深淺石材拼的格子
        rnd = random.Random(57)
        k.box(0, ln, inner, 0, 0, FLOOR, 'slab')
        apron(k, 0, ln, 1.25)
        h = lambda y: FLOOR + .004 if y <= 0 else FLOOR + .004 - (FLOOR - .03) * y / 1.25
        nx, rows = 19, [inner + .63 * i for i in range(5)] + [0, .62, 1.24]
        for i in range(nx):
            a, b = ln * i / nx, ln * (i + 1) / nx
            for y0, y1 in zip(rows, rows[1:]):
                m = rnd.choice(('plaster_slate', 'frame_dark', 'frame_dark', 'granite', 'floor_red', 'concrete_light', 'slate_dark'))
                k.face([(a, y0, h(y0)), (b, y0, h(y0)), (b, y1, h(y1)), (a, y1, h(y1))], m, (0, 0, 1))
        for x0, x1 in ((0, .85), (5.33, 5.98), (9.35, ln)):
            k.box(x0, x1, -.7, 0, 0, 3.35, 'tile_taupe')
        k.box(0, .3, inner, -.7, 0, 3.35, 'plaster_grey')
        k.box(9.85, ln, inner, -.7, 0, 3.35, 'plaster_white')
        for z in floors:
            for a, b, p, q in BAYS:
                k.box(a, b, -.9, -.08, z + .17, z + 1.45, 'tile_panel')
                k.wall(a, b, z + 1.6, z + 3.35, -.5, [(p, q, z + 1.62, z + 2.75)], 'tile_beige', .12)
                k.window(p, q, z + 1.62, z + 2.75, -.58, 'frame_white', 'glass_lit_a', 4, (.78,))
                w = (q - p) / 4
                for j in (0, 1, 3):
                    k.box(p + w * j + .04, p + w * (j + 1) - .04, -.64, -.62, z + 1.66, z + 2.48, 'curtain_slate')
            k.box(0, ln, -.9, .02, z, z + .17, 'granite')
            k.box(0, ln, -.9, -.02, z + 1.45, z + 1.6, 'granite')
        for a, b in ((0, .35), (3.23, 3.43), (5.3, 5.42), (5.86, 5.98), (7.97, 8.15), (10.85, ln)):
            k.box(a, b, -.9, .05, 3.35, roof, 'granite')
        k.box(5.42, 5.86, -.9, 0, 3.35, roof, 'tile_taupe')
        # 女兒牆北高南低，南半頂上搭一片橘色遮陽板
        for a, b, z in ((0, 5.64, 12.2), (5.64, ln, 11.2)):
            k.box(a, b, -.45, .02, roof - .2, z, 'tile_panel')
            k.box(a, b, -.5, .06, z, z + .15, 'granite')
            k.box(a, b, -.5, .06, roof - .2, roof, 'granite')
        k.box(0, .3, -d, -.45, roof, 12.2, 'tile_beige')
        for n in (1, -1):
            k.face([(6.0, .1, 12.3), (ln - .3, .1, 12.3), (ln - .3, -3.4, 12.9), (6.0, -3.4, 12.9)], 'awning_tan', (0, .17 * n, n))
        for x in (6.05, 8.4, ln - .35):
            for y, z in ((.05, 12.3), (-3.3, 12.88)):
                k.box(x - .03, x + .03, y - .03, y + .03, roof, z, 'steel')
            bar(k, (x, .1, 12.26), (x, -3.4, 12.86), .05, .06, 'steel')
        k.tube((ln - .1, .12, 3.4), (ln - .1, .12, 12.3), .03, 'steel', 6)
        k.box(1.6, 4.6, -6.5, -3.6, roof, 13.4, 'plaster_slate')
        ground_doors(k, inner)


def ground_doors(k, y):
    """騎樓裡面：北戶白鐵門、兩扇小窗，側牆深色捲門；南戶灰藍門、鐵花窗、春聯。"""
    frame_box(k, .72, 3.05, FLOOR, 2.95, y)
    k.box(.88, 2.89, y + .02, y + .06, FLOOR + .05, 2.8, 'frame_white')
    for x in (.98, 1.62, 2.26):
        k.box(x, x + .54, y + .06, y + .068, 2.42, 2.72, 'glass_lit_a')
    for x in (.95, 2.5):
        k.box(x, x + .32, y + .06, y + .068, 1.0, 2.33, 'glass_lit_a')
    for x in (1.38, 1.93):
        k.box(x, x + .46, y + .06, y + .068, 1.0, 2.3, 'interior')
        for i in range(6):
            k.box(x + .025 + i * .08, x + .04 + i * .08, y + .068, y + .08, 1.0, 2.3, 'frame_white')
        for z in (1.2, 1.27, 1.6, 1.67, 2.05):
            k.box(x, x + .46, y + .068, y + .08, z, z + .02, 'frame_white')
    for x in (3.3, 4.12):
        frame_box(k, x, x + .62, 1.5, 2.95, y)
        k.box(x + .12, x + .5, y + .02, y + .05, 1.6, 2.83, 'frame_white')
        for z0, z1 in ((1.66, 2.18), (2.24, 2.77)):
            k.box(x + .17, x + .45, y + .05, y + .06, z0, z1, 'glass_lit_b')
    k.box(1.75, 1.95, y, y + .03, 3.02, 3.18, 'interior')
    k.box(.3, .34, y + .1, -.8, FLOOR, 3.05, 'dark_panel')
    for i in range(15):
        k.box(.34, .345, y + .1, -.8, FLOOR + .1 + i * .18, FLOOR + .115 + i * .18, 'black')
    k.box(.3, .4, y + .02, y + .12, FLOOR, 3.2, 'steel')
    # 南戶
    frame_box(k, 5.98, 7.28, FLOOR, 2.98, y)
    k.box(6.12, 7.14, y + .02, y + .07, FLOOR + .05, 2.5, 'door_slate')
    k.box(6.12, 7.14, y + .02, y + .06, 2.55, 2.84, 'glass_shed')
    for x, w in ((6.24, .34), (6.82, .16)):
        k.box(x, x + w, y + .07, y + .078, .75, 2.25, 'glass_lit_a')
    k.box(6.68, 6.7, y + .07, y + .08, FLOOR + .05, 2.5, 'black')
    k.box(7.36, 7.54, y, y + .012, 1.5, 2.3, 'red_paper')
    frame_box(k, 7.62, 9.5, 1.15, 2.98, y)
    k.box(7.76, 9.36, y + .02, y + .04, 1.28, 2.85, 'glass_lit_a')
    for x in (7.76, 8.26, 8.54, 8.82, 9.3):
        k.box(x, x + .06, y + .04, y + .06, 1.28, 2.85, 'frame_white')
    for z in (1.28, 1.75, 2.5, 2.8):
        k.box(7.76, 9.36, y + .04, y + .06, z, z + .05, 'frame_white')
    for i in range(9):
        x = 7.76 + i * .2
        k.box(x - .01, x + .01, y + .1, y + .12, 1.22, 2.9, 'black')
        if i < 8:
            for z in (1.55, 2.1, 2.65):
                k.path([(x + .1 + .08 * math.cos(t * .785), y + .11, z + .08 * math.sin(t * .785)) for t in range(9)], .008, 'black', 3)
    # 柱上三顆電表，騎樓裡的機車、腳踏車、紙箱、柱腳盆栽
    for x in (5.66, .32):
        for i in range(3):
            k.box(x - .1, x + .1, .0, .15, 1.56 + i * .27, 1.79 + i * .27, 'post_navy')
            k.disc((x, .16, 1.68 + i * .27), .08, 'glass_lit_b', (0, 1, 0), 12)
    for x, yy, d, c in ((3.5, -1.85, 184, 'car_black'), (4.2, -2.05, 176, 'car_black'), (7.15, -1.85, 172, 'car_navy')):
        with k.at(x, yy, FLOOR, d):
            scooter(k, c)
    with k.at(.95, -1.55, FLOOR, 86):
        bicycle(k, 0, 0, 'cloth_white')
    k.box(.42, 1.1, -3.0, -2.62, FLOOR, FLOOR + .48, 'wood_post')
    k.blob((.72, -2.8, FLOOR + .62), .17, 'cloth_pink', 571, .9, .05)
    for a, b, c, e, z0, z1 in ((.4, .85, -2.2, -1.7, 0, .42), (.42, .8, -2.15, -1.75, .42, .8), (.4, .85, -1.6, -1.1, 0, .38), (.45, .8, -1.55, -1.15, .38, .66)):
        k.box(a, b, c, e, FLOOR + z0, FLOOR + z1, 'goods_tan')
    crown(k, (5.82, .55, .8), .33, 571, 420, .11, 1.25, ('leaf_c', 'leaf_c', 'leaf_a'))
    crown(k, (5.2, .5, .82), .27, 572, 300, .08, 1.6, ('leaf_a', 'leaf_c'))
    for x, r in ((5.82, .2), (5.2, .16)):
        k.tube((x, .52, .12), (x, .52, .42), r * .8, 'terracotta', 12, True, r)
    with k.at(8.98, -.72, FLOOR, 181):
        car(k, 'car_bronze', 'mpv')


def frame_box(k, x0, x1, z0, z1, y):
    """石材框。"""
    for a, b, c, e in ((x0, x0 + .14, z0, z1), (x1 - .14, x1, z0, z1), (x0, x1, z1 - .14, z1)):
        k.box(a, b, y, y + .06, c, e, 'granite')


def cars_2024(k):
    for x, y, c, kind in ((-19.3, -22.5, 'car_white', 'sedan'), (-20.25, -27.5, 'car_silver', 'suv')):
        with k.at(x, y, .02, 173):
            car(k, c, kind)
    # 再往南的工地圍籬
    pts = [(-22.7, -41.5), (-23.4, -46.5), (-24.3, -52.0)]
    for p, q in zip(pts, pts[1:]):
        k.face([(*p, .15), (*q, .15), (*q, 1.15), (*p, 1.15)], 'net_orange', (1, 0, 0))
        for z in (.15, 1.15):
            k.tube((*p, z), (*q, z), .02, 'cloth_orange', 5)
    for i in range(6):
        t = i / 5
        x, y = pts[0][0] + .9 - 1.6 * t, pts[0][1] - 9 * t
        k.box(x - .16, x + .16, y - .16, y + .16, 0, .04, 'cone')
        k.tube((x, y, .04), (x, y, .62), .12, 'cone', 10, False, .025)
