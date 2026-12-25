"""三隻狗：小莉、喔ㄍ一，和牠們的媽媽來富（年紀較大，身形鬆一點）。照家裡的照片雕，單位是肩高（1 = 肩膀到地面），臉朝 +X。
預覽：Blender -b --factory-startup --python dogs.py -- 輸出資料夾 [狗 視角 ...]（只用 CPU，不搶顯卡）
網頁檔：python3.13 dogs.py web（用 Blender 內附的 Python，產生 web/public/model/dogs.bin）"""
import copy
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../film'))
from sculpt import Clay, smax, smin  # noqa: E402

DOGS = {
    'lily': dict(size=.45, stout=1.0, muzzle=.60, fluff=1.0, ear_y=.090, ear='drop', ear_size=1.12, eye=1.22, coat=.92,
                 almond=dict(open=(.58, .38), slant=.20, wide=.033, over=('#f2e4c8', .85, 0, .030, .031, .009), under=('#f3e7d0', .75), corner=.6, lid=(.62, .70)), blades=125000,
                 tail=[(-.56, 0, .86), (-.68, .01, .95), (-.72, .02, 1.07), (-.66, .035, 1.18), (-.54, .05, 1.20), (-.45, .06, 1.13)], plume=.115),
    'ookii': dict(size=.53, stout=1.0, muzzle=1.02, ear='up', ear_size=1.12, eye=1.42, coat=1.12,
                  almond=dict(open=(.63, .36), slant=.15, wide=.041, over=('#4a3427', .95, -.012, .017, .031, .008), under=('#e2c396', .6), corner=.9, lid=(.46, .62)), blades=145000,
                  tail=[(-.57, 0, .86), (-.70, 0, .96), (-.78, 0, 1.12), (-.80, 0, 1.28), (-.74, 0, 1.42)], plume=.17),
    'laifu': dict(size=.47, stout=1.13, mother=True, muzzle=.74, ear='up', ear_size=.86, eye=1.25, coat=.55,
                  almond=dict(open=(.60, .36), slant=.19, wide=.039, over=('#c9955f', .97, .002, .034, .027, .017), under=('#efe7db', .95), corner=.85, lid=('#b98a5a', .70)), blades=125000,
                  tail=[(-.57, 0, .85), (-.69, 0, .90), (-.80, 0, .99), (-.85, 0, 1.08)], plume=.10)}
SKULL = np.array([.665, 0, 1.19])
EYE = .0185
IRIS, LID = (.045, .017, .006), (.030, .016, .009)  # 眼珠、眼皮
HX, HZ = -.075, -.085  # 頭整個往後、往下收，脖子才不會太長


def eye_spot(s):
    """眼睛中心與半徑；放大的眼睛往裡收一點，才不會凸出來。"""
    r = EYE * s.get('eye', 1)
    return .7785 + HX - (r - EYE) * (1.0 if 'almond' in s else .55), .0560 - (r - EYE) * (.42 if 'almond' in s else .25), 1.209 + HZ, r


def head_space(c):
    h = copy.copy(c)
    h.x, h.z = c.x - HX, c.z - HZ
    return h


class Points(Clay):
    def __init__(self, p):
        self.x, self.y, self.z = p[:, 0], p[:, 1], p[:, 2]


def blend(parts, r):
    d = parts[0]
    for p in parts[1:]:
        d = smin(d, p, r)
    return d


def both(f):
    return np.minimum(f(1), f(-1))


def parts(c, s):
    w, m = s['stout'], s['muzzle']
    tip = .755 + .175 * m
    body = blend([c.ball((.27, 0, .70), (.21, .145 * w, .235)), c.ball((.05, 0, .715), (.33, .15 * w, .205 * w)),
                  c.ball((-.22, 0, .755), (.28, .125 * w, .155 * w)), c.ball((-.44, 0, .765), (.165, .13 * w, .165))], .10)
    neck = blend([c.limb((.27, 0, .80), (.545, 0, 1.06), .185 * w, .122 * w), c.limb((.36, 0, .70), (.54, 0, .98), .12, .085)], .06)
    if s.get('mother'):  # 肚子鬆垂、背微凹、脖子粗短、喉嚨有皮
        body = blend([body, c.ball((.06, 0, .690), (.34, .200, .232)), c.ball((-.18, 0, .675), (.27, .172, .175)), c.ball((-.20, 0, .560), (.20, .110, .078))], .08)
        body = smax(body, -c.ball((-.10, 0, 1.075), (.36, .40, .175)), .10)
        neck = blend([neck, c.limb((.27, 0, .79), (.50, 0, 1.0), .225, .150), c.limb((.42, 0, .78), (.585, 0, .985), .105, .070)], .06)
    h = head_space(c)
    skull = blend([h.ball(SKULL, (.128, .118, .108)), both(lambda g: h.ball((.695, g * .062, 1.145), (.075, .058, .062))), h.ball((.70, 0, 1.245), (.075, .078, .05))], .05)
    snout = blend([h.limb((.75, 0, 1.158), (tip, 0, 1.122), .070, .050), h.limb((.73, 0, 1.108), (tip - .03, 0, 1.080), .050, .031)], .025)
    head = smin(skull, snout, .045)
    if s.get('fluff'):  # 圓臉：頭骨寬一點、臉頰鼓起來
        head = smin(head, h.ball((.645, 0, 1.185), (.118, .134, .112)), .04)
        head = smin(head, both(lambda g: h.ball((.675, g * .080, 1.128), (.085, .066, .070))), .04)
    if s.get('mother'):
        head = smin(head, both(lambda g: h.ball((.715, g * .066, 1.105), (.075, .052, .058))), .04)
    head = smax(head, -(np.maximum(np.abs(h.z - (1.099 - .10 * (h.x - .85) + .55 * np.maximum(.80 - h.x, 0) ** 1.5)) - .0035, .77 - h.x)), .006)  # 嘴縫
    head = smax(head, -both(lambda g: h.ball((.799, g * .067, 1.208), .0175 * s.get('eye', 1))), .010)
    head = smin(head, both(lambda g: h.limb((.755, g * .058, 1.250), (.80, g * .050, 1.246), .011, .007)) + (.012 if 'almond' in s else 0), .03)  # 眉骨
    nose = blend([h.ball((tip + .036, 0, 1.133), (.022, .029, .020)), h.ball((tip + .02, 0, 1.116), (.02, .013, .02))], .01)
    nose = smax(nose, -both(lambda g: h.ball((tip + .056, g * .016, 1.130), .0075)), .004)

    def fore(g):
        return blend([c.ball((.27, g * .105 * w, .70), (.105, .058, .17)), c.limb((.31, g * .115 * w, .60), (.215, g * .118 * w, .455), .070, .053),
                      c.limb((.215, g * .118 * w, .455), (.245, g * .112 * w, .16), .050, .034), c.limb((.245, g * .112 * w, .16), (.268, g * .112 * w, .055), .034, .034)], .045)

    def hind(g):
        return blend([c.ball((-.42, g * .098 * w, .645), (.135, .066, .185)), c.limb((-.40, g * .108 * w, .56), (-.345, g * .118 * w, .435), .085, .058),
                      c.limb((-.345, g * .118 * w, .435), (-.555, g * .112 * w, .245), .056, .034), c.limb((-.555, g * .112 * w, .245), (-.525, g * .112 * w, .055), .034, .032)], .045)

    def paw(g):
        out = []
        for x in (.295, -.498):
            out.append(c.ball((x, g * .112 * w, .036), (.056, .045, .036)))
            out += [c.ball((x + .048 - abs(k) * .009, g * .112 * w + k * .0155, .026), (.024, .0125, .024)) for k in (-1.5, -.5, .5, 1.5)]
        return blend(out, .008)
    t = s['tail']
    tail = blend([c.limb(a, b, .040 - .006 * i, .034 - .006 * i) for i, (a, b) in enumerate(zip(t[:-1], t[1:]))], .02)
    return dict(body=body, neck=neck, head=head, nose=nose, fore=both(fore), hind=both(hind), paw=both(paw), tail=tail)


