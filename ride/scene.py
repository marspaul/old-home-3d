"""用法：Blender -b ../blender/old_home.blend --python scene.py → web/public/ride/ 的分塊檔
沿用空拍版的地形、道路、地標，換上騎車高度看得到的街屋，再切成 100 公尺一塊。"""
import gc
import inspect
import json
import math
import os
import random
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'film'), os.path.join(HERE, '..', 'blender')]
import materials, props, street  # noqa: E401,E402


def streetlight(k, p, deg):
    with k.at(*p):
        props.lamp_post(k, (0, 0), deg, 7.2, light=False, foot='flare', stripe=None)


def utility_pole(k, p):
    props.concrete_pole(k, *p, 10.5)
    for z in (9.0, 10.0):
        k.box(p[0] - .8, p[0] + .8, p[1] - .05, p[1] + .05, z, z + .1, 'steel')


street.streetlight, street.utility_pole = streetlight, utility_pole
import city, geo, landmarks, life, look, nature, roads, schools  # noqa: E401,E402
import chsh, clearway, clutter, detail, extras, houses, lights, pack, pool, vehicles  # noqa: E401,E402
from kit import Kit  # noqa: E402

gc.disable()   # 幾百萬個小物件，自動回收會越掃越慢


def fast_face(self, pts, mat, normal=None):
    """跟 Kit.face 一樣，只是不用 Vector，街屋的面太多。"""
    x = y = z = 0
    a = pts[-1]
    for b in pts:
        x += a[1] * b[2] - a[2] * b[1]; y += a[2] * b[0] - a[0] * b[2]; z += a[0] * b[1] - a[1] * b[0]; a = b
    if normal is not None and x * normal[0] + y * normal[1] + z * normal[2] < 0:
        pts = pts[::-1]; x, y, z = -x, -y, -z
    ln = math.sqrt(x * x + y * y + z * z)
    if ln < 1e-9:
        return
    s = self.uv_scale.get(mat, 1.0)
    if abs(z / ln) > .8:
        uv = [(p[0] / s, p[1] / s) for p in pts]
    else:
        h = math.hypot(x, y); tx, ty = -y / h / s, x / h / s
        uv = [(p[0] * tx + p[1] * ty, p[2] / s) for p in pts]
    v, f, u = self.flat.setdefault((self.group, mat), ([], [], []))
    n = len(v); m = self.m
    v.extend([tuple(p) for p in pts] if m == IDENTITY else [tuple(m @ Vector(p)) for p in pts]); f.append(tuple(range(n, n + len(pts)))); u.extend(uv)
    self.count += 1
    self.seq.setdefault((self.group, mat), []).append(self.count)


IDENTITY = Matrix.Identity(4)
Kit.face = fast_face


def flush(self, materials):
    """邊建邊放掉暫存，不然網格和清單同時佔記憶體。"""
    self.seq.clear()
    for smooth, store in ((False, self.flat), (True, self.smooth)):
        while store:
            (group, mat), (v, f, u) = store.popitem()
            me = bpy.data.meshes.new(f'{group}__{mat}'); me.from_pydata(v, [], f)
            me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(u, np.float32).ravel())
            me.materials.append(materials[mat])
            if smooth:
                me.polygons.foreach_set('use_smooth', [True] * len(f))
            me.update(); bpy.context.scene.collection.objects.link(bpy.data.objects.new(me.name, me)); del v, f, u
    for i, p in enumerate(self.lamps):
        e = bpy.data.objects.new(f'lamp_{i}', None); e.location = p; bpy.context.scene.collection.objects.link(e)


