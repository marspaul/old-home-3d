"""老家頂樓與後段露台。尺寸由 2009、2016、2024 三張街景反推拍攝位置後量出，單位公尺，誤差約一兩成公尺。
進深照舊值寫，由 home.build 整組沿 Y 縮成 SQUEEZE 倍。"""
import math
import random

W, ROOF, PARAPET = 4.82, 13.4, 14.4
REAR, BACK = -12.1, -18.0
ROOM_X, TERRACE = .65, 9.7
BOX = (.57, 1.57, -16.92, -15.58, 12.03)
STAIR_X, STAIR_W = 1.14, .62


def bush(*a):
    from y2009 import bush as b
    b(*a)


def build(k):
    roof(k)
    rear_wall(k)
    annex(k)
    recess(k)
    terrace(k)
    stair(k)
    poles(k)
    with k.part('y09_16'):
        awning(k, 'rust')
        for i in range(9):
            rnd = random.Random(i)
            bush(k, (.3 + rnd.uniform(-.35, .25), -17.35 + rnd.uniform(-.4, .4), 8.15 + rnd.uniform(-.3, .6)), rnd.uniform(.16, .3), 5000 + i, 'leaf')
    with k.part('y16_24'):
        grass(k, 1.05, -16.45, BOX[4], 90)
    with k.part('y24'):
        now(k)


def roof(k):
    k.box(.2, W, REAR, -.13, ROOF - .28, ROOF, 'concrete_dark')
    # 後女兒牆留一個口，通往屋外鐵梯
    for a, b in ((0, 1.0), (1.9, W)):
        k.box(a, b, REAR, REAR + .15, ROOF, PARAPET, 'concrete_old')
    # 柱頂留下的舊鐵管架
    k.tube((.1, -8.4, 16.24), (.1, -12.55, 16.36), .04, 'rust', 8, True)
    k.tube((.1, -6.9, 15.2), (.1, -8.25, 16.18), .035, 'rust', 8, True)
    k.tube((.1, -9.75, 16.3), (.1, -9.6, 14.95), .03, 'rust', 8, True)
    k.wire((.1, -1.2, 16.15), (.1, -4.6, 14.45), .08, .007)
    k.wire((.1, -4.85, 16.15), (.1, -7.7, 14.6), .08, .007)
    k.tube((4.25, -.35, ROOF), (4.25, -.35, 16.1), .05, 'pvc', 8, True)


def rear_wall(k):
    holes = [(.24, .62, TERRACE + .3, 12.38), (1.4, 2.3, 10.95, 12.2), (3.1, 3.9, TERRACE + .1, 11.9)]
    k.wall(0, W, 3.2, ROOF, REAR, holes, 'plaster_white', .14, -1)
    for a, b, c, d in holes:
        k.box(a, b, REAR + .09, REAR + .13, c, d, 'glass_home')
        for x in (a, (a + b) / 2 - .025, b - .05):
            k.box(x, x + .05, REAR + .03, REAR + .09, c, d, 'teal_dark')
        for z in (c, d - .05):
            k.box(a, b, REAR + .03, REAR + .09, z, z + .05, 'teal_dark')


def annex(k):
    k.box(0, W, BACK, REAR, -.25, 6.8, 'beige_wall', 'tn')
    k.box(.15, W, BACK + .15, REAR, 6.72, 6.8, 'concrete_dark')
    k.box(0, .15, BACK, REAR, 6.8, 7.71, 'beige_wall', 'b')
    k.box(.15, W, BACK, BACK + .15, 6.8, 7.71, 'beige_wall', 'b')
    # 外牆上抹灰蓋住的舊梁柱
    k.box(-.08, 0, BACK, REAR, 6.57, 7.71, 'beige_wall', 'e')
    k.box(-.08, 0, -14.34, -14.13, -.25, 6.57, 'beige_wall', 'e')
    k.box(-.08, 0, -15.54, -15.24, 6.14, 6.57, 'beige_wall', 'e')
    k.box(-.08, 0, BACK, -17.62, 6.28, 6.57, 'beige_wall', 'e')
    k.face([(-.08, -14.34, 6.27), (-.08, -14.34, 6.57), (-.08, -14.64, 6.57)], 'beige_wall', (-1, 0, 0))
    k.face([(-.08, -14.34, 6.27), (0, -14.34, 6.27), (0, -14.64, 6.57), (-.08, -14.64, 6.57)], 'beige_wall', (0, -1, -1))
    k.window(1.2, 2.6, 4.4, 5.8, BACK - .04, 'teal', 'glass_home')


