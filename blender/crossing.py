"""路口：標線與四個街角。位置由 2009、2016、2024 街景量出，都是老家座標，馬路面 z=0。"""
import math
import random

from street import MAIN_HALF, RECT, SIDE_HALF, dist_line, main, resample, ribbon, side

HOME_ARC = [(.65, 1.7), (-.6, 1.6), (-2.5, 1.5), (-4.4, 1.35), (-5.6, 1.1), (-6.5, .7), (-7.4, -.1), (-8.1, -1.3), (-8.6, -2.6), (-8.9, -5.2), (-9.5, -9.2), (-10.2, -12.7)]
EAST_ARC = [(11.8, 14.4), (5.8, 14.2), (1.7, 14.05), (-1.1, 14.2), (-2.8, 14.65), (-3.8, 15.3), (-4.6, 16.2), (-5.7, 17.9), (-6.7, 20.3)]
WEST_ARC = [(-24.0, 18.9), (-21.2, 17.8), (-19.2, 18.3), (-17.6, 19.6), (-16.4, 21.6), (-15.5, 24.0)]
SOUTH_ARC = [(-18.6, -9.5), (-18.1, -5.5), (-17.9, -2.5), (-18.4, -.2), (-19.6, 1.8), (-21.6, 3.6), (-24.5, 5.4)]
CENTER = (-12.6, 8.8)


def build(k):
    with k.part('city'):
        corners(k)
        lines(k)
        lids(k)
    # 對面往東那段路邊線，2009 年還是黃線
    m = resample(main, .5)
    for era, mat in (('y09', 'mark_yellow'), ('y16_24', 'mark_red')):
        with k.part(era):
            curb(k, EAST_ARC[:2], 0, .1, .03, mat)
            ribbon(k, m, 6.25, 6.35, .03, mat, lambda p: p[0] < 11.8)
    with k.part('y09_16'):
        zebra(k, .8, -3.65, -.4)
        stop(k, 7.3, 7.65, 7.9, 13.7)
    with k.part('y24'):
        zebra(k, 1.2, -5.75, -2.6)
        stop(k, 1.25, 1.65, 8.1, 13.9)


def corners(k):
    for arc in (HOME_ARC, EAST_ARC, WEST_ARC, SOUTH_ARC):
        fan = [CENTER] + arc
        for a, b in zip(arc, arc[1:]):
            k.face([(*CENTER, .011), (*a, .011), (*b, .011)], 'asphalt', (0, 0, 1))
        # 路緣一圈水泥
        curb(k, arc, .13, .28, .013, 'slab')
        curb(k, arc[1:] if arc is EAST_ARC else arc, 0, .1, .03, 'mark_red')


def inland(line, d):
    """路緣線往人行道那側（遠離路口中心）平移 d 公尺。"""
    out = []
    for i, p in enumerate(line):
        a, b = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
        nx, ny = b[1] - a[1], a[0] - b[0]
        n = math.hypot(nx, ny)
        s = 1 if nx * (p[0] - CENTER[0]) + ny * (p[1] - CENTER[1]) > 0 else -1
        out.append((p[0] + s * nx / n * d, p[1] + s * ny / n * d))
    return out


def curb(k, line, d0, d1, z, mat):
    """沿著弧線的窄帶。"""
    a, b = inland(line, d0), inland(line, d1)
    for i in range(len(line) - 1):
        k.face([(*a[i], z), (*a[i + 1], z), (*b[i + 1], z), (*b[i], z)], mat, (0, 0, 1))


