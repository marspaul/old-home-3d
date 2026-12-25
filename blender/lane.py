"""慈生街東側：加水站那排鐵皮屋和更南邊的樓。
位置由慈生街上七個街景站位的視線算出（照片推估）；各站位互差約一公尺，取中間值。"""
import math
import random

from mathutils import Vector

from cars import car
from corners import facade, lattice, stains, wavy
from home import EAST, FRONT, WEST, ac_unit, both_sides, light_box, scaled
from street import scooter, water_tank
from y2009 import bush, small_truck

ROW_N, ROW_S = (-10.5, -18.3), (-14.1, -40.2)
LEN = math.hypot(ROW_N[0] - ROW_S[0], ROW_N[1] - ROW_S[1])
DEEP, END = 3.95, 20.3  # 屋身深度、牆面最南端離北邊轉角的距離
DOOR = 2.66  # 一樓門面頂、浪板牆的下緣
POSTS = (.18, 5.0, 10.0, 15.92, 20.28)
WINDOWS = ((2.07, 3.14), (7.32, 8.6), (12.72, 13.97), (17.54, 18.73))
ROOF = ((.85, 5.58), (-1.2, 5.88), (-4.15, 5.3))  # 屋頂剖面：街側簷、屋脊、後簷


def build(k):
    import lane_west
    import lot
    with k.part('city'):
        with facade(k, ROW_S, ROW_N):
            shed(k)
        south_block(k)
    for era, fn in {'y09': shed_2009, 'y16': shed_2016, 'y16_24': shed_shared, 'y24': shed_2024}.items():
        with k.part(era), facade(k, ROW_S, ROW_N):
            fn(k)
    for era, m in (('y09_16', 'concrete_light'), ('y24', 'concrete_moss')):
        with k.part(era), facade(k, ROW_S, ROW_N):
            north_base(k, m)
    with k.part('y24'):
        for x, y in ((-15.45, -31.76), (-11.62, -10.56)):
            grate(k, x, y, .7, 1.13, -9)
    lane_west.build(k)
    lot.build(k)


# ---- 共用小工具 ----
def bar(k, p, q, w, h, mat):
    """兩點之間的方料。"""
    p, q = Vector(p), Vector(q)
    d = (q - p).normalized()
    s = d.cross(Vector((0, 0, 1)))
    s = s.normalized() if s.length > .01 else Vector((1, 0, 0))
    u = s.cross(d)
    c = [s * a * w / 2 + u * b * h / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4):
        j = (i + 1) % 4
        k.face([p + c[i], p + c[j], q + c[j], q + c[i]], mat, c[i] + c[j])
    k.face([p + v for v in c], mat, -d)
    k.face([q + v for v in c], mat, d)


def scallops(k, x0, x1, y, z, size, mat, edge):
    """棚子簾子下緣的扇形，外面一圈滾邊。"""
    n = max(2, round((x1 - x0) / size))
    r = (x1 - x0) / n / 2
    for i in range(n):
        c = x0 + r * (2 * i + 1)
        for f, m, lift in ((1, edge, .001), (.8, mat, .003)):
            k.face([(c + r * f * math.cos(math.pi * t / 7), y + lift, z - r * f * math.sin(math.pi * t / 7)) for t in range(8)], m, (0, 1, 0))


def canopy(k, x0, x1, z0, z1, out, mat, drop=.3, edge=None, size=.3, ragged=0, y=.03):
    """從牆面往外斜的帆布棚，前緣垂一片簾子；ragged 是破爛的下緣。"""
    top = [(x0, y, z0), (x1, y, z0), (x1, out, z1), (x0, out, z1)]
    k.face(top, mat, (0, .3, 1))
    k.face([(a, b, c - .012) for a, b, c in top], mat, (0, -.3, -1))
    for x, n in ((x0, -1), (x1, 1)):
        k.face([(x, y, z0), (x, out, z1), (x, out, z1 - drop * .8)], mat, (n, 0, 0))
        k.tube((x, y, z0 - .6), (x, out, z1 - .02), .014, 'steel', 5)
    k.tube((x0, out, z1), (x1, out, z1), .018, 'steel', 5)
    if ragged:
        rnd = random.Random(ragged)
        x = x0
        while x < x1 - .05:
            b, lo = min(x1, x + rnd.uniform(.2, .6)), z1 - drop * rnd.uniform(.35, 1.25)
            k.face([(x, out, z1), (b, out, z1), (b, out - .01, lo + rnd.uniform(-.06, .06)), (x, out - .01, lo)], mat, (0, 1, 0))
            x = b
    elif drop:
        k.box(x0, x1, out - .008, out, z1 - drop, z1, mat)
    if edge:
        scallops(k, x0, x1, out, z1 - drop, size, mat, edge)


def leaf_quad(k, p, n, s, mat, rnd):
    d = (n + Vector((rnd.uniform(-.8, .8), rnd.uniform(-.8, .8), rnd.uniform(-.8, .8)))).normalized()
    a = d.cross(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))).normalized()
    b = (a.cross(d) + Vector((0, 0, -.5))).normalized()
    k.face([p, p + a * s * .55 + b * s * .7, p + b * s * 1.7, p - a * s * .55 + b * s * .7], mat, d)


def ivy(k, surf, nu, nv, count, size, seed, base='leaf_dark', mats=('leaf', 'leaf', 'leaf_dark'), bump=.2):
    """一整片藤蔓：surf(u, v) 是底面，先鋪一層起伏的底，再撒葉片。"""
    rnd = random.Random(seed)
    waves = [(rnd.uniform(1, 4), rnd.uniform(1, 4), rnd.uniform(0, 6.28), rnd.uniform(.4, 1)) for _ in range(7)]

    def at(u, v):
        e = .02
        a = Vector(surf(min(1, u + e), v)) - Vector(surf(max(0, u - e), v))
        b = Vector(surf(u, min(1, v + e))) - Vector(surf(u, max(0, v - e)))
        n = a.cross(b)
        n = n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))
        h = sum(w * math.sin(p * u * 6.28 + q * v * 6.28 + c) for p, q, c, w in waves) / 3
        return Vector(surf(u, v)) + n * bump * h, n
    vs = [at(i / nu, j / nv)[0] for j in range(nv + 1) for i in range(nu + 1)]
    w = nu + 1
    k.solid(vs, [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(nv) for i in range(nu)], base)
    for _ in range(count):
        p, n = at(rnd.random(), rnd.random())
        leaf_quad(k, p + n * rnd.uniform(0, .12), n, size * rnd.uniform(.6, 1.3), rnd.choice(mats), rnd)


def tuft(k, rnd, x, y, z, h, n=9, mats=('grass', 'leaf', 'leaf_dry'), spread=.16):
    """一撮草：細長三角葉往外倒。"""
    for _ in range(n):
        a, r = rnd.uniform(0, 6.28), rnd.uniform(0, spread * .5)
        bx, by = x + math.cos(a) * r, y + math.sin(a) * r
        hh, lean, w = h * rnd.uniform(.55, 1.1), rnd.uniform(.15, .6), rnd.uniform(.012, .028)
        t = (bx + math.cos(a) * hh * lean, by + math.sin(a) * hh * lean, z + hh)
        k.face([(bx - math.sin(a) * w, by + math.cos(a) * w, z), (bx + math.sin(a) * w, by - math.cos(a) * w, z), t], rnd.choice(mats), (math.cos(a), math.sin(a), .4))


def scribble(k, x0, x1, y, z, h, mat, seed=0):
    """小到看不清的一行字：只畫長短不一的色塊。"""
    rnd = random.Random(seed)
    x = x1
    while x > x0 + .05:
        w = min(x - x0, rnd.uniform(.1, .5))
        k.box(x - w, x, y, y + .004, z - h / 2, z + h / 2, mat, 's')
        x -= w + rnd.uniform(.03, .08)


def X(s):
    """s 是離北邊轉角的距離，換成立面座標。"""
    return LEN - s


def outlined(k, s, font, size, p, u, mat, edge):
    """描一圈邊的招牌字：底下墊一份筆畫更粗的。"""
    p, u = Vector(p), Vector(u)
    k.text(s, font + 'x', size, tuple(p), tuple(u), edge)
    k.text(s, font + 'b', size, tuple(p + u.cross(Vector((0, 0, 1))) * .006), tuple(u), mat)


def grate(k, x, y, w, h, deg):
    """路邊水溝上生鏽的格子鐵板。"""
    with k.at(x, y, 0, deg):
        k.box(-w / 2, w / 2, -h / 2, h / 2, 0, .022, 'rust')
        for i in range(1, 6):
            k.box(-w / 2 + i * w / 6 - .012, -w / 2 + i * w / 6 + .012, -h / 2, h / 2, .022, .03, 'rust_plate')
        for i in range(1, 9):
            k.box(-w / 2, w / 2, -h / 2 + i * h / 9 - .012, -h / 2 + i * h / 9 + .012, .022, .031, 'rust_plate')


