"""街區。世界座標＝街景點為原點的東/北公尺，W2L 轉成老家座標。"""
import json
import math
import random

from home import EAST, FRONT, WEST, ac_unit, both_sides, light_box, pot_plant

O, ROT = (20.6, -1.6), 20
C, S = math.cos(math.radians(ROT)), math.sin(math.radians(ROT))
RECT = (-44, 66, -128, 40)
MAIN_ROAD = [(-60, 0), (-24, 1), (5, 3), (24.6, 8.3), (36, 13), (59, 20.5), (110, 38)]
SIDE_ROAD = [(-9, 75), (-1.5, 45), (1.5, 28), (5, 5), (7.3, -10), (10.2, -30), (14, -50), (18.4, -75), (22.7, -84.8), (26, -95)]


def w2l(p):
    x, y = p[0] - O[0], p[1] - O[1]
    return (x * C + y * S, -x * S + y * C)


def clip(poly, rect=RECT):
    def cut(pts, inside, cross):
        out = []
        for a, b in zip(pts, pts[1:] + pts[:1]):
            if inside(a): out.append(a)
            if inside(a) != inside(b): out.append(cross(a, b))
        return out
    x0, x1, y0, y1 = rect
    lx = lambda v: lambda a, b: (v, a[1] + (b[1] - a[1]) * (v - a[0]) / (b[0] - a[0]))
    ly = lambda v: lambda a, b: (a[0] + (b[0] - a[0]) * (v - a[1]) / (b[1] - a[1]), v)
    for f, g in ((lambda p: p[0] >= x0, lx(x0)), (lambda p: p[0] <= x1, lx(x1)), (lambda p: p[1] >= y0, ly(y0)), (lambda p: p[1] <= y1, ly(y1))):
        if poly:
            poly = cut(poly, f, g)
    return poly


def offset_line(line, d):
    out = []
    for i, p in enumerate(line):
        a, b = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy)
        out.append((p[0] - dy / n * d, p[1] + dx / n * d))
    return out


def resample(line, step):
    out, carry = [], 0
    for a, b in zip(line, line[1:]):
        ln = math.hypot(b[0] - a[0], b[1] - a[1])
        t = carry
        while t < ln:
            out.append((a[0] + (b[0] - a[0]) * t / ln, a[1] + (b[1] - a[1]) * t / ln))
            t += step
        carry = t - ln
    return out


def ribbon(k, line, d0, d1, z, mat, skip=None):
    a, b = offset_line(line, d0), offset_line(line, d1)
    for i in range(len(line) - 1):
        quad = [a[i], a[i + 1], b[i + 1], b[i]]
        if skip and skip(((quad[0][0] + quad[2][0]) / 2, (quad[0][1] + quad[2][1]) / 2)):
            continue
        poly = clip(quad)
        if len(poly) >= 3:
            k.face([(x, y, z) for x, y in poly], mat, (0, 0, 1))


def dist_line(p, line):
    best = 1e9
    for a, b in zip(line, line[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy))
    return best


main, side = [w2l(p) for p in MAIN_ROAD], [w2l(p) for p in SIDE_ROAD]
MAIN_HALF, SIDE_HALF = 6.2, 4.4
# 後面的中山路二段，OpenStreetMap 的路線，已是老家座標
BACK_HALF = 9.6
back = [(-71.8, -67.4), (-49.8, -73.3), (-34.4, -77.0), (-26.5, -78.9), (-9.2, -80.0), (-3.6, -80.4), (32.7, -82.6), (74.5, -84.0), (91.2, -85.1)]
ROADS = ((main, MAIN_HALF), (side, SIDE_HALF), (back, BACK_HALF))


def ground(k):
    x0, x1, y0, y1 = RECT
    k.box(x0, x1, y0, y1, -2.2, 0, 'base_side', 't')
    k.face([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], 'pavement', (0, 0, 1))
    m, s = resample(main, 1.0), resample(side, 1.0)
    ribbon(k, m, -MAIN_HALF, MAIN_HALF, .012, 'asphalt')
    b = resample(back, 1.0)
    past = lambda p: dist_line(p, back) < BACK_HALF + 4.2 or p[1] < -80
    ribbon(k, s, -SIDE_HALF, SIDE_HALF, .016, 'asphalt')
    ribbon(k, b, -BACK_HALF, BACK_HALF, .02, 'asphalt')
    in_main = lambda p: dist_line(p, main) < MAIN_HALF + 4.2 or past(p)
    in_side = lambda p: dist_line(p, side) < SIDE_HALF + 4.2
    for d in (-.16, .06):
        ribbon(k, m, d, d + .1, .03, 'mark_yellow', in_side)
        ribbon(k, s, d, d + .1, .03, 'mark_yellow', in_main)
    for sg in (-1, 1):
        ribbon(k, m, sg * 3.6, sg * 3.7, .03, 'mark_white', in_side)
        ribbon(k, m, sg * 6.0, sg * 6.1, .03, 'mark_red', lambda p: dist_line(p, side) < SIDE_HALF + .5)
        ribbon(k, s, sg * 4.2, sg * 4.3, .03, 'mark_red', lambda p: dist_line(p, main) < MAIN_HALF + .5 or dist_line(p, back) < BACK_HALF + .5)
    for d in (-.16, .06):
        ribbon(k, b, d, d + .1, .034, 'mark_yellow', in_side)
    for sg in (-1, 1):
        ribbon(k, b, sg * 3.6, sg * 3.7, .034, 'mark_white', lambda p: in_side(p) or int(p[0] + 100) % 9 > 3)
        ribbon(k, b, sg * 7.2, sg * 7.32, .034, 'mark_white', in_side)
        ribbon(k, b, sg * 9.4, sg * 9.5, .034, 'mark_red', lambda p: dist_line(p, side) < SIDE_HALF + .5)
    # 四向斑馬線：沿路方向長 2.6 公尺的白條
    for line, half, other, ohalf in ((main, MAIN_HALF, side, SIDE_HALF), (side, SIDE_HALF, main, MAIN_HALF), (back, BACK_HALF, side, SIDE_HALF), (side, SIDE_HALF, back, BACK_HALF)):
        fine = resample(line, .25)
        d = [dist_line(p, other) for p in fine]
        mid = d.index(min(d))
        for rng in (range(mid, len(fine)), range(mid, -1, -1)):
            i = next((i for i in rng if d[i] > ohalf + 1.0), None)
            if i is None:
                continue
            p, q = fine[i], fine[i + (1 if rng.step > 0 else -1)]
            ux, uy = (q[0] - p[0]) / .25, (q[1] - p[1]) / .25
            t = -half + .5
            while t < half - .5:
                pts = [(p[0] + ux * a - uy * b, p[1] + uy * a + ux * b, .032) for a, b in ((0, t), (2.6, t), (2.6, t + .42), (0, t + .42))]
                k.face(pts, 'mark_white', (0, 0, 1))
                t += .95
            a0, a1 = 3.6, 3.95
            k.face([(p[0] + ux * a - uy * b, p[1] + uy * a + ux * b, .032) for a, b in ((a0, .2), (a1, .2), (a1, half - .3), (a0, half - .3))], 'mark_white', (0, 0, 1))


def shop_shutters(k, w, y, h, n, mat='shutter', wall='plaster_grey'):
    k.wall(0, w, .1, h, y, [(w * i / n + .25, w * (i + 1) / n - .25, .1, h - .45) for i in range(n)], wall, .1)
    for i in range(n):
        k.box(w * i / n + .25, w * (i + 1) / n - .25, y - .14, y - .1, .1, h - .45, mat, 's')


def shell(k, w, d, h, wall, side_mat, roof_mat='concrete_dark', z0=0.0, y=0.0):
    k.box(0, w, -d, y, z0, h, side_mat, 'nb')
    k.box(.15, w - .15, -d + .15, y - .15, h, h + .03, roof_mat)
    for a, b, c, e in ((0, .15, -d, y), (w - .15, w, -d, y), (0, w, -d, -d + .15), (0, w, y - .15, y)):
        k.box(a, b, c, e, h, h + .8, wall)


