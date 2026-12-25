"""路口的號誌、路燈、電桿、電信箱。位置由三個年代的街景視線交會算出，高度是照片推估。"""
import math

from home import EAST, WEST

HOME_POST, HOME_LAMP, BOX = (-8.5, -4.05), (-9.0, -6.75), (-8.55, -5.2)
LANE_LAMP = (-13.2, -28.65)
SW_POST, NW_POST, NE_POST = (-22.0, 3.4), (-16.9, 23.0), (1.35, 14.7)
STEEL = 'pole_steel'


def spiral(k, x, y, z0, z1, r, n=8):
    """纏在桿子下段的黃黑斜紋，每 38 公分重複一次。"""
    m = max(2, round((z1 - z0) / .1))
    step = (z1 - z0) / m * 2 * math.pi / .38
    p = lambda i, j: (x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z0 + (z1 - z0) * j / m)
    # 每一格沿斜線切成兩個三角形，斜紋才不會變成鋸齒
    for j in range(m):
        for i in range(n):
            a = 2 * math.pi * (i + .5) / n
            for tri, u, v in (((p(i, j), p(i + 1, j), p(i + 1, j + 1)), .67, .33), ((p(i, j), p(i + 1, j + 1), p(i, j + 1)), .33, .67)):
                dark = int(((i + u) / n + (j + v) * step / (2 * math.pi)) * 2 + 99) % 2
                k.face(tri, 'black' if dark else 'mark_yellow', (math.cos(a), math.sin(a), 0))


def post(k, x, y, h, r=.11, r1=.08, foot='flare', stripe=(.5, 1.95)):
    """鋼桿：下段纏黃黑斜紋，底座是喇叭形鋼腳或梯形水泥墩。"""
    k.tube((x, y, 0), (x, y, h), r, STEEL, 12, True, r1)
    if stripe:
        spiral(k, x, y, *stripe, r + .012)
    if foot == 'flare':
        k.box(x - .3, x + .3, y - .3, y + .3, 0, .07, 'slab')
        k.tube((x, y, .07), (x, y, .5), .24, 'steel', 10, False, r + .01)
    else:
        lo, hi = .27, .16
        for s, t in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            quad = [(-lo, lo, 0), (lo, lo, 0), (hi, hi, .78), (-hi, hi, .78)] if t else [(lo, -lo, 0), (lo, lo, 0), (hi, hi, .78), (hi, -hi, .78)]
            k.face([(x + a * (t or s) if t else x + a * s, y + b * t if t else y + b, z) for a, b, z in quad], 'concrete_light', (s, t, .1))
        k.box(x - hi, x + hi, y - hi, y + hi, .76, .78, 'concrete_light')
        k.tube((x, y, .78), (x, y, .98), .16, 'steel', 10, False, r + .01)


def head(k, on, n=3, upright=False, r=.13):
    """號誌燈箱：燈面朝 +Y，紅燈在觀看者左手邊；upright 是直立的大燈箱。"""
    step = r * 2.5
    w = step * n / 2 + .03
    if upright:
        k.box(-.28, .28, -.14, .1, -w, w, 'signal_green')
        k.box(-.36, .36, .06, .1, -w - .06, w + .06, 'signal_green')
    else:
        k.box(-w, w, -.12, .08, -.19, .19, 'signal_green')
    for i in range(n):
        lamp = ('light_red', 'light_off', 'light_green')[i if n == 3 else min(i, 2)]
        d = step * ((n - 1) / 2 - i)
        c = (0, .105, d) if upright else (d, .085, 0)
        k.disc(c, r, lamp if lamp == on else 'light_off', (0, 1, 0), 14)
        # 半圓筒遮光罩，上長下短
        m, out = 10, .36 if upright else .24
        for j in range(m):
            a, b = (math.radians(-20 + 220 * q / m) for q in (j, j + 1))
            ln = lambda t: out * (.55 + .45 * max(0, math.sin(t)))
            p = lambda t, y: (c[0] + (r + .02) * math.cos(t), c[1] + y, c[2] + (r + .02) * math.sin(t))
            mid = (a + b) / 2
            for q in (1, -1):
                k.face([p(a, 0), p(b, 0), p(b, ln(b)), p(a, ln(a))], 'signal_green' if q > 0 else 'black', (q * math.cos(mid), 0, q * math.sin(mid)))


