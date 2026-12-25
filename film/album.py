"""相簿版風格圖：Blender -b --factory-startup --python album.py -- 圖名 輸出.png [寬 取樣]
圖名：open（相簿翻開）、blocks（學校像積木）、old（1980 年代大佛）、sunset、night、home（三個年代）"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'blender')]
import look, materials  # noqa: E401,E402

HEX = {k: v[0] for k, v in {**materials.TABLE, **look.EXTRA}.items()} | {'rust_sheet': '#8a6450', 'ink': '#6f7f8c', 'ink_road': '#d8c9a8'}
FONT = '/System/Library/Fonts/Supplemental/'
lin = lambda h: np.array(materials.srgb(h)[:3])
CREAM = lin('#f3ead6')
rng = np.random.default_rng(7)
sc = None


def soften(h, k=.16, gain=1.12):
    """把寫實的顏色調成色紙：亮一點、混一點米白。"""
    c = lin(h); g = c.mean()
    return np.clip((g + (c - g) * 1.25) * gain * (1 - k) + CREAM * k, 0, 1)


class Parts:
    """切下來的零件；每個面有材質、群組、顏色，可以整組搬動。"""
    def __init__(self, file):
        d = np.load(os.path.join(HERE, 'renders', file))
        self.v, self.size, self.loops, self.mat, self.grp = d['v'].astype(float), d['size'].astype(int), d['loops'], d['mat'], d['grp']
        self.names, self.groups = list(d['names']), list(d['groups'])
        self.land, self.wood = (d['land'], d['wood']) if 'land' in d else (None, None)

    @property
    def start(self):
        return np.r_[0, np.cumsum(self.size)[:-1]]

    def mid(self):
        return np.add.reduceat(self.v[self.loops], self.start, 0) / self.size[:, None]

    def take(self, keep):
        p = object.__new__(Parts); p.__dict__.update(self.__dict__)
        lk = np.repeat(keep, self.size)
        used, p.loops = np.unique(self.loops[lk], return_inverse=True)
        p.v, p.size, p.mat, p.grp = self.v[used].copy(), self.size[keep], self.mat[keep], self.grp[keep]
        return p

    def has(self, *names):
        return np.isin(self.mat, [i for i, n in enumerate(self.names) if n in names])

    def grouped(self, *names):
        return np.isin(self.grp, [i for i, n in enumerate(self.groups) if n in names])

    def split(self):
        """讓每個面有自己的頂點，之後各塊才能分開搬。"""
        self.v, self.loops = self.v[self.loops], np.arange(len(self.loops))
        self.of = np.repeat(np.arange(len(self.size)), self.size)
        return self

    def islands(self, cell=1.0, gap=0):
        """平面上連在一起的算同一棟，回傳每個面的編號。"""
        a, b = self.v[self.loops], None
        nxt = np.arange(len(self.loops)) + 1; e = self.start + self.size - 1; nxt[e] = self.start
        b = a[nxt]
        n = max(2, int(np.ceil(np.abs(b - a)[:, :2].max() / cell)))
        lo = a.min(0)[:2] - 2 * cell
        shape = tuple(((a.max(0)[:2] - lo) / cell).astype(int) + 4)
        m = np.zeros(shape, bool)
        for t in np.linspace(0, 1, min(n, 40)):
            q = ((a + (b - a) * t)[:, :2] - lo) / cell
            m[q[:, 0].astype(int), q[:, 1].astype(int)] = True
        for _ in range(gap):
            m[1:-1, 1:-1] |= m[:-2, 1:-1] | m[2:, 1:-1] | m[1:-1, :-2] | m[1:-1, 2:]
        lab, count, W = np.zeros(m.size, int), 0, shape[1]
        flat = m.ravel()
        for s0 in np.flatnonzero(flat):
            if lab[s0]:
                continue
            count += 1; lab[s0] = count; todo = [s0]
            while todo:
                c = todo.pop()
                for w in (c + 1, c - 1, c + W, c - W):
                    if flat[w] and not lab[w]:
                        lab[w] = count; todo.append(w)
        q = ((a[self.start][:, :2] - lo) / cell).astype(int)
        return lab[q[:, 0] * W + q[:, 1]] - 1

    def colors(self, over={}, **kw):
        table = np.array([soften(over.get(n, HEX.get(n, '#cccccc')), **kw) for n in self.names])
        return table[self.mat]


def mesh(name, v, size, loops, col, mats, slot=None, smooth=None):
    me = bpy.data.meshes.new(name)
    size = np.asarray(size)
    me.vertices.add(len(v)); me.vertices.foreach_set('co', np.asarray(v, np.float32).ravel())
    me.loops.add(len(loops)); me.loops.foreach_set('vertex_index', np.asarray(loops, np.int32))
    me.polygons.add(len(size)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(size)[:-1]].astype(np.int32))
    if smooth is not None:
        me.polygons.foreach_set('use_smooth', np.array(np.broadcast_to(smooth, len(size)), bool))
    for m in mats:
        me.materials.append(m)
    if slot is not None:
        me.polygons.foreach_set('material_index', np.asarray(slot, np.int32))
    at = me.attributes.new('col', 'FLOAT_COLOR', 'FACE')
    at.data.foreach_set('color', np.c_[np.broadcast_to(col, (len(size), 3)), np.ones(len(size))].astype(np.float32).ravel())
    me.update(calc_edges=True); me.validate()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    return ob


def paper(name='paper', rough=.85, edge=.006, bump=.12, coat=0, glow=None, color=None):
    """色紙：細纖維、轉角露出一點白邊。"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(x for x in n if x.type == 'BSDF_PRINCIPLED')
    b.inputs['Roughness'].default_value, b.inputs['Coat Weight'].default_value, b.inputs['Coat Roughness'].default_value = rough, coat, .18
    if color is None:
        c = n.new('ShaderNodeAttribute'); c.attribute_name = 'col'; out = c.outputs['Color']
    else:
        c = n.new('ShaderNodeRGB'); c.outputs[0].default_value = (*lin(color), 1); out = c.outputs[0]
    geo = n.new('ShaderNodeNewGeometry')
    fib = n.new('ShaderNodeTexNoise'); fib.inputs['Scale'].default_value, fib.inputs['Detail'].default_value = 38, 6
    l.new(geo.outputs['Position'], fib.inputs['Vector'])
    tone = n.new('ShaderNodeMapRange'); l.new(fib.outputs[0], tone.inputs[0])
    for i, v in zip((1, 2, 3, 4), (.3, .7, .93, 1.05)):
        tone.inputs[i].default_value = v
    mul = n.new('ShaderNodeVectorMath'); mul.operation = 'SCALE'; l.new(out, mul.inputs[0]); l.new(tone.outputs[0], mul.inputs['Scale']); out = mul.outputs[0]
    if edge:
        bev = n.new('ShaderNodeBevel'); bev.samples = 4; bev.inputs['Radius'].default_value = edge
        dot = n.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'; l.new(bev.outputs[0], dot.inputs[0]); l.new(geo.outputs['Normal'], dot.inputs[1])
        k = n.new('ShaderNodeMapRange'); l.new(dot.outputs['Value'], k.inputs[0])
        for i, v in zip((1, 2, 3, 4), (.995, .86, 0, .55)):
            k.inputs[i].default_value = v
        mix = n.new('ShaderNodeMix'); mix.data_type = 'RGBA'
        l.new(k.outputs[0], mix.inputs['Factor']); s = [x for x in mix.inputs if x.type == 'RGBA']; l.new(out, s[0]); s[1].default_value = (*CREAM, 1)
        out = [x for x in mix.outputs if x.type == 'RGBA'][0]
    l.new(out, b.inputs['Base Color'])
    if bump:
        f2 = n.new('ShaderNodeTexNoise'); f2.inputs['Scale'].default_value, f2.inputs['Detail'].default_value = 110, 5; l.new(geo.outputs['Position'], f2.inputs['Vector'])
        bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = bump, .01
        l.new(f2.outputs[0], bp.inputs['Height']); l.new(bp.outputs[0], b.inputs['Normal'])
    if glow:
        b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = (*lin(glow[0]), 1), glow[1]
    return m