def cheek(s, p):
    """臉頰蓬毛的範圍，0–1。"""
    hx, ay, hz = p[:, 0] - HX, np.abs(p[:, 1]), p[:, 2] - HZ
    return s.get('fluff', 0) * step(.055, .10, ay) * step(.52, .60, hx) * (1 - step(.70, .78, hx)) * (1 - step(1.18, 1.24, hz)) * step(.98, 1.04, hz)


def union(p):
    d = smin(p['body'], p['neck'], .13)
    d = smin(d, p['fore'], .05)
    d = smin(d, p['hind'], .05)
    d = smin(d, p['paw'], .014)
    d = smin(d, p['tail'], .04)
    d = smin(d, p['head'], .075)
    return smin(d, p['nose'], .004)


def ear(kind, g, k_size=1., y=.074, n=13):
    """回傳耳朵的格狀曲面（前面、背面各一層）和每點的 (內側?, 高度比例)。"""
    unit = lambda v: np.array(v, float) / np.linalg.norm(v)
    up = unit((-.18, g * .42, 1))
    fwd = np.array((.86, g * .42, 0)); fwd = unit(fwd - up * (fwd @ up))
    side = np.cross(up, fwd)
    drop = kind == 'drop'
    h, wide = (.20 * k_size, .070 * k_size) if drop else (.165 * k_size, .064 * k_size)
    p = np.array((.615 + HX, g * y, 1.262 + HZ - (y - .074) * .5)) - up * .018
    rows, pos = [], p.copy()
    for i in range(n):
        v = i / (n - 1)
        a = math.radians(158) * np.clip((v - .30) / .30, 0, 1) ** 1.2 if drop else math.radians(-6) * v
        d, f = up * math.cos(a) + fwd * math.sin(a), fwd * math.cos(a) - up * math.sin(a)
        w = wide * ((1 - v) ** .62 * (.86 + .5 * v) + .035)
        rows.append([pos + side * u * w + f * ((.034 if not drop else .012) * u * u * (1 - .6 * v)) for u in np.linspace(-1, 1, 9)])
        pos = pos + d * h / (n - 1)
    grid = np.array(rows)
    du, dv = np.gradient(grid, axis=1), np.gradient(grid, axis=0)
    nrm = np.cross(du, dv); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    if (nrm[2, 4] @ fwd) < 0:
        nrm = -nrm
    front, back = grid + nrm * .004, grid - nrm * .004
    verts = np.concatenate([front.reshape(-1, 3), back.reshape(-1, 3)])
    m, k = 9, n * 9
    faces = []
    for i in range(n - 1):
        for j in range(m - 1):
            q = [i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j]
            faces += [q, [k + a for a in q[::-1]]]
    rim = [i * m for i in range(n)] + [(n - 1) * m + j for j in range(1, m)] + [i * m + m - 1 for i in range(n - 2, -1, -1)]
    faces += [[a, b, k + b, k + a] for a, b in zip(rim[:-1], rim[1:])]
    e = verts[faces[0][1]] - verts[faces[0][0]]
    if np.cross(e, verts[faces[0][2]] - verts[faces[0][1]]) @ nrm[0, 0] < 0:
        faces = [f[::-1] for f in faces]
    inner = np.r_[np.ones(k), np.zeros(k)]
    return verts, faces, np.stack([inner, np.tile(np.repeat(np.linspace(0, 1, n), m), 2)], 1)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def hexc(h):
    c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def wobble(p, k, seed):
    r = np.random.default_rng(seed)
    out = 0
    for i in range(5):
        d = r.normal(size=3); d /= np.linalg.norm(d)
        out = out + np.sin(p @ d * k * (1 + .5 * i) + r.uniform(0, 6.3)) / (1 + .6 * i)
    return out / 2.4