def lines(k):
    m, s = resample(main, .5), resample(side, .5)
    near = lambda p: -22.5 < p[0] < 1.0
    for d in (-.16, .06):
        ribbon(k, m, d, d + .1, .03, 'mark_yellow', lambda p: -22.5 < p[0] < 7.3)
        ribbon(k, s, d, d + .1, .03, 'mark_yellow', lambda p: -7.4 < p[1] < 24.5 or p[1] < -64)
    for sg in (-1, 1):
        ribbon(k, m, sg * 3.95, sg * 4.05, .03, 'mark_white', near)
        ribbon(k, s, sg * 3.75, sg * 3.85, .03, 'mark_white', lambda p: -5.5 < p[1] < 22 or p[1] < -64)
    # 老家門前是紅線，隔壁開始換成黃線；對面與慈生街兩側也是紅線
    ribbon(k, m, -6.15, -6.05, .03, 'mark_yellow', lambda p: p[0] < 5.7)
    ribbon(k, m, -6.15, -6.05, .03, 'mark_red', lambda p: not .65 < p[0] < 5.7 and p[0] > -24.5)
    ribbon(k, m, 6.25, 6.35, .03, 'mark_red', lambda p: -24 < p[0])
    ribbon(k, s, -4.3, -4.2, .03, 'mark_red', lambda p: p[1] < 24)
    ribbon(k, s, 4.2, 4.3, .03, 'mark_red', lambda p: p[1] < 20.3)
    far_side(k)


def far_side(k):
    """慈生街南端接中山路的斑馬線和停止線。"""
    for i in range(9):
        x = -24.6 + i * 1.1
        k.face([(x, -56.8, .032), (x + .42, -56.8, .032), (x + .55, -53.9, .032), (x + .13, -53.9, .032)], 'mark_white', (0, 0, 1))


def zebra(k, period, ex0, ex1):
    """四向斑馬線。東側那條兩個年代的位置不同，其他三條共用。"""
    bar = lambda p: k.face([(x, y, .032) for x, y in p], 'mark_white', (0, 0, 1))
    y = 2.5
    while y < 13.6:
        bar([(ex0, y), (ex1, y), (ex1, y + .4), (ex0, y + .4)])
        y += period
    n = int(8.6 / period)
    for i in range(n + 1):
        t = i / n
        # 北側跨慈生街、南側跨慈生街
        x = -16.6 + 8.4 * t
        bar([(x, 17.3 - .8 * t), (x + .42, 17.26 - .8 * t), (x + .62, 20.6 - .3 * t), (x + .2, 20.6 - .3 * t)])
        x = -17.0 + 7.1 * t
        bar([(x, -2.7 - .9 * t), (x + .42, -2.75 - .9 * t), (x + .68, .2 - 1.0 * t), (x + .26, .25 - 1.0 * t)])
    m = int(12 / period)
    for i in range(m + 1):
        t = i / m
        y, x = 4.2 + 11.4 * t, -17.2 + 1.05 * t
        bar([(x, y), (x + .08, y + .4), (x - 2.6, y + 1.32), (x - 2.68, y + .92)])


def stop(k, x0, x1, y0, y1):
    f = lambda p: k.face([(x, y, .032) for x, y in p], 'mark_white', (0, 0, 1))
    f([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    # 其他三個方向各自的停止線
    f([(-13.3, -7.0), (-9.5, -7.3), (-9.5, -7.6), (-13.35, -7.3)])
    f([(-15.6, 23.2), (-11.0, 22.9), (-11.0, 23.2), (-15.6, 23.5)])
    f([(-22.0, 11.4), (-23.6, 6.4), (-23.95, 6.5), (-22.35, 11.5)])


def lids(k):
    """人孔蓋與轉角的水溝蓋。"""
    for x, y, r in ((-6.4, 5.1, .36), (4.6, 5.6, .36), (-11.2, 11.6, .36), (13.8, 9.9, .33), (-13.9, -11.5, .33)):
        k.disc((x, y, .031), r, 'frame_dark', (0, 0, 1), 24)
        k.disc((x, y, .033), r * .84, 'concrete_dark', (0, 0, 1), 24)
    for x, y, a in ((-6.95, -.35, -50), (-3.2, 1.05, 0), (-1.45, 1.1, 0), (-8.35, -4.0, -84)):
        with k.at(x, y, .02, a):
            k.box(-.55, .55, -.24, .24, 0, .02, 'concrete_dark')
            for i in range(12):
                k.box(-.5 + i * .086, -.455 + i * .086, -.2, .2, .02, .026, 'black')
