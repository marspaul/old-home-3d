"""騎車版才有的東西：斑馬線、號誌、人行道、公共自行車站。站點位置是推測的，彰化現在用的是 MOOVO。"""
import math
import random

import numpy as np

import landmarks
import props
import roads as rd
import schools
from geo import rect_dist

FLIP = ('八卦山牌樓', '卦山路口', '陽明國中', '彰化高中')
BIG = ('primary', 'secondary', 'tertiary')
stations, places, exits = [], [], []


def nearest(lines, x, y, kinds=None, skip=()):
    best = None
    for n, (kind, half, pts, t) in enumerate(lines):
        if kind not in rd.LAYER or kind in skip or (kinds and kind not in kinds):
            continue
        for a, b in zip(pts, pts[1:]):
            d = math.dist((x, y), a[:2])
            if best is None or d < best[0]:
                best = (d, n, a, b, half)
    return best


def crossings(k, lines, near):
    """大馬路快到路口的地方畫斑馬線和停止線。"""
    zebra = signals = 0
    seen = []
    for n, (kind, half, pts, t) in enumerate(lines):
        if kind not in BIG:
            continue
        clear = [not near(p[0], p[1], n) for p in pts]
        for i in range(2, len(pts) - 2):
            for way in (1, -1):
                if not (clear[i] and not clear[i + way]):
                    continue
                (x, y, z), q = pts[i], pts[i + way]
                ln = math.dist((x, y), q[:2])
                if ln < .5 or not rd.outside((x, y)) or rect_dist(x, y) < 6 or any(math.dist((x, y), s) < 9 for s in seen):
                    continue
                seen.append((x, y))
                ux, uy = (q[0] - x) / ln, (q[1] - y) / ln
                up = rd.LAYER[kind] + .035
                P = lambda f, s: (x + ux * f - uy * s, y + uy * f + ux * s, z + up)
                s = -half + .6
                while s < half - .7:
                    k.face([P(-1.4, s), P(1.4, s), P(1.4, s + .45), P(-1.4, s + .45)], 'mark_white', (0, 0, 1)); s += .95
                k.face([P(-2.9, 0), P(-2.5, 0), P(-2.5, -half + .4), P(-2.9, -half + .4)], 'mark_white', (0, 0, 1))
                zebra += 1
                if half > 4.5:   # 機車停等區和箭頭，畫在靠右那一側
                    lo, hi = -half + .5, -.35 if half < 6 else -3.4
                    L = lambda f0, f1, s0, s1: k.face([P(f0, s0), P(f1, s0), P(f1, s1), P(f0, s1)], 'mark_white', (0, 0, 1))
                    if i * way < 0 or len(pts) - i > 4:
                        L(-7.1, -7.0, lo, hi); L(-7.1, -2.9, lo, lo + .1); L(-7.1, -2.9, hi - .1, hi)
                        for q in (-11.5,):
                            m = (lo + hi) / 2; L(q - 2.2, q + .4, m - .08, m + .08); k.face([P(q + .3, m - .42), P(q + 1.7, m), P(q + .3, m + .42)], 'mark_white', (0, 0, 1))
                if kind != 'tertiary' and len(seen) % 2:
                    deg = math.degrees(math.atan2(uy, ux))
                    bx, by, _ = P(1.0, -half - .6)
                    with k.at(bx, by, z, 0):
                        props.signal(k, (0, 0), deg + 90, 5.4, min(half * .7, 4.5), deg + 180, 'light_green' if len(seen) % 4 == 1 else 'light_red', stripe=None)
                    signals += 1
    return zebra, signals