def box(name, x0, x1, y0, y1, z0, z1, mat, bevel=0):
    v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    ob = mesh(name, v, [4] * 6, [0, 2, 3, 1, 4, 5, 7, 6, 0, 1, 5, 4, 2, 6, 7, 3, 0, 4, 6, 2, 1, 3, 7, 5], (1, 1, 1), [mat])
    if bevel:
        b = ob.modifiers.new('b', 'BEVEL'); b.width, b.segments = bevel, 4
    return ob


def sheet(name, pts, z, mat, thick=.012):
    """一張剪好的紙。"""
    n = len(pts)
    v = [(*p, z) for p in pts] + [(*p, z + thick) for p in pts]
    loops = list(range(n))[::-1] + [i + n for i in range(n)]
    size = [n, n] + [4] * n
    for i in range(n):
        j = (i + 1) % n; loops += [i, j, j + n, i + n]
    return mesh(name, v, size, loops, (1, 1, 1), [mat])


def text(body, x, y, z, size, mat, font='Hannotate.ttc', rot=(0, 0, 0), align='CENTER', depth=.001):
    c = bpy.data.curves.new('t', 'FONT'); c.body, c.size, c.align_x, c.align_y, c.extrude = body, size, align, 'CENTER', depth
    path = next((p for p in fonts if p.endswith('/' + font)), None)
    if not path:
        raise RuntimeError('找不到字型 ' + font)
    c.font = bpy.data.fonts.load(path, check_existing=True)
    c.materials.append(mat)
    ob = bpy.data.objects.new('t', c); ob.location, ob.rotation_euler = (x, y, z), rot
    sc.collection.objects.link(ob)
    return ob


fonts = [os.path.join(r, f) for d in ('/System/Library/Fonts', '/System/Library/AssetsV2') for r, _, fs in os.walk(d) for f in fs if f.endswith(('.ttc', '.otf', '.ttf'))]


def pin(label, x, y, z, h=.5, color='#c23b2e'):
    """插在模型上的小紙旗。"""
    box('stick', x - .007, x + .007, y - .007, y + .007, z, z + h, paper('stick', color='#8a6a4a', edge=0))
    w = .17 * len(label) + .14
    red = paper('flag', color=color, edge=0)
    v = [(x, y, z + h - .24), (x + w, y - .02, z + h - .24), (x + w - .07, y - .02, z + h - .12), (x + w, y - .02, z + h), (x, y, z + h)]
    mesh('flag', v, [5], range(5), (1, 1, 1), [red])
    text(label, x + w / 2 - .02, y - .03, z + h - .125, .155, paper('ink_w', color='#fff6e4', edge=0), rot=(math.pi / 2, 0, 0))


def wood(color=('#5a3a24', '#8a5c38')):
    m = bpy.data.materials.new('desk'); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value = .42
    g, mp, t = n.new('ShaderNodeNewGeometry'), n.new('ShaderNodeMapping'), n.new('ShaderNodeTexNoise')
    mp.inputs['Scale'].default_value = (.35, 5, 1); t.inputs['Scale'].default_value, t.inputs['Detail'].default_value, t.inputs['Distortion'].default_value = 1.6, 8, .6
    r = n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .3, .7
    for e, c in zip(r.color_ramp.elements, color):
        e.color = (*lin(c), 1)
    l.new(g.outputs['Position'], mp.inputs[0]); l.new(mp.outputs[0], t.inputs['Vector']); l.new(t.outputs[0], r.inputs[0]); l.new(r.outputs[0], b.inputs['Base Color'])
    return m


def album(w=3.45, h=4.9, thick=.26, page='#f1e7d0', gutter=True):
    """攤開的相簿，紙面在 z=0。"""
    cover, leaf, line = paper('cover', color='#3c5a50', rough=.7, edge=0, bump=.5), paper('leaf', color=page, edge=0, bump=.08), paper('leafline', color='#c9b890', edge=0)
    box('cover', -w - .16, w + .16, -h / 2 - .13, h / 2 + .13, -thick - .09, -thick, cover, .04)
    for g in (-1, 1):
        n = 14
        for i in range(n):  # 一頁一頁錯開的紙邊
            z1 = -thick * i / n; j = .012 * rng.random() + .0025 * i
            box('page', *sorted((g * .012, g * (w - .05 + j))), -h / 2 + .012 * rng.random(), h / 2 - .012 * rng.random(), z1 - thick / n + .004, z1, leaf if i % 3 else line if i else leaf, .004)
    if gutter:
        for k in range(5):  # 裝訂線
            y = (k - 2) * h / 5.4
            box('stitch', -.012, .012, y - .16, y + .16, -.004, .006, paper('thread', color='#a8553f', edge=0))
    box('desk', -30, 30, -20, 30, -thick - .5, -thick - .09, wood())


