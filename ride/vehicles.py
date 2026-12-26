"""近看也不破的車和機車：整圈曲面車身、車窗、輪框、車燈。不是任何一款真車，車牌留白。車頭朝 +Y。"""
import math

import bpy
import numpy as np

import life


class Mesh:
    def __init__(self):
        self.v, self.f, self.m, self.s, self.names = [], [], [], [], []

    def mat(self, n):
        if n not in self.names:
            self.names.append(n)
        return self.names.index(n)

    def grid(self, p, mat, wrap=True, smooth=True, skip=None):
        """p[列][行] → 四邊形。mat 可以是函式(面中心) → 材質名。"""
        p = np.asarray(p, float); r, c = p.shape[:2]; o = len(self.v); self.v += p.reshape(-1, 3).tolist()
        for i in range(r - 1):
            for j in range(c if wrap else c - 1):
                k = (j + 1) % c; q = [o + i * c + j, o + i * c + k, o + (i + 1) * c + k, o + (i + 1) * c + j]
                mid = (p[i, j] + p[i, k] + p[i + 1, k] + p[i + 1, j]) / 4
                if skip and skip(mid):
                    continue
                n = (mat(mid, i, j) if mat.__code__.co_argcount == 3 else mat(mid)) if callable(mat) else mat
                self.f.append(q); self.m.append(self.mat(n)); self.s.append(smooth)

    def loft(self, rings, mat, n=16, cap=True, power=2.6):
        """rings: (中心, 半寬 x, 半高, 傾斜角)。沿中線排一串圓角方形。"""
        t = np.arange(n) / n * math.tau; c, s = np.cos(t), np.sin(t)
        a, b = np.sign(c) * np.abs(c) ** (2 / power), np.sign(s) * np.abs(s) ** (2 / power); out = []
        for (x, y, z), w, h, tilt in rings:
            out.append(np.stack([x + a * w, y - b * h * math.sin(tilt), z + b * h * math.cos(tilt)], 1))
        if cap:
            out = [np.repeat(out[0].mean(0)[None], n, 0), *out, np.repeat(out[-1].mean(0)[None], n, 0)]
        self.grid(out, mat)

    def tube(self, pts, r, mat, n=8):
        pts = np.asarray(pts, float); out = []
        for i, p in enumerate(pts):
            d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; d /= np.linalg.norm(d); u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (0, 1, 0)); u /= np.linalg.norm(u); w = np.cross(d, u)
            out.append([p + r * (math.cos(q) * u + math.sin(q) * w) for q in np.arange(n) / n * math.tau])
        self.grid([np.repeat(pts[:1], n, 0), *out, np.repeat(pts[-1:], n, 0)], mat)

    def spin(self, center, profile, mat, n=28):
        """繞 X 軸轉一圈：profile 是 (x, 半徑)。"""
        t = np.arange(n) / n * math.tau
        self.grid([[(center[0] + x, center[1] + r * math.cos(q), center[2] + r * math.sin(q)) for q in t] for x, r in profile], mat)

    def box(self, x0, x1, y0, y1, z0, z1, mat):
        p = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        self.grid([[(*q, z0) for q in p], [(*q, z1) for q in p]], mat, smooth=False)
        for z in (z0, z1):
            o = len(self.v); self.v += [(*q, z) for q in p]; self.f.append([o, o + 1, o + 2, o + 3]); self.m.append(self.mat(mat)); self.s.append(False)

    def finish(self, name, mats):
        # 朝外：每一片連通的曲面用體積正負決定方向
        me = bpy.data.meshes.new(name); me.from_pydata(self.v, [], self.f)
        for n in self.names:
            me.materials.append(mats[n])
        me.polygons.foreach_set('material_index', self.m); me.polygons.foreach_set('use_smooth', self.s)
        import bmesh
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=.0004)
        bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=.0002); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); me.update()
        return me