def coat(name, s, p, part, inner=None, up=None):
    """每一點的毛色（線性 RGB）和毛長（肩高為 1）。part 是各部位的距離，耳朵另外算。"""
    x, y, z = p.T
    hx, hz = x - HX, z - HZ
    ay = np.abs(y)
    n1, n2 = wobble(p, 16, 3), wobble(p, 42, 5)
    col = np.zeros((len(p), 3))
    mix = lambda c, h, k: c + (hexc(h) - c) * np.clip(k, 0, 1)[:, None]
    near = lambda k, r=.03: 1 - step(0, r, part[k])
    near_eye = np.sqrt((hx - .79) ** 2 + (ay - .064) ** 2 + ((hz - 1.209 + .25 * (hx - .79)) * 1.35) ** 2)
    under = 1 - step(.52, .70, z + .04 * n1)
    face = near('head', .05) * step(.60, .66, hx)
    tip = .755 + .175 * s['muzzle']
    long = .062 * np.ones(len(p))
    if inner is not None:
        if name == 'lily':
            col[:] = hexc('#ab7f50'); col = mix(col, '#7f5a38', .7 * step(.35, .9, up) + .2 * n2); col = mix(col, '#d9b892', inner * .75)
        elif name == 'ookii':
            col[:] = hexc('#33231a'); col = mix(col, '#7d5836', (1 - step(.0, .45, up)) * .8); col = mix(col, '#8d6d59', inner * .7 * (1 - step(.35, .9, up)))
        else:
            col[:] = hexc('#1b1716'); col = mix(col, '#b98d80', inner * .75 * (1 - step(.6, 1, up)))
        return np.clip(col * (1 + .1 * n2[:, None]), .002, .95), np.where(inner > .5, .012, .022) * (1.5 if name == 'ookii' else 1) * (1 + .8 * (up < .25))
    if name == 'lily':
        col[:] = hexc('#c4925a')
        col = mix(col, '#a06c3c', step(.80, .95, z) * (.55 + .5 * n1) * step(-.65, -.35, x) * (1 - step(.45, .6, x)))
        col = mix(col, '#dcb57a', .8 * (1 - step(.62, .84, z + .05 * n1)))
        col = mix(col, '#efe2ca', step(.10, .36, x) * (1 - step(.70, .86, z + .06 * n2 - .10 * step(.3, .45, x))) * (1 - step(.09, .135, ay)))
        col = mix(col, '#f1e6d2', under * (1 - step(.05, .10, ay)) * near('body', .05))
        col = mix(col, '#e6c79a', near('hind', .02) * (1 - step(.45, .62, z)) * .8)
        col = mix(col, '#efe4d2', 1 - step(.07, .20, z))
        col = mix(col, '#cf9d62', face)
        col = mix(col, '#f0e2c8', face * step(1.02, 1.04, hx * 0 + 1.05) * (1 - step(1.125, 1.165, hz + .10 * (hx - .80) - .040 * step(.055, .095, ay))) * step(.63, .70, hx))
        col = mix(col, '#e9d3ac', face * .45 * np.exp(-((hx - .775) ** 2 + (ay - .062) ** 2 + (hz - 1.262) ** 2) / .0011))
        col = mix(col, '#a9763f', face * .7 * (1 - step(.012, .034, ay)) * step(1.14, 1.17, hz) * step(.76, .84, hx))
        col = mix(col, '#cf9a53', near('tail', .05)); col = mix(col, '#e3bd84', near('tail', .05) * step(1.05, 1.25, z) * .7)
    elif name == 'ookii':
        col[:] = hexc('#c6985f')
        col = mix(col, '#8a5a32', step(.86, .97, z) * (.35 + .5 * n1) * (1 - step(-.12, .0, x)))
        col = mix(col, '#e7cd9c', np.exp(-((x - .14) / .15) ** 2) * step(.62, .80, z) * (.95 + .2 * n1))
        col = mix(col, '#a97c4c', near('neck', .06) * step(.36, .48, x) * .55)
        col = mix(col, '#5b3b25', near('neck', .07) * step(.40, .50, x) * step(.03, .075, ay) * (.95 + .4 * n2) * step(.86, .95, z))
        col = mix(col, '#ead9b8', (1 - step(.60, .78, z + .05 * n1)) * step(.0, .25, x) * .85)
        col = mix(col, '#e3cba2', under * near('body', .05) * .9)
        col = mix(col, '#d9b885', near('hind', .02) * (1 - step(.40, .60, z)) * .85)
        col = mix(col, '#efe6d6', 1 - step(.10, .30, z))
        col = mix(col, '#cfa06c', face)
        col = mix(col, '#efe0c4', face * (1 - step(1.12, 1.17, hz + .02 * n2)) * step(.02, .05, ay) * (1 - step(.80, .87, hx)))
        col = mix(col, '#5e3d26', face * .9 * (1 - step(.004, .026, ay)) * step(1.20, 1.24, hz) * step(.69, .75, hx))
        col = mix(col, '#ecd6ab', face * .4 * np.exp(-((hx - .775) ** 2 + (ay - .066) ** 2 + (hz - 1.262) ** 2) / .0008))
        dark = face * step(.80, tip - .02, hx + .025 * n2)
        col = mix(col, '#4d3b30', dark * .92)
        col = mix(col, '#8d7a69', dark * .45 * (1 - step(1.10, 1.13, z)))
        col = mix(col, '#d6aa6c', near('tail', .05)); col = mix(col, '#a87443', near('tail', .05) * (1 - step(.92, 1.08, z)) * .7)
    else:
        col[:] = hexc('#1c1817')
        col = mix(col, '#4a3024', (1 - step(.64, .78, z + .05 * n1)) * step(-.5, -.2, x) * .8)
        col = mix(col, '#a39684', np.exp(-((x - .19) / .13) ** 2 - ((z - .74) / .12) ** 2) * .85 * (.8 + .5 * n2))
        belly = near('body', .05) * (1 - step(.50, .63, z + .035 * n1 + .35 * np.maximum(ay - .06, 0))) * (1 - step(.0, .20, x))
        col = mix(col, '#e9dfd2', under * near('body', .05))
        col = mix(col, '#cfa798', belly * .75)
        col = mix(col, '#ece3d6', step(.30, .42, x) * (1 - step(.66, .80, z)) * (1 - step(.05, .10, ay)))
        legs = np.maximum(near('fore', .02), near('hind', .02))
        col = mix(col, '#d9bd98', legs * (1 - step(.52, .72, z + .05 * n1)))
        col = mix(col, '#a56c38', legs * np.exp(-((z - .50) / .07) ** 2) * .55)
        col = mix(col, '#eee6da', 1 - step(.10, .34, z))
        col = mix(col, '#1e1918', face)
        col = mix(col, '#efe7db', face * (1 - step(1.135, 1.175, hz - .034 * step(.050, .085, ay) + .06 * (hx - .78) + .012 * n2)) * step(.635, .69, hx))
        col = mix(col, '#efe7db', near('neck', .05) * step(.95, .99, z) * (1 - step(1.0, 1.05, z - .55 * (x - .50))) * step(.44, .52, x))
        col = mix(col, '#1e1918', np.exp(-((z - .90 + .25 * (x - .45)) / .055) ** 2) * step(.30, .40, x) * .95)
        col = mix(col, '#b06a2c', face * .95 * np.exp(-((hx - .835) / .042) ** 2 - ((ay - .046) / .018) ** 2 - ((hz - 1.180) / .024) ** 2))
        col = mix(col, '#c07a35', face * .95 * np.exp(-((hx - .782) ** 2 + (ay - .043) ** 2 + (hz - 1.262) ** 2) / .00042))
        col = mix(col, '#8f8983', near('head', .05) * step(.52, .62, hx) * step(1.20, 1.25, hz) * np.clip(.18 + .5 * n2, 0, .5))  # 頭頂冒白毛
        col = mix(col, '#2a2220', face * step(1.135, 1.15, hz) * (1 - step(.018, .036, ay)) * step(.80, .86, hx) * .9)
    long = long * (1 + .35 * near('neck', .06) + .25 * step(.2, .4, x) * (1 - step(.55, .8, z)))
    legs = np.maximum(near('fore', .015), near('hind', .015))
    long = long + (.018 - long) * legs * (1 - step(.36, .60, z))
    behind = near('hind', .02) * step(.42, .52, -x) * step(.38, .55, z)  # 屁股後面的褲毛
    long = long * (1 + .4 * behind)
    fr = near('head', .02) * step(.60, .72, hx)
    long = long + (.040 - .025 * step(.66, .76, hx) - long) * fr
    long = long + (.0145 / s['coat'] - long) * fr * step(.78, .84, hx)
    long = long + (.074 - long) * cheek(s, p)
    long = long * s['coat']
    long = long + (s['plume'] - long) * near('tail', .03) * step(.57, .63, -x)
    if name == 'laifu':
        long = long * (1 - .55 * belly)
    long = np.where(near('paw', .012) > .5, .014, long)
    eye = 1 - step(.0235, .0300, near_eye / s.get('eye', 1))
    if 'almond' in s:  # 黑色只留細長的眼眶和往鼻子走的眼角，其餘是毛色
        k = s['almond']
        a, (over, ok, ou, ow, ov, oh), (below, bk) = k['slant'], k['over'], k['under']
        u, v = -(hx - .79) * .55 + (ay - .064) * .83, hz - 1.209 + .25 * (hx - .79)
        u, v = u * np.cos(a) + v * np.sin(a), v * np.cos(a) - u * np.sin(a)
        col = mix(col, over, face * ok * np.exp(-((u - ou) / ow) ** 2 - ((v - ov) / oh) ** 2))
        col = mix(col, below, face * bk * np.exp(-((u - .004) / .026) ** 2 - ((v + .031) / .009) ** 2))
        col = mix(col, '#1d130e', 1 - step(.8, 1.15, np.sqrt((u / k['wide']) ** 2 + (v / .0135) ** 2)))
        col = mix(col, '#2a1b13', face * k['corner'] * step(.018, .026, -u) * (1 - step(.040, .054, -u)) * (1 - step(.0025, .0065, np.abs(v + .10 * (-u - .02)))))
    else:
        col = mix(col, '#120d0b', eye)
    noseish = 1 - step(.0, .004, part['nose'])
    col = mix(col, '#0b0a0a', noseish)
    lip = face * (1 - step(.004, .009, np.abs(hz - (1.099 - .10 * (hx - .85) + .55 * np.maximum(.80 - hx, 0) ** 1.5)))) * step(.775, .80, hx)
    col = mix(col, '#1a1210', lip * .9)
    seam = np.abs(hz - (1.099 - .10 * (hx - .85) + .55 * np.maximum(.80 - hx, 0) ** 1.5))
    long = np.where((eye > .3) | (noseish > .2) | (lip > .4) | ((seam < .013) & (fr > .5) & (hx > .76)) | (z < .012), 0, long)
    if s['muzzle'] < .9:  # 短嘴的兩隻：唇緣是黑的，旁邊的毛很短，才不會像露牙齒
        below = 1.099 - .10 * (hx - .85) + .55 * np.maximum(.80 - hx, 0) ** 1.5 - hz
        rim = face * step(.79, .82, hx) * (1 - step(.004, .011, np.abs(below - .003)))
        col = mix(col, '#2a201c', rim * .85)
        if name == 'lily':
            col = mix(col, '#5a4a42', face * .6 * (1 - noseish) * step(tip - .035, tip + .015, hx) * step(-.004, .004, np.abs(below)))
        long = np.where((seam < .026) & (fr > .5) & (hx > .79), np.minimum(long, .004), long)
    gray = col @ np.array([.3, .59, .11])
    col = gray[:, None] + (col - gray[:, None]) * (.80 if name != 'laifu' else .85)
    return np.clip(col * (1 + .13 * n2[:, None]), .002, .95), long


