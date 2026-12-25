"""慈生街往南的盡頭：中山路對面那排店，和後面的八卦山。
店面的寬高由街景推估；山和亭閣是縮近的示意背景，實際更遠也更高。"""
import math
import random

from corners import facade, wavy
from lane import bar, scribble

SHOPS = ((-39.6, -87.1), (-23.9, -90.3))  # 西端、東端
RIDGE = ((-44.4, 16.6), (-39, 17.6), (-34, 18.6), (-29, 18.4), (-25, 18.7), (-20, 19.6), (-14, 20.8), (-8, 21.4), (-2, 21.8), (4, 21.0), (10, 19.4), (17, 17.6), (24, 15.6), (30, 12.5))


def build(k):
    with k.part('city'):
        hill(k)
        pavilions(k)
        rear_row(k)
    with k.at(0, -91, 0):
        with k.part('city'):
            corner_house(k)
        low_shop(k)
    with facade(k, *SHOPS):
        with k.part('city'):
            shells(k)
        with k.part('y09'):
            shops_2009(k)
        with k.part('y16'):
            shops_2016(k)
        with k.part('y24'):
            shops_2024(k)


# ---- 八卦山 ----
def ridge(x):
    for (a, h), (b, g) in zip(RIDGE, RIDGE[1:]):
        if x <= b:
            return h + (g - h) * max(0, x - a) / (b - a)
    return RIDGE[-1][1]


def slope(x, y):
    """山坡高度。西邊那段往馬路這頭彎過來，從慈生街看過去山稜才不會斷掉。"""
    w = min(1, max(0, (-33 - x) / 11.3))
    foot, crest = -101.5 + 6.0 * w, -123.5 + 18 * w
    t, top = (foot - y) / (foot - crest), ridge(x) + (13.6 - ridge(x)) * w
    return 1.2 + (top - 2.6) * (min(1, max(0, t)) ** .72 if t < 1 else max(.62, 1 - (t - 1) * 1.2))


def hill(k):
    rnd = random.Random(88)
    waves = [(rnd.uniform(.5, 1.9), rnd.uniform(.5, 1.9), rnd.uniform(0, 6.28)) for _ in range(9)]
    rough = lambda x, y: sum(math.sin(a * x + b * y + c) + math.sin(b * x - a * y + 2 * c) for a, b, c in waves) / 5
    nx, ny = 78, 34
    pts = [[(-44.3 + 74.3 * i / nx, -95.4 - 32.4 * j / ny) for i in range(nx + 1)] for j in range(ny + 1)]
    vs = [[(x, y, max(0, slope(x, y) + (.62 * rough(x, y) + rnd.uniform(-.35, .35)) * min(1, max(0, slope(x, y) - 1.2)))) for x, y in row] for row in pts]
    tone = ('hill_dark', 'hill_b', 'hill_b', 'hill_a', 'hill_a', 'hill_c')
    for j in range(ny):
        for i in range(nx):
            q = [vs[j][i], vs[j + 1][i], vs[j + 1][i + 1], vs[j][i + 1]]
            if max(p[2] for p in q) < 1.3:
                continue
            c = rough(q[0][0] + .5, q[0][1] - .5)
            for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                k.face(tri, tone[min(5, max(0, int(2.6 + 1.5 * c + rnd.uniform(-1.1, 1.1))))], (0, .3, 1))
    for row, n in ((vs[-1], (0, -1, 0)), ([r[0] for r in vs], (-1, 0, 0))):
        for p, q in zip(row, row[1:]):
            k.face([(p[0], p[1], 0), (q[0], q[1], 0), q, p], 'hill_dark', n)
    # 樹冠：一小團一小團，讓稜線和坡面參差
    for i in range(170):
        x, t = rnd.uniform(-43, 27), rnd.random() ** .7
        w = min(1, max(0, (-33 - x) / 11.3))
        y, r = -103 + 6 * w - (20.5 - 12 * w) * t, rnd.uniform(.8, 1.7)
        k.blob((x, y, slope(x, y) + r * .3), r, rnd.choice(('hill_a', 'hill_b', 'hill_b', 'hill_c', 'hill_dark')), 8800 + i, .8, .5)


