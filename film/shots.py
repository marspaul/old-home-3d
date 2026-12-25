"""用法：Blender -b film.blend --python shots.py -- 輸出資料夾 取樣數 寬 視角,視角"""
import os
import sys
import time

import bpy
from mathutils import Vector

VIEWS = {
    'hill': ((-60, 300, 95), (-150, -480, 40), 30),
    'south': ((-330, -960, 150), (-90, -200, 10), 28),
    'west': ((-930, -300, 70), (-300, -520, 35), 32),
    'wide': ((-1050, 620, 420), (-120, -420, 10), 30),
    'chsh': ((-560, -1560, 130), (-200, -1100, 25), 28),
    'home': ((-70, 95, 48), (30, -90, 4), 30),
    'buddha': ((-430, -760, 135), (-190, -540, 66), 32),
    'big_buddha': ((-323.2, -555, 51.6), (-205, -545.5, 59.5), 34),
    'buddha_close': ((-233, -546, 63), (-198, -544.5, 69.5), 28),
    'big_arch': ((-229, -726, 37.5), (-243, -697, 42.5), 26),
    'red_arch': ((-602, -417, 5), (-578, -437, 7), 30),
    'plaza': ((-380, -470, 105), (-225, -545, 55), 35),
    'arch_back': ((-248.6, -676.5, 2.6), (-243.6, -697, 43.4), 19, 'eye'),
    'zs': ((-424, -82, 40), (-262, -152, 2), 28),
    'ym': ((110, 130, 75), (305, 235, 0), 30),
    'chs': ((-365, -1565, 100), (-268, -1325, 12), 28),
    'chg': ((-238.3, -1450.6, 2.6), (-203, -1444, 19), 22, 'eye'),
    'photo': ((-258, -548.9, 61.1), (-198, -544.8, 70.6), 52),
    'lions': ((-243, -548, 58), (-228, -533, 60.5), 40),
    'steps': ((-262, -541, 58.5), (-205, -545, 66), 30),
    'leaf': ((-316, -520, 3), (-300, -500, 60), 30, 'eye'),
    'seam': ((40, 70, 60), (-10, -150, 5), 26),
    'zhongshan': ((-130, -170, 26), (40, -100, 14), 28),
    'street': ((-40, 14, 9), (40, -8, 7), 26),
}
def ground(x, y):
    hit = bpy.data.objects['film_ground'].ray_cast((x, y, 500), (0, 0, -1))
    return hit[1].z


if __name__ == '__main__':
    out, samples, width, names = sys.argv[sys.argv.index('--') + 1:]
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'METAL'; p.get_devices()
    for d in p.devices:
        d.use = d.type == 'METAL'
    c = sc.cycles
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = 'GPU', int(samples), True, .04
    c.use_denoising, c.denoiser, c.max_bounces, c.transparent_max_bounces = True, 'OPENIMAGEDENOISE', 5, 4
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = int(width), int(width) * 9 // 16
    sc.view_settings.view_transform, sc.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.clip_start, cam.data.clip_end = .5, 90000
    sc.collection.objects.link(cam); sc.camera = cam
    for name in names.split(','):
        pos, look_at, lens, *eye = VIEWS[name]
        if eye:
            pos = (*pos[:2], pos[2] + ground(*pos[:2]))
        print('TIME above ground', name, round(pos[2] - ground(*pos[:2]), 1))
        cam.location, cam.data.lens = pos, lens
        cam.rotation_euler = (Vector(look_at) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(out, name + '.png')
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print('TIME', name, round(time.time() - t, 1), flush=True)
