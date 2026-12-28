"""抓老家周圍 9 公里見方的地形、建築、道路、水域和土地使用，存成 data/terrain.npz 和 data/region.json。

不在 Blender 裡跑，用一般的 Python：
    python3 -m pip install numpy pyarrow requests tifffile imagecodecs
    python3 data/fetch_region.py

資料來源
- 地形：Copernicus GLO-30 DEM（ESA，1 弧秒約 30 公尺，AWS Open Data 上的公開檔）
- 建築、道路、鐵路：Overture Maps Foundation（ODbL，含 OpenStreetMap contributors 的資料；
  部分建築輪廓是 east_asian_buildings，doi:10.5281/zenodo.8174931，CC BY 4.0）
"""
import io
import json
import math
import os
import re
import struct
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pyarrow.compute as pc
import pyarrow.parquet as pq
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
# 老家座標：street.py 的街景原點 (24.0838126, 120.5486522) 加上老家牆角的位移 (東 20.6、北 -1.6 公尺)
HOME = (24.0838126 - 1.6 / 110750, 120.5486522 + 20.6 / (111320 * math.cos(math.radians(24.0838126))))
SPAN = 5900          # 抓資料的半徑（公尺）：模型是轉 20 度的 9 公里正方形，角落離中心約 5.8 公里
BUILD_R = 1500       # 這個距離內的建築長成 3D，再遠只拿來把地面塗成市區色
ROAD_R = 1800        # 小路畫到這裡，主要道路和鐵路畫到地形邊
COPERNICUS = 'https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N24_00_E120_00_DEM/Copernicus_DSM_COG_10_N24_00_E120_00_DEM.tif'
OVERTURE = 'https://overturemaps-us-west-2.s3.amazonaws.com/'
RELEASE = 'release/2026-12-16.0/'
MAJOR = {'motorway', 'trunk', 'primary', 'secondary', 'tertiary'}
MINOR = {'residential', 'unclassified', 'living_street', 'service', 'unknown'}

dlat = SPAN / 110750
dlon = SPAN / (111320 * math.cos(math.radians(HOME[0])))
BBOX = (HOME[1] - dlon, HOME[1] + dlon, HOME[0] - dlat, HOME[0] + dlat)  # lon0 lon1 lat0 lat1


def dist(lat, lon):
    return math.hypot((lon - HOME[1]) * 111320 * math.cos(math.radians(HOME[0])), (lat - HOME[0]) * 110750)


# ---- 地形 ----
def fetch_dem():
    """Copernicus 的 1 度圖磚（北緯 24–25、東經 120–121），裁到需要的範圍。回傳高度和左上角像素中心的經緯度。"""
    import tifffile
    a = tifffile.imread(io.BytesIO(requests.get(COPERNICUS, timeout=300).content)).astype(np.float64)
    step = 1 / 3600
    r0, r1 = int((25 - BBOX[3]) / step) - 2, int((25 - BBOX[2]) / step) + 3
    c0, c1 = int((BBOX[0] - 120) / step) - 2, int((BBOX[1] - 120) / step) + 3
    return a[r0:r1, c0:c1], 25 - (r0 + .5) * step, 120 + (c0 + .5) * step, step


# ---- Overture ----
class Remote(io.RawIOBase):
    """用 HTTP Range 讀 S3 上的 parquet，只抓需要的 row group。"""

    def __init__(self, url, size):
        self.url, self.size, self.pos = url, size, 0

    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos

    def seek(self, off, whence=0):
        self.pos = {0: off, 1: self.pos + off, 2: self.size + off}[whence]
        return self.pos

    def readinto(self, buf):
        n = min(len(buf), self.size - self.pos)
        if n <= 0:
            return 0
        data = requests.get(self.url, headers={'Range': f'bytes={self.pos}-{self.pos + n - 1}'}, timeout=120).content
        buf[:len(data)] = data
        self.pos += len(data)
        return len(data)


