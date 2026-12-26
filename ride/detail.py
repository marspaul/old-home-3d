"""「大佛 → 牌樓 → 老家」沿路才有的細節：側牆的門窗管線、門口雜物、路邊設施。種類和位置都是推測，不是照實際店家。"""
import math
import random

import landmarks
import roads as rd
from geo import rect_dist

# 自動騎走過的路線，約 20 公尺一點
ROUTE = [(-312, -560), (-299, -571), (-274, -588), (-269, -609), (-261, -639), (-253, -670), (-243, -699), (-248, -713), (-268, -716), (-290, -715), (-316, -703), (-336, -697), (-355, -681), (-369, -669), (-379, -651), (-392, -632), (-410, -613), (-422, -600), (-439, -583), (-441, -566), (-442, -550), (-441, -535), (-444, -521), (-459, -512), (-484, -514), (-510, -521), (-534, -517), (-537, -496), (-546, -471), (-561, -447), (-585, -431), (-591, -421), (-576, -405), (-558, -384), (-539, -362), (-521, -340), (-503, -317), (-485, -295), (-466, -273), (-448, -251), (-436, -235), (-417, -215), (-400, -194), (-388, -168), (-379, -141), (-368, -114), (-352, -92), (-341, -82), (-323, -77), (-298, -68), (-271, -58), (-244, -48), (-217, -39), (-192, -28), (-182, -4), (-183, 4), (-173, 19), (-168, 36), (-161, 51), (-142, 48), (-116, 39), (-89, 30), (-62, 22), (-35, 13), (-8, 5)]
goods, loose, tally = [], set(), dict(side=0, goods=0, street=0)


def off(p):
    """離路線多遠。"""
    best = 1e9
    for a, b in zip(ROUTE, ROUTE[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]; t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(p[0] - a[0] - dx * t, p[1] - a[1] - dy * t))
    return best


on_route = lambda p, r=34: off(p) < r


def item(name, p, deg, s=1):
    goods.append((name, *p, deg, s)); tally['goods'] += 1


SETS = [   # 門口一組一組的雜物
    ('prop_box', 'prop_box', 'prop_crate'), ('prop_crate', 'prop_basket', 'prop_crate'), ('prop_plant', 'prop_pot', 'prop_pot'), ('prop_fern', 'prop_pot'), ('prop_chair', 'prop_stool'), ('prop_chair', 'prop_chair', 'prop_bin'),
    ('prop_gas', 'prop_gas', 'prop_basket'), ('prop_bag', 'prop_broom'), ('prop_wood', 'prop_box'), ('prop_stool', 'prop_stool', 'prop_stool'), ('prop_pot', 'prop_pot', 'prop_plant', 'prop_pot')]


def doorway(q, n, s0, s1, back, rnd):
    """騎樓裡靠店面和靠柱子的地方放東西，中間留給人走。"""
    face = math.degrees(math.atan2(n[1], n[0])) + 90
    for _ in range(rnd.randint(1, 2)):
        s = rnd.choice((s0 + .45, s1 - 1.7))
        for name in rnd.choice(SETS):
            if s > s1 - .35:
                break
            item(name, q(s, back + .42 + rnd.uniform(-.05, .1), .16), face + rnd.uniform(-14, 14)); s += rnd.uniform(.5, .66)
    if rnd.random() < .45:   # 柱子邊的盆栽
        item(rnd.choice(['prop_plant', 'prop_fern', 'prop_pot']), q(rnd.choice((s0 + .5, s1 - .5)), -.28, .16), rnd.uniform(0, 360))


def flag(k, q, n, s, rnd, sign_uv, mat, word):
    """店門口的直式布條旗。"""
    d = (n[1], -n[0], 0)
    k.tube(q(s, .18, .1), q(s, .18, 2.35), .014, 'steel', 6); k.tube(q(s, .18, 2.3), q(s, .72, 2.3), .008, 'steel', 5); slab = [q(s - .16, .02, .1), q(s + .16, .02, .1), q(s + .16, .34, .1), q(s - .16, .34, .1)]
    k.face(slab, 'metal_dark', (0, 0, 1))
    for x, sg in ((.012, 1), (-.012, -1)):
        o = (.2, .7) if sg < 0 else (.7, .2)
        sign_uv(k, [q(s + x, o[0], .62), q(s + x, o[1], .62), q(s + x, o[1], 2.28), q(s + x, o[0], 2.28)], mat, tuple(c * sg for c in d), word, True)