# ---- 鐵皮屋：每年都在的部分 ----
def north_base(k, mat):
    """朝空地那面的下半牆：早年是淺灰水泥，2024 流滿水漬。"""
    k.face([(LEN, y, z) for y, z in ((0, 0), (0, DOOR), (-DEEP, DOOR), (-DEEP, 0))], mat, (1, 0, 0))
    if mat == 'concrete_moss':
        with k.at(LEN, 0, 0, -90):
            stains(k, .05, DEEP - .05, DOOR - .02, .004, 71, 330, 2.6, ('stain_moss', 'stain_streak', 'stain_streak'), (.012, .07))
            stains(k, .05, DEEP - .05, 1.5, .01, 72, 90, 1.4, ('stain_moss', 'stain_streak'), (.012, .05))


def grille(k, x0, x1, z0, z1, panes):
    """白鐵窗格，後面兩片推拉窗：一片拉上簾子、一片開著。panes 由觀看者右手邊開始。"""
    m, e = (x0 + x1) / 2, .045
    for (a, b), c in zip(((x0, m), (m, x1)), panes):
        k.face([(a, -.09, z0), (b, -.09, z0), (b, -.09, z1), (a, -.09, z1)], c, (0, 1, 0))
    k.box(m - .025, m + .025, -.09, -.05, z0, z1, 'steel', 'tb')
    for a, b in ((x0 - e, x0), (x1, x1 + e)):
        k.box(a, b, -.02, .06, z0 - e, z1 + e, 'frame_white')
    for a, b in ((z0 - e, z0), (z1, z1 + e)):
        k.box(x0, x1, -.02, .06, a, b, 'frame_white')
    for i in range(1, 9):
        c = x0 + (x1 - x0) * i / 9
        k.box(c - .008, c + .008, .03, .046, z0, z1, 'frame_white', 'tb')
    for i in range(1, 5):
        c = z0 + (z1 - z0) * i / 5
        k.box(x0, x1, .046, .06, c - .008, c + .008, 'frame_white', 'we')


def shed(k):
    a, b = X(END), LEN
    holes = [(X(q), X(p), 4.2, 5.32) for p, q in WINDOWS]
    k.wall(a, b, DOOR, 5.66, 0, holes, 'metal_pistachio', .1)
    for h, panes in zip(holes, (('curtain_brown', 'interior'), ('glass_lit_a', 'glass_lit_a'), ('curtain', 'interior'), ('interior', 'curtain'))):
        grille(k, *h, panes)
    k.box(a, b, -.7, .0, DOOR - .02, DOOR + .03, 'ceiling')
    for s in POSTS:
        k.box(X(s) - .08, X(s) + .08, -.32, .04, 0, DOOR, 'concrete_light')
    k.box(a + .1, b - .1, -.75, -.7, 0, DOOR + .05, 'interior', 'wetb')
    k.face([(a, y, z) for y, z in ((0, 0), (0, DOOR), (-DEEP, DOOR), (-DEEP, 0))], 'concrete_old', (-1, 0, 0))
    for x, n in ((a, -1), (b, 1)):
        k.face([(x, y, z) for y, z in ((0, DOOR), (0, 5.68), (-1.2, 5.85), (-DEEP, 5.32), (-DEEP, DOOR))], 'metal_pistachio', (n, 0, 0))
    k.face([(a, -DEEP, 0), (b, -DEEP, 0), (b, -DEEP, 5.32), (a, -DEEP, 5.32)], 'metal_cream', (0, -1, 0))
    # 屋頂：浪板邊、簷下深色的封板、北面紅收邊
    a, b = X(END + .2), LEN + .12
    for (y0, z0), (y1, z1) in zip(ROOF, ROOF[1:]):
        wavy(k, (a, y0, z0), (b, y0, z0), (a, y1, z1), (b, y1, z1), 80, .022, 'metal_grey')
        k.face([(a, y0, z0 - .05), (b, y0, z0 - .05), (b, y1, z1 - .05), (a, y1, z1 - .05)], 'beam', (0, 0, -1))
        for x, m in ((a, 'beam'), (b, 'trim_crimson')):
            bar(k, (x, y0, z0 - .06), (x, y1, z1 - .06), .1, .2, m)
    k.box(a, b, .76, .82, 5.38, 5.55, 'beam')
    for s in (.36, 5.0, 10.0, 15.8):
        k.box(X(s) - .05, X(s) + .05, .02, .76, 5.36, 5.48, 'rail')
        k.box(X(s) - .07, X(s) + .07, .02, .1, 5.28, 5.5, 'rail')
    # 南北兩端的紅色鐵柱，下半截是水泥
    for s0, s1, m in ((-.02, .2, 'concrete_old'), (END - .06, END + .16, 'plaster_grey')):
        k.box(X(s1), X(s0), -.18, .06, DOOR, 5.6, 'trim_crimson')
        k.box(X(s1), X(s0), -DEEP - .04, -DEEP + .14, DOOR, 5.3, 'trim_crimson')
        k.box(X(s1 + .14 * (s0 > 1)), X(s0), -.2, .05, 0, DOOR, m)
    water_tank(k, X(11.8), -1.6, 5.7, .5)
    # 牆腳一路拉過去的白水管
    k.path([(X(9.4), .06, 3.0), (X(15.9), .06, 3.02), (X(16.0), .08, 3.06), (X(20.6), .1, 3.08)], .022, 'pvc', 6)
    # 店門口的水泥地和鏽掉的水溝鐵板
    k.box(X(END + .4), LEN + .3, .02, 1.35, 0, .035, 'slab', 'b')
    for s in (2.2, 9.0, 14.6):
        k.box(X(s) - .5, X(s) + .5, .7, 1.25, .035, .045, 'rust')


def shutters(k, spans, mat, z1=DOOR, post='pole_steel'):
    for a, b in spans:
        k.box(X(b), X(a), -.16, -.1, .04, z1, mat, 's')
        for s in (a, b):
            k.box(X(s) - .035, X(s) + .035, -.16, -.04, .04, z1, post)
        k.box(X(b), X(a), -.1, -.06, .04, .15, 'steel')


def big_ac(k, s, z):
    """掛在二樓外牆的大室外機：方格罩、下面兩片深色三角架。"""
    x0, x1 = X(s + .74), X(s)
    k.box(x0, x1, .1, .42, z, z + .76, 'pvc')
    k.box(x0 + .1, x1 - .14, .42, .43, z + .1, z + .66, 'shutter_dark')
    c = ((x0 + x1) / 2 - .02, .44, z + .38)
    for r in (.08, .16, .24):
        k.path([(c[0] + r * math.cos(t * math.pi / 8), c[1], c[2] + r * math.sin(t * math.pi / 8)) for t in range(17)], .007, 'pvc', 3)
    for i in range(6):
        k.box(x1 - .005, x1 + .006, .13, .39, z + .1 + i * .1, z + .14 + i * .1, 'frame_dark')
    for x in (x0 + .12, x1 - .12):
        for n in (1, -1):
            k.face([(x, .02, z - .34), (x, .02, z), (x, .44, z)], 'beam', (n, 0, 0))
        bar(k, (x, .02, z - .34), (x, .44, z - .02), .04, .04, 'beam')
    k.path([(x0, .2, z + .1), (x0 - .08, .14, z - .1), (x0 - .06, .1, z - .3), (x0 + .05, .08, 3.06)], .025, 'pvc', 6)


def barrel(k, x0, x1, prof, mat):
    """圓弧形的帆布棚：prof 是 (外伸, 高度) 的折線。"""
    for (y0, z0), (y1, z1) in zip(prof, prof[1:]):
        for n in (1, -1):
            k.face([(x0, y0, z0 - (n < 0) * .01), (x1, y0, z0 - (n < 0) * .01), (x1, y1, z1 - (n < 0) * .01), (x0, y1, z1 - (n < 0) * .01)], mat, (0, n * (z0 - z1), n * (y1 - y0) + n * .01))
    for x, n in ((x0, -1), (x1, 1)):
        k.face([(x, prof[0][0], prof[-1][1])] + [(x, y, z) for y, z in prof], mat, (n, 0, 0))


# ---- 2009 ----
def pinwheel(k, x, y, z, r):
    k.tube((x, y, z - r * 1.9), (x, y, z), .015, 'pvc', 5)
    for i, c in enumerate(('cloth_red', 'cloth_yellow', 'cloth_blue', 'awning_teal', 'cloth_pink', 'cloth_white', 'cloth_purple')):
        a = i * 2 * math.pi / 7
        p = lambda t, q: (x + math.cos(a + t) * r * q, y + .02, z + math.sin(a + t) * r * q)
        k.face([(x, y + .02, z), p(-.3, .7), p(.1, 1), p(.42, .6)], c, (0, 1, 0))
    k.disc((x, y + .03, z), r * .16, 'cloth_yellow', (0, 1, 0), 10)