Kit.flush = flush
Kit.place = lambda self, p: tuple(p) if self.m == IDENTITY else tuple(self.m @ Vector(p))
t0 = time.time()
log = lambda *a: print('STAGE', round(time.time() - t0, 1), *a, flush=True)
look.EXTRA.update({
    **chsh.MATS,
    **{f'room_{t}{i}': ('#33444a', .1, 0, None, 1) for t in ('shop', 'home') for i in range(12)}, 'prop': ('#888888', .7, 0, None, 1), 'aircon': ('#ffffff', .6, 0, None, 1),
    'decal_patch': ('#7d7c7c', .95, 0, None, 1), 'decal_manhole': ('#7d7c7c', .9, 0, None, 1), 'decal_damage': ('#7d7c7c', .95, 0, None, 1),
    'tile_floor_a': ('#8d6a5c', .6, 0, 'tile_brown', 1.4), 'asphalt': ('#7d7c7c', .95, 0, 'asphalt', 5.0), 'tile_floor_b': ('#b9b4a8', .55, 0, 'tile', 2.0), 'plastic': ('#2b2b2c', .75, 0, None, 1), 'headlamp': ('#dfe6ea', .08, 0, None, 1), 'metal_dark': ('#4a4b4d', .5, .3, None, 1), 'seat': ('#232324', .55, 0, None, 1), 'signal_orange': ('#e07a1c', .3, 0, None, 1), 'dragon': ('#eabb52', .42, .1, 'concrete', 1.3), 'rock_red': ('#94706c', .8, 0, 'concrete', 2.5), 'tongue': ('#c8201c', .4, 0, None, 1), 'ink': ('#26231f', .9, 0, None, 1), 'letter_red': ('#c8371f', .6, 0, None, 1), 'stone_block': ('#a99e80', .9, 0, 'concrete', 2.0), 'cardboard': ('#a9855a', .95, 0, None, 1), 'frame_green': ('#4f7a68', .6, 0, None, 1),
    'bike_white': ('#e9e9e4', .4, 0, None, 1), 'bike_yellow': ('#f2b705', .4, 0, None, 1),
    **{f'{p}_{n}': (c, .5, 0, None, 1) for p in ('sgn', 'sgp') for n, c in dict(red='#b3261e', navy='#22417f', green='#1f6b45', yellow='#f0c21b', white='#efece2', orange='#d9691a', teal='#1f7f85', cream='#eadfb8').items()}})

for o in list(bpy.data.objects):
    if o.name.split('__')[0] in ('y09', 'y09_16', 'y16') or o.name == 'palette' or o.name.startswith('lamp_'):
        bpy.data.objects.remove(o)
uv = look.add_materials()
mats = {m.name: m for m in bpy.data.materials}
for n in ('foliage', 'ground_cover'):
    mats[n] = bpy.data.materials.new(n)

puts, trees = [], []
life.put = lambda mesh, x, y, z, deg, s=1: puts.append((mesh.name, x, y, z, deg, s))
nature.scatter = lambda name, mesh, pts: trees.extend((name, *map(float, p)) for p in pts)
ball = []
nature.place_bush = lambda m, spots: ball.extend(spots)
tiny = lambda name, *a: bpy.data.meshes.new(name)
nature.tree_mesh = tiny
# 路上行駛的車由網頁自己動，這裡只留停在路邊的
src = inspect.getsource(life.traffic)
moving = "step = {'primary': .10, 'secondary': .085, 'tertiary': .06}.get(kind, .012)"
assert moving in src
src = src.replace(moving, 'step = 0')
for a, b in (('j * .72 - 1.2', 'j * .86 - 1.4'), ('head - 90 * sg + rnd.uniform(-14, 14)', 'head - 90 * sg + n % 13 - 6 + rnd.uniform(-1.5, 1.5)')):   # 機車一排排好，不要交叉
    assert src.count(a) == 1, a
    src = src.replace(a, b)
exec(compile(src, 'traffic', 'exec'), life.__dict__)

