"""路人：MakeHuman 的 CC0 人體、衣服、頭髮 → 每人一張合併貼圖＋帶骨架權重的網格＋動作表。
用法：Blender -b --python people.py → ride_web/public/people/"""
import glob
import gzip
import json
import math
import os
import re
import subprocess
import sys

import bpy
import numpy as np
from mathutils import kdtree

HERE = os.path.dirname(os.path.abspath(__file__))
MH = os.path.join(HERE, '..', 'cc0', 'mh')
DATA = os.path.join(MH, 'base', 'r', 'src', 'mpfb', 'data')
OUT = os.path.join(HERE, '..', 'ride_web', 'public', 'people')
N = 1024
BONES = ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'head', 'clavicle_l', 'upperarm_l', 'lowerarm_l', 'hand_l', 'clavicle_r', 'upperarm_r', 'lowerarm_r', 'hand_r',
         'thigh_l', 'calf_l', 'foot_l', 'ball_l', 'thigh_r', 'calf_r', 'foot_r', 'ball_r']
SYS = 'makehuman_system_assets'
# 名字, 性別, 年紀, 體重, 身高縮放, 膚色, 衣服（可多件）, 鞋, 頭髮, 髮色, 衣服染色
CAST = [
    ('m1', 'male', 'young', 'average', 1.045, 'young_asian_male', ['male_casualsuit06'], 'shoes01', 'short01', (.05, .042, .04), 1),
    ('f1', 'female', 'young', 'average', 1.075, 'young_asian_female', ['female_casualsuit01'], 'shoes04', 'ponytail01', (.05, .038, .032), 1),
    ('m2', 'male', 'young', 'average', 1.04, 'young_asian_male', ['male_casualsuit02'], 'shoes02', 'short02', (.045, .04, .04), 1),
    ('f2', 'female', 'young', 'average', 1.09, 'young_asian_female', ['female_casualsuit02'], 'shoes05', 'long01', (.06, .04, .03), 1),
    ('m3', 'male', 'old', 'average', 1.055, 'middleage_asian_male', ['male_casualsuit04'], 'shoes06', 'short04', (.10, .095, .09), 1),
    ('f3', 'female', 'old', 'max', 1.075, 'middleage_asian_female', ['toigo_basic_tucked_t-shirt', 'toigo_wool_pants'], 'shoes02', 'bob02', (.07, .05, .04), 1),
    ('m4', 'male', 'old', 'average', 1.05, 'old_asian_male', ['namuhekam_male_polo_shirt', 'toigo_wool_pants'], 'shoes05', 'short04', (.42, .41, .40), 1),
    ('f4', 'female', 'old', 'average', 1.06, 'old_asian_female', ['toigo_fisherman_sweater', 'toigo_wool_pants'], 'shoes06', 'afro01', (.36, .35, .34), 1),
    ('m5', 'male', 'young', 'max', 1.05, 'middleage_asian_male', ['male_casualsuit03'], 'shoes04', 'short04', (.045, .04, .038), 1),
    ('f5', 'female', 'young', 'average', 1.07, 'young_asian_female', ['female_elegantsuit01'], 'shoes05', 'bob01', (.05, .04, .035), 1),
    ('m6', 'male', 'young', 'average', 1.035, 'young_asian_male', ['male_worksuit01'], 'shoes06', 'short01', (.05, .045, .04), 1),
    ('f6', 'female', 'young', 'average', 1.06, 'young_asian_female', ['toigo_basic_tucked_t-shirt', 'toigo_wool_pants'], 'shoes01', 'ponytail01', (.045, .035, .03), 1),
    ('m7', 'male', 'child', 'average', 1.0, 'young_asian_male', ['male_casualsuit05'], 'shoes01', 'short02', (.045, .04, .04), 1),
    ('rider', 'male', 'young', 'average', 1.04, 'young_asian_male', ['toigo_fisherman_sweater', 'toigo_wool_pants'], 'shoes01', 'short03', (.05, .045, .04), 0),
]


def obj(path):
    v, vt, f, ft, group, fg = [], [], [], [], '', []
    for ln in open(path, errors='ignore'):
        a = ln.split()
        if not a:
            continue
        if a[0] == 'v':
            v.append([float(x) for x in a[1:4]])
        elif a[0] == 'vt':
            vt.append([float(x) for x in a[1:3]])
        elif a[0] == 'g':
            group = a[1] if len(a) > 1 else ''
        elif a[0] == 'f':
            c = [q.split('/') for q in a[1:]]
            f.append([int(q[0]) - 1 for q in c]); ft.append([int(q[1]) - 1 if len(q) > 1 and q[1] else 0 for q in c]); fg.append(group)
    return np.array(v), np.array(vt or [[0, 0]]), f, ft, fg