def water_tank(k, x, y, z, r=.6):
    k.tube((x, y, z), (x, y, z + .5), r * .8, 'rail', 8)
    k.tube((x, y, z + .5), (x, y, z + 1.8), r, 'steel', 16, True)
    k.tube((x, y, z + 1.8), (x, y, z + 2.0), r, 'steel', 16, True, .1)


def pet_salon(k):
    """緊鄰的白磁磚五層樓。"""
    w, d = 5.8, 13.5
    fl = [3.6, 6.8, 10.0, 13.2, 16.3]
    shell(k, w, d, 16.4, 'tile_white', 'concrete_old')
    k.box(-.02, 0, -d, -.3, 13.5, 17.2, 'brick', 'e')
    holes = []
    for a, b in zip(fl, fl[1:]):
        holes += [(1.35, 2.75, a + .95, a + 2.45), (3.15, 4.55, a + .95, a + 2.45), (.25, 1.0, a + .2, a + 2.6), (4.85, 5.5, a + .2, a + 2.6)]
    k.wall(0, w, 3.3, 16.4, 0, holes, 'tile_white', .5)
    for n, (a, b, c, e) in enumerate(holes):
        if b - a > 1:
            k.window(a, b, c, e, -.12, 'frame_brown', 'glass_lit_b' if n % 5 == 0 else 'glass_lit_a', 4, (.68,), .05)
            k.box(a - .1, b + .1, 0, .09, c - .14, c - .02, 'trim_tan')
        else:
            k.box(a, b, -.5, -.48, c, e, 'tile_white')
            if a > 4 and n % 8 != 2:
                k.box(a + .03, b - .03, -.4, .02, c + .75, c + 1.2, 'pvc')
                k.box(a + .07, b - .07, .02, .03, c + .79, c + 1.16, 'frame_dark')
    arc = [(w * i / 16, 16.4 + .55 + .75 * math.sin(math.pi * i / 16)) for i in range(17)]
    for a, b in zip(arc, arc[1:]):
        k.box(a[0], b[0], -.2, .04, 16.4, (a[1] + b[1]) / 2, 'tile_white')
        k.box(a[0], b[0], -.24, .1, (a[1] + b[1]) / 2, (a[1] + b[1]) / 2 + .1, 'trim_tan')
    k.box(0, w, 0, .1, 3.25, 3.5, 'trim_tan')
    for x in (.7, 1.6, 2.5):
        k.box(x, x + .3, 0, .08, 3.5, 4.45, 'trim_tan')
    k.box(0, w, 0, .1, 4.42, 4.56, 'trim_tan')
    k.box(0, .65, -.65, 0, .1, 3.3, 'tile_white')
    k.box(w - .45, w, -.45, 0, .1, 3.3, 'tile_white')
    k.box(0, w, -3, .9, 0, .1, 'tile_red')
    k.box(0, w, -3, 0, 3.2, 3.3, 'tile_white')
    with k.at(1.4, 0, 0):
        shop_shutters(k, w - 1.4, -2.9, 3.2, 2, 'shutter', 'tile_white')
    k.window(.2, 1.3, .1, 2.5, -2.85, 'teal_dark', 'glass_shop', 2, (.4, .8))
    with k.part('y24'):
        k.box(2.9, w + .15, .1, .4, 3.35, 4.45, 'cloth_ice')
        k.text('亞呼寵物沙龍', 'hei', .34, (4.05, .42, 4.08), FRONT, 'cloth_white')
        k.text('YAHU PET SALON', 'hei', .22, (4.05, .42, 3.65), FRONT, 'cloth_white')
        for x in (2.2, 3.4):
            k.tube((x, .1, .1), (x, .1, .72), .14, 'cone', 12, False, .03)
            k.box(x - .18, x + .18, -.08, .28, .1, .14, 'cone')
        k.tube((4.2, .2, .1), (4.2, .2, 1.9), .015, 'pvc', 6)
        k.face([(4.2, .2, 1.85), (4.2, .2, 1.0), (3.95, .3, .75), (4.0, .28, 1.5)], 'cloth_white')
    water_tank(k, 3.5, -10, 16.4)


def balcony_house(k):
    """棕磚加白陽台四層樓。"""
    w, d = 4.4, 13
    fl = [3.6, 6.8, 10.0]
    shell(k, w, d, 13.2, 'plaster_white', 'concrete_old')
    k.box(3.5, w, -.3, 0, 3.4, 13.2, 'tile_brown')
    k.box(0, .25, -.3, 0, 3.4, 13.9, 'plaster_white')
    for n, z in enumerate(fl):
        k.box(0, 3.5, -1.3, .02, z - .35, z, 'plaster_white')
        k.box(.25, 3.5, -.12, .06, z - .1, z + .95, 'tile_white')
        k.wall(0, 3.5, z, z + 2.85, -1.3, [(.4, 3.3, z + .1, z + 2.3)], 'plaster_tan', .1)
        k.window(.4, 3.3, z + .1, z + 2.3, -1.36, 'frame_dark', ('glass_lit_b', 'glass_lit_a', 'glass_lit_b')[n], 4, (.75,))
        ac_unit(k, .5, -.5, z + .95)
        k.box(3.35, 3.7, -.3, .14, z + 1.2, z + 1.9, 'plaster_white')
    k.box(0, w, -.25, .05, 3.15, 3.6, 'plaster_white')
    for a, b in ((0, .45), (w - .45, w)):
        k.box(a, b, -.45, 0, .1, 3.2, 'tile_red')
    k.box(0, w, -3.5, .9, 0, .1, 'lot')
    k.wall(0, w, .1, 3.2, -3.4, [(.6, 3.6, .1, 2.6)], 'plaster_grey', .1)
    k.window(.6, 3.6, .1, 2.6, -3.44, 'teal_dark', 'glass_shop', 4, (.4, .8))
    for x in (1.6, 2.5):
        k.box(x, x + .2, -3.38, -3.37, 1.3, 1.9, 'red_paper')
    water_tank(k, 2.4, -8, 13.2)


def yellow_house(k):
    w, d = 5.6, 14
    shell(k, w, d, 9.6, 'plaster_yellow', 'plaster_tan')
    fl = [3.5, 6.5]
    holes = [(x, x + 1.45, z + .95, z + 2.4) for z in fl for x in (.35, 2.1, 3.85)]
    k.wall(0, w, 3.2, 9.6, 0, holes, 'plaster_yellow', .15)
    for n, (a, b, c, e) in enumerate(holes):
        k.window(a, b, c, e, -.1, 'frame_white', 'glass_lit_b' if n in (1, 5) else 'glass_lit_a', 3, (.7,))
    for z in (3.3, 6.35, 9.45):
        k.box(0, w, 0, .1, z, z + .22, 'trim_tan')
    ac_unit(k, 2.2, .02, 4.0)
    for x in (.05, w - .05):
        k.tube((x, -.3, 9.6), (x, -.3, 11.4), .05, 'rail', 6)
    k.face([(-.2, .5, 11.1), (w + .2, .5, 11.1), (w + .2, -d / 2, 12.4), (-.2, -d / 2, 12.4)], 'metal_grey', (0, 0, 1))
    k.face([(-.2, -d - .3, 11.1), (w + .2, -d - .3, 11.1), (w + .2, -d / 2, 12.4), (-.2, -d / 2, 12.4)], 'metal_grey', (0, 0, 1))
    k.box(0, w, -d, -3, 9.6, 11.2, 'metal_cream')
    arcade(k, w, 'plaster_tan', 3)


def arcade(k, w, wall, n):
    for i in range(n):
        x = i * (w - .4) / (n - 1)
        k.box(x, x + .4, -.4, 0, .1, 3.25, wall)
    k.box(0, w, -3.5, .8, 0, .1, 'lot')
    k.box(0, w, -3.5, 0, 3.15, 3.3, wall)
    shop_shutters(k, w, -3.4, 3.2, max(1, round(w / 2.9)), 'shutter')


def mint_house(k):
    w, d = 5.0, 14
    k.box(0, w, -d, 0, 3.2, 14.2, 'metal_mint')
    k.box(-.15, w + .15, -d, .2, 14.2, 14.4, 'metal_grey')
    for z in (4.4, 7.4, 10.6):
        k.window(1.2, 3.8, z, z + 1.5, .04, 'frame_white', 'glass_lit_a', 3, (.7,))
    arcade(k, w, 'plaster_cream', 2)
    vertical_sign(k, .1, 3.9, 10.9, 1.05, 'sign_red', '活力養生館', .82, 'sign_white')