code = open(os.path.join(HERE, '..', 'film', 'scene.py')).read()
start, end = code.index('land = geo.Land()'), code.index('for m in bpy.data.materials:')
body = code[start:end]
# 九龍池廣場南側開一個口，鋪一條路接上參道；出口的位置照地圖上參道的起點推測
src = inspect.getsource(landmarks.precinct)
swap = [('-104 + 200 * i / 50', '-104 + 189 * i / 50')]
cut = lambda a, b: src[src.index(a):src.index(b)]
swap.append((cut('        for i in range(9):\n            v = -17.6', '        for sv in (-1, 1):\n            stairs(k, 82, 91'), '        pool.gallery(k)\n'))
swap.append((cut('            k.prism([(82, sv * 19.9)', '        k.flat_poly([(82, -28)'), ''))
swap.append((cut('        k.flat_poly([(82, -28)', '        with k.at(PC[0] + .8'), '        pool.floor(k)\n'))
swap.append((cut("    put('saint_fountain'", '    walk(k, land, saint)'), '    pool.place(mats, put)\n'))
for a, b in swap:
    assert src.count(a) == 1, a
    src = src.replace(a, b)
landmarks.pool, landmarks.fountain = pool, pool.fountain
exec(compile(src, 'precinct', 'exec'), landmarks.__dict__)
old_level = landmarks.level


def level(land):
    """池子是往下挖的，地形也要讓開。"""
    old_level(land)
    u, v = landmarks.to_uv(geo.GX, geo.GY)
    d = np.hypot(u - pool.CU, v - pool.CV); land.h[d < 17] = np.minimum(land.h[d < 17], landmarks.PLAZA - 1.6)
    # 牌樓前後鋪平成一路緩坡：參道 → 門 → 卦山路
    x, y = landmarks.arch_uv(geo.GX, geo.GY); G = landmarks.GATE
    d = np.hypot(np.maximum(np.abs(x) - 14, 0), np.maximum(np.maximum(-23 - y, y - 12), 0))
    land.h += (np.interp(y, [-23, -10, G[0], G[1]], [39.55, G[2] - .15, G[2] - .15, G[3] - .1]) - land.h) * (1 - geo.smooth(d, 1, 8))
    land.h[(np.abs(x) < 10) & (y > -2.5) & (y < 6)] -= 1.0; land.h[(np.abs(x) < 13) & (y >= 6) & (y < 9.5)] -= .3     # 平台和石階底下的土壓低，才不會冒出來


landmarks.level = level
old_carve = geo.Land.carve


def carve(land, roads):     # 鋪路會把附近的地墊平，池子要再挖一次
    old_carve(land, roads)
    u, v = landmarks.to_uv(geo.GX, geo.GY); d = np.hypot(u - pool.CU, v - pool.CV); land.h[d < 15.5] = np.minimum(land.h[d < 15.5], landmarks.PLAZA - 1.6)


