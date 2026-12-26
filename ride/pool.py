"""九龍池和後方的題字迴廊，照使用者給的正面照片做。看不到的背面（第九條龍、池子背側）是推測。"""
import math
import random

import bpy
import numpy as np

import landmarks
from landmarks import PC, PLAZA, ROAD, rail, stairs
from sculpt import Clay

PIT, BASE, DEEP = 8.0, 4.7, .62     # 乾池半徑、中央台座半徑、池底比廣場低多少
CU, CV = PC[0] + .8, PC[1]
V = lambda *a: np.array(a, float)
unit = lambda a: a / np.linalg.norm(a)


class Field:
    """只在附近一小塊更新的距離場，雕幾千筆也不會慢。"""
    def __init__(self, lo, hi, voxel):
        self.lo, self.v = V(*lo), voxel
        self.n = np.ceil((V(*hi) - lo) / voxel).astype(int) + 1
        self.d = np.full(self.n, .5, np.float32)

    def limb(self, a, b, ra, rb, k=.03, flat=None):
        r = max(ra, rb) + k + 3 * self.v
        i0 = np.maximum(((np.minimum(a, b) - r - self.lo) / self.v).astype(int), 0); i1 = np.minimum(((np.maximum(a, b) + r - self.lo) / self.v).astype(int) + 2, self.n)
        if (i1 <= i0).any():
            return
        x, y, z = np.ogrid[i0[0]:i1[0], i0[1]:i1[1], i0[2]:i1[2]]
        x, y, z = x * self.v + self.lo[0] - a[0], y * self.v + self.lo[1] - a[1], z * self.v + self.lo[2] - a[2]
        d = b - a; t = np.clip((x * d[0] + y * d[1] + z * d[2]) / max(d @ d, 1e-9), 0, 1)
        q = np.sqrt((x - d[0] * t) ** 2 + (y - d[1] * t) ** 2 + (z - d[2] * t) ** 2) - (ra + (rb - ra) * t)
        s = (slice(i0[0], i1[0]), slice(i0[1], i1[1]), slice(i0[2], i1[2])); o = self.d[s]
        h = np.clip(.5 + .5 * (o - q) / k, 0, 1); self.d[s] = o + (q - o) * h - k * h * (1 - h)

    def ball(self, c, r, k=.03):
        self.limb(V(*c), V(*c) + 1e-4, r, r, k)

    def path(self, pts, radii, k=.03):
        for a, b, ra, rb in zip(pts, pts[1:], radii, radii[1:]):
            self.limb(a, b, ra, rb, k)

    def mesh(self, name, mat, wide=1.3):
        c = Clay.__new__(Clay); c.lo, c.voxel = self.lo, self.v
        v, tri, quad = c.mesh(self.d, .15)
        me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], tri.tolist() + quad.tolist())
        me.update(); me.calc_loop_triangles(); w = v[[i for t in me.loop_triangles for i in t.vertices]].reshape(-1, 3, 3)
        assert (np.cross(w[:, 0], w[:, 1]) * w[:, 2]).sum() > 0, '面朝內'
        n, loop = len(me.loops), np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', loop); nr = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get('normal', nr)
        ax = np.repeat(np.abs(nr.reshape(-1, 3)).argmax(1), [q.loop_total for q in me.polygons]); w = v[loop] / wide
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.stack([np.where(ax == 0, w[:, 1], w[:, 0]), np.where(ax == 2, w[:, 1], w[:, 2])], 1).astype(np.float32).ravel())
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(mat); me.update()
        return me


def curve(pts, n=14):
    p = np.array(pts, float); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for i in range(1, len(p) - 2):
        for t in np.arange(n) / n:
            a, b, c, d = p[i - 1:i + 3]
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [p[-2]])


