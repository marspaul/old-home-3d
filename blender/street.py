"""街區。世界座標＝街景點為原點的東/北公尺，W2L 轉成老家座標。"""
import json
import math
import random

from cars import car, scooter, wheel
from home import EAST, FRONT, WEST, ac_unit, both_sides, light_box, pot_plant, scaled

O, ROT = (20.6, -1.6), 20
C, S = math.cos(math.radians(ROT)), math.sin(math.radians(ROT))
RECT = (-44, 66, -128, 40)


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


# 中正路與慈生街的中線：近處由三個年代的街景量出，遠處照 OpenStreetMap，都是老家座標
main = [(-75.2, 29.07), (-41.0, 17.7), (-24.0, 12.3), (-17.8, 10.4), (-9, 8.6), (-2, 7.95), (7.1, 7.8), (19.46, 8.1), (43.64, 7.63), (97.55, 6.63)]
side = [(-1.6, 82.1), (-4.83, 51.35), (-7.5, 34.4), (-11.0, 20), (-12.2, 14), (-13.0, -1.5), (-13.2, -5.2), (-14.5, -12.7), (-15.95, -18.7), (-17.25, -27.9), (-19.9, -46), (-20.6, -52), (-26.5, -78.9), (-26.9, -89.6)]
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
    ribbon(k, s, -SIDE_HALF, SIDE_HALF, .016, 'asphalt')
    ribbon(k, b, -BACK_HALF, BACK_HALF, .02, 'asphalt')
    in_side = lambda p: dist_line(p, side) < SIDE_HALF + 4.2
    for d in (-.16, .06):
        ribbon(k, b, d, d + .1, .034, 'mark_yellow', in_side)
    for sg in (-1, 1):
        ribbon(k, b, sg * 3.6, sg * 3.7, .034, 'mark_white', lambda p: in_side(p) or int(p[0] + 100) % 9 > 3)
        ribbon(k, b, sg * 7.2, sg * 7.32, .034, 'mark_white', in_side)
        ribbon(k, b, sg * 9.4, sg * 9.5, .034, 'mark_red', lambda p: dist_line(p, side) < SIDE_HALF + .5)


def shop_shutters(k, w, y, h, n, mat='shutter', wall='plaster_grey'):
    k.wall(0, w, .1, h, y, [(w * i / n + .25, w * (i + 1) / n - .25, .1, h - .45) for i in range(n)], wall, .1)
    for i in range(n):
        k.box(w * i / n + .25, w * (i + 1) / n - .25, y - .14, y - .1, .1, h - .45, mat, 's')


def shell(k, w, d, h, wall, side_mat, roof_mat='concrete_dark', z0=0.0, y=0.0, arcade=0):
    if arcade:  # 騎樓跟左右鄰居相通，一樓側牆從店面才開始
        k.box(0, w, -d, -arcade, z0, 3.2, side_mat, 'nbt')
        z0 = 3.2
    k.box(0, w, -d, y, z0, h, side_mat, 'nb')
    k.box(.15, w - .15, -d + .15, y - .15, h, h + .03, roof_mat)
    for a, b, c, e in ((0, .15, -d, y), (w - .15, w, -d, y), (0, w, -d, -d + .15), (0, w, y - .15, y)):
        k.box(a, b, c, e, h, h + .8, wall)


def water_tank(k, x, y, z, r=.6):
    k.tube((x, y, z), (x, y, z + .5), r * .8, 'rail', 8)
    k.tube((x, y, z + .5), (x, y, z + 1.8), r, 'steel', 16, True)
    k.tube((x, y, z + 1.8), (x, y, z + 2.0), r, 'steel', 16, True, .1)


