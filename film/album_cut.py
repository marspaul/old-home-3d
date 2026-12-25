"""把寫實版模型切成相簿用的零件：Blender -b 檔案.blend --python album_cut.py -- 輸出.npz 群組,群組 [x0 x1 y0 y1]"""
import sys

import bpy
import numpy as np

out, groups, *rect = sys.argv[sys.argv.index('--') + 1:]
groups = groups.split(',')
x0, x1, y0, y1 = map(float, rect or (-1e6, 1e6, -1e6, 1e6))


V, size, loops, mat, grp, names, base = [], [], [], [], [], [], 0
for o in bpy.data.objects:
    g = o.name.split('__')[0]
    if o.type != 'MESH' or g not in groups or not o.data.polygons:
        continue
    me = o.data
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
    M = np.array(o.matrix_world); v = v @ M[:3, :3].T + M[:3, 3]
    n, st = np.empty(len(me.polygons), np.int32), np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get('loop_total', n); me.polygons.foreach_get('loop_start', st)
    li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li)
    mid = np.add.reduceat(v[li], st, 0) / n[:, None]
    keep = (mid[:, 0] > x0) & (mid[:, 0] < x1) & (mid[:, 1] > y0) & (mid[:, 1] < y1)
    if not keep.any():
        continue
    lk = np.repeat(keep, n); li = li[lk]
    used, li = np.unique(li, return_inverse=True)
    name = me.materials[0].name if me.materials and me.materials[0] else o.name
    if name not in names:
        names.append(name)
    V.append(v[used]); size.append(n[keep]); loops.append(li + base); base += len(used)
    mat.append(np.full(keep.sum(), names.index(name))); grp.append(np.full(keep.sum(), groups.index(g)))
extra = {}
if 'film_buddha' in groups:
    d = np.load(__file__.replace('album_cut.py', 'data/land.npz')); extra = dict(land=d['h'], wood=d['wood'])
np.savez(out, v=np.concatenate(V).astype(np.float32), size=np.concatenate(size).astype(np.uint8 if max(s.max() for s in size) < 256 else np.int32), loops=np.concatenate(loops).astype(np.int32),
         mat=np.concatenate(mat).astype(np.int16), grp=np.concatenate(grp).astype(np.int8), names=names, groups=groups, **extra)
print('CUT', out, sum(map(len, size)), '面', len(names), '材質')