def light(kind, loc, look_at, energy, color, size=2.0):
    d = bpy.data.lights.new(kind, kind); d.energy, d.color = energy, tuple(lin(color))
    if kind == 'AREA':
        d.shape, d.size = 'DISK', size
    elif kind == 'SUN':
        d.angle = size
    else:
        d.shadow_soft_size = size
    ob = bpy.data.objects.new(kind, d); ob.location = loc
    ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = (Vector(look_at) - Vector(loc)).to_track_quat('-Z', 'Y')
    sc.collection.objects.link(ob)
    return ob


def world(color, strength):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    b = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); b.inputs[0].default_value, b.inputs[1].default_value = (*lin(color), 1), strength


def camera(loc, at, lens, focus=None, stop=4.0):
    c = bpy.data.cameras.new('c'); c.lens, c.clip_end = lens, 200
    ob = bpy.data.objects.new('c', c); ob.location = loc
    ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y')
    c.dof.use_dof, c.dof.focus_distance, c.dof.aperture_fstop = True, (Vector(focus or at) - Vector(loc)).length, stop
    sc.collection.objects.link(ob); sc.camera = ob


# ---- 城市 ----
STEP, BASE = 7.0, 10.0  # 每層紙板代表 7 公尺，10 公尺以下算平地
terrace = lambda z: np.maximum(0, np.floor((z - BASE) / STEP)) * STEP


def height(land, x, y):
    i, j = np.clip((np.asarray(x) + 1300) / 5, 0, land.shape[1] - 1.01), np.clip((np.asarray(y) + 2300) / 5, 0, land.shape[0] - 1.01)
    a, b = i.astype(int), j.astype(int); u, w = i - a, j - b
    return land[b, a] * (1 - u) * (1 - w) + land[b, a + 1] * u * (1 - w) + land[b + 1, a] * (1 - u) * w + land[b + 1, a + 1] * u * w


def hill(land, inside, tf, zs, mats, fine=3):
    """一層一層疊起來的紙板山。inside(x,y)>0 的範圍才做。"""
    import bmesh
    x0, x1, y0, y1 = inside.box
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1, 5 / 2), np.arange(y0, y1 + 1, 5 / 2))
    z = height(land, gx, gy)
    for _ in range(fine):
        q = np.pad(z, 1, 'edge'); z = (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:] + 2 * z) / 6
    z = np.where(inside(gx, gy) > 0, z, np.minimum(z, BASE - 1 + 2 * inside(gx, gy)))
    ny, nx = z.shape
    idx = np.arange(nx * ny).reshape(ny, nx)
    quad = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    pts = np.stack([gx, gy, z], -1).reshape(-1, 3)
    greens = ['#b9b27a', '#9fae68', '#88a35a', '#769a55', '#678e50', '#5a844c', '#527c49', '#4b7446', '#456c43', '#406640', '#3c603d', '#385a3a']
    for i in range(1, int((z.max() - BASE) // STEP) + 1):
        L = BASE + i * STEP
        keep = quad[(z.reshape(-1)[quad] > L).any(1)]
        used, li = np.unique(keep, return_inverse=True)
        me = bpy.data.meshes.new('layer'); me.from_pydata(pts[used].tolist(), [], li.reshape(-1, 4).tolist())
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, L), plane_no=(0, 0, 1), clear_inner=True)
        for v in bm.verts:
            X, Y = tf(v.co.x, v.co.y); v.co = (X, Y, i * STEP * zs)
        rim = [e for e in bm.edges if e.is_boundary]
        ex = bmesh.ops.extrude_edge_only(bm, edges=rim)
        for g in ex['geom']:
            if isinstance(g, bmesh.types.BMVert):
                g.co.z -= STEP * zs
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(me); bm.free()
        me.materials.append(mats(greens[min(i - 1, len(greens) - 1)]))
        ob = bpy.data.objects.new('layer', me); sc.collection.objects.link(ob)


def trees(xy, z, h, mat, tones=('#8fb573', '#a9c47a', '#7da873', '#c2cf86', '#6c9a72')):
    """三片紙卡成的樹。"""
    n, V, loops, col = 11, [], [], []
    pal = np.array([soften(t, .06, 1.0) for t in tones])
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    r = 1 + .10 * np.cos(a * 4)
    disc = np.c_[np.sin(a) * .40 * r, .58 - np.cos(a) * .46 * r]
    P = len(xy); H = h * rng.uniform(.7, 1.25, P); th = rng.random(P) * math.pi; pick = rng.integers(0, len(pal), P)
    for k in range(3):
        t = th + k * math.pi / 3
        X = xy[:, None, 0] + disc[None, :, 0] * np.cos(t)[:, None] * H[:, None]; Y = xy[:, None, 1] + disc[None, :, 0] * np.sin(t)[:, None] * H[:, None]
        Z = z[:, None] + disc[None, :, 1] * H[:, None]
        V.append(np.stack([X, Y, Z], -1).reshape(-1, 3)); col.append(pal[pick] * (1 - .07 * k))
    V = np.concatenate(V)
    return mesh('trees', V, np.full(P * 3, n), np.arange(len(V)), np.concatenate(col), [mat])


LIT = {'glass_lit_a', 'glass_lit_b', 'glass_shop', 'glass_home', 'lamp_glow'}