def mast(k, p, deg, z, arm, r=.07):
    """桿頂往外彎的橫臂。局部 X 指向臂端。"""
    with k.at(p[0], p[1], 0, deg):
        k.path([(0, 0, z - 1.15), (.12, 0, z - .62), (.42, 0, z - .22), (.9, 0, z - .04), (1.3, 0, z)], r, STEEL, 9)
        k.tube((1.3, 0, z), (arm, 0, z + .05), r, STEEL, 9, True, r * .7)


def signal(k, p, deg, z, arm, face, on, drop=0.0, **kw):
    """橫臂號誌。deg 是臂的方向，face 是燈面朝向（度，0＝東）。"""
    post(k, *p, z - 1.1, **kw)
    mast(k, p, deg, z, arm)
    a = math.radians(deg)
    with k.at(p[0] + math.cos(a) * (arm + .05), p[1] + math.sin(a) * (arm + .05), z - drop, face - 90):
        head(k, on)


def lamp_post(k, p, deg, z, arm=2.6, rise=1.1, light=True, foot='block', stripe=(1.0, 2.6), base=0.0):
    """路燈：桿頂彎成長弧，末端一個扁燈頭。"""
    if base == 0:
        post(k, *p, z, .11, .075, foot, stripe)
    with k.at(p[0], p[1], 0, deg):
        k.path([(0, 0, z), (.1, 0, z + rise * .35), (arm * .2, 0, z + rise * .66), (arm * .45, 0, z + rise * .88), (arm * .75, 0, z + rise * .98), (arm, 0, z + rise)], .05, STEEL, 8)
        k.tube((arm - .05, 0, z + rise - .01), (arm + .22, 0, z + rise - .03), .07, 'steel', 8, False, .13)
        k.tube((arm + .22, 0, z + rise - .03), (arm + .62, 0, z + rise - .05), .13, 'steel', 8, True, .08)
        k.face([(arm + .16, -.1, z + rise - .16), (arm + .58, -.1, z + rise - .16), (arm + .58, .1, z + rise - .16), (arm + .16, .1, z + rise - .16)], 'lamp_glow', (0, 0, -1))
        if light:
            k.lamps.append(tuple(k.m @ __import__('mathutils').Vector((arm + .35, 0, z + rise - .3))))


def brown_pole(k, x, y, h, r=.13):
    k.tube((x, y, 0), (x, y, h), r, 'wood_post', 9, True, r * .75)


def concrete_pole(k, x, y, h, stripe=True):
    k.tube((x, y, 0), (x, y, h), .17, 'concrete_light', 14, True, .12)
    if stripe:
        spiral(k, x, y, .6, 2.0, .185)


def bills(k, x, y, r, rows, deg):
    """貼在桿上的小廣告：只畫色塊和筆畫，不寫字。"""
    with k.at(x, y, 0, deg):
        for z0, z1, c, ink in rows:
            w = r + .06
            k.box(-w, w, r + .012, r + .02, z0, z1, c)
            n = max(1, int((z1 - z0) / .11))
            for i in range(n):
                z = z0 + (z1 - z0) * (i + .5) / n
                k.box(-w * (.55 + .3 * (i % 2)), w * (.8 - .25 * (i % 3) / 2), r + .02, r + .023, z - .025, z + .025, ink)


def camera(k, x, y, z, deg):
    with k.at(x, y, z, deg):
        k.tube((0, 0, 0), (.45, 0, 0), .025, 'steel', 6)
        k.box(.3, .42, -.02, .02, 0, .09, 'steel')
        k.box(.22, .56, -.07, .07, .08, .22, 'cloth_white')
        k.disc((.565, 0, .15), .05, 'black', (1, 0, 0), 10)


def hydrant(k, x, y, body='cloth_red', cap='cloth_white'):
    k.tube((x, y, 0), (x, y, .07), .17, body, 12, True)
    k.tube((x, y, .07), (x, y, .62), .1, body, 12)
    k.tube((x, y, .62), (x, y, .68), .14, cap, 12, True)
    k.tube((x, y, .68), (x, y, .82), .12, cap, 12, True, .04)
    for a, b in (((-.2, 0), (.2, 0)), ((0, -.19), (0, .19))):
        k.tube((x + a[0], y + a[1], .46), (x + b[0], y + b[1], .46), .06, body, 10, True)