def party_wall(k):
    """跟老家相鄰的界牆與後面的樓梯間，沒抹灰的紅磚，上面是隔壁的兩顆水塔。"""
    x, top = -.28, 17.9
    k.box(x, 0, -9.8, -.35, 13.2, top, 'brick', 'e')
    k.box(x - .03, .03, -.6, -.35, 13.2, top + .04, 'concrete_dark')
    k.box(x - .03, .03, -9.8, -.35, top - .1, top + .06, 'concrete_dark')
    x1, y0, y1, roof = 3.4, -14.85, -9.8, 19.26
    # 後牆順著地界斜進去，不是直角
    k.prism([(x, y0), (x1, y0 + .4), (x1, y1), (x, y1)], 0, roof, 'concrete_old')
    for a, b in ((16.6, 18.7), (13.35, 16.14), (9.7, 12.95)):
        k.box(x - .012, x, y0 + .52, y1 - .45, a, b, 'brick', 'e')
    for a, b, c, e in ((y0, y0 + .5, 0, roof), (y1 - .43, y1, 13.2, roof), (y0, y1, 18.72, roof), (y0, y1, 16.16, 16.58), (y0, y1, 12.97, 13.33)):
        k.box(x - .05, x, a, b, c, e, 'concrete_dark', 'e')
    for y in (-12.34, -13.6):
        for dx, dy in ((-.35, -.35), (.35, -.35), (-.35, .35), (.35, .35)):
            k.box(1.9 + dx - .04, 1.9 + dx + .04, y + dy - .04, y + dy + .04, roof, roof + .5, 'steel')
        k.tube((1.9, y, roof + .5), (1.9, y, roof + 2.05), .55, 'steel', 24, True)
        k.tube((1.9, y, roof + 2.05), (1.9, y, roof + 2.38), .55, 'steel', 24, True, .14)
        for z in (.85, 1.25, 1.65, 2.0):
            k.tube((1.9, y, roof + z), (1.9, y, roof + z + .035), .565, 'steel', 24)


def arcade(k, w, wall, n):
    for i in range(n):
        x = i * (w - .4) / (n - 1)
        k.box(x, x + .4, -.4, 0, .1, 3.25, wall)
    k.box(0, w, -3.5, .8, 0, .1, 'lot')
    k.box(0, w, -3.5, 0, 3.15, 3.3, wall)
    shop_shutters(k, w, -3.4, 3.2, max(1, round(w / 2.9)), 'shutter')


def vertical_sign(k, x, z0, z1, w, face, text, size, ink, font='kai'):
    light_box(k, x, x + .22, .25, .25 + w, z0, z1, face, 'frame_dark')
    n = len(text)
    step = (z1 - z0) / (n + .3)
    for i, ch in enumerate(text):
        both_sides(k, x, x + .22, .25 + w / 2, z1 - step * (i + .65), ch, font, min(size, step * .92), ink)
    for z in (z0 + .5, z1 - .5):
        k.tube((x + .11, 0, z), (x + .11, .25, z), .03, 'frame_dark', 6)


SOUTH, NORTH = [], []  # 中正路兩側每間街屋的位置，各年份拿來掛當年的招牌
WALLS = ['plaster_white', 'plaster_cream', 'plaster_grey', 'tile_white', 'plaster_tan', 'tile_grey', 'concrete_light', 'tile_white']


def generic_row(k, w, floors, seed, d=13, wall=None):
    rnd = random.Random(seed)
    h = 3.4 + 3.1 * (floors - 1)
    pick = rnd.choice(WALLS)
    wall = wall or pick
    side = rnd.choice(['concrete_old', 'concrete_light', wall])
    shell(k, w, d, h, wall, wall if wall == 'tile_clinic' else side)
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
    if rnd.random() < .7:
        water_tank(k, w * .5, -d * .6, h)
    if rnd.random() < .5:
        k.box(.3, w - .3, -d + .5, -d * .45, h, h + 2.6, rnd.choice(['metal_cream', 'metal_green', 'metal_grey']))


def osm_block(k, poly, seed, h=None, wall=None, tank=True):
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
    if tank and abs(area) > 60:
        water_tank(k, cx, cy, h)


def south_row(k, x):
    """中正路南側再往東。鐵皮加蓋和橘招牌那棟的位置，由三個年代的街景視線算出。"""
    for i, (w, fl, wall) in enumerate(((5.2, 3, 'plaster_olive'), (5.2, 3, 'concrete_light'), (5.0, 3, 'plaster_tan'), (5.2, 4, 'tile_white'), (5.0, 4, None), (3.0, 3, None))):
        with k.at(x, -.15 * i, 0, .8 * i):
            generic_row(k, w, fl, 40 + i, wall=wall)
            SOUTH.append(k.m.copy())
            if i == 3:
                k.box(.1, w - .1, -12.7, -.2, 12.7, 16.6, 'metal_mint')
                k.face([(-.1, .1, 16.5), (w + .1, .1, 16.5), (w + .1, -13, 17.3), (-.1, -13, 17.3)], 'metal_grey', (0, 0, 1))
                with facade_of()(k, (.1, -12.7), (.1, -.2)) as ln:
                    k.window(ln - 6.2, ln - 4.4, 14.4, 15.6, .04, 'frame_white', 'glass_lit_a', 6, (.33, .66), .03)
                vertical_sign(k, .1, 5.0, 12.6, 1.7, 'sign_orange', '犁記餅店', 1.15, 'sign_ink')
        x += w + .05
    with k.part('y24'):
        with k.at(42.6, 1.5, .02, 38):
            car(k, 'car_white')
        for i, c in enumerate(('car_black', 'car_black', 'car_grey', 'scooter_red')):
            with k.at(30.6 + i * 1.1 + (i > 1) * 3, 1.0, .02, 20):
                scooter(k, c)


