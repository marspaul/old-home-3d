"""車子、機車、路燈、電線桿、行人、灌木。位置都是隨機估的，不是真的有這些人車。"""
import math
import random

import bpy
import numpy as np

import geo
import landmarks
import nature
import roads as rd
import schools
from city import frame, tidy
from kit import Kit
from sculpt import Clay, smin
from street import car, scooter, streetlight, utility_pole

PAINT = ['car_white'] * 5 + ['car_silver'] * 4 + ['car_black'] * 3 + ['car_blue', 'car_gold', 'car_maroon']


def bake(name, uv, mats, draw):
    """把一小組零件合成單一模型，之後重複擺放不佔記憶體。"""
    k = Kit(uv)
    draw(k)
    v, f, mi, smooth, used = [], [], [], [], []
    for store, s in ((k.flat, False), (k.smooth, True)):
        for (_, mat), (a, b, _) in store.items():
            if mat not in used:
                used.append(mat)
            o = len(v)
            v += a; f += [tuple(o + i for i in q) for q in b]
            mi += [used.index(mat)] * len(b); smooth += [s] * len(b)
    return finish(name, v, f, mi, smooth, [mats[m] for m in used])


def finish(name, v, f, mi, smooth, mats):
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', mi); me.polygons.foreach_set('use_smooth', smooth)
    me.update()
    return me


def person(name, mats, shirt, pants, pose, tall=1.0):
    """臉朝 +X。每種布料各雕一塊。"""
    c = Clay((-.5, -.42, -.03), (.75, .42, 1.85), .028)
    swing = {'walk': .24, 'stand': .03, 'sit': 0}[pose]
    drop = .42 if pose == 'sit' else 0
    hip, neck = .92 - drop, 1.42 - drop
    legs, shoes, arms, fore = [], [], [], []
    for g in (-1, 1):
        sw = g * swing
        knee = (.44, g * .11, hip) if pose == 'sit' else (sw * .55 + .03, g * .10, .50)
        foot = (.42, g * .11, .08) if pose == 'sit' else (sw, g * .10, .08)
        legs += [c.limb((0, g * .09, hip), knee, .095, .07), c.limb(knee, foot, .07, .05)]
        shoes.append(c.limb((foot[0] - .03, foot[1], .04), (foot[0] + .13, foot[1], .035), .05, .042))
        elbow = (-sw * .5 - .02, g * .25, neck - .32)
        hand = (elbow[0] + (.26 if pose == 'sit' else .10 + abs(sw) * .3), g * .22, neck - (.42 if pose == 'sit' else .56))
        arms.append(c.limb((0, g * .19, neck - .05), elbow, .062, .05)); fore.append(c.limb(elbow, hand, .042, .034))
    j = lambda parts, r: __import__('functools').reduce(lambda a, b: smin(a, b, r), parts)
    top = j([c.ball((0, 0, hip + .06), (.125, .165, .13)), c.ball((0, 0, neck - .16), (.12, .185, .22)), *arms], .05)
    parts = [(j(legs, .04), pants), (j(shoes, .01), 'black'), (top, shirt),
             (j(fore + [c.limb((0, 0, neck), (.01, 0, neck + .1), .05, .05), c.ball((.015, 0, neck + .22), (.095, .078, .12))], .02), 'skin'), (c.ball((-.018, 0, neck + .25), (.105, .092, .115)), 'black')]
    v, f, mi = [], [], []
    for i, (d, _) in enumerate(parts):
        a, tri, quad = c.mesh(d, .3)
        o = len(v)
        v += (a * tall).tolist()
        q = [[o + n for n in face[::-1]] for face in tri.tolist() + quad.tolist()]
        f += q; mi += [i] * len(q)
    return finish(name, v, f, mi, [True] * len(f), [mats[m] for _, m in parts])


def put(mesh, x, y, z, deg, s=1):
    ob = bpy.data.objects.new(mesh.name, mesh)
    ob.location, ob.rotation_euler, ob.scale = (x, y, z), (0, 0, math.radians(deg)), (s, s, s)
    bpy.context.scene.collection.objects.link(ob)