def flow(s, p, nrm, part, is_ear, up):
    """毛流：鼻子往後、背往尾巴、腿往下、尾巴往尾尖。"""
    near = lambda k, r=.03: (1 - step(0, r, part[k]))[:, None]
    tip = np.array([.755 + .175 * s['muzzle'] + .04 + HX, 0, 1.13 + HZ])
    d = np.tile([-1., 0, -.32], (len(p), 1))
    front = step(.28, .44, p[:, 0])[:, None] * (1 - step(.80, .95, p[:, 2]))[:, None]
    d = d * (1 - front) + np.array([-.12, 0, -1.]) * front
    d = d + (np.array([-.62, 0, -.8]) - d) * near('neck', .05)
    legs = np.maximum(near('fore', .015), near('hind', .015)) * (1 - step(.45, .66, p[:, 2]))[:, None]
    d = d + (np.array([-.3, 0, -1.]) - d) * legs
    h = p - tip; h /= np.linalg.norm(h, axis=1, keepdims=True)
    d = d + (h - d) * near('head', .03) * step(.54, .62, p[:, 0])[:, None]
    puff = cheek(s, p)[:, None]
    d = d + (np.stack([np.full(len(p), -.55), np.sign(p[:, 1]) * .75, np.full(len(p), -.30)], 1) - d) * puff * .8
    t = np.array(s['tail'])
    seg = np.argmin([np.linalg.norm(p - (a + b) / 2, axis=1) for a, b in zip(t[:-1], t[1:])], 0)
    along = (t[1:] - t[:-1])[seg]; along /= np.linalg.norm(along, axis=1, keepdims=True)
    k = near('tail', .02) * step(.57, .62, -p[:, 0])[:, None]
    d = d + (along - d) * k
    tail = k[:, 0]
    d = d - nrm * (d * nrm).sum(1, keepdims=True)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-6
    return d, tail