def shed_2009(k):
    # 素食之家：木板招牌，窗戶下面挖一個缺口，兩支風車插在缺口角上
    z0, z1 = 3.28, 4.16
    pts = [(.52, z0), (.52, z1), (1.78, z1 - .02), (2.06, 3.8), (3.01, 3.82), (3.39, z1), (3.72, z1), (3.72, z0)]
    for poly in (pts[:4] + [(2.06, z0)], [(2.06, z0), (2.06, 3.8), (3.01, 3.82), (3.01, z0)], [(3.01, z0)] + pts[4:]):
        k.face([(X(s), .1, z) for s, z in poly], 'wood_sign', (0, 1, 0))
    for p, q in zip(pts, pts[1:] + pts[:1]):
        k.face([(X(p[0]), .04, p[1]), (X(q[0]), .04, q[1]), (X(q[0]), .1, q[1]), (X(p[0]), .1, p[1])], 'wood', (0, 0, p[1] + q[1] - 7.4))
    for ch, s, z, size in (('素', .98, 3.72, .74), ('食', 1.72, 3.76, .72), ('之', 2.54, 3.6, .56), ('家', 3.28, 3.7, .68)):
        k.text(ch, 'kaiy', size, (X(s), .106, z), FRONT, 'sign_red', stretch=1.45 if ch == '之' else 1)
        k.text(ch, 'kaix', size, (X(s), .112, z), FRONT, 'signal_green', stretch=1.45 if ch == '之' else 1)
    k.text('彰化店', 'hei', .11, (X(3.42), .106, 3.36), FRONT, 'cloth_red')
    pinwheel(k, X(1.95), .16, 4.08, .17)
    pinwheel(k, X(3.2), .16, 4.0, .16)
    # 黃綠條紋短棚，底下一支日光燈
    n = 14
    for i in range(n):
        a, w = X(3.5) + 3.24 * i / n, 3.24 / n
        k.face([(a, .03, 2.92), (a + w, .03, 2.92), (a + w, .3, 2.85), (a, .3, 2.85)], 'awning_teal' if i % 3 == 0 else 'cloth_yellow', (0, .3, 1))
        k.box(a, a + w, .28, .3, 2.76, 2.85, 'awning_teal' if i % 3 == 0 else 'cloth_yellow')
        k.box(a, a + w, .3, .304, 2.75, 2.78, 'cloth_red' if i % 2 else 'cloth_yellow')
    k.tube((X(1.75), .2, 2.72), (X(.62), .2, 2.72), .025, 'cloth_white', 6, True)
    shutters(k, ((.55, 3.88), (4.04, 4.95), (5.12, 8.86), (8.95, 9.74), (10.08, 11.0), (11.14, 14.98), (15.1, 15.84), (16.2, 20.06)), 'shutter_blue')
    # 轉角那根寬水泥柱，和柱上、鐵門上貼的紙
    k.box(X(.53), X(-.03), -.3, .05, 0, DOOR + .06, 'concrete_light')
    for s, w, a, b, c in ((.3, .13, 1.55, 2.12, 'cloth_white'), (.36, .1, 1.2, 1.46, 'cloth_ice'), (.18, .08, 1.05, 1.3, 'cloth_white'), (4.98, .1, 1.5, 2.0, 'goods_dark'), (4.98, .1, 1.1, 1.42, 'cloth_white'), (8.6, .12, 1.45, 1.8, 'cloth_yellow')):
        k.box(X(s) - w, X(s) + w, .052, .058, a, b, c)
    k.vtext('開工運來', 'kai', .13, (X(.3), .062, 2.02), FRONT, 'sign_ink', 1.05)
    for s in (17.35, 19.12):
        k.box(X(s) - .18, X(s) + .18, -.1, -.094, 1.66, 2.12, 'cloth_red')
        k.box(X(s) - .15, X(s) + .16, -.1, -.095, 1.5, 1.6, 'sign_brick')
        k.text('租', 'heib', .36, (X(s), -.09, 1.9), FRONT, 'sign_ink')
    # 室外機、掛出來的窗型冷氣；那扇窗用黃板塞住
    k.box(X(10.25), X(9.3), .06, .38, 2.7, 3.24, 'pvc')
    for s in (9.55, 10.0):
        k.disc((X(s), .385, 2.97), .19, 'shutter_dark', (0, 1, 0), 18)
        for r in (.07, .13):
            k.path([(X(s) + r * math.cos(t * math.pi / 6), .39, 2.97 + r * math.sin(t * math.pi / 6)) for t in range(13)], .006, 'pvc', 3)
    k.box(X(10.6), X(10.27), .06, .34, 2.75, 3.14, 'plaster_grey')
    a, b = X(13.97), X(12.72)
    k.face([(a, -.02, 4.2), (b, -.02, 4.2), (b, -.02, 5.32), (a, -.02, 5.32)], 'goods_tan', (0, 1, 0))
    a, b = X(13.4), X(12.72)
    k.box(a, b, -.02, .52, 4.2, 4.68, 'pvc')
    k.box(a + .05, b - .05, .52, .525, 4.25, 4.63, 'frame_dark')
    for i in range(5):
        k.box(b, b + .005, .06, .46, 4.27 + i * .08, 4.31 + i * .08, 'frame_dark')
    k.box(a - .06, b + .06, 0, .56, 4.14, 4.2, 'steel')
    for x in (a + .06, b - .06):
        bar(k, (x, .5, 4.14), (x, .02, 3.6), .03, .03, 'beam')
    # 藍棚是短短一截，黃棚伸得比較出來
    canopy(k, X(15.85), X(10.95), 2.86, 2.62, .5, 'cloth_blue', .2, 'cloth_pink', .22)
    canopy(k, X(20.22), X(16.0), 3.0, 2.7, .9, 'awning_mustard', .16, 'awning_mustard', .28)
    k.face([(X(20.2), .035, 3.012), (X(16.02), .035, 3.012), (X(16.02), .78, 2.76), (X(20.2), .78, 2.76)], 'awning_taupe', (0, .3, 1))
    k.tube((X(16.02), .07, 0), (X(16.02), .07, 2.9), .04, 'pvc', 8)
    k.box(X(9.6), X(8.9), .1, .5, .035, .3, 'goods_tan')
    with k.at(X(13.5), 1.2, .02, -90), scaled(k, .86, .87, .96):
        small_truck(k)
        k.box(-.74, .74, -2.04, .6, .72, .74, 'goods_dark')
        k.box(-.76, .76, .62, .68, 1.08, 1.86, 'cloth_blue')
        for a, b in ((-.62, -.24), (-.18, .18), (.24, .62)):
            k.box(a, b, .6, .69, 1.32, 1.66, 'car_glass')
        # 車頂的白色導流罩
        k.solid([(-.68, 1.75, 1.82), (.68, 1.75, 1.82), (.6, .85, 2.2), (-.6, .85, 2.2), (-.68, .8, 1.82), (.68, .8, 1.82)], [(0, 1, 2, 3), (3, 2, 5, 4), (0, 3, 4), (1, 5, 2)], 'car_white')
    for s, y, c, kind in ((19.15, 1.05, 'car_black', 'sedan'), (24.6, 1.5, 'car_slate', 'sedan'), (30.0, 1.6, 'car_black', 'wagon')):
        with k.at(X(s), y, .02, -90), scaled(k, .93, .93, .97):
            car(k, c, kind)


# ---- 諾克斯加水站（2016、2024） ----
def noah_logo(k, x, y, z, r):
    """花形外框裡一個小標。"""
    for f, m, lift in ((1, 'sign_white', 0), (.86, 'sign_noah_a', .004)):
        pts = [(x + r * f * (.92 + .1 * math.cos(6 * t)) * math.cos(t), y + lift, z + r * f * (.92 + .1 * math.cos(6 * t)) * math.sin(t)) for t in [2 * math.pi * i / 36 for i in range(36)]]
        k.face(pts, m, (0, 1, 0))
    k.disc((x, y + .008, z + r * .1), r * .34, 'sign_white', (0, 1, 0), 18)
    k.disc((x, y + .012, z + r * .1), r * .22, 'sign_noah_a', (0, 1, 0), 14)
    k.box(x - r * .5, x + r * .5, y + .008, y + .01, z - r * .52, z - r * .36, 'sign_white')