# 每條龍：身體經過的點（往外、往右、往上）、頭朝的方向、頭的大小、身體粗細。前面八條照照片，最後一條在背面
DRAGONS = [
    ([(.4, 2.3, .9), (.8, 1.7, 1.55), (.95, .8, 1.75), (.75, -.1, 1.65), (.6, -.75, 1.95), (.15, -.45, 2.45), (0, -.05, 3.0), (0, 0, 3.6), (0, 0, 4.0)], (.22, 0, 1), 1.15, .33),
    ([(2.4, -2.1, .7), (2.35, -1.75, 1.35), (2.3, -1.2, 1.45), (2.35, -.75, .95), (2.45, -.2, .9), (2.2, .3, 1.3), (1.75, .3, 1.95), (1.55, .42, 2.45)], (.55, .12, .85), 1.05, .30),
    ([(1.3, -4.0, .9), (1.8, -3.6, .75), (2.15, -3.0, .85), (2.1, -2.6, 1.3), (1.95, -2.75, 1.85), (1.95, -2.75, 2.1)], (.45, .45, .8), .95, .26),
    ([(-.8, -4.0, .8), (-.5, -3.6, 1.25), (-.35, -3.3, 1.75), (-.3, -3.35, 2.25)], (.15, .55, .75), .9, .24),
    ([(-1.0, -1.1, 2.75), (-1.0, -1.5, 2.55), (-1.0, -2.0, 2.2), (-1.2, -2.35, 1.7), (-1.6, -2.35, 1.9), (-1.8, -2.15, 2.3), (-1.8, -2.1, 2.5)], (.1, .45, .85), .85, .22),
    ([(-.8, 3.0, .9), (-.8, 2.85, 1.55), (-1.0, 2.35, 1.95), (-1.25, 1.85, 1.8), (-1.5, 1.7, 2.0), (-1.55, 1.8, 2.5)], (.1, -.45, .85), .85, .25),
    ([(2.7, 1.3, 1.25), (2.8, 1.55, .85), (2.75, 2.0, 1.2), (2.5, 2.4, .95), (2.1, 2.75, 1.2), (1.8, 2.8, 1.8), (1.75, 2.8, 2.05)], (.4, -.35, .85), 1.0, .26),
    ([(-.1, 4.0, .75), (.3, 3.8, 1.1), (.45, 3.45, 1.6), (.35, 3.4, 2.2)], (.15, -.5, .8), .9, .24),
    ([(-3.6, -1.2, .8), (-3.2, -.8, 1.5), (-3.0, -.1, 1.5), (-2.8, .5, 1.3), (-2.6, .6, 1.9), (-2.6, .5, 2.3)], (-.45, 0, .85), .95, .26)]


