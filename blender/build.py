"""用法：Blender -b --factory-startup --python blender/build.py"""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)

import home, materials, street, textures, y2009, y2016  # noqa: E401,E402
from kit import Kit  # noqa: E402

# 每個檔案裝哪些群組：base 三個年份都要，其他的選到那一年才載入
FILES = {'base': ('home', 'city'), 'y09': ('y09',), 'y09_16': ('y09_16',), 'y16': ('y16',), 'y16_24': ('y16_24',), 'y24': ('y24',)}

ERAS = [{'home', 'city', *e} for e in (('y09', 'y09_16'), ('y09_16', 'y16', 'y16_24'), ('y16_24', 'y24'))]


def palette(mats):
    """帶著全部材質的小物件：貼圖只存在 base，其他檔案靠材質名稱來拿。"""
    me = bpy.data.meshes.new('palette')
    n = len(mats)
    me.from_pydata([(i % 3 * .01, i // 3 * .01, -5) if i % 3 < 2 else (0, i // 3 * .01 + .01, -5) for i in range(n * 3)], [], [(i * 3, i * 3 + 1, i * 3 + 2) for i in range(n)])
    me.uv_layers.new(name='UVMap')
    for i, m in enumerate(mats.values()):
        me.materials.append(m)
        me.polygons[i].material_index = i
    ob = bpy.data.objects.new('palette', me)
    bpy.context.scene.collection.objects.link(ob)


bpy.ops.wm.read_factory_settings(use_empty=True)
k = Kit(materials.UV_SCALE)
home.build(k)
street.build(k, os.path.join(ROOT, 'data', 'osm.json'))
y2009.build(k)
y2016.build(k)
mats = materials.make(textures.make_all())
print('SETTLE 往內縮的面、最多疊幾層', *k.settle(lambda a, b: any(a in e and b in e for e in ERAS)))
k.flush(mats)
palette(mats)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'old_home.blend'))
out = os.path.join(ROOT, 'web', 'public', 'model')
os.makedirs(out, exist_ok=True)
known = {g for groups in FILES.values() for g in groups}
for name, groups in FILES.items():
    tris = 0
    for o in bpy.data.objects:
        group = o.name.split('__')[0]
        if o.type == 'MESH' and o.name != 'palette' and group not in known:
            raise RuntimeError(f'{o.name} 沒有分到任何檔案')
        pick = group in groups or (name == 'base' and (o.name == 'palette' or o.name.startswith('lamp_')))
        o.select_set(pick)
        if pick and o.type == 'MESH':
            tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
    path = os.path.join(out, name + '.glb')
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=True, export_apply=True, export_image_format='WEBP', export_image_quality=82,
        export_materials='EXPORT' if name == 'base' else 'NONE',
    )
    print('GLB', name, 'TRIS', tris, 'MB', round(os.path.getsize(path) / 1e6, 1))