def build(name, voxel=.0068):
    s = DOGS[name]
    c = Clay((-1.0, -.24, -.01), (1.08, .24, 1.50), voxel)
    d = union(parts(c, s))
    v, tri, quad = c.mesh(np.maximum(d, -c.z + .002), .0)
    faces = tri.tolist() + quad.tolist()
    q = quad if len(quad) else tri
    if np.einsum('ij,ij->i', v[q[:, 0]], np.cross(v[q[:, 1]] - v[q[:, 0]], v[q[:, 2]] - v[q[:, 0]])).sum() < 0:  # 確定面朝外，毛才不會往肚子裡長
        faces = [f[::-1] for f in faces]
    col, long = coat(name, s, v, parts(Points(v), s))
    ears = []
    for g in (1, -1):
        ev, ef, tag = ear(s['ear'], g, s.get('ear_size', 1), s.get('ear_y', .074))
        ec, el = coat(name, s, ev, parts(Points(ev), s), tag[:, 0], tag[:, 1])
        ears.append((ev, ef, ec, el, tag))
    allv, allf, allc, alll, tags = [v], list(faces), [col], [long], [np.zeros((len(v), 2)) - 1]
    for ev, ef, ec, el, tag in ears:
        o = sum(map(len, allv))
        allv.append(ev); allf += [[o + i for i in f] for f in ef]; allc.append(ec); alll.append(el); tags.append(tag)
    return s, np.concatenate(allv), allf, np.concatenate(allc), np.concatenate(alll), np.concatenate(tags)


def fur(s, v, faces, col, long, tag, count, seed=1):
    r = np.random.default_rng(seed)
    t = np.array([q for f in faces for q in ([f[0], f[1], f[2]], [f[0], f[2], f[3]])[:len(f) - 2]])
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    cr = np.cross(b - a, c - a); area = np.linalg.norm(cr, axis=1) / 2
    fl = long[t].mean(1)
    weight = area * np.where(fl > .002, 1 / np.clip(fl, .012, .06) ** .75, 0)
    weight = weight * np.where(fl > .055, 1.5, 1) * np.where(fl > .09, 3.4, 1)
    pick = r.choice(len(t), count, p=weight / weight.sum())
    u, w = r.random(count), r.random(count); flip = u + w > 1; u[flip], w[flip] = 1 - u[flip], 1 - w[flip]
    k = np.stack([1 - u - w, u, w], 1)[..., None]
    vn = np.zeros_like(v)
    for i in range(3):
        np.add.at(vn, t[:, i], cr)
    vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-9
    lerp = lambda q: (q[t[pick]] * k).sum(1)
    p, n, cc, ll = lerp(v), lerp(vn), lerp(col), lerp(long[:, None])[:, 0]
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    d, tail = flow(s, p, n, parts(Points(p), s), tag[t[pick, 0], 0] >= 0, None)
    clump = np.stack([wobble(p, 60, q) for q in (11, 12, 13)], 1) * .28
    d = d + clump + r.normal(0, .16, p.shape); d -= n * (d * n).sum(1, keepdims=True); d /= np.linalg.norm(d, axis=1, keepdims=True)
    ll = ll * r.uniform(.65, 1.25, count)
    lift = np.where(tail > .5, .85, np.where(ll < .03, .50, .72)) + .22 * cheek(s, p) + r.normal(0, .12, count)
    e1 = d * np.cos(lift)[:, None] + n * np.sin(lift)[:, None]
    e2 = d * np.cos(lift * .45)[:, None] + n * np.sin(lift * .45)[:, None]
    side = np.cross(d, n) * (np.clip(ll * .05, .0011, .0026) * r.uniform(.8, 1.3, count))[:, None]
    root = p - n * .003
    mid = root + e1 * (ll * .5)[:, None]
    end = mid + (e2 + np.array([0, 0, -.18]) * (ll > .05)[:, None]) * (ll * .5)[:, None]
    verts = np.stack([root - side, root + side, mid + side * .8, mid - side * .8, end], 1).reshape(-1, 3)
    o = np.arange(count) * 5
    f3 = np.stack([o + 3, o + 2, o + 4], 1); f4 = np.stack([o, o + 1, o + 2, o + 3], 1)
    tone = (r.normal(1, .13, count) + .16 * wobble(p, 85, 21) + .08 * wobble(p, 30, 22))[:, None, None]
    shade = np.array([.50, .50, .95, .95, 1.18])[None, :, None]
    c5 = (cc[:, None] * shade * tone).reshape(-1, 3)
    own = np.cross(side, e1); own /= np.linalg.norm(own, axis=1, keepdims=True); own *= np.sign((own * n).sum(1, keepdims=True))
    soft = (n * .7 + own * .45 + r.normal(0, .10, p.shape))[:, None]
    return verts, f4, f3, np.clip(c5, .001, .98), np.repeat(soft / np.linalg.norm(soft, axis=2, keepdims=True), 5, 1).reshape(-1, 3)


