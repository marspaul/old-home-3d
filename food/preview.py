"""用 Blender（bpy）渲染幾張預覽圖。python3 food/preview.py 場景資料夾 輸出資料夾 [鏡頭名字...]
需要 pip 的 bpy 或 Blender 內建的 Python。場景資料夾是 food/build.py 剛產生、還沒跑 compress.mjs 的 food_web/public/world
（Blender 讀不了 meshopt，所以要在壓縮前先複製一份出來）。"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
src, out = sys.argv[1], sys.argv[2]
only = sys.argv[3:]
w = json.load(open(os.path.join(src, 'world.json')))
os.makedirs(out, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
for c in w['chunks']:
    bpy.ops.import_scene.gltf(filepath=os.path.join(src, c['file']))
sc = bpy.context.scene
G = w['ground']; gh = np.array(G['dm'], float).reshape(G['ny'], G['nx']) / 10


def zat(x, y):
    fx = min(max((x - G['x0']) / 10, 0), G['nx'] - 1.001); fy = min(max((y - G['y0']) / 10, 0), G['ny'] - 1.001)
    i, j = int(fx), int(fy); u, v = fx - i, fy - j
    a, b, c, d = gh[j, i], gh[j, i + 1], gh[j + 1, i], gh[j + 1, i + 1]
    return a + (b - a) * u + (d - b) * v if u >= v else a + (d - c) * u + (c - a) * v


# 頂點顏色乘到地面的底色上
for m in bpy.data.materials:
    if m.name == 'ground' and m.use_nodes:
        nt = m.node_tree; bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        link = bsdf.inputs['Base Color'].links
        src = link[0].from_socket if link else None
        ca = nt.nodes.new('ShaderNodeVertexColor'); mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
        if src:
            nt.links.new(src, mix.inputs['A'])
        nt.links.new(ca.outputs['Color'], mix.inputs['B']); nt.links.new(mix.outputs['Result'], bsdf.inputs['Base Color'])

# 樹：樹幹＋兩顆球
def tree_mesh(name, r, h, col):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=(0, 0, h))
    crown = bpy.context.object
    mat = bpy.data.materials.new(name); mat.diffuse_color = col; mat.use_nodes = True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = col
    mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9
    crown.data.materials.append(mat)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=.15 + r * .03, depth=h, location=(0, 0, h / 2))
    trunk = bpy.context.object; tm = bpy.data.materials.new(name + '_t'); tm.use_nodes = True
    tm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.25, .18, .12, 1); trunk.data.materials.append(tm)
    bpy.ops.object.select_all(action='DESELECT'); crown.select_set(True); trunk.select_set(True); bpy.context.view_layer.objects.active = crown
    bpy.ops.object.join(); crown.name = name
    crown.hide_render = True; crown.hide_viewport = True
    return crown


protos = [tree_mesh('tree0', 3.0, 5.5, (.16, .3, .1, 1)), tree_mesh('tree1', 2.2, 4.2, (.2, .36, .12, 1)), tree_mesh('tree2', 4.0, 7.0, (.13, .26, .1, 1)), tree_mesh('tree3', 2.0, 4.6, (.22, .4, .14, 1))]
for x, y, z, k in w['trees']:
    o = bpy.data.objects.new('t', protos[k].data); o.location = (x, y, z); o.rotation_euler.z = (x * 7.1) % 6.28
    s = .8 + (y * 3.7) % .5; o.scale = (s, s, s); sc.collection.objects.link(o)

# 導覽路線：路面上的綠色帶子；店家上方的紅色圖釘（網頁裡也有）
route = bpy.data.materials.new('route'); route.use_nodes = True; b = route.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (.05, .55, .4, 1); b.inputs['Emission Color'].default_value = (.05, .7, .5, 1); b.inputs['Emission Strength'].default_value = 1.5
for leg in w['legs']:
    pts = [(leg[k], leg[k + 1]) for k in range(0, len(leg), 2)]
    if len(pts) < 2:
        continue
    verts, faces = [], []
    for i, (x, y) in enumerate(pts):
        a = pts[max(i - 1, 0)]; c = pts[min(i + 1, len(pts) - 1)]
        dx, dy = c[0] - a[0], c[1] - a[1]; ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln * .9, dx / ln * .9
        verts += [(x + nx, y + ny, zat(x + nx, y + ny) + .16), (x - nx, y - ny, zat(x - nx, y - ny) + .16)]
        if i:
            k = 2 * i; faces.append((k - 2, k - 1, k + 1, k))
    me = bpy.data.meshes.new('route'); me.from_pydata(verts, [], faces); me.materials.append(route)
    sc.collection.objects.link(bpy.data.objects.new('route', me))
pin = bpy.data.materials.new('pin'); pin.use_nodes = True; b = pin.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (.8, .08, .06, 1); b.inputs['Emission Color'].default_value = (1, .15, .1, 1); b.inputs['Emission Strength'].default_value = 2
for s in w['shops']:
    z = s['z'] + 17
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=1.1, radius2=0, depth=2.6, location=(s['x'], s['y'], z), rotation=(math.pi, 0, 0))
    bpy.context.object.data.materials.append(pin)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.3, location=(s['x'], s['y'], z + 1.6)); bpy.context.object.data.materials.append(pin)

# 路邊的機車、電線桿：只擺街景鏡頭附近的（網頁也只擺騎士附近的）
def part(name, mats):
    me = bpy.data.meshes.new(name); verts, faces, fm = [], [], []
    for (cx, cy, cz, sx, sy, sz, m) in mats:
        k = len(verts)
        for dx in (-1, 1):
            for dy in (-1, 1):
                for dz in (-1, 1):
                    verts.append((cx + dx * sx / 2, cy + dy * sy / 2, cz + dz * sz / 2))
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            faces.append(tuple(k + i for i in f)); fm.append(m)
    me.from_pydata(verts, [], faces)
    return me, fm


def colmat(name, rgb, rough=.6):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; return m


PAINT = [(.7, .7, .68), (.03, .03, .035), (.33, .015, .015), (.025, .07, .25), (.58, .54, .45), (.16, .17, .19)]
black = colmat('scooter_black', (.02, .02, .022), .8)
scooters = []
for i, c in enumerate(PAINT):
    me, fm = part(f'scooter{i}', [(-.05, 0, .42, 1.15, .42, .32, 0), (-.36, 0, .7, .62, .44, .34, 0), (-.33, 0, .92, .66, .32, .12, 1), (.5, 0, .72, .16, .46, .66, 0),
                                   (.62, 0, 1.08, .08, .62, .06, 1), (.5, 0, .25, .42, .12, .42, 1), (-.52, 0, .25, .42, .12, .42, 1)])
    me.materials.append(colmat(f'paint{i}', c, .35)); me.materials.append(black)
    for f, m in zip(me.polygons, fm):
        f.material_index = m
    scooters.append(me)
pole_me, fm = part('pole', [(0, 0, 5.25, .28, .28, 10.5, 0), (0, 0, 9.4, .1, 1.6, .1, 1), (0, 0, 10.1, .1, 1.2, .1, 1)])
pole_me.materials.append(colmat('pole', (.45, .44, .41), .85)); pole_me.materials.append(black)
for f, m in zip(pole_me.polygons, fm):
    f.material_index = m
VIEWS = [S_[n] for n in ('老担阿璋肉圓', '車路口肉羹', '彰化木瓜牛乳大王', '阿泉爌肉飯') for S_ in [{s['name']: s for s in w['shops']}]]
for k, x, y, z, deg in w['props']:
    if not any(abs(x - v['x']) < 120 and abs(y - v['y']) < 120 for v in VIEWS):
        continue
    o = bpy.data.objects.new('p', scooters[k % 6] if k < 10 else pole_me); o.location = (x, y, z); o.rotation_euler.z = math.radians(deg)
    sc.collection.objects.link(o)

# 天空和陽光（下午）
world = bpy.data.worlds.new('sky'); sc.world = world; world.use_nodes = True
nt = world.node_tree; sky = nt.nodes.new('ShaderNodeTexSky')
for t in ('MULTIPLE_SCATTERING', 'NISHITA'):
    try:
        sky.sky_type = t; break
    except Exception:
        pass
print('sky', sky.sky_type)
sky.sun_elevation = math.radians(38); sky.sun_rotation = math.radians(235)
nt.links.new(sky.outputs['Color'], nt.nodes['Background'].inputs['Color']); nt.nodes['Background'].inputs['Strength'].default_value = .6
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.0; sun.angle = math.radians(1.5); sun.color = (1, .96, .9)
so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so)
so.rotation_euler = (math.radians(52), 0, math.radians(235 - 90 + 180))

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Base Contrast'; sc.view_settings.exposure = -.9
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_end = 6000


def shot(name, eye, at, lens=24):
    if only and name not in only:
        return
    cam.location = eye; cam.data.lens = lens
    d = Vector(at) - Vector(eye); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(out, name + '.png')
    bpy.ops.render.render(write_still=True)
    print('wrote', sc.render.filepath, flush=True)


S = {s['name']: s for s in w['shops']}


def street_view(name, shop, back=26, side=0.0, h=1.65, lens=22):
    """站在店家前面那條路上（沿著路往回走 back 公尺），往店門看"""
    s = S[shop]; door = np.array(s['door']); spot = np.array([s['x'], s['y']])
    best = None
    for e in w['edges']:
        if e['n'] != s['street']:
            continue
        p = np.array(e['p']).reshape(-1, 2)
        d = np.linalg.norm(p - spot, axis=1).min()
        if best is None or d < best[0]:
            best = (d, p)
    p = best[1]
    seg = np.diff(p, axis=0); L = np.r_[0, np.cumsum(np.linalg.norm(seg, axis=1))]
    k = int(np.argmin(np.linalg.norm(p - spot, axis=1))); at = L[k]
    out_ = (spot - door) / (np.linalg.norm(spot - door) or 1)
    for sgn in (1, -1):    # 往路的哪一頭退得出去就往哪頭
        t = at + sgn * back
        if 0 <= t <= L[-1]:
            break
    t = float(np.clip(t, 0, L[-1]))
    eye = np.array([np.interp(t, L, p[:, 0]), np.interp(t, L, p[:, 1])]) + out_ * side
    shot(name, (*eye, zat(*eye) + h), (*door, zat(*door) + 3.2), lens)


street_view('長安街-阿璋肉圓', '老担阿璋肉圓')
street_view('中正路-車路口肉羹', '車路口肉羹', 30, 1.5)
street_view('中華路-木瓜牛乳大王', '彰化木瓜牛乳大王', 30, 2)
street_view('成功路-阿泉爌肉飯', '阿泉爌肉飯', 24, 1)
c = np.array([-760, -480])
shot('鳥瞰-老街', (*(c + [-180, -300]), 150), (*c, 0), 30)
shot('鳥瞰-全區', (-560, -2300, 900), (-640, -400, 0), 32)
