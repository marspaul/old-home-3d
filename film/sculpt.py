"""用距離場雕塑像：形狀平滑融合後轉成網格。臉和衣褶是照公開照片的比例估的，不是掃描。"""
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def smin(a, b, r):
    h = np.clip(.5 + .5 * (b - a) / r, 0, 1)
    return b + (a - b) * h - r * h * (1 - h)


def smax(a, b, r):
    return -smin(-a, -b, r)


class Clay:
    def __init__(self, lo, hi, voxel):
        self.lo, self.voxel = np.array(lo, float), voxel
        n = np.ceil((np.array(hi) - lo) / voxel).astype(int) + 1
        a = [np.float32(lo[i] + np.arange(n[i]) * voxel) for i in range(3)]
        self.x, self.y, self.z = np.meshgrid(*a, indexing='ij')

    def ball(self, c, r, turn=0):
        x, y, z = self.x - c[0], self.y - c[1], self.z - c[2]
        if turn:
            t = math.radians(turn); x, y = x * math.cos(t) + y * math.sin(t), -x * math.sin(t) + y * math.cos(t)
        r = (r, r, r) if isinstance(r, (int, float)) else r
        k0 = np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2 + (z / r[2]) ** 2) + 1e-6
        k1 = np.sqrt((x / r[0] ** 2) ** 2 + (y / r[1] ** 2) ** 2 + (z / r[2] ** 2) ** 2) + 1e-6
        return k0 * (k0 - 1) / k1

    def limb(self, a, b, ra, rb):
        d = np.subtract(b, a)
        t = np.clip(((self.x - a[0]) * d[0] + (self.y - a[1]) * d[1] + (self.z - a[2]) * d[2]) / (d @ d), 0, 1)
        return np.sqrt((self.x - a[0] - d[0] * t) ** 2 + (self.y - a[1] - d[1] * t) ** 2 + (self.z - a[2] - d[2] * t) ** 2) - (ra + (rb - ra) * t)

    def mesh(self, d, adapt=.0):
        import openvdb as vdb
        g = vdb.FloatGrid(3 * self.voxel)
        g.copyFromArray(np.clip(d, -3 * self.voxel, 3 * self.voxel).astype(np.float32), tolerance=0)
        g.transform = vdb.createLinearTransform(self.voxel)
        v, tri, quad = g.convertToPolygons(0, adapt)
        return v + self.lo, np.asarray(tri), np.asarray(quad)


def lion(voxel=.045):
    """石獅踩球，臉朝 +X，高約 4.3。"""
    import functools
    c = Clay((-2.9, -1.7, -.05), (3.3, 1.7, 4.7), voxel)
    blend = lambda parts, r: functools.reduce(lambda a, b: smin(a, b, r), parts)
    both = lambda f: np.minimum(f(1), f(-1))
    d = blend([c.limb((-1.3, 0, 1.15), (.35, 0, 2.55), .98, .92), both(lambda g: c.ball((-1.25, g * .72, .85), (.95, .45, .85))), both(lambda g: c.limb((-.9, g * .85, .3), (-.1, g * .9, .25), .32, .28)),
               c.limb((.55, -.55, 2.3), (.75, -.62, .35), .42, .30), c.limb((.55, .55, 2.3), (1.35, .45, 1.75), .42, .30)], .25)
    paws = blend([c.ball((x, y, z), .17) for x0, y0, z in ((.98, -.62, .2), (.12, .9, .2), (.12, -.9, .2), (1.62, .42, 1.62)) for x, y in ((x0, y0 - .2), (x0 + .05, y0), (x0, y0 + .2))], .05)
    d = smin(d, paws, .10)
    head = blend([c.ball((.95, 0, 3.35), (.98, .98, .92)), c.ball((1.75, 0, 3.02), (.55, .66, .34)), c.ball((1.6, 0, 2.52), (.52, .55, .2))], .14)
    head = smax(head, -c.ball((2.05, 0, 2.72), (.62, .50, .13)), .05)
    head = smin(head, blend([c.ball((2.22, 0, 3.22), (.20, .27, .17)), both(lambda g: c.ball((2.12, g * .27, 3.12), .16))], .06), .05)
    head = smin(head, both(lambda g: c.limb((1.95, g * .18, 3.70), (1.45, g * .82, 3.92), .15, .11)), .06)
    head = smin(head, both(lambda g: c.ball((1.78, g * .42, 3.48), .19)), .03)
    head = smin(head, both(lambda g: c.ball((2.12, g * .27, 2.62), (.07, .06, .12))), .02)
    head = smin(head, both(lambda g: c.ball((.95, g * 1.0, 3.62), (.30, .14, .36))), .06)
    tail = blend([c.limb((-1.9, 0, 1.6), (-2.1, 0, 2.6), .28, .38), c.ball((-2.0, 0, 3.0), (.42, .5, .55)), c.limb((-2.0, 0, 3.1), (-1.8, 0, 3.8), .28, .06)], .15)
    collar = c.limb((1.15, 0, 2.05), (1.2, 0, 2.02), .22, .22)
    d = np.minimum(smin(smin(d, head, .15), tail, .15), np.minimum(collar, c.ball((1.55, .45, .82), .84)))
    d = np.minimum(d, np.maximum(np.abs(c.z - .02) - .05, np.maximum(np.abs(c.x) - 2.6, np.abs(c.y) - 1.3)))
    return c.mesh(np.maximum(d, -c.z), .1)


