"""掃出家門口附近狗狗能走的地方。Blender -b old_home.blend --python dogs_grid.py
每格存地面高度（0 = 不能走，其他 = 高度 × 200 + 1）。"""
import math
import os

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

X, Y, CELL, NX, NY = -14., -2.6, .2, 175, 95
ERAS = {'2009': ('home', 'city', 'y09', 'y09_16'), '2016': ('home', 'city', 'y16', 'y09_16', 'y16_24'), 'now': ('home', 'city', 'y24', 'y16_24')}
SKIP = ('palette', 'wire', 'leaf', 'mark_')
trees, seen = {}, set()
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    group, mat = o.name.split('__')[0], o.name.split('__')[-1]
    seen.add(group)
    if group == 'palette' or mat.startswith(SKIP):
        continue
    m = o.matrix_world
    verts, polys = trees.setdefault(group, ([], []))
    n = len(verts)
    verts += [m @ v.co for v in o.data.vertices]; polys += [[n + i for i in p.vertices] for p in o.data.polygons]
print('GRID 分組', sorted(seen))
trees = {k: BVHTree.FromPolygons(*v) for k, v in trees.items()}
out = {}
for era, groups in ERAS.items():
    ts = [trees[g] for g in groups if g in trees]
    h = np.zeros((NY, NX), np.uint8)

    def cast(p, d, far):
        best = None
        for t in ts:
            q = t.ray_cast(p, d, far)
            if q[0] is not None and (best is None or q[3] < best[3]):
                best = q
        return best
    for j in range(NY):
        for i in range(NX):
            p = Vector((X + (i + .5) * CELL, Y + (j + .5) * CELL, 1.9))
            q = cast(p, Vector((0, 0, -1)), 3)
            if q is None or q[0].z > .6 or q[0].z < -.2:
                continue
            low, ok, inside = Vector((p.x, p.y, q[0].z + .22)), True, 0
            for a in range(8):
                d = Vector((math.cos(a * math.pi / 4), math.sin(a * math.pi / 4), 0))
                r = cast(low, d, 6 if a % 2 == 0 else .2)
                if r and r[3] < .2:
                    ok = False; break
                inside += bool(r and a % 2 == 0 and r[1].dot(d) > .3)
            ok = ok and inside < 3
            if ok:
                h[j, i] = 1 + round(max(0, q[0].z) * 200)
    out['era_' + era] = h
    missing = [g for g in groups if g not in trees]
    assert not missing, missing
    print('GRID', era, '可走', int((h > 0).sum()), '/', h.size)
    for j in range(24, -1, -1):
        print('GRID', f'{Y + (j + .5) * CELL:5.1f}', ''.join('#' if v == 0 else '.' if v < 12 else '+' for v in h[j, 55:115]))
np.savez_compressed(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dogs_grid.npz'), x=X, y=Y, cell=CELL, nx=NX, ny=NY, **out)