def recess(k):
    """三樓退縮的那一段：門、鐵窗、冷氣、小窗。牆面朝西，所以轉 90 度來畫。"""
    from home import ac_unit
    y0 = -17.75
    u = lambda y: y - y0
    grille, small, door = (u(-15.24), u(-12.95), 7.35, 9.2), (u(-16.2), u(-15.55), 7.9, 8.34), (u(-12.86), u(-12.16), 6.8, 8.7)
    top = TERRACE - .2
    with k.at(ROOM_X, y0, 0, 90):
        k.wall(0, u(REAR), 6.8, top, 0, [grille, small, door], 'plaster_white', .12)
        a, b, c, d = grille
        k.window(a, b, c, d, -.06, 'teal', 'glass_home', 4, (.72,), .05)
        for i in range(1, 16):
            k.tube((a + (b - a) * i / 16, .02, c), (a + (b - a) * i / 16, .02, d), .008, 'teal_dark', 4)
        for i in range(1, 6):
            k.tube((a, .02, c + (d - c) * i / 6), (b, .02, c + (d - c) * i / 6), .008, 'teal_dark', 4)
        k.window(*small, -.06, 'teal', 'glass_home', 2, (.5,), .04)
        a, b, c, d = door
        k.box(a, b, -.1, -.07, c, d, 'metal_dark')
        for i in range(14):
            k.box(a + .3, b, -.07, -.05, c + .1 + i * .12, c + .17 + i * .12, 'pvc')
        ac_unit(k, u(-16.2), .04, 8.8)
        for x in (u(-16.05), u(-15.55)):
            k.box(x, x + .04, 0, .34, 8.74, 8.8, 'frame_dark')
        k.box(u(-17.1), u(-16.7), 0, .16, 8.0, 8.72, 'pvc')
        k.tube((u(-12.95), .22, 8.95), (u(-12.15), .22, 8.95), .2, 'steel', 14, True)
    k.box(ROOM_X, W, -17.75, -17.63, 6.8, top, 'plaster_white', 'w')
    k.box(ROOM_X + .3, W, -17.6, REAR, top - .1, top, 'concrete_old')


def terrace(k):
    k.box(0, W, -17.75, REAR, TERRACE - .2, TERRACE, 'concrete_old')
    k.box(0, .16, -17.7, REAR, TERRACE, TERRACE + .1, 'concrete_old', 'b')
    # 花台欄杆：細直桿配半圓
    top, low = 10.57, 10.0
    k.tube((.05, REAR - .02, top), (.05, -17.72, top), .02, 'frame_dark', 6)
    k.tube((.05, REAR - .02, low), (.05, -17.72, low), .01, 'frame_dark', 5)
    k.tube((.05, -17.72, top), (W - .1, -17.72, top), .02, 'frame_dark', 6)
    # 長圓形的鐵花，一圈一圈排開
    n = 17
    step = (17.72 + REAR) / n
    for i in range(n + 1):
        y = REAR - .02 - i * step
        if i % 4 == 0:
            k.tube((.05, y, TERRACE + .08), (.05, y, top), .014, 'frame_dark', 6)
        if i < n:
            c, r = y - step / 2, .075
            loop = [(.05, c + r * math.cos(math.pi * t / 6), top - .17 + r * math.sin(math.pi * t / 6)) for t in range(7)]
            loop += [(.05, c - r * math.cos(math.pi * t / 6), TERRACE + .27 - r * math.sin(math.pi * t / 6)) for t in range(7)]
            k.path(loop + loop[:1], .007, 'frame_dark', 4)
            k.tube((.05, c, top - .1), (.05, c, top), .007, 'frame_dark', 4)
    for i in range(21):
        x = .2 + i * (W - .3) / 20
        k.tube((x, -17.72, TERRACE), (x, -17.72, top), .008, 'frame_dark', 5)
    # 後角的矮墩和伸出來的梁頭
    k.box(.02, .4, -17.78, -17.36, TERRACE, 10.42, 'beige_wall')
    k.box(.02, .4, -18.0, -17.68, 9.36, 9.9, 'beige_wall')
    # 舊水箱：白色水泥箱，頂上長草，旁邊一支水管
    x0, x1, y0, y1, z = BOX
    k.box(x0, x1, y0, y1, TERRACE, z - .09, 'plaster_white', 'b')
    k.box(x0 - .01, x1 + .01, y0 - .01, y1 + .01, z - .09, z, 'concrete_old')
    k.tube((x0 - .04, -16.35, TERRACE), (x0 - .04, -16.35, z + .32), .025, 'pvc', 8, True)
    k.path([(x0 - .03, -16.4, 11.05), (x0 - .03, -16.88, 11.1), (x0 - .03, -16.94, 11.0), (x0 - .03, -16.94, TERRACE)], .02, 'pvc', 6)