def list_files(prefix):
    out, token = [], None
    while True:
        q = {'list-type': '2', 'prefix': RELEASE + prefix}
        if token:
            q['continuation-token'] = token
        t = requests.get(OVERTURE + '?' + urllib.parse.urlencode(q), timeout=60).text
        for block in re.findall(r'<Contents>(.*?)</Contents>', t):
            out.append((re.search(r'<Key>(.*?)</Key>', block).group(1), int(re.search(r'<Size>(\d+)</Size>', block).group(1))))
        m = re.search(r'<NextContinuationToken>(.*?)</NextContinuationToken>', t)
        if not m:
            return out
        token = m.group(1)


def overture(prefix, columns):
    lo0, lo1, la0, la1 = BBOX

    def scan(f):
        key, size = f
        pf = pq.ParquetFile(io.BufferedReader(Remote(OVERTURE + key, size), buffer_size=8 << 20))
        md = pf.metadata
        names = [md.schema.column(i).path for i in range(md.num_columns)]
        ix = [names.index(f'bbox.{k}') for k in ('xmin', 'xmax', 'ymin', 'ymax')]
        groups = []
        for g in range(md.num_row_groups):
            s = [md.row_group(g).column(i).statistics for i in ix]
            if s[0].min < lo1 and s[1].max > lo0 and s[2].min < la1 and s[3].max > la0:
                groups.append(g)
        if not groups:
            return []
        t = pf.read_row_groups(groups, columns=columns + ['bbox'])
        bb = t['bbox']
        f = lambda k: pc.struct_field(bb, k)
        keep = pc.and_(pc.and_(pc.less(f('xmin'), lo1), pc.greater(f('xmax'), lo0)), pc.and_(pc.less(f('ymin'), la1), pc.greater(f('ymax'), la0)))
        return t.filter(keep).to_pylist()

    with ThreadPoolExecutor(16) as ex:
        return [r for rows in ex.map(scan, list_files(prefix)) for r in rows]


def wkb(b, holes=None):
    """回傳 [[(lon, lat), ...], ...]：多邊形取外環，線段取整條。給 holes 一個串列的話，各外環的內環也放進去。"""
    out = []

    def geom(o):
        le = b[o] == 1
        e = '<' if le else '>'
        kind = struct.unpack_from(e + 'I', b, o + 1)[0] % 1000
        o += 5
        if kind == 2:
            n = struct.unpack_from(e + 'I', b, o)[0]
            out.append(list(struct.iter_unpack(e + 'dd', b[o + 4:o + 4 + 16 * n])))
            return o + 4 + 16 * n
        if kind == 3:
            rings = struct.unpack_from(e + 'I', b, o)[0]
            o += 4
            for r in range(rings):
                n = struct.unpack_from(e + 'I', b, o)[0]
                ring = list(struct.iter_unpack(e + 'dd', b[o + 4:o + 4 + 16 * n]))
                if r == 0:
                    out.append(ring)
                    if holes is not None:
                        holes.append([])
                elif holes is not None and n > 3:
                    holes[-1].append(ring)
                o += 4 + 16 * n
            return o
        if kind in (5, 6):
            n = struct.unpack_from(e + 'I', b, o)[0]
            o += 4
            for _ in range(n):
                o = geom(o)
            return o
        raise ValueError(f'不支援的 WKB 型別 {kind}')

    geom(0)
    return out