def bones(s):
    """骨頭：名稱、轉軸、末端、半徑。腳掌分兩節，坐下和趴下時腳才放得平。"""
    w, tip = s['stout'], .755 + .175 * s['muzzle'] + HX
    out = [('pelvis', (-.44, 0, .80), (-.34, 0, .79), .15), ('loin', (-.28, 0, .80), (-.12, 0, .79), .145), ('ribs', (-.08, 0, .80), (.10, 0, .76), .18),
           ('chest', (.14, 0, .80), (.30, 0, .74), .20), ('neck', (.36, 0, .88), (.53, 0, 1.04), .13), ('head', (.53, 0, 1.06), (tip, 0, 1.04), .10)]
    out += [(f'ear{k}', (.615 + HX, g * s.get('ear_y', .074), 1.262 + HZ), None, 0) for k, g in (('L', 1), ('R', -1))]
    t = s['tail']
    out += [(f'tail{i}', a, b, .04) for i, (a, b) in enumerate(zip(t[:-1], t[1:]))]
    for k, g in (('L', 1), ('R', -1)):
        f, h = g * .112 * w, g * .118 * w
        out += [(f'arm{k}', (.28, g * .11 * w, .68), (.215, h, .455), .062), (f'fore{k}', (.215, h, .455), (.245, f, .16), .042), (f'wrist{k}', (.245, f, .16), (.262, f, .06), .034), (f'paw{k}', (.262, f, .055), (.31, f, .032), .036),
                (f'thigh{k}', (-.42, g * .10 * w, .66), (-.345, h, .435), .08), (f'shank{k}', (-.345, h, .435), (-.555, f, .245), .046), (f'hock{k}', (-.555, f, .245), (-.528, f, .06), .033), (f'toe{k}', (-.528, f, .055), (-.475, f, .032), .036)]
    return out


def weigh(s, p, tag, side_tag):
    """每點取影響最大的 4 根骨頭。"""
    bs = bones(s)
    w = np.zeros((len(p), len(bs)))
    for i, (name, a, b, r) in enumerate(bs):
        if b is None:
            continue
        a, d = np.array(a, float), np.subtract(b, a)
        t = np.clip((p - a) @ d / (d @ d), 0, 1)
        w[:, i] = np.exp(-(np.linalg.norm(p - a - t[:, None] * d, axis=1) - r) / .022)
        if name[-1] in 'LR':
            w[:, i] *= step(-.02, .03, p[:, 1] * (1 if name[-1] == 'L' else -1))
        if name.startswith('tail'):
            w[:, i] *= np.maximum(step(.50, .60, -p[:, 0]) * step(.74, .84, p[:, 2]), step(.98, 1.03, p[:, 2]) * step(.15, .25, -p[:, 0]))
        if name.startswith('thigh') and s.get('mother'):  # 鬆垂的肚皮不跟著大腿跑
            w[:, i] *= np.maximum(step(.25, .34, -p[:, 0]), 1 - step(.42, .47, p[:, 2]))
        if name == 'head':
            w[:, i] *= step(.44, .56, p[:, 0])
    names = [b[0] for b in bs]
    for k, g in (('L', 1), ('R', -1)):
        hit = side_tag == g
        w[hit] = 0; w[hit, names.index(f'ear{k}')] = 1
    idx = np.argsort(-w, 1)[:, :4]
    ww = np.take_along_axis(w, idx, 1); ww /= ww.sum(1, keepdims=True)
    q = np.round(ww * 255).astype(int); q[:, 0] += 255 - q.sum(1)
    return idx.astype(np.uint8), q.astype(np.uint8)