def noah_board(k, w, now):
    """招牌本身：t 是離左端的距離，照朝馬路那面量的比例縮放。2016 由藍漸層到青綠；2024 深藍底、右上斜切成綠的。"""
    y, full = .115, 4.9 if now else 4.65
    z0, z1 = (2.92, 4.06) if now else (3.02, 4.15)
    f = w / full
    at = lambda t, z, d=0: (w - t * f, y + d, z)

    def box(t0, t1, a, b, m, d=0):
        k.box(w - t1 * f, w - t0 * f, y - .004 + d, y + d, a, b, m)
    if now:
        k.box(0, w, 0, .1, z0, z1, 'sign_noah_navy')
        k.face([(w - t * f, .104, z) for t, z in ((.71, z1), (full, z1), (full, 3.1), (3.36, 3.1))], 'sign_noah_green', (0, 1, 0))
        outlined(k, '24', 'hei', .56, at(.51, 3.64), FRONT, 'sign_red', 'sign_cream')
        box(.09, .87, 3.12, 3.38, 'sign_cream')
        box(.11, .85, 3.14, 3.36, 'sign_noah_navy', .003)
        k.text('全天供應', 'hei', .18, at(.48, 3.25, .006), FRONT, 'sign_cream')
        logo, word, tail, small = (1.17, 3.6, .24), ((1.73, 3.54, .6), (2.3, 3.45, .54), (2.88, 3.52, .58)), (4.01, 3.6, .285), (3.36, 4.73, 3.2)
    else:
        for i, m in enumerate(('sign_noah_c', 'sign_noah_bc', 'sign_noah_b', 'sign_noah_ab', 'sign_noah_a')):
            k.box(w * i / 5, w * (i + 1) / 5, 0, .1, z0, z1, m)
        k.text('24', 'heib', .52, at(.42, 3.87), FRONT, 'sign_white')
        box(.03, .78, 3.4, 3.64, 'sign_white')
        k.text('全天供應', 'hei', .175, at(.405, 3.52, .004), FRONT, 'sign_noah_a')
        logo, word, tail, small = (1.12, 3.76, .24), ((1.74, 3.75, .56), (2.24, 3.66, .5), (2.68, 3.73, .5)), (3.72, 3.87, .29), (3.5, 4.45, 3.49)
    k.box(0, w, -.01, .11, z1, z1 + .03, 'frame_white')
    noah_logo(k, w - logo[0] * f, y, logo[1], logo[2])
    for ch, (t, z, size) in zip('諾克斯', word):
        k.text(ch, 'kaib', size, at(t, z), FRONT, 'sign_white')
    k.text('自助加水站', 'hei', tail[2], at(tail[0], tail[1]), FRONT, 'sign_white')
    k.text('中正站', 'hei', .12, at(small[0] - .24 if not now else 3.6, small[2]), FRONT, 'sign_white')
    scribble(k, w - small[1] * f, w - (small[0] + (.05 if not now else .5)) * f, y - .002, small[2], .08, 'sign_white', 4)
    scribble(k, w - (4.7 if now else 4.45) * f, w - (3.4 if now else .1) * f, y - .002, 3.05 if now else 3.17, .1, 'sign_white', 5)


def shed_shared(k):
    """2016、2024 都在的：轉角的吊牌、加水機門面。"""
    L = LEN
    x0, x1, y0, y1, z0, z1 = X(.4), X(.15), .25, 2.2, 4.42, 5.26
    light_box(k, x0, x1, y0, y1, z0, z1, 'sign_noah_blue', 'frame_white')
    c = (y0 + y1) / 2
    for x, u, s in ((x0 - .03, WEST, 1), (x1 + .03, EAST, -1)):
        p = lambda t, z, d=.006: (x + s * d, c - s * t, z)
        k.face([p(-.44, z1 - .04), p(.93, z1 - .04), p(.93, z1 - .58)], 'sign_noah_green', (-s, 0, 0))
        k.text('24', 'heib', .42, p(-.62, 4.92, 0), u, 'sign_cream')
        for t0, t1, a, b, m, d in ((-.87, -.37, 4.5, 4.68, 'sign_cream', .004), (-.85, -.39, 4.52, 4.66, 'sign_noah_blue', .002)):
            k.face([p(t0, a, d), p(t1, a, d), p(t1, b, d), p(t0, b, d)], m, (-s, 0, 0))
        k.text('全天供應', 'hei', .108, p(-.62, 4.59, 0), u, 'sign_cream')
        k.text('加水站', 'heib', .4, p(.26, 4.85, 0), u, 'sign_cream')
    for y in (.5, 1.9):
        k.tube(((x0 + x1) / 2, y, z1), ((x0 + x1) / 2, y, 5.6), .025, 'steel', 6)
    # 玻璃門面：左半加水機、右半玻璃門
    a, m, b, d = .42, 2.17, 3.95, 4.88
    k.box(X(d), X(a), -.6, -.55, 0, DOOR, 'interior')
    k.box(X(d), X(a), -.06, .02, 2.4, DOOR, 'frame_white')
    for s in (a, m, b, d):
        k.box(X(s) - .035, X(s) + .035, -.06, .05, .05, 2.42, 'frame_white')
    for z, h in ((.05, .07), (2.08, .05), (2.36, .06)):
        k.box(X(b), X(a), -.06, .05, z, z + h, 'frame_white')
    k.face([(X(m), -.02, 1.36), (X(a), -.02, 1.36), (X(a), -.02, 2.4), (X(m), -.02, 2.4)], 'glass_shop', (0, 1, 0))
    k.face([(X(b), -.02, .1), (X(m), -.02, .1), (X(m), -.02, 2.4), (X(b), -.02, 2.4)], 'glass_shop', (0, 1, 0))
    for i, ch in enumerate('淨水設備展示'):
        x = X(.6 + i * .27)
        k.box(x - .115, x + .115, 0, .006, 2.14, 2.35, 'sign_white')
        k.text(ch, 'hei', .18, (x, .012, 2.245), FRONT, 'sign_red')
    for i, (w, h, c) in enumerate(((.36, .6, 'goods_blue'), (.3, .42, 'cloth_white'), (.34, .66, 'cloth_blue'))):
        k.box(X(.85 + i * .46) - w / 2, X(.85 + i * .46) + w / 2, -.45, -.2, 1.38, 1.38 + h, c)
    for i in range(3):
        k.tube((X(2.6 + i * .32), -.4, .1), (X(2.6 + i * .32), -.4, 1.25), .1, 'steel' if i % 2 else 'cloth_blue', 10, True)
    for i in range(3):
        x1 = X(a + .05 + i * .56)
        k.box(x1 - .53, x1, -.02, .07, .72, 1.36, 'panel_cream')
        k.box(x1 - .48, x1 - .05, .07, .076, 1.16, 1.31, 'cloth_white')
        k.box(x1 - .47, x1 - .25, .07, .078, .92, 1.12, 'frame_dark')
        k.disc((x1 - .13, .078, 1.02), .05, 'cloth_red', (0, 1, 0), 12)
        k.box(x1 - .48, x1 - .08, .07, .076, .77, .86, 'cloth_blue')
        k.path([(x1 - .25, .08, .82), (x1 - .27, .28, .6), (x1 - .23, .4, .26), (x1 - .33, .48, .05), (x1 - .58, .6, .04)], .016, 'black', 6)
    k.box(X(m), X(a), -.02, .05, .12, .72, 'cloth_blue')
    k.face([(X(m) + .05, .056, .16), (X(1.5), .056, .44), (X(1.2), .056, .33), (X(.75), .056, .56), (X(a) - .05, .056, .27), (X(a) - .05, .056, .16)], 'awning_teal', (0, 1, 0))
    k.box(X(m) + .1, X(a) - .05, .08, .4, .035, .12, 'steel')
    k.box(X((m + b) / 2) - .025, X((m + b) / 2) + .025, -.04, .03, .1, 2.1, 'frame_white')
    for s in (2.95, 3.17):
        k.tube((X(s), .05, .85), (X(s), .05, 1.2), .014, 'steel', 6)
    # 最右邊的窄門貼滿深藍海報
    k.box(X(d) + .04, X(b) - .04, -.02, .04, .1, 2.38, 'sign_noah_a')
    c = X((b + d) / 2)
    k.text('24', 'heib', .4, (c, .046, 2.1), FRONT, 'sign_orange')
    k.box(c - .3, c + .3, .04, .044, 1.74, 1.88, 'sign_white')
    k.text('全天供應', 'hei', .12, (c, .048, 1.81), FRONT, 'sign_noah_a')
    k.vtext('自助加水站', 'hei', .23, (c, .046, 1.56), FRONT, 'sign_red', 1.12)
    k.disc((c, .046, .3), .11, 'sign_red', (0, 1, 0), 18)
    big_ac(k, 18.98, 3.38)
    # 屋頂南端立著舊看板的鐵架，跟馬路垂直
    s = X(END - .1)
    ys = (-.75, -2.7, -3.85)
    for y in ys:
        k.tube((s, y, 5.4), (s, y, 8.45), .035, 'rail', 6)
    for z in (6.3, 6.95, 7.7, 8.4):
        bar(k, (s, ys[0], z), (s, ys[-1], z), .05, .05, 'beam')
    bar(k, (s, -.75, 7.6), (s, -2.7, 5.9), .03, .03, 'rail')


