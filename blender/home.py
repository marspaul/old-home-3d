"""老家本體。原點在面馬路的西側牆角，X 往東沿馬路，Y 往馬路為正，屋身在 -Y。尺寸由兩個街景點交叉推估，非實測。"""
import math
import random

W = 4.5
FLOORS = [3.5, 6.8, 10.1]
ROOF = 13.4
PARAPET = 14.4
DEPTH = 12.1
ANNEX = 18.0
PILASTERS = [0.0, 4.45, 7.7, 11.7]
WEST, EAST, FRONT = (0, -1, 0), (0, 1, 0), (-1, 0, 0)


def diamond(cx, cz, w=.33, h=.17):
    return [(cx - w, cz), (cx, cz - h), (cx + w, cz), (cx, cz + h)]


def circle(cx, cz, r=.14, n=18):
    return [(cx + r * math.cos(2 * math.pi * i / n), cz + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def light_box(k, x0, x1, y0, y1, z0, z1, face, frame='rust'):
    k.box(x0, x1, y0, y1, z0, z1, face)
    e = .035
    for a, b in ((y0 - e, y0 + e), (y1 - e, y1 + e)):
        k.box(x0 - .015, x1 + .015, a, b, z0 - e, z1 + e, frame)
    for a, b in ((z0 - e, z0 + e), (z1 - e, z1 + e)):
        k.box(x0 - .015, x1 + .015, y0, y1, a, b, frame)


def both_sides(k, x0, x1, y, z, text, font, size, mat, stretch=1.0):
    k.text(text, font, size, (x0 - .03, y, z), WEST, mat, stretch=stretch)
    k.text(text, font, size, (x1 + .03, y, z), EAST, mat, stretch=stretch)


def ac_unit(k, x, y, z):
    k.box(x, x + .8, y, y + .32, z, z + .58, 'pvc')
    k.disc((x + .3, y + .335, z + .29), .22, 'frame_dark', (0, 1, 0))
    for r in (.08, .15, .21):
        k.path([(x + .3 + r * math.cos(t * math.pi / 8), y + .345, z + .29 + r * math.sin(t * math.pi / 8)) for t in range(17)], .006, 'pvc', 3)


def pot_plant(k, x, y, z, r, mat, seed, pot='terracotta'):
    k.tube((x, y, z), (x, y, z + r * .9), r * .42, pot, 14, True, r * .55)
    rnd = random.Random(seed)
    for i in range(5):
        a = rnd.uniform(0, 6.28)
        k.blob((x + math.cos(a) * r * .45, y + math.sin(a) * r * .45, z + r * (1.3 + .28 * i)), r * rnd.uniform(.45, .65), mat, seed * 10 + i)


def build(k):
    with k.part('home'):
        ground_floor(k)
        for i, z in enumerate(FLOORS):
            balcony(k, i, z)
        shell(k)
        roof(k)
        clutter(k)
    with k.part('y24'):
        signs(k)
        clutter_now(k)


def ground_floor(k):
    k.box(0, W, -DEPTH, 0.9, 0, .12, 'lot')
    # 騎樓柱：前排兩根、後排側面一根
    k.box(0, .42, -.42, 0, .12, 3.15, 'concrete_light')
    k.box(4.12, W, -.42, 0, .12, 3.15, 'concrete_light')
    k.box(0, .38, -4.75, -4.35, .12, 3.15, 'beige_wall')
    # 門楣，刻字已褪色
    k.box(0, W, -.35, .02, 2.72, 3.2, 'concrete_old')
    k.box(.35, 4.15, .02, .05, 2.79, 3.13, 'concrete_light')
    for i, ch in enumerate('三正中藥房'):
        k.text(ch, 'kai', .30, (3.75 - i * .75, .065, 2.96), FRONT, 'paint_faded')
    k.box(0, W, -4.4, 0, 3.12, 3.2, 'concrete_old')
    # 店面：四片玻璃鋁門
    k.wall(0, W, .12, 3.12, -4.35, [(.75, 3.75, .14, 2.55)], 'plaster_white', .12)
    k.box(.75, 3.75, -4.52, -4.46, .14, 2.55, 'interior')
    for i in range(4):
        k.window(.75 + i * .75, 1.5 + i * .75, .14, 2.1, -4.40, 'frame_beige', 'glass_shop', 1, (.38,), .05)
        k.window(.75 + i * .75, 1.5 + i * .75, 2.1, 2.55, -4.40, 'frame_beige', 'glass_shop', 1, (), .05)
    for x in (1.42, 2.95):
        k.box(x, x + .17, -4.35, -4.34, 1.15, 1.95, 'red_paper')
        k.vtext('大吉', 'kai', .15, (x + .085, -4.325, 1.76), FRONT, 'gold', 1.9)
    k.box(3.12, 3.62, -4.35, -4.34, 1.25, 1.85, 'cloth_white')
    k.box(3.15, 3.59, -4.34, -4.335, 1.28, 1.5, 'cloth_blue')
    # 東側鐵捲門
    k.box(W - .06, W, -4.35, -.42, .12, 3.12, 'plaster_white')
    k.box(W - .1, W - .05, -3.9, -1.2, .12, 2.6, 'shutter')
    # 西側開口上方的綠色遮雨布
    with k.part('y16_24'):
        k.face([(-.03, -.45, 3.2), (-.03, -4.4, 3.2), (-.28, -4.4, 2.86), (-.28, -.45, 2.86)], 'cloth_green', (-1, 0, .7))
        k.face([(-.28, -.45, 2.86), (-.28, -4.4, 2.86), (-.28, -4.4, 2.74), (-.28, -.45, 2.74)], 'cloth_green', (-1, 0, 0))
        for y in (-1.1, -3.8):
            k.text('三正中藥房', 'hei', .13, (-.295, y, 2.80), WEST, 'cloth_white')
    # 柱子上的「三原西藥房」直招
    k.box(4.14, 4.48, 0, .035, .75, 3.0, 'cloth_white')
    k.vtext('三原西藥房', 'hei', .36, (4.31, .05, 2.74), FRONT, 'cloth_blue', 1.2)


def balcony(k, i, z):
    k.box(.2, W, -1.35, 0, z - .28, z, 'concrete_old')
    lo, hi = z - .32, z + .82
    cz = z + .36
    k.holed_panel(0, W, lo, hi, -.13, 0, [diamond(.95, cz), circle(2.25, cz), diamond(3.55, cz)], 'concrete_old')
    if i == 0:
        k.disc((2.25, -.07, cz), .14, 'teal', (0, 1, 0))
    k.box(0, W, -.17, .03, hi, hi + .05, 'concrete_light')
    # 欄杆
    k.tube((.1, -.07, z + 1.17), (W - .05, -.07, z + 1.17), .022, 'rail')
    for j in range(8):
        x = .1 + j * (W - .15) / 7
        k.tube((x, -.07, hi), (x, -.07, z + 1.17), .013, 'rail', 5)
    for j in range(7):
        x = .1 + (j + .5) * (W - .15) / 7
        k.path([(x + .13 * math.cos(t * math.pi / 5), -.07, z + 1.02 + .11 * math.sin(t * math.pi / 5)) for t in range(11)], .008, 'rail', 4)
    # 退縮牆與綠框門窗
    top = (FLOORS + [ROOF])[i + 1] - .28
    wins = [(.5, 1.7, z + .8, z + 2.6), (2.05, 2.95, z + .05, z + 2.6), (3.2, 4.15, z + .8, z + 2.6)]
    k.wall(.2, W, z, top, -1.35, wins, 'concrete_dark', .14)
    for x in (1.86, 3.07):
        k.box(x - .1, x + .1, -1.35, -1.22, z, top, 'concrete_old')
    for j, (a, b, c, d) in enumerate(wins):
        k.window(a, b, c, d, -1.42, 'teal', 'glass_home', 2, (.38, .72) if j != 1 else (.3, .74), .07)
    if i == 0:
        with k.part('y16_24'):
            for x in (2.17, 2.63):
                for zz in (1.05, 1.5):
                    k.box(x, x + .2, -1.39, -1.38, z + zz, z + zz + .32, 'red_paper')
            for x in (2.73, 2.27):
                k.vtext('恭賀', 'kai', .12, (x, -1.365, z + 1.73), FRONT, 'gold', 1.25)
                k.text('福', 'kai', .17, (x, -1.365, z + 1.21), FRONT, 'gold')
    k.box(.2, W, -1.35, -.13, top - .02, top + .01, 'concrete_old')
    k.tube((2.25, -.7, top), (2.25, -.7, top - .16), .05, 'frame_dark', 10, True)
    k.box(W - .12, W, -1.35, -.13, z, top, 'concrete_old')


def shell(k):
    # 西側整面米色牆，連陽台側面一起包住
    k.box(0, .2, -DEPTH, .035, 3.2, PARAPET, 'beige_wall')
    k.box(0, .2, -DEPTH, -4.7, 0, 3.2, 'beige_wall')
    for d in PILASTERS:
        k.box(-.045, .19, -d - .4, -d + (.04 if d == 0 else 0), 3.2, PARAPET, 'beige_wall')
        k.box(-.02, .24, -d - .34, -d - .06, PARAPET, PARAPET + 1.8, 'concrete_light')
    rnd = random.Random(3)
    # 每層樓預留的鋼筋，成對戳出牆面
    for z in (3.6, 6.9, 10.2, 13.2):
        for d in PILASTERS[:3]:
            for j in (0, 1):
                y, zz = -d - .1 - j * .16, z + j * .22
                k.tube((0, y, zz), (-.55 - rnd.uniform(0, .25), y + rnd.uniform(-.2, .1), zz + rnd.uniform(-.05, .18)), .012, 'rebar', 5)
    # 牆面分割縫與電線
    for z in (6.55, 9.85):
        k.box(-.006, 0, -DEPTH, -.4, z, z + .025, 'trim_tan')
    k.wire((-.06, -4.6, 6.6), (-.06, -7.9, 6.35), .18, .012)
    k.wire((-.06, -7.9, 6.35), (-.06, -17.6, 6.1), .12, .012)
    # 背面
    holes = [(1.0, 2.1, z + .9, z + 2.1) for z in FLOORS[1:]] + [(2.8, 3.9, z + .9, z + 2.1) for z in FLOORS[1:]]
    k.wall(0, W, 3.2, PARAPET, -DEPTH, holes, 'concrete_old', .15, -1)
    for a, b, c, d in holes:
        k.box(a, b, -DEPTH + .1, -DEPTH + .14, c, d, 'glass_home')
        for x in (a, (a + b) / 2 - .03, b - .06):
            k.box(x, x + .06, -DEPTH + .05, -DEPTH + .1, c, d, 'teal')
    # 後段增建
    k.box(0, W, -ANNEX, -DEPTH, 0, 8.2, 'beige_wall', 'tn')
    k.box(0, W, -ANNEX, -DEPTH, 7.6, 7.65, 'concrete_dark')
    k.box(.2, W - .2, -ANNEX + .2, -DEPTH, 7.6, 7.66, 'concrete_dark')
    for y in (-15.0, -17.7):
        k.box(-.045, 0, y - .35, y, 0, 8.2, 'beige_wall')
    k.box(-.12, 0, -16.7, -12.6, 6.75, 6.95, 'beige_wall')
    k.window(1.2, 2.6, 4.4, 5.8, -ANNEX - .04, 'teal', 'glass_home')
    k.box(W - .02, W, -ANNEX, -1.35, 0, ROOF, 'concrete_old')


def roof(k):
    k.box(.2, W, -DEPTH, -.13, ROOF - .28, ROOF, 'concrete_dark')
    cz = 13.72
    k.holed_panel(0, W, ROOF - .32, 14.05, -.13, 0, [diamond(.95, cz), circle(2.25, cz), diamond(3.55, cz)], 'concrete_old')
    k.box(0, W, -.17, .03, 14.05, 14.1, 'concrete_light')
    for z in (14.14, 14.56):
        k.tube((.1, -.07, z), (W - .05, -.07, z), .018, 'frame_white', 6)
    for j in range(12):
        x = .28 + j * (W - .5) / 11
        k.path([(x + .17 * math.cos(t * math.pi / 6), -.07, 14.35 + .2 * math.sin(t * math.pi / 6)) for t in range(13)], .009, 'frame_white', 4)
    k.box(0, W, -DEPTH, -DEPTH + .15, ROOF, PARAPET, 'concrete_old')
    # 樓梯間：西面紅磚、北面抹灰，上面兩顆白鐵水塔
    x0, y0, y1, top = 1.7, -11.6, -7.9, 16.2
    k.box(x0, W, y0, y1, ROOF, top, 'brick', 'nt')
    k.box(x0 - .02, W, y1, y1 + .06, ROOF, top, 'concrete_light')
    k.box(x0 - .12, W, y0 - .1, y1 + .16, top, top + .14, 'concrete_light')
    k.box(2.6, 3.4, y1 + .06, y1 + .09, ROOF, ROOF + 2.0, 'teal_dark')
    for y in (-10.5, -9.1):
        for z in (top + .14, top + .3):
            k.box(2.5, 3.7, y - .06, y + .06, z - .1, z, 'steel')
        k.tube((3.1, y, top + .35), (3.1, y, top + 1.45), .55, 'steel', 20, True)
        k.tube((3.1, y, top + 1.45), (3.1, y, top + 1.62), .55, 'steel', 20, True, .12)
        for z in (.62, .95, 1.25):
            k.tube((3.1, y, top + z), (3.1, y, top + z + .035), .57, 'steel', 20)
    # 後方橫梁
    k.box(.02, 1.7, -DEPTH + .1, -DEPTH + .35, 15.55, 15.8, 'concrete_light')
    # 天線
    k.tube((.25, -.3, 14.4), (.25, -.3, 17.6), .02, 'steel', 6)
    k.tube((-.5, -.3, 17.2), (.9, -.3, 17.5), .012, 'steel', 5)
    for i in range(8):
        x = -.45 + i * .18
        z = 17.2 + (x + .5) * .3 / 1.4
        ln = .35 - i * .025
        k.tube((x, -.3 - ln, z), (x, -.3 + ln, z), .007, 'steel', 4)
    k.box(1.0, 1.5, -5.0, -4.4, ROOF, ROOF + .35, 'pvc')


def signs(k):
    x0, x1 = 4.56, 4.76
    # 「三」現在其實只剩空框，照 Paul 的意思固定掛著
    with k.part('home'):
        k.tube((4.66, .1, 3.2), (4.66, .1, 10.0), .035, 'rust', 6)
        k.tube((4.66, 1.2, 3.3), (4.66, 1.2, 10.0), .025, 'rust', 6)
        for z0, z1, txt, face, size in ((8.85, 9.86, '三', 'sign_blue', .85), (7.8, 8.78, '原', 'sign_blue', .82), (6.75, 7.72, '醫療', 'sign_navy', .46), (5.7, 6.65, '器材', 'sign_navy', .46)):
            light_box(k, x0, x1, .16, 1.14, z0, z1, face)
            both_sides(k, x0, x1, .65, (z0 + z1) / 2, txt, 'kai', size, 'sign_white')
    light_box(k, x0, x1, .1, 1.3, 4.95, 5.6, 'blank_board')
    light_box(k, x0, x1, .1, 1.3, 4.2, 4.85, 'sign_green')
    both_sides(k, x0, x1, .7, 4.52, '補腎 特效藥', 'hei', .2, 'sign_white')
    light_box(k, x0, x1, .1, 1.3, 3.4, 4.08, 'sign_cream')
    both_sides(k, x0, x1, .7, 3.74, '西藥', 'kai', .42, 'sign_orange')
    umbrella_disc(k, 'sign_pink')
    with k.part('y16_24'):
        west_signs(k)


def umbrella_disc(k, mat):
    for x, nx in ((.075, -1), (.385, 1)):
        k.disc((x, .71, 5.33), .54, mat, (nx, 0, 0), 32)


def west_signs(k):
    """西側：三把雨傘燈箱與綠白燈箱。圓底早年是紅的，後來褪成粉紅。"""
    a, b = .1, .36
    light_box(k, a, b, .12, 1.3, 4.72, 5.95, 'sign_navy', 'frame_white')
    for x, nx in ((a - .025, -1), (b + .025, 1)):
        for dy, dz in ((0, .2), (-.23, -.12), (.23, -.12)):
            umbrella(k, x + nx * .012, .71 + dy, 5.3 + dz, nx)
    light_box(k, a, b, .12, 1.75, 3.62, 4.62, 'sign_cream', 'frame_white')
    k.box(a - .012, b + .012, .15, 1.72, 4.14, 4.59, 'sign_green')
    both_sides(k, a - .012, b + .012, .93, 4.36, '生達健康廣場', 'hei', .235, 'sign_white')
    both_sides(k, a, b, .93, 3.87, '龜鹿二仙膠', 'kai', .30, 'sign_ink')
    k.tube((.23, 0, 4.67), (.23, .2, 4.67), .04, 'rust')


def umbrella(k, x, y, z, nx):
    k.disc((x, y, z), .17, 'sign_white', (nx, 0, 0), 14, True)
    k.box(x - .003, x + .003, y - .012, y + .012, z - .14, z, 'sign_white')


def clutter(k):
    # 西側牆角的白色管線與防撞條
    for y, r in ((-.12, .075), (-.3, .05)):
        k.tube((-.12, y, 0), (-.12, y, 3.3), r, 'pvc', 10)
    for i in range(6):
        k.tube((-.12, -.12, .3 + i * .16), (-.12, -.12, .46 + i * .16), .085, 'mark_yellow' if i % 2 else 'black', 10)
    ac_unit(k, 3.3, -1.3, 6.85)
    ac_unit(k, 3.3, -1.3, 7.75)
    k.wire((.1, .06, 3.32), (4.5, .06, 3.3), .1, .014)
    for x in (.55, 4.0):
        k.tube((x, .05, 3.3), (x, .28, 3.24), .045, 'frame_white', 8, True)


def clutter_now(k):
    # 門口那盆樹
    pot_plant(k, 4.95, .62, .1, .62, 'leaf', 5)
    for i, x in enumerate((3.2, 3.55, 3.9)):
        pot_plant(k, x, -.5, 3.5, .38, 'leaf_dark', 20 + i)
    for i, x in enumerate((1.75, 2.1, 2.7)):
        pot_plant(k, x, -.5, 6.8, .34, 'leaf', 30 + i)
    for i, x in enumerate((.7, 3.9)):
        pot_plant(k, x, -.4, 10.1, .32, 'leaf_dry', 40 + i)
    bicycle(k, 3.75, -1.5)
    with k.part('y16_24'):
        k.box(-.35, -.3, -8.6, -5.0, 0, 1.9, 'rust_sheet')


def bicycle(k, x, y):
    for dy in (0, 1.02):
        k.path([(x, y - dy + .33 * math.cos(t * math.pi / 8), .47 + .33 * math.sin(t * math.pi / 8)) for t in range(17)], .018, 'tyre', 5)
    pts = [(x, y, .47), (x, y - .15, .98), (x, y - .7, .92), (x, y - .55, .42), (x, y - .15, .92)]
    k.path(pts, .015, 'cloth_blue', 6)
    k.path([(x, y - .7, .92), (x, y - 1.02, .47), (x, y - .55, .42)], .012, 'cloth_blue', 6)
    k.tube((x - .24, y - .12, 1.08), (x + .24, y - .12, 1.08), .013, 'steel', 6)
    k.box(x - .07, x + .07, y - .82, y - .58, .96, 1.02, 'black')