def pavements(k, lines, near):
    for n, (kind, half, pts, t) in enumerate(lines):
        if kind not in ('primary', 'secondary'):
            continue
        ok = lambda i: not near(pts[i][0], pts[i][1], n) and not near(pts[i + 1][0], pts[i + 1][1], n)
        for sg in (-1, 1):
            rd.strip(k, pts, sg * half, sg * (half + 2.3), rd.LAYER[kind] + .11, 'pavement', ok)
            line = [p[:2] for p in pts]
            edge = rd.offset_line(line, sg * half)
            for i in range(len(pts) - 1):
                if ok(i) and rd.outside(line[i]) and rd.outside(line[i + 1]):
                    z0, z1 = pts[i][2] + rd.LAYER[kind], pts[i + 1][2] + rd.LAYER[kind]
                    a, b = edge[i], edge[i + 1]
                    nx, ny = (b[1] - a[1]) * sg, (a[0] - b[0]) * sg
                    k.face([(*a, z0 - .05), (*b, z1 - .05), (*b, z1 + .11), (*a, z0 + .11)], 'concrete_light', (nx, ny, 0))


def roadworks(k, lines, near):
    """補丁、破損、人孔蓋。位置是隨機的，不是照實際路況。"""
    rnd, count = random.Random(12), 0
    for n, (kind, half, pts, t) in enumerate(lines):
        if kind not in rd.LAYER or kind in ('pedestrian', 'service') or len(pts) < 4:
            continue
        up, want, run = rd.LAYER[kind] + .012, rnd.uniform(3, 14), 0
        for a, b in zip(pts, pts[1:]):
            ln = math.dist(a[:2], b[:2]); run += ln
            if run < want or ln < 1.5 or not rd.outside(a[:2]) or rect_dist(*a[:2]) < 3:
                continue
            want = run + rnd.uniform(7, 24) * (1 if half > 4 else 1.4)
            ux, uy = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln; slope = (b[2] - a[2]) / ln
            pick, s = rnd.random(), rnd.uniform(-half + .9, half - .9)
            if pick < .46:
                w, l, m, box = rnd.uniform(.35, .8), rnd.uniform(.9, 2.6), 'decal_patch', (0, 0, 1, 1)
                if rnd.random() < .3:
                    w, l, s = half - .5, .3, 0   # 橫過整條路的管線
            elif pick < .74:
                w = l = .36; m, box = 'decal_manhole', None
            else:
                w = l = rnd.uniform(.45, .95); m = 'decal_damage'; i, j = rnd.randrange(2) / 2, rnd.randrange(2) / 2; box = (i, j, i + .5, j + .5)
            P = lambda f, c: (a[0] + ux * f - uy * c, a[1] + uy * f + ux * c, a[2] + slope * f + up)
            if box is None:
                ring = [(math.cos(q * math.pi / 8), math.sin(q * math.pi / 8)) for q in range(16)]
                cu, cv, cr = .5, .5, .5
                put_uv(k, [P(l * p, w * q) for p, q in ring], m, [(cu + cr * p, cv + cr * q) for p, q in ring])
            else:
                put_uv(k, [P(-l, -w), P(l, -w), P(l, w), P(-l, w)], m, [(box[0], box[1]), (box[2], box[1]), (box[2], box[3]), (box[0], box[3])])
            count += 1
    return count


def put_uv(k, pts, mat, uv):
    k.face(pts, mat, (0, 0, 1))
    v, f, u = k.flat[(k.group, mat)]
    want = {tuple(round(q, 4) for q in k.place(p)): c for p, c in zip(pts, uv)}
    u[-len(pts):] = [want[tuple(round(q, 4) for q in v[i])] for i in f[-1]]


