"""補路燈：電線桿上掛的巷弄燈、公園和步道的矮燈。實際位置沒有資料，依「多遠沒有燈」推估。"""
import math

HOME = [(25.7, 11.75, 7.8), (46.0, 11.65, 8.2), (-40.66, 12.78, 8.2), (-16.13, -28.96, 8.2), (-12.45, -6.75, 8.4), (-6.4, 25.2, 8.4)]  # 老家手做的路燈燈頭
ROADS = {'primary', 'secondary', 'tertiary', 'residential', 'unclassified', 'living_street', 'pedestrian', 'service', 'footway'}


def pole_lamp(k):
    k.tube((.1, 0, 6.0), (1.25, 0, 6.35), .025, 'steel', 6)
    k.tube((.1, 0, 5.7), (.8, 0, 6.2), .014, 'steel', 5)
    k.box(1.05, 1.62, -.11, .11, 6.31, 6.39, 'steel')
    k.face([(1.1, -.09, 6.305), (1.58, -.09, 6.305), (1.58, .09, 6.305), (1.1, .09, 6.305)], 'lamp_glow', (0, 0, -1))


def park_lamp(k):
    k.tube((0, 0, 0), (0, 0, .35), .09, 'metal_dark', 10, True, .07)
    k.tube((0, 0, .35), (0, 0, 3.5), .045, 'metal_dark', 10)
    k.tube((0, 0, 3.5), (0, 0, 3.58), .13, 'metal_dark', 12, True)
    k.tube((0, 0, 3.58), (0, 0, 3.92), .10, 'lamp_glow', 12, False, .14)
    k.tube((0, 0, 3.92), (0, 0, 4.06), .22, 'metal_dark', 12, True, .05)


class Near:
    def __init__(self, pts, cell=32):
        self.c, self.g = cell, {}
        for p in pts:
            self.add(p)

    def add(self, p):
        self.g.setdefault((int(p[0] // self.c), int(p[1] // self.c)), []).append(p[:2])

    def dist(self, x, y):
        i, j = int(x // self.c), int(y // self.c)
        return min((math.dist((x, y), q) for a in (-1, 0, 1) for b in (-1, 0, 1) for q in self.g.get((i + a, j + b), ())), default=99)


def heads(puts):
    return [(p[1] + 3 * math.cos(math.radians(p[4])), p[2] + 3 * math.sin(math.radians(p[4]))) for p in puts if p[0] == 'lamp']


def on_poles(puts):
    lit = Near(heads(puts) + HOME); out = []
    for p in puts:
        if p[0] == 'pole' and lit.dist(p[1], p[2]) > 25:
            lit.add(p[1:3]); out.append(('lamp_pole', *p[1:]))
    return out


def beside_paths(puts, lines, solid, x0, y0, near, keep_off):
    lit = Near(heads(puts) + HOME + [p[1:3] for p in puts if p[0] == 'lamp_pole']); out = []
    free = lambda x, y: not solid[int((y - y0) * 2) - 1:int((y - y0) * 2) + 2, int((x - x0) * 2) - 1:int((x - x0) * 2) + 2].any()
    for n, (kind, half, pts, _) in enumerate(lines):
        if kind not in ROADS:
            continue
        for a, b in zip(pts[1:], pts[2:]):
            ln = math.dist(a[:2], b[:2])
            if ln < .5 or lit.dist(*a[:2]) < 27:
                continue
            dx, dy = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln
            for sg in (1, -1):
                x, y = a[0] + dy * sg * (half + .7), a[1] - dx * sg * (half + .7)
                if 9 < x - x0 < solid.shape[1] / 2 - 9 and 9 < y - y0 < solid.shape[0] / 2 - 9 and free(x, y) and not near(x, y, n) and all(math.dist((x, y), q) > 5 for q in keep_off):
                    lit.add((x, y)); out.append(('lamp_park', x, y, a[2], 0, 1)); break
    return out