def side_wall(k, up, n, ln, floors, rnd, h, low, foot):
    """沒開店的那幾面牆，一樓補上防水漆、鐵門、小窗、電錶、管線、公告。"""
    tally['side'] += 1; d = (n[1], -n[0], 0); lift = [0]; q = up     # lift 是這個位置的地面比整棟高多少
    F = lambda a, b, o, z0, z1, m: k.face([q(a, o, z0), q(b, o, z0), q(b, o, z1), q(a, o, z1)], m, n)
    if rnd.random() < .7:
        z, m = rnd.uniform(.7, 1.15), rnd.choice(['concrete_old', 'concrete_dark', 'tile_brown', 'tile_grey', 'plaster_slate']); m2 = max(1, round(ln / 3))
        for i in range(m2):     # 防水漆的上緣跟著坡走
            a, b = ln * i / m2, ln * (i + 1) / m2; za, zb = low(a) + z, low(b) + z
            k.face([up(a, .02, foot - .5), up(b, .02, foot - .5), up(b, .02, zb), up(a, .02, za)], m, n); k.face([up(a, .045, za), up(b, .045, zb), up(b, .045, zb + .05), up(a, .045, za + .05)], 'concrete_light', n); k.face([up(a, 0, za + .05), up(b, 0, zb + .05), up(b, .045, zb + .05), up(a, .045, za + .05)], 'concrete_light', (0, 0, 1))
    for f in range(1, floors):     # 樓板線
        if h > f * 3.2 + 1:
            H.slab(k, q, n, 0, ln, 0, .05, .4 + 3.2 * f - .12, .4 + 3.2 * f + .02, 'concrete_light')
    s = rnd.uniform(.4, 1.0)
    q = lambda s, o, z: up(s, o, z + lift[0])
    while s < ln - 1.0:
        r, room = rnd.random(), ln - s; lift[0] = max(low(s), low(min(ln, s + 1.0)))
        if lift[0] > 1.5 or lift[0] > h - 3.4 and h > 4:     # 坡太高，會撞到樓上
            s += 1.5; continue
        if r < .30 and room > 1.7:
            w = rnd.uniform(1.0, 1.5); H.window(k, q, n, s, s + w, 1.25, 2.3, rnd.choice(['frame_white', 'frame_dark', 'steel']), rnd, False)
            if rnd.random() < .7: H.bars(k, q, n, s - .05, s + w + .05, 1.15, 2.4, .3, rnd)
            s += w
        elif r < .48 and room > 1.6:
            m = rnd.choice(['frame_green', 'rust', 'metal_grey', 'teal_dark', 'steel']); H.slab(k, q, n, s - .07, s + 1.03, 0, .09, .02, 2.2, 'frame_dark'); H.slab(k, q, n, s, s + .96, .09, .12, .06, 2.12, m)
            for z in (.35, .95, 1.55): H.slab(k, q, n, s + .12, s + .84, .12, .135, z, z + .42, m)
            H.slab(k, q, n, s + .84, s + .89, .12, .19, 1.0, 1.14, 'steel'); H.awning(k, q, n, s - .2, s + 1.16, 2.65, .8, rnd.choice(['metal_cream', 'metal_green', 'sheet_blue', 'metal_grey'])); s += 1.1
        elif r < .60 and room > 3.0:
            F(s, s + 2.5, .04, 0, 2.55, rnd.choice(['shutter', 'shutter_dark', 'shutter_slate'])); H.slab(k, q, n, s - .08, s + 2.58, 0, .26, 2.55, 2.9, 'metal_grey')
            for e in (s - .08, s + 2.5): H.slab(k, q, n, e, e + .08, 0, .1, 0, 2.55, 'frame_dark')
            s += 2.6
        elif r < .72 and room > 1.3:
            H.aircon(k, q, n, s, rnd.uniform(.5, 2.5), rnd); s += .9
        elif r < .82:
            for i in range(rnd.randint(1, 3)):
                H.slab(k, q, n, s + i * .36, s + i * .36 + .28, 0, .13, 1.35, 1.75, 'meter_green'); H.slab(k, q, n, s + i * .36 + .12, s + i * .36 + .15, 0, .03, 1.75, 3.2, 'metal_grey')
            s += 1.1
        elif r < .92:
            for i in range(rnd.randint(1, 4)):     # 褪色的公告
                a, z, w = s + i * .33, 1.2 + rnd.uniform(-.08, .2), .24; F(a, a + w, .028, z, z + rnd.uniform(.3, .42), rnd.choice(['plaster_cream', 'car_white', 'cloth_yellow', 'cloth_red', 'plaster_pink']))
            s += 1.3
        s += rnd.uniform(.5, 1.9)
    q = up
    for a in (rnd.uniform(.1, .4), ln - rnd.uniform(.15, .5)):
        if rnd.random() < .7: H.slab(k, q, n, a, a + .08, 0, .09, low(max(0, min(ln, a))) - .2, max(3.0, h - .2), rnd.choice(['pvc', 'pvc', 'metal_grey']))
    if ln > 4 and rnd.random() < .6:
        z = rnd.uniform(2.9, 3.3); H.slab(k, q, n, 0, ln, 0, .03, z, z + .03, 'wire'); H.slab(k, q, n, 0, ln, 0, .025, z + .09, z + .11, 'pvc')