def bike(k, paint='bike_yellow'):
    """停在站上的車，車頭朝 +X。"""
    for x in (-.53, .53):
        pts = [(x + .33 * math.cos(i * .2244), 0, .34 + .33 * math.sin(i * .2244)) for i in range(29)]
        k.path(pts, .018, 'tyre', 4)
        for i in range(0, 28, 2):
            k.tube((x, 0, .34), pts[i], .004, 'steel', 3)
        arc = [(x + .37 * math.cos(a), 0, .34 + .37 * math.sin(a)) for a in np.linspace(.3, 2.6, 15)]
        for a, b in zip(arc, arc[1:]):
            k.face([(a[0], -.035, a[2]), (b[0], -.035, b[2]), (b[0], .035, b[2]), (a[0], .035, a[2])], paint, (0, 0, 1))
    k.path([(.53, 0, .34), (.42, 0, .72), (.36, 0, 1.0)], .024, 'bike_white', 6)
    k.path([(.42, 0, .70), (.15, 0, .42), (-.12, 0, .30), (-.53, 0, .34)], .03, 'bike_white', 6)
    k.path([(-.02, 0, .29), (-.24, 0, .92)], .022, 'bike_white', 6)
    k.box(-.40, -.14, -.075, .075, .96, 1.01, 'black')
    side = [(-.13, .36), (-.2, .66), (-.42, .745), (-.93, .715), (-.78, .6), (-.7, .5), (-.4, .49), (-.32, .36)]     # 後輪的黃色側蓋
    for y in (-.05, .05):
        for a, b, c, d in ((0, 1, 6, 7), (1, 2, 5, 6), (2, 3, 4, 5)):
            k.face([(side[q][0], y, side[q][1]) for q in (a, b, c, d)], paint, (0, y, 0))
    k.path([(.14, -.31, 1.07), (.22, -.2, 1.085), (.33, 0, 1.07), (.22, .2, 1.085), (.14, .31, 1.07)], .014, 'black', 5)
    k.box(.27, .40, -.1, .1, 1.05, 1.13, paint); k.box(.28, .39, -.085, .085, 1.13, 1.135, 'black')
    for h, g in ((.78, 0), (.85, .03), (.92, .06), (.98, .08)):     # 灰色塑膠籃的橫條
        for a in ((.48 - g / 2, .72 + g / 2, -.15 - g / 2, -.14 - g / 2), (.48 - g / 2, .72 + g / 2, .14 + g / 2, .15 + g / 2), (.47 - g / 2, .48 - g / 2, -.15 - g / 2, .15 + g / 2), (.72 + g / 2, .73 + g / 2, -.15 - g / 2, .15 + g / 2)):
            k.box(*a, h, h + .035, 'metal_grey')
    k.box(.48, .72, -.14, .14, .77, .78, 'metal_grey')


def quiet_spot(lines, near, x, y, room=(-6, -3, 0, 3, 6)):
    """離 (x, y) 最近、前後 6 公尺都沒有路口的一段路。"""
    best = None
    for n, (kind, half, pts, t) in enumerate(lines):
        if kind not in rd.LAYER or kind in ('service', 'pedestrian', 'footway', 'path'):
            continue
        for a, b in zip(pts, pts[1:]):
            d, ln = math.dist((x, y), a[:2]), math.dist(a[:2], b[:2])
            if d > 60 or ln < .3 or (best and d >= best[0]):
                continue
            ux, uy = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln
            if not any(near(a[0] + ux * s, a[1] + uy * s, n) for s in room):
                best = (d, n, a, b, half)
    if best or not room:
        return best or nearest(lines, x, y, skip=('service', 'pedestrian'))
    return quiet_spot(lines, near, x, y, room[1:-1])


def rack(k, bikes, cx, cy, z, ux, uy, sg, n=8):
    nx, ny = -uy * sg, ux * sg
    ang = math.degrees(math.atan2(uy, ux))
    with k.part('film_station'), k.at(cx, cy, z, ang):
        w = n * .78
        for j in range(n):
            s = -w / 2 + j * .78
            k.box(s - .08, s + .08, .42 * sg - .06, .42 * sg + .06, 0, .78, 'bike_white'); k.box(s - .085, s + .085, .42 * sg - .065, .42 * sg + .065, .62, .72, 'bike_yellow')
        k.box(w / 2 + .3, w / 2 + .85, -.14, .14, 0, 2.0, 'bike_white'); k.box(w / 2 + .3, w / 2 + .85, -.15, .15, 1.55, 1.95, 'bike_yellow')
        k.box(w / 2 + .38, w / 2 + .77, -.155, .155, 1.05, 1.4, 'glass')
    for j in range(n):
        if j % 4 != 1:
            s = -w / 2 + j * .78
            bikes.append((cx + ux * s - nx * .12, cy + uy * s - ny * .12, z, math.degrees(math.atan2(ny, nx))))