def traffic(land, lines, near, uv, mats, rnd):
    cars = [bake(f'car{i}', uv, mats, lambda k, p=p, kind=kind: car(k, p, kind)) for i, (p, kind) in enumerate((p, kind) for p in dict.fromkeys(PAINT) for kind in ('sedan', 'wagon'))]
    names = list(dict.fromkeys(PAINT))
    pick = lambda: cars[names.index(rnd.choice(PAINT)) * 2 + rnd.randrange(2)]
    bikes = [bake(f'scooter{i}', uv, mats, lambda k, p=p: scooter(k, p)) for i, p in enumerate(('car_black', 'car_white', 'scooter_red', 'car_silver', 'car_blue'))]
    count = [0, 0]
    for n, (kind, half, pts, t) in enumerate(lines):
        if kind not in rd.LAYER or kind == 'pedestrian' or len(pts) < 5:
            continue
        up = rd.LAYER[kind] + .02
        big = kind in ('primary', 'secondary', 'tertiary')
        one = t.get('oneway') == 'yes'
        step = {'primary': .10, 'secondary': .085, 'tertiary': .06}.get(kind, .012)
        gap = {-1: 0, 1: 0}
        for i in range(1, len(pts) - 1):
            (x, y, z), q = pts[i], pts[i + 1]
            dx, dy = q[0] - x, q[1] - y
            ln = math.hypot(dx, dy)
            if ln < 1 or not rd.outside((x, y)) or math.dist((x, y), landmarks.RED_ARCH) < 13:
                continue
            dx, dy = dx / ln, dy / ln
            head = math.degrees(math.atan2(dy, dx)) - 90
            for sg in (-1, 1):  # 1 是順向、靠右走
                gap[sg] -= ln
                if gap[sg] > 0:
                    continue
                off, turn = sg, 0 if sg > 0 or one else 180
                if rnd.random() < step:
                    d = off * (rnd.choice((1.8, 5.2)) if half > 6 else min(half * .5, 2.2) if big else .2)
                    put(pick(), x + dy * d, y - dx * d, z + up, head + turn + rnd.uniform(-1.5, 1.5)); gap[sg] = 9; count[0] += 1
                elif near(x, y, n) or kind == 'primary':
                    continue
                elif rnd.random() < (.10 if kind != 'service' else .05):
                    d = off * (half - 1.05)
                    put(pick(), x + dy * d, y - dx * d, z + up, head + turn + rnd.uniform(-2, 2)); gap[sg] = 6.2; count[0] += 1
                elif rnd.random() < .06:
                    for j in range(rnd.randint(2, 5)):
                        d, a = off * (half - .8), j * .72 - 1.2
                        put(rnd.choice(bikes), x + dy * d + dx * a, y - dx * d + dy * a, z + up, head - 90 * sg + rnd.uniform(-14, 14)); count[1] += 1
                    gap[sg] = 5
    for e in land.ways:
        if e['tags'].get('amenity') != 'parking' or e['tags'].get('parking') == 'underground':
            continue
        r = tidy(land.rings(e)[0])
        if len(r) < 3 or geo.rect_dist(*np.mean(r, 0)) == 0:
            continue
        t, u0, u1, v0, v1 = frame(r)
        c, s = math.cos(t), math.sin(t)
        for a, row in enumerate(np.arange(v0 + 3.2, v1 - 2.6, 5.4)):
            if a % 3 == 1:
                continue
            for u in np.arange(u0 + 2, u1 - 1.5, 2.6):
                x, y = u * c - row * s, u * s + row * c
                if rnd.random() < .6 and all(bool(geo.inside(r, np.array([x + ex]), np.array([y + ey]))[0]) for ex, ey in ((-2, -2), (2, -2), (2, 2), (-2, 2))):
                    put(pick(), x, y, float(land.z(x, y)) + .08, math.degrees(t) + (180 if rnd.random() < .5 else 0)); count[0] += 1
    return count


def poles(k, land, lines, near, occ, uv, mats, rnd):
    lamp = bake('lamp', uv, mats, lambda q: streetlight(q, (0, 0), 0))
    pole = bake('pole', uv, mats, lambda q: utility_pole(q, (0, 0)))
    count = 0
    for n, (kind, half, pts, _) in enumerate(lines):
        big = kind in ('primary', 'secondary', 'tertiary')
        if not big and kind not in ('residential', 'unclassified') or len(pts) < 12:
            continue
        last = None
        for j, i in enumerate(range(4, len(pts) - 2, 12)):
            (x, y, z), q = pts[i], pts[i + 1]
            ln = math.hypot(q[0] - x, q[1] - y)
            if ln < 1 or not rd.outside((x, y)) or near(x, y, n):
                last = None
                continue
            dx, dy = (q[0] - x) / ln, (q[1] - y) / ln
            sg = (1 if j % 2 else -1) if big else 1
            px, py = x + dy * sg * (half + .4), y - dx * sg * (half + .4)
            deg = math.degrees(math.atan2(dy, dx))
            if big:
                put(lamp, px, py, z, deg + (90 if sg > 0 else -90))
            else:
                put(pole, px, py, z, deg + 90)
                here = [(px + dy * o, py - dx * o, z + h) for o, h in ((-.6, 10.1), (.6, 10.1), (0, 9.1))]
                if last:
                    for a, b in zip(last, here):
                        mid = [(p + q) / 2 for p, q in zip(a, b)]; mid[2] -= .7
                        k.tube(a, mid, .02, 'black', 3); k.tube(mid, b, .02, 'black', 3)
                last = here
            count += 1
    return count