def corner_strip(k, now):
    """轉角柱上的細長直招。2024 換成深藍底、左邊一道深綠。"""
    x = X(.2)
    k.box(X(.4), X(0), .05, .1, .2, 2.4, 'sign_noah_navy' if now else 'sign_noah_a')
    if now:
        # 綠色從左上往下收成尖角
        k.face([(X(d), .103, z) for d, z in ((.01, 2.2), (.21, 2.2), (.17, 1.5), (.11, .95), (.01, .5))], 'sign_noah_green', (0, 1, 0))
        for a, b, c, e in ((.05, .35, .27, .285), (.05, .35, .395, .41), (.05, .065, .27, .41), (.335, .35, .27, .41)):
            k.box(X(b), X(a), .1, .106, c, e, 'sign_cream')
        noah_logo(k, x, .104, 2.15, .15)
        outlined(k, '24', 'hei', .24, (x, .108, .56), FRONT, 'sign_red', 'sign_cream')
        k.text('中正站', 'hei', .1, (x, .108, .34), FRONT, 'sign_white')
    else:
        k.text('24', 'heib', .22, (x, .108, 2.22), FRONT, 'sign_orange')
        k.box(X(.37), X(.03), .1, .104, 1.94, 2.05, 'sign_white')
    k.vtext('自助加水站', 'hei', .19, (x, .108, 1.76), FRONT, 'sign_white', 1.1)


def laundry(k, x0, x1, y, z, seed):
    """曬在棚子邊的衣服。"""
    rnd = random.Random(seed)
    k.tube((x0, y, z), (x1, y, z), .012, 'steel', 5)
    x = x0 + .12
    while x < x1 - .2:
        w, h, c = rnd.uniform(.26, .4), rnd.uniform(.45, .75), rnd.choice(('sign_navy', 'goods_dark', 'cloth_red', 'awning_tarp', 'plaster_grey', 'cloth_white'))
        for n in (1, -1):
            k.face([(x, y + .02 * n, z - h), (x + w, y + .03 * n, z - h * .96), (x + w, y, z - .1), (x + w * .7, y, z), (x + w * .3, y, z), (x, y, z - .1)], c, (0, n, 0))
        x += w * .8