def plaza_station(k, land, name, plaza, buddha, bikes):
    """廣場上，車排在右手邊，一上車就面對大佛。"""
    d = math.dist(plaza, buddha)
    ux, uy = (buddha[0] - plaza[0]) / d, (buddha[1] - plaza[1]) / d
    at = lambda f, s: (plaza[0] + ux * f + uy * s, plaza[1] + uy * f - ux * s)
    (cx, cy), (x, y) = at(-15, 12), at(-17, 5)
    z = land.z(cx, cy) if callable(getattr(land, 'z', None)) else 45.8
    z = max(z, 45.8)
    rack(k, bikes, cx, cy, z, ux, uy, -1)
    stations.append(dict(name=name, x=round(cx, 2), y=round(cy, 2), z=round(z, 2), start=[round(x, 2), round(y, 2), round(math.atan2(uy, ux), 3)]))


def plaza_exit(lines):
    """廣場 → 南側出口 → 參道起點。"""
    end = min((p for kind, _, pts, _ in lines if kind == 'pedestrian' for p in (pts[0], pts[-1])), key=lambda p: math.dist(p[:2], (-270, -585.5)))
    assert math.dist(end[:2], (-270, -585.5)) < 4, end
    way = [landmarks.to_xy(*q) for q in ((112, 14), (104, 19), (98, 25), (96.5, 31), (94.5, 37))] + [end[:2]]
    pts = rd.resample(way, 2.0) + [end[:2]]
    run = np.concatenate([[0], np.cumsum([math.dist(a, b) for a, b in zip(pts, pts[1:])])])
    flat = next(i for i, p in enumerate(pts) if landmarks.to_uv(*p)[1] > 31)
    z = np.interp(run, [run[flat], run[-1]], [landmarks.PLAZA - .055, end[2]])
    lines.append(('pedestrian', 2.6, [(x, y, float(h)) for (x, y), h in zip(pts, z)], dict(highway='pedestrian')))
    exits.extend(pts)


def gate_way(lines):
    """參道終點 → 穿過大牌樓中間的門 → 接到卦山路。"""
    spot = lambda p: landmarks.arch_uv(p[0], p[1])
    walk = min((p for kind, _, pts, _ in lines if kind == 'pedestrian' for p in (pts[0], pts[-1])), key=lambda p: math.hypot(spot(p)[0], spot(p)[1] + 3))
    road = min((p for kind, _, pts, _ in lines if kind == 'unclassified' for p in pts), key=lambda p: math.hypot(spot(p)[0], spot(p)[1] - 13))
    assert math.hypot(spot(walk)[0], spot(walk)[1] + 3) < 4 and math.hypot(spot(road)[0], spot(road)[1] - 13) < 4, (spot(walk), spot(road))
    top = landmarks.GATE[2]
    for kind, _, pts, _ in lines:     # 步道到平台前要接平，不能高出來
        if tuple(walk) in [tuple(p) for p in (pts[0], pts[-1])]:
            for i, p in enumerate(pts):
                a, b = spot(p)
                if abs(a) < 14 and b > -23:
                    pts[i] = (p[0], p[1], min(p[2], top - (.12 if b > -7 else .04) + max(0, -8 - b) * .165))
    walk = (*walk[:2], top - .12)
    t = math.radians(-150.8); X, Y = landmarks.BIG_ARCH; at = lambda b: (X - b * math.sin(t), Y + b * math.cos(t))
    G = landmarks.GATE; deck = lambda b: float(np.interp(b, [G[0], G[1]], [G[2], G[3]])) - .12
    c = lambda a, b: (X + a * math.cos(t) - b * math.sin(t), Y + a * math.sin(t) + b * math.cos(t))
    lines.append(('pedestrian', 1.9, [(*c(a, 9.4), G[3] - .06) for a in range(-13, 14, 2)], dict(highway='pedestrian')))     # 坡底的鋪面
    lines.append(('pedestrian', 2.0, [tuple(walk)] + [(*at(b), deck(b)) for b in np.arange(-1.5, 10.1, 1.5)] + [tuple(road)], dict(highway='pedestrian')))