def town(night=False):
    p = Parts('album_town.npz')
    s, xc, yc, tall = 6.35 / 1130, -262, -235, 1.55
    tf = lambda x, y: (-(y - yc) * s, (x - xc) * s)  # 從西邊看，大佛正對著人
    W, D = 6.35 / 2, 4.45 / 2

    def inside(x, y):
        X, Y = tf(np.asarray(x), np.asarray(y))
        e = np.minimum((W - np.abs(X)) / s, (D - np.abs(Y)) / s)
        return e + 9 * np.sin(np.asarray(x) / 47) + 9 * np.sin(np.asarray(y) / 39)
    inside.box = (xc - D / s, xc + D / s, yc - W / s, yc + W / s)
    m = p.mid()
    p = p.take((inside(m[:, 0], m[:, 1]) > -4) & ~p.has('rebar', 'wire') & ~(p.has('rail') & (m[:, 1] < -5)))
    m = p.mid()
    flat = p.grouped('film_road', 'film_land') | p.has('asphalt', 'mark_white', 'mark_yellow', 'mark_red', 'base_side', 'lot', 'pavement') & p.grouped('city')
    # 路：印在紙上
    r = p.take(flat & ~p.has('base_side', 'mark_red')); q = r.mid(); r = r.take((q[:, 2] < BASE + 1) & (inside(q[:, 0], q[:, 1]) > 6)); r.split()
    X, Y = tf(r.v[:, 0], r.v[:, 1])
    lift = np.array([.002 if n in ('asphalt', 'lot', 'base_side') else .0045 if n.startswith('mark') else .003 for n in r.names])[r.mat]
    over = {'asphalt': '#c9bfa8' if not night else '#8e8a86', 'pavement': '#ddd0b4', 'mark_white': '#fbf6ea', 'water': '#86b3c4', 'lot': '#e6dcc4', 'mark_yellow': '#e0b45a'}
    mesh('road', np.c_[X, Y, np.repeat(lift, r.size)], r.size, r.loops, r.colors(over), [paper('print', edge=0)])
    # 房子：外圍是平的，往中間慢慢立起來
    b = p.take(~flat & p.grouped('film_city', 'film_infill', 'film_school', 'home', 'city')).split()
    lab = b.islands(1.0)
    mid = b.mid(); k = lab.max() + 1; cnt = np.bincount(lab, minlength=k).clip(1)
    cx, cy = (np.bincount(lab, mid[:, i], k) / cnt for i in (0, 1))
    zmin = np.full(k, 1e9); np.minimum.at(zmin, lab, np.minimum.reduceat(b.v[:, 2], b.start))
    up = np.clip((inside(cx, cy) - 14) / 120, 0, 1); up = up * up * (3 - 2 * up)
    near = lambda x, y, d: np.hypot(cx - x, cy - y) < d
    up[near(-262, -152, 90)] = 1
    ground = height(p.land, cx, cy); on = terrace(ground)
    F = lab[b.of]
    z = (np.maximum(b.v[:, 2] - np.where(ground > BASE, ground - 1, np.maximum(zmin, ground - 2))[F], 0) * (.02 + .98 * up[F]) * tall + on[F] * tall) * s + .003
    X, Y = tf(b.v[:, 0], b.v[:, 1])
    tint = rng.uniform(.9, 1.1, (k, 1))[lab]
    col = np.clip(b.colors({'glass': '#6d8a94', 'glass_lit_a': '#6d8a94', 'glass_lit_b': '#7894a0', 'glass_shop': '#8a9a94', 'interior': '#7a6c5c', 'solar': '#3a5482', 'black': '#4a4642', 'concrete_old': '#c9bfa8', 'concrete_dark': '#b0a690'}) * tint, 0, 1)
    hue = np.array([soften(c, .1) for c in ('#f0c987', '#e8a48c', '#a9c9cf', '#c5d3a0', '#f2e3c2', '#d9b7c4', '#f4efe2')])[rng.integers(0, 7, k)][lab]
    wall = b.has('plaster_white', 'plaster_cream', 'plaster_grey', 'plaster_yellow', 'plaster_tan', 'plaster_pink', 'tile_white', 'tile_grey', 'concrete_light', 'concrete_old', 'concrete_dark', 'roof_old')
    col[wall] = col[wall] * .45 + hue[wall] * .55
    slot = np.zeros(len(b.size), int)
    if night:
        lit = b.has(*LIT); window = np.floor(mid / 2.6).astype(int) @ np.array([7, 131, 1777]); h = (window * 2654435761 % 2 ** 32) / 2 ** 32
        slot[lit & (h < .62)] = 1; slot[lit & (h < .17)] = 2; slot[slot > 0] *= up[lab[slot > 0]] > .15
        slot[b.has('lamp_glow')] = 1
    mats = [paper('house', edge=.0035)] + ([paper('lit_a', color='#ffcf7a', glow=('#ffb54a', 5), edge=0), paper('lit_b', color='#ffe9c0', glow=('#ffe2b0', 5), edge=0)] if night else [])
    mesh('houses', np.c_[X, Y, z], b.size, b.loops, col, mats, slot)
    made = {}
    hill(p.land, inside, tf, s * tall, lambda c: made.setdefault(c, paper('card', color=c, edge=.004)))
    # 大佛園區照實際高度放，大佛本人放大
    for groups, pick in ((('film_buddha', 'film_arches', 'buddha'), None),):
        a = p.take(p.grouped(*groups)).split(); mid = a.mid()
        u, w = a.v[:, 0] + 196.4, a.v[:, 1] + 544.4
        big = (np.hypot(mid[:, 0] + 196.4, mid[:, 1] + 544.4) < 9.6)[a.of]
        g = np.where(big, 2.3, 1)
        zz = np.where(a.v[:, 0] < -500, a.v[:, 2] - 3.5, a.v[:, 2] - BASE)
        zz = np.where(big, 49.9 + (a.v[:, 2] - 60) * 2.3 * .8, zz)
        # 兩座牌樓放大成地標
        for (ax, ay, az), r in (((-243.5, -697, 38), 14), ((-578, -437, 3.5), 12)):
            n = (np.hypot(mid[:, 0] - ax, mid[:, 1] - ay) < r)[a.of] & a.grouped('film_arches')[a.of]
            g = np.where(n, 2.6, g); u = np.where(n, (a.v[:, 0] - ax) * 2.6 + ax + 196.4, u); w = np.where(n, (a.v[:, 1] - ay) * 2.6 + ay + 544.4, w)
            zz = np.where(n, (terrace(az) if az > BASE else 0) + (a.v[:, 2] - az) * 1.9, zz)
        X, Y = tf(np.where(big, u * 2.3, u) - 196.4, np.where(big, w * 2.3, w) - 544.4)
        warm = {'glass': '#6d8a94', 'interior': '#7a6c5c', 'buddha': '#8a6468'}
        mesh('temple', np.c_[X, Y, zz * tall * s + .004], a.size, a.loops, a.colors(warm), [paper('temple', edge=.003)], smooth=a.has('buddha', 'lotus', 'lotus_dark', 'jade', 'petal_pink'))
    # 樹
    gx, gy = np.meshgrid(np.arange(inside.box[0], inside.box[1], 12.5), np.arange(inside.box[2], inside.box[3], 12.5))
    gx, gy = (gx + rng.uniform(-4, 4, gx.shape)).ravel(), (gy + rng.uniform(-4, 4, gy.shape)).ravel()
    wj, wi = ((gy + 2300) / 5).round().astype(int), ((gx + 1300) / 5).round().astype(int)
    gz = height(p.land, gx, gy)
    ok = p.wood[wj.clip(0, p.wood.shape[0] - 1), wi.clip(0, p.wood.shape[1] - 1)] & (inside(gx, gy) > 14) & (np.hypot(gx + 196, gy + 544) > 27) & (np.hypot(gx + 243, gy + 697) > 26)
    ok &= np.sin(gx / 31) + np.sin(gy / 27) + np.sin((gx + gy) / 53) > -1.0  # 留幾塊空地，看得到一層層的紙板
    X, Y = tf(gx[ok], gy[ok])
    trees(np.c_[X, Y], terrace(gz[ok]) * tall * s, 12 * s * 1.5, paper('leafpaper', edge=0))
    at = lambda x, y, z=0: (*tf(x, y), z * tall * s)
    print('TOWN', k, '棟', ok.sum(), '棵')
    return at


