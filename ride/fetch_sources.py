"""重抓騎車版要用、但不進版控的原始資料。用一般 Python 3 跑（不用 Blender、不用裝套件）：

    python3 ride/fetch_sources.py

會產生：
- film/data/osm.json：OpenStreetMap（Overpass API），範圍是 film/geo.py 的地形範圍再往外 300 公尺
- cc0/tex/<名字>_c.jpg、_n.jpg、_r.jpg：Poly Haven 的材質（底色、法線、粗糙度）
- cc0/acg/<名字>_<解析度>-JPG/x/：ambientCG 的材質（解壓縮後的資料夾）
- cc0/mod/<名字>/<名字>.gltf：Poly Haven 的小模型（門口的箱子、椅子、盆栽……）
已經有的檔案會跳過。地形圖磚不用先抓，film/geo.py 用到時會自己下載。
"""
import io
import json
import math
import os
import time
import urllib.parse
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
CC0 = os.path.join(ROOT, 'cc0')
UA = {'User-Agent': 'old-home-3d asset fetch'}

# ride/surfaces.py 用到的 Poly Haven 材質
TEXTURES = ['asphalt_02', 'asphalt_04', 'box_profile_metal_sheet', 'concrete_floor_worn_001', 'concrete_pavers_02', 'concrete_wall_006', 'concrete_wall_008',
            'corrugated_iron_02', 'dirty_concrete', 'floor_tiles_06', 'leafy_grass', 'long_white_tiles', 'painted_metal_shutter', 'painted_plaster_wall',
            'pavement_06', 'plastered_wall_04', 'red_brick_03', 'rusty_metal_02', 'rusty_painted_metal', 'square_tiles_03', 'worn_plaster_wall', 'worn_shutter']
# ride/surfaces.py 用到的 ambientCG 材質：名字、解析度
ACG = [('Leaking012A', '1K'), ('Leaking016A', '1K'), ('Leaking019A', '1K'), ('AsphaltDamageSet002', '2K')]
# ride/clutter.py 的 ITEMS 用到的 Poly Haven 模型
MODELS = ['cardboard_box_01', 'plastic_crate_01', 'plastic_crate_02', 'wooden_crate_01', 'plastic_monobloc_chair_01', 'metal_stool_01', 'metal_trash_can', 'trashbag',
          'small_lpg_tank', 'plastic_broom', 'potted_plant_01', 'potted_plant_02', 'potted_plant_04', 'planter_box_01', 'utility_box_01', 'utility_box_02']


def get(url, data=None):
    for i in range(4):
        try:
            req = urllib.request.Request(url, data=data, headers=UA)
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.read()
        except Exception as e:  # 網路不穩就再試
            if i == 3:
                raise
            print('  重試', url, e)
            time.sleep(5 * (i + 1))


def save(path, blob):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.part', 'wb') as f:
        f.write(blob)
    os.replace(path + '.part', path)


def osm():
    path = os.path.join(ROOT, 'film', 'data', 'osm.json')
    if os.path.exists(path):
        print('有了', path)
        return
    # 跟 film/geo.py、blender/street.py 同一套座標（那兩個檔要 Blender 才 import 得了，這裡照抄常數）
    lat0, lon0 = 24.0838126, 120.5486522
    kx, ky = 111320 * math.cos(math.radians(lat0)), 110750
    o, c, s = (20.6, -1.6), math.cos(math.radians(20)), math.sin(math.radians(20))
    x0, x1, y0, y1, pad = -1300, 1500, -2300, 1150, 300
    corners = [(x * c - y * s + o[0], x * s + y * c + o[1]) for x in (x0 - pad, x1 + pad) for y in (y0 - pad, y1 + pad)]
    lats = [lat0 + n / ky for _, n in corners]
    lons = [lon0 + e / kx for e, _ in corners]
    box = f'{min(lats):.6f},{min(lons):.6f},{max(lats):.6f},{max(lons):.6f}'
    q = f'[out:json][timeout:300];(node({box})(if:count_tags()>0);way({box});relation({box}););out geom;'
    print('OpenStreetMap', box)
    blob = get('https://overpass-api.de/api/interpreter', urllib.parse.urlencode({'data': q}).encode())
    n = len(json.loads(blob)['elements'])
    save(path, blob)
    print('  ', n, '筆，', round(len(blob) / 1e6, 1), 'MB')


def polyhaven(name):
    return json.loads(get(f'https://api.polyhaven.com/files/{name}'))


def textures():
    for name in TEXTURES:
        want = {'c': 'Diffuse', 'n': 'nor_gl', 'r': 'Rough'}
        if all(os.path.exists(os.path.join(CC0, 'tex', f'{name}_{k}.jpg')) for k in want):
            continue
        files = polyhaven(name)
        for k, key in want.items():
            out = os.path.join(CC0, 'tex', f'{name}_{k}.jpg')
            if os.path.exists(out):
                continue
            sizes = files[key]
            res = '2k' if '2k' in sizes else sorted(sizes)[0]
            save(out, get(sizes[res]['jpg']['url']))
        print('材質', name)


def ambientcg():
    for name, res in ACG:
        folder = os.path.join(CC0, 'acg', f'{name}_{res}-JPG', 'x')
        if os.path.isdir(folder) and os.listdir(folder):
            continue
        blob = get(f'https://ambientcg.com/get?file={name}_{res}-JPG.zip')
        os.makedirs(folder, exist_ok=True)
        zipfile.ZipFile(io.BytesIO(blob)).extractall(folder)
        print('材質', name, res)


def models():
    for name in MODELS:
        out = os.path.join(CC0, 'mod', name, f'{name}.gltf')
        if os.path.exists(out):
            continue
        g = polyhaven(name)['gltf']
        res = '1k' if '1k' in g else sorted(g)[0]
        g = g[res]['gltf']
        for rel, f in g.get('include', {}).items():
            save(os.path.join(CC0, 'mod', name, rel), get(f['url']))
        save(out, get(g['url']))
        print('模型', name)


if __name__ == '__main__':
    osm()
    textures()
    ambientcg()
    models()
    print('完成')