BASE = obj(os.path.join(DATA, '3dobjs', 'base.obj'))
RIG = json.load(open(os.path.join(DATA, 'rigs/standard/rig.game_engine.json')))
RIG = RIG.get('bones', RIG)
WEI = json.load(open(os.path.join(DATA, 'rigs/standard/weights.game_engine.json')))['weights']


def target(name):
    d = np.zeros_like(BASE[0])
    for ln in gzip.open(os.path.join(DATA, 'targets', 'macrodetails', name + '.target.gz'), 'rt'):
        a = ln.split()
        if len(a) == 4 and a[0] != '#':
            d[int(a[0])] += [float(x) for x in a[1:]]
    return d


def find(kind, name):
    return glob.glob(os.path.join(MH, '*', 'x', kind, name, name + '.mhclo'))[0]


def clothes(path, body):
    """把衣服貼到這個人的身體上 → 頂點、uv、面、貼圖、要藏的身體頂點、三個參考點和比例。"""
    d, sc, rows, hide, mode = os.path.dirname(path), {}, [], set(), ''
    info = {}
    for ln in open(path, errors='ignore'):
        a = ln.split()
        if not a or a[0] == '#':
            continue
        if a[0] in ('x_scale', 'y_scale', 'z_scale'):
            i, j, q = int(a[1]), int(a[2]), float(a[3]); k = 'xyz'.index(a[0][0])
            sc[k] = abs(body[i][k] - body[j][k]) / q
        elif a[0] in ('obj_file', 'material'):
            info[a[0]] = ' '.join(a[1:])
        elif a[0] == 'verts':
            mode = 'v'
        elif a[0] == 'delete_verts':
            mode = 'd'
        elif mode == 'v' and re.match(r'^-?\d', a[0]):
            if len(a) == 1:
                rows.append([int(a[0])] * 3 + [1, 0, 0, 0, 0, 0])
            else:
                rows.append([int(q) for q in a[:3]] + [float(q) for q in a[3:9]])
        elif mode == 'd':
            t = ln.replace('-', ' - ').split(); i = 0
            while i < len(t):
                if i + 2 < len(t) and t[i + 1] == '-':
                    hide.update(range(int(t[i]), int(t[i + 2]) + 1)); i += 3
                else:
                    hide.add(int(t[i])); i += 1
    r = np.array(rows, float); ref, w, off = r[:, :3].astype(int), r[:, 3:6], r[:, 6:]
    v = (body[ref] * w[:, :, None]).sum(1) + off * [sc.get(k, 1) for k in range(3)]
    _, vt, f, ft, _ = obj(os.path.join(d, info['obj_file']))
    tex = {}
    m = os.path.join(d, info.get('material', ''))
    if os.path.isfile(m):
        for ln in open(m, errors='ignore'):
            a = ln.split()
            if len(a) > 1 and a[0] in ('diffuseTexture', 'normalmapTexture', 'aomapTexture'):
                p = os.path.join(d, ' '.join(a[1:]))
                if os.path.isfile(p):
                    tex[a[0][:-7]] = p
    return v, vt, f, ft, tex, hide, ref, w