def stair(k):
    """頂樓後緣的走道板，外掛一座鐵梯下到露台。"""
    edge = REAR - .55
    k.box(0, W, edge, REAR, ROOF - .28, ROOF, 'plaster_white', 'n')
    k.box(0, W, edge - .01, edge + .03, ROOF - .06, ROOF + .02, 'concrete_old')
    y0, z0, slope = edge, 12.95, 1.743
    y1 = y0 - (z0 - TERRACE) / slope
    right = STAIR_X + STAIR_W
    for x in (STAIR_X, right):
        for dz in (0, .16):
            k.tube((x, y0, z0 + dz), (x, y1, TERRACE + dz), .022, 'teal', 6)
        # 每側兩道白扶手
        for up in (.92, .72):
            k.tube((x, y0 - .02, z0 + up), (x, y1 - .1, TERRACE + up - .16), .018, 'frame_white', 6)
        for i in range(5):
            t = i / 4
            y, z = y0 + (y1 - y0) * t, z0 + (TERRACE - z0) * t
            k.tube((x, y - .02, z + .1), (x, y - .02, z + .9), .009, 'frame_white', 5)
    n = 11
    for i in range(1, n + 1):
        t = i / (n + 1)
        y, z = y0 + (y1 - y0) * t, z0 + (TERRACE - z0) * t
        k.box(STAIR_X, right, y - .1, y + .1, z + .06, z + .09, 'teal_dark')
    # 走道板的白欄杆，梯口留空
    rail = 14.32
    k.tube((.04, REAR, rail), (.04, edge + .02, rail), .018, 'frame_white', 6)
    for y in (REAR - .02, REAR - .27, edge + .02):
        k.tube((.04, y, ROOF), (.04, y, rail), .014, 'frame_white', 5)
    for a, b in ((.04, STAIR_X), (right, W - .05)):
        for z in (rail, ROOF + .45):
            k.tube((a, edge + .02, z), (b, edge + .02, z), .016, 'frame_white', 6)
        m = max(2, round((b - a) / .18))
        for i in range(m + 1):
            k.tube((a + (b - a) * i / m, edge + .02, ROOF), (a + (b - a) * i / m, edge + .02, rail), .009, 'frame_white', 5)
    k.box(.1, .5, edge + .06, REAR - .06, ROOF, ROOF + .42, 'plaster_tan')


def poles(k):
    # 白色水管：立在後角矮墩上，下段沿外牆往下
    k.tube((.32, -17.46, 10.4), (.32, -17.48, 11.72), .07, 'pvc', 12, True)
    k.path([(-.03, -17.5, 9.9), (-.05, -17.52, 9.35), (-.13, -17.55, 7.75), (-.13, -17.55, 6.9)], .03, 'pvc', 8)
    # 後面是兩根互相靠著的鐵條支架
    for p, q, r in (((.42, -17.7, 10.1), (.42, -17.55, 13.04), .035), ((.38, -17.02, TERRACE), (.38, -17.68, 12.35), .035)):
        k.tube(p, q, r, 'frame_dark', 4, True)
    # 欄杆轉角的小鐵框
    k.path([(.3, -17.0, 10.0), (.3, -17.0, 10.42), (.3, -17.22, 10.42), (.3, -17.22, 10.0)], .018, 'frame_dark', 6)