def web(path, count=46000):
    """自訂的小檔案：JSON 開頭，後面接各隻狗的陣列。"""
    import json
    head, blobs, at = {'dogs': {}}, [], 0

    def put(a):
        nonlocal at
        raw = a.tobytes(); raw += b'\0' * (-len(raw) % 4)
        blobs.append(raw); at += len(raw)
        return [at - len(raw), a.dtype.name, int(a.size)]
    i16 = lambda p: np.round(np.clip(p / 1.6, -1, 1) * 32767).astype(np.int16)
    i8 = lambda n: np.round(np.clip(n, -1, 1) * 127).astype(np.int8)
    c8 = lambda c: np.round(np.sqrt(np.clip(c, 0, 1)) * 255).astype(np.uint8)
    for name in DOGS:
        s, v, faces, col, long, tag = build(name, .0105)
        side = np.where(tag[:, 0] >= 0, np.sign(v[:, 1]), 0)
        t = np.array([q for f in faces for q in ([f[0], f[1], f[2]], [f[0], f[2], f[3]])[:len(f) - 2]])
        cr = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
        vn = np.zeros_like(v)
        for i in range(3):
            np.add.at(vn, t[:, i], cr)
        vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-9
        bi, bw = weigh(s, v, tag, side)
        fv, _, _, fc, fn = fur(s, v, faces, col, long, tag, count)
        fv, fc, fn = fv.reshape(-1, 5, 3), fc.reshape(-1, 5, 3), fn.reshape(-1, 5, 3)
        root = (fv[:, 0] + fv[:, 1]) / 2
        near_ear = np.zeros(count)
        for g in (1, -1):
            e = v[side == g]
            box = np.all((root > e.min(0) - .012) & (root < e.max(0) + .012), 1)
            c = np.where(box)[0]
            d = np.array([np.min(((e - root[i]) ** 2).sum(1)) for i in c])
            near_ear[c[d < .0085 ** 2]] = g
        fi, fw = weigh(s, root, tag, near_ear)
        tip = .755 + .175 * s['muzzle']
        lid = coat(name, s, np.array([[.775 + HX, .045, 1.250 + HZ]]), parts(Points(np.array([[.775 + HX, .045, 1.250 + HZ]])), s))[0][0]
        head['dogs'][name] = dict(size=s['size'], stout=s['stout'], bones=[dict(name=n, at=[round(float(q), 4) for q in a], to=[round(float(q), 4) for q in (b or a)]) for n, a, b, _ in bones(s)],
                                  eye=list(eye_spot(s)), lid=list(LID) if 'almond' in s else [float(q) for q in lid], almond=dict(slant=s['almond']['slant'], shells=eye_shells(name, s)) if 'almond' in s else None, iris=IRIS, nose=[tip + HX, 1.13 + HZ],
                                  skin=dict(pos=put(i16(v)), nrm=put(i8(vn)), col=put(c8(col * np.where(long > .002, .8, 1)[:, None])), bone=put(bi), weight=put(bw), index=put(t.astype(np.uint32).ravel())),
                                  fur=dict(a=put(i16(fv[:, 0])), b=put(i16(fv[:, 1])), tip=put(i16(fv[:, 4])), nrm=put(i8(fn[:, 0])), col=put(c8(fc[:, 2] / .95)), bone=put(fi), weight=put(fw)))
        print(name, '皮', len(v), '點', len(t), '面，毛', count, '根', '重量檢查', int((bw.sum(1) != 255).sum()))
    grid = os.path.join(HERE, 'dogs_grid.npz')
    if os.path.exists(grid):
        g = np.load(grid)
        head['grid'] = dict(x=float(g['x']), y=float(g['y']), cell=float(g['cell']), nx=int(g['nx']), ny=int(g['ny']), eras={k[4:]: put(g[k]) for k in g.files if k.startswith('era_')})
    raw = json.dumps(head, ensure_ascii=False).encode(); raw += b' ' * (-len(raw) % 4)
    with open(path, 'wb') as f:
        f.write(np.uint32(len(raw)).tobytes()); f.write(raw)
        for b in blobs:
            f.write(b)
    print('寫出', path, round(os.path.getsize(path) / 1e6, 2), 'MB')


