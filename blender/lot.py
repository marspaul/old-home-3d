"""老家旁邊那塊空地：三個年代各自的地面、停車棚、藤蔓，還有後面的矮屋。
位置由街景照片推估；空地比馬路高出多少也是看照片抓的，不是實測。"""
import math
import random
from contextlib import contextmanager

from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

from cars import car
from corners import wavy
from crossing import HOME_ARC, inland
from home import WEST, scaled
from lane import bar, ivy, leaf_quad, tuft
from lane_west import crown
from props import spiral
from street import clip, dist_line, resample, scooter, water_tank

# 靠馬路的邊、舊地面和 2024 年土墩的輪廓
CURB = [(-.05, 1.64)] + HOME_ARC[1:] + [(-10.35, -15.5), (-10.5, -18.2)]
BERM = [(-.05, 1.6), (-1.4, 1.42), (-2.9, 1.2), (-4.1, .75), (-4.85, -.1), (-5.2, -1.5), (-5.3, -5), (-5.4, -9.4), (-5.9, -13.1), (-6.4, -15.9), (-6.75, -18.6)]
BREAK = -3.2


def relief(line, steps, top, fall):
    """地面高度：離邊線越遠越高，靠中正路那頭再緩緩降下去。"""
    def z(p):
        d, h = dist_line(p, line), top
        for (d0, z0), (d1, z1) in zip(steps, steps[1:]):
            if d < d1:
                h = z0 + (z1 - z0) * max(0, d - d0) / (d1 - d0)
                break
        return min(h, top - fall * min(1, max(0, (p[1] - BREAK) / 3.4)))
    return z


OLD = relief(CURB, ((0, .02), (.28, .03), (.5, .14), (.85, .28), (1.4, .42)), .42, .24)
NEW = relief(BERM, ((0, .1), (.22, .15), (.7, .33)), .33, .15)


def build(k):
    with k.part('home'):
        lot_frame(k)
    with k.part('city'):
        back_house(k)
    with k.part('y09_16'):
        old_ground(k)
    with k.part('y09'):
        hut(k, 'plaster_grey', 'roof_tile')
        lot_2009(k)
    with k.part('y16_24'):
        hut(k, 'plaster_yellow', 'metal_white')
    with k.part('y16'):
        lot_2016(k)
    with k.part('y24'):
        parking(k)
        carport(k)
        berm_2024(k)


@contextmanager
def tipped(k, x, y, z, deg, roll):
    old = k.m
    k.m = old @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(deg), 4, 'Z') @ Matrix.Rotation(math.radians(roll), 4, 'Y')
    yield
    k.m = old


# ---- 地面和植物的小工具 ----
def lay(k, poly, z, mat, lift=0.0):
    """照高度函式鋪一塊地，在坡度轉折的地方切開。"""
    for lo, hi in ((-99, BREAK), (BREAK, 99)):
        p = clip(poly, (-99, 99, lo, hi))
        if len(p) < 3:
            continue
        for tri in tessellate_polygon([[Vector((x, y, 0)) for x, y in p]]):
            k.face([(*p[i][:2], z(p[i]) + lift) for i in tri], mat, (0, 0, 1))


def raised(k, line, back, cuts, z, edges, flat):
    line = resample(line, .6)
    rings = [inland(line, d) for d in cuts]
    for a, b, m in zip(rings, rings[1:], edges):
        for i in range(len(line) - 1):
            k.face([(*p, z(p)) for p in (a[i], a[i + 1], b[i + 1], b[i])], m, (0, 0, 1))
    lay(k, rings[-1] + back, z, flat)


def verge(k, rnd, line, n, d0, d1, h, z, mats=('grass', 'leaf', 'leaf_dry'), span=(0, 1), blades=9):
    """沿著邊線往內長的雜草。"""
    line = resample(line, .3)
    rings = [inland(line, d0 + (d1 - d0) * i / 6) for i in range(7)]
    a, b = int(span[0] * (len(line) - 1)), int(span[1] * (len(line) - 1))
    for _ in range(n):
        p = rnd.choice(rings)[rnd.randint(a, b)]
        p = (p[0] + rnd.uniform(-.12, .12), p[1] + rnd.uniform(-.12, .12))
        tuft(k, rnd, *p, z(p), h * rnd.uniform(.5, 1.2), blades, mats)


def weed(k, rnd, x, y, z, h, mats=('leaf_a', 'leaf_b', 'leaf_a', 'leaf_c')):
    """多葉的野草：一根斜莖，沿路長小葉。"""
    a, lean, m = rnd.uniform(0, 6.28), rnd.uniform(0, .4) * h, rnd.choice(mats)
    base, top = Vector((x, y, z)), Vector((x + math.cos(a) * lean, y + math.sin(a) * lean, z + h))
    n = 5 + int(h * 7)
    for i in range(n):
        p, b = base.lerp(top, .1 + .9 * i / n), rnd.uniform(0, 6.28)
        s = (.05 + h * .17) * (1.15 - .6 * i / n)
        d, w = Vector((math.cos(b), math.sin(b), rnd.uniform(-.1, .7))) * s, Vector((-math.sin(b), math.cos(b), 0)) * s * .32
        k.face([p, p + d * .55 + w, p + d, p + d * .55 - w], m, (0, 0, 1))