def wheel(m, x, y, r, w, side, rim='steel'):
    s = side
    m.spin((x, y, r), [(-s * w / 2, r * .6), (-s * w / 2, r * .93), (-s * w * .3, r), (s * w * .3, r), (s * w / 2, r * .94), (s * w * .5, r * .70)], 'tyre')
    m.spin((x, y, r), [(s * w * .5, r * .70), (s * w * .44, r * .66), (s * w * .1, r * .62), (s * w * .05, .0)], 'black')
    m.spin((x, y, r), [(s * w * .52, r * .71), (s * w * .52, r * .64), (s * w * .3, r * .62)], rim)
    for i in range(5):   # 五輻輪框
        a = i / 5 * math.tau + .3; u, v = np.array([0, math.cos(a), math.sin(a)]), np.array([0, -math.sin(a), math.cos(a)]); c = np.array([x, y, r])
        p = [c + u * q + v * e * h + np.array([s * d, 0, 0]) for q, h, d in ((r * .1, r * .11, w * .42), (r * .66, r * .075, w * .5)) for e in (-1, 1)]
        q = [p[0], p[1], p[3], p[2]]; back = [k - np.array([s * .03, 0, 0]) for k in q]; m.grid([q, back], rim, smooth=False)
        o = len(m.v); m.v += [k.tolist() for k in q]; m.f.append([o, o + 1, o + 2, o + 3]); m.m.append(m.mat(rim)); m.s.append(False)
    m.spin((x, y, r), [(s * w * .47, 0.001), (s * w * .47, r * .13), (s * w * .36, r * .15)], rim, 12)


SHAPE = {   # 半長, 半寬, 車頂高, 腰線, 引擎蓋高, 後蓋高, 擋風玻璃底, 車頂前緣, 車頂後緣, 後窗底, 輪徑
    'sedan': (2.24, .88, 1.45, .90, .86, .94, 1.02, .34, -.86, -1.52, .32), 'hatch': (1.95, .86, 1.52, .93, .90, .95, 1.02, .42, -1.38, -1.86, .31),
    'suv': (2.2, .91, 1.66, 1.02, 1.0, 1.04, 1.05, .46, -1.72, -2.1, .35), 'van': (2.35, .90, 1.93, 1.05, 1.03, 1.08, 1.62, 1.02, -2.16, -2.3, .32)}