def image(path, w, h, crop=(0, 0, 1, 1)):
    im = bpy.data.images.load(path, check_existing=False)
    im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a)
    a = a.reshape(im.size[1], im.size[0], 4)[::-1]
    H, W = a.shape[:2]
    a = a[int(crop[1] * H):max(int(crop[3] * H), int(crop[1] * H) + 1), int(crop[0] * W):max(int(crop[2] * W), int(crop[0] * W) + 1)]
    bpy.data.images.remove(im)
    H, W = a.shape[:2]
    # 面積平均縮小（先乘透明度，邊緣才不會帶白邊）
    pre = a.copy(); pre[..., :3] *= pre[..., 3:]
    c = np.zeros((H + 1, W + 1, 4)); c[1:, 1:] = pre.cumsum(0).cumsum(1)
    y, x = np.linspace(0, H, h + 1), np.linspace(0, W, w + 1)
    if H >= h and W >= w:
        yi, xi = y.round().astype(int), x.round().astype(int)
        s = c[yi[1:]][:, xi[1:]] - c[yi[:-1]][:, xi[1:]] - c[yi[1:]][:, xi[:-1]] + c[yi[:-1]][:, xi[:-1]]
        s /= (np.diff(yi)[:, None] * np.diff(xi)[None])[..., None]
    else:
        s = pre[(np.arange(h) * H // h)][:, (np.arange(w) * W // w)]
    s[..., :3] /= np.maximum(s[..., 3:], 1e-3)
    return s


def joints(v):
    groups = {}
    for f, g in zip(BASE[2], BASE[4]):
        if g.startswith('joint-'):
            groups.setdefault(g, set()).update(f)

    def at(e):
        if e['strategy'] == 'CUBE':
            return v[list(groups[e['cube_name']])].mean(0)
        if e['strategy'] == 'VERTEX':
            return v[e['vertex_index']]
        return v[e['vertex_indices']].mean(0)
    return {n: (at(b['head']), at(b['tail'])) for n, b in RIG.items() if n != 'Root'}


def weights():
    W = np.zeros((len(BASE[0]), len(BONES)))
    fing = {}
    for n, l in WEI.items():
        if n in BONES:
            t = BONES.index(n)
        elif n != 'Root':
            t = BONES.index('hand_' + n[-1])
            fing[n] = l
        else:
            continue
        for i, w in l:
            W[i, t] += w
    s = W.sum(1); W[s == 0, 0] = 1
    return W / np.maximum(W.sum(1), 1e-9)[:, None], fing


W0, FING = weights()


def turn(axis, a):
    x, y, z = np.asarray(axis, float) / np.linalg.norm(axis); c, s = math.cos(a), math.sin(a)
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s], [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s], [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def aim(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); c = np.cross(a, b); s = np.linalg.norm(c)
    return np.eye(3) if s < 1e-7 else turn(c, math.atan2(s, a @ b))


def curl(v, J, amount):
    """手指彎起來（放鬆 .5、握把 1.3 左右），直接改靜止姿勢。"""
    out = v.copy()
    for s in 'lr':
        k0, k1 = J[f'index_01_{s}'][0], J[f'pinky_01_{s}'][0]
        across = k1 - k0
        palm = np.cross(across, J[f'middle_01_{s}'][1] - J[f'middle_01_{s}'][0]) * (1 if s == 'l' else -1)
        wrist = J[f'hand_{s}'][0]
        for f in ('index', 'middle', 'ring', 'pinky', 'thumb'):
            R, H = np.eye(3), None
            acc = np.zeros((len(v), 3)); tot = np.zeros(len(v))
            for i in (1, 2, 3):
                n = f'{f}_0{i}_{s}'; h, t = J[n]
                ax = across if f != 'thumb' else np.cross(t - h, wrist - k1 + (k0 - k1))
                a = amount * (.55 if i == 1 else .95 if i == 2 else .7) * (1 if f != 'thumb' else .35)
                r = turn(ax, a if s == 'l' else -a)
                # 方向：往手心彎；用手心法向檢查
                tip = r @ (t - h)
                if f != 'thumb' and tip @ palm < (t - h) @ palm:
                    r = turn(ax, -a if s == 'l' else a)
                if f == 'thumb' and amount > 1:   # 握把：拇指從下面繞過去扣住，不要翹著
                    u = lambda q: q / np.linalg.norm(q)
                    down, out_, side = u(palm), u(J[f'middle_01_{s}'][1] - J[f'middle_01_{s}'][0]), -u(across)
                    want = u({1: down * .55 + out_ * .75 + side * .45, 2: down * .55 + out_ * .85 + side * .05, 3: down * .1 + out_ * .95 - side * .35}[i])
                    now = u(R @ (t - h)); axis = np.cross(now, want)
                    r = R.T @ turn(axis, float(np.arccos(np.clip(now @ want, -1, 1)))) @ R
                head = h if H is None else R @ (h - H[0]) + H[1]
                R = R @ r if H is not None else r
                H = (h, head)
                for j, w in FING.get(n, []):
                    acc[j] += w * (R @ (v[j] - h) + head); tot[j] += w
            m = tot > 1e-4
            rest = np.clip(1 - tot, 0, 1)
            out[m] = out[m] * rest[m, None] + acc[m]
    return out


def decimate(v, uv, f, ratio):
    """→ 三角形的頂點索引、角落 uv。"""
    me = bpy.data.meshes.new('p'); me.from_pydata([tuple(p) for p in v], [], f)
    u = me.uv_layers.new(name='uv'); u.data.foreach_set('uv', np.concatenate(uv).ravel().astype(np.float32))
    ob = bpy.data.objects.new('p', me); bpy.context.scene.collection.objects.link(ob)
    if ratio < .98:
        m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = ratio; m.use_symmetry = False
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = bpy.data.meshes.new_from_object(ev)
    q.calc_loop_triangles(); nt = len(q.loop_triangles)
    vi, li = np.empty(nt * 3, np.int32), np.empty(nt * 3, np.int32)
    q.loop_triangles.foreach_get('vertices', vi); q.loop_triangles.foreach_get('loops', li)
    co = np.empty(len(q.vertices) * 3, np.float32); q.vertices.foreach_get('co', co)
    uu = np.empty(len(q.loops) * 2, np.float32); q.uv_layers[0].data.foreach_get('uv', uu)
    bpy.data.objects.remove(ob)
    return co.reshape(-1, 3), vi.reshape(-1, 3), uu.reshape(-1, 2)[li].reshape(-1, 3, 2)


def plain(c):
    """把衣服上的圖案（橘色人形和外圈）抹掉，換成周圍布料的顏色。"""
    c = c.copy(); mark = (c[..., 0] > .45) & (c[..., 0] > c[..., 2] * 1.55) & (c[..., 1] < c[..., 0] * .78)
    todo = [(y, x) for y in range(0, len(c) - 15, 8) for x in range(0, len(c) - 15, 8) if mark[y:y + 16, x:x + 16].mean() > .10]
    seen = set()
    for a in todo:
        if a in seen:
            continue
        grp, st = [], [a]; seen.add(a)
        while st:
            y, x = st.pop(); grp.append((y, x))
            for b in todo:
                if b not in seen and abs(b[0] - y) <= 16 and abs(b[1] - x) <= 16:
                    seen.add(b); st.append(b)
        g = np.array(grp); y0, x0 = g.min(0); y1, x1 = g.max(0) + 16; h, w = y1 - y0, x1 - x0
        if h > 150 or w > 150 or max(h, w) > 3.2 * min(h, w):   # 長條的是車縫線，留著
            continue
        k = int(max(h, w) * (.62 if max(h, w) > 45 else 1.6)); y0, x0, y1, x1 = max(y0 - k, 1), max(x0 - k, 1), min(y1 + k, len(c) - 1), min(x1 + k, len(c) - 1)
        yy, xx = np.mgrid[y0:y1, x0:x1]
        rim = np.concatenate([c[y0, x0:x1], c[y1, x0:x1], c[y0:y1, x0], c[y0:y1, x1]]); base = np.median(rim, 0)
        soft = np.clip(np.minimum.reduce([yy - y0, y1 - 1 - yy, xx - x0, x1 - 1 - xx]) / 14, 0, 1)[..., None]
        c[y0:y1, x0:x1] = c[y0:y1, x0:x1] * (1 - soft) + base * soft
    return c


RECT = {'face': (0, 0, 512, 512), 'arms': (0, 512, 256, 256), 'eyes': (256, 512, 128, 128), 'brow': (384, 512, 128, 128), 'hair': (0, 768, 512, 256), 'shoes': (256, 640, 256, 128), 'c0': (512, 0, 512, 512), 'c1': (512, 512, 512, 512)}


def puff(v, f):
    n = np.zeros_like(v)
    for q in f:
        c = np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])
        n[q] += c
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def person(spec):
    name, sex, age, fat, size, skin, wear, shoes, hair, tone, tint = spec
    v = BASE[0].copy()
    v += target(f'asian-{sex}-{age}') + target(f'universal-{sex}-{age}-averagemuscle-{fat}weight') * (1 if fat == 'average' else .55)
    if fat != 'average':
        v += target(f'universal-{sex}-{age}-averagemuscle-averageweight') * .45
    J0 = joints(v)
    col, nor = np.zeros((N, N, 4), np.float32), np.zeros((N, N, 4), np.float32); nor[:] = (.5, .5, 1, 1)
    parts, hidden = [], set()

    def pack(slot, vt, ft, tex, tone=None, crop=(0, 0, 1, 1), only=None):
        x, y, w, h = RECT[slot]
        c = image(tex['diffuse'], w, h, crop) if 'diffuse' in tex else np.tile([.6, .6, .6, 1.], (h, w, 1))
        if 'aomap' in tex:
            c[..., :3] *= .35 + .65 * image(tex['aomap'], w, h, crop)[..., :1]
        if tone is not None:
            g = c[..., :3].mean(2, keepdims=True); m = max(float(g[c[..., 3] > .5].mean()), .02)
            c[..., :3] = np.clip(np.sqrt(np.array(tone)) * (g / m) ** 1.0, 0, 1)
        if slot not in ('hair', 'brow', 'eyes'):
            c[..., 3] = 1
        if slot == 'c0' and 'suit' in tex['diffuse']:
            c[..., :3] = plain(c[..., :3])
        col[y:y + h, x:x + w] = c
        if 'normalmap' in tex and slot != 'hair':
            nor[y:y + h, x:x + w] = image(tex['normalmap'], w, h, crop); nor[y:y + h, x:x + w, 3] = 1
        out = []
        for q in ft:
            u = vt[q].copy(); u -= np.floor(u.mean(0))
            u = np.stack([(u[:, 0] - crop[0]) / (crop[2] - crop[0]), ((1 - u[:, 1]) - crop[1]) / (crop[3] - crop[1])], 1)
            pad = 1.5
            out.append(np.stack([x + np.clip(u[:, 0] * w, pad, w - pad), y + np.clip(u[:, 1] * h, pad, h - pad)], 1) / N)
        return out

    jobs = [(f'c{i}', find('clothes', n), None, 1) for i, n in enumerate(wear)] + [('shoes', find('clothes', shoes), None, 2), ('hair', find('hair', hair), tone, 3),
            ('eyes', find('eyes', 'low-poly'), None, 0), ('brow', find('eyebrows', 'eyebrow003' if sex == 'male' else 'eyebrow010'), tone, 3)]
    grip = 1.25 if name == 'rider' else .45
    bent = curl(v, J0, grip)
    for slot, path, tn, kind in jobs:
        q = clothes(path, v)
        if slot == 'eyes' and 'diffuse' not in q[4]:
            q[4]['diffuse'] = next(iter(glob.glob(os.path.join(MH, SYS, 'x', 'eyes', 'materials', '*brown*.png')) + glob.glob(os.path.join(MH, SYS, 'x', 'eyes', '*', '*brown*.png'))))
        if slot not in ('eyes', 'brow', 'hair'):
            hidden |= q[5]
        if slot == 'c0' and len(wear) > 1:   # 上衣蓋在褲子外面
            q = (q[0] + puff(q[0], q[2]) * (.10 if 'polo' in wear[0] or 'sweater' in wear[0] else .03), *q[1:])
        w = (W0[q[6]] * np.clip(q[7], 0, 1)[:, :, None]).sum(1); w /= np.maximum(w.sum(1), 1e-9)[:, None]
        parts.append([slot, q[0], pack(slot, q[1], q[3], q[4], tn), q[2], w, kind])
    # 皮膚：臉一格、手臂一格
    path = glob.glob(os.path.join(MH, '*', 'x', 'skins', skin, '*.mhmat'))[0]
    tx = next(' '.join(a.split()[1:]) for a in open(path) if a.startswith('diffuseTexture'))
    tex = dict(diffuse=os.path.join(os.path.dirname(path), tx))
    head = W0[:, [BONES.index('head'), BONES.index('neck_01')]].sum(1)
    faces = [(f, t) for f, t, g in zip(BASE[2], BASE[3], BASE[4]) if g == 'body' and not all(i in hidden for i in f)]
    for slot, pick in (('face', lambda f: head[f].mean() > .35), ('arms', lambda f: head[f].mean() <= .35)):
        sel = [(f, t) for f, t in faces if pick(f)]
        if not sel:
            continue
        uv = np.concatenate([BASE[1][t] for _, t in sel]); lo, hi = uv.min(0), uv.max(0)
        crop = (max(lo[0], 0), max(1 - hi[1], 0), min(hi[0], 1), min(1 - lo[1], 1))
        parts.append([slot, bent, pack(slot, BASE[1], [t for _, t in sel], tex, None, crop), [f for f, _ in sel], W0, 0])
    if name == 'rider':
        parts = [p for p in parts if p[0] != 'hair']
        hv = v[np.unique(np.concatenate([np.array(f) for f, _ in faces if W0[f, BONES.index('head')].mean() > .9]))]
        lo, hi = hv.min(0), hv.max(0); mid, rad = (lo + hi) / 2, (hi - lo) / 2
        mid[1] = hi[1] - rad[2] * .93; rad = np.array([rad[0] * 1.13, rad[2] * 1.03, rad[2] * 1.12])
        hp, hf, ht = [], [], []
        A, B = 28, 12
        for shell, (g, flip) in enumerate(((1.0, False), (.93, True))):
            for i in range(B + 1):
                for j in range(A):
                    th = i / B * (1.72 + .22 * math.cos(math.pi + 2 * math.pi * j / A)); ph = 2 * math.pi * j / A
                    hp.append(mid + rad * g * [math.sin(th) * math.sin(ph), math.cos(th), math.sin(th) * math.cos(ph)])
            for i in range(B):
                for j in range(A):
                    q = [shell * (B + 1) * A + n for n in (i * A + j, (i + 1) * A + j, (i + 1) * A + (j + 1) % A, i * A + (j + 1) % A)]
                    hf.append(q[::-1] if flip else q); ht.append(np.tile([.24, .87], (4, 1)))
        o = (B + 1) * A
        for j in range(A):
            a, b = B * A + j, B * A + (j + 1) % A
            hf.append([a, a + o, b + o, b]); ht.append(np.tile([.24, .87], (4, 1)))
        x, y, w, h = RECT['hair']; col[y:y + h, x:x + w] = (.93, .93, .92, 1)
        wt = np.zeros((len(hp), len(BONES))); wt[:, BONES.index('head')] = 1
        parts.append(['hair', np.array(hp), ht, hf, wt, 4])
    k = .1 * size
    foot = min(p[1][np.unique(np.concatenate([np.array(q) for q in p[3]]))][:, 1].min() for p in parts)
    J = {b: ((J0[b][0] - [0, foot, 0]) * k, (J0[b][1] - [0, foot, 0]) * k) for b in BONES}
    lods = []
    for budget in ((14000, 3600, 900) if name != 'rider' else (22000, 5000)):
        share = {'face': .26, 'arms': .16, 'hair': .16, 'eyes': .03, 'brow': .02, 'shoes': .08, 'c0': .3 if len(wear) == 1 else .17, 'c1': .14}
        P, NR, UV, WW, KD = [], [], [], [], []
        for slot, pv, uv, f, w, kind in parts:
            if budget < 1000 and slot in ('eyes', 'brow'):
                continue
            used = np.unique(np.concatenate([np.array(q) for q in f])); re_i = -np.ones(len(pv), int); re_i[used] = np.arange(len(used))
            co = (pv[used] - [0, foot, 0]) * k; ff = [tuple(re_i[q]) for q in f]
            nt = sum(len(q) - 2 for q in f)
            full = decimate(co, uv, ff, 1.0)
            low = decimate(co, uv, ff, min(1, budget * share[slot] / nt))
            # 平滑法向和權重都從原始細版取，減面後才不會破
            n = np.zeros_like(full[0]); a = full[0][full[1]]; c = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
            for i in range(3):
                np.add.at(n, full[1][:, i], c)
            # 接縫處（同位置不同頂點）法向合併
            key = np.unique(np.round(full[0] * 5000).astype(int), axis=0, return_inverse=True)[1].ravel()
            if slot != 'hair':
                m = np.zeros((key.max() + 1, 3)); np.add.at(m, key, n); n = m[key]
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
            t = kdtree.KDTree(len(full[0]))
            for i, p in enumerate(full[0]):
                t.insert(p, i)
            t.balance()
            near = np.array([t.find(p)[1] for p in low[0]])
            P.append(low[0][low[1]].reshape(-1, 3)); NR.append(n[near][low[1]].reshape(-1, 3)); UV.append(low[2].reshape(-1, 2)); WW.append(w[used][near][low[1]].reshape(-1, len(BONES))); KD.append(np.full(len(low[1]) * 3, kind))
        lods.append([np.concatenate(q) for q in (P, NR, UV, WW, KD)])
    grips = {s: [((J0[f'{f}_01_{s}'][0] - [0, foot, 0]) * k).tolist() for f in ('index', 'middle', 'pinky')] for s in 'lr'}
    return dict(name=name, J=J, lods=lods, col=col, nor=nor, tint=tint, grips=grips)