def dragon(f, pts, face, size, thick, rnd, tongues):
    size, thick = size * 1.32, thick * 1.05
    p = curve(pts); n = len(p); t = np.linspace(0, 1, n)
    r = thick * np.interp(t, [0, .12, .4, .75, 1], [.28, .6, 1, .92, .72])
    f.path(p, r, .04)
    way = np.gradient(p, axis=0); way /= np.linalg.norm(way, axis=1, keepdims=True)
    mid = V(0, 0, 0)
    for i in range(2, n - 6, 2):     # 背鰭
        up = V(p[i][0], p[i][1], 0) * .35 + V(0, 0, 1); up = up - way[i] * (up @ way[i]); up = unit(up)
        f.limb(p[i] + up * r[i] * .8, p[i] + up * (r[i] + .15 * size) - way[i] * .10, .05, .012, .03)
    # 前腳：手肘往外、四趾張開
    for at, sg in ((.46, 1), (.62, -1)):
        i = int(at * (n - 1)); side = unit(np.cross(way[i], V(0, 0, 1)) + 1e-6) * sg; out = unit(V(p[i][0], p[i][1], .01))
        elbow = p[i] + side * .42 * size + out * .22 + V(0, 0, .10); paw = elbow + side * .10 + out * .30 + V(0, 0, -.28 if sg > 0 else .30)
        f.limb(p[i] + side * r[i] * .6, elbow, .12 * size, .085 * size, .06); f.limb(elbow, paw, .085 * size, .06 * size, .03)
        reach = unit(paw - elbow); fan = unit(np.cross(reach, V(0, 0, 1)) + 1e-6)
        for q in (-.9, -.3, .3, .9):
            a = paw + (reach + fan * q) * .13; f.limb(paw, a, .035, .03, .02); f.limb(a, a + (reach + fan * q * .4) * .10 + V(0, 0, -.05), .028, .008, .01)
    # 頭：仰起、張口，角往後、鬃毛垂下
    F = V(*face); F[2] *= .62; F = unit(F); c = p[-1] + V(0, 0, .10) + F * .10; h = unit(V(F[0], F[1], 0))
    T = unit(V(0, 0, 1) - F * F[2]); S = np.cross(F, T); s = size
    g = lambda a, b, e: c + (F * a + S * b + T * e) * s
    f.limb(p[-1], g(-.05, 0, 0), r[-1], .20 * s, .06); f.limb(g(-.14, 0, .04), g(.08, 0, .06), .19 * s, .20 * s, .05)
    for sg in (-1, 1):      # 上顎：兩條往前收窄，鼻頭翹起、鼻孔外翻
        f.path([g(.10, sg * .07, .09), g(.34, sg * .065, .10), g(.54, sg * .055, .12)], [.13 * s, .095 * s, .075 * s], .025)
        f.ball(g(.63, sg * .06, .17), .062 * s, .02); f.path([g(.60, sg * .10, .13), g(.68, sg * .13, .19), g(.62, sg * .15, .25)], [.035 * s, .03 * s, .012], .012)
        f.path([g(.08, sg * .10, -.10), g(.26, sg * .075, -.21), g(.44, sg * .045, -.26)], [.085 * s, .06 * s, .045 * s], .025)     # 下顎
        f.path([g(.10, sg * .15, -.02), g(.30, sg * .135, .02), g(.52, sg * .12, .045), g(.64, sg * .08, .07)], [.03 * s, .028 * s, .026 * s, .02 * s], .012)     # 上唇邊
        f.path([g(.08, sg * .15, -.08), g(.26, sg * .125, -.16), g(.44, sg * .085, -.20)], [.03 * s, .026 * s, .02 * s], .012)
        for a, e, d in ((.60, .05, .13), (.48, .03, .07), (.40, .02, .07), (.32, .01, .07)):      # 牙
            f.limb(g(a, sg * .10, e), g(a - .02, sg * .10, e - d), .02 * s, .005, .006)
        f.limb(g(.42, sg * .07, -.20), g(.44, sg * .075, -.09), .02 * s, .005, .006)
        f.ball(g(.17, sg * .125, .19), .07 * s, .02); f.path(curve([g(.34, sg * .07, .20), g(.24, sg * .13, .275), g(.12, sg * .19, .29), g(.0, sg * .27, .36)], 5), np.linspace(.045, .010, 16) * s, .015)     # 眉
        f.ball(g(.0, sg * .17, -.02), .09 * s, .04)
        horn = curve([g(-.02, sg * .10, .20), g(-.20, sg * .15, .36), g(-.40, sg * .15, .44), g(-.62, sg * .20, .60)], 6)
        f.path(horn, np.linspace(.065, .014, len(horn)) * s, .015); f.path(curve([horn[9], horn[9] + (T * .13 + S * sg * .10) * s, horn[9] + (T * .26 + S * sg * .11 - F * .05) * s], 5), np.linspace(.04, .010, 11) * s, .012)
        f.path(curve([g(-.04, sg * .18, .12), g(-.16, sg * .33, .20), g(-.32, sg * .38, .20)], 5), np.interp(np.linspace(0, 1, 11), [0, .5, 1], [.03, .05, .008]) * s, .012)     # 耳朵
        w = curve([g(.60, sg * .12, .12), g(.66, sg * .30, .08), g(.50, sg * .42, -.06), g(.34, sg * .44, -.24), g(.26, sg * .54, -.34)], 5)
        f.path(w, np.linspace(.024, .008, len(w)) * s, .008)     # 鬚
        f.path(curve([g(.34, sg * .04, -.27), g(.34, sg * .07, -.40), g(.24, sg * .06, -.54)], 5), np.linspace(.04, .008, 11) * s, .01)
    for a in (.26, .34, .42, .50):
        f.limb(g(a, -.07, .185 - (a - .26) * .1), g(a, .07, .185 - (a - .26) * .1), .02 * s, .02 * s, .012)     # 鼻樑皺褶
    neck = unit(p[-1] - p[-12])
    for i in range(40):     # 鬃毛：一綹一綹從腮後往下披，尾端微捲
        a = math.tau * (i * .618 % 1); e = unit(S * math.sin(a) - F * math.cos(a) * .9 + T * .25 * (math.cos(a) > 0))
        if e @ F > .75:
            continue
        o = g(-.10, 0, .06 - .16 * rnd.random()) + e * .215 * s; L = rnd.uniform(.55, 1.05) * s; side = unit(np.cross(e, neck)); b = rnd.uniform(-.12, .12) * s; lift = rnd.uniform(.06, .15) * s
        q = curve([o, o + e * lift - neck * L * .22, o + e * lift * .9 + side * b - neck * L * .5, o + e * lift * 1.1 - side * b * .4 - neck * L * .78, o + e * lift * 2.0 + side * b - neck * L], 5)
        f.path(q, np.interp(np.linspace(0, 1, len(q)), [0, .35, 1], [.034, .042, .009]) * s, .008)
    tongues.append(([g(.04, 0, -.06), g(.24, 0, -.09), g(.42, 0, -.09), g(.58, 0, -.03)], [.05 * s, .055 * s, .042 * s, .010]))
    return [(g(.185, sg * .165, .195), .042 * s, g(.20, sg * .193, .20), .021 * s) for sg in (-1, 1)]