def vertical_sign(k, x, z0, z1, w, face, text, size, ink, font='kai'):
    light_box(k, x, x + .22, .25, .25 + w, z0, z1, face, 'frame_dark')
    n = len(text)
    step = (z1 - z0) / (n + .3)
    for i, ch in enumerate(text):
        both_sides(k, x, x + .22, .25 + w / 2, z1 - step * (i + .65), ch, font, min(size, step * .92), ink)
    for z in (z0 + .5, z1 - .5):
        k.tube((x + .11, 0, z), (x + .11, .25, z), .03, 'frame_dark', 6)


ROWS = []  # 每間街屋的位置，舊年份拿來掛當年的招牌
WALLS = ['plaster_white', 'plaster_cream', 'plaster_grey', 'tile_white', 'plaster_tan', 'tile_grey', 'concrete_light', 'tile_white']


def generic_row(k, w, floors, seed, sign=None, d=13):
    rnd = random.Random(seed)
    h = 3.4 + 3.1 * (floors - 1)
    wall = rnd.choice(WALLS)
    shell(k, w, d, h, wall, rnd.choice(['concrete_old', 'concrete_light', wall]))
    holes = []
    for i in range(floors - 1):
        z = 3.4 + 3.1 * i
        n = max(1, round(w / 2.2))
        for j in range(n):
            g = w / n
            holes.append((g * j + .35, g * (j + 1) - .35, z + .9, z + 2.4))
    k.wall(0, w, 3.2, h, 0, holes, wall, .16)
    for a, b, c, e in holes:
        k.window(a, b, c, e, -.1, rnd.choice(['frame_white', 'frame_brown', 'frame_dark']), rnd.choice(['glass_lit_a', 'glass_lit_a', 'glass_lit_b']), 3, (.7,))
        if rnd.random() < .3:
            ac_unit(k, a + .1, .02, c - .62)
    arcade(k, w, wall, 2)
    ROWS.append(k.m.copy())
    if sign:
        with k.part('y24'):
            vertical_sign(k, *sign)
    if rnd.random() < .7:
        water_tank(k, w * .5, -d * .6, h)
    if rnd.random() < .5:
        k.box(.3, w - .3, -d + .5, -d * .45, h, h + 2.6, rnd.choice(['metal_cream', 'metal_green', 'metal_grey']))


def osm_block(k, poly, seed, h=None, wall=None):
    """由 OpenStreetMap 輪廓長出來的房子：樓高是估的，臨路面才有店面。"""
    rnd = random.Random(seed)
    area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))) / 2
    floors = rnd.choice([1, 2]) if area < 45 else rnd.choice([2, 3, 3, 4, 4, 5])
    h = h or 3.4 + 3.1 * (floors - 1)
    floors = max(1, round((h - 3.4) / 3.1) + 1)
    wall = wall or rnd.choice(WALLS + ['metal_cream', 'metal_green'])
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))
    if area < 0:
        poly = poly[::-1]
    k.prism(poly, 0, h, wall, 'concrete_dark')
    for a, b in zip(poly, poly[1:] + poly[:1]):
        ln = math.hypot(b[0] - a[0], b[1] - a[1])
        if ln < 1:
            continue
        # 牆面朝 +Y 的局部座標：原點 b、X 往 a
        deg = math.degrees(math.atan2(a[1] - b[1], a[0] - b[0]))
        nx, ny = (b[1] - a[1]) / ln, (a[0] - b[0]) / ln
        mid = ((a[0] + b[0]) / 2 + nx * 5, (a[1] + b[1]) / 2 + ny * 5)
        front = any(dist_line(mid, line) < half + 2 for line, half in ROADS)
        with k.at(b[0], b[1], 0, deg):
            k.box(0, ln, -.15, 0, h, h + .7, wall)
            if ln < 2.2:
                continue
            n = max(1, round(ln / 2.6))
            g = ln / n
            for i in range(1, floors):
                z = 3.4 + 3.1 * (i - 1)
                for j in range(n):
                    if not front and rnd.random() < .55:
                        continue
                    k.window(g * j + g * .2, g * (j + 1) - g * .2, z + .9, z + 2.3, .04, 'frame_white', rnd.choice(['glass_lit_a', 'glass_lit_a', 'glass_lit_b']), 2, (.7,))
            if front:
                for j in range(n):
                    k.box(g * j + .2, g * (j + 1) - .2, 0, .05, 0, 2.6, rnd.choice(['shutter', 'shutter_dark', 'glass_shop']))
                k.box(.1, ln - .1, 0, .8, 2.85, 2.95, rnd.choice(['metal_green', 'metal_grey', 'paint_blue']))
                k.box(.3, ln - .3, .02, .14, 3.0, 3.6, rnd.choice(['blank_board', 'cloth_white', 'sign_cream', 'paint_green']))
    cx, cy = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
    if abs(area) > 60:
        water_tank(k, cx, cy, h)


def carport(k):
    a, b = w2l((13.2, -7.6)), w2l((16.6, -21.0))
    deg = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    ln, w = math.hypot(b[0] - a[0], b[1] - a[1]), 4.6
    lot = [w2l(p) for p in ((12.6, -4.8), (19.6, -3.2), (24.4, -13.5), (26.3, -21), (15.4, -21.8))]
    with k.part('city'):
        k.prism(lot, 0, .05, 'lot')
    with k.at(a[0], a[1], 0, deg):
        # 局部 X 沿慈生街往南，+Y 朝老家
        k.face([(-.6, -.4, 2.75), (ln, -.4, 2.75), (ln, w, 3.15), (-.6, w, 3.15)], 'metal_dark', (0, 0, 1))
        k.box(-.6, ln, -.42, -.38, 2.62, 2.78, 'rust')
        k.box(-.62, -.58, -.4, w, 2.7, 3.15, 'rust')
        for i in range(4):
            x = i * (ln - .3) / 3
            for y, top in ((0, 2.75), (w - .3, 3.05)):
                k.tube((x, y, 0), (x, y, top), .055, 'rust', 8)
                for s in range(7):
                    k.tube((x, y, .2 + s * .18), (x, y, .38 + s * .18), .066, 'mark_yellow' if s % 2 else 'black', 8)
            k.tube((x, 0, 2.7), (x, w, 3.08), .03, 'rust', 6)
            k.tube((x, 0, 2.4), (x, w, 2.75), .025, 'rust', 6)
            for t in range(7):
                y0, y1 = t * w / 7, (t + 1) * w / 7
                lo, hi = lambda y: 2.4 + .35 * y / w, lambda y: 2.7 + .38 * y / w
                k.tube((x, y0, lo(y0)), (x, y1, hi(y1)), .014, 'rust', 5)
        # 橫布條與租屋牌
        k.box(-.66, -.64, .5, 3.9, 2.0, 2.75, 'cloth_orange')
        k.text('開工大吉', 'kai', .52, (-.68, 2.2, 2.38), WEST, 'cloth_yellow')
        for y in (0, w - .3):
            k.box(-.12, -.1, y - .28, y + .28, 1.3, 2.25, 'cloth_white')
            for i, t in enumerate(('全新', '套房', '出租')):
                k.text(t, 'hei', .25, (-.14, y, 2.08 - i * .3), WEST, 'cloth_red')
        for x, y, c, kind in ((3.2, 2.2, 'car_silver', 'wagon'), (7.0, 2.1, 'car_gold', 'sedan'), (11.6, 2.0, 'car_black', 'sedan')):
            with k.at(x, y, .05, 90 if x > 5 else 82):
                car(k, c, kind)
    for i, (x, y) in enumerate(((-.8, -.9), (-1.3, -1.9), (-1.0, -3.0), (-1.9, -1.0), (-1.7, -3.6), (-.9, -10.2), (-1.3, -11.6), (-.9, -13.4))):
        k.blob((x, y, .16), .55, 'leaf' if i % 2 else 'leaf_dark', 70 + i, .5, .45)