def shot_open():
    album(); at = town()
    x, y, _ = at(2, -6); pin('老家', x, y, .10, .62)
    world('#dfe6ee', .55)
    light('AREA', (-5.5, 2.0, 6.0), (0, 0, 0), 640, '#fff0d6', 1.4); light('AREA', (5, -4, 5), (0, 0, 0), 120, '#d6e4ff', 5)
    camera((-.85, -7.6, 4.5), (.02, .06, -.02), 46, (.9, .2, .3), 5.6)


def shot_night():
    album(); at = town(night=True)
    x, y, _ = at(2, -6); pin('老家', x, y, .10, .62)
    light('POINT', (x, y - .12, .25), (0, 0, 0), 1.6, '#ffb860', .03)
    bx, by, _ = at(-222, -545); light('SPOT', (bx, by - .35, .55), (bx, by + .15, .75), 26, '#ffcf90', .02).data.spot_size = 1.5
    light('POINT', (bx, by - .20, .62), (0, 0, 0), .8, '#ffc27a', .03)
    world('#2c3d6b', .55)
    light('AREA', (4.5, 4.5, 5), (0, 0, 0), 330, '#8fabe6', 1.2)
    camera((-1.7, -5.7, 2.6), (.25, .05, .04), 43, (.4, .1, .2), 4)


def shot_blocks():
    """中山國小：每層樓一塊積木，邊飛邊組。"""
    album()
    p = Parts('album_town.npz'); m = p.mid(); s = 5.0 / 190; xc, yc = -262, -152
    tf = lambda x, y: (-(y - yc) * s, (x - xc) * s)
    box_ = (np.abs(m[:, 0] - xc) < 84) & (np.abs(m[:, 1] - yc) < 96)
    ground = p.take(box_ & (p.grouped('film_school') & (m[:, 2] < 5.2)) & ~p.has('glass', 'interior')); ground.split()
    p = p.take(box_ & p.grouped('film_school') & ~p.has('rail')).split(); mid = p.mid()
    lab = p.islands(1.0); k = lab.max() + 1
    lo, hi = np.full((k, 3), 1e9), np.full((k, 3), -1e9)
    np.minimum.at(lo, lab, np.minimum.reduceat(p.v, p.start)); np.maximum.at(hi, lab, np.maximum.reduceat(p.v, p.start))
    lo[hi[:, 0] < -1e8] = hi[hi[:, 0] < -1e8] = 0
    tall = hi[:, 2] - lo[:, 2]; area = (hi - lo)[:, 0] * (hi - lo)[:, 1]
    base = 3.6
    big = (tall > 6.5) & (area > 1000)
    scrap = ((tall > 6.5) & ~big)[lab]  # 切到一半的鄰房不要
    floor = np.clip(((mid[:, 2] - base) / 3.6).astype(int), 0, 5)
    order = np.cumsum(big) - 1
    done = {n: d for n, d in enumerate((3, 1, 2, 9))}
    lift, turn = np.zeros(len(mid)), np.zeros(len(mid)); shift = np.zeros((len(mid), 2))
    for i in np.flatnonzero(big):
        ok = done.get(int(order[i]), 9)
        for f in range(6):
            n = (lab == i) & (floor == f)
            if f >= ok:
                j = f - ok + 1
                lift[n] = 6 * j + 1.6 * j * j + rng.uniform(-1, 1); turn[n] = rng.uniform(-.16, .16) * j ** .6; shift[n] = rng.uniform(-3, 3, 2) * j ** .5
    c = ((lo + hi) / 2)[lab][p.of]; t = turn[p.of]
    d = p.v - c
    x = c[:, 0] + d[:, 0] * np.cos(t) - d[:, 1] * np.sin(t) + shift[p.of, 0]; y = c[:, 1] + d[:, 0] * np.sin(t) + d[:, 1] * np.cos(t) + shift[p.of, 1]
    X, Y = tf(x, y); z = np.maximum(p.v[:, 2] - base, 0) * s * 1.35 + lift[p.of] * s + .006
    tone = np.array([soften(h, .1) for h in ('#e9b44c', '#d9694a', '#5b9aa0', '#8fb35c', '#e58f7b', '#6f86c0')])
    col = p.colors({'glass': '#7da3ae', 'interior': '#8a7a66', 'solar': '#3a5482'})
    walls = p.has('plaster_white', 'plaster_cream', 'school_cream', 'tile_white', 'plaster_grey', 'concrete_light', 'arch_white') & big[lab]
    col[walls] = col[walls] * .35 + tone[(lab + floor * 2)[walls] % len(tone)] * .65
    z[scrap[p.of]] = -.1
    mesh('school', np.c_[X, Y, z], p.size, p.loops, col, [paper('block', edge=.012, rough=.6)])
    pencil = paper('pencil', color='#6f7f8c', edge=0)

    def footprint(i):
        """這棟的長方形輪廓（轉到最貼的角度）。"""
        q = p.v[(lab == i)[p.of] & (p.v[:, 2] > 7.5)][:, :2]; best = None
        for t in np.radians(np.arange(0, 90, 1)):
            r = np.array([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]]); w = q @ r.T
            a, b = w.min(0) - 1.2, w.max(0) + 1.2
            if best is None or np.prod(b - a) < best[0]:
                best = np.prod(b - a), np.array([(a[0], a[1]), (b[0], a[1]), (b[0], b[1]), (a[0], b[1])]) @ r
        return [np.array(tf(*c)) for c in best[1]]
    plots = [footprint(i) for i in np.flatnonzero(big)]
    for c in plots:  # 積木該放的位置，先用鉛筆畫好
        for a, b in zip(c, c[1:] + c[:1]):
            d = (b - a) / np.linalg.norm(b - a); n = np.array([-d[1], d[0]]) * .007; a, b = a - d * .05, b + d * .05
            sheet('line', [a - n, b - n, b + n, a + n], .002, pencil, .002)
    xy = np.c_[rng.uniform(-3.0, 3.0, 150), rng.uniform(-2.0, 2.2, 150)]
    busy = np.concatenate([np.array(c)[None] for c in plots]); lo2, hi2 = busy.min(1) - .12, busy.max(1) + .12
    ox, oy = tf(-262 + 14, -152 + 8); xy = xy[(np.abs(xy[:, 0] + .95) > .85) | (xy[:, 1] > -1.75)]
    free = ~((xy[:, None] > lo2) & (xy[:, None] < hi2)).all(2).any(1) & (np.hypot((xy[:, 0] - ox) / 1.5, (xy[:, 1] - oy) / 1.5) > 1)
    if free.any():
        trees(xy[free], np.zeros(free.sum()), .42, paper('leafpaper', edge=0))
    text('中山國小', -.95, -2.02, .004, .30, paper('ink', color='#5a4a3c', edge=0))
    world('#dfe6ee', .55)
    light('AREA', (-5, -1.0, 6.5), (0, 0, 0), 640, '#fff0d8', 1.3); light('AREA', (5, -4, 4), (0, 0, 0), 120, '#d4e2ff', 5)
    camera((-1.1, -7.2, 4.7), (0, -.10, .36), 40, (0, -.3, .5), 6)