def weeds(k, rnd, line, n, d0, d1, h, z, span=(0, 1), **kw):
    """沿著邊線往內長的一整片野草，靠中間最高。"""
    line = resample(line, .3)
    rings = [inland(line, d0 + (d1 - d0) * i / 8) for i in range(9)]
    a, b = int(span[0] * (len(line) - 1)), int(span[1] * (len(line) - 1))
    for _ in range(n):
        j = rnd.randint(0, 8)
        p = rings[j][rnd.randint(a, b)]
        p = (p[0] + rnd.uniform(-.14, .14), p[1] + rnd.uniform(-.14, .14))
        weed(k, rnd, *p, z(p), h * rnd.uniform(.45, 1.1) * (.65 + .35 * math.sin(math.pi * (j + 1) / 10)), **kw)


def mottle(k, rnd, line, d0, d1, n, size, z, mats, span=(0, 1)):
    """草皮：一塊塊不規則的薄片疊在泥地上。"""
    line = resample(line, .3)
    rings = [inland(line, d0 + (d1 - d0) * i / 8) for i in range(9)]
    a, b = int(span[0] * (len(line) - 1)), int(span[1] * (len(line) - 1))
    for i in range(n):
        p, r = rnd.choice(rings)[rnd.randint(a, b)], size * rnd.uniform(.6, 1.3)
        pts = [(p[0] + r * rnd.uniform(.6, 1.15) * math.cos(j * math.pi / 4), p[1] + r * rnd.uniform(.6, 1.15) * math.sin(j * math.pi / 4)) for j in range(8)]
        c = (*p, z(p) + .012 + i * .0002)
        for u, v in zip(pts, pts[1:] + pts[:1]):
            k.face([c, (*u, z(u) + .012 + i * .0002), (*v, z(v) + .012 + i * .0002)], rnd.choice(mats) if i % 5 == 0 else mats[i % len(mats)], (0, 0, 1))


def fronds(k, rnd, c, r, n, size, mats=('leaf_a', 'leaf_a', 'leaf_b')):
    """羽狀的長葉：往外伸、末端下垂，兩側小葉成對。"""
    for _ in range(n):
        a, e, m = rnd.uniform(0, 6.28), rnd.uniform(-.25, 1.25), rnd.choice(mats)
        d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
        p, side = Vector(c) + d * r * rnd.uniform(.55, 1.0), Vector((-math.sin(a), math.cos(a), 0))
        s = size * rnd.uniform(.7, 1.2)
        for i in range(7):
            t = i / 7
            q, w = p + d * s * t + Vector((0, 0, -s * .6 * t * t)), s * .34 * (1.05 - abs(t - .3))
            for g in (-1, 1):
                k.face([q - d * s * .06, q + side * g * w + d * w * .4 + Vector((0, 0, -w * .4)), q + d * s * .07], m, (0, 0, 1))


def field(k, rnd, x0, x1, y0, y1, n, h, z, mats=('grass', 'leaf_dry', 'leaf'), blades=7):
    for _ in range(n):
        p = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        tuft(k, rnd, *p, z(p), h * rnd.uniform(.5, 1.2), blades, mats)