def curl(f, o, out, side, size, turn, k=.02):
    """一朵捲雲：漩渦，中心往外鼓。"""
    up = np.cross(out, side); pts, rad = [], []
    for i in range(27):
        q = i / 26; a = turn * q * math.tau * 1.55; r = size * (1 - .84 * q)
        pts.append(o + (side * math.cos(a) + up * math.sin(a)) * r + out * size * (.05 + .55 * q)); rad.append(size * (.27 - .10 * q))
    f.path(pts, rad, k); f.ball(o - out * size * .42, size * .78, .04)


def cloud(rnd):
    f = Field((-4.8, -4.8, -.05), (4.8, 4.8, 3.6), .045); up = V(0, 0, 1)
    x, y, z = np.ogrid[:f.n[0], :f.n[1], :f.n[2]]; x, y, z = x * f.v + f.lo[0], y * f.v + f.lo[1], z * f.v + f.lo[2]
    r, a = np.hypot(x, y), np.arctan2(y, x)
    top = 1.45 * np.clip(1 - (r / 4.35) ** 2.6, 0, 1) ** .8 + .30 * np.sin(a * 5 + r * 2.2) * np.clip(r / 2, 0, 1) * np.clip((4.3 - r) / 1.2, 0, 1) + .5 * np.exp(-((x + .8) ** 2 + (y + 1.1) ** 2) / .5) + .35 * np.exp(-((x + .9) ** 2 + (y - 1.4) ** 2) / .4)
    f.d = np.minimum(f.d, np.maximum(.55 * (z - top), r - 4.35)).astype(np.float32)
    for ring, count, size, h in ((3.98, 15, .56, .38), (3.6, 12, .50, .90), (2.9, 10, .50, 1.22), (2.0, 7, .44, 1.48), (1.1, 4, .40, 1.6)):
        for i in range(count):
            q = (i + rnd.uniform(-.25, .25) + ring) / count * math.tau; out = unit(V(math.cos(q), math.sin(q), rnd.uniform(.1, .7))); side = unit(np.cross(up, out)); s = size * rnd.uniform(.72, 1.2)
            o = V(math.cos(q) * ring, math.sin(q) * ring, h + rnd.uniform(-.12, .14)); sg = rnd.choice((-1, 1))
            if rnd.random() < .22:
                f.ball(o, s * .85, .10); f.ball(o + side * s * .8 + up * .12, s * .55, .08); continue
            curl(f, o, out, side * sg, s, 1)
            # 雲尾：從漩渦一路流到上面
            a1 = q + sg * rnd.uniform(.25, .55); e = V(math.cos(a1) * ring * .74, math.sin(a1) * ring * .74, h + .42)
            m = (o + e) / 2 + side * sg * .35 + out * .18; f.path(curve([o + side * sg * s, m, e], 8), np.linspace(s * .32, .05, 17), .10)
            f.path(curve([o + side * sg * s * .7 + up * s * .5, (m + o) / 2 + up * .22, e + up * .16], 8), np.linspace(s * .20, .04, 17), .05)
    return f