def shed_2016(k):
    L = LEN
    with k.at(X(4.65), .04, 0):
        noah_board(k, 4.65, False)
    with k.at(L + .04, .06, 0, -90):
        noah_board(k, 4.06, False)
    corner_strip(k, False)
    canopy(k, X(5.4), X(-.3), 2.95, 2.56, .8, 'awning_navy', .16)
    # 側牆上貼成一片的小廣告
    rnd = random.Random(24)
    for i in range(11):
        y, z = -.55 - (i % 4) * .28, 2.1 - (i // 4) * .32
        k.box(L + .002, L + .008, y - .12, y + .12, z - .14, z + .12, rnd.choice(('cloth_white', 'cloth_ice', 'cloth_yellow', 'cloth_blue')))
        for j in range(3):
            k.box(L + .008, L + .011, y - .09, y + rnd.uniform(0, .09), z - .09 + j * .07, z - .065 + j * .07, rnd.choice(('sign_navy', 'cloth_red')))
    shutters(k, ((5.05, 8.0), (8.1, 9.9), (11.0, 14.74), (14.9, 15.8)), 'shutter_blue')
    # 綠帆布：北端前角綁得很低，往南慢慢抬高
    back = [(X(10.6), .03, 2.87), (X(8), .03, 2.86), (X(5.3), .03, 2.84)]
    front = [(X(10.6), 1.3, 2.7), (X(8), 1.35, 2.5), (X(5.15), 1.1, 1.98)]
    for i in range(2):
        for n in (1, -1):
            k.face([back[i], back[i + 1], front[i + 1], front[i]], 'tarp_green', (0, .4 * n, n))
        a, b = front[i], front[i + 1]
        k.face([a, b, (b[0], b[1] + .02, b[2] - .2), (a[0], a[1] + .02, a[2] - .22)], 'tarp_green', (0, 1, 0))
    k.path([front[2], (X(5.05), .3, 1.5), (X(5.0), .06, 1.2)], .01, 'steel', 5)
    k.tube((X(10.6), .05, 2.3), front[0], .018, 'steel', 6)
    # 破掉的藍棚：只剩骨架和幾條布
    p, q = Vector((X(10.5), .1, 3.34)), Vector((X(15.75), .1, 2.92))
    k.tube(tuple(p), tuple(q), .02, 'rust', 6)
    k.tube((p.x, .5, 3.26), (q.x, .5, 2.84), .014, 'rust', 5)
    rnd = random.Random(9)
    t = 0
    while t < .97:
        d = rnd.uniform(.05, .13)
        u, v = p.lerp(q, t), p.lerp(q, min(1, t + d))
        drop, out = rnd.uniform(.1, .22), rnd.uniform(.35, .6)
        rag = [tuple(u), tuple(v), (v.x + rnd.uniform(-.1, .05), out, v.z - drop * rnd.uniform(.4, 1)), ((u.x + v.x) / 2, out + .05, u.z - drop), (u.x, out * .8, u.z - drop * .5)]
        for n in (1, -1):
            k.face(rag, 'tarp_ragged', (0, .5 * n, n))
        t += d * rnd.uniform(.6, .9)
    # 垂下來的破布條
    for i in range(7):
        c, w, h = p.lerp(q, rnd.random()), rnd.uniform(.05, .3), rnd.uniform(.15, .45)
        y = rnd.uniform(.3, .68)
        for n in (1, -1):
            k.face([(c.x - w, y, c.z - .1), (c.x + w, y, c.z - .13), (c.x + w * rnd.uniform(.1, .7), y + .04, c.z - .1 - h * rnd.uniform(.5, 1)), (c.x - w * .3, y + .05, c.z - .1 - h)], 'tarp_ragged', (0, n, 0))
    canopy(k, X(20.25), X(15.95), 2.98, 2.52, 1.15, 'awning_denim', .3, 'awning_rust', .26)
    k.tube((X(20.2), .08, 3.02), (X(16.0), .08, 3.02), .04, 'awning_mustard', 8, True)
    for s in (16.45, 19.7):
        scribble(k, X(s) - .35, X(s) + .2, 1.151, 2.36, .08, 'cloth_white', round(s * 9))
    for s in (15.85, 15.98):
        k.tube((X(s), .08, 0), (X(s), .08, 2.95), .035, 'pvc', 8)
    club(k, (('glass', 'cloth_white'), ('mesh', 'interior'), ('glass', None), ('glass', None), ('mesh', 'interior'), ('board', 'cloth_yellow')))
    # 深色長條椅
    for z, y, h in ((.4, .42, .04), (.5, .3, .1), (.64, .28, .1), (.78, .26, .1)):
        k.box(X(17.15), X(15.95), y, y + (.42 if z == .4 else .04), z, z + h, 'wood_dark')
    for s in (16.0, 17.1):
        k.box(X(s) - .03, X(s) + .03, .28, .82, .035, .4, 'wood_dark')
        k.box(X(s) - .03, X(s) + .03, .28, .84, .6, .65, 'wood_dark')
    laundry(k, X(21.3), X(20.35), .55, 2.15, 6)
    # 二十四小時計程車的吊牌，電話不放
    x = X(20.55)
    light_box(k, x - .1, x + .1, -.25, 1.3, 3.98, 5.05, 'sign_yellow', 'frame_dark')
    for xx, u, d in ((x - .105, WEST, 1), (x + .105, EAST, -1)):
        k.text('24H', 'heib', .24, (xx, .52 + d * .5, 4.72), u, 'sign_red')
        k.text('計程車', 'heib', .38, (xx, .52 - d * .22, 4.74), u, 'sign_red')
        # 下排是電話，只留色塊
        for i in range(8):
            c = .52 + d * (.66 - i * .19)
            k.box(xx - .004, xx + .004, c - .065, c + .065, 4.13, 4.42, 'sign_navy')
    k.tube((X(4.45), 1.05, 0), (X(4.45), 1.05, .82), .05, 'cloth_yellow', 10, True)
    # 轉角的盆樹、牆腳的藤蔓
    planter(k, X(-.06), .3, .26, 'plaster_grey', 16, ((1.5, .3, 5), (1.15, .22, 4)))
    for s, c, kind in ((7.6, 'car_black', 'sedan'), (13.0, 'car_silver', 'wagon'), (18.2, 'car_black', 'sedan'), (26.4, 'car_white', 'sedan')):
        with k.at(X(s), 1.95, .02, -90):
            car(k, c, kind)
    ivy(k, lambda u, v: (L + .08 + .5 * (1 - v), -3.9 + 3.6 * u, 1.5 * v * (.55 + .45 * math.sin(3 + 5 * u))), 12, 5, 420, .11, 61, 'leaf_shade', ('leaf_a', 'leaf_b', 'leaf_b'), bump=.12)


def planter(k, x, y, r, pot, seed, tiers):
    """有稜的盆子，一根主幹分成幾層平平展開的樹冠。tiers＝(高度, 半徑, 幾團)"""
    n = 12
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        lo, hi = r * .82, r
        k.face([(x + lo * math.cos(a), y + lo * math.sin(a), .035), (x + lo * math.cos(b), y + lo * math.sin(b), .035), (x + hi * math.cos(b), y + hi * math.sin(b), .4), (x + hi * math.cos(a), y + hi * math.sin(a), .4)], pot, (math.cos((a + b) / 2), math.sin((a + b) / 2), 0))
    k.tube((x, y, .4), (x, y, .43), r * 1.08, pot, n, True)
    rnd = random.Random(seed)
    k.path([(x, y, .4), (x + .04, y, tiers[-1][0] * .7), (x - .03, y + .02, tiers[0][0] - .08)], .022, 'wood', 6)
    for z, w, m in tiers:
        for i in range(m):
            a = 6.28 * i / m + rnd.uniform(-.3, .3)
            c = Vector((x + math.cos(a) * w * .55, y + math.sin(a) * w * .55, z + rnd.uniform(-.04, .06)))
            k.tube((x, y, z - .12), tuple(c), .01, 'wood', 4)
            k.blob(tuple(c), w * .42, 'leaf_shade', seed * 31 + i, .3)
            for _ in range(46):
                t, q = rnd.uniform(0, 6.28), w * .6 * math.sqrt(rnd.random())
                leaf_quad(k, c + Vector((math.cos(t) * q, math.sin(t) * q, rnd.uniform(-.03, .1))), Vector((0, 0, 1)), rnd.uniform(.035, .06), rnd.choice(('leaf_a', 'leaf_c', 'leaf_b')), rnd)


CLUB = (16.07, 16.76, 17.44, 18.1, 18.74, 19.42, 20.0)  # 門框位置，三個年代量到的差不到 0.2 公尺


def club(k, panels):
    """最南邊那間：古銅框的落地門，玻璃、菱格鐵門、海報。"""
    k.box(X(CLUB[-1]), X(CLUB[0]), -.62, -.58, 0, DOOR, 'interior')
    k.box(X(20.1), X(CLUB[0]), -.08, .02, 2.36, DOOR, 'plaster_grey')
    for s in CLUB:
        k.box(X(s) - .04, X(s) + .04, -.1, .03, .03, 2.36, 'frame_bronze')
    for i, (kind, c) in enumerate(panels):
        x0, x1 = X(CLUB[i + 1]) + .04, X(CLUB[i]) - .04
        lo, hi = .62 if kind == 'mesh' else .16, 2.28
        k.box(x0, x1, -.08, .0, .04, lo, 'frame_bronze')
        k.box(x0, x1, -.08, .0, hi, 2.36, 'frame_bronze')
        k.face([(x0, -.05, lo), (x1, -.05, lo), (x1, -.05, hi), (x0, -.05, hi)], c if kind == 'mesh' else 'glass_shop' if kind == 'glass' else 'goods_blue' if kind == 'waves' else 'interior', (0, 1, 0))
        rnd = random.Random(i + 50)
        if kind == 'mesh':
            mesh(k, x0, x1, lo, hi, -.03, .13)
        elif kind == 'glass' and c:
            k.box(x0 + .16, x1 - .1, -.05, -.045, 1.62, 1.95, c)
            scribble(k, x0 + .2, x1 - .14, -.045, 1.84, .05, 'sign_ink', i)
            scribble(k, x0 + .2, x1 - .14, -.045, 1.72, .05, 'sign_ink', i + 9)
        elif kind == 'board':
            # 玻璃後面立著黃色看板
            k.box(x0 + .06, x0 + .46, -.05, -.045, .75, 2.0, c)
            k.box(x0 + .1, x0 + .4, -.045, -.042, 1.02, 1.34, 'goods_dark')
            k.box(x1 - .2, x1 - .02, -.05, -.045, 1.3, 2.2, c)
            scribble(k, x0 + .1, x0 + .42, -.045, 1.8, .07, 'sign_ink', 3)
            scribble(k, x0 + .1, x0 + .42, -.045, 1.62, .07, 'sign_ink', 4)
        elif kind == 'waves':
            # 貼滿整扇門的海浪、釣魚海報
            for z0, z1 in ((.3, 1.16), (1.24, 2.2)):
                k.box(x0 + .05, x1 - .05, -.05, -.046, z0, z1, 'cloth_ice')
            for j in range(18):
                z, x, r = .4 + j * .1, rnd.uniform(x0 + .16, x1 - .16), rnd.uniform(.06, .13)
                k.face([(x + r * f, -.045 + j * .0003, z + r * g) for f, g in ((-1, 0), (-.4, .5), (.3, .75), (1, .2), (.2, .15), (.5, -.5))], rnd.choice(('goods_blue', 'awning_tarp', 'cloth_blue', 'goods_tan', 'cloth_white')), (0, 1, 0))


def mesh(k, x0, x1, z0, z1, y, step=.16, mat='frame_bronze'):
    """菱格鐵門。"""
    w, h = x1 - x0, z1 - z0
    for s in (1, -1):
        t = -h
        while t < w:
            p, q = max(t, 0), min(t + h, w)
            if q > p:
                f = lambda u: (x0 + u if s > 0 else x1 - u, y, z0 + u - t)
                k.tube(f(p), f(q), .007, mat, 3)
            t += step


def shed_2024(k):
    L = LEN
    with k.at(X(4.9), .04, 0):
        noah_board(k, 4.9, True)
    with k.at(L + .04, .06, 0, -90):
        noah_board(k, 4.06, True)
    corner_strip(k, True)
    # 淺藍圓弧棚，北端換過一塊深藍的，中間破了一個洞
    prof = ((.03, 2.92), (.35, 2.9), (.62, 2.78), (.78, 2.58), (.8, 2.36))
    for s0, s1, m in ((.15, .75, 'awning_navy'), (.75, 2.0, 'awning_pale'), (2.35, 5.0, 'awning_pale')):
        barrel(k, X(s1), X(s0), prof, m)
    barrel(k, X(2.35), X(2.0), prof[:3], 'awning_pale')
    # 手工古早味蘿蔔糕
    a, b, z0, z1 = X(10.9), X(5.0), 2.85, 4.18
    k.box(a, b, .03, .15, z0, z1, 'sign_red')
    k.box(a - .02, b + .02, .02, .16, z1, z1 + .03, 'frame_white')
    for i, ch in enumerate('手工'):
        k.text(ch, 'hei', .3, (b - .3, .16, 3.66 - i * .36), FRONT, 'sign_white')
    k.text('古早味蘿蔔糕', 'kaib', .62, (b - 2.4, .16, 3.44), FRONT, 'sign_white', stretch=.94)
    k.text('8號食堂', 'heib', .32, (b - 2.65, .16, 3.95), FRONT, 'sign_yellow')
    k.disc((b - 1.4, .155, 3.93), .16, 'sign_yellow', (0, 1, 0), 16)
    k.disc((b - 1.4, .158, 3.93), .11, 'sign_red', (0, 1, 0), 16)
    scribble(k, b - 3.7, b - 1.6, .152, 3.0, .13, 'sign_yellow', 12)
    for i, t in enumerate(('饅頭', '蛋餅', '蔥抓餅')):
        z = 3.93 - i * .4
        k.box(a + .26, a + 1.04, .15, .158, z - .16, z + .16, 'sign_blue')
        for x in (a + .26, a + 1.04):
            k.disc((x, .158, z), .16, 'sign_blue', (0, 1, 0), 14)
        k.text(t, 'hei', .25, (a + .65, .165, z), FRONT, 'sign_white')
    barrel(k, X(10.95), X(5.0), ((.03, 2.84), (.45, 2.82), (.8, 2.7), (.98, 2.5), (1.0, 2.3)), 'awning_umber')
    shutters(k, ((5.05, 8.0), (8.1, 9.9), (10.1, 10.95), (11.14, 14.9), (15.02, 15.78)), 'shutter_umber')
    cart(k)
    # 旁邊一支紅布條
    x = X(5.45)
    k.tube((x, 1.0, 0), (x, 1.0, 2.2), .016, 'pvc', 6)
    k.tube((x, 1.0, 0), (x, 1.0, .42), .05, 'cloth_yellow', 8, True)
    k.tube((x, 1.0, 2.16), (x - .5, 1.0, 2.1), .01, 'pvc', 5)
    for n in (1, -1):
        k.face([(x - .02, 1.0, .65), (x - .02, 1.0, 2.16), (x - .5, 1.0, 2.1), (x - .46, 1.0, .72)], 'cloth_red', (0, n, 0))
    k.vtext('蛋餅蔥抓餅', 'hei', .22, (x - .25, 1.01, 1.94), FRONT, 'cloth_white', 1.18)
    # 兩片青綠帆布棚，白色波浪邊；北邊那片的外角垂下來
    for s0, s1, za, zb, out in ((10.75, 15.76, 2.2, 2.5, 1.1), (16.05, 20.45, 2.52, 2.54, 1.2)):
        n = 10
        p = [(X(s0 + (s1 - s0) * i / n), .03, 2.96) for i in range(n + 1)]
        q = [(X(s0 + (s1 - s0) * i / n), out, za + (zb - za) * min(1, i / n * 2.2) - .02 * (i % 2)) for i in range(n + 1)]
        for i in range(n):
            for t in (1, -1):
                k.face([p[i], p[i + 1], q[i + 1], q[i]], 'canopy_teal', (0, .4 * t, t))
            u, v = q[i], q[i + 1]
            k.face([u, v, (v[0], v[1] + .01, v[2] - .24), (u[0], u[1] + .01, u[2] - .24)], 'canopy_teal', (0, 1, 0))
            k.face([(u[0], u[1] - .004, u[2]), (v[0], v[1] - .004, v[2]), (v[0], v[1], v[2] - .24), (u[0], u[1], u[2] - .24)], 'canopy_teal', (0, -1, 0))
            c, r = ((u[0] + v[0]) / 2, (u[2] + v[2]) / 2 - .24), abs(u[0] - v[0]) / 4
            for j in (-1, 1):
                for f, m, d in ((1, 'cloth_white', .012), (.82, 'canopy_teal', .014)):
                    k.face([(c[0] + j * r + r * f * math.cos(math.pi * w / 6), out + d, c[1] - r * .55 * f * math.sin(math.pi * w / 6)) for w in range(7)], m, (0, 1, 0))
        for i in (0, n):
            k.tube((p[i][0], .03, 2.3), q[i], .016, 'steel', 5)
        scribble(k, X(s1) + .12, X(s1) + .75, out + .012, zb - .1, .07, 'cloth_white', round(s1))
    for s in (15.86, 15.98):
        k.tube((X(s), .08, 0), (X(s), .08, 2.95), .035, 'beam', 8)
    club(k, (('waves', None), ('waves', None), ('mesh', 'interior'), ('mesh', 'interior'), ('glass', None), ('glass', 'cloth_ice')))
    chair(k, X(16.45), .5, 'plaster_grey')
    chair(k, X(17.15), .55)
    planter(k, X(.29), .6, .26, 'concrete_light', 24, ((1.8, .5, 7), (1.05, .28, 4)))
    for s, c, kind in ((13.8, 'car_black', 'suv'), (20.3, 'car_graphite', 'sedan'), (27.4, 'car_white', 'wagon')):
        with k.at(X(s), 1.7, .02, -90):
            car(k, c, kind)


def cart(k):
    """木頭攤車，收攤時靠在店門口。"""
    a, b, y0, y1 = X(8.1), X(6.55), .45, 1.1
    k.box(a, b, y0, y1, .3, .95, 'wood')
    k.box(a - .03, b + .03, y0 - .03, y1 + .03, .95, 1.0, 'steel')
    for x in (a, b - .06):
        for y in (y0, y1 - .06):
            k.box(x, x + .06, y, y + .06, 1.0, 1.8, 'wood')
    k.box(a - .12, b + .12, y0 - .1, y1 + .12, 1.8, 1.9, 'wood')
    for x in (a + .25, b - .25):
        k.tube((x, y1 - .1, .16), (x, y1 - .02, .16), .16, 'tyre', 14, True)
    k.box(a + .2, b - .5, y0 + .12, y1 - .1, 1.0, 1.12, 'cloth_white')


def chair(k, x, y, mat='awning_maroon'):
    k.box(x - .2, x + .2, y - .2, y + .2, .42, .46, mat)
    k.box(x - .2, x + .2, y - .22, y - .18, .46, .85, mat)
    for dx in (-.17, .17):
        for dy in (-.17, .17):
            k.tube((x + dx, y + dy, .035), (x + dx, y + dy, .42), .02, mat, 5)


# ---- 鐵皮屋再往南 ----
def meter_box(k, s, y, z0, z1, dial):
    """電桿上的米白色電表箱。"""
    x, w = X(s), .17
    k.box(x - w, x + w, y + .1, y + .42, z0, z1, 'panel_cream')
    k.box(x - w - .03, x + w + .03, y + .08, y + .46, z1, z1 + .03, 'plaster_grey')
    if dial:
        k.disc((x, y + .425, z1 - .25), .085, 'frame_dark', (0, 1, 0), 16)
        k.disc((x, y + .43, z1 - .25), .06, 'glass_frost', (0, 1, 0), 14)
    else:
        k.box(x - .1, x + .02, y + .42, y + .425, z1 - .3, z1 - .14, 'frame_dark')
        k.box(x - .02, x + .12, y + .425, y + .428, z1 - .38, z1 - .3, 'cloth_yellow')
    k.box(x - .1, x - .06, y + .42, y + .44, z0 + .12, z0 + .26, 'frame_dark')


def grey_house(k):
    """退在後面的灰水泥樓：頂樓加蓋米黃浪板，北簷和山牆收紅邊，屋頂上有水塔。"""
    s0, s1, y0, y1, zc = 28.2, 34.8, -3.6, -6.1, 8.2
    a, b = X(s1), X(s0)
    k.box(a, b, y1, y0, 0, zc, 'concrete_light', 't')
    gable = [(b, zc), (b, 9.75), (X(31.0), 10.15), (a, 7.7)]
    for y, n in ((y0, 1), (y1, -1)):
        k.face([(x, y, z) for x, z in gable + [(a, 7.6)]], 'metal_cream', (0, n, 0))
    k.face([(b, y0, zc), (b, y1, zc), (b, y1, 9.75), (b, y0, 9.75)], 'metal_cream', (1, 0, 0))
    for (p, z), (q, w) in zip(gable[1:], gable[2:]):
        k.face([(p + (p == b) * .55, y0 + .3, z), (p + (p == b) * .55, y1 - .2, z), (q, y1 - .2, w), (q, y0 + .3, w)], 'metal_grey', (0, 0, 1))
        k.face([(p + (p == b) * .55, y0 + .3, z - .05), (p + (p == b) * .55, y1 - .2, z - .05), (q, y1 - .2, w - .05), (q, y0 + .3, w - .05)], 'beam', (0, 0, -1))
    k.box(b + .5, b + .6, y1 - .2, y0 + .3, 9.62, 9.8, 'cloth_red')
    k.box(b - .06, b + .05, y0 - .05, y0 + .06, zc, 9.7, 'cloth_red')
    with k.at(b, y0, 0, -90):
        stains(k, .1, 4.8, zc - .02, .006, 88, 40, 1.8, ('plaster_grey', 'stain_a'), (.03, .12))
    for y, z in ((-4.9, 7.0),):
        k.box(b, b + .03, y - .5, y + .5, z, z + .9, 'interior')
        k.box(b + .03, b + .05, y - .03, y + .03, z, z + .9, 'steel')
    for s, z in ((30.2, 5.4), (32.6, 5.4), (30.2, 2.9)):
        k.window(X(s) - .6, X(s) + .6, z, z + 1.1, y0 + .04, 'frame_white', 'glass_lit_a', 2, ())
    for i in range(2):
        k.box(X(31.3 + i * 3.1), X(28.6 + i * 3.1), y0, y0 + .05, .05, 2.5, 'shutter_blue' if i else 'shutter')
    water_tank(k, X(29.6), -4.7, 9.7, .55)
    # 後面用綠網圍起來的鐵皮加蓋：北面一整排，西面是米黃板、綠網、淺綠板
    a, b, y0, y1 = X(33.0), X(29.25), -7.8, -12.2
    k.box(a, b, y1, y0, 0, 7.0, 'metal_grey')
    k.box(a, b + .05, y1, y0 + .06, 6.95, 7.06, 'beam')
    k.box(b, b + .06, y1, y0 + .06, 4.75, 6.25, 'net_jade')
    k.box(X(30.05), b + .06, y0, y0 + .06, 4.2, 6.3, 'net_jade')
    k.box(X(30.05), b, y0, y0 + .05, 6.3, 7.05, 'metal_cream')
    k.box(a, X(30.05), y0, y0 + .08, 0, 7.4, 'metal_green')
    k.box(b + .06, b + .08, -11.9, -11.0, 5.0, 6.05, 'glass_frost')
    for i in range(22):
        y = y1 + .1 + i * .205
        k.box(b + .06, b + .075, y, y + .03, 4.75, 7.0, 'steel_dim')
    # 更後面一棟白牆、頂樓加蓋米黃浪板的房子，屋簷收一圈橘邊
    a, b, m, y0, y1 = X(29.4), X(21.5), X(26.4), -12.3, -18.0
    k.box(a, b, y1, y0, 0, 8.5, 'plaster_white')
    k.face([(a, y0, 8.5), (b, y0, 8.5), (b, y0, 9.2), (m, y0, 10.25), (a, y0, 9.5)], 'metal_cream', (0, 1, 0))
    for x, n, z in ((a, -1, 9.5), (b, 1, 9.2)):
        k.face([(x, y0, 8.5), (x, y1, 8.5), (x, y1, z), (x, y0, z)], 'metal_cream', (n, 0, 0))
    for (p, z), (q, w) in (((a, 9.5), (m, 10.25)), ((m, 10.25), (b, 9.2))):
        bar(k, (p, y0 + .06, z), (q, y0 + .06, w), .16, .14, 'trim_orange')
        k.face([(p, y0 + .12, z + .08), (q, y0 + .12, w + .08), (q, y1, w + .08), (p, y1, z + .08)], 'metal_grey', (0, 0, 1))
    k.box(a - .05, a + .1, y0, y0 + .1, 8.5, 9.5, 'trim_orange')
    k.box(X(26.1), X(25.55), y0, y0 + .05, 7.05, 7.6, 'frame_white')
    k.box(X(26.05), X(25.6), y0 + .05, y0 + .06, 7.1, 7.55, 'interior')


def south_block(k):
    """鐵皮屋南邊：水泥電桿、退在後面的灰水泥樓。2009 還是空院子，後來蓋了米白浪板新棚。"""
    with facade(k, ROW_S, ROW_N):
        grey_house(k)
        k.tube((X(21.25), -.55, 0), (X(21.25), -.55, 5.8), .15, 'concrete_light', 14, True, .11)
        with k.part('y09'):
            yard_2009(k)
        with k.part('y16_24'):
            new_shed(k)
        with k.part('y24'):
            # 洗車的直招牌
            x = X(24.6)
            light_box(k, x - .1, x + .1, .1, .85, 2.95, 4.5, 'sign_noah_blue', 'frame_white')
            for ch, z in (('洗', 4.1), ('車', 3.4)):
                both_sides(k, x - .1, x + .1, .475, z, ch, 'heib', .6, 'sign_white')


def yard_2009(k):
    rnd = random.Random(909)
    meter_box(k, 21.25, -.55, 1.4, 2.05, False)
    # 後面的紅磚瓦房：生鏽浪板頂，北端是一段深色水泥牆
    k.box(X(28.2), X(20.75), -9.5, -5.2, 0, 3.3, 'brick')
    k.box(X(23.0), X(20.6), -5.2, -5.1, 2.6, 4.8, 'concrete_dark')
    for y0, y1 in ((-4.8, -7.2), (-9.7, -7.2)):
        wavy(k, (X(28.6), y0, 3.25), (X(22.9), y0, 3.45), (X(28.6), y1, 3.95), (X(22.9), y1, 4.6), 24, .035, 'rust')
    k.box(X(26.9), X(25.6), -5.22, -5.16, 0, 2.2, 'wood_dark')
    k.box(X(26.9), X(25.6), -5.22, -5.14, 2.25, 2.5, 'wood')
    # 矮水泥板牆：柱子夾著一片片橫板
    p, q, n = Vector((X(23.05), -3.4)), Vector((X(27.0), -4.1)), 3
    for i in range(n + 1):
        c = p.lerp(q, i / n)
        k.box(c.x - .07, c.x + .07, c.y - .07, c.y + .09, 0, 1.6, 'concrete_light')
        if i < n:
            d = p.lerp(q, (i + 1) / n)
            for j in range(4):
                bar(k, (c.x - .07, c.y, .2 + j * .37), (d.x + .07, d.y, .2 + j * .37), .05 + .02 * (j % 2), .35, 'concrete_old')
    for s, z, w in ((23.6, 1.3, .3), (23.62, .95, .34), (24.1, 1.22, .3), (24.15, .9, .4)):
        y = -3.4 - (s - 23.05) * .177 + .045
        k.box(X(s) - w / 2, X(s) + w / 2, y, y + .006, z - .025, z + .025, 'goods_blue')
        k.box(X(s) - .025, X(s) + .025, y, y + .006, z - .16, z + .16, 'goods_blue')
    k.flat_poly([(X(29.5), .7), (X(20.7), .7), (X(20.7), -5.1), (X(29.5), -5.1)], .012, 'lot_dirt')
    # 探出牆頭的樹：小葉、很密，左高右低
    for i in range(18):
        t = i / 17
        c = Vector((X(23.2 + 2.5 * t), rnd.uniform(-4.3, -3.6), rnd.uniform(1.9, 4.1 - 1.7 * t)))
        r = rnd.uniform(.5, .74)
        k.blob(tuple(c), r * .8, 'leaf_shade', 940 + i)
        for _ in range(230):
            d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
            leaf_quad(k, c + d * r * rnd.uniform(.72, 1.1), d, rnd.uniform(.07, .12), rnd.choice(('leaf_a', 'leaf_a', 'leaf_b', 'leaf_b', 'leaf_c')), rnd)
    k.tube((X(24.2), -4.0, 0), (X(24.2), -4.0, 2.4), .07, 'wood', 7)
    # 右邊的白浪板小棚和地上的不鏽鋼水塔
    a, b = X(29.6), X(26.2)
    k.box(a, b, -5.2, -3.9, 0, 2.1, 'concrete_old')
    wavy(k, (a - .1, -3.5, 2.2), (b + .5, -3.5, 2.28), (a - .1, -5.1, 2.6), (b + .5, -5.1, 2.66), 12, .03, 'cloth_white')
    k.box(a - .1, b + .5, -5.15, -5.0, 2.58, 2.7, 'cloth_red')
    for z in (.12, .45, .78):
        k.tube((X(26.35), -3.2, z), (X(26.35), -3.2, z + .33), .36, 'steel', 16, True)
    k.tube((X(26.35), -3.2, 1.11), (X(26.35), -3.2, 1.3), .36, 'steel', 16, True, .1)
    for i in range(26):
        x, y, r = X(rnd.uniform(20.9, 28.8)), rnd.uniform(-3.0, .5), rnd.uniform(.2, .55)
        k.face([(x + r * rnd.uniform(.6, 1.2) * math.cos(a * math.pi / 4), y + r * rnd.uniform(.5, 1) * math.sin(a * math.pi / 4), .016 + i * .0004) for a in range(8)], rnd.choice(('turf', 'turf', 'turf_dry')), (0, 0, 1))
    for i in range(130):
        tuft(k, rnd, X(rnd.uniform(20.8, 28.4)), rnd.uniform(-3.2, .6), 0, rnd.uniform(.1, .36), 7, ('grass', 'leaf_a', 'leaf_dry'))


def new_shed(k):
    """米白浪板的新棚，牆角一根灰水管；再過去是黑網蓋著的停車棚。"""
    meter_box(k, 20.95, -.35, 1.1, 1.98, True)
    a, b, h = X(23.7), X(21.38), 3.72
    k.box(a, b, -5.6, -.1, 0, h, 'metal_ice', 't')
    k.face([(a - .05, .02, h), (b + .05, .02, h), (b + .05, -5.7, h + .35), (a - .05, -5.7, h + .35)], 'metal_ice', (0, 0, 1))
    k.box(a - .05, b + .05, -.06, .03, h - .14, h + .02, 'plaster_white')
    k.tube((b - .12, -.04, 0), (b - .12, -.04, h - .15), .05, 'pole_steel', 8)
    k.box(X(23.0), X(22.4), -.1, -.06, 1.05, 1.75, 'frame_white')
    for s in (23.8, 26.0, 28.0):
        k.tube((X(s), -.2, 0), (X(s), -.2, 3.3), .05, 'rail', 7)
    wavy(k, (X(28.1), 0, 3.25), (X(23.75), 0, 3.35), (X(28.1), -3.5, 3.4), (X(23.75), -3.5, 3.5), 10, .05, 'beam')