def creep(k, line, w0, w1, h, count, size, seed, z, mats=('leaf_a', 'leaf_b', 'leaf_b'), bump=.07):
    """沿一條線鋪開的矮藤蔓，中間鼓、兩邊貼地。"""
    pts = resample(line, .4)

    def surf(u, v):
        t = u * (len(pts) - 1)
        i = min(int(t), len(pts) - 2)
        a, b = Vector(pts[i]), Vector(pts[i + 1])
        d = (b - a).normalized()
        p = a.lerp(b, t - i) + Vector((-d.y, d.x)) * (w0 + (w1 - w0) * u) * (v - .5)
        ends = min(1, u * 7, (1 - u) * 7)
        return p.x, p.y, z(p) - .04 + h * math.sqrt(max(0, math.sin(math.pi * v)) * ends)
    ivy(k, surf, max(4, len(pts) // 2), 6, count, size, seed, 'leaf_shade', mats, bump)


def mound(k, x0, x1, y, depth, h0, h1, count, size, seed, mats, bump=.35, z0=.3):
    """整面的藤蔓牆：正面直立，頂端往後倒。"""
    def surf(u, v):
        a = v * 2.0
        return x0 + (x1 - x0) * u, y(u) - depth * (1 - math.cos(a)), z0 + (h0 + (h1 - h0) * u) * math.sin(min(a, math.pi / 2)) - .5 * max(0, a - math.pi / 2)
    ivy(k, surf, 18, 10, count, size, seed, 'leaf_shade', mats, bump)


# ---- 每年都在的 ----
def lot_frame(k):
    """順著側牆的生鏽鐵架：前後各一座桁架，中間五根長梁，屋面早就拆了。"""
    x0, x1, xm, y0, y1, base, eave, top = -2.95, -.3, -1.62, -10.0, -16.2, .36, 2.85, 3.62
    for y in (y0, y1):
        for x in (x0, x1):
            for dx in (-.14, .14):
                for dy in (-.08, .08):
                    k.tube((x + dx, y + dy, base), (x + dx, y + dy, eave), .02, 'rust', 5)
            n = 10
            for i in range(n):
                a = .14 if i % 2 else -.14
                z, h = base + .05 + (eave - base) * i / n, (eave - base) / n
                for dy in (-.08, .08):
                    k.tube((x + a, y + dy, z), (x - a, y + dy, z + h), .011, 'rust', 4)
        k.box(x0 - .24, x1 + .2, y - .05, y + .05, eave, eave + .07, 'rust')
        for x in (x0 - .1, x1 + .1):
            k.tube((x, y, eave + .06), (xm, y, top), .034, 'rust', 6)
        for i in range(1, 8):
            x = x0 + (x1 - x0) * i / 8
            t = 1 - abs(x - xm) / (x1 - xm)
            k.tube((x, y, eave + .05), (xm + (x - xm) * .55, y, eave + .05 + (top - eave) * min(1, .45 + .55 * t)), .015, 'rust', 5)
    for x, z, o0, o1 in ((x0 - .12, eave + .14, .42, .45), (x1 + .1, eave + .14, .3, .4), (-2.32, 3.28, .34, .3), (-.94, 3.28, .4, .42), (xm, top + .05, .38, .34)):
        k.tube((x, y0 + o0, z), (x, y1 - o1, z), .042, 'rust', 7, True)


def hut(k, wall, roof):
    """鐵皮屋和老家之間的矮屋，朝空地這面兩個黑洞窗。"""
    x0, x1, y0, y1, eave, back = -6.5, -.6, -23.0, -19.4, 2.62, 3.2
    holes = [(-5.0, -3.9, 1.2, 2.3), (-2.9, -1.9, 1.45, 2.3)]
    k.wall(x0, x1, 0, eave, y1, holes, wall, .2)
    for a, b, c, e in holes:
        k.box(a, b, y1 - .24, y1 - .2, c, e, 'interior')
        for x in (a + (b - a) * .33, a + (b - a) * .68):
            k.box(x - .015, x + .015, y1 - .15, y1 - .12, c, e, 'wood_dark')
    k.box(x0, x1, y0, y1, 0, eave, wall, 'nt')
    for x, n in ((x0, -1), (x1, 1)):
        k.face([(x, y1, eave), (x, y0, eave), (x, y0, back)], wall, (n, 0, 0))
    k.face([(x0, y0, eave), (x1, y0, eave), (x1, y0, back), (x0, y0, back)], wall, (0, -1, 0))
    wavy(k, (x0 - .1, y1 + .4, eave + .02), (x1 + .25, y1 + .4, eave + .02), (x0 - .1, y0, back + .08), (x1 + .25, y0, back + .08), 24, .025, roof)
    bar(k, (x0 - .12, y1 + .42, eave), (x0 - .12, y0, back + .06), .06, .2, 'cloth_red')


def back_house(k):
    """矮屋後面的米黃鐵皮樓：紅邊山牆朝空地，旁邊一段開放走廊。"""
    x0, x1, y0, y1 = -5.5, 4.6, -30.0, -25.5
    k.box(x0, x1, y0, y1, 0, 4.4, 'metal_moss', 'b')
    for a, b in ((-4.6, -3.4), (-1.4, -.2)):
        k.window(a, b, 3.15, 4.15, y1 + .04, 'trim_teal', 'glass_lit_a', 2, ())
    k.box(-2.9, -2.0, y1, y1 + .04, 2.0, 4.0, 'trim_orange')
    # 二樓前半：紅邊山牆
    a, b, m = x0, -.2, -2.85
    for y, n in ((y1, 1), (y0, -1)):
        k.face([(a, y, 4.4), (b, y, 4.4), (b, y, 5.35), (m, y, 6.6), (a, y, 5.35)], 'metal_cream', (0, n, 0))
    for x, n in ((a, -1), (b, 1)):
        k.face([(x, y0, 4.4), (x, y1, 4.4), (x, y1, 5.35), (x, y0, 5.35)], 'metal_cream', (n, 0, 0))
        k.face([(x + n * .25, y0, 5.25), (x + n * .25, y1 + .3, 5.25), (m, y1 + .3, 6.66), (m, y0, 6.66)], 'metal_grey', (n * .4, 0, 1))
        bar(k, (x + n * .25, y1 + .32, 5.2), (m, y1 + .32, 6.6), .07, .2, 'cloth_red')
    for x in (-3.6, -2.9):
        k.box(x, x + .3, y1, y1 + .03, 5.45, 5.7, 'interior')
    k.box(-2.1, -1.2, y1, y1 + .45, 4.55, 5.2, 'cloth_ice')
    k.disc((-1.65, y1 + .46, 4.88), .24, 'goods_blue', (0, 1, 0), 18)
    # 朝慈生街那面的兩扇窗
    for c in (-26.6, -28.6):
        k.box(x0 - .04, x0, c - .5, c + .5, 4.6, 5.25, 'glass_lit_b')
        for y in (c - .5, c, c + .46):
            k.box(x0 - .07, x0 - .03, y, y + .04, 4.6, 5.25, 'frame_white')
    # 二樓後半：橘欄杆的開放走廊
    k.box(b, x1, y0, y1 - 1.6, 4.4, 7.3, 'metal_lime', 'b')
    k.box(b, x1, y1 - 1.7, y1 + .2, 7.3, 7.42, 'beam')
    for z in (4.75, 5.1, 5.4):
        k.tube((b, y1 - .05, z), (x1, y1 - .05, z), .022, 'cloth_orange', 5)
    for i in range(6):
        x = b + .1 + (x1 - b - .2) * i / 5
        k.tube((x, y1 - .05, 4.4), (x, y1 - .05, 7.3 if i % 2 == 0 else 5.4), .028, 'cloth_orange' if i % 2 else 'rail', 6)
    water_tank(k, 3.4, -28.6, 7.35, .5)


def old_ground(k):
    """2009、2016：比馬路高一截的泥地，中間一片舊水泥。"""
    raised(k, CURB, [(-6.6, -18.7), (-6.4, -19.45), (0, -19.45)], (0, .28, .5, .85, 1.4), OLD, ('slab_worn', 'slab_worn', 'slab_worn', 'lot_dirt'), 'lot_dirt')
    slab = [(-4.9, .1), (-6.3, -1.1), (-7.4, -3.1), (-7.9, -5.6), (-8.2, -8.8), (-8.75, -11.4), (-9.1, -14.0), (-8.4, -16.4), (-5.2, -15.9), (-3.4, -15.6), (-1.5, -14.8), (-1.3, -9.0), (-1.2, -5.2), (-.9, -1.2), (-1.8, .0), (-3.4, .3)]
    lay(k, slab, OLD, 'lot_slab', .015)
    for p, q in (((-7.6, -4.2), (-1.3, -4.7)), ((-8.3, -9.4), (-1.35, -9.9)), ((-4.6, .0), (-5.1, -15.7))):
        n = Vector((q[1] - p[1], p[0] - q[0])).normalized() * .018
        quad = [(p[0] - n.x, p[1] - n.y), (q[0] - n.x, q[1] - n.y), (q[0] + n.x, q[1] + n.y), (p[0] + n.x, p[1] + n.y)]
        lay(k, quad, OLD, 'crack', .019)
    k.box(-.02, 0, -2.9, .9, .02, .3, 'lot_dirt', 'esb')


# ---- 2009 ----
def lot_2009(k):
    rnd = random.Random(2009)
    # 矮屋東邊一整片爬滿藤蔓的坡，越往後越高；再後面是老家後院那棵深綠的大樹
    def slope(u, v):
        a, h = v * 2.0, 1.55 + 2.55 * u ** .55
        return -.42 + 2.1 * (1 - math.cos(a)), -16.25 - 5.6 * u, .3 + h * math.sin(min(a, math.pi / 2)) - .4 * max(0, a - math.pi / 2)
    ivy(k, slope, 16, 10, 4200, .13, 91, 'leaf_shade', ('leaf_a', 'leaf_a', 'leaf_b'), .3)
    for i, (x, y, z, r, n) in enumerate(((1.5, -17.3, 4.5, 1.7, 700), (3.2, -17.6, 4.6, 1.8, 420), (2.4, -18.9, 3.9, 1.6, 560), (1.4, -16.9, 2.7, 1.3, 420), (2.7, -20.4, 3.4, 1.4, 360))):
        crown(k, (x, y, z), r, 910 + i, n, .21, .95, ('leaf_b', 'leaf_shade', 'leaf_b'))
    creep(k, [(-.6, -5.9), (-.7, -9.5), (-.9, -13.0), (-1.4, -16.6)], 1.1, 2.0, .3, 1300, .11, 93, OLD)
    creep(k, [(-.8, -16.6), (-3.2, -17.4), (-5.6, -19.0)], 1.9, 1.7, .35, 1100, .12, 94, OLD)
    creep(k, [(-.5, .9), (-.5, -.5)], .8, .7, .2, 90, .13, 95, OLD)
    mottle(k, rnd, CURB, .5, 1.5, 70, .42, OLD, ('turf', 'turf', 'turf_dry'), (.03, .5))
    mottle(k, rnd, CURB, .4, 2.2, 40, .4, OLD, ('turf', 'turf_dry'), (.8, 1))
    verge(k, rnd, CURB, 210, .5, 1.6, .24, OLD, ('grass', 'leaf_a', 'leaf_a'), (.03, .6))
    weeds(k, rnd, CURB, 70, .5, 1.7, .34, OLD, (.3, .72))
    weeds(k, rnd, CURB, 90, .4, 2.6, .5, OLD, (.76, 1))
    field(k, rnd, -10.0, -7.2, -18.2, -15.4, 50, .3, OLD, ('leaf_dry', 'grass', 'leaf_dry'))
    # 前緣的鐵柱和木樁
    k.tube((-4.6, -.6, .1), (-4.6, -.6, .62), .05, 'rust', 8, True)
    k.tube((-.58, .7, .05), (-.58, .7, .95), .055, 'wood_post', 7, True)
    k.tube((-9.7, -16.6, .2), (-9.75, -16.7, 1.0), .035, 'steel', 8, True)
    # 靠在鐵皮屋牆邊的鏽鐵板
    for n in (1, -1):
        k.face([(-8.6, -18.0, .3), (-7.5, -18.1, .35), (-7.5, -18.55, 1.75), (-8.5, -18.5, 1.65)], 'rust_sheet', (0, n, .3 * n))
    with tipped(k, -8.75, -8.5, .42, 100, 78):
        scooter(k, 'pole_green')
    for x, y, d, c, kind in ((-2.25, -2.0, -11, 'car_black', 'sedan'), (-6.2, -4.9, -9, 'car_maroon', 'sedan'), (-7.05, -12.5, -8, 'car_silver', 'sedan')):
        with k.at(x, y, OLD((x, y)) + .015, d):
            car(k, c, kind)
    with k.at(-11.0, -15.25, .02, -8), scaled(k, .92, .88, .96):
        car(k, 'van_green', 'mpv')


# ---- 2016 ----
def lot_2016(k):
    rnd = random.Random(2016)
    # 兩台車中間長出來的一長條藤蔓
    creep(k, [(-4.4, .75), (-5.0, -2.5), (-5.2, -6.0), (-5.0, -10.5), (-4.5, -15.5)], 1.7, 1.6, .28, 3000, .1, 161, OLD)
    creep(k, [(-1.6, -9.6), (-3.0, -12.5), (-3.4, -15.8)], 2.6, 2.6, .3, 1300, .11, 164, OLD)
    # 牆角的大葉野草、貼著側牆長的
    creep(k, [(-.98, .78), (-1.0, -2.6)], 1.6, 1.5, .32, 1100, .11, 162, OLD)
    # 牆角的黃色護板，後面一根貼反光條的短柱
    with k.at(-.84, .96, .06, 190):
        k.face([(-.17, 0, 0), (.17, 0, 0), (.14, -.06, .5), (-.14, -.06, .5)], 'paint_yellow', (0, 1, .1))
        k.face([(-.17, -.02, 0), (.17, -.02, 0), (.14, -.08, .5), (-.14, -.08, .5)], 'paint_yellow', (0, -1, -.1))
        for z0, z1, m in ((0, .52, 'paint_yellow'), (.52, .58, 'cloth_white'), (.58, .66, 'cloth_orange'), (.66, .76, 'cloth_lime'), (.76, .82, 'cloth_white')):
            k.tube((.05, -.14, z0), (.05, -.14, z1), .055, m, 9, True)
    creep(k, [(-.55, -5.8), (-.75, -10.0), (-1.2, -16.5)], 1.0, 2.2, .4, 1500, .11, 163, OLD)
    raised(k, CURB[3:], [(-5.4, -18.4), (-5.6, -9.0), (-5.6, -2.0)], (.32, .5, .85, 1.4), lambda p: OLD(p) + .012, ('turf',) * 3, 'turf')
    lay(k, [(-1.6, .95), (-3.6, .95), (-4.6, .6), (-4.4, -1.6), (-1.6, -1.5)], OLD, 'turf', .02)
    mottle(k, rnd, CURB, .4, 2.2, 230, .42, OLD, ('turf', 'turf', 'leaf_dark', 'turf_dry'), (.06, .97))
    field(k, rnd, -4.5, -1.5, -1.5, 1.0, 260, .17, OLD, ('grass', 'leaf_a', 'grass'))
    # 路邊長到半人高的草，一路到加水站牆角
    weeds(k, rnd, CURB, 760, .3, 2.1, .72, OLD, (.42, .84))
    weeds(k, rnd, CURB, 90, .3, 1.1, .34, OLD, (.1, .42))
    weeds(k, rnd, CURB, 190, .5, 3.6, .7, OLD, (.84, 1), mats=('leaf_b', 'leaf_a', 'leaf_b'))
    verge(k, rnd, CURB, 120, .3, 1.7, .7, OLD, ('grass', 'leaf_dry', 'leaf_c'), (.4, .86), 7)
    # 鐵架後面那叢大灌木：枝葉往外伸，輪廓參差
    for i, (x, y, z, r, n) in enumerate(((-4.2, -18.1, 2.45, 1.15, 620), (-3.1, -17.5, 1.9, 1.0, 460), (-5.4, -18.4, 1.75, 1.05, 460), (-2.3, -18.3, 2.2, .85, 300), (-6.5, -18.2, 1.15, .8, 260), (-4.6, -17.3, 1.1, .95, 320), (-1.5, -18.0, 1.5, .95, 300), (-.6, -18.6, 2.3, .8, 200))):
        crown(k, (x, y, z), r * .86, 1660 + i, n, .2, .95, ('leaf_b', 'leaf_b', 'leaf_a', 'leaf_shade'))
        fronds(k, rnd, (x, y, z), r * .95, int(95 * r), .85, ('leaf_b', 'leaf_b', 'leaf_a'))
    k.box(-5.7, -5.52, -2.4, -2.22, .3, .95, 'cloth_yellow')
    # 老家牆角的灰鐵櫃，貼著一張白紙
    k.box(-.62, -.03, -2.75, -1.75, .3, 1.75, 'steel_dim')
    k.box(-.63, -.62, -2.35, -2.1, 1.15, 1.45, 'cloth_white')
    k.path([(-.12, -.9, .3), (-.12, -.9, 1.5), (-.16, -1.1, 1.75), (-.12, -1.35, 1.6), (-.12, -1.4, .4)], .035, 'pvc', 7)
    # 店門邊兩片白浪板擋著的雜物
    for x, y, d, c, kind in ((-3.1, -5.7, -5, 'car_ink', 'sedan'), (-6.95, -10.2, -5, 'car_olive', 'classic')):
        with k.at(x, y, OLD((x, y)) + .015, d):
            car(k, c, kind)
    with k.at(-10.95, -15.3, .02, 1), scaled(k, .92, .88, .96):
        car(k, 'car_silver', 'mpv')


# ---- 2024 ----
STREET_EDGE = [(-7.75, -1.45), (-9.55, -8.1), (-10.7, -13.2), (-11.0, -17.95)]
HOUSE_EDGE = [(-4.75, -.75), (-5.45, -8.8), (-5.9, -13.4), (-6.35, -18.05)]
POSTS_OUT = [(-7.9, -2.6), (-9.3, -8.1), (-10.4, -13.2)]
POSTS_IN = [(-5.2, -1.6), (-5.5, -5.1), (-5.8, -9.2), (-6.2, -13.5), (-6.6, -17.5)]


def parking(k):
    """新鋪的停車格：白線、水溝格柵、擋車的水泥墩。"""
    z = relief(CURB, ((0, .03), (.3, .035), (.42, .1)), .1, 0)
    raised(k, CURB[3:], [(-6.75, -18.6), (-5.9, -13.1), (-5.4, -9.4), (-5.3, -5), (-5.2, -1.5), (-4.85, -.1)], (.12, .3, .42, .8), z, ('slab',) * 3, 'lot_grey')
    edge = resample(CURB[8:-1], .5)
    a, b = inland(edge, .46), inland(edge, .57)
    for i in range(len(edge) - 1):
        k.face([(*p, .106) for p in (a[i], a[i + 1], b[i + 1], b[i])], 'mark_white', (0, 0, 1))
    for p, q in (((-9.4, -8.8), (-5.6, -9.0)), ((-9.75, -10.8), (-5.65, -11.4)), ((-9.85, -13.2), (-6.2, -13.8)), ((-10.0, -15.3), (-6.7, -16.0)), ((-5.55, -9.0), (-6.65, -16.0))):
        d = Vector((q[1] - p[1], p[0] - q[0])).normalized() * .05
        k.face([(p[0] - d.x, p[1] - d.y, .106), (q[0] - d.x, q[1] - d.y, .106), (q[0] + d.x, q[1] + d.y, .106), (p[0] + d.x, p[1] + d.y, .106)], 'mark_white', (0, 0, 1))
    for x, y, d in ((-9.15, -9.75, 98), (-9.75, -12.5, 100)):
        with k.at(x, y, .1, d):
            k.box(-.5, .5, -.3, .3, 0, .008, 'black')
            for i in range(13):
                k.box(-.48 + i * .076, -.445 + i * .076, -.29, .29, .008, .02, 'rail')
            for yy in (-.29, 0, .27):
                k.box(-.5, .5, yy, yy + .02, .008, .022, 'rail')
    for x, y, d, inks in ((-5.15, -9.35, 93, ('plaster_yellow', 'goods_tan')), (-5.6, -13.0, 97, ('mark_worn', 'cloth_red')), (-6.1, -15.8, 98, ('blank_board', 'goods_dark')), (-5.0, -6.6, 92, ('cloth_yellow', 'cloth_yellow'))):
        with k.at(x, y, .1, d):
            block(k, *inks)
    for x, y, d, c, kind in ((-6.55, -3.75, -8, 'car_silver', 'wagon'), (-8.75, -16.6, 96, 'car_black', 'sedan')):
        with k.at(x, y, .1, d):
            car(k, c, kind)
    with k.at(-8.1, -7.2, .1, 38):
        scooter(k, 'car_white')
    with k.at(-7.2, -7.8, .1, 30):
        scooter(k, 'car_black')
    with k.at(-11.75, -4.2, .02, 2):
        car(k, 'car_black', 'sedan')


def block(k, face, ink):
    """擋車的水泥墩，正面漆箭頭。局部 +Y 朝停車格。"""
    w, lo, hi, h = .52, .3, .13, .56
    for s in (-1, 1):
        k.face([(-w, s * lo, 0), (w, s * lo, 0), (w, s * hi, h), (-w, s * hi, h)], face, (0, s, .3))
        k.face([(s * w, -lo, 0), (s * w, lo, 0), (s * w, hi, h), (s * w, -hi, h)], 'concrete_light', (s, 0, 0))
    k.box(-w, w, -hi, hi, h - .01, h, 'concrete_light')
    at = lambda x, z: (x, lo + (hi - lo) * z / h + .004, z)
    if ink != face:
        for i in range(3):
            z = .06 + i * .16
            for s in (-1, 1):
                k.face([at(0, z), at(0, z + .08), at(s * .42, z + .19), at(s * .42, z + .11)], ink, (0, 1, .3))


def carport(k):
    """棕色浪板棚：靠馬路高、靠老家低，柱腳纏黃黑斜紋。"""
    his, los = (3.7, 3.58, 3.42, 3.3), (3.32, 3.2, 3.05, 2.94)
    n = len(STREET_EDGE)
    # 整片棚子往加水站那頭慢慢變低
    slope = lambda y, zs: next((a + (b - a) * (p[1] - y) / (p[1] - q[1]) for p, q, a, b in zip(STREET_EDGE, STREET_EDGE[1:], zs, zs[1:]) if y >= q[1]), zs[-1])
    for i in range(n - 1):
        a, b, c, d = STREET_EDGE[i], STREET_EDGE[i + 1], HOUSE_EDGE[i], HOUSE_EDGE[i + 1]
        ribs = round(math.dist(a, b) / .24)
        ha, hb, hc, hd = his[i], his[i + 1], los[i], los[i + 1]
        wavy(k, (*a, ha), (*b, hb), (*c, hc), (*d, hd), ribs, .028, 'roof_brown')
        for p, q, z0, z1 in ((a, b, ha, hb), (c, d, hc, hd)):
            bar(k, (*p, z0 - .08), (*q, z1 - .08), .04, .1, 'roof_brown_dark')
        for j in range(7):
            f = (j + .5) / 7
            p, q = Vector(a).lerp(Vector(c), f), Vector(b).lerp(Vector(d), f)
            bar(k, (*p, ha + (hc - ha) * f - .1), (*q, hb + (hd - hb) * f - .1), .05, .1, 'roof_brown_dark')
    for i in (0, n - 1):
        bar(k, (*STREET_EDGE[i], his[i] - .06), (*HOUSE_EDGE[i], los[i] - .06), .05, .14, 'roof_brown_dark')
    pairs = [(POSTS_OUT[0], POSTS_IN[0]), (POSTS_OUT[1], POSTS_IN[2]), (POSTS_OUT[2], POSTS_IN[3]), ((-10.75, -17.6), POSTS_IN[4]), ((-8.65, -5.4), POSTS_IN[1])]
    for p, q in pairs:
        bar(k, (*p, slope(p[1], his) - .22), (*q, slope(q[1], los) - .22), .07, .1, 'roof_brown_dark')
    for posts, zs in ((POSTS_OUT, his), (POSTS_IN, los)):
        for i, (x, y) in enumerate(posts):
            top = slope(y, zs) - .16
            k.tube((x, y, .1), (x, y, top), .044, 'roof_brown_dark', 8)
            spiral(k, x, y, .12, 1.5, .05)
            k.box(x - .16, x + .16, y - .16, y + .16, .1, .13, 'rust')
            a, b = posts[max(0, i - 1)], posts[min(len(posts) - 1, i + 1)]
            d = (Vector(b) - Vector(a)).normalized() * .5
            for s in (-1, 1):
                k.tube((x, y, top - .55), (x + s * d.x, y + s * d.y, top + .02), .022, 'roof_brown_dark', 5)
    with k.at(-8.6, -14.6, 3.02, 97):
        k.box(-.62, .62, -.07, .07, .02, .07, 'frame_white')
        k.tube((-.58, 0, 0), (.58, 0, 0), .022, 'cloth_white', 7, True)
    # 柱子上的停車收費牌，電話不放
    x, y = POSTS_OUT[2]
    with k.at(x - .06, y, 0, 100):
        k.box(-.2, .2, 0, .02, 2.0, 2.6, 'sign_sky')
        k.text('停車收費', 'hei', .075, (0, .026, 2.5), (-1, 0, 0), 'cloth_white')
        for s, ink in ((.09, 'cloth_red'), (-.09, 'awning_teal')):
            k.box(s - .065, s + .065, .02, .024, 2.18, 2.42, ink)
            k.box(s - .065, s + .065, .02, .024, 2.1, 2.17, 'cloth_yellow')
            k.vtext('日租' if s > 0 else '月租', 'hei', .085, (s, .03, 2.355), (-1, 0, 0), 'cloth_white', 1.15)
        k.box(-.17, .17, .02, .024, 2.04, 2.065, 'cloth_white')
    # 前簷下掛著一塊褪色花布
    rnd = random.Random(83)
    with k.at(-6.8, -2.58, 0, -43):
        k.box(-.38, .38, -.005, .005, 2.36, 3.12, 'cloth_floral')
        for i in range(70):
            x, z, r = rnd.uniform(-.34, .34), rnd.uniform(2.4, 3.08), rnd.uniform(.03, .1)
            for s in (-1, 1):
                k.disc((x, s * (.007 + i * .0002), z), r, rnd.choice(('trim_orange', 'cloth_pink', 'goods_tan', 'trim_orange', 'cloth_orange', 'cloth_floral', 'trim_teal', 'cloth_floral')), (0, s, 0), 7)
        k.box(-.38, .38, -.008, .008, 2.34, 2.42, 'cloth_orange')


def berm_2024(k):
    """老家牆邊留下的土墩：乾草、盆栽，金色轎車靠牆停。"""
    rnd = random.Random(2024)
    raised(k, BERM, [(-6.4, -19.45), (0, -19.45)], (0, .22, .45, .7), NEW, ('lot_dirt',) * 3, 'lot_dirt')
    k.box(-.02, 0, -2.9, .9, .02, .25, 'lot_dirt', 'esb')
    for a, b in zip(BERM[4:], BERM[5:]):
        bar(k, (*a, .13), (*b, .13), .12, .12, 'concrete_light')
    lay(k, [(-1.0, -1.0), (-3.9, -.9), (-3.8, -7.0), (-.5, -7.0)], NEW, 'lot_slab', .012)
    # 牆角一大叢深綠藤蔓、前緣的乾草
    creep(k, [(-.62, 1.1), (-.85, .3), (-.75, -.7)], 1.1, 1.0, .33, 950, .1, 241, NEW, ('leaf_b', 'leaf_b', 'leaf_shade'))
    mottle(k, rnd, BERM, .3, 3.0, 90, .45, NEW, ('turf_dry', 'turf', 'turf_dry', 'turf'), (.05, .42))
    verge(k, rnd, BERM, 330, .15, 2.2, .17, NEW, ('leaf_dry', 'grass', 'leaf_a', 'leaf'), (.06, .4))
    verge(k, rnd, BERM, 60, .1, .6, .26, NEW, ('leaf_a', 'grass', 'leaf_dry'), (.12, .4))
    weeds(k, rnd, BERM, 110, .1, 1.9, .2, NEW, (.1, .42))
    k.tube((-1.25, 1.2, .02), (-1.23, 1.19, .56), .065, 'concrete_light', 9, True)
    k.tube((-1.235, 1.193, .4), (-1.232, 1.191, .5), .069, 'cloth_yellow', 9)
    # 鐵架底下的雜草、盆栽、綠網
    creep(k, [(-1.0, -7.8), (-1.3, -11.0), (-1.6, -13.4)], 1.5, 1.8, .25, 900, .1, 242, NEW, ('leaf_a', 'leaf_b', 'leaf_c'))
    creep(k, [(-4.9, -8.6), (-5.0, -11.4)], .7, .7, .3, 200, .12, 243, NEW)
    creep(k, [(-5.3, -13.6), (-5.7, -15.4)], .7, .8, .28, 150, .12, 244, NEW)
    lay(k, [(-2.6, -12.2), (-4.7, -12.0), (-5.0, -14.6), (-3.6, -15.1), (-2.7, -14.4)], NEW, 'awning_teal', .03)
    for x, y, r in ((-3.3, -14.9, .2), (-3.6, -8.9, .16), (-2.6, -9.0, .14)):
        z = NEW((x, y))
        k.tube((x, y, z), (x, y, z + r * 1.7), r * .75, 'terracotta', 12, True, r)
        crown(k, (x, y, z + r * 3.4), r * 1.7, int(-x * 100), 90, .13, .9)
    for x, y, h in ((-3.9, -9.4, 1.45), (-3.2, -10.2, .95)):
        k.tube((x, y, .3), (x + .05, y, h), .014, 'wood', 5)
        for i in range(26):
            p = Vector((x + rnd.uniform(-.3, .3), y + rnd.uniform(-.3, .3), rnd.uniform(.5, h)))
            leaf_quad(k, p, Vector((0, .3, 1)), .13, rnd.choice(('leaf', 'leaf_dark', 'trim_tan')), rnd)
    # 後面的大葉小樹、乾枯的枝葉、矮屋前的長草
    for dx, dy in ((0, 0), (.25, .1), (-.2, .15)):
        k.tube((-2.0 + dx, -17.6 + dy, .3), (-2.0 + dx * 2.4, -17.7 + dy * 2, 2.3), .045, 'wood_post', 6)
    for i, (x, y, z, r, n) in enumerate(((-2.4, -17.8, 2.3, 1.15, 560), (-3.6, -17.9, 1.8, 1.05, 480), (-1.1, -18.1, 2.0, 1.05, 480), (-4.5, -18.0, 1.1, .85, 300), (-3.0, -17.4, 1.1, .95, 380), (-1.6, -17.5, 1.0, .95, 380), (-.3, -18.6, 1.4, .9, 260))):
        crown(k, (x, y, z), r * .95, 2470 + i, n, .19, .95, ('leaf_b', 'leaf_b', 'leaf_a'))
    field(k, rnd, -4.6, -2.4, -17.6, -16.4, 90, .55, NEW, ('leaf_dry', 'paper_old', 'wood_post'), 8)
    field(k, rnd, -6.3, -4.4, -19.1, -16.2, 90, .85, NEW, ('leaf_a', 'grass', 'leaf_c'), 10)
    for _ in range(130):
        p = rnd.uniform(-6.3, -4.4), rnd.uniform(-19.1, -16.2)
        weed(k, rnd, *p, NEW(p), rnd.uniform(.3, .85))
    field(k, rnd, -3.4, -1.7, -16.2, -15.0, 60, .8, NEW, ('leaf_dry', 'grass'), 10)
    with k.at(-2.45, -4.15, NEW((-2.45, -4.15)) + .012, -3):
        car(k, 'car_gold', 'sedan')
        for n in (1, -1):
            k.face([(-.98, 1.0, .05), (-.98, 1.75, .05), (-1.06, 1.62, .62), (-1.06, 1.12, .62)], 'cloth_yellow', (-n, 0, .1 * n))
        k.box(-1.05, -.7, 1.1, 1.65, .0, .06, 'cloth_yellow')