def fountain(k):
    """挖空的乾池：石砌池壁、台座。雲石和龍另外雕。"""
    C = [(math.cos(a), math.sin(a)) for a in np.linspace(0, math.tau, 97)]
    ring = lambda r, z: [(r * a, r * b, z) for a, b in C]
    def band(p, q, mat, n):
        for i in range(96):
            m = C[i]; k.face([p[i], p[i + 1], q[i + 1], q[i]], mat, (0, 0, 1) if n == 0 else (m[0] * n, m[1] * n, 0))
    band(ring(PIT - .45, .0), ring(PIT + .12, .0), 'granite', 0); band(ring(PIT - .45, -.16), ring(PIT - .45, .0), 'granite', -1); band(ring(PIT - .32, -DEEP), ring(PIT - .32, -.16), 'granite_dark', -1)
    band(ring(BASE - .2, -DEEP), ring(PIT - .3, -DEEP), 'paver_warm', 0)
    band(ring(BASE, -DEEP), ring(BASE, .30), 'stone_block', 1); band(ring(BASE - .42, .30), ring(BASE, .30), 'granite', 0); band(ring(.05, .27), ring(BASE - .42, .27), 'granite_dark', 0)
    for i in range(0, 96, 2):       # 台座的石縫
        a, b = C[i]; t = (-b * .012, a * .012); r = BASE + .004
        k.face([(r * a - t[0], r * b - t[1], -DEEP), (r * a + t[0], r * b + t[1], -DEEP), (r * a + t[0], r * b + t[1], .30), (r * a - t[0], r * b - t[1], .30)], 'granite_dark', (a, b, 0))


def floor(k):
    """廣場鋪面，中間留出池子。"""
    k.flat_poly([(82, -28), (91.8, -28), (91.8, 30), (82, 30)], PLAZA - .01, 'paver_warm')
    k.flat_poly([(91.8, -28), (100, -28), (100, -10), (91.8, -10)], PLAZA - .01, 'paver_warm'); k.flat_poly([(91.8, 15), (100, 15), (100, 30), (91.8, 30)], PLAZA - .01, 'paver_warm')
    A = np.linspace(0, math.tau, 97)
    for a, b in zip(A, A[1:]):
        p = lambda q, big: (PC[0] + 25.5 * math.cos(q), PC[1] + 25.5 * math.sin(q), PLAZA) if big else (CU + (PIT + .1) * math.cos(q), CV + (PIT + .1) * math.sin(q), PLAZA)
        k.face([p(a, 0), p(a, 1), p(b, 1), p(b, 0)], 'paver_warm', (0, 0, 1))
    def strips(lo, hi, c, mid):
        w = math.sqrt(max(0, (PIT + .1) ** 2 - (c - mid[0]) ** 2))
        return [(lo, mid[1] - w), (mid[1] + w, hi)] if w else [(lo, hi)]
    for u in range(86, 124, 4):
        w = math.sqrt(max(0, 24.5 ** 2 - (u - PC[0]) ** 2))
        for a, b in strips(PC[1] - w, PC[1] + w, u, (CU, CV)):
            k.box(u, u + .05, a, b, PLAZA, PLAZA + .008, 'paver', 'b')
    for v in range(-20, 26, 4):
        w = math.sqrt(max(0, 24.5 ** 2 - (v - PC[1]) ** 2))
        for a, b in strips(max(86, PC[0] - w), PC[0] + w, v, (CV, CU)):
            k.box(a, b, v, v + .05, PLAZA, PLAZA + .008, 'paver', 'b')