def telecom_box(k, paint, h):
    with k.at(*BOX, 0, 8):
        k.box(-.34, .34, -.4, .4, 0, .12, 'slab')
        k.box(-.31, .31, -.37, .37, .12, h, paint)
        k.box(-.34, .34, -.4, .4, h, h + .05, 'steel')
        k.box(-.314, -.31, -.005, .005, .16, h - .04, 'frame_dark')
        for y in (-.06, .06):
            k.box(-.33, -.31, y - .02, y + .02, h * .55, h * .55 + .14, 'steel')


def build(k):
    with k.part('city'):
        sw_nw(k)
        far_lights(k)
        wires(k)
        # 老家街角：號誌、路燈、消防栓三個年代都在
        signal(k, HOME_POST, 174, 5.45, 4.1, 92, 'light_red')
        camera(k, *HOME_POST, 4.0, 200)
        lamp_post(k, HOME_LAMP, 180, 7.6, 3.1)
    with k.part('y09_16'):
        signal(k, NE_POST, -90, 5.6, 4.2, 180, 'light_green')
        temple_sign(k)
        lamp_post(k, (-4.35, 24.9), 166, 8.2, 2.0, foot='flare', stripe=None, light=False)
        # 路口還留著的舊木電桿，桿間一根橫木
        brown_pole(k, -8.05, -4.4, 7.5, .1)
        brown_pole(k, -8.65, -6.4, 6.8, .1)
        for z in (3.75, 5.25):
            k.tube((-8.0, -4.15, z), (-8.75, -7.5, z + .12), .045, 'wood_post', 6)
        brown_pole(k, -30.0, 5.75, 8.8, .16)
        spiral(k, -30.0, 5.75, .5, 1.9, .175)
        k.box(-30.7, -29.3, 5.7, 5.8, 8.2, 8.3, 'wood_post')
    with k.part('y09'):
        telecom_box(k, 'goods_blue', 1.36)
        with k.at(*BOX, 0, 8):
            for i, c in enumerate(('cloth_white', 'cloth_yellow', 'cloth_ice', 'cloth_yellow')):
                k.box(-.33, -.314, -.3, .3, .3 + i * .24, .46 + i * .24, c)
            for i in range(4):
                k.box(-.2, .22, -.374, -.37, .45 + i * .2, .53 + i * .2, 'black')
        hydrant(k, -8.9, -6.0, 'sign_brick', 'sign_brick')
        bills(k, *HOME_POST, .11, ((2.0, 2.5, 'cloth_yellow', 'black'),), 120)
        bills(k, *HOME_LAMP, .11, ((2.75, 3.4, 'cloth_yellow', 'black'),), 120)
        bills(k, *HOME_LAMP, .11, ((2.0, 2.65, 'cloth_yellow', 'black'),), -38)
        # 選舉看板靠在路燈腳邊，不寫人名
        with k.at(-9.36, -6.8, 0, 96):
            k.box(-.42, .42, 0, .03, .8, 1.62, 'cloth_white')
            for z, w, c in ((1.5, .3, 'sign_navy'), (1.3, .36, 'black'), (1.1, .34, 'cloth_red'), (.92, .3, 'sign_navy')):
                k.box(-w, w, .03, .034, z - .05, z + .05, c)
        for z0, z1, c in ((1.62, 2.25, 'cloth_yellow'), (.95, 1.55, 'cloth_red'), (.2, .88, 'cloth_yellow')):
            bills(k, *NE_POST, .11, ((z0, z1, c, 'black'),), -143)
    with k.part('y16'):
        telecom_box(k, 'paint_blue', 1.62)
        with k.at(*BOX, 0, 8):
            for i, c in enumerate(('cloth_white', 'cloth_ice', 'cloth_white')):
                k.box(-.2 + i * .17, -.05 + i * .17, -.376, -.37, .95, 1.5, c)
                for j in range(4):
                    k.box(-.18 + i * .17, -.07 + i * .17, -.38, -.376, 1.02 + j * .12, 1.07 + j * .12, ('sign_navy', 'cloth_red')[i % 2])
            for z in (.72, .8, .88):
                k.box(-.314, -.31, -.2, .16, z, z + .03, 'cloth_white')
            k.box(-.314, -.31, -.08, .08, 1.22, 1.38, 'cloth_white')
        hydrant(k, -8.9, -6.0, 'cone', 'cone')
        bills(k, *HOME_LAMP, .11, ((1.85, 2.3, 'cloth_white', 'cloth_red'), (1.35, 1.8, 'cloth_ice', 'black')), 120)
        bills(k, *NE_POST, .11, ((1.9, 2.3, 'cloth_white', 'black'), (1.42, 1.85, 'cloth_ice', 'sign_navy')), 159)
    with k.part('y24'):
        now(k)