def main():
    h, lat0, lon0, step = fetch_dem()
    print('地形', h.shape, round(h.min(), 1), round(h.max(), 1))

    buildings, urban_pts = [], []
    for r in overture('theme=buildings/type=building/', ['id', 'geometry', 'height', 'num_floors', 'sources', 'class', 'subtype']):
        # 來自 OpenStreetMap 的輪廓記下 way id，大佛園區的殿堂要照 film/landmarks.py 認
        osm = next((int(s['record_id'][1:].split('@')[0]) for s in r['sources'] or [] if (s['record_id'] or '').startswith('w')), None)
        for ring in wkb(r['geometry']):
            lon = sum(p[0] for p in ring[:-1]) / (len(ring) - 1)
            lat = sum(p[1] for p in ring[:-1]) / (len(ring) - 1)
            urban_pts.append((lat, lon))
            if dist(lat, lon) < BUILD_R:
                flat = [round(c, 7) for p in ring[:-1] for c in p]
                # class 是 OSM 的 building=*（apartments、industrial、roof…），樓層沒標時拿來估
                buildings.append([r['id'][:12], r['num_floors'], r['height'] and round(r['height'], 1), flat, osm, r['class'] or r['subtype']])
    print('建築', len(buildings), '／密度點', len(urban_pts))

    # 市區程度：每個地形格子周圍 60 公尺內的建築數
    urban = np.zeros(h.shape)
    for lat, lon in urban_pts:
        i, j = int(round((lat0 - lat) / step)), int(round((lon - lon0) / step))
        if 0 <= i < h.shape[0] and 0 <= j < h.shape[1]:
            urban[i, j] += 1
    k = 2
    pad = np.pad(urban, k)
    s = sum(np.roll(np.roll(pad, a, 0), b, 1) for a in range(-k, k + 1) for b in range(-k, k + 1) if a * a + b * b <= k * k)[k:-k, k:-k]
    urban = np.clip(s / 9, 0, 1)

    roads = []
    for r in overture('theme=transportation/type=segment/', ['geometry', 'subtype', 'class']):
        cls = r['class'] if r['subtype'] == 'road' else 'rail' if r['subtype'] == 'rail' and r['class'] == 'standard_gauge' else None
        if cls not in MAJOR | MINOR | {'rail'}:
            continue
        for line in wkb(r['geometry']):
            if cls in MINOR and min(dist(p[1], p[0]) for p in line) > ROAD_R:
                continue
            roads.append([cls, [round(c, 7) for p in line for c in p]])
    print('道路', len(roads))

    # 水域、地表、土地使用：只留畫地面顏色用得到的類別，點距抽到 4 公尺
    def thin(ring):
        out = [ring[0]]
        for p in ring[1:]:
            if math.hypot((p[0] - out[-1][0]) * 111320 * math.cos(math.radians(HOME[0])), (p[1] - out[-1][1]) * 110750) > 4:
                out.append(p)
        return [round(c, 6) for p in out for c in p]
    areas = []

    def polygons(kind, geometry):
        """[種類, 外環, [內環...]]：大塊的市區、森林中間常挖著田，內環要留著。"""
        holes = []
        for g, hs in zip(wkb(geometry, holes), holes):
            if len(g) > 3:
                areas.append([kind, thin(g), [thin(h) for h in hs]])
    for r in overture('theme=base/type=water/', ['geometry', 'subtype']):
        if r['subtype'] in ('river', 'water', 'pond', 'reservoir', 'lake', 'canal'):
            polygons('water', r['geometry'])
    # 地表分類同一塊地有粗細兩層（全台灣一大塊的低縮放層、細的高縮放層），只要細的
    for r in overture('theme=base/type=land_cover/', ['geometry', 'subtype', 'cartography']):
        if (r['cartography'] or {}).get('max_zoom', 0) >= 13:
            polygons(r['subtype'], r['geometry'])
    USE = {'farmland': 'crop', 'farmyard': 'crop', 'orchard': 'orchard', 'meadow': 'grass', 'grass': 'grass', 'park': 'park',
           'cemetery': 'cemetery', 'garden': 'park', 'pitch': 'pitch', 'golf_course': 'grass', 'forest': 'forest', 'wood': 'forest'}
    for r in overture('theme=base/type=land_use/', ['geometry', 'subtype', 'class']):
        if r['class'] in USE:
            polygons('use_' + USE[r['class']], r['geometry'])
    print('地表範圍', len(areas))

    np.savez_compressed(os.path.join(HERE, 'terrain.npz'), elev_dm=np.round(h * 10).astype(np.int16),
                        urban=np.round(urban * 255).astype(np.uint8), lat0=lat0, lon0=lon0, step=step)
    with open(os.path.join(HERE, 'region.json'), 'w') as f:
        json.dump({'source': f'Overture Maps {RELEASE.split("/")[1]}', 'buildings': buildings, 'roads': roads, 'areas': areas}, f, separators=(',', ':'), ensure_ascii=False)


if __name__ == '__main__':
    main()
