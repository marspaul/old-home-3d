"""空拍路線。用法：Blender -b film.blend --python flight.py -- 模式 輸出資料夾 [寬 取樣 每秒格數 起 迄]
模式：check 檢查淨空和轉速；sheet 每 1.5 秒算一格；render 算全部格（已有的跳過，可中斷續算）"""
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

# 秒、鏡頭位置、看的地方、焦段
KEYS = [
    (0.0, (-385, -1600, 100), (-262, -1325, 12), 26),
    (2.6, (-345, -1440, 78), (-215, -1220, 20), 26),
    (4.8, (-232, -1060, 92), (-225, -780, 45), 26),
    (6.8, (-196, -795, 64), (-243, -697, 46), 27),
    (8.5, (-282, -668, 72), (-225, -560, 66), 26),
    (10.2, (-318, -575, 66), (-198, -545, 72), 28),
    (12.5, (-268, -552, 66), (-198, -545, 73), 28),
    (14.3, (-310, -528, 74), (-200, -545, 72), 27),  # 從這裡倒退拉遠
    (16.5, (-478, -455, 54), (-300, -510, 50), 26),
    (18.0, (-566, -433, 29), (-470, -478, 20), 25),
    (19.4, (-610, -410, 11), (-574, -440, 8), 25),
    (20.1, (-608, -407, 13), (-574, -439, 8), 25),
    (21.1, (-598, -360, 31), (-500, -330, 8), 25),
    (22.4, (-560, -222, 42), (-380, -160, 8), 26),
    (24.3, (-400, -90, 45), (-255, -152, 3), 27),
    (26.2, (-190, 25, 62), (60, 120, 8), 26),
    (28.0, (110, 75, 66), (285, 200, 2), 26),
    (30.0, (320, 75, 62), (298, 215, 2), 26),
    (32.0, (440, 235, 64), (280, 205, 2), 26),
    (33.6, (345, 285, 66), (150, 110, 4), 26),
    (35.3, (135, 80, 42), (30, 6, 5), 25),
    (36.5, (64, 13, 22), (5, 3, 5), 23),
    (37.8, (26, 10, 8), (2.4, 1, 6), 20),
    (39.6, (3.2, 14.8, 3.3), (2.4, 0, 7.1), 19)]
END = 41.0
RATE = 120


def path():
    """三次曲線串起來再抹順，回傳取樣時間和 (x,y,z, 看向 x,y,z, 焦段)。"""
    t = np.array([k[0] for k in KEYS])
    p = np.array([[*k[1], *k[2], k[3]] for k in KEYS], float)
    m = np.zeros_like(p)
    h, d = np.diff(t)[:, None], np.diff(p, axis=0) / np.diff(t)[:, None]
    m[1:-1] = (d[:-1] * h[1:] + d[1:] * h[:-1]) / (h[1:] + h[:-1])
    m[0] = d[0]
    s = np.arange(0, END + 1e-6, 1 / RATE)
    i = np.clip(np.searchsorted(t, s, 'right') - 1, 0, len(t) - 2)
    u = np.clip((s - t[i]) / (t[i + 1] - t[i]), 0, 1)[:, None]
    q = (2 * u ** 3 - 3 * u ** 2 + 1) * p[i] + (u ** 3 - 2 * u ** 2 + u) * h[i] * m[i] + (3 * u ** 2 - 2 * u ** 3) * p[i + 1] + (u ** 3 - u ** 2) * h[i] * m[i + 1]
    w = np.exp(-.5 * (np.arange(-150, 151) / (.42 * RATE)) ** 2); w /= w.sum()
    first = q[0] - (q[1] - q[0]) * np.arange(150, 0, -1)[:, None]
    pad = np.concatenate([first, q, np.repeat(q[-1:], 150, 0)])
    return s, np.stack([np.convolve(pad[:, c], w, 'valid') for c in range(7)], 1)