geo.Land.carve = carve
# 大牌樓：石階縮短、每個門前面加一條斜坡道，三個門都騎得過去（實際有沒有坡道不確定）
landmarks.GATE = (2.2, 10.0, 37.15, 35.35)     # 坡頂、坡底的前後位置，坡頂、坡底的高度
landmarks.in_gate = lambda x, y: (lambda a, b: abs(a) < 14.5 and -22 < b < 13.5)(*landmarks.arch_uv(x, y))
src = inspect.getsource(landmarks.big_arch)
i, j = src.index('        z1 = min(low) - z'), src.index("        k.box(-13, 13, -4.5, 3.4")
src = src[:i] + '''        y0, y1, _, bottom = GATE
        z1 = bottom - z; n = 11; L = y1 - y0
        lanes = ((-9.05, -5.55), (-2.3, 2.3), (5.55, 9.05))
        for i in range(n):
            k.box(-13, 13, y0 + L * i / n, y0 + L * (i + 1) / n + .02, z1 - 1.5, z1 * (i + 1) / n, 'granite', 'b')
        for a, b in lanes:
            for i in range(n):     # 切短：地面判斷是看每一片的中心高度
                u0, u1 = i / n, (i + 1) / n
                k.face([(a, y0 + L * u0, z1 * u0 + .012), (b, y0 + L * u0, z1 * u0 + .012), (b, y0 + L * u1, z1 * u1 + .012), (a, y0 + L * u1, z1 * u1 + .012)], 'paver', (0, 0, 1))
            for e, sg in ((a, -1), (b, 1)):
                k.face([(e, y0, .012), (e, y1, z1 + .012), (e, y1, z1 - .3), (e, y0, -.3)], 'granite', (sg, 0, 0))
''' + src[j:].replace('k.box(-13, 13, -4.5, 3.4,', 'k.box(-13, 13, -7.4, y0,')
assert src.count('z = 37.9') == 1
a = 'a, b = arch_curve(cx, w, spring, 0), arch_curve(cx, w, spring, 0, .48)'
assert src.count(a) == 1
src = src.replace(a, 'a, b = arch_curve(cx, w - .04, spring, 0), arch_curve(cx, w, spring, 0, .48)')
exec(compile(src.replace('z = 37.9', 'z = GATE[2]'), 'big_arch', 'exec'), landmarks.__dict__)
# 教室的窗戶：窗框有深度、看得到裡面
src = inspect.getsource(schools.block)
for a, b in (("gl(x + 1.8, x + g - .4, b + 1.0, b + 2.6, 'frame_white'); gl(x + 1.9, x + g - .5, b + 1.1, b + 2.5, 'glass', .02)", "pane(k, q, s, x + 1.8, x + g - .4, b + 1.0, b + 2.6, i + f)"),
             ("""gl(x + .55, x + g - .55, b + .95, b + 2.75, 'frame_white')
                        for j in range(3):
                            a = x + .62 + (g - 1.24) * j / 3
                            gl(a + .03, a + (g - 1.24) / 3 - .03, b + 1.02, b + 2.68, ('glass', 'glass_lit_a', 'glass_lit_b')[(i + j + f) % 3], .02)""", "pane(k, q, s, x + .55, x + g - .55, b + .95, b + 2.75, i + f)")):
    assert src.count(a) == 1, a
    src = src.replace(a, b)
a = "                    if inset[s] and f:\n"
assert src.count(a) == 1
src = src.replace(a, '''                    if inset[s]:   # 走廊的燈、班級牌、女兒牆上的扶手、排水管
                        k.box(x + g * .3, x + g * .7, face + s * .95, face + s * 1.1, b + fh - .5, b + fh - .42, 'frame_white')
                        if i % 3 == 0:
                            k.box(x + 1.62, x + 1.66, face, face + s * .42, b + 2.28, b + 2.52, 'arch_white'); gl(x + .62, x + .98, b + 1.25, b + 1.95, 'glass', .02); gl(x + 1.36, x + 1.42, b + .95, b + 1.1, 'steel', .02)
                        if f:
                            k.tube((x + .1, e - s * .08, b + 1.2), (x + g - .1, e - s * .08, b + 1.2), .03, 'steel', 6)
                        if i % 4 == 2:
                            k.tube((x + .34, e - s * .22, b), (x + .34, e - s * .22, b + fh), .055, 'frame_white', 6)
''' + a)
schools.pane = houses.pane
exec(compile(src, 'block', 'exec'), schools.__dict__)
schools.perimeter = clearway.perimeter
chsh.install()


def zs_at():
    """大門開口對準地圖上的車道，往校內退到不壓中山路。"""
    t, u = math.radians(58), (.942, -.336); x, y = -364.7 + 1.4 * math.cos(t), -103.3 + 1.4 * math.sin(t)
    return clearway.gate_spot(x, y, 58, (-7.6, 4.6, -2.2, 1.8), u)


def zs_side(k, land):
    """校門退到車道上不壓馬路的位置，兩邊圍牆跟著中山路轉彎。"""
    (gx, gy), t = zs_at(), math.radians(58)
    for a, sg, length in ((4.2, 1, 22), (-7.5, -1, 22)):
        clearway.side_fence(k, land, (gx + a * math.cos(t), gy + a * math.sin(t)), (sg * math.cos(t), sg * math.sin(t)), length, landmarks.rail)


