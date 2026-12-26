"""實拍材質（Poly Haven、ambientCG，都是 CC0）換掉手繪貼圖。每層只留明暗和色差，底色仍由材質表決定，所以每間房子可以不同色。"""
import math
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor

import bpy
import numpy as np

CC0 = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cc0')
GAIN = 2.2
# 層: (檔名, 一張幾公尺, 對比, 轉 90 度)
PHOTO = {
    'asphalt': ('asphalt_04', 3.0, 1.5, 0), 'asphalt_crack': ('asphalt_02', 4.0, .9, 0), 'paving': ('pavement_06', 2.6, .9, 0), 'paving_big': ('concrete_pavers_02', 2.8, .7, 0),
    'ground': ('concrete_floor_worn_001', 3.0, .9, 0), 'grass': ('leafy_grass', 2.6, 1.1, 0),
    'plaster': ('painted_plaster_wall', 3.0, 1.2, 0), 'plaster_old': ('plastered_wall_04', 3.0, 1.3, 0), 'peel': ('worn_plaster_wall', 4.0, .45, 0),
    'concrete': ('concrete_wall_008', 3.2, 1, 0), 'concrete_old': ('dirty_concrete', 3.4, .7, 0), 'grime': ('concrete_wall_006', 3.3, .8, 0),
    'brick': ('red_brick_03', 1.0, .9, 0), 'tile': ('long_white_tiles', 2.3, 1, 1), 'mosaic': ('square_tiles_03', .95, .6, 0), 'floor': ('floor_tiles_06', 1.8, .8, 0),
    'corrugated': ('corrugated_iron_02', 1.8, 1.1, 0), 'sheet': ('box_profile_metal_sheet', 2.6, 1, 0), 'shutter': ('painted_metal_shutter', 2.0, 1.1, 0), 'shutter_old': ('worn_shutter', 2.0, .8, 0),
    'rust': ('rusty_painted_metal', 1.9, 1, 0),
}
SPECIAL = ['streak', 'manhole', 'damage', 'patch', 'aircon', 'scales']
SAME = {'tile_brown': 'tile', 'tile_line': 'tile', 'tile_long': 'tile', 'rust_light': 'sheet'}
PICK = {
    'dragon': 'scales', 'stone_block': 'concrete_old', 'tongue': None,
    'pavement': 'paving', 'paver': 'paving_big', 'paver_warm': 'paving_big', 'tile_floor_a': 'floor', 'tile_floor_b': 'floor', 'floor_red': 'floor', 'lawn': 'grass', 'grass': 'grass', 'infield': 'grass',
    'plaster_grey': 'plaster_old', 'plaster_tan': 'plaster_old', 'plaster_slate': 'plaster_old', 'plaster_olive': 'plaster_old', 'beige_patch': 'plaster_old', 'concrete_old': 'concrete_old', 'concrete_dark': 'concrete_old', 'roof_old': 'concrete_old', 'roof_green': 'concrete_old',
    'plaster_peel': 'peel', 'tile_grey': 'mosaic', 'tile_pink': 'mosaic', 'tile_blush': 'mosaic', 'tile_pale': 'mosaic', 'shutter_dark': 'shutter_old', 'shutter_bronze': 'shutter_old',
}
SHEET = ('sheet_', 'metal_cream', 'metal_green', 'metal_mint')


def layer_of(name, tex):
    """材質 → (層名, 一張幾公尺)。不在實拍清單裡的（樹葉）沿用手繪。"""
    if not tex:
        return None, None
    n = PICK.get(name) or ('sheet' if name.startswith(SHEET) else SAME.get(tex, tex))
    return n, PHOTO[n][1] if n in PHOTO else None


def pixels(path, n, raw=True):
    im = bpy.data.images.load(path)
    if raw:
        im.colorspace_settings.name = 'Non-Color'
    w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    a = a.reshape(h, w, 4)[..., :3]
    if w >= n and w % n == 0:
        a = a.reshape(n, h // n, n, w // n, 3).mean((1, 3))
    return a


lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 0) ** (1 / 2.4) - .055)