def lion_curls():
    """鬃毛：頭頂到後頸一顆一顆的捲毛。"""
    out = []
    for i in range(230):
        t = 1 - 2 * (i + .5) / 230
        a, q = i * 2.399963, math.sqrt(1 - t * t)
        dx, dy, dz = q * math.cos(a), q * math.sin(a), t
        if dx < .22 and dz > -.85:
            out.append((.95 + dx * 1.04, dy * 1.06, 3.3 + dz * 1.02, .165))
    return out


def saint(voxel=.045):
    """步道兩旁的立像，高約 2.1。"""
    c = Clay((-.6, -.7, -.05), (.7, .7, 2.3), voxel)
    fold = .025 * np.sin(np.arctan2(c.y, c.x) * 11 + c.z * 2)
    d = smin(c.limb((0, 0, .15), (0, 0, 1.45), .44, .3), c.limb((-.02, -.24, 1.5), (-.02, .24, 1.5), .18, .18), .12) + fold
    d = smin(d, np.minimum(c.limb((0, .36, 1.4), (.28, .1, 1.15), .15, .11), c.limb((0, -.36, 1.4), (.28, -.1, 1.15), .15, .11)), .08)
    d = smin(d, c.limb((0, 0, 1.6), (0, 0, 1.75), .12, .11), .06)
    d = np.minimum(d, smin(c.ball((.03, 0, 1.9), (.18, .16, .22)), c.ball((-.03, 0, 2.1), .11), .05))
    d = np.minimum(d, c.ball((0, 0, .08), (.55, .55, .16)))
    return c.mesh(np.maximum(d, -c.z), .3)


def cached(name):
    path = os.path.join(HERE, 'data', f'sculpt_{name}.npz')
    if not os.path.exists(path) or os.path.getmtime(path) < max(os.path.getmtime(os.path.join(HERE, f)) for f in ('sculpt.py', 'buddha.py')):
        import buddha as statue
        v, tri, quad = statue.buddha() if name == 'buddha' else globals()[name]()
        np.savez_compressed(path, v=v.astype(np.float32), tri=tri, quad=quad)
    d = np.load(path)
    return d['v'], d['tri'], d['quad']


def make_object(name, key, mat, extra=()):
    """extra 是要併進去的小球 (x, y, z, 半徑)。"""
    import bpy
    v, tri, quad = cached(key)
    faces = [f[::-1] for f in tri.tolist()] + [f[::-1] for f in quad.tolist()]
    v = v.tolist()
    if extra:
        import bmesh
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
        bv, bf = [tuple(p.co) for p in bm.verts], [[p.index for p in f.verts] for f in bm.faces]
        bm.free()
        for x, y, z, r in extra:
            o = len(v)
            v += [(x + a * r, y + b * r, z + c * r) for a, b, c in bv]
            faces += [[o + i for i in f] for f in bf]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], faces)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.materials.append(mat)
    me.update()
    return me


if __name__ == '__main__':
    import sys
    import time
    import bpy
    from mathutils import Vector
    sys.path.insert(0, HERE)
    out, key = sys.argv[sys.argv.index('--') + 1:][:2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = bpy.data.materials.new('m'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.17, .10, .108, 1); b.inputs['Roughness'].default_value = .6
    t = time.time()
    me = make_object('x', key, m, __import__('buddha').curls() if key == 'buddha' else lion_curls() if key == 'lion' else ())
    print('TIME sculpt', round(time.time() - t, 1), len(me.polygons), [round(max(p.co[i] for p in me.vertices), 2) for i in range(3)])
    sc = bpy.context.scene
    ob = bpy.data.objects.new('x', me); sc.collection.objects.link(ob)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.6, .7, .9, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .7
    sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 4; so = bpy.data.objects.new('s', sun); so.rotation_euler = (math.radians(48), 0, math.radians(70)); sc.collection.objects.link(so)
    sc.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
    for d in p.devices: d.use = d.type == 'METAL'
    sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = 'GPU', 32, True
    size = max(me.vertices, key=lambda q: q.co.z).co.z
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
    sc.render.resolution_x = sc.render.resolution_y = 620
    shots = {'front': ((3.0, 0, .35), (0, 0, .5), 60), 'three': ((2.2, -2.0, .45), (0, 0, .5), 60)}
    if key == 'buddha':
        # photo 和使用者那張照片同一個站位、同一個取景
        shots['photo'] = ((60 / 17.2, 0, -3.8 / 17.2), (.05, 0, .485), 124)
        shots['face'] = ((1.6, -.12, .55), (0, 0, .83), 130)
        bpy.ops.mesh.primitive_cylinder_add(radius=7.8, depth=4, location=(0, 0, -2.0), vertices=96)
    for n, (pos, look, lens) in shots.items():
        cam.location = Vector(pos) * size; cam.data.lens = lens
        cam.rotation_euler = (Vector(look) * size - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f'{out}/{key}_{n}.png'; bpy.ops.render.render(write_still=True)