def people(land, lines, near, mats, rnd):
    looks = [('cloth_blue', 'pants_navy', 'stand'), ('cloth_white', 'pants_navy', 'walk'), ('cloth_pink', 'black', 'walk'), ('cloth_red', 'pants_grey', 'stand'), ('cloth_ice', 'pants_grey', 'walk'),
             ('black', 'pants_khaki', 'stand'), ('cloth_green', 'black', 'walk'), ('cloth_yellow', 'pants_navy', 'stand'), ('cloth_blue', 'pants_khaki', 'sit'), ('cloth_white', 'pants_grey', 'sit'), ('cloth_pink', 'pants_navy', 'sit')]
    who = [person(f'person{i}', mats, *a, rnd.uniform(.9, 1.03)) for i, a in enumerate(looks)]
    up, sit = who[:8], who[8:]
    count = 0

    def add(mesh, x, y, z, deg, s=1):
        nonlocal count
        put(mesh, x, y, z, deg, s); count += 1
    # 大佛前的石階和平台
    for i in range(46):
        u, v = rnd.uniform(12, 43), rnd.uniform(-8.6, 8.6)
        z = landmarks.stair_z(u)
        if math.hypot(u - landmarks.CENSER, v) < 2:
            continue
        x, y = landmarks.to_xy(u, v)
        if i % 3 == 0 and u > 17:
            u, z = landmarks.seat(u)
            x, y = landmarks.to_xy(u, v)
            add(rnd.choice(sit), x, y, z, landmarks.TURN + rnd.uniform(-25, 25))
        else:
            add(rnd.choice(up), x, y, z, rnd.uniform(0, 360), rnd.choice((1, 1, 1, .72)))
    for i in range(26):
        a, r = rnd.uniform(0, 6.28), rnd.uniform(8, 22)
        u, v = landmarks.PC[0] + r * math.cos(a), landmarks.PC[1] + r * math.sin(a)
        if u > 87:
            add(rnd.choice(up), *landmarks.to_xy(u, v), landmarks.PLAZA + .01, rnd.uniform(0, 360))
    for i in range(16):
        add(rnd.choice(up), *landmarks.to_xy(rnd.uniform(66, 80), rnd.uniform(-18, 18)), landmarks.ROAD, rnd.uniform(0, 360))
    # 球場上的學生
    for name, n in (('zs', 16), ('ym', 14), ('ymn', 14), ('ch', 26)):
        site, e, nn, L, W, deg = schools.OVALS[name]
        cx, cy = schools.spot(site, e, nn)
        t = math.radians(deg - 20)
        for _ in range(n):
            a, b = rnd.uniform(-L * .36, L * .36), rnd.uniform(-W * .28, W * .28)
            add(rnd.choice(up), cx + a * math.cos(t) - b * math.sin(t), cy + a * math.sin(t) + b * math.cos(t), land.fields[name] + .11, rnd.uniform(0, 360), .92)
    for n, (kind, half, pts, _) in enumerate(lines):
        if kind not in ('primary', 'secondary', 'tertiary', 'residential', 'pedestrian', 'footway'):
            continue
        p = .035 if kind in ('footway', 'pedestrian') else .02
        for (x, y, z), q in zip(pts, pts[1:]):
            if rnd.random() < p and rd.outside((x, y)) and not near(x, y, n):
                ln = math.hypot(q[0] - x, q[1] - y) or 1
                d = rnd.choice((-1, 1)) * (half - .5)
                add(rnd.choice(up), x + (q[1] - y) / ln * d, y - (q[0] - x) / ln * d, z + rd.LAYER.get(kind, .06), math.degrees(math.atan2(q[1] - y, q[0] - x)) + rnd.choice((0, 180)))
    return count


def build(k, land, lines, near, occ, uv, mats):
    rnd = random.Random(77)
    with k.part('film_wire'):
        n = poles(k, land, lines, near, occ, uv, mats, rnd)
    cars, bikes = traffic(land, lines, near, uv, mats, rnd)
    return dict(poles=n, cars=cars, scooters=bikes, people=people(land, lines, near, mats, rnd))