def photo(layer, n=1024):
    f, _, power, turn = PHOTO[layer]
    p = lambda k: os.path.join(CC0, 'tex', f'{f}_{k}.jpg')
    c, nm, r = lin(pixels(p('c'), n)), pixels(p('n'), n), pixels(p('r'), n)[..., 0]
    if os.path.exists(p('a')):
        c = c * (.4 + .6 * pixels(p('a'), n)[..., :1])
    grey = c.mean((0, 1)); c = (c / np.maximum(grey, .01)) ** power
    lum = c @ np.array([.3, .6, .1]); c = lum[..., None] + (c - lum[..., None]) * (.9 if layer in ('grass', 'rust', 'brick') else .45)
    c /= c.mean((0, 1))
    if layer == 'rust':
        c = c * np.array([.36, .17, .11])
    if turn:
        c, nm, r = c.transpose(1, 0, 2), nm.transpose(1, 0, 2)[..., [1, 0, 2]], r.T
    return np.concatenate([srgb(np.clip(c / GAIN, 0, 1)), np.ones((n, n, 1))], 2), np.stack([nm[..., 0], nm[..., 1], np.clip(r / r.mean() * .5, 0, 1)], 2)


def special(layer, n=1024):
    flat = np.tile(np.array([.5, .5, .5]), (n, n, 1))
    y, x = np.mgrid[0:n, 0:n] / n - .5
    if layer == 'streak':   # 牆上的水痕，三張疊起來再加深
        s = 1
        for f in ('Leaking012A', 'Leaking016A', 'Leaking019A'):
            s = s * pixels(os.path.join(CC0, 'acg', f'{f}_1K-JPG', 'x', f'{f}_1K-JPG_Color.jpg'), n)
        return np.concatenate([np.clip(s, 0, 1) ** 2.2, np.ones((n, n, 1))], 2), flat
    if layer == 'manhole':   # 圓蓋：外框、縫、方格防滑紋、兩個提孔
        r = np.hypot(x, y); g = lambda a: np.clip(np.minimum(a % 1, 1 - a % 1) * 6 - .6, 0, 1)
        h = np.where(r < .37, .35 + .65 * g(x * 19) * g(y * 19), 1.0) * (1 - np.exp(-((r - .405) / .007) ** 2)) * np.where(np.abs(r - .385) < .018, .9, 1)
        for sx in (-1, 1):
            h = np.where((np.abs(x - sx * .25) < .03) & (np.abs(y) < .012), 0, h)
        c = lin(pixels(os.path.join(CC0, 'tex', 'rusty_metal_02_c.jpg'), n)).mean(2, keepdims=True); c = c / c.mean() * np.array([.105, .092, .08]) * (.3 + .8 * h[..., None])
        gy, gx = np.gradient(h); a = np.clip((.488 - r) / .004, 0, 1)
        return np.concatenate([srgb(np.clip(c / GAIN, 0, 1)), a[..., None]], 2), np.stack([np.clip(.5 - gx * 2.2, 0, 1), np.clip(.5 - gy * 2.2, 0, 1), .30 + .12 * (1 - h)], 2)
    if layer == 'aircon':   # 室外機正面：左邊圓形風扇格柵，右邊板子
        X, Y = x * 1.46 + .13, y; r, t = np.hypot(X, Y), np.arctan2(Y, X)
        ring, spoke = np.abs((r * 34) % 1 - .5) < .22, np.abs((t / math.tau * 12) % 1 - .5) < .03
        blade = (.5 + .5 * np.sin(t * 3 + r * 9)) * .05 + .02
        c = np.where(r < .40, np.where((ring | spoke) & (r > .06) | (r < .06), .62, blade), .72); c = np.where(np.abs(r - .41) < .012, .35, c)
        c = np.where((np.abs(x) > .485) | (np.abs(y) > .48), .45, c); c = np.where((x > .33) & (np.abs(y) < .3) & (np.abs((y * 26) % 1 - .5) < .14), .4, c)
        dirt = pixels(os.path.join(CC0, 'tex', 'painted_plaster_wall_c.jpg'), n).mean(2); c = c * np.clip(1 + (dirt - dirt.mean()) * 1.5 - .25 * np.clip(-y, 0, 1), .5, 1.1)
        return np.concatenate([srgb(np.clip(c[..., None] * np.array([1, .98, .92]) / GAIN, 0, 1)), np.ones((n, n, 1))], 2), flat
    if layer == 'scales':   # 龍鱗：一片疊一片，邊緣磨亮、縫裡發黑
        h = np.zeros((n, n)); m = 14
        for row in range(m + 1, -2, -1):
            cx = ((x + .5) * m + .5 * (row % 2)) % 1 - .5; cy = (y + .5) * m - row; r = np.hypot(cx, cy * .8)
            h = np.where((r < .66) & (cy > -.1), .35 + .65 * np.clip(r / .66, 0, 1) ** 1.5, h)
        gy, gx = np.gradient(h); dirt = pixels(os.path.join(CC0, 'tex', 'rusty_metal_02_c.jpg'), n).mean(2); dirt = dirt / dirt.mean()
        c = (.50 + .75 * h) * np.clip(.55 + .45 * dirt, .5, 1.3)
        return np.concatenate([srgb(np.clip(c[..., None] * np.array([1, .97, .88]) / GAIN, 0, 1)), np.ones((n, n, 1))], 2), np.stack([np.clip(.5 - gx * 5, 0, 1), np.clip(.5 - gy * 5, 0, 1), .62 - .22 * h], 2)
    if layer == 'damage':
        d = os.path.join(CC0, 'acg', 'AsphaltDamageSet002_2K-JPG', 'x', 'AsphaltDamageSet002_2K-JPG_')
        c, nm, a = lin(pixels(d + 'Color.jpg', n)), pixels(d + 'NormalGL.jpg', n), pixels(d + 'Opacity.jpg', n)[..., :1]
        c = c.mean(2, keepdims=True) * .8 + c * .2
        return np.concatenate([srgb(np.clip(c * .75 / GAIN, 0, 1)), a], 2), np.stack([nm[..., 0], nm[..., 1], np.full((n, n), .5)], 2)
    # 挖過管線再補的柏油：邊緣有一圈黑色的縫
    rng = np.random.default_rng(4); w = np.interp(np.arange(n), np.arange(0, n + 16, 16), rng.normal(0, .004, n // 16 + 1))
    edge = np.minimum(.485 - np.abs(x) + w[:, None], .485 - np.abs(y) + w[None, :])
    a = np.clip(edge / .006, 0, 1); seam = np.clip(1 - np.abs(edge - .008) / .010, 0, 1)
    c = pixels(os.path.join(CC0, 'tex', 'asphalt_04_c.jpg'), n); c = lin(c); c = c / c.mean() * .075 * (1 - .75 * seam[..., None])
    return np.concatenate([srgb(np.clip(c / GAIN, 0, 1)), a[..., None]], 2), np.stack([flat[..., 0], flat[..., 1], .42 - .12 * seam], 2)


def bake(layers, drawn, out):
    """drawn(層名) 回傳手繪貼圖的 (顏色, 法向)。每層存 1024 和 512 兩種大小。"""
    os.makedirs(os.path.join(out, 'tex'), exist_ok=True); jobs = []
    for i, name in enumerate(layers):
        if name in PHOTO:
            c, nm = photo(name)
        elif name in SPECIAL:
            c, nm = special(name)
        else:
            c, nm = drawn(name); c = np.concatenate([srgb(np.clip(lin(c[..., :3]) / GAIN, 0, 1)), np.ones((*c.shape[:2], 1))], 2); nm = np.concatenate([nm[..., :2], np.full((*nm.shape[:2], 1), .5)], 2)
        for kind, a in (('c', c), ('n', np.concatenate([nm, np.ones((*nm.shape[:2], 1))], 2))):
            h = len(a); im = bpy.data.images.new('x', h, h, alpha=True); im.alpha_mode = 'CHANNEL_PACKED'; im.colorspace_settings.name = 'Non-Color'
            im.pixels.foreach_set(a[::-1].astype(np.float32).ravel()); png = os.path.join(out, 'tex', f'{i}{kind}.png')
            im.file_format, im.filepath_raw = 'PNG', png; im.save(); bpy.data.images.remove(im); jobs.append((png, h))
    def one(job):
        png, h = job
        for tag, size, q in (('', 1024, 80), ('s', 512, 78)):
            subprocess.run(['cwebp', '-quiet', '-exact', '-q', str(q), *(['-resize', str(size), str(size)] if h != size else []), png, '-o', png[:-4] + tag + '.webp'], check=True)
        os.remove(png)
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(one, jobs))