def at(q, sec):
    f = min(sec * RATE, len(q) - 1.001)
    i = int(f)
    return q[i] + (q[i + 1] - q[i]) * (f - i)


def check(q):
    for o in bpy.data.objects:
        if o.name.startswith('spots_'):
            o.hide_viewport = True
    bpy.context.view_layer.update()
    dg, sc = bpy.context.evaluated_depsgraph_get(), bpy.context.scene
    ground = bpy.data.objects['film_ground']
    rays = [Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) for e, n in ((0, 8), (-.7, 6), (.6, 4)) for a in np.arange(n) * 2 * math.pi / n] + [Vector((0, 0, -1))]
    last = None
    for sec in np.arange(0, END + .01, .25):
        v = at(q, sec)
        p = Vector(v[:3])
        look = (Vector(v[3:6]) - p).normalized()
        hits = [(h[1] - p).length if h[0] else 999 for h in (sc.ray_cast(dg, p, r) for r in rays + [look])]
        g = ground.ray_cast((p.x, p.y, 500), (0, 0, -1))
        high = p.z - g[1].z if g[0] else p.z
        speed = turn = 0
        if last:
            speed, turn = (p - last[0]).length / .25, math.degrees(look.angle(last[1])) / .25
        flag = ' <<' if min(hits) < 2.5 or turn > 48 or high < 16 and sec < 36 else ''
        print(f'CHECK {sec:5.2f}s 高 {high:5.1f} 最近 {min(hits):5.1f} 視線 {hits[-1]:5.0f} 速 {speed:5.0f} 轉 {turn:4.0f}{flag}')
        last = (p, look)


def setup(width, samples, blur):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'METAL'; p.get_devices()
    for d in p.devices:
        d.use = d.type == 'METAL'
    c = sc.cycles
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = 'GPU', samples, True, .04
    c.use_denoising, c.denoiser, c.max_bounces, c.transparent_max_bounces = True, 'OPENIMAGEDENOISE', 5 if samples > 16 else 3, 4
    c.denoising_use_gpu = True
    sc.render.use_persistent_data = True
    sc.render.use_motion_blur, sc.render.motion_blur_shutter = blur, .35
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = width, width * 9 // 16, 100
    sc.view_settings.view_transform, sc.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.clip_start, cam.data.clip_end = .3, 90000
    cam.rotation_mode = 'QUATERNION'
    sc.collection.objects.link(cam); sc.camera = cam
    return sc, cam


if __name__ == '__main__':
    mode, out, *rest = sys.argv[sys.argv.index('--') + 1:]
    _, q = path()
    if mode == 'check':
        check(q)
    else:
        width, samples, fps, start, stop = [f(v) for f, v in zip((int, int, int, float, float), rest + ['640', '8', '24', '0', str(END)][len(rest):])]
        os.makedirs(out, exist_ok=True)
        sc, cam = setup(width, samples, mode == 'render' and samples > 16)
        sc.render.fps = fps
        old = None
        for f in range(round(END * fps) + 2):
            v = at(q, f / fps)
            cam.location, cam.data.lens = v[:3], v[6]
            r = (Vector(v[3:6]) - Vector(v[:3])).to_track_quat('-Z', 'Y')
            if old and r.dot(old) < 0:
                r.negate()
            cam.rotation_quaternion, old = r, r
            cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f); cam.data.keyframe_insert('lens', frame=f)
        frames = range(round(start * fps), round(stop * fps)) if mode == 'render' else [round(s * fps) for s in np.arange(start, stop + .01, 1.5)]
        for f in frames:
            file = os.path.join(out, f'{f:05d}.png')
            if os.path.exists(file):
                continue
            t = time.time()
            sc.frame_set(f)
            sc.render.filepath = file + '.part.png'
            bpy.ops.render.render(write_still=True)
            os.replace(file + '.part.png', file)
            print('TIME', f, round(time.time() - t, 1), flush=True)