def station(k, land, lines, near, name, x, y, bikes, n=8, push=0, flip=False):
    """沿最近的馬路排一列車柱。"""
    _, i, a, b, half = (nearest(lines, x, y, skip=('service', 'pedestrian')) if push else quiet_spot(lines, near, x, y))
    print('STAGE 站點', name, lines[i][0], lines[i][3].get('name'), round(math.dist((x, y), a[:2])), flush=True)
    ln = math.dist(a[:2], b[:2]) or 1
    ux, uy = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln
    sg = 1 if (x - a[0]) * -uy + (y - a[1]) * ux > 0 else -1
    nx, ny = -uy * sg, ux * sg
    big = lines[i][0] in ('primary', 'secondary')
    off = push or (half + 1.15 if big else half + .1)
    cx, cy = a[0] + nx * off, a[1] + ny * off
    z = a[2] + rd.LAYER[lines[i][0]] + (.11 if big else .0)
    if push:
        z = 0  # 老家那塊的地面是平的
    rack(k, bikes, cx, cy, z, ux, uy, sg, n)
    # 起騎的位置：站前的車道上
    lane = 1 if half < 4 else half - 2.2
    turn = sg > 0
    if flip:  # 面向老家那邊，站在對面車道
        lane, turn = (.2 if half < 4 else -lane), not turn
    ahead = 10 * (-1 if turn else 1) if name == '彰化高中' else 0     # 離車柱遠一點，掉頭才不會擦到
    stations.append(dict(name=name, x=round(cx, 2), y=round(cy, 2), z=round(z, 2), start=[round(a[0] + nx * lane + ux * ahead, 2), round(a[1] + ny * lane + uy * ahead, 2), round(math.atan2(uy, ux) + (math.pi if turn else 0), 3)]))


def build(k, land, lines, near, bikes):
    with k.part('film_marks'):
        print('STAGE 斑馬線、號誌', *crossings(k, lines, near))
        pavements(k, lines, near)
        print('STAGE 補丁和人孔蓋', roadworks(k, lines, near))
    ov = lambda key: schools.spot(*schools.OVALS[key][:3])
    zs, ym, ch = ov('zs'), ov('ym'), ov('ch')
    arch, gate, buddha = landmarks.RED_ARCH, landmarks.BIG_ARCH, landmarks.BUDDHA
    plaza = landmarks.to_xy(*landmarks.PC)
    for name, (x, y) in (('老家三原', (-30, 9)), ('八卦山牌樓', (arch[0] - 22, arch[1] + 12)), ('大佛', landmarks.to_xy(72, 24)), ('卦山路口', (gate[0] + 20, gate[1] - 25)), ('中山國小', (zs[0], zs[1] + 60)), ('陽明國中', (ym[0] - 10, ym[1] - 70)), ('彰化高中', schools.spot('ch', 4, 24))):
        if name == '大佛':
            plaza_station(k, land, name, plaza, buddha, bikes)
            continue
        station(k, land, lines, near, name, x, y, bikes, push=8.2 if name == '老家三原' else 0, flip=name in FLIP)
    for name, note, (x, y), r in (
            ('老家', '三原西藥房。三隻狗在門口等你。', (2.4, 0), 24),
            ('八卦山牌樓', '紅色牌樓，往山上走就是大佛。', arch, 34),
            ('大佛迎賓牌樓', '穿過這裡，參道一路通到大佛腳下。', gate, 34),
            ('八卦山大佛', '1961 年落成，高約 22 公尺，坐在蓮花座上看著整個彰化市。', buddha, 62),
            ('九龍池', '大佛前廣場的九條金龍，後面牆上寫著「善心同渡慈航」。要下山，往右前方的鋪面路騎，會接上參道。', plaza, 24),
            ('中山國小', '中山路旁的老學校。', zs, 75), ('陽明國中', '老家東北邊的國中。', ym, 85), ('彰化高中', '八卦山腳下的高中。前面是華陽街校門，波浪磚牆後面是明德樓。', schools.spot('ch', 24, -6), 70)):
        places.append(dict(name=name, note=note, x=round(float(x), 1), y=round(float(y), 1), r=r))
