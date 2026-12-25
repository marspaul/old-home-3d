import math

import numpy as np

from geo import rect_dist
from street import RECT, clip, offset_line, resample

WIDTH = {'primary': 19, 'secondary': 13, 'tertiary': 9.5, 'residential': 6, 'unclassified': 6.5, 'living_street': 5, 'service': 4, 'pedestrian': 5, 'track': 3, 'cycleway': 2.5, 'footway': 2, 'path': 1.4, 'steps': 2.2, 'construction': 7}
LAYER = {'primary': .17, 'secondary': .16, 'tertiary': .15, 'unclassified': .13, 'residential': .12, 'living_street': .11, 'service': .09, 'pedestrian': .08}
SKYWALK = {468178748}


def outside(p):
    return not (RECT[0] < p[0] < RECT[1] and RECT[2] < p[1] < RECT[3])


def prepare(land):
    """每條路取中心線，沿路把高度抹平。"""
    out = []
    for e in land.ways:
        t = e['tags']
        kind = t.get('highway')
        if kind not in WIDTH or 'geometry' not in e or t.get('area') == 'yes' or t.get('tunnel') in ('yes', 'building_passage') or e['id'] in SKYWALK or t.get('covered') == 'yes':
            continue
        from geo import X0, X1, Y0, Y1, ll2l
        raw = [ll2l(q['lat'], q['lon']) for q in e['geometry']]
        pts = resample(raw, 3.0) + [raw[-1]]
        pts = [p for p in pts if X0 + 20 < p[0] < X1 - 20 and Y0 + 20 < p[1] < Y1 - 20]
        if len(pts) < 2:
            continue
        a = np.array(pts)
        z = land.z(a[:, 0], a[:, 1])
        if len(z) > 6 and kind != 'steps':
            pad = np.pad(z, 4, 'edge')
            z = np.convolve(pad, np.ones(9) / 9, 'valid')
        half = WIDTH[kind] / 2
        out.append((kind, half, [(x, y, h) for (x, y), h in zip(pts, z)], t))
    return out


def strip(k, pts, d0, d1, up, mat, keep=None, skirt=None):
    line = [p[:2] for p in pts]
    a, b = offset_line(line, d0), offset_line(line, d1)
    for i in range(len(pts) - 1):
        if not (outside(line[i]) or outside(line[i + 1])) or (keep and not keep(i)):
            continue
        if math.dist(line[i], line[i + 1]) < .05:
            continue
        z0, z1 = pts[i][2] + up, pts[i + 1][2] + up
        k.face([(*a[i], z0), (*a[i + 1], z1), (*b[i + 1], z1), (*b[i], z0)], mat, (0, 0, 1))
        if abs(d1 - d0) > 1.9 and (not skirt or skirt(i)):
            for e in (a, b):
                k.face([(*e[i], z0), (*e[i + 1], z1), (*e[i + 1], z1 - .5), (*e[i], z0 - .5)], mat)


def build(k, roads, near):
    """near(x, y, 自己) 回傳是否靠近其他車道，路口不畫標線。"""
    for n, (kind, half, pts, t) in enumerate(roads):
        big = kind in ('primary', 'secondary', 'tertiary')
        car = kind in LAYER and kind != 'pedestrian'
        mat = 'asphalt' if car or kind == 'construction' else 'wood' if t.get('surface') in ('wood', 'metal') else 'pavement'
        up = LAYER.get(kind, .06)
        if kind == 'steps':
            strip(k, pts, -half, half, .1, 'concrete_light')
            continue
        clear = [not near(p[0], p[1], n) for p in pts]
        ok = lambda i: clear[i] and clear[i + 1]
        strip(k, pts, -half, half, up, mat, None, ok)
        if car:
            # 路口把路緣順接到隔壁路面，不留垂直的縫
            line = [p[:2] for p in pts]
            for sg in (-1, 1):
                a, b = offset_line(line, sg * half), offset_line(line, sg * (half + 3))
                for i in range(len(pts) - 1):
                    if not ok(i) and outside(line[i]) and outside(line[i + 1]):
                        z0, z1 = pts[i][2] + up, pts[i + 1][2] + up
                        k.face([(*a[i], z0), (*a[i + 1], z1), (*b[i + 1], z1 - .4), (*b[i], z0 - .4)], mat, (0, 0, 1))
        if not car or kind == 'service':
            continue
        if big:
            for d in (-.16, .06):
                strip(k, pts, d, d + .1, up + .02, 'mark_yellow', ok)
            for sg in (-1, 1):
                strip(k, pts, sg * (half - .35), sg * (half - .25), up + .02, 'mark_red' if n % 2 else 'mark_white', ok)
                if half > 6:
                    strip(k, pts, sg * 3.5, sg * 3.6, up + .02, 'mark_white', lambda i: ok(i) and i % 3 == 0)
        else:
            for sg in (-1, 1):
                strip(k, pts, sg * (half - .3), sg * (half - .2), up + .02, 'mark_white' if n % 3 else 'mark_red', ok)


def crossing_test(roads):
    cell = {}
    for n, (kind, half, pts, _) in enumerate(roads):
        if kind in LAYER and kind not in ('service', 'pedestrian'):
            for x, y, _ in pts:
                cell.setdefault((int(x // 12), int(y // 12)), []).append((x, y, half, n))

    def near(x, y, me):
        i, j = int(x // 12), int(y // 12)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for px, py, half, n in cell.get((i + a, j + b), ()):
                    if n != me and (px - x) ** 2 + (py - y) ** 2 < (half + 2.5) ** 2 and roads[n][3].get('name') != roads[me][3].get('name', '?'):
                        return True
        return False
    return near