def sw_nw(k):
    signal(k, SW_POST, 72, 5.8, 3.7, 0, 'light_green')
    k.tube((*SW_POST, 4.6), (*SW_POST, 7.6), .045, STEEL, 8, True)
    signal(k, NW_POST, 8, 6.75, 3.2, -84, 'light_red')
    k.tube((*NW_POST, 5.6), (*NW_POST, 8.1), .05, STEEL, 8, True)
    camera(k, *NW_POST, 4.6, 190)
    camera(k, *NW_POST, 4.6, -20)
    k.box(-16.75, -16.45, 22.86, 22.9, 3.5, 4.3, 'cloth_white')


def far_lights(k):
    lamp_post(k, (-32, 22.2), -70, 8.6, 2.6, stripe=None, light=False)
    lamp_post(k, (25.7, 14.5), -90, 7.0, 2.4, stripe=(.5, 1.7))
    lamp_post(k, (46, 14.4), -90, 7.4, 2.4, stripe=None)
    lamp_post(k, (-41.6, 10.2), 70, 7.4, 2.4, stripe=None)
    lamp_post(k, LANE_LAMP, 186, 7.4, 2.6)
    for x, y in ((31.2, 14.75), (48, 17.5), (-40.3, 25.5)):
        concrete_pole(k, x, y, 10.4)
        for z in (9.8, 8.9):
            k.box(x - .8, x + .8, y - .05, y + .05, z, z + .1, 'steel')


def wires(k):
    tower = (1.55, 16.85)  # 老屋門前的鐵格塔
    for dx, z in ((-.6, 9.95), (.6, 9.95), (0, 9.05)):
        k.wire((31.2 + dx, 14.75, z), (48 + dx, 17.5, z), .8)
    for dz in (0, .35):
        k.wire((31.2, 14.75, 9.0 + dz), (*tower, 9.1 + dz), .6)
        k.wire((*tower, 8.8 + dz), (*NW_POST, 7.7 + dz), .5)
        k.wire((*NW_POST, 7.6 + dz), (-40.3, 25.5, 8.9 + dz), .5)
    k.wire((*tower, 9.3), (*HOME_LAMP, 7.7), .5, .018)
    k.wire((*tower, 9.2), (4.86, 1.2, 10.4), .4)
    k.wire((*HOME_LAMP, 7.6), (*LANE_LAMP, 7.3), .45)
    k.wire((*HOME_LAMP, 6.6), (*LANE_LAMP, 6.4), .5)
    k.wire((*NW_POST, 7.9), (*SW_POST, 7.4), .4)
    k.wire((*HOME_LAMP, 7.4), (.0, -.1, 13.5), .5)


