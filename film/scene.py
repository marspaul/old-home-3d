"""用法：Blender -b ../blender/old_home.blend --python scene.py  → 產生 film.blend"""
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'blender')]
import city, geo, landmarks, life, look, nature, roads, schools  # noqa: E401,E402
from kit import Kit  # noqa: E402

t0 = time.time()
log = lambda *a: print('STAGE', round(time.time() - t0, 1), *a, flush=True)
for o in list(bpy.data.objects):
    if o.name.split('__')[0] in ('y09', 'y09_16', 'y16') or o.name == 'palette' or o.name.startswith('lamp_'):
        bpy.data.objects.remove(o)
uv = look.add_materials()
mats = {m.name: m for m in bpy.data.materials}
mats['foliage'], mats['ground_cover'] = look.foliage(), look.ground_cover()
land = geo.Land()
landmarks.level(land)
schools.level(land)
city.MINE |= set(schools.STYLE) | {e['id'] for e in land.ways if 'building' in e['tags'] and any(landmarks.zone(*np.array(p), -2) for r in land.rings(e) for p in r)}
log('terrain')
lines = landmarks.clear(roads.prepare(land), land)
land.carve([(pts, half) for kind, half, pts, _ in lines if kind != 'steps'])
# 路面高度改讀壓好的地形，路口兩條路才會一樣高
for n, (kind, half, pts, t) in enumerate(lines):
    if kind != 'steps':
        a = np.array(pts)
        lines[n] = (kind, half, [(x, y, float(h)) for (x, y, _), h in zip(pts, land.z(a[:, 0], a[:, 1]))], t)
near = roads.crossing_test(lines)
k = Kit(uv)
with k.part('film_road'):
    roads.build(k, lines, near)
log('roads', len(lines))

occ = nature.Occupied()
for kind, half, pts, _ in lines:
    for p in pts:
        occ.disc(p, half + 1.8)
landmarks.reserve(occ)
schools.reserve(occ)
cell = {}
for kind, half, pts, _ in lines:
    if kind in roads.LAYER and kind != 'pedestrian':
        for x, y, _ in pts:
            cell.setdefault((int(x // 10), int(y // 10)), []).append((x, y, half + 2.5))


def front(p):
    i, j = int(p[0] // 10), int(p[1] // 10)
    return any((x - p[0]) ** 2 + (y - p[1]) ** 2 < r * r for a in (-1, 0, 1) for b in (-1, 0, 1) for x, y, r in cell.get((i + a, j + b), ()))


with k.part('film_city'):
    taken, count = city.build(k, land, front)
for e in land.ways:
    if 'building' in e['tags']:
        for r in land.rings(e):
            occ.poly(r)
log('houses', count)

tag = lambda *pairs: lambda t: any(t.get(a) in b for a, b in pairs)
masks = {
    'wood': land.mask(tag(('natural', ('wood', 'heath', 'scrub')), ('landuse', ('forest',)))),
    'park': land.mask(tag(('leisure', ('park', 'garden', 'playground')), ('landuse', ('village_green', 'recreation_ground', 'cemetery')))),
    'school': land.mask(tag(('amenity', ('school', 'university', 'college', 'hospital')))),
    'grass': land.mask(tag(('landuse', ('grass',)), ('natural', ('grassland',)))),
    'farm': land.mask(tag(('landuse', ('farmland', 'orchard')))),
    'bare': land.mask(tag(('landuse', ('construction', 'brownfield', 'greenfield')))),
}
geo.stamp(masks['school'], schools.CHSH)
masks['open'] = land.mask(tag(('leisure', ('pitch', 'track', 'swimming_pool')), ('amenity', ('parking',)), ('natural', ('water',)))) | masks['farm'] | masks['bare'] | masks['grass']
gy, gx = np.gradient(land.h, geo.STEP)
busy = geo.blur(taken.astype(float), 14)
for w in geo.WOODS:
    geo.stamp(masks['wood'], w)
low = geo.blur(land.h, 10)
# 衛星描圖範圍以外的南邊和東邊：夠陡、附近沒房子的當成樹林（推測）
beyond = (geo.GY < -1500) | (geo.GX > 1150)
masks['wood'] |= beyond & (low > 15) & (np.hypot(gx, gy) > .10) & (busy < .06)
masks['wood'] &= (busy < .16) & ~masks['open'] & ~masks['park'] & ~masks['school']
masks['hill'] = (low > 22) & (np.hypot(gx, gy) > .07) & ~masks['wood']
masks['wood'] &= geo.rect_dist(geo.GX, geo.GY) > 6

with k.part('film_land'):
    for e in land.ways:
        t = e['tags']
        mat = 'water' if t.get('natural') == 'water' or t.get('leisure') == 'swimming_pool' else 'pitch_red' if t.get('leisure') == 'track' else 'pitch_green' if t.get('leisure') == 'pitch' and t.get('sport') not in ('baseball', 'softball', 'soccer') else 'asphalt' if t.get('amenity') == 'parking' and t.get('parking') != 'underground' else None
        if not mat:
            continue
        for r in land.rings(e):
            z = land.z(np.array([p[0] for p in r]), np.array([p[1] for p in r]))
            if geo.rect_dist(*np.mean(r, 0)) == 0 or z.max() - z.min() > 5:
                continue
            if mat != 'water' and z.max() - z.min() < 3:
                m = np.zeros(land.h.shape, bool); geo.stamp(m, r); land.h[m] = np.median(z) - .1
            k.flat_poly(r, float(np.median(z)) + (.05 if mat != 'water' else .12), mat)

steep = (low > 12) & (np.hypot(gx, gy) > .06) & (busy < .1)
masks['hill'] |= steep & (masks['school'] | masks['bare'])
for name in ('school', 'bare'):
    masks[name] &= ~steep
masks['open'] &= ~masks['hill']
blocked = masks['hill'] | masks['wood'] | masks['open'] | masks['park'] | masks['school']
with k.part('film_infill'):
    log('infill', city.infill(k, land, lines, occ, blocked, front))

# 補完房子還是空著的地方，當成草地和雜木（推測）
i, j = ((geo.GX - geo.X0) / nature.RES).astype(int), ((geo.GY - geo.Y0) / nature.RES).astype(int)
used = occ.m[np.minimum(j, occ.m.shape[0] - 1), np.minimum(i, occ.m.shape[1] - 1)]
empty = (geo.blur(used.astype(float), 13) < .07) & ~blocked & (geo.rect_dist(geo.GX, geo.GY) > 6)
masks['wood'] |= empty & (low > 15)
masks['hill'] |= empty & (low <= 15)

palms = landmarks.build(k, land, mats)
with k.part('film_school'):
    schools.build(k, land, palms)
log('landmarks')
log('life', life.build(k, land, lines, near, occ, uv, mats))
nature.place_bush(mats, [(*landmarks.to_xy(u, sv * v), z, s) for sv in (-1, 1) for u, v, z, s in ((41.5, 12.6, 55.2, 1.15), (47, 13.5, 55, 1.0), (47.5, 19, 55, 1.05), (37, 14.6, 56.2, .8))])
k.flush(mats)
nature.ground(land, masks, mats['ground_cover'])
nature.far(land, mats['ground_cover'], mats)
log('ground')
log('trees', nature.forest(land, occ, masks, lines, mats))
for m in bpy.data.materials:
    if m.use_nodes and m.users:
        look.weather(m); look.haze(m)
look.sky()
np.savez_compressed(os.path.join(HERE, 'data', 'land.npz'), h=land.h, wood=masks['wood'])
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'film.blend'), compress=False)
log('saved', sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'))