# ---- 動作 ----
G = lambda t, a: np.interp((t % 1) * 100, np.linspace(0, 100, len(a)), a)
HIP = [30, 25, 15, 4, -6, -10, -4, 14, 28, 33, 30]
KNEE = [5, 17, 16, 8, 4, 10, 34, 60, 54, 20, 5]
ANK = [0, -5, 4, 8, 11, 4, -17, -7, 1, 1, 0]
PARENT = {'spine_01': 'pelvis', 'spine_02': 'spine_01', 'spine_03': 'spine_02', 'neck_01': 'spine_03', 'head': 'neck_01'}
for s in 'lr':
    PARENT.update({f'clavicle_{s}': 'spine_03', f'upperarm_{s}': f'clavicle_{s}', f'lowerarm_{s}': f'upperarm_{s}', f'hand_{s}': f'lowerarm_{s}', f'thigh_{s}': 'pelvis', f'calf_{s}': f'thigh_{s}', f'foot_{s}': f'calf_{s}', f'ball_{s}': f'foot_{s}'})
D = math.pi / 180
RX, RY, RZ = (lambda a: turn((1, 0, 0), a * D)), (lambda a: turn((0, 1, 0), a * D)), (lambda a: turn((0, 0, 1), a * D))


def solve(J, R, root=(0, 0, 0)):
    """R：每根骨頭的整體旋轉 → 每根骨頭 3×4 矩陣。"""
    H, M = {}, []
    for b in BONES:
        h = J[b][0]
        if b == 'pelvis':
            H[b] = h + np.array(root)
        else:
            p = PARENT[b]; H[b] = R[p] @ (h - J[p][0]) + H[p]
        M.append(np.concatenate([R[b], (H[b] - R[b] @ h)[:, None]], 1))
    return np.array(M), H