def street(k, lines, near, stations):
    """水溝蓋、紅線、變電箱、反光鏡、山路的反光柱。"""
    rnd = random.Random(77); mirrors = []
    for n, (kind, half, pts, t) in enumerate(lines):
        if kind not in ('primary', 'secondary', 'tertiary', 'unclassified', 'residential'):
            continue
        hill, big, up = t.get('name') == '卦山路', kind in ('primary', 'secondary'), rd.LAYER[kind]
        for sg in (-1, 1):
            run, grate, thing = 0, rnd.uniform(1, 6), rnd.uniform(4, 14)
            for i, (a, b) in enumerate(zip(pts, pts[1:])):
                ln = math.dist(a[:2], b[:2]); run += ln
                if ln < .4 or not on_route(a, 11) or rect_dist(*a[:2]) < 7 or landmarks.in_gate(*a[:2]) or near(a[0], a[1], n) or near(b[0], b[1], n):
                    continue
                ux, uy = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln; nx, ny = -uy * sg, ux * sg; sl = (b[2] - a[2]) / ln
                P = lambda f, o, z: (a[0] + ux * f + nx * o, a[1] + uy * f + ny * o, a[2] + sl * f + z)
                Q = lambda f0, f1, o0, o1, z, m: k.face([P(f0, o0, z), P(f1, o0, z), P(f1, o1, z), P(f0, o1, z)], m, (0, 0, 1))
                if any(math.dist(a[:2], (s['x'], s['y'])) < 11 for s in stations):
                    continue
                corner = any(near(*pts[j][:2], n) for j in range(max(0, i - 2), min(len(pts), i + 4)))
                if corner and kind != 'residential' and not hill:
                    Q(0, ln, half - .16, half - .06, up + .035, 'mark_red')
                if run > grate:
                    grate = run + rnd.uniform(8, 13); Q(0, .62, half - .52, half - .2, up + .012, 'metal_grey')
                    for j in range(7): Q(.05 + j * .08, .09 + j * .08, half - .49, half - .23, up + .017, 'black')
                    tally['street'] += 1
                if run < thing:
                    continue
                deg = math.degrees(math.atan2(-ny, -nx)) + 90
                if hill:
                    thing = run + 9; c = P(0, half + .35, 0)
                    k.box(c[0] - .05, c[0] + .05, c[1] - .05, c[1] + .05, c[2] - .3, c[2] + .78, 'car_white'); k.box(c[0] - .056, c[0] + .056, c[1] - .056, c[1] + .056, c[2] + .5, c[2] + .64, 'light_red' if sg > 0 else 'signal_orange')
                elif big:
                    thing = run + rnd.uniform(11, 22); r = rnd.random(); c = P(0, half + .5, up + .11)
                    if r < .42:
                        names = ['prop_planter', 'prop_planter']; row = [P(j * 1.0, half + .42, up + .11) for j in range(2)]
                        for nme, c in zip(names, row):
                            item(nme, c, deg); loose.add((c[0], c[1])); x = (c[0], c[1], c[2] + .36); item('prop_fern', x, rnd.uniform(0, 360), .62); loose.add(x[:2])
                    else:
                        nme = 'prop_power2' if r < .72 else 'prop_power' if r < .86 else 'prop_bin'; item(nme, c, deg); loose.add((c[0], c[1]))
                else:
                    thing = run + rnd.uniform(16, 30); c = P(0, half + .28, 0)
                    if corner and all(math.dist(c[:2], m) > 22 for m in mirrors):     # 巷口的橘色反光鏡
                        mirrors.append(c[:2]); k.tube((c[0], c[1], c[2] - .3), (c[0], c[1], c[2] + 2.7), .04, 'signal_orange', 8); v = (-nx * .8 - ux * .6, -ny * .8 - uy * .6, -.12)
                        w = [e / math.hypot(*v) for e in v]; m = (c[0] + w[0] * .07, c[1] + w[1] * .07, c[2] + 2.45)
                        k.disc(m, .42, 'signal_orange', w); k.disc((c[0], c[1], c[2] + 2.45), .42, 'signal_orange', [-e for e in w]); k.disc(tuple(p + e * .012 for p, e in zip(m, w)), .36, 'car_glass', w)
                    tally['street'] += 1


import houses as H  # noqa: E402  互相會用到