def shop_strip(k):
    a, b = w2l((19.6, -48)), w2l((15.4, -22.4))
    deg = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    ln = math.hypot(b[0] - a[0], b[1] - a[1])
    with k.at(a[0], a[1], 0, deg):
        # +X 是北端（加水站），+Y 面慈生街
        d, x0 = 6.5, ln - 19.5
        k.box(x0, ln, -d, 0, 0, 5.4, 'metal_cream')
        k.face([(x0 - .3, .9, 5.15), (ln + .4, .9, 5.15), (ln + .4, -d - .3, 6.4), (x0 - .3, -d - .3, 6.4)], 'metal_grey', (0, 0, 1))
        k.box(x0 - .3, ln + .4, .82, .92, 5.0, 5.2, 'frame_dark')
        for x in (ln - 3.2, ln - 8.6, ln - 14.6):
            k.window(x - 1.6, x, 3.75, 4.75, .04, 'frame_white', 'glass_lit_b', 6, (.5,), .035)
        # 諾克斯加水站
        with k.part('y16_24'):
            x1, x2 = ln - 5.6, ln
            k.box(x1, x2, .02, .16, 2.75, 3.6, 'sign_green')
            k.box(x2 - 3.1, x2, .16, .17, 2.75, 3.6, 'sign_navy')
            k.text('24', 'hei', .55, (x2 - .5, .19, 3.18), FRONT, 'sign_yellow')
            k.text('諾克斯', 'kai', .55, (x2 - 2.0, .19, 3.18), FRONT, 'sign_white')
            k.text('自助加水站', 'hei', .42, (x1 + 1.25, .19, 3.18), FRONT, 'sign_white')
            k.face([(x1, .1, 2.75), (x2, .1, 2.75), (x2, 1.2, 2.3), (x1, 1.2, 2.3)], 'cloth_blue', (0, .4, 1))
            k.wall(x1, x2, 0, 2.7, .05, [(x1 + .2, x2 - .2, .15, 2.4)], 'frame_white', .15)
            k.window(x1 + .2, x1 + 1.3, .15, 2.4, 0, 'sign_navy', 'glass_shop', 1, (.8,))
            k.window(x1 + 1.3, x2 - 2.0, .15, 2.4, 0, 'frame_white', 'glass_shop', 2, (.82,))
            k.window(x2 - 2.0, x2 - .2, .15, 2.4, 0, 'frame_white', 'glass_shop', 1, (.6,))
            k.box(x2 - 1.95, x2 - .25, .02, .1, .2, .95, 'sign_blue')
            k.box(x2 - 1.95, x2 - .25, .02, .12, .95, 1.5, 'frame_white')
            for i in range(3):
                x = x2 - .55 - i * .55
                k.box(x - .12, x + .12, .12, .14, 1.15, 1.38, 'frame_dark')
                k.path([(x, .14, 1.1), (x + .02, .45, .7), (x - .05, .5, .3), (x + .1, .3, .12)], .02, 'black', 6)
            with k.at(ln - .1, 0, 0):
                light_box(k, 0, .3, .3, 2.6, 3.7, 4.75, 'sign_blue', 'frame_white')
                both_sides(k, 0, .3, 1.45, 4.22, '加水站', 'hei', .66, 'sign_yellow')
            # 面路口的側牆也是一整條招牌，下半截是水泥
            k.box(ln, ln + .06, -10.4, -.05, 0, 2.7, 'concrete_old')
            k.box(ln, ln + .16, -10.4, -.05, 2.75, 4.0, 'sign_green')
            k.box(ln + .16, ln + .17, -10.4, -6.6, 2.75, 4.0, 'sign_navy')
            k.text('24H', 'hei', .55, (ln + .19, -9.7, 3.38), EAST, 'sign_yellow')
            k.text('諾克斯', 'kai', .85, (ln + .19, -5.6, 3.42), EAST, 'sign_white')
            k.text('自助加水站', 'hei', .55, (ln + .19, -2.2, 3.42), EAST, 'sign_white')
        # 古早味
        with k.part('y24'):
            y1, y2 = ln - 11.4, ln - 5.7
            k.box(y1, y2, .02, .16, 2.75, 3.75, 'sign_red')
            k.text('手工古早味', 'hei', .56, ((y1 + y2) / 2, .19, 3.42), FRONT, 'sign_white')
            k.text('蘿蔔糕 蔥抓餅', 'hei', .34, ((y1 + y2) / 2, .19, 2.96), FRONT, 'sign_yellow')
            k.face([(y1, .1, 2.75), (y2, .1, 2.75), (y2, 1.5, 2.3), (y1, 1.5, 2.3)], 'plaster_tan', (0, .4, 1))
            k.box(y1 + .2, y2 - .2, .02, .06, .05, 2.5, 'shutter_dark')
            k.box(y1 + 1.2, y1 + 3.6, .5, 1.2, 0, .95, 'wood')
            for x in (y1 + 1.2, y1 + 3.55):
                k.box(x, x + .06, .5, 1.2, .95, 2.0, 'wood')
            k.box(y1 + 1.1, y1 + 3.7, .4, 1.3, 2.0, 2.08, 'wood')
            for i in range(4):
                k.box(y1 + 1.5 + i * .5, y1 + 1.75 + i * .5, 1.18, 1.2, 1.35, 1.9, 'cloth_yellow')
            with k.at(y2 - .2, 1.0, 0):
                k.tube((0, 0, 0), (0, 0, 2.5), .02, 'pvc', 6)
                k.box(-.65, 0, -.01, .01, .6, 2.45, 'cloth_red')
                k.vtext('蛋餅蔥抓餅', 'hei', .3, (-.33, .02, 2.2), FRONT, 'cloth_white', 1.15)
        # 後面幾間
        with k.part('y16_24'):
            for i, c in enumerate(('teal_dark', 'paint_blue')):
                x = ln - 15.4 - i * 4.0
                k.box(x, x + 3.7, .02, .06, .05, 2.5, 'shutter')
                k.face([(x, .1, 2.7), (x + 3.7, .1, 2.7), (x + 3.7, 1.4, 2.3), (x, 1.4, 2.3)], c, (0, .4, 1))
        # 北側紅邊白色鐵皮屋
        k.box(ln - 7, ln - .2, -15, -d - .1, 0, 5.4, 'metal_mint')
        g = [(ln - .15, -15, 5.4), (ln - .15, -d - .1, 5.4), (ln - .15, -10.8, 6.9)]
        k.face(g, 'metal_mint', (1, 0, 0))
        for p, q in ((g[0], g[2]), (g[2], g[1])):
            k.face([p, q, (ln - 7, q[1], q[2]), (ln - 7, p[1], p[2])], 'metal_grey', (0, 0, 1))
            k.tube(p, q, .12, 'cloth_red', 6)
        for y in (-15, -d - .1):
            k.tube((ln - .12, y, 0), (ln - .12, y, 5.4), .12, 'cloth_red', 6)