def arm(J, R, s, up, low, spin=0):
    a = J[f'lowerarm_{s}'][0] - J[f'upperarm_{s}'][0]; b = J[f'hand_{s}'][0] - J[f'lowerarm_{s}'][0]
    R[f'upperarm_{s}'] = aim(a, np.array(up, float)); R[f'lowerarm_{s}'] = aim(b, np.array(low, float)); R[f'hand_{s}'] = turn(low, spin * D) @ R[f'lowerarm_{s}']


def frame(J, clip, t):
    R = {}
    if clip == 'walk':
        yaw = 5 * math.cos(2 * math.pi * t)
        R['pelvis'] = RY(yaw) @ RZ(3 * math.sin(2 * math.pi * t)) @ RX(3)
        for i, b in enumerate(('spine_01', 'spine_02', 'spine_03')):
            R[b] = RY(yaw * (.4 - .55 * i)) @ RX(3.5)
        R['neck_01'] = RX(4); R['head'] = RX(1)
        for s, o, g in (('l', 0, 1), ('r', .5, -1)):
            h, k, a = G(t + o, HIP) * .82, G(t + o, KNEE) * .92, G(t + o, ANK)
            R[f'thigh_{s}'] = RX(-h) @ RZ(-1.5 * g); R[f'calf_{s}'] = RX(-h + k) @ RZ(-1 * g); R[f'foot_{s}'] = RX(-h + k - a) @ RY(5 * g)
            toe = max(0, G(t + o, [0, 0, 0, 0, 8, 24, 20, 0, 0, 0, 0])); R[f'ball_{s}'] = RX(-h + k - a - toe) @ RY(5 * g)
            w = -G(t + o, HIP) * .75 + 6
            R[f'clavicle_{s}'] = R['spine_03']
            arm(J, R, s, RX(-w) @ [.20 * g, -1, 0], RX(-w - 14 - max(0, w) * .4) @ [.12 * g, -1, 0])
    else:
        b = math.sin(2 * math.pi * t); lean = 2.2 * b
        R['pelvis'] = RZ(3 + lean * .5); R['spine_01'] = RZ(1); R['spine_02'] = RZ(-1.5) @ RX(1 + .6 * b); R['spine_03'] = RZ(-2) @ RX(2 + b)
        look = (18 if clip == 'phone' else 0); R['neck_01'] = RX(look * .6) @ RY(6 * b); R['head'] = RX(look * 1.5) @ RY((3 if look else 16) * b)
        for s, g in (('l', 1), ('r', -1)):
            R[f'clavicle_{s}'] = R['spine_03']
            bend = 9 if s == 'r' else 1
            R[f'thigh_{s}'] = RX(-bend) @ RZ(2.2 * g); R[f'calf_{s}'] = RX(bend) @ RZ(1.5 * g); R[f'foot_{s}'] = RY(12 * g); R[f'ball_{s}'] = RY(12 * g)
            if clip == 'phone' and s == 'r':
                arm(J, R, s, [-.18, -1, .22], [.42, .62, .85], 60)
            else:
                arm(J, R, s, [.19 * g, -1, -.02 + .02 * b], [.10 * g, -1, .12 + .03 * b])
    return R