def facade_of():
    from corners import facade
    return facade


def clinic(k, w, d):
    """王厚坤診所：橘褐磁磚五層，細長窗，側牆同色，一樓騎樓開放。"""
    h, wall = 15.6, 'tile_clinic'
    shell(k, w, d, h, wall, wall, arcade=3.4)
    holes = []
    for i in range(4):
        z = 3.4 + 3.05 * i
        holes += [(.42 + j * (w - 1.3) / 4, .88 + j * (w - 1.3) / 4, z + 1.05, z + 2.6) for j in range(5)]
    k.wall(0, w, 3.2, h, 0, holes, wall, .16)
    for i, (a, b, c, e) in enumerate(holes):
        k.window(a, b, c, e, -.08, 'frame_dark', 'glass_lit_b' if i in (2, 8, 13) else 'glass_mint', 1, (.62,), .035)
        k.box(a - .08, b + .08, 0, .09, e, e + .1, 'concrete_light')
        k.box(a - .05, b + .05, 0, .06, c - .07, c, 'concrete_light')
    for z in (6.35, 9.4, 12.45):
        k.box(-.03, w + .03, -.1, .05, z, z + .14, 'concrete_light')
        k.box(w, w + .04, -d, 0, z, z + .14, 'concrete_light')
    # 騎樓
    k.box(0, w, -3.5, .5, 0, .16, 'lot')
    k.box(0, w, -3.5, 0, 3.15, 3.3, 'ceiling')
    for x in (0, w - .34):
        k.box(x, x + .34, -.4, 0, .16, 3.2, 'concrete_light')
    k.box(0, w, -3.6, -3.5, .16, 3.2, 'concrete_light')
    k.box(.5, 3.1, -3.5, -3.46, .16, 2.7, 'glass_shop')
    for x in (.5, 1.35, 2.2, 3.05):
        k.box(x, x + .05, -3.46, -3.42, .16, 2.7, 'steel')
    k.box(3.5, w - .5, -3.5, -3.46, .16, 2.9, 'shutter')
    # 橫招與用鐵架撐出去的直招；電話不放
    k.box(.2, w - .35, .06, .34, 3.7, 4.95, 'frame_white')
    k.box(.25, w - .4, .34, .355, 3.75, 4.9, 'sign_clinic')
    k.text('王厚坤診所', 'kaib', .78, (w / 2 - .1, .37, 4.46), FRONT, 'sign_white')
    for z in (3.86, 4.0):
        k.box(.5, w - .65, .36, .362, z, z + .05, 'sign_yellow')
    x, y0, y1, z0, z1 = 2.3, .6, 1.95, 7.35, 12.6
    light_box(k, x, x + .3, y0, y1, z0, z1, 'sign_clinic', 'frame_white')
    for i, ch in enumerate('王厚坤診所'):
        both_sides(k, x, x + .3, (y0 + y1) / 2, z1 - .56 - i * 1.03, ch, 'kaib', .98, 'sign_white')
    for a, b in ((7.7, 8.5), (9.5, 10.3), (11.4, 12.2)):
        for z in (a, b):
            k.path([(x + .02, y0, z), (x + .02, 0, z)], .022, 'rust', 5)
            k.path([(x + 1.25, 0, z), (x + 1.25, .5, z), (x + .3, .5, z)], .022, 'rust', 5)
        for p in ((x + 1.25, .5), (x + .02, .3)):
            k.tube((*p, a), (*p, b), .018, 'rust', 5)
    water_tank(k, w * .5, -d * .6, h)


def covered_car(k, mat):
    """罩著車罩的車，車頭朝 +Y。"""
    from cars import loft
    prof = [(-2.2, .5, .62), (-2.1, .74, .84), (-1.5, .84, 1.02), (-.9, .84, 1.4), (.2, .82, 1.44), (.95, .84, 1.05), (1.7, .82, .88), (2.15, .7, .7), (2.25, .45, .55)]
    rows = [[(0, y, h), (w * .55, y, h - .02), (w * .86, y, h - .14), (w, y, h * .55), (w * 1.05, y, .16)] for y, w, h in prof]
    loft(k, rows, lambda i, j: mat)
    for y, w, h, s in ((*prof[0], -1), (*prof[-1], 1)):
        k.face([(-w, y, .16), (w, y, .16), (w * .86, y, h - .1), (-w * .86, y, h - .1)], mat, (0, s, 0))
    for y in (-1.4, 1.35):
        k.tube((-.8, y, .28), (.8, y, .28), .28, 'tyre', 14, True)