def pavilions(k):
    """稜線上露出來的紅頂亭閣：左邊兩層的小亭，右邊一棟大屋頂。"""
    def roof(x, y, z, a, b, h, lift=.35):
        eave = [(x + sx * a, y + sy * b, z + lift) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for p, q in zip(eave, eave[1:] + eave[:1]):
            m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z)
            for u, v in ((p, m), (m, q)):
                k.face([u, v, (x, y, z + h)], 'hill_roof', ((p[0] + q[0]) / 2 - x, (p[1] + q[1]) / 2 - y, 1))
                k.face([u, v, (x, y, z)], 'hill_roof', (0, 0, -1))
    x, y = -27.3, -124.4
    for z, a, h in ((18.9, 1.95, .95), (20.0, 1.65, 1.35)):
        k.box(x - a * .72, x + a * .72, y - a * .72, y + a * .72, z - .95, z + .3, 'plaster_white')
        for i in range(5):
            t = x - a * .6 + a * 1.2 * i / 4
            k.box(t - .05, t + .05, y + a * .72, y + a * .74, z - .8, z, 'cloth_red')
        roof(x, y, z, a, a, h)
    k.tube((x, y, 21.2), (x, y, 21.9), .05, 'hill_roof', 6, True, .01)
    x = -32.6
    k.box(x - 2.9, x + 2.9, y - 1.4, y + 1.4, 16.5, 18.9, 'plaster_blush')
    for z, a, b, h in ((18.7, 3.7, 2.1, 1.7), (19.0, 1.3, 1.6, 1.2)):
        dx = 0 if a > 2 else -3.4
        top = [(x + dx - a * .35, y, z + h), (x + dx + a * .35, y, z + h)]
        for sy in (-1, 1):
            k.face([(x + dx - a, y + sy * b, z), (x + dx + a, y + sy * b, z), top[1], top[0]], 'hill_roof', (0, sy, 1))
        for sx in (-1, 1):
            k.face([(x + dx + sx * a, y - b, z), (x + dx + sx * a, y + b, z), top[(sx + 1) // 2]], 'hill_roof', (sx, 0, 1))
        bar(k, top[0], top[1], .16, .16, 'hill_roof')


# ---- 中山路對面 ----
def corner_house(k):
    """轉角的白色三層樓，頂樓搭了遮棚。"""
    x0, x1, d = -14.3, -4.2, -7.5
    k.box(x0, x1, d, 0, 0, 11.4, 'plaster_white')
    k.box(x0, x0 + .02, d, 0, 0, 11.4, 'plaster_sand')
    for z0, z1 in ((8.7, 10.2), (6.0, 7.5)):
        k.box(x0 + .5, x1 - .3, 0, .03, z0, z1, 'interior')
        for i in range(6):
            a = x0 + .6 + i * 1.55
            k.window(a, a + 1.4, z0 + .1, z1 - .1, .07, 'trim_teal', 'glass_lit_a' if i % 3 else 'glass_lit_b', 2, ())
        k.box(x0, x1, 0, .5, z0 - .18, z0, 'plaster_white')
    k.box(x0 - .1, x1, d, .4, 12.7, 12.82, 'metal_white')
    k.box(x0 + .3, x1 - .2, d + .5, -1.6, 11.4, 12.7, 'metal_dark')
    for i in range(5):
        x = x0 + .1 + i * 2.4
        k.tube((x, .2, 11.4), (x, .2, 12.7), .05, 'cloth_white', 6)
    k.face([(x0, 0, 5.0), (x1, 0, 5.0), (x1, 1.3, 4.3), (x0, 1.3, 4.3)], 'awning_maroon', (0, .4, 1))
    k.face([(x0, 0, 4.98), (x1, 0, 4.98), (x1, 1.3, 4.28), (x0, 1.3, 4.28)], 'awning_maroon', (0, -.4, -1))
    k.box(x0 + .3, x1 - .3, 0, .04, 0, 3.9, 'shutter_cream')
    k.box(x0 + .3, x0 + 1.4, .04, .06, 0, 3.2, 'interior')


def low_shop(k):
    """白樓旁邊的矮店，再過去是上山的小巷。"""
    x0, x1 = -19.2, -14.35
    with k.part('city'):
        k.box(x0, x1, -8.0, 0, 0, 5.9, 'plaster_blush')
        k.box(x0 - .2, x1, -8.2, .5, 5.9, 6.05, 'awning_char')
        k.box(-17.5, -15.8, 0, .03, 4.4, 5.6, 'interior')
        for x in (-17.0, -16.4):
            k.box(x, x + .05, .03, .05, 4.4, 5.6, 'wood_dark')
        # 旁邊一間山牆朝路的水泥屋
        k.box(-20.9, x0, -11, -.2, 0, 5.2, 'concrete_old')
        k.solid([(-20.9, -.2, 5.2), (x0, -.2, 5.2), (-20.0, -.2, 6.3), (-20.9, -11, 5.2), (x0, -11, 5.2), (-20.0, -11, 6.3)], [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2)], 'concrete_old')
        k.box(-20.4, -19.7, -.2, -.17, 2.8, 3.7, 'interior')
        # 小巷往裡走的幾間矮房
        for x, y0, y1, h, m, r in ((-21.6, -16.0, -11.2, 3.2, 'plaster_yellow', 'metal_white'), (-24.6, -17.0, -10.5, 3.6, 'plaster_grey', 'metal_grey'), (-22.6, -20.5, -16.6, 4.0, 'plaster_slate', 'metal_white')):
            k.box(x - .9, x + .9, y0, y1, 0, h, m)
            k.box(x - 1.1, x + 1.1, y0 - .1, y1 + .3, h, h + .14, r)
    with k.part('y09'):
        k.box(-18.7, x1 + .1, .02, .16, 3.1, 4.0, 'sign_cream')
        k.box(-18.7, x1 + .1, .15, .17, 3.1, 3.25, 'sign_yellow')
        for a, b, m in ((-15.7, -14.6, 'sign_navy'), (-17.9, -16.5, 'sign_coral')):
            scribble(k, a, b, .165, 3.62, .5, m, int(-a * 10))
        k.box(-19.2, x1, 0, .9, 2.92, 3.02, 'beam')
        k.box(-18.9, x1 - .1, 0, .04, 0, 2.9, 'awning_teal')
        k.box(-17.2, -16.0, .04, .06, 0, 2.5, 'interior')
    with k.part('y16'):
        k.face([(x0 - .2, 0, 6.0), (x1 - .8, 0, 6.0), (x1 - .8, 2.0, 5.0), (x0 - .2, 2.0, 5.0)], 'metal_dark', (0, .5, 1))
        k.box(-15.4, x1, .3, .34, 0, 5.4, 'metal_dark')
        k.box(-18.5, -15.4, .02, .14, 3.2, 3.9, 'sign_ghost')
        scribble(k, -18.2, -15.7, .145, 3.55, .42, 'sign_coral', 31)
        k.box(-19.2, -15.2, 0, .9, 2.95, 3.05, 'metal_white')
        k.box(-18.9, -15.5, 0, .04, 0, 2.9, 'cloth_blue')
    with k.part('y24'):
        # 空了好一陣子，外牆斑駁發黑
        k.box(x0, x1, 0, .03, 3.1, 5.9, 'awning_char')
        rnd = random.Random(24)
        for i in range(26):
            x, z, r = rnd.uniform(x0 + .3, x1 - .4), rnd.uniform(3.4, 5.6), rnd.uniform(.12, .42)
            k.face([(x + r * 1.6 * math.cos(a * 1.05) * rnd.uniform(.6, 1.2), .034 + i * .0004, z + r * math.sin(a * 1.05) * rnd.uniform(.6, 1.2)) for a in range(6)], rnd.choice(('plaster_grey', 'shutter_umber', 'concrete_dark')), (0, 1, 0))
        k.box(x0, x1, 0, .7, 2.95, 3.05, 'metal_grey')
        k.box(x0 + .2, x1 - .1, 0, .04, 0, 2.95, 'plaster_slate')


B0, B1, C0, C1, D0, D1 = 11.55, 15.9, 5.05, 11.45, .3, 4.95


def shells(k):
    """小巷右邊三間相連的店，外殼每年都一樣。"""
    k.box(B0, B1, -9, 0, 0, 5.9, 'plaster_grey')
    k.box(B0 - .1, B1 + .15, -9, .9, 5.9, 6.1, 'metal_white')
    k.box(B0 + .3, B1 - .3, 0, .03, 4.65, 5.75, 'interior')
    k.box(B0, B0 + .2, -.1, .7, 0, 5.9, 'plaster_white')
    k.box(B1 - .2, B1, -.1, .7, 0, 5.9, 'plaster_white')
    k.box(B0, B1, 0, .75, 4.35, 4.6, 'plaster_white')
    k.box(C0, C1, -8, 0, 0, 8.2, 'plaster_grey')
    k.solid([(C0 - .1, .5, 8.15), (C1 + .15, .5, 8.15), (C1 + .15, -4, 9.35), (C0 - .1, -4, 9.35), (C0 - .1, -8, 8.2), (C1 + .15, -8, 8.2)], [(0, 1, 2, 3), (3, 2, 5, 4), (0, 3, 4), (1, 5, 2)], 'metal_white')
    k.box(D0, D1, -8, 0, 0, 6.5, 'plaster_blush')
    k.solid([(D0 - .4, .7, 6.45), (D1, .7, 6.9), (D1, -4.5, 8.7), (D0 + 1.4, -4.5, 8.7), (D1, -8, 6.6), (D0 - .4, -8, 6.6)], [(0, 1, 2, 3), (3, 2, 4, 5), (0, 3, 5), (1, 4, 2)], 'metal_white')
    # 騎樓地磚和柱子
    k.box(D0, B1, 0, 2.3, 0, .12, 'slab')
    for x in (D0 + .1, C0, C1 + .05):
        k.box(x - .14, x + .14, .5, .8, 0, 3.0, 'plaster_grey')


def shops_2009(k):
    # 白招牌配藍白條紋棚
    k.box(B0 + .1, B1 - .1, .75, .9, 3.45, 4.75, 'sign_white')
    scribble(k, B0 + .5, B0 + 1.8, .905, 4.3, .5, 'sign_ink', 91)
    scribble(k, B0 + 1.9, B1 - .5, .905, 3.95, .3, 'sign_green', 92)
    n = 18
    for i in range(n):
        a, w = B0 - .2 + (B1 - B0 + .4) * i / n, (B1 - B0 + .4) / n
        for up in (1, -1):
            k.face([(a, .8, 3.4), (a + w, .8, 3.4), (a + w, 1.9, 2.75), (a, 1.9, 2.75)], 'cloth_purple' if i % 2 else 'cloth_white', (0, .5 * up, up))
    k.box(B0 + .2, B1 - .2, -.02, .02, .1, 3.4, 'interior')
    k.box(B1 - 2.3, B1 - .5, .5, 1.2, .1, 1.0, 'cloth_red')
    # 橘底招牌
    k.box(C0, C1 - .1, .75, .95, 3.2, 5.05, 'sign_orange')
    scribble(k, C0 + .4, C1 - .6, .955, 4.45, .85, 'sign_yellow', 93)
    scribble(k, C0 + .4, C1 - .5, .955, 3.55, .28, 'sign_cream', 94)
    k.box(C0, C1, .0, .8, 5.6, 6.6, 'plaster_white')
    scribble(k, C1 - 1.4, C1 - .5, .81, 6.1, .4, 'awning_teal', 95)
    for a, b in ((C0 + .5, C0 + 2.4), (C1 - 2.5, C1 - .6)):
        k.window(a, b, 6.75, 7.75, .05, 'frame_dark', 'glass_lit_a', 3, ())
    k.box(C0 + .2, C1 - .2, -.02, .02, .1, 3.1, 'interior')
    k.box(C0 - .12, C0 + .1, .75, 1.15, 3.2, 4.7, 'sign_red')
    # 右邊那間：一整排生鏽的鐵窗
    k.box(D0 + .2, D1 - .3, 0, .05, 4.2, 6.1, 'rust_sheet')
    for i in range(10):
        x = D0 + .3 + i * .43
        k.box(x, x + .05, .05, .1, 4.2, 6.1, 'wood_dark')
    k.box(D0, D1, 0, .9, 3.4, 3.7, 'plaster_grey')
    k.box(D0 + .3, D1 - .3, -.02, .02, .1, 3.3, 'cloth_blue')
    k.box(D0 + 2.2, D1 - .3, .02, .03, .1, 3.3, 'interior')


def shops_2016(k):
    # 深紅門面、木格門
    k.box(B0 + .1, B1 - .1, .6, .8, 3.3, 4.3, 'sign_maroon')
    scribble(k, B0 + .6, B1 - .6, .805, 3.85, .35, 'sign_brick', 61)
    k.box(B0 + .2, B1 - .2, 0, .05, .1, 3.3, 'wood_dark')
    for i in range(9):
        x = B0 + .35 + i * .46
        k.box(x, x + .05, .05, .09, .1, 3.2, 'sign_maroon')
    k.box(B0, B1, .8, 2.6, .1, .14, 'cloth_orange')
    # 墨綠大招牌，左邊一個白框標誌
    k.box(C0, C1 - .05, .7, .92, 2.95, 4.75, 'sign_green')
    k.box(C1 - 1.95, C1 - .5, .92, .94, 3.2, 4.5, 'sign_white')
    scribble(k, C1 - 1.75, C1 - .7, .945, 3.85, .4, 'sign_green', 62)
    scribble(k, C0 + .5, C1 - 2.3, .925, 3.85, .75, 'sign_white', 63)
    k.box(C0, C1, 0, .6, 5.25, 5.9, 'awning_green')
    wavy(k, (C0, .08, 5.9), (C1, .08, 5.9), (C0, .08, 8.15), (C1, .08, 8.15), 22, .02, 'metal_white')
    k.box(C0 + .2, C1 - .2, -.02, .02, .1, 2.95, 'cloth_blue')
    # 右邊兩塊紅招牌疊著
    for z0, z1 in ((3.55, 4.8), (2.6, 3.3)):
        k.box(D0 + .5, D1 - .6, .75, .9, z0, z1, 'sign_red')
        scribble(k, D0 + .8, D1 - .9, .905, (z0 + z1) / 2, (z1 - z0) * .55, 'sign_white', int(z0 * 10))
    k.box(D0 + .3, D1 - .3, 0, .05, 4.9, 6.2, 'rust_sheet')
    k.box(D0 + .2, D1 - .2, -.02, .02, .1, 2.6, 'interior')


def shops_2024(k):
    # 深木色門面，貼著幾張海報
    k.box(B0 + .1, B1 - .1, .5, .62, 3.3, 4.3, 'awning_char')
    for x in range(8):
        k.box(B0 + .3 + x * .5, B0 + .5 + x * .5, .62, .64, 3.55, 4.0, 'shutter_umber')
    k.box(B0 + .2, B1 - .2, 0, .05, .1, 3.3, 'wood_dark')
    for a, z, m in ((12.2, 1.5, 'awning_cream'), (13.1, 1.9, 'cloth_white'), (13.2, 1.0, 'cloth_red'), (14.6, 1.6, 'paper_old'), (15.0, 1.1, 'cloth_ice')):
        k.box(a, a + .55, .05, .07, z, z + .7, m)
    # 屋頂前那面大看板：三個人像，只畫色塊
    k.box(C0, C1 - .75, .7, .95, 4.75, 7.95, 'sign_white')
    k.box(C0 + .05, C1 - .8, .95, .96, 4.75, 5.15, 'awning_cream')
    for i in range(3):
        x = C0 + .95 + i * 1.88
        k.face([(x + .72 * math.cos(t), .965, 5.2 + 1.35 * max(0, math.sin(t)) ** .55) for t in [math.pi * j / 10 for j in range(11)]], 'net_green', (0, 1, 0))
        k.disc((x, .97, 6.95), .34, 'plaster_blush', (0, 1, 0), 14)
        k.disc((x, .968, 7.12), .4, 'interior', (0, 1, 0), 14)
    # 底下綠白相間的長招牌
    k.box(C0 - .1, C1 - .9, .7, .9, 3.05, 4.3, 'awning_grass')
    k.box(C0 + 2.2, C1 - .95, .9, .92, 3.75, 4.25, 'sign_ice')
    scribble(k, C0 + 2.4, C1 - 1.2, .925, 4.0, .3, 'sign_blue', 64)
    k.box(C0 + 2.4, C1 - 1.1, .9, .92, 3.15, 3.55, 'cloth_lime')
    k.box(C0 + .2, C1 - .2, -.02, .02, .1, 3.05, 'plaster_slate')
    k.box(C1 - 1.6, C1 - .5, .3, .36, .1, 2.7, 'cloth_white')
    # 右邊粉紅鐵捲門
    k.box(D0 + .3, D1 - .3, 0, .05, 4.5, 5.9, 'interior')
    k.box(D0, D1, 0, .5, 3.1, 4.4, 'plaster_pink')
    k.box(D0 + .3, D1 - .3, 0, .05, .1, 3.1, 'awning_char')


# ---- 老家正後方那排房子的背面 ----
def rear_row(k):
    """從空地往東看過去的一整排後陽台：開放走廊、米黃加蓋、拱頂鐵棚。位置由 2009、2016 兩個站位交會。"""
    s, ln = -37.2, 19.6
    with k.at(28.4, s, 0, 90):
        at = lambda y: y - s
        k.box(0, ln, -7, 0, 0, 7.55, 'concrete_moss')
        k.box(0, ln, -7, .5, 5.0, 5.75, 'metal_ice')
        for i in range(11):
            x = .5 + i * 1.75
            k.window(x, x + 1.35, 5.95, 7.35, .04, 'trim_teal', 'glass_lit_a' if i % 3 else 'interior', 2, ())
        k.box(at(-26.6), at(-25.65), .02, .1, 5.7, 7.4, 'trim_orange')
        # 開放走廊：白柱、橘紅欄杆
        a, b = at(-25.7), at(-18.2)
        k.box(a, b, -5, -1.6, 7.55, 10.0, 'interior')
        k.face([(a - .1, .6, 9.95), (b + .2, .6, 10.35), (b + .2, -5, 10.8), (a - .1, -5, 10.4)], 'metal_white', (0, 0, 1))
        k.face([(a - .1, .6, 9.9), (b + .2, .6, 10.3), (b + .2, -5, 10.75), (a - .1, -5, 10.35)], 'metal_grey', (0, 0, -1))
        for y in (-25.6, -22.45, -18.4):
            k.box(at(y) - .13, at(y) + .13, -.25, .02, 7.55, 10.1, 'plaster_white')
        for z in (7.95, 8.3, 8.65):
            k.tube((a, .0, z), (b, .0, z), .03, 'cloth_orange', 5)
        for i in range(12):
            x = a + (b - a) * i / 11
            k.tube((x, 0, 7.55), (x, 0, 8.65), .02, 'rust', 4)
        k.face([(at(-22.9), .1, 8.0), (at(-19.4), .1, 8.0), (at(-19.4), 1.1, 7.6), (at(-22.9), 1.1, 7.6)], 'metal_white', (0, .4, 1))
        # 米黃浪板加蓋
        a, b = at(-31.7), at(-25.7)
        k.box(a, b, -5, .35, 7.55, 9.7, 'metal_lime')
        k.box(a - .1, b + .1, -5, .55, 9.7, 9.8, 'metal_white')
        for y0, y1, z0, z1 in ((-27.5, -26.6, 8.7, 9.45), (-30.9, -29.1, 8.65, 9.25)):
            k.box(at(y0), at(y1), .35, .38, z0, z1, 'interior')
            k.box((at(y0) + at(y1)) / 2 - .03, (at(y0) + at(y1)) / 2 + .03, .38, .4, z0, z1, 'steel')
        # 兩座拱頂鐵棚
        a, b = at(-37.0), at(-31.7)
        k.box(a, b, -5, -.6, 7.55, 9.0, 'interior')
        k.box(a, b, -.02, .08, 7.2, 8.1, 'metal_grey')
        for p, q in ((a, (a + b) / 2), ((a + b) / 2, b)):
            m, pts = (p + q) / 2, []
            for i in range(9):
                t = math.pi * i / 8
                pts.append((m - (q - p) / 2 * math.cos(t), 9.0 + .95 * math.sin(t)))
            for (x, z), (u, w) in zip(pts, pts[1:]):
                k.face([(x, .3, z), (u, .3, w), (u, -5, w), (x, -5, z)], 'metal_grey', (0, 0, 1))
                k.face([(x, .3, z - .04), (u, .3, w - .04), (u, -5, w - .04), (x, -5, z - .04)], 'beam', (0, 0, -1))
                bar(k, (x, .3, z), (u, .3, w), .06, .1, 'steel')
            k.box(p - .05, p + .05, 0, .1, 7.55, 9.05, 'steel')
        # 後面一道米色高牆，牆頭兩座水塔
        k.box(at(-30.6), ln + 2.0, -7.2, -6.8, 0, 11.5, 'plaster_sand')
        for y in (-27.2, -29.0):
            k.tube((at(y), -4.6, 9.8), (at(y), -4.6, 10.9), .42, 'steel', 14, True)