def basis(f, d):
    z = f / np.linalg.norm(f); y = d - z * (d @ z); y /= np.linalg.norm(y)
    return np.stack([np.cross(y, z), y, z], 1)


def ride_pose(J, grips, seat, hand, foot):
    """騎機車：手和腳用兩段連桿去搆。"""
    R = {b: np.eye(3) for b in BONES}
    for b, a in (('pelvis', -6), ('spine_01', 4), ('spine_02', 9), ('spine_03', 12), ('neck_01', 8), ('head', 3)):
        R[b] = RX(a)
    for s in 'lr':
        R[f'clavicle_{s}'] = RX(12)
    root = np.array(seat) - J['pelvis'][0]
    _, H = solve(J, R, root)

    def two(a, m, e, target, pole):
        l1, l2 = np.linalg.norm(J[m][0] - J[a][0]), np.linalg.norm(J[e][0] - J[m][0])
        d = target - H[a]; L = min(np.linalg.norm(d), (l1 + l2) * .995); d /= np.linalg.norm(d)
        x = (l1 ** 2 - l2 ** 2 + L * L) / (2 * L); y = math.sqrt(max(0, l1 ** 2 - x * x))
        p = np.array(pole, float); p -= d * (p @ d); p /= np.linalg.norm(p)
        mid = H[a] + d * x + p * y; end = H[a] + d * L
        R[a] = aim(J[m][0] - J[a][0], mid - H[a]); R[m] = aim(J[e][0] - J[m][0], end - mid)
    for s, g in (('l', 1), ('r', -1)):
        two(f'upperarm_{s}', f'lowerarm_{s}', f'hand_{s}', np.array([g * hand[0], hand[1], hand[2]]), [g * .6, -1, -.2])
        i, m, k = (np.array(q) for q in grips[s]); fwd = m - J[f'hand_{s}'][0]; palm = np.cross(k - i, fwd) * g
        R[f'hand_{s}'] = basis(np.array([-g * .25, .05, 1.]), np.array([0, -1., .1])) @ basis(fwd, palm).T
        two(f'thigh_{s}', f'calf_{s}', f'foot_{s}', np.array([g * foot[0], foot[1], foot[2]]), [g * .15, .6, 1])
        R[f'foot_{s}'] = R[f'ball_{s}'] = RY(6 * g)
    return solve(J, R, root)[0]