src = inspect.getsource(schools.zs_gate)
a = src[src.index('        for a, b in ((4.2, 26)'):src.index("        k.box(-7.5, -6.3")]
src = src.replace(a, '')
a = "    x, y = spot('zs', -121, 10)\n"
assert src.count(a) == 1
assert src.count('z, 70)') == 1
src = src.replace('z, 70)', 'z, 58)').replace(a, "    x, y = zs_at()\n") + '    zs_side(k, land)\n'
schools.zs_at, schools.zs_side = zs_at, zs_side
exec(compile(src, 'zs_gate', 'exec'), schools.__dict__)
prep = 'lines = landmarks.clear(roads.prepare(land), land)'
assert prep in body
body = body.replace(prep, prep + '\nextras.plaza_exit(lines); extras.gate_way(lines); houses.set_fine(lines, [(-32, 6), (-595, -406), (-310, -567), (-232, -708), (-241, -55), (296, 114), (-331, -1232), (-243, -1258), (-203, -1450)])')
hook = 'palms = landmarks.build(k, land, mats)'
assert hook in body
bikes = []
body = body.replace(hook, 'log("windows", houses.tally, "faces", k.count); extras.build(k, land, lines, near, bikes)\nwith k.part("film_marks"):\n    detail.street(k, lines, near, extras.stations)\nlog("沿路細節", detail.tally)\n' + hook)
# 房子讓開馬路、停車場和球場照地形鋪
for a, b in (('near = roads.crossing_test(lines)\n', 'near = roads.crossing_test(lines); clearway.setup(lines); houses.land = land\n'),
             ('or z.max() - z.min() > 5:', 'or mat == "water" and z.max() - z.min() > 5:'),
             (body[body.index("            if mat != 'water' and z.max()"):body.index("steep = (low > 12)")], "            if mat == 'water':\n                k.flat_poly(r, float(np.median(z)) + .12, mat)\n            else:\n                clearway.drape(k, land, r, mat)\n\n"),
             ("log('houses', count)", "log('houses', count, clearway.tally)"), ("log('infill', ", "log('infill', clearway.tally, ")):
    assert body.count(a) == 1, a
    body = body.replace(a, b)
src = inspect.getsource(city.build); a = 'for ring in land.rings(e):'
assert src.count(a) == 1
exec(compile(src.replace(a, 'for ring in clearway.rings(land.rings(e)):'), 'city_build', 'exec'), city.__dict__)
src = inspect.getsource(city.infill); a = '                    house(k, poly, float('
assert src.count(a) == 1
exec(compile(src.replace(a, '                    poly = clearway.fit(poly)\n                    if not poly:\n                        continue\n' + a), 'infill', 'exec'), city.__dict__)
city.clearway = clearway
exec(compile(body, 'film_scene', 'exec'), globals())
log('built', len(puts), 'puts', len(trees), 'trees', len(houses.scooters), 'arcade scooters')
rnd = random.Random(3)
for x, y, z, deg in houses.scooters:
    puts.append((f'scooter{rnd.randrange(5)}', x, y, z, deg, 1))
clutter.load(mats['prop']); puts += detail.goods
b = life.bake('dock_bike', uv, mats, extras.bike)
puts += [(b.name, *p, 1) for p in bikes]
FORM = dict(sedan='sedan', classic='sedan', suv='suv', wagon='suv', mpv='van', hatch='hatch')
for sort, paint, kind, x, y, z, deg in json.load(open(os.path.join(HERE, 'home_cars.json'))):
    name = f'{sort}_{paint}' + (f'_{FORM.get(kind, "sedan")}' if sort == 'car' else '')
    if name not in bpy.data.meshes:
        (vehicles.car(name, mats, paint, FORM.get(kind, 'sedan')) if sort == 'car' else vehicles.scooter(name, mats, paint)).name = name
    if (x, y) not in ((-19.6, 18.2), (-20.6, 16.9)):     # 會插進水果攤的箱子
        puts.append((name, x, y, z, deg, 1))
life.bake('lamp_pole', uv, mats, lights.pole_lamp); life.bake('lamp_park', uv, mats, lights.park_lamp); puts += lights.on_poles(puts)
puts = [p for p in puts if chsh.gate_free(p)]
pack.run(land, lines, near, puts, trees, ball, mats, masks, extras, log)