def car(name, mats, paint, kind):
    L, W, H, belt, hood, boot, y0, y1, y2, y3, r = SHAPE[kind]; m = Mesh(); N = 96; fy, ry = L - .82, -L + .84
    t = (np.arange(N) + .5) / N * math.tau
    def loop(hl, hw, cy, p):
        c, s = np.cos(t), np.sin(t); return hw * np.sign(c) * np.abs(c) ** (2 / p), cy + hl * np.sign(s) * np.abs(s) ** (2 / p)
    def deck(y):
        return np.interp(y, [-L, -L + .1, y3 - .02, y3 + .5, y0 - .5, y0, L - .5, L], [boot - .10, boot, boot + .01, belt, belt, hood + .02, hood - .07, hood - .22])
    rows, V = [], 15
    for i in range(V):
        v = i / (V - 1); x, y = loop(L, W, 0, 5.0)
        tuck = 1 - .07 * (1 - min(v / .35, 1)) ** 2 - .10 * max(0, (v - .55) / .45) ** 2
        z = .20 + (deck(y) - .025 - .20) * v; crease = .012 * math.exp(-((v - .62) / .05) ** 2)
        rows.append(np.stack([x * (tuck + crease), y * (1 - .035 * max(0, (v - .5) / .5) ** 2 - .02 * (1 - v)), z], 1))
    arch = lambda p, k=1.0: min(math.hypot(p[1] - q, p[2] - r) for q in (fy, ry)) < (r + .055) * k and abs(p[0]) > W * .5
    # 輪拱邊緣吸到圓上
    R = np.array(rows)
    for q in (fy, ry):
        d = np.hypot(R[..., 1] - q, R[..., 2] - r); near = (np.abs(d - r - .055) < .032) & (np.abs(R[..., 0]) > W * .5); k = np.where(near, (r + .055) / np.maximum(d, .01), 1)
        R[..., 1] = q + (R[..., 1] - q) * k; R[..., 2] = r + (R[..., 2] - r) * k
    bx, by = loop(L, W, 0, 5.0); bx, by = np.abs(bx + np.roll(bx, -1)) / 2, (by + np.roll(by, -1)) / 2
    def skin(p, i, j):   # 照格子編號分色，邊緣才會齊
        f, y = bx[j], by[j]
        if i == 0: return 'plastic'
        if y > L * .86 and 9 <= i <= 11 and f > W * .56: return 'headlamp'
        if y > L * .9 and 7 <= i <= 10 and f <= W * .56: return 'black'
        if y > L * .9 and 1 <= i <= 2 and f < W * .75: return 'plastic'
        if y < -L * .86 and 9 <= i <= 11 and f > W * .56: return 'signal_orange' if i == 9 else 'tail_red'
        if y < -L * .9 and i <= 3: return 'plastic'
        return paint
    m.grid(R, skin, skip=arch)
    top = R[-1]; decks = [top]
    for k in (.97, .9, .7, .4, .001):
        q = top.copy(); q[:, 0] *= k; q[:, 1] *= 1 - .008 * (1 - k); q[:, 2] = deck(top[:, 1]) + .045 * (1 - k * k) - .004; decks.append(q)
    m.grid(decks, paint)
    m.box(-W * .85, W * .85, -L * .9, L * .9, .19, .22, 'black')
    for q in (fy, ry):   # 輪拱內側
        for s in (-1, 1):
            a = np.linspace(-.35, math.pi + .35, 15); e = r + .055
            m.grid([[(s * W * x, q + e * math.cos(b), max(.18, r + e * math.sin(b))) for b in a] for x in (.97, .60)], 'black', wrap=False)
            wheel(m, s * (W - .105), q, r, .205, s)
    # 車艙：下圈到上圈，柱子留車色
    A, B = [], 9; bw, tw = W * .90, W * (.70 if kind != 'van' else .80)
    for i in range(B):
        v = i / (B - 1); e = 1 - (1 - v) ** 1.0; f, b = y0 + (y1 - y0) * e, y3 + (y2 - y3) * e
        x, y = loop((f - b) / 2, bw + (tw - bw) * v ** 1.25, (f + b) / 2, 7.0); A.append(np.stack([x, y, np.full(N, belt - .035 + (H - .07 - belt + .035) * v)], 1))
    posts = {'sedan': (-.12,), 'hatch': (-.12,), 'suv': (-.10, -1.05), 'van': (.55, -.75)}[kind]
    cy, cx = A[4][:, 1], np.abs(A[4][:, 0]); cy, cx = (cy + np.roll(cy, -1)) / 2, (cx + np.roll(cx, -1)) / 2; wide = cx.max(); flank = cx > wide * .93
    pillar = set()
    for s in (0, N // 2):
        half = [j for j in range(N) if (j < N // 4 or j >= 3 * N // 4) == (s == 0) and flank[j]]
        pillar |= {min(half, key=lambda j: abs(cy[j] - q)) for q in posts}
    corner = (cx > wide * .80) & (cx <= wide * .955)
    def glazing(p, i, j):
        if i == 0: return 'black' if flank[j] and y3 + .35 < cy[j] < y0 - .3 else paint
        if i == B - 2: return paint
        return paint if corner[j] else 'black' if j in pillar else 'car_glass'
    m.grid(A, glazing)
    roof = [A[-1]]
    for k, up in ((.975, .030), (.92, .048), (.75, .062), (.4, .070), (.001, .072)):
        q = A[-1].copy(); c = q[:, 1].mean(); q[:, 0] *= k; q[:, 1] = c + (q[:, 1] - c) * (1 - (1 - k) * .10); q[:, 2] += up; roof.append(q)
    m.grid(roof, paint)
    side = lambda y, z: float(np.interp(z, R[:, :, 2][:, N // 2], np.abs(R[:, :, 0][:, N // 2])))
    for s in (-1, 1):
        x = lambda z: s * (side(0, z) + .003)
        for y in (y0 - .10 if kind != 'van' else 1.32, -.12 if kind != 'van' else .45, ry + r + .16 if kind != 'van' else -.85):   # 門縫
            m.grid([[(x(z), y - .005, z), (x(z), y + .005, z)] for z in np.linspace(.32, belt - .05, 9)], 'black', wrap=False, smooth=False)
        for y in ((.02, -1.0) if kind != 'van' else (.62, .28)):
            m.loft([((s * (side(0, belt - .13) + .012), y + d, belt - .13), .012, .013, math.pi / 2 if False else 0) for d in (0, .03, .13, .16)], paint, 8)
        c = (s * (W + .085), y0 - .34 if kind != 'van' else 1.2, belt + .06)   # 後照鏡
        m.loft([((c[0], c[1] + d, c[2]), w, h, 0) for d, w, h in ((-.055, .088, .055), (-.02, .095, .062), (.04, .085, .055), (.075, .05, .035))], paint, 12)
        m.tube([(s * W * .88, c[1], belt + .01), (c[0], c[1], c[2] - .03)], .017, 'black', 6)
        z = hood - .38; m.loft([((s * W * .66, L * .975 + d, .40), .06, .035, 0) for d in (-.02, .012)], 'steel', 10)
    for w, z, t in ((W * .52, hood - .30, .012), (W * .72, .44, .010)):   # 後廂門縫、保險桿縫
        m.box(-w, w, -L - .006, -L + .06, z, z + t, 'black')
    m.box(-.16, .16, y2 - .05, y2 + .02, H - .055, H - .025, 'tail_red')
    for s, y in ((1, L + .012), (-1, -L - .012)):   # 空白車牌
        z = .47 if s > 0 else .62; m.box(-.17, .17, y - .012, y + .012, z - .08, z + .08, 'car_white')
    for q in (fy, ry):   # 輪拱飾條，蓋住裁切的邊
        for s in (-1, 1):
            m.grid([[(s * (side(0, max(.2, r + (r + d) * math.sin(b))) + (.010 if d > .03 else -.05)), q + (r + d) * math.cos(b), r + (r + d) * math.sin(b)) for b in np.linspace(-.12, math.pi + .12, 25)] for d in (.105, .10, .035, .02)], 'plastic', wrap=False)
    m.tube([(-.5, -L * .955, .30), (-.5, -L - .03, .29)], .028, 'steel', 8)
    return m.finish(name, mats)


def scooter(name, mats, paint):
    """速克達。坐墊、把手、踏板的位置對著 people.py 的騎車姿勢。"""
    m = Mesh(); fr, rr, R = .66, -.60, .225
    for y, w in ((fr, .10), (rr, .115)):
        m.spin((0, y, R), [(-w / 2, R * .55), (-w / 2, R * .86), (-w * .28, R), (w * .28, R), (w / 2, R * .86), (w / 2, R * .55)], 'tyre')
        m.spin((0, y, R), [(-w * .5, R * .60), (-w * .45, R * .52), (w * .45, R * .52), (w * .5, R * .60)], 'steel')
        for i in range(5):
            a = i / 5 * math.tau; m.tube([(0, y, R), (0, y + R * .56 * math.cos(a), R + R * .56 * math.sin(a))], .016, 'metal_dark', 6)
        m.spin((0, y, R), [(-w * .5, .001), (-w * .5, .05), (w * .5, .05), (w * .5, .001)], 'metal_dark', 12)
    H = math.pi / 2
    # 前土除、前叉、前擋板
    m.loft([((0, fr + .235 * math.cos(a), R + .245 * math.sin(a)), .062, .012, a - H) for a in np.linspace(.25, 2.7, 12)], paint, 12)
    for s in (-1, 1):
        m.tube([(s * .062, fr, R), (s * .06, .52, .56)], .016, 'metal_dark')
    m.loft([((0, .43, .36), .10, .05, .2), ((0, .47, .48), .165, .07, .25), ((0, .49, .62), .19, .085, .3), ((0, .46, .78), .17, .085, .35), ((0, .41, .90), .125, .065, .4), ((0, .385, .95), .09, .04, .4)], lambda p: paint if p[1] > .43 else 'plastic', 20, power=3.0)
    m.loft([((0, .575, .70), .085, .042, .3), ((0, .592, .70), .06, .03, .3)], 'headlamp', 14)
    # 踏板和底盤
    m.loft([((0, .42, .345), .11, .035, H * .0), ((0, .30, .335), .165, .035, 0), ((0, .05, .335), .165, .035, 0), ((0, -.10, .36), .14, .06, 0)], 'plastic', 16, power=4)
    m.loft([((0, .30, .285), .10, .035, 0), ((0, -.1, .28), .11, .05, 0), ((0, -.38, .27), .09, .07, 0)], 'black', 12)
    # 坐墊下的車身到車尾
    m.loft([((0, -.02, .42), .10, .10, 0), ((0, -.10, .50), .135, .165, 0), ((0, -.28, .54), .155, .155, 0), ((0, -.50, .58), .160, .130, 0), ((0, -.70, .63), .135, .095, 0), ((0, -.84, .67), .085, .055, 0)], lambda p: paint if p[2] > .47 else 'plastic', 22, power=2.8)
    m.loft([((0, -.03, .655), .085, .025, 0), ((0, -.10, .675), .125, .042, 0), ((0, -.28, .680), .145, .046, 0), ((0, -.40, .705), .145, .052, 0), ((0, -.62, .735), .125, .048, 0), ((0, -.76, .735), .075, .025, 0)], 'seat', 20, power=2.6)
    m.loft([((0, -.845, .66), .09, .035, 0), ((0, -.875, .655), .06, .022, 0)], 'tail_red', 14)
    m.tube([(-.11, -.55, .75), (-.12, -.78, .79), (0, -.84, .80), (.12, -.78, .79), (.11, -.55, .75)], .013, 'steel')
    # 後土除、車牌、排氣管、引擎
    m.loft([((0, rr + .24 * math.cos(a), R + .245 * math.sin(a)), .06, .010, a - H) for a in np.linspace(1.9, 3.3, 7)], 'black', 10)
    m.box(-.10, .10, -.895, -.885, .44, .58, 'car_white')
    m.loft([((.135, -.30, .24), .025, .025, 0), ((.15, -.42, .26), .055, .055, 0), ((.155, -.74, .32), .055, .055, 0), ((.155, -.80, .33), .03, .03, 0)], 'metal_dark', 14)
    m.loft([((-.12, -.20, .27), .04, .07, 0), ((-.125, -.42, .25), .045, .08, 0), ((-.12, -.66, .23), .035, .06, 0)], 'metal_grey', 12)
    # 龍頭、把手、後照鏡、儀表
    m.loft([((0, .47, .97), .05, .035, .3), ((0, .43, 1.00), .115, .05, .3), ((0, .38, 1.02), .12, .045, .3), ((0, .33, 1.02), .07, .025, .3)], paint, 18)
    m.loft([((0, .355, 1.045), .06, .018, .7), ((0, .345, 1.05), .055, .014, .7)], 'car_glass', 12)
    for s in (-1, 1):
        m.tube([(s * .08, .40, 1.01), (s * .20, .37, 1.005), (s * .35, .335, .995)], .012, 'steel'); m.tube([(s * .215, .366, 1.003), (s * .35, .335, .995)], .019, 'black')
        m.tube([(s * .20, .39, 1.0), (s * .33, .40, .985)], .006, 'steel', 6)
        m.tube([(s * .17, .39, 1.02), (s * .23, .40, 1.14), (s * .27, .39, 1.21)], .006, 'black', 6)
        m.loft([((s * .285, .385 + d, 1.235), w, h, 0) for d, w, h in ((-.012, .06, .038), (.01, .062, .04), (.03, .035, .022))], 'black', 14); m.loft([((s * .285, .371, 1.235), .052, .031, 0), ((s * .285, .370, 1.235), .05, .03, 0)], 'steel', 14)
        m.loft([((s * .115, .545, .86), .032, .014, .4), ((s * .115, .56, .86), .02, .008, .4)], 'signal_orange', 10)
    m.tube([(-.05, -.16, .30), (-.16, -.13, .02)], .011, 'metal_dark', 6)
    return m.finish(name, mats)


old_bake = life.bake
PAINTS = list(dict.fromkeys(life.PAINT))


def bake(name, uv, mats, draw):
    if name.startswith('car') and name[3:].isdigit():
        i = int(name[3:]); return car(name, mats, PAINTS[i // 2], ('sedan', 'suv', 'hatch', 'van', 'sedan', 'suv', 'sedan', 'hatch', 'suv', 'van', 'hatch', 'sedan')[i])
    if name.startswith('scooter') and name[7:].isdigit():
        return scooter(name, mats, ('car_black', 'car_white', 'scooter_red', 'car_silver', 'car_blue')[int(name[7:])])
    return old_bake(name, uv, mats, draw)


life.bake = bake