def awning(k, mat):
    """露台板下緣的浪板，2009、2016 生鏽，後來換成綠色。"""
    for dz, n in ((0, 1), (-.02, -1)):
        k.face([(.12, REAR, 9.55 + dz), (.12, -17.72, 9.55 + dz), (-.28, -17.72, 9.42 + dz), (-.28, REAR, 9.42 + dz)], mat, (-.3 * n, 0, n))
    k.face([(-.28, REAR, 9.4), (-.28, -17.72, 9.4), (-.28, -17.72, 9.44), (-.28, REAR, 9.44)], mat, (-1, 0, 0))
    for y in (-12.5, -14.6, -17.3):
        k.path([(ROOM_X, y, 9.05), (-.25, y, 9.38), (ROOM_X, y, 9.42)], .016, 'rust', 5)


def grass(k, x, y, z, n):
    rnd = random.Random(int(-y * 10))
    u = rnd.uniform
    for i in range(n):
        a, b = x + u(-.42, .42), y + u(-.42, .3)
        c, d, h = u(-.22, .22), u(-.25, .25), u(.25, .75)
        for n1 in (1, -1):
            k.face([(a, b - .012, z), (a, b + .012, z), (a + c, b + d, z + h)], rnd.choice(['leaf_dry', 'leaf_dry', 'leaf']), (n1, 0, 0))


def terrace_plants(k, seed, n, y0, y1, r, mats, high=.6):
    """沿著花台欄杆排的盆栽。"""
    rnd = random.Random(seed)
    u = rnd.uniform
    for i in range(n):
        y = y0 + (y1 - y0) * (i + .5) / n
        k.tube((.36, y, TERRACE), (.36, y, TERRACE + .28), .1, rnd.choice(['terracotta', 'terracotta', 'pvc']), 12, True, .15)
        for j in range(3):
            bush(k, (.36 + u(-.18, .2), y + u(-.15, .15), TERRACE + .32 + u(.05, high)), r * u(.7, 1.2), seed * 10 + i * 4 + j, rnd.choice(mats))


def now(k):
    awning(k, 'awning_green')
    # 鐵窗下半用淺綠色板子封起來
    for y0, y1, cols in ((-14.18, -12.98, 2), (-15.22, -14.36, 2)):
        for i in range(cols):
            for j in range(4):
                a, s = y0 + (y1 - y0) * i / cols, (y1 - y0) / cols
                k.box(ROOM_X - .035, ROOM_X - .02 + .004 * ((i + j) % 2), a + .01, a + s - .01, 7.4 + j * .33, 7.72 + j * .33, 'metal_green')
    terrace_plants(k, 71, 3, -12.2, -13.1, .17, ['leaf', 'leaf_dry'], .3)
    terrace_plants(k, 72, 4, -13.6, -15.0, .2, ['leaf', 'leaf', 'leaf_dry'], .55)
    terrace_plants(k, 73, 2, -15.2, -15.6, .13, ['leaf'], .5)
    for y, m in ((-15.55, 'cloth_blue'), (-16.0, 'cloth_blue'), (-16.45, 'pvc')):
        k.tube((.33, y, TERRACE), (.33, y, TERRACE + .42), .13, 'pvc', 14, True, .16)
        k.tube((.33, y, TERRACE + .4), (.33, y, TERRACE + .45), .17, m, 14, True)


def plants_2009(k):
    terrace_plants(k, 74, 9, -12.2, -15.4, .27, ['leaf', 'leaf', 'leaf_dark'], .65)


def plants_2016(k):
    terrace_plants(k, 75, 10, -12.2, -15.6, .32, ['leaf', 'leaf_dark', 'leaf_dark'], .85)
    terrace_plants(k, 76, 3, -15.7, -17.0, .13, ['leaf'], .3)
    rnd = random.Random(77)
    for i in range(9):
        bush(k, (.4 + rnd.uniform(-.1, .9), REAR - .5 + rnd.uniform(-.1, .1), 13.75 + rnd.uniform(-.3, .55)), rnd.uniform(.16, .28), 5100 + i, 'leaf')
    # 三樓鐵窗裡的花布
    for i in range(60):
        k.disc((ROOM_X - .02, rnd.uniform(-15.15, -14.1), rnd.uniform(7.75, 8.6)), rnd.uniform(.03, .07), 'cloth_white', (-1, 0, 0), 7)