def north_street(k, cover, bike):
    """診所騎樓前罩著的車、路燈旁的機車。"""
    k.m, keep = NORTH[0], k.m
    with k.at(3.4, -1.45, .16, 82), scaled(k, .92, .92, .92):
        covered_car(k, cover)
    with k.at(-1.5, .75, .02, 100):
        scooter(k, bike)
    k.m = keep


def north_row(k):
    """中正路北側東段的街屋，門面朝馬路；第一棟是橘褐色磚面的診所。"""
    pts = [p for p in resample(main, .25) if p[0] > 19.3]
    i = 0
    for n, (w, fl, wall) in enumerate(((5.75, 5, 'tile_clinic'), (5.0, 4, 'plaster_olive'), (5.4, 4, 'concrete_dark'), (5.0, 4, None), (5.2, 3, None), (4.8, 5, None), (5.0, 3, None))):
        j = i + round(w / .25)
        if j >= len(pts) or pts[j][0] > RECT[1] - 2:
            break
        a, b = pts[i], pts[j]
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        off = MAIN_HALF + 1.05  # 比旁邊的蛋糕店突出半公尺多
        x, y = b[0] - math.sin(ang) * off, b[1] + math.cos(ang) * off
        depth = min(12, RECT[3] - y - 2.5)
        if depth < 5:
            break
        with k.at(x, y, 0, math.degrees(ang) + 180):
            clinic(k, w, depth) if n == 0 else generic_row(k, w - .05, fl, 60 + n, depth, wall)
            NORTH.append(k.m.copy())
            if n == 1:
                for z in (6.5, 9.6):
                    k.box(.1, w - .15, 0, .9, z, z + .12, 'plaster_olive')
                    k.box(.1, w - .15, .82, .9, z + .12, z + .95, 'concrete_old')
            elif n == 2:
                vertical_sign(k, 2.7, 4.6, 10.4, 1.1, 'sign_white', '協全冷氣工程', .85, 'sign_navy')
        i = j


def filler(k):
    """後排街廓：看不到實景的地方只放簡單量體和樹，不裝成有根據。"""
    rnd = random.Random(4)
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
# 這幾棟另外照街景做，不用地圖輪廓長方塊：老家正後方那排、中山路對面的店
REDRAWN = {INSURANCE, 529621006, 529621017, 529621022, 529621023, 529621024, 529621026}
# 街景看得出來高度的
LOW = {529617644: (4.7, 'metal_cream'), 529621012: (6.2, 'plaster_white'), 529621013: (6.2, 'concrete_light'), 533105498: (6.4, 'plaster_white')}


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
    """粉紅和白色的社區大樓。實際在東邊約九十公尺、模型範圍外，等比縮小放在邊上，從路口看過去才會一樣大。"""
    facade = facade_of()
    x1, floors = RECT[1] - .5, 14
    rnd = random.Random(31)
    # 每段：西面 x、北端 y、南端 y、高度、一層幾扇窗
    for x, y0, y1, h, cols in ((56.0, 1.9, -4.6, 34.0, 4), (56.0, -7.4, -13.2, 34.2, 4), (56.8, -13.2, -20.5, 37.0, 5), (61.0, -20.5, -31.0, 35.0, 6), (58.6, -31.0, -40.0, 35.4, 5)):
        k.box(x, x1, y1, y0, 0, h * .64, 'plaster_pink', 'b')
        k.box(x, x1, y1, y0, h * .64, h, 'plaster_white', 'b')
        k.face([(x - .35, y1 - .1, h), (x - .35, y0 + .1, h), (x + 1.1, y0 + .1, h + 1.3), (x + 1.1, y1 - .1, h + 1.3)], 'roof_brick', (-1, 0, .5))
        k.box(x + 1.1, x1, y1, y0, h, h + 1.28, 'plaster_grey', 'b')
        faces = [((x, y1), (x, y0), cols)]
        if y0 > 0:
            faces.append(((x, y0), (x1, y0), 5))
        for right, left, n in faces:
            with facade(k, right, left) as ln:
                g = ln / n
                for f in range(1, floors):
                    z = h * f / floors
                    for j in range(n):
                        a, b = g * j + .28, g * (j + 1) - .28
                        if j == n // 2 and x > 58:
                            k.box(a, b, 0, .5, z + .1, z + .7, 'plaster_pink' if z < h * .64 else 'plaster_white')
                        k.face([(a, .02, z + .75), (b, .02, z + .75), (b, .02, z + 1.75), (a, .02, z + 1.75)], rnd.choice(('glass_lit_a', 'glass_lit_a', 'glass_lit_b')), (0, 1, 0))
                        if rnd.random() < .4:
                            k.box(a + .1, a + .55, 0, .28, z + .3, z + .62, 'pvc')
                for j in range(n + 1):
                    k.box(max(0, g * j - .12), min(ln, g * j + .12), 0, .12, 2, h, 'plaster_grey' if j % 2 else 'trim_tan')
    # 兩支樓梯塔：北段有山牆圓窗，中段凹進去的那支最高
    k.box(55.2, 58, -7.4, -4.6, 0, 21.8, 'plaster_pink', 'b')
    k.box(55.2, 58, -7.4, -4.6, 21.8, 35.6, 'plaster_white', 'b')
    k.face([(55.2, -7.4, 35.6), (55.2, -4.6, 35.6), (55.2, -6, 36.9)], 'plaster_white', (-1, 0, 0))
    for y in (-7.6, -4.4):
        k.face([(54.95, y, 35.5), (58, y, 35.5), (58, -6, 37.05), (54.95, -6, 37.05)], 'roof_brick', (0, y + 6, 1))
    k.disc((55.18, -6, 35.3), .62, 'glass_lit_a', (-1, 0, 0), 18)
    k.box(59.4, 61.2, -28.6, -26.0, 0, 20, 'plaster_pink', 'b')
    k.box(59.4, 61.2, -28.6, -26.0, 20, 39.6, 'plaster_white', 'b')
    for i in range(7):
        k.box(59.36, 59.4, -28.6, -26.0, 21.5 + i * 2.6, 21.56 + i * 2.6, 'plaster_grey')
    k.tube((60.3, -27.3, 39.6), (60.3, -27.3, 42.6), .06, 'steel', 6)
    k.box(60.5, 64.5, -38.4, -33.4, 36.6, 39.2, 'plaster_white')