F = 24


def clips(c):
    J, P, W = c['J'], c['lods'][-1][0], c['lods'][-1][3]
    rows, stride = [], 0
    low = P[:, 1] < .12
    side = W[:, BONES.index('foot_l')] + W[:, BONES.index('ball_l')] > .5
    toes = []
    for clip in ('walk', 'idle', 'phone'):
        for i in range(F):
            M, H = solve(J, frame(J, clip, i / F))
            q = np.einsum('vb,bij,vj->vi', W[low], M, np.concatenate([P[low], np.ones((low.sum(), 1))], 1))
            M[:, 1, 3] -= q[:, 1].min()
            rows.append(M)
            if clip == 'walk':
                toes.append(H['foot_l'][2])
    stride = max(toes) - min(toes)
    rows.append(ride_pose(J, c['grips'], (0, .80, -.20), (.25, 1.0, .34), (.13, .40, .22)))
    return np.array(rows), stride * 2 / 1.24


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in glob.glob(os.path.join(OUT, '*')):
        os.remove(f)
    only = os.environ.get('ONLY')
    cast = [person(s) for s in CAST if not only or s[0] in only.split(',')]
    head, blobs, moves = dict(bones=BONES, frames=F, size=N, people=[]), [], []
    for c in cast:
        rows, stride = clips(c); moves.append(rows)
        e = dict(name=c['name'], tint=c['tint'], stride=round(float(stride), 3), grips=c['grips'], joints={b: [[round(float(x), 4) for x in p] for p in c['J'][b]] for b in BONES}, lods=[])
        for P, NR, UV, W, K in c['lods']:
            top = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, top, 1); w /= w.sum(1, keepdims=True); w8 = np.round(w * 255).astype(np.uint8)
            w8[:, 0] = 255 - w8[:, 1:].sum(1)
            lo, hi = P.min(0), P.max(0)
            row = np.concatenate([np.round((P - lo) / (hi - lo) * 65535).astype(np.uint16).view(np.uint8).reshape(-1, 6), np.round(NR * 127).astype(np.int8).view(np.uint8), np.round(UV * 65535).astype(np.uint16).view(np.uint8).reshape(-1, 4), top.astype(np.uint8), w8, K[:, None].astype(np.uint8)], 1)
            key = np.ascontiguousarray(row).view(np.dtype((np.void, row.shape[1]))).ravel()
            _, first, inv = np.unique(key, return_index=True, return_inverse=True)
            r = row[first]; idx = inv.ravel().astype(np.uint16); assert len(first) < 65536
            blobs += [idx.tobytes(), b'\0' * (-len(idx) * 2 % 4)] + [b + b'\0' * (-len(b) % 4) for b in (r[:, a:z].tobytes() for a, z in ((0, 6), (6, 9), (9, 13), (13, 17), (17, 21), (21, 22)))]
            e['lods'].append(dict(v=len(first), i=len(idx), lo=lo.round(5).tolist(), span=(hi - lo).round(5).tolist()))
        head['people'].append(e)
        print('PERSON', c['name'], [q['i'] // 3 for q in e['lods']], '身高', round(float(c['lods'][0][0][:, 1].max()), 2), '步幅', e['stride'], flush=True)
    m = np.array(moves, np.float32)
    blobs.append(m.tobytes()); head['rows'] = int(m.shape[1])
    h = json.dumps(head, separators=(',', ':')).encode(); h += b' ' * (-(len(h) + 4) % 4)
    open(os.path.join(OUT, 'people.bin'), 'wb').write(gzip.compress(np.uint32(len(h)).tobytes() + h + b''.join(blobs), 9, mtime=0))
    for kind, q in (('col', 86), ('nor', 84)):
        a = np.concatenate([c[kind] for c in cast])[::-1]
        im = bpy.data.images.new(kind, N, N * len(cast), alpha=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'
        im.pixels.foreach_set(np.clip(a, 0, 1).astype(np.float32).ravel()); im.file_format, im.filepath_raw = 'PNG', os.path.join(OUT, kind + '.png'); im.save()
        subprocess.run(['cwebp', '-quiet', '-q', str(q), '-alpha_q', '90', '-exact', os.path.join(OUT, kind + '.png'), '-o', os.path.join(OUT, kind + '.webp')], check=True); os.remove(os.path.join(OUT, kind + '.png'))
    print('PEOPLE', {f: os.path.getsize(os.path.join(OUT, f)) // 1000 for f in os.listdir(OUT)})


if __name__ == '__main__':
    main()