def gallery(k):
    """後方迴廊：六根白柱、五個圓拱棚、紅字、一排石刻、兩層石階。照片上的題字由右往左是「善心同渡慈航」。"""
    rnd = random.Random(9); P = PLAZA; deck = P + .92
    k.box(81.9, 82.45, -20, 20, P - 2, ROAD + .1, 'granite_dark'); k.box(82.45, 86.0, -18.6, 18.6, P - .6, deck, 'granite', 'b'); k.box(86.0, 86.9, -18.6, 18.6, P - .6, P + .46, 'granite', 'b')
    k.box(82.45, 83.1, -18.4, 18.4, deck, deck + .42, 'stone_warm', 'b')
    for v in np.arange(-18.6, 18.7, 2.48):   # 石階的接縫
        for u, z0, z1 in ((86.004, P + .46, deck), (86.904, P, P + .46)):
            k.face([(u, v - .008, z0), (u, v + .008, z0), (u, v + .008, z1), (u, v - .008, z1)], 'granite_dark', (1, 0, 0))
    for i in range(14):     # 石刻：字看不清楚，只做筆劃的樣子
        v = -17.0 + 34.0 * i / 13; z0, z1 = deck + .78, deck + 1.98; w = .86
        k.box(82.45, 82.52, v - w - .13, v + w + .13, z0 - .13, z1 + .13, 'stone_warm'); k.box(82.52, 82.545, v - w, v + w, z0, z1, 'plaster_cream')
        cols = rnd.choice((5, 6, 7, 8)); rows = rnd.choice((4, 5, 6)); g, h = 2 * w * .86 / cols, (z1 - z0) * .84 / rows
        for c in range(cols):
            for r in range(rows if c < cols - 1 else rows - 2):
                y, z = v + w * .86 - g * (c + .5), z1 - (z1 - z0) * .08 - h * (r + .5); s = min(g, h) * .36
                for _ in range(4):
                    a, b = rnd.uniform(-s, s * .3), rnd.uniform(-s, s); e = rnd.uniform(.5, 1.2) * s; t = s * .12
                    q = (y + a, y + a + e, z + b - t, z + b + t) if rnd.random() < .55 else (y + b - t, y + b + t, z + a, z + a + e)
                    k.face([(82.552, q[0], q[2]), (82.552, q[1], q[2]), (82.552, q[1], q[3]), (82.552, q[0], q[3])], 'ink', (1, 0, 0))
    posts = [-16 + 6.4 * i for i in range(6)]; spring = deck + 2.42
    def shell(pts):
        for a, b in zip(pts, pts[1:]):
            for dz, nz in ((.17, 1), (0, -1)):
                k.face([(82.4, a[0], a[1] + dz), (82.4, b[0], b[1] + dz), (86.0, b[0], b[1] + dz), (86.0, a[0], a[1] + dz)], 'arch_white', (0, 0, nz))
            k.face([(86.0, a[0], a[1]), (86.0, b[0], b[1]), (86.0, b[0], b[1] + .17), (86.0, a[0], a[1] + .17)], 'arch_white', (1, 0, 0))
    for v in posts[:-1]:
        shell([(v + 6.4 * j / 20, spring + .80 * math.sin(math.pi * j / 20) ** .85) for j in range(21)])
    for v, sg in ((posts[0], -1), (posts[-1], 1)):   # 兩端往上翹的半片
        shell([(v + sg * 2.9 * j / 8, spring + .72 * math.sin(math.pi / 2 * j / 8)) for j in range(9)])
    for v, word in zip(posts, '航慈渡同心善'):
        k.tube((85.4, v, deck), (85.4, v, deck + .5), .30, 'concrete_old', 24); k.tube((85.4, v, deck + .5), (85.4, v, spring + .05), .28, 'arch_white', 20)
        k.box(85.95, 86.12, v - .36, v + .36, spring - .02, spring + .74, 'arch_white'); k.text(word, 'kai', .60, (86.13, v, spring + .36), (0, 1, 0), 'letter_red')
    for sv in (-1, 1):      # 兩側寬石階和斜的石欄
        for i in range(4):
            k.box(82.4, 86.9 + .42 * (4 - i), sv * 18.6, sv * 20.0, P - .6, P + .23 * (i + 1), 'stone_warm', 'b')
        a, b = (82, ROAD), (91.6, P)
        for v0, v1, up, mat in ((19.95, 20.3, .92, 'concrete_light'), (19.88, 20.37, 1.04, 'granite')):
            lo = -3 if up < 1 else .92
            for v, n in ((v0, -1), (v1, 1)):
                k.face([(a[0], sv * v, a[1] + lo), (b[0], sv * v, b[1] + lo), (b[0], sv * v, b[1] + up), (a[0], sv * v, a[1] + up)], mat, (0, sv * n, 0))
            k.face([(a[0], sv * v0, a[1] + up), (b[0], sv * v0, b[1] + up), (b[0], sv * v1, b[1] + up), (a[0], sv * v1, a[1] + up)], mat, (.3, 0, 1))
        for i in range(5):
            u0, u1 = 82.5 + 1.8 * i, 83.9 + 1.8 * i; z = lambda u: ROAD + (P - ROAD) * (u - 82) / 9.6
            for v, n in ((19.94, -1), (20.31, 1)):
                k.face([(u0, sv * v, z(u0) + .25), (u1, sv * v, z(u1) + .25), (u1, sv * v, z(u1) + .72), (u0, sv * v, z(u0) + .72)], 'granite', (0, sv * n, 0))
        k.box(91.5, 92.2, sv * 19.75, sv * 20.5, P - .6, P + 1.5, 'concrete_light'); k.box(91.42, 92.28, sv * 19.67, sv * 20.58, P + 1.5, P + 1.62, 'granite'); k.blob((91.85, sv * 20.12, P + 1.85), .3, 'granite_dark', 3, 1.1, .3)