def temple_parts(near):
    """大佛周圍的零件，換成 u 往參拜者、v 往右手邊，公尺，地面是 0。"""
    p = Parts('album_town.npz'); m = p.mid()
    p = p.take(p.grouped('film_buddha', 'buddha') & (np.hypot(m[:, 0] + 196.4, m[:, 1] + 544.4) < near)).split()
    import landmarks
    u, v = landmarks.to_uv(p.v[:, 0], p.v[:, 1])
    p.v = np.c_[v, -u, p.v[:, 2] - 59.9]
    return p


def photo(path, x, y, w, turn, z=.012):
    img = bpy.data.images.load(path); h = w * img.size[1] / img.size[0]
    m = bpy.data.materials.new('photo'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links
    b = next(q for q in n if q.type == 'BSDF_PRINCIPLED'); t = n.new('ShaderNodeTexImage'); t.image = img
    l.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .32
    grp = []
    grp.append(box('print', -w / 2 - .09, w / 2 + .09, -h / 2 - .09, h / 2 + .09, 0, .010, paper('white', color='#fbf8f0', edge=0)))
    me = bpy.data.meshes.new('photo'); me.from_pydata([(-w / 2, -h / 2, .0115), (w / 2, -h / 2, .0115), (w / 2, h / 2, .0115), (-w / 2, h / 2, .0115)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(); [setattr(uv.data[i], 'uv', c) for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]
    me.materials.append(m); o = bpy.data.objects.new('photo', me); sc.collection.objects.link(o); grp.append(o)
    corner = paper('corner', color='#3a332c', edge=0)
    for a in (-1, 1):
        for c in (-1, 1):
            X, Y, e = a * (w / 2 + .11), c * (h / 2 + .11), .27
            pts = [(X, Y), (X - a * e, Y), (X, Y - c * e)]
            grp.append(sheet('corner', pts if a * c < 0 else pts[::-1], .0125, corner, .004))
    for o in grp:
        o.location, o.rotation_euler = (x, y, z), (0, 0, turn)


def shot_old():
    """1980 年代：左頁貼老照片（原樣），右頁的黑色大佛從紙上立起來。"""
    album()
    photo(os.path.join(HERE, 'data', 'ref_family', '3.webp'), -1.75, .12, 2.55, .045)
    p = temple_parts(13); m = p.mid(); hasb = p.has('buddha')
    keep = np.hypot(m[:, 0], m[:, 1]) < 9.8
    p = p.take(keep & ~p.has('lawn', 'pavement', 'paver', 'paver_warm', 'granite', 'stone_warm', 'hedge', 'arch_white')).split(); s = 1.0 / 9.6; cx, cy = 1.72, .55
    old = {'buddha': '#17151a', 'lotus': '#f0dcd6', 'lotus_dark': '#d9b8b2', 'lotus_light': '#f6e8e2', 'petal_pink': '#eacbc6', 'jade': '#1f6a4c', 'jade_pale': '#c9c4ba', 'granite_dark': '#8c887f', 'paver': '#b9b3a6', 'paver_warm': '#b9b3a6', 'pavement': '#b9b3a6'}
    col = p.colors(old, k=.05, gain=1.0); black = p.has('buddha'); col[black] = lin('#2b282d')
    mesh('old_buddha', np.c_[p.v[:, 0] * s + cx, p.v[:, 1] * s + cy, np.maximum(p.v[:, 2], 0) * s + .05], p.size, p.loops, col, [paper('card', edge=.005), paper('lacquer', rough=.42, edge=0, bump=.03, coat=.25)], black.astype(int), smooth=True)
    grey, dark = paper('stone', color='#b3ada0', edge=.01), paper('stone2', color='#9c968a', edge=.01)
    box('plaza', cx - 1.42, cx + 1.42, cy - 1.30, cy + 1.25, .001, .05, grey, .006)
    for i in range(6):  # 照片裡的灰色大石階
        box('step', cx - .95, cx + .95, cy - 1.30 - .13 * (i + 1), cy - 1.28 - .13 * i, .001, .05 - .0078 * (i + 1) + .001, grey if i % 2 else dark, .003)
    for g in (-1, 1):
        box('side', *sorted((cx + g * .95, cx + g * 1.07)), cy - 2.12, cy - 1.28, .001, .075, dark, .006)
    # 有屋頂的香爐
    bz, br, red = .05, paper('bronze', color='#4d4a44', edge=.004), paper('tile', color='#8a4a36', edge=.004)

    def cone(r0, r1, z0, z1, mat, x=cx, y=cy - 1.12, n=6):
        a = np.arange(n) * 2 * math.pi / n + .26
        v = [(x + r * math.cos(t), y + r * math.sin(t), z) for r, z in ((r0, z0), (r1, z1)) for t in a]
        loops = [i for k in range(n) for i in (k, (k + 1) % n, n + (k + 1) % n, n + k)] + list(range(n, 2 * n))
        mesh('cone', v, [4] * n + [n], loops, (1, 1, 1), [mat])
    cone(.05, .06, bz, bz + .05, br); cone(.06, .105, bz + .05, bz + .13, br); cone(.105, .085, bz + .13, bz + .17, br)
    for t in np.arange(4) * math.pi / 2 + .78:
        box('post', cx + .085 * math.cos(t) - .006, cx + .085 * math.cos(t) + .006, cy - 1.12 + .085 * math.sin(t) - .006, cy - 1.12 + .085 * math.sin(t) + .006, bz + .15, bz + .30, br)
    cone(.17, .03, bz + .29, bz + .38, red); cone(.02, .004, bz + .38, bz + .44, red)
    # 後面一層一層的紙板：山、樹、廟
    for i, (c, y, hgt, seed) in enumerate((('#a9c0a0', 2.25, .75, 1), ('#7f9f74', 2.12, .52, 2))):
        x = np.linspace(.22, 3.25, 60); r = hgt * (.72 + .18 * np.sin(x * 2.1 + seed * 2) + .05 * np.abs(np.sin(x * 9 + seed)))
        v = [(a, y, 0) for a in x] + [(a, y, b) for a, b in zip(x[::-1], r[::-1])]
        mesh('ridge', v, [len(v)], range(len(v)), (1, 1, 1), [paper('ridge', color=c, edge=0)])
    a = np.r_[rng.uniform(.3, .62, 7), rng.uniform(2.85, 3.15, 7)]
    trees(np.c_[a, rng.uniform(-.2, 1.9, 14)], np.zeros(14), .46, paper('leafpaper', edge=0))
    # 剪開翻起來的紙邊，讓人看得出是從這一頁立起來的
    for g in (-1, 1):
        x = cx + g * 1.46
        mesh('flap', [(x, cy - 1.0, .003), (x + g * .20, cy - .92, .10), (x + g * .20, cy + .95, .10), (x, cy + 1.05, .003)], [4], [0, 1, 2, 3], (1, 1, 1), [paper('flap', color='#f7efdc', edge=0)])
    ink = paper('ink', color='#5a4a3c', edge=0)
    text('八卦山大佛  1980 年代', -1.62, -1.98, .004, .22, ink, rot=(0, 0, .02))
    world('#dfe6ee', .6)
    light('AREA', (-3.6, -2.2, 6.6), (.4, 0, .4), 460, '#fff0d8', 2.2); light('AREA', (5.5, 1.5, 3.5), (1.7, .5, .8), 170, '#dfeaff', 1.6)
    camera((.05, -7.5, 4.6), (.0, .02, .56), 41.5, (1.0, -.1, .7), 8)


def shot_sunset():
    album(page='#f3dcb8')
    p = temple_parts(135); m = p.mid(); s = .0268; land = p.land
    p = p.take((np.abs(m[:, 0]) < 84) & (m[:, 1] > -74) & ~p.has('rail')).split(); m = p.mid(); y0 = -.38
    big = (np.hypot(m[:, 0], m[:, 1]) < 9.8)[p.of]; k = 1.65
    V = np.where(big[:, None], p.v * k, p.v) * s
    drop = 1.0 * s * 14.2
    col = p.colors({'buddha': '#8a5a58', 'glass': '#7a7a80', 'interior': '#7a5a48'})
    sm = p.has('buddha', 'lotus', 'lotus_dark', 'jade', 'petal_pink', 'roof_orange')
    # 平台邊緣補上側面，不然像浮在半空
    top = p.has('lawn', 'pavement', 'paver', 'paver_warm') & (np.abs(m[:, 2]) < 1.5)
    li = p.loops; nx = np.arange(len(li)) + 1; nx[p.start + p.size - 1] = p.start
    f = top[p.of]; a, b = V[li[f]], V[li[nx[f]]]
    key = lambda u, w: [tuple(r) for r in np.c_[np.round(u, 3), np.round(w, 3)]]
    back = set(key(b, a)); rim = np.array([k_ not in back for k_ in key(a, b)])
    a, b = a[rim], b[rim]; low = np.array([0, 0, -7 * s]); W = np.stack([a, a + low, b + low, b], 1).reshape(-1, 3)
    mesh('skirt', W + (0, y0, drop + .003), np.full(len(a), 4), np.arange(len(W)), (1, 1, 1), [paper('skirt', color='#cdb48e', edge=0)])
    mesh('temple', V + (0, y0, drop + .004), p.size, p.loops, col, [paper('temple', edge=.006)], smooth=sm)
    import landmarks
    tfi = lambda x, y: (lambda u, v: (v * s, -u * s + y0))(*landmarks.to_uv(np.asarray(x, float), np.asarray(y, float)))

    def inside(x, y):
        X, Y = tfi(x, y)
        return np.minimum(3.05 - np.abs(X), 2.2 - np.abs(Y)) / s + 3 * np.sin(np.asarray(x) / 9) + 3 * np.sin(np.asarray(y) / 7)
    inside.box = (-330, -60, -690, -400)
    made = {}
    global BASE, STEP
    keep = BASE, STEP; BASE, STEP = 45.7 - 1e-3, 14.2 / 4 - .002
    hill(land, inside, tfi, s, lambda c: made.setdefault(c, paper('card', color=c, edge=.008)), fine=1)
    gx, gy = np.meshgrid(np.arange(-330, -60, 5.5), np.arange(-690, -400, 5.5)); gx, gy = (gx + rng.uniform(-2, 2, gx.shape)).ravel(), (gy + rng.uniform(-2, 2, gy.shape)).ravel()
    X, Y = tfi(gx, gy); u, v = landmarks.to_uv(gx, gy)
    wj, wi = ((gy + 2300) / 5).round().astype(int), ((gx + 1300) / 5).round().astype(int)
    ok = (inside(gx, gy) > 3) & ((np.abs(v) > 42) | (u < -100)) & (rng.random(len(gx)) < .62)
    trees(np.c_[X[ok], Y[ok]], terrace(height(land, gx[ok], gy[ok])) * s, .30, paper('leafpaper', edge=0), ('#6f8048', '#8f8a4a', '#5d7446', '#a8904e', '#4f6644'))
    BASE, STEP = keep
    # 一圈一圈的紙夕陽
    sky = (('#7d5a86', 3.05), ('#b3627c', 2.62), ('#dd7a5e', 2.2), ('#f09a50', 1.78), ('#f8bd62', 1.36))
    for i, (c, r) in enumerate(sky):
        a = np.linspace(0, math.pi, 72); pts = [(r * math.cos(t) * 1.02, r * math.sin(t) * .93 * (1 + .012 * math.sin(t * 17 + i))) for t in a]
        y = 2.42 - i * .045
        ob = sheet('sky', pts, 0, paper('sky', color=c, edge=.008, glow=(c, .22)), .02); ob.rotation_euler, ob.location = (math.pi / 2, 0, 0), (0, y, 0)
    a = np.linspace(0, 2 * math.pi, 60, endpoint=False)
    ob = sheet('sun', [(.86 * math.cos(t), .86 * math.sin(t)) for t in a], 0, paper('sun', color='#fff0b8', glow=('#ffd98a', 1.3), edge=0), .02); ob.rotation_euler, ob.location = (math.pi / 2, 0, 0), (0, 2.17, 1.34)
    world('#e0b0a0', .45)
    light('AREA', (-5.5, -1.5, 3.2), (0, 0, .6), 330, '#ffb56e', 1.0); light('AREA', (4.5, -4, 4), (0, 0, .6), 90, '#d8a6c8', 4); light('AREA', (1.5, 4.2, 4.2), (0, 0, .8), 160, '#ff9a5a', 1.4); light('AREA', (-1.2, -5.5, 3.2), (0, -.4, 1.1), 85, '#ffd9b0', 1.2)
    camera((-.45, -6.9, 2.35), (0, .1, 1.12), 52, (0, -.4, .9), 5.6)


def shot_home():
    """同一個街角的 2009、2016、現在。"""
    album()
    full = Parts('album_home.npz'); m = full.mid()
    X0, X1, Y0, Y1 = -13.4, 16, -13, 13.2
    lo, hi = np.minimum.reduceat(full.v[full.loops], full.start), np.maximum.reduceat(full.v[full.loops], full.start)
    stairwell = (m[:, 0] > 4.4) & (m[:, 0] < 8.1) & (m[:, 1] > -15) & (m[:, 1] < Y0) & (m[:, 2] > 1)  # 隔壁樓梯間和水塔整座留著
    ground = hi[:, 2] < .6  # 地面切齊成一塊，其他東西整件留或整件不留
    full = full.take(np.where(ground, (hi[:, 0] > X0) & (lo[:, 0] < X1) & (hi[:, 1] > Y0) & (lo[:, 1] < Y1), ((m[:, 0] > X0) & (m[:, 0] < X1) & (m[:, 1] > Y0) & (m[:, 1] < Y1) & (m[:, 2] < 40)) | stairwell) & ~full.has('wire', 'base_side')).split()
    low = np.maximum.reduceat(full.v[:, 2], full.start)[full.of] < .6
    full.v[low, 0] = full.v[low, 0].clip(X0, X1); full.v[low, 1] = full.v[low, 1].clip(Y0, Y1)
    s = 1.98 / 29.4; cy = .28
    eras = (('2009', -2.2, ('home', 'city', 'y09', 'y09_16')), ('2016', 0, ('home', 'city', 'y09_16', 'y16', 'y16_24')), ('現在', 2.2, ('home', 'city', 'y16_24', 'y24')))
    ink, tag = paper('ink', color='#5a4a3c', edge=0), paper('tag', color='#fbf3df', edge=0)
    pap, base = [paper('home', edge=.006)], paper('board', color='#d9c79c', edge=.01)
    for name, cx, groups in eras:
        p = full.take(full.grouped(*groups))
        col = p.colors({'glass': '#6d8a94', 'glass_lit_a': '#6d8a94', 'glass_lit_b': '#7894a0', 'glass_shop': '#a8b4a8', 'glass_home': '#7fa39c', 'interior': '#9a8468', 'asphalt': '#a9a6a0', 'black': '#4a4642', 'beige_wall': '#e8d6b4'}, k=.10)
        if name == '2009':  # 越早的顏色越像褪色照片
            col = col * .72 + np.array(lin('#d9b98a')) * .28 * (col.mean(1, keepdims=True) * 1.5 + .25)
        elif name == '2016':
            col = col * .88 + np.array(lin('#e0cfa8')) * .12
        v = p.v
        mesh('era' + name, np.c_[-(v[:, 0] - 1.3) * s + cx, -v[:, 1] * s + cy, np.maximum(v[:, 2], -.3) * s + .075], p.size, p.loops, np.clip(col, 0, 1), pap)
        box('board', cx - 1.03, cx + 1.03, cy - .95, cy + .95, .001, .070, base, .008)
        w = .62
        box('tag', cx - w / 2, cx + w / 2, -1.24, -.94, .002, .012, tag, .004); text(name, cx, -1.09, .0135, .24, ink)
    text('老家門口', -1.75, -1.85, .004, .34, ink)
    world('#dfe6ee', .55)
    light('AREA', (-4.6, -4.2, 5.8), (0, 0, .4), 560, '#fff0d8', 1.2); light('AREA', (5, -4, 3.5), (0, 0, .5), 120, '#d8e6ff', 4)
    camera((-.6, -8.4, 3.3), (0, -.10, .42), 46, (0, -.4, .5), 8)


if __name__ == '__main__':
    name, out, *rest = sys.argv[sys.argv.index('--') + 1:]
    width, samples = [int(v) for v in rest + ['960', '32'][len(rest):]]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    globals()['shot_' + name]()
    sc.render.engine = 'CYCLES'
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices:
        d.use = d.type == 'METAL'
    c = sc.cycles
    c.device, c.samples, c.adaptive_threshold, c.use_denoising, c.denoiser, c.max_bounces = 'GPU', samples, .03, True, 'OPENIMAGEDENOISE', 6
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = width, width * 9 // 16, 100
    sc.view_settings.view_transform = 'Khronos PBR Neutral'
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print('DONE', name, sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'))