def temple_sign(k):
    """往慈生仁愛院的綠色路牌和旁邊的粉紅布旗。"""
    with k.at(*NE_POST, 0, -21):
        for z in (2.95, 4.1):
            k.box(.08, .2, -.05, .05, z, z + .06, 'steel')
        w, z0, z1 = .26, 2.65, 4.38
        k.box(.2, .24, -w, w, z0, z1, 'sign_green')
        for s, u in ((.244, EAST), (.196, WEST)):
            lo, hi = min(s, .22), max(s, .22)
            for c in (z0 + .03, z1 - .05):
                k.box(lo, hi, .03 - w, w - .03, c, c + .015, 'cloth_white')
            for y in (.03 - w, w - .042):
                k.box(lo, hi, y, y + .012, z0 + .03, z1 - .035, 'cloth_white')
            k.vtext('慈生仁愛院', 'hei', .22, (s, .055 if s > .22 else -.055, 4.18), u, 'cloth_white', 1.08)
            k.vtext('（老居工坊）', 'hei', .095, (s, -.15 if s > .22 else .15, 3.95), u, 'cloth_white', 1.12)
        k.box(.24, .246, -.13, .08, 2.8, 2.85, 'cloth_white')
        k.face([(.246, .08, 2.75), (.246, .08, 2.9), (.246, .19, 2.825)], 'cloth_white', (1, 0, 0))
        # 布旗
        for n in (1, -1):
            k.face([(-.12, .1, 4.9), (-.5, .16, 3.9), (-.42, .14, 2.6), (-.1, .08, 2.9)], 'cloth_pink', (0, n, 0))
        for z, c in ((4.1, 'cloth_red'), (3.7, 'cloth_blue'), (3.3, 'cloth_white'), (2.95, 'cloth_blue')):
            k.box(-.4, -.16, .125, .15, z - .1, z + .1, c)


def now(k):
    """2024：東北角換成桿頂兩個大號誌箱，路燈移到鐵塔頂，街角多了賣蘿蔔糕的布旗。"""
    x, y = NE_POST
    post(k, x, y, 9.3, .1, .07)
    for a, on in ((205, 'light_green'), (-25, 'light_green')):
        with k.at(x + math.cos(math.radians(a)) * .34, y + math.sin(math.radians(a)) * .34, 8.45, a - 90):
            head(k, on, 3, True, .24)
    k.box(x - .02, x + .1, y - .13, y - .11, 2.7, 3.5, 'sign_navy')
    k.box(x + .12, x + .5, y - .02, y + .02, 5.3, 5.55, 'sign_teal')
    lamp_post(k, (-3.0, 17.5), 178, 6.3, 2.7, .75, light=False, base=1)
    telecom_box(k, 'paint_sky', 1.12)
    hydrant(k, -8.9, -6.0, 'sill_pink', 'sign_cream')
    # 竹竿上的紅布旗
    with k.at(.12, .75):
        k.tube((-9.05, -5.15, .04), (-8.5, -4.55, 2.5), .018, 'pvc', 6)
        for n in (1, -1):
            k.face([(-9.0, -5.1, .55), (-8.52, -4.58, 2.4), (-9.2, -4.35, 1.75), (-9.5, -4.75, .5)], 'cloth_red', (-.6 * n, -.8 * n, .3 * n))
        for i, ch in enumerate('手工蘿蔔糕'):
            k.text(ch, 'hei', .26, (-9.08 - i * .035, -4.815 - i * .02, 1.95 - i * .29), (.75, -.66, 0), 'cloth_yellow')
        k.tube((-9.05, -5.15, 0), (-9.05, -5.15, .05), .18, 'pvc', 12, True)
    # 加水站街角的水泥電桿，旁邊兩根灰管和電表箱
    concrete_pole(k, -10.3, -18.0, 5.2, False)
    # 兩條窄窄的黃黑警示貼紙，一條朝馬路、一條朝空地
    for deg in (100, 20):
        with k.at(-10.3, -18.0, 0, deg):
            for i in range(12):
                z = .42 + i * .0775
                k.face([(-.06, .178, z), (.06, .178, z + .06), (.06, .178, z + .1375), (-.06, .178, z + .0775)], 'black' if i % 2 else 'mark_yellow', (0, 1, 0))
    for dx, dy, r in ((-.12, -.24, .045), (-.22, -.27, .035)):
        k.tube((-10.3 + dx, -18.0 + dy, 0), (-10.3 + dx, -18.0 + dy, 4.1), r, 'rail', 8)
    k.box(-10.72, -10.48, -18.1, -17.84, 1.4, 2.04, 'panel_tin')
    for r, m, d in ((.085, 'frame_dark', .004), (.062, 'glass_frost', .008)):
        k.disc((-10.6, -17.84 + d, 1.84), r, m, (0, 1, 0), 16)
    k.wire((-10.3, -18.0, 5.2), (*HOME_LAMP, 7.3), .35)
    k.wire((-10.3, -18.0, 5.3), (*LANE_LAMP, 7.3), .3)