def place(mats, put):
    rnd = random.Random(6); f = Field((-4.9, -5.0, .1), (4.9, 5.0, 5.9), .03); tongues, eyes = [], []
    for pts, face, size, thick in DRAGONS:
        eyes += dragon(f, pts, face, size, thick, rnd, tongues)
    at = (*landmarks.to_xy(CU, CV), PLAZA + .25, landmarks.TURN)
    put('pool_rock', cloud(rnd).mesh('pool_rock', mats['rock_red']), *at); put('pool_dragon', f.mesh('pool_dragon', mats['dragon']), *at)
    f = Field((-4.9, -5.0, .1), (4.9, 5.0, 5.9), .03)
    for pts, rad in tongues:
        f.path(pts, rad, .02)
    put('film_tongue', f.mesh('film_tongue', mats['tongue']), *at)
    f = Field((-4.9, -5.0, .1), (4.9, 5.0, 5.9), .02)
    for c, r, _, _ in eyes:
        f.ball(c, r)
    put('film_eye', f.mesh('film_eye', mats['arch_white']), *at)
    f = Field((-4.9, -5.0, .1), (4.9, 5.0, 5.9), .016)
    for _, _, c, r in eyes:
        f.ball(c, r)
    put('film_pupil', f.mesh('film_pupil', mats['black']), *at)