def to_blender(name):
    import bpy
    s, v, faces, col, long, tag = build(name)

    def mesh(label, verts, fs, c, mat):
        me = bpy.data.meshes.new(label)
        me.from_pydata(verts.tolist(), [], fs)
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        at = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT')
        at.data.foreach_set('color', np.c_[c, np.ones(len(c))].astype(np.float32).ravel())
        me.materials.append(mat); me.update()
        return me

    def material(label, rough, spec):
        m = bpy.data.materials.get(label) or bpy.data.materials.new(label)
        m.use_nodes = True
        nt, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
        if not any(n.type == 'VERTEX_COLOR' for n in nt.nodes):
            a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'col'
            nt.links.new(a.outputs['Color'], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value, b.inputs['Specular IOR Level'].default_value = rough, spec
        if label == 'dog_fur' and not any(n.type == 'BSDF_TRANSLUCENT' for n in nt.nodes):
            t, mix, out = nt.nodes.new('ShaderNodeBsdfTranslucent'), nt.nodes.new('ShaderNodeMixShader'), nt.nodes['Material Output']
            nt.links.new(a.outputs['Color'], t.inputs['Color']); mix.inputs[0].default_value = .45
            nt.links.new(b.outputs[0], mix.inputs[1]); nt.links.new(t.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs['Surface'])
        return m
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    fv, f4, f3, fc, fn = fur(s, v, faces, col, long, tag, s['blades'])
    skin = mesh(name + '_skin', v, faces, col * np.where(long > .002, .8, 1)[:, None], material('dog_skin', .62, .3))
    hair = mesh(name + '_fur', fv, f4.tolist() + f3.tolist(), fc, material('dog_fur', .7, .22))
    hair.normals_split_custom_set_from_vertices(fn.tolist())
    objs = [skin, hair]
    tip = .755 + .175 * s['muzzle']
    ex, ey, ez, er = eye_spot(DOGS[name])
    dark = bpy.data.materials.get('dog_eye') or bpy.data.materials.new('dog_eye')
    dark.use_nodes = True
    b = dark.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value, b.inputs['Roughness'].default_value, b.inputs['Coat Weight'].default_value = (.012, .006, .004, 1), .12, .25
    for g in (1, -1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=er, location=(ex, g * ey, ez))
        o = bpy.context.object; o.data.materials.append(dark); o.parent = root
        o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
        if 'almond' in s:
            almond_eye(name, s, g, o)
    for me in objs:
        o = bpy.data.objects.new(me.name, me); o.parent = root
        bpy.context.scene.collection.objects.link(o)
    root.scale = [s['size']] * 3
    print('DOG', name, '面', len(faces), '毛', len(f4), flush=True)
    return root


def eye_shells(name, s):
    """眼皮：每片是半顆球殼（往上或往下、離正中央的角度、半徑、顏色）。黑邊在裡、毛色在外。"""
    ex, ey, ez, er = eye_spot(s)
    out = []
    for up, a, lid in zip((1, -1), s['almond']['open'], s['almond']['lid']):
        p = np.array([[ex + .030, ey + .012, ez + up * .042]])
        fur_col = coat(name, s, p, parts(Points(p), s))[0][0]
        out += [dict(up=up, a=a, r=1.055, col=list(LID)), dict(up=up, a=a + .15, r=1.08, col=[float(q) for q in (hexc(lid) * .7 if isinstance(lid, str) else fur_col * lid)])]
    return out


def almond_eye(name, s, g, eye):
    """深咖啡色眼珠，加上斜斜的上下眼皮。"""
    import bpy
    from mathutils import Vector
    ex, ey, ez, er = eye_spot(s)
    look, side, sl = Vector((math.cos(.50), g * math.sin(.50), 0)), Vector((-math.sin(.50), g * math.cos(.50), 0)), s['almond']['slant']
    top = math.cos(sl) * Vector((0, 0, 1)) - math.sin(sl) * side

    def plain(key, color, rough):
        m = bpy.data.materials.get(key) or bpy.data.materials.new(key)
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value, b.inputs['Roughness'].default_value = (*color, 1), rough
        return m
    for i, (edge, r, color) in enumerate(((.92, 1.012, IRIS), (.50, 1.022, (.006, .003, .002)))):
        cap(eye.parent, (ex, g * ey, ez), er * r, (look + Vector((0, 0, .10))).normalized(), edge, plain(f'dog_iris{i}', color, .10))
    for i, q in enumerate(eye_shells(name, s)):
        cap(eye.parent, (ex, g * ey, ez), er * q['r'], -math.sin(q['a']) * look + math.cos(q['a']) * q['up'] * top, math.pi / 2, plain(f'{name}_lid{i}', q['col'], .8))


def cap(root, at, r, axis, edge, mat):
    """球面上以 axis 為中心、張角 edge 的一塊。"""
    import bpy
    q = axis.to_track_quat('Z', 'Y')
    from mathutils import Vector
    v, f, nr, ns = [Vector((0, 0, r))], [], 10, 32
    for i in range(1, nr + 1):
        t = edge * i / nr
        v += [Vector((math.sin(t) * math.cos(p) * r, math.sin(t) * math.sin(p) * r, math.cos(t) * r)) for p in (2 * math.pi * k / ns for k in range(ns))]
    for k in range(ns):
        f.append((0, 1 + k, 1 + (k + 1) % ns))
        f += [(1 + (i - 1) * ns + k, 1 + i * ns + k, 1 + i * ns + (k + 1) % ns, 1 + (i - 1) * ns + (k + 1) % ns) for i in range(1, nr)]
    me = bpy.data.meshes.new('cap'); me.from_pydata([q @ p + Vector(at) for p in v], [], f); me.materials.append(mat)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    o = bpy.data.objects.new('cap', me); o.parent = root
    bpy.context.scene.collection.objects.link(o)


def preview(out, names, views):
    import bpy
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = 'CPU', int(os.environ.get('SPP', 20)), True
    sc.render.threads_mode, sc.render.threads = 'FIXED', 7
    sc.view_settings.view_transform, sc.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value, w.node_tree.nodes['Background'].inputs[1].default_value = (.72, .82, 1, 1), .75
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy, sun.data.angle, sun.data.color = 3.2, .06, (1, .93, .82)
    sun.rotation_euler = (math.radians(48), 0, math.radians(38)); sc.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=30)
    g = bpy.data.materials.new('floor'); g.use_nodes = True
    g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.16, .16, .17, 1); g.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9
    bpy.context.object.data.materials.append(g)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.clip_start = .01
    sc.render.resolution_x = int(os.environ.get('W', 640)); sc.render.resolution_y = sc.render.resolution_x * 3 // 4
    spots = {'q': ((2.35, -2.1, 1.55), (.08, 0, .66), 50), 'side': ((.05, -3.5, .85), (.05, 0, .68), 55), 'face': ((1.95, -.62, 1.36), (.72, 0, 1.17), 62), 'back': ((-2.3, 1.9, 1.75), (-.05, 0, .7), 50), 'top': ((1.75, .62, 2.25), (.70, 0, 1.10), 75), 'eye': ((1.5, .75, 1.32), (.71, .03, 1.12), 120), 'front': ((2.6, 0, 1.25), (.6, 0, 1.0), 70)}
    for n in names:
        root = to_blender(n)
        k = DOGS[n]['size']
        for view in views:
            a, b, lens = spots[view]
            cam.location = Vector(a) * k; cam.data.lens = lens
            cam.rotation_euler = (Vector(b) * k - cam.location).to_track_quat('-Z', 'Y').to_euler()
            sc.render.filepath = os.path.join(out, f'{n}_{view}.png')
            bpy.ops.render.render(write_still=True)
        for o in list(root.children) + [root]:
            bpy.data.objects.remove(o)


if __name__ == '__main__':
    if sys.argv[1:2] == ['web']:
        web(os.path.join(HERE, '../web/public/model/dogs.bin'))
        sys.exit()
    a = sys.argv[sys.argv.index('--') + 1:]
    names = [n for n in a[1:] if n in DOGS] or list(DOGS)
    preview(a[0], names, [v for v in a[1:] if v not in DOGS] or ['q', 'side', 'face'])
