"""快速檢查圖：Blender -b old_home.blend --python preview.py -- 輸出資料夾 視角名稱..."""
import sys

import bpy
from mathutils import Vector

VIEWS = {
    'street': ((-14, 14, 2.6), (3, -3, 7), 24),
    'front': ((-1.5, 13, 2.5), (3.2, 0, 7.2), 20),
    'over': ((-52, 62, 52), (6, -2, 2), 38),
    'side': ((-17, -3, 9), (0, -8, 7), 24),
    'roof': ((-9, 13, 24), (2.5, -6, 12), 28),
    'arcade': ((1.4, 7, 1.7), (2.4, -2, 2.2), 22),
    'cross': ((6, 12, 9), (24, 26, 9), 20),
    'nw': ((30, 34, 46), (-14, 2, 2), 30),
    'lot': ((-34, -8, 24), (-6, -11, 1), 34),
    'far': ((-70, 66, 62), (10, -1, 0), 34),
}
args = sys.argv[sys.argv.index('--') + 1:]
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 1280, 900
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (.62, .74, .9, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = .8
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sun.data.energy, sun.data.angle = 3.2, .02
sun.rotation_euler = (.85, 0, -2.4)
sc.collection.objects.link(sun)
for o in bpy.data.objects:
    if o.name.split('__')[0] in ('y09', 'y09_16', 'y16'):
        o.hide_render = True
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
cam.data.clip_end = 500
sc.collection.objects.link(cam); sc.camera = cam
sc.view_settings.view_transform = 'AgX'
for name in args[1:]:
    p, t, lens = VIEWS[name]
    cam.location = p
    cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    sc.render.filepath = f'{args[0]}/{name}.png'
    bpy.ops.render.render(write_still=True)
