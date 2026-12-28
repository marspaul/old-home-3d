"""抓老家周圍 6 公里見方的地形、建築和道路，存成 data/terrain.npz 和 data/region.json。

不在 Blender 裡跑，用一般的 Python：
    python3 -m pip install numpy pillow pyarrow requests
    python3 data/fetch_region.py

資料來源
- 地形：AWS Terrain Tiles（Mapzen terrarium，z14，台灣一帶約 30 公尺解析度的 SRTM）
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
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
# 老家座標：street.py 的街景原點 (24.0838126, 120.5486522) 加上老家牆角的位移 (東 20.6、北 -1.6 公尺)
HOME = (24.0838126 - 1.6 / 110750, 120.5486522 + 20.6 / (111320 * math.cos(math.radians(24.0838126))))
SPAN = 4300          # 抓資料的半徑（公尺）：模型是轉 20 度的 6 公里正方形，角落離中心約 3.85 公里
BUILD_R = 1500       # 這個距離內的建築長成 3D，再遠只拿來把地面塗成市區色
ROAD_R = 1800        # 小路畫到這裡，主要道路和鐵路畫到地形邊
DEM_Z = 14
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
def mercator(lat, lon, z):
    n = 2 ** z * 256
    la = math.radians(lat)
    return (lon + 180) / 360 * n, (1 - math.log(math.tan(la) + 1 / math.cos(la)) / math.pi) / 2 * n


def fetch_dem():
    x0, y0 = mercator(BBOX[3], BBOX[0], DEM_Z)
    x1, y1 = mercator(BBOX[2], BBOX[1], DEM_Z)
    tx, ty = range(int(x0 // 256), int(x1 // 256) + 1), range(int(y0 // 256), int(y1 // 256) + 1)

    def tile(xy):
        url = f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{DEM_Z}/{xy[0]}/{xy[1]}.png'
        a = np.asarray(Image.open(io.BytesIO(requests.get(url, timeout=60).content)).convert('RGB')).astype(np.float64)
        return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768

    with ThreadPoolExecutor(8) as ex:
        tiles = list(ex.map(tile, [(x, y) for y in ty for x in tx]))
    h = np.vstack([np.hstack(tiles[i * len(tx):(i + 1) * len(tx)]) for i in range(len(ty))])
    # 裁到需要的範圍
    c0, r0 = int(x0) - tx[0] * 256 - 2, int(y0) - ty[0] * 256 - 2
    c1, r1 = int(x1) - tx[0] * 256 + 3, int(y1) - ty[0] * 256 + 3
    h = h[r0:r1, c0:c1]
    # 偶爾有壞掉的負值像素，用周圍的中位數補
    bad = h < -5
    if bad.any():
        pad = np.pad(h, 2, mode='edge')
        for i, j in zip(*np.nonzero(bad)):
            win = pad[i:i + 5, j:j + 5]
            h[i, j] = np.median(win[win > -5])
    return h, tx[0] * 256 + c0, ty[0] * 256 + r0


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


def wkb(b):
    """回傳 [[(lon, lat), ...], ...]：多邊形取外環，線段取整條。"""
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
                if r == 0:
                    out.append(list(struct.iter_unpack(e + 'dd', b[o + 4:o + 4 + 16 * n])))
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
    h, px0, py0 = fetch_dem()
    print('地形', h.shape, round(h.min(), 1), round(h.max(), 1))

    buildings, urban_pts = [], []
    for r in overture('theme=buildings/type=building/', ['id', 'geometry', 'height', 'num_floors', 'sources']):
        # 來自 OpenStreetMap 的輪廓記下 way id，大佛園區的殿堂要照 film/landmarks.py 認
        osm = next((int(s['record_id'][1:].split('@')[0]) for s in r['sources'] or [] if (s['record_id'] or '').startswith('w')), None)
        for ring in wkb(r['geometry']):
            lon = sum(p[0] for p in ring[:-1]) / (len(ring) - 1)
            lat = sum(p[1] for p in ring[:-1]) / (len(ring) - 1)
            urban_pts.append((lat, lon))
            if dist(lat, lon) < BUILD_R:
                flat = [round(c, 7) for p in ring[:-1] for c in p]
                buildings.append([r['id'][:12], r['num_floors'], r['height'] and round(r['height'], 1), flat, osm])
    print('建築', len(buildings), '／密度點', len(urban_pts))

    # 市區程度：每個地形格子周圍 60 公尺內的建築數
    urban = np.zeros(h.shape)
    for lat, lon in urban_pts:
        x, y = mercator(lat, lon, DEM_Z)
        i, j = int(y - py0), int(x - px0)
        if 0 <= i < h.shape[0] and 0 <= j < h.shape[1]:
            urban[i, j] += 1
    k = 7
    pad = np.pad(urban, k)
    s = sum(np.roll(np.roll(pad, a, 0), b, 1) for a in range(-k, k + 1) for b in range(-k, k + 1) if a * a + b * b <= k * k)[k:-k, k:-k]
    urban = np.clip(s / 18, 0, 1)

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

    np.savez_compressed(os.path.join(HERE, 'terrain.npz'), elev_dm=np.round(h * 10).astype(np.int16),
                        urban=np.round(urban * 255).astype(np.uint8), z=DEM_Z, px0=px0, py0=py0)
    with open(os.path.join(HERE, 'region.json'), 'w') as f:
        json.dump({'source': f'Overture Maps {RELEASE.split("/")[1]}', 'buildings': buildings, 'roads': roads}, f, separators=(',', ':'), ensure_ascii=False)


if __name__ == '__main__':
    main()