def cake_ad(k):
    """對面那面喜餅廣告牆。"""
    a, b = w2l((32.3, 19.4)), w2l((28.5, 29.8))
    deg = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    ln, h, d = math.hypot(b[0] - a[0], b[1] - a[1]), 18.4, 6.2
    with k.at(a[0], a[1], 0, deg):
        k.box(0, ln, -d, 0, 0, h, 'plaster_cream', 'w')
        k.box(.2, ln - .2, -d + .2, -.2, h, h + .02, 'concrete_dark')
        k.box(0, ln, -.15, 0, h, h + .7, 'plaster_cream')
        # 直書由右往左；從路口看，右手邊是 -X
        for f, t in ((.40, '訂婚禮餅'), (.57, '彌月蛋糕'), (.74, '生日蛋糕')):
            k.vtext(t, 'hei', 1.55, (ln * f, .02, h - 1.7), FRONT, 'paint_green', 1.08)
            k.disc((ln * f, .02, h - 8.2), .2, 'paint_green', (0, 1, 0))
        for f, t, pitch in ((.40, '鹹煮芋泥', 1.1), (.57, '廣東魯味', 1.1), (.74, '鳳凰酥', 1.65)):
            k.vtext(t, 'hei', 1.4, (ln * f, .02, h - 9.6), FRONT, 'paint_blue', pitch)
        with k.part('y24'):
            k.vtext('麵包', 'kai', 1.2, (ln * .14, .02, h - 13.4), FRONT, 'paint_red', 1.05)
        # 廢棄鐵架與爬滿的藤蔓
        for x in (ln * .28, ln * .82):
            for dx in (0, .4):
                k.tube((x + dx, 1.6, 2.5), (x + dx, 1.6, 9.6), .04, 'rust', 6)
            for i in range(9):
                k.tube((x + .4 * (i % 2), 1.6, 3 + i * .75), (x + .4 * (1 - i % 2), 1.6, 3.75 + i * .75), .025, 'rust', 5)
        with k.part('y24'):
            rnd = random.Random(8)
            for i in range(46):
                t = (i / 45) ** .8
                j = lambda a: rnd.uniform(-a, a)
                k.blob((ln * (.62 - .32 * t) + j(.38), 1.6 + j(.3), 3.2 + 6.4 * t ** 1.25 + j(.4)), rnd.uniform(.2, .42) + .16 * t, rnd.choice(['leaf', 'leaf', 'leaf_dark']), 160 + i, .8, .45)
        # 面中正路那側
        with k.at(0, -d, 0, 90):
            for z in (3.6, 6.7, 9.8, 12.9, 15.6):
                for x in (.5, 3.2):
                    k.window(x, x + 2.2, z + .6, z + 2.0, .04, 'frame_white', 'glass_lit_b' if (z + x) % 2 > 1 else 'glass_lit_a', 3, (.7,))
                k.box(0, d, 0, .5, z - .1, z + .1, 'plaster_white')
            k.box(0, d, -.1, .003, 0, h, 'plaster_white')
            with k.part('y24'):
                k.box(.3, d - .3, .02, .08, .1, 2.8, 'shutter')
                vertical_sign(k, .4, 5.0, 12.5, 1.3, 'sign_green', '王厚坤', 1.2, 'sign_white')
        water_tank(k, ln * .6, -3, h)
    # 前面的老磚房
    p = w2l((14.2, 13.6))
    with k.at(p[0], p[1], 0, 4):
        k.box(0, 5.2, .5, 5.5, 0, 2.8, 'brick')
        k.box(5.2, 12.5, 0, 5.0, 0, 2.9, 'plaster_white')
        k.face([(-.3, -.6, 2.7), (12.9, -.6, 2.7), (12.9, 3.0, 4.2), (-.3, 3.0, 4.2)], 'rust_sheet', (0, 0, 1))
        k.face([(-.3, 6.2, 2.9), (12.9, 6.2, 2.9), (12.9, 3.0, 4.2), (-.3, 3.0, 4.2)], 'metal_dark', (0, 0, 1))
        for i in range(3):
            k.box(5.8 + i * 2.2, 6.9 + i * 2.2, -.04, 0, 0, 2.2, 'wood')
        for i in range(9):
            with k.part('y24'):
                k.blob((-.6 + i * .75, 1.6 + (i % 3) * .9, 3.8 + (i % 2) * .15), .85, 'leaf', 120 + i, .4)
        for i in range(5):
            with k.part('y24'):
                k.blob((-1.0 + i * .8, -.3, .35), .7, 'leaf', 150 + i, .7)


def corner_tower(k):
    """路口東北的白磁磚樓，斜斜的綠色遮雨棚。"""
    p = w2l((9.4, 21.5))
    with k.at(p[0], p[1], 0, 90 - ROT + 6):
        # +X 往北，+Y 朝慈生街
        w, d, h = 12.5, 5.0, 14.6
        k.box(0, w, -d, 0, 0, h, 'tile_white')
        k.box(4.6, w - .2, -d + .2, -.2, h, h + .03, 'concrete_dark')
        k.box(0, w, -.18, 0, h, h + .9, 'tile_white')
        k.box(0, 4.5, -d, -d + 2.4, h, h + 3.6, 'tile_white')
        k.box(-.03, 0, -d, 0, 0, 4.2, 'tile_grey', 'e')
        for z in (5, 8, 11):
            k.box(-.05, 0, -d + 1.6, -d + 2.0, z, z + 2.0, 'glass_lit_b')
        for z in (4.4, 7.7, 11.0):
            for x in (.8, 4.4, 8.4):
                k.window(x, x + 2.4, z + .7, z + 2.2, .04, 'frame_brown', 'glass_lit_b' if (x + z) % 3 > 2 else 'glass_lit_a', 4, (.7,))
            with k.part('y16_24'):
                k.face([(-.2, .05, z + 2.9), (w, .05, z + 2.9), (w, 1.6, z + 2.4), (-.2, 1.6, z + 2.4)], 'teal_dark', (0, .3, 1))
        for x in (.3, 4.4, 8.5):
            k.box(x, x + 3.6, 0, .06, .1, 3.0, 'shutter')
        k.face([(0, .05, 3.6), (w, .05, 3.6), (w, 1.8, 3.2), (0, 1.8, 3.2)], 'metal_dark', (0, .3, 1))
        water_tank(k, 1.4, -d + 1.2, h + 3.6)


def paint_shop(k):
    """路口西南的油漆行與角落的水塔棚。"""
    p = w2l((-7.4, -5.0))
    with k.at(p[0], p[1], 0, 180 - ROT + 4):
        k.m = k.m @ __import__('mathutils').Matrix.Translation((-9.0, 0, 0))
        # +X 往西，+Y 朝中正路（世界北）……轉 180 後 +Y 朝南，因此店面做在 -Y
        w, d = 9.0, 11.0
        k.box(0, w, 0, d, 0, 6.6, 'metal_cream')
        k.box(0, w, -.02, 0, 3.0, 3.2, 'frame_dark')
        k.box(.4, w - .4, -.05, 0, .05, 2.8, 'interior')
        k.box(.4, w - .4, -.6, 0, 2.85, 2.95, 'metal_cream')
        with k.at(w, 0, 0, 180):
            k.window(.8, 4.2, 3.8, 5.6, .05, 'frame_dark', 'glass_lit_b', 3, (.6,))
            k.window(4.8, 8.2, 3.8, 5.6, .05, 'frame_dark', 'glass_lit_a', 3, (.6,))
            vertical_sign(k, 4.4, 3.0, 8.6, 1.3, 'sign_red', '品牌油漆', 1.05, 'sign_white')
            rnd = random.Random(9)
            for i in range(26):
                x, r = .8 + (i % 13) * .58, i // 13
                k.tube((x, .35 - r * .1, .02 + r * .42), (x, .35 - r * .1, .4 + r * .42), .19, rnd.choice(['cloth_white', 'paint_blue', 'cloth_red', 'cloth_green']), 10, True)
        k.face([(-.3, -.4, 6.5), (w + .3, -.4, 6.5), (w + .3, d, 7.9), (-.3, d, 7.9)], 'metal_grey', (0, 0, 1))
        k.box(-.3, w + .3, -.46, -.38, 6.38, 6.62, 'cloth_red')
    q = w2l((.2, -7.8))
    with k.at(q[0], q[1], 0, 80 - ROT + 180):
        # 綠色鐵皮小棚，+Y 朝慈生街
        k.box(0, 5.4, -3.0, 0, 0, 2.7, 'metal_green')
        k.face([(-.3, .4, 2.65), (5.8, .4, 2.65), (5.8, -3.2, 3.2), (-.3, -3.2, 3.2)], 'metal_cream', (0, 0, 1))
        k.box(1.2, 3.4, 0, .06, .7, 2.1, 'interior')
        for i in range(4):
            k.tube((1.5 + i * .5, .1, .9), (1.5 + i * .5, .1, 1.9), .13, 'paint_blue', 10, True)
        k.path([(1.6, .1, .9), (1.5, .4, .4), (1.7, .55, .1), (2.3, .5, .12), (2.4, .2, .8)], .025, 'paint_green', 6)
        light_box(k, 4.8, 5.0, .0, .9, 3.3, 6.0, 'sign_white', 'frame_dark')
        for i, ch in enumerate('九鼎油漆'):
            both_sides(k, 4.8, 5.0, .45, 5.6 - i * .6, ch, 'kai', .55, 'sign_ink')