def vehicles(k):
    for near, off, rev, c, kind in (((36, 8), 1.9, False, 'car_blue', 'sedan'), ((44, 10), 1.9, True, 'car_white', 'sedan'), ((33.5, 8), 5.0, True, 'car_white', 'wagon'), ((-32, 14), 1.9, True, 'car_black', 'wagon'), ((-37, 14), 4.8, False, 'car_blue', 'wagon')):
        (x, y), deg = on_lane(main, near, off, rev)
        with k.at(x, y, .02, deg):
            car(k, c, kind)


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
    import corners
    import crossing
    import lane
    import nextdoor
    import south_end
    import props
    ground(k)
    crossing.build(k)
    north_row(k)
    corners.build(k)
    nextdoor.build(k)
    south_row(k, nextdoor.ROW_END)
    with k.part('y24'):
        vehicles(k)
    lane.build(k)
    south_end.build(k)
    tower(k)
    insurance_tower(k)
    filler(k)
    props.build(k)
    keep_out = [
        (-10, 70, -22, 6), (-14, 21, -30, 0), (-44, -17, -52, 10), (-44, -10, 14, 40), (-8, 23, 14, 40), (-17, -5, -54, -14), (54, 70, -45, 6),
    ]
    manual = [w2l(p) for p in ((22, 16), (30, 25), (35, 24), (11, 28), (12, 34), (-3, -11), (17, -30), (19, -42), (21, 17), (-7, 15), (-15, 15), (-22, 15), (40, 26))]
    n = 0
    for e in json.load(open(osm_path))['elements']:
        if 'building' not in e['tags'] or e['id'] in REDRAWN:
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
            if e['id'] == 529621011:  # 老家正後方：靠近的一段是矮房子，後面才是大樓
                osm_block(k, clip(poly, (4.6, 99, -30, 99)), e['id'], 3.5, 'concrete_light', False)
                osm_block(k, clip(poly, (-99, 99, -99, -30)), e['id'], 4.1, 'concrete_light', False)
            elif e['id'] in LOW:
                osm_block(k, poly, e['id'], *LOW[e['id']])
            else:
                osm_block(k, poly, e['id'], 9.6 if cx > 0 and -45 < cy < -18 else None, 'concrete_light' if 0 < cx < 24 and -45 < cy < -18 else None)
            n += 1
    print('OSM_BLOCKS', n)