def fruit_corner(k):
    """路口西北：四樓磁磚大樓，一樓掛綠帆布的水果攤，旁邊紅磚與白色街屋。"""
    osm_block(k, [w2l(p) for p in ((-11.5, 9.8), (-5.2, 10.2), (-2.6, 12.6), (-3.4, 21), (-11.5, 21))], 5, 13.0, 'tile_white')
    osm_block(k, [w2l(p) for p in ((-18.2, 9.6), (-11.6, 9.8), (-11.6, 22), (-18.2, 22))], 6, 13.0, 'tile_red')
    osm_block(k, [w2l(p) for p in ((-25.5, 9.3), (-18.3, 9.6), (-18.3, 23), (-25.5, 23))], 7, 16.0, 'plaster_white')
    a, b = w2l((-9.5, 9.9)), w2l((-2.0, 12.0))
    deg = math.degrees(math.atan2(a[1] - b[1], a[0] - b[0]))
    ln = math.hypot(b[0] - a[0], b[1] - a[1])
    with k.at(b[0], b[1], 0, deg):
        with k.part('y24'):
            k.face([(-.4, .1, 3.3), (ln, .1, 3.3), (ln, 1.6, 2.7), (-.4, 1.6, 2.7)], 'awning_green', (0, .4, 1))
            k.face([(-.4, 1.6, 2.7), (ln, 1.6, 2.7), (ln, 1.65, 2.2), (-.4, 1.65, 2.2)], 'awning_green', (0, 1, 0))
            rnd = random.Random(21)
            for i in range(7):
                x = .3 + i * 1.0
                k.box(x, x + .8, .5, 1.2, 0, .45, rnd.choice(['cloth_yellow', 'paint_blue', 'awning_green']))
                for j in range(6):
                    k.blob((x + .15 + (j % 3) * .25, .68 + (j // 3) * .3, .5), .13, rnd.choice(['cloth_orange', 'gold', 'cloth_red', 'leaf']), i * 9 + j, 1, .05)
        with k.part('y16_24'):
            light_box(k, 1.6, 1.85, .1, 3.1, 5.0, 6.7, 'sign_navy', 'frame_white')
            k.box(1.585, 1.865, .14, 3.06, 5.04, 5.5, 'sign_white')
            both_sides(k, 1.585, 1.865, 1.6, 6.33, '財團法人金生', 'hei', .36, 'sign_white')
            both_sides(k, 1.585, 1.865, 1.6, 5.83, '文教獎助基金會', 'hei', .36, 'sign_white')


def north_row(k):
    """中正路北側東段的街屋，門面朝馬路。"""
    pts = [p for p in resample(main, .25) if p[0] > 23]
    i = 0
    for n, (w, fl, sign) in enumerate(((5.2, 5, None), (5.0, 3, (.1, 4.0, 9.0, 1.0, 'sign_red', '鐘錶', .85, 'sign_white')), (5.4, 4, None), (5.0, 4, (.1, 4.0, 10.0, 1.0, 'sign_green', '書局', .85, 'sign_white')), (5.2, 3, None), (4.8, 5, None), (5.0, 3, None))):
        j = i + round(w / .25)
        if j >= len(pts) or pts[j][0] > RECT[1] - 2:
            break
        a, b = pts[i], pts[j]
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        off = MAIN_HALF + 1.5
        x, y = b[0] - math.sin(ang) * off, b[1] + math.cos(ang) * off
        depth = min(12, RECT[3] - y - 2.5)
        if depth < 5:
            break
        with k.at(x, y, 0, math.degrees(ang) + 180):
            generic_row(k, w - .05, fl, 60 + n, sign, depth)
        i = j


def filler(k):
    """後排街廓：看不到實景的地方只放簡單量體和樹，不裝成有根據。"""
    rnd = random.Random(4)
    for i, (x, y, w, d) in enumerate(((-43.5, -39, 7, 11), (-36, -39, 8, 10), (-43, -26, 10, 9))):
        osm_block(k, [(x, y), (x + w, y), (x + w, y + d), (x, y + d)], 300 + i, rnd.choice([6.5, 9.6]))
    for i in range(16):
        x, y = rnd.uniform(1, 21), rnd.uniform(33, 38.5)
        k.tube((x, y, 0), (x, y, 2.6), .14, 'wood', 7)
        for j in range(3):
            k.blob((x + rnd.uniform(-.9, .9), y + rnd.uniform(-.7, .7), 3 + rnd.uniform(-.2, 1.2)), rnd.uniform(1.0, 1.5), rnd.choice(['leaf', 'leaf_dark']), 500 + i * 5 + j)
    k.flat_poly([(-1, 31.5), (22, 31.5), (22, 39.8), (-1, 39.8)], .02, 'grass')
    # 中山路南側往八卦山方向的樹
    for i in range(18):
        x, y = rnd.uniform(-42, 24), rnd.uniform(-126, -122)
        k.tube((x, y, 0), (x, y, 3.4), .18, 'wood', 7)
        for j in range(3):
            k.blob((x + rnd.uniform(-1.1, 1.1), y + rnd.uniform(-.6, .6), 4 + rnd.uniform(-.3, 1.6)), rnd.uniform(1.3, 1.9), rnd.choice(['leaf', 'leaf_dark']), 800 + i * 5 + j)


INSURANCE = 533105490


def insurance_tower(k):
    """中山路二段的明台產物保險：西端是圓弧大樓。位置由三個街景站位交叉定出，跟地圖輪廓吻合。"""
    c, r, h = (43.0, -110.5), 11.0, 38.0
    # 後面相連的樓，街景看不清楚，只照地圖輪廓放簡單量體
    wing = clip([(47, -101.1), (49, -96), (63.6, -101.3), (64.7, -105), (70.9, -104.9), (78, -110), (97, -113), (86, -142), (46, -127)], (RECT[0], RECT[1] - .4, RECT[2] + .4, RECT[3]))
    osm_block(k, wing, INSURANCE, 22.0, 'plaster_white')
    k.tube((*c, 0), (*c, h), r, 'plaster_white', 56, True)
    k.tube((*c, h), (*c, h + .6), r + .12, 'plaster_grey', 56, True)
    k.tube((*c, h + .6), (*c, h + 3.2), 4.2, 'plaster_grey', 24, True)

    def on_wall(deg, z, out=0.0):
        a = math.radians(deg)
        return (c[0] + math.cos(a) * (r + out), c[1] + math.sin(a) * (r + out), z)

    def patch(a0, a1, z0, z1, mat, out=.05):
        for i in range(4):
            p, q = a0 + (a1 - a0) * i / 4, a0 + (a1 - a0) * (i + 1) / 4
            n = on_wall((p + q) / 2, 0)
            k.face([on_wall(p, z0, out), on_wall(q, z0, out), on_wall(q, z1, out), on_wall(p, z1, out)], mat, (n[0] - c[0], n[1] - c[1], 0))

    rnd = random.Random(9)
    for f in range(8):
        z = 3.6 + f * 3.55
        # 樓梯間的小窗、正面一排陽台、背面的窗
        for a0, a1 in ((88, 95), (210, 222), (228, 240), (246, 258), (40, 52), (58, 70)):
            patch(a0, a1, z + .9, z + 2.4, rnd.choice(['glass_lit_a', 'glass_lit_a', 'glass_lit_b']))
        patch(139, 161, z + .7, z + 2.7, 'interior')
        patch(139, 161, z + .7, z + 1.5, 'plaster_grey', .5)
        patch(139, 161, z + 2.7, z + 2.9, 'plaster_white', .5)
    k.box(38, 45, c[1] + r - 2.5, c[1] + r + 1.6, 0, h - 4.5, 'plaster_white')
    for f in range(8):
        k.window(39.2, 40.6, 4.4 + f * 3.55, 5.9 + f * 3.55, c[1] + r + 1.64, 'frame_dark', 'glass_lit_a', 1, ())
    # 2016 年街景上這棟是全白的，沒有字
    for part in ('y09', 'y24'):
        with k.part(part):
            for i, ch in enumerate('明台產物保險'):
                deg = 133 + i * 12
                a = math.radians(deg)
                k.text(ch, 'hei', 2.15, on_wall(deg, 34.2, .06), (-math.sin(a), math.cos(a), 0), 'sign_navy')
            # 紅藍菱形標誌
            n = (math.cos(math.radians(120)), math.sin(math.radians(120)), 0)
            for ds, mat in ((-5.5, 'sign_red'), (5.5, 'sign_navy')):
                k.face([on_wall(120, 35.6, .07), on_wall(120 + ds, 34.4, .07), on_wall(120, 33.2, .07)], mat, n)
    # 臨中山路的矮牆和樹籬
    k.box(20.5, 63, -95.4, -95.1, 0, 1.0, 'plaster_grey')
    for i in range(16):
        k.blob((22 + i * 2.6, -96.2, 1.0), 1.0, 'leaf_dark' if i % 3 else 'leaf', 700 + i, .8)


def on_lane(line, s, offset, reverse=False):
    pts = resample(line, .5)
    i = min(range(len(pts)), key=lambda j: math.hypot(pts[j][0] - s[0], pts[j][1] - s[1]))
    p, q = pts[i], pts[min(i + 1, len(pts) - 1)]
    dx, dy = q[0] - p[0], q[1] - p[1]
    n = math.hypot(dx, dy)
    side_sign = 1 if reverse else -1
    pos = (p[0] - dy / n * offset * side_sign, p[1] + dx / n * offset * side_sign)
    return pos, math.degrees(math.atan2(dy, dx)) - 90 + (180 if reverse else 0)


def tower(k):
    with k.at(51, -8, 0, 0):
        w, d, h, f = 13, 12, 41, 13
        k.box(0, w, -d, 0, 0, h * .55, 'plaster_pink')
        k.box(0, w, -d, 0, h * .55, h, 'plaster_grey')
        k.box(3, 7, -d + 3, -3, h, h + 4, 'plaster_grey')
        k.tube((5, -6, h + 4), (5, -6, h + 4.8), 2.2, 'plaster_pink', 16, True)
        for ang, ln, ox, oy in ((0, w, 0, 0), (90, d, 0, -d), (180, w, w, -d), (-90, d, w, 0)):
            with k.at(ox, oy, 0, ang):
                rnd = random.Random(ang + 5)
                for i in range(1, f):
                    z = h * i / f
                    for x in (1, 4.2, 7.4, 10):
                        if x + 1.6 < ln:
                            k.window(x, x + 1.7, z + .8, z + 2.2, .05, 'frame_white', rnd.choice(['glass_lit_a', 'glass_lit_b', 'glass_lit_a']), 2, (.65,))
                for x in (0, 3.3, 6.5, 9.4):
                    k.box(x, x + .5, 0, .45, 3, h, 'plaster_white')


def wheel(k, x, y, r=.31, w=.2):
    k.tube((x - w / 2, y, r), (x + w / 2, y, r), r, 'tyre', 16, True)
    for s in (-1, 1):
        k.disc((x + s * (w / 2 + .006), y, r), r * .62, 'steel', (s, 0, 0), 12)


def car(k, paint, kind='sedan'):
    """車頭朝 +Y，中心在原點。"""
    L, w = 4.5, .86
    if kind == 'wagon':
        body = [(-2.25, .3), (-2.28, .85), (-2.1, 1.0), (1.05, .98), (2.0, .78), (2.25, .6), (2.25, .3)]
        cab = [(-2.1, 1.0), (-1.9, 1.52), (.25, 1.55), (1.2, .97)]
    else:
        body = [(-2.25, .3), (-2.28, .88), (-1.55, .97), (1.0, .93), (2.0, .78), (2.25, .6), (2.25, .3)]
        cab = [(-1.7, .96), (-1.0, 1.42), (.2, 1.44), (1.1, .93)]
    for prof, ww, mat, tw in ((body, w, paint, w - .04), (cab, w - .06, 'car_glass', w - .2)):
        zmax = max(p[1] for p in prof)
        zmin = min(p[1] for p in prof)
        hw = lambda z: ww + (tw - ww) * (z - zmin) / (zmax - zmin)
        vs = [(-hw(z), y, z) for y, z in prof] + [(hw(z), y, z) for y, z in prof]
        n = len(prof)
        k.face(vs[:n], mat, (-1, 0, .1)); k.face(vs[n:], mat, (1, 0, .1))
        for i in range(n):
            j = (i + 1) % n
            a, b = prof[i], prof[j]
            nrm = (0, -(b[1] - a[1]), b[0] - a[0])
            k.face([vs[i], vs[j], vs[n + j], vs[n + i]], mat, nrm)
    r0, r1 = cab[1], cab[2]
    k.box(-w + .2, w - .2, r0[0], r1[0], r1[1] - .02, r1[1] + .03, paint)
    for sx in (-1, 1):
        for (ya, za), (yb, zb) in ((cab[0], cab[1]), (cab[2], cab[3]), ((-.35, .96), (-.35, 1.46))):
            k.tube((sx * (w - .07), ya, za), (sx * (w - .21), yb, zb), .035, paint, 6) if za < zb else k.tube((sx * (w - .21), ya, za), (sx * (w - .07), yb, zb), .035, paint, 6)
        for y in (-1.38, 1.38):
            wheel(k, sx * (w - .08), y)
        k.box(sx * w, sx * (w + .16), .75, .9, .95, 1.07, paint)
        k.box(sx * .45, sx * .8, 2.18, 2.27, .58, .72, 'lamp_glow')
        k.box(sx * .5, sx * .82, -2.3, -2.24, .7, .84, 'tail_red')
    k.box(-.4, .4, 2.2, 2.27, .42, .6, 'black')
    k.box(-.19, .19, 2.27, 2.29, .36, .46, 'cloth_white')
    k.box(-.19, .19, -2.3, -2.27, .5, .6, 'cloth_white')


def scooter(k, paint):
    for y in (-.62, .62):
        k.tube((-.05, y, .24), (.05, y, .24), .24, 'tyre', 14, True)
        k.tube((-.056, y, .24), (.056, y, .24), .13, 'steel', 10, True)
    k.box(-.15, .15, -.85, -.12, .32, .68, paint)
    k.box(-.14, .14, -.78, -.05, .68, .78, 'black')
    k.box(-.15, .15, -.12, .38, .22, .3, 'frame_dark')
    k.face([(-.18, .38, .25), (.18, .38, .25), (.16, .55, .88), (-.16, .55, .88)], paint)
    k.box(-.16, .16, .5, .62, .5, .92, paint)
    k.tube((0, .62, .24), (0, .48, 1.0), .03, 'steel', 6)
    k.tube((-.3, .46, 1.02), (.3, .46, 1.02), .02, 'black', 6)
    k.disc((0, .63, .8), .07, 'lamp_glow', (0, 1, 0), 10)
    for s in (-1, 1):
        k.tube((s * .26, .46, 1.02), (s * .33, .5, 1.22), .008, 'black', 4)
        k.disc((s * .33, .49, 1.24), .055, 'car_glass', (0, -1, 0), 8)


def streetlight(k, p, deg, h=8.0, arm=2.4):
    with k.at(p[0], p[1], 0, deg):
        k.tube((0, 0, 0), (0, 0, h * .8), .09, 'steel', 10, False, .07)
        k.path([(0, 0, h * .8), (.3, 0, h * .92), (.9, 0, h), (arm, 0, h + .15)], .05, 'steel', 8)
        k.box(arm - .15, arm + .6, -.12, .12, h + .08, h + .2, 'frame_dark')
        k.box(arm - .05, arm + .5, -.09, .09, h + .06, h + .08, 'lamp_glow')
        k.lamps.append(tuple(k.m @ __import__('mathutils').Vector((arm + .2, 0, h - .1))))


def traffic_light(k, p, deg, on, h=5.6, arm=3.4):
    with k.at(p[0], p[1], 0, deg):
        k.tube((0, 0, 0), (0, 0, h), .09, 'steel', 10)
        k.path([(0, 0, h - .5), (.5, 0, h), (arm, 0, h)], .05, 'steel', 8)
        k.box(arm - .7, arm + .7, -.12, .12, h - .24, h + .24, 'black')
        for sy in (-1, 1):
            for i, c in enumerate(('light_red', 'light_off', 'light_green')):
                lit = c if c == on else 'light_off'
                k.disc((arm - .45 + i * .45, sy * .135, h), .16, lit, (0, sy, 0), 14)
                k.box(arm - .62 + i * .45, arm - .28 + i * .45, sy * .12, sy * .3, h + .16, h + .19, 'black')


def utility_pole(k, p, h=10.5):
    k.tube((p[0], p[1], 0), (p[0], p[1], h), .16, 'concrete_light', 12, True, .11)
    for i in range(8):
        z = .3 + i * .22
        k.tube((p[0], p[1], z), (p[0], p[1], z + .22), .175, 'mark_yellow' if i % 2 else 'black', 12)
    for z in (h - .5, h - 1.5):
        k.box(p[0] - .8, p[0] + .8, p[1] - .05, p[1] + .05, z, z + .1, 'steel')


def furniture(k):
    streetlight(k, w2l((11.6, -8.6)), 75)
    traffic_light(k, w2l((12.4, -4.6)), 150, 'light_red')
    streetlight(k, w2l((9.8, 14.0)), -110)
    traffic_light(k, w2l((-1.6, 11.4)), -20, 'light_red')
    traffic_light(k, w2l((13.6, 12.4)), -120, 'light_green')
    streetlight(k, (21, 1.6), 90)
    streetlight(k, (40, 1.0), 90)
    streetlight(k, w2l((-22, -6.2)), 70)
    streetlight(k, w2l((14.5, -33)), 160)
    poles = [w2l((2.2, -6.2)), w2l((14.8, 13.2)), (24, 16.2), (48, 17.5), w2l((-26, 8.6)), w2l((5.9, -36))]
    for p in poles:
        utility_pole(k, p)
    for a, b in ((0, 1), (1, 2), (2, 3), (4, 1), (0, 5), (4, 0)):
        for dx, z in ((-.6, 10.1), (.6, 10.1), (0, 9.1)):
            k.wire((poles[a][0] + dx, poles[a][1], z), (poles[b][0] + dx, poles[b][1], z), .8 + dx * .2)
    k.wire((poles[1][0], poles[1][1], 9.1), (4.66, 1.2, 9.9), .5)
    k.wire((poles[0][0], poles[0][1], 9.1), (.0, -.1, 13.0), .5)


def vehicles(k):
    for near, off, rev, c, kind in (((14, 8), 4.9, False, 'car_silver', 'sedan'), ((23, 8), 4.9, False, 'car_white', 'wagon'), ((36, 8), 1.9, False, 'car_blue', 'sedan'), ((44, 10), 1.9, True, 'car_white', 'sedan'), ((-32, 14), 1.9, True, 'car_black', 'wagon'), ((-37, 14), 4.8, False, 'car_blue', 'wagon')):
        (x, y), deg = on_lane(main, near, off, rev)
        with k.at(x, y, .02, deg):
            car(k, c, kind)
    p = w2l((8.9, -7.4))
    with k.at(p[0], p[1], .02, 8):
        car(k, 'car_black')
    spots = [(3.0, -2.6, 170, 'scooter_red'), (17.6, 1.5, 20, 'car_black'), (18.6, 1.4, 15, 'car_silver'), (26.4, 1.6, 12, 'scooter_red'), (27.3, 1.6, 8, 'car_white'), (28.2, 1.6, 14, 'car_black')]
    a = w2l((14.4, -5.6))
    spots += [(a[0] + i * .8, a[1] - i * .1, 150, c) for i, c in enumerate(('car_silver', 'car_black', 'car_white'))]
    b = w2l((11.4, 24))
    spots += [(b[0] - 3.9, b[1] + i * 1.0, 60, c) for i, c in enumerate(('car_black', 'car_white', 'scooter_red'))]
    for x, y, deg, c in spots:
        with k.at(x, y, .12 if -4 < y < .9 and 0 < x < 5 else .02, deg):
            scooter(k, c)


def trees(k):
    rnd = random.Random(11)
    for i in range(20):
        x, y = rnd.uniform(-1, 19), rnd.uniform(-29, -20)
        r, h = rnd.uniform(1.5, 2.6), rnd.uniform(2.6, 5.0)
        k.tube((x, y, 0), (x, y, h), .16, 'wood', 7)
        for j in range(4):
            k.blob((x + rnd.uniform(-1.1, 1.1), y + rnd.uniform(-1.1, 1.1), h + rnd.uniform(-.2, 1.6)), r * rnd.uniform(.6, .9), rnd.choice(['leaf', 'leaf_dark']), i * 7 + j)
    k.flat_poly([(-2, -30), (20, -30), (20, -18.3), (0, -18.3)], .03, 'grass')


def nudge(poly):
    """OSM 輪廓跟路寬有幾公尺誤差：壓到馬路就往外推，推超過 7 公尺就放棄。"""
    for line, half in ((r, w + 1.2) for r, w in ROADS * 2):
        cx, cy = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
        near = min(resample(line, .5), key=lambda q: math.hypot(q[0] - cx, q[1] - cy))
        dx, dy = cx - near[0], cy - near[1]
        n = math.hypot(dx, dy) or 1
        dx, dy = dx / n, dy / n
        moved = 0
        while min(dist_line(p, line) for p in poly) < half:
            poly = [(x + dx * .5, y + dy * .5) for x, y in poly]
            moved += .5
            if moved > 7:
                return None
    return poly


def build(k, osm_path):
    ground(k)
    x = 4.8
    for fn, w in ((pet_salon, 5.8), (balcony_house, 4.4), (yellow_house, 5.6), (mint_house, 5.0)):
        with k.at(x, 0, 0), k.part('y24' if fn is mint_house else 'city'):
            fn(k)
        x += w + .02
    for i, (w, fl, sign) in enumerate((
        (5.2, 4, (.1, 4.0, 11.4, 1.0, 'sign_orange', '犁記餅店', .85, 'sign_ink')), (4.8, 3, None),
        (5.0, 5, None), (5.0, 3, None), (5.2, 4, (.1, 4.0, 9.0, 1.0, 'sign_navy', '眼鏡', .85, 'sign_white')), (4.6, 4, None), (5.0, 3, None),
    )):
        if x + w > RECT[1]:
            break
        with k.at(x, -.15 * i, 0, .8 * i):
            generic_row(k, w, fl, 40 + i, sign, 7.4 if x + w > 49 else 13)
        x += w + .05
    with k.part('y24'):
        carport(k)
        paint_shop(k)
        vehicles(k)
    shop_strip(k)
    cake_ad(k)
    corner_tower(k)
    tower(k)
    fruit_corner(k)
    insurance_tower(k)
    north_row(k)
    filler(k)
    furniture(k)
    trees(k)
    keep_out = [
        (-10, 70, -22, 6), (-14, 21, -30, 0),
    ]
    manual = [w2l(p) for p in ((22, 16), (30, 25), (35, 24), (11, 28), (12, 34), (-3, -11), (17, -30), (19, -42), (21, 17), (-7, 15), (-15, 15), (-22, 15), (40, 26))]
    n = 0
    for e in json.load(open(osm_path))['elements']:
        if 'building' not in e['tags'] or e['id'] == INSURANCE:
            continue
        poly = [w2l(((g['lon'] - 120.5486522) * 111320 * math.cos(math.radians(24.0838126)), (g['lat'] - 24.0838126) * 110750)) for g in e['geometry'][:-1]]
        cx, cy = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
        if not (RECT[0] < cx < RECT[1] and RECT[2] < cy < RECT[3]):
            continue
        if any(a < cx < b and c < cy < d for a, b, c, d in keep_out):
            continue
        poly = nudge(poly)
        if poly is None:
            continue
        cx, cy = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
        samples = [((a[0] + (b[0] - a[0]) * t), (a[1] + (b[1] - a[1]) * t)) for a, b in zip(poly, poly[1:] + poly[:1]) for t in (0, .25, .5, .75)]
        if any(dist_line(p, line) < half + .2 for p in samples for line, half in ROADS):
            continue
        if any(math.hypot(m[0] - p[0], m[1] - p[1]) < 5.5 for m in manual for p in samples + [(cx, cy)]):
            continue
        poly = clip(poly, (RECT[0] + .4, RECT[1] - .4, RECT[2] + .4, RECT[3] - .4))
        if len(poly) >= 3:
            osm_block(k, poly, e['id'], 9.6 if e['id'] == 529621011 else 13.0 if cx > 0 and -45 < cy < -18 else None, 'concrete_light' if 0 < cx < 24 and -45 < cy < -18 else 'concrete_old' if e['id'] == 529617644 else None)
            n += 1
    print('OSM_BLOCKS', n)
