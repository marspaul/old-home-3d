"""抓彰化市區（彰化車站到八卦山）的真實道路、建築、地點和地形，存成 food/data/changhua.json。

用一般 Python 跑（不用 Blender）：
    python3 -m pip install numpy pyarrow requests tifffile imagecodecs
    python3 food/fetch.py

資料來源
- 道路、建築：Overture Maps Foundation（ODbL，道路和多數建築來自 OpenStreetMap contributors）
- 地點：Overture Maps places（CDLA Permissive 2.0），只拿來核對店家座標
- 地形：Copernicus GLO-30 DEM（ESA）
"""
import json
import math
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'data'))
import fetch_region as fr  # noqa: E402  沿用遠景的 Overture／Copernicus 讀法

# 範圍：西到彰化車站外、東到八卦山大佛、南到南瑤宮一帶、北到中正路一段北段
LON0, LON1, LAT0, LAT1 = 120.5225, 120.5590, 24.0640, 24.0970
fr.BBOX = (LON0, LON1, LAT0, LAT1)
fr.HOME = ((LAT0 + LAT1) / 2, (LON0 + LON1) / 2)
ROAD = {'primary', 'secondary', 'tertiary', 'residential', 'unclassified', 'living_street', 'service', 'pedestrian', 'trunk', 'motorway', 'cycleway', 'footway', 'path', 'steps', 'track'}


def name_of(names):
    if not names:
        return ''
    p = names.get('primary') or ''
    for r in names.get('rules') or []:
        if (r.get('language') or '').startswith('zh') and r.get('value'):
            return r['value']
    return p


def main():
    out = {'source': f'Overture Maps {fr.RELEASE.split("/")[1]}, Copernicus GLO-30', 'bbox': [LON0, LAT0, LON1, LAT1]}
    roads = []
    for r in fr.overture('theme=transportation/type=segment/', ['id', 'geometry', 'subtype', 'class', 'names', 'road_flags', 'road_surface', 'level_rules']):
        if r['subtype'] == 'rail':
            cls = 'rail' if r['class'] == 'standard_gauge' else None
        else:
            cls = r['class'] if r['class'] in ROAD else None
        if not cls:
            continue
        flags = sorted({f for x in (r['road_flags'] or []) for f in (x.get('values') or [])})
        surf = next((x.get('value') for x in (r['road_surface'] or []) if x.get('value')), None)
        level = max([x.get('value') or 0 for x in (r['level_rules'] or [])] + [0])
        for line in fr.wkb(r['geometry']):
            roads.append({'k': cls, 'n': name_of(r['names']), 'f': flags, 's': surf, 'l': level, 'p': [round(c, 7) for p in line for c in p]})
    print('道路', len(roads))
    out['roads'] = roads

    blds = []
    for r in fr.overture('theme=buildings/type=building/', ['geometry', 'height', 'num_floors', 'class', 'subtype', 'names']):
        for ring in fr.wkb(r['geometry']):
            blds.append([r['num_floors'], r['height'] and round(r['height'], 1), r['class'] or r['subtype'] or '', name_of(r['names']), [round(c, 7) for p in ring[:-1] for c in p]])
    print('建築', len(blds))
    out['buildings'] = blds

    places = []
    for r in fr.overture('theme=places/type=place/', ['id', 'geometry', 'names', 'basic_category', 'addresses', 'confidence', 'operating_status']):
        lon, lat = struct.unpack_from('<dd' if r['geometry'][0] == 1 else '>dd', r['geometry'], 5)
        if r['operating_status'] == 'permanently_closed':
            continue
        cat = r['basic_category'] or ''
        addr = ((r['addresses'] or [{}])[0] or {}).get('freeform') or ''
        places.append([r['id'][:16], name_of(r['names']), cat, addr, round(lat, 7), round(lon, 7), round(r['confidence'] or 0, 2)])
    print('地點', len(places))
    out['places'] = places

    areas = []
    for r in fr.overture('theme=base/type=water/', ['geometry', 'subtype']):
        for g in fr.wkb(r['geometry']):
            if len(g) > 3:
                areas.append(['water', [round(c, 6) for p in g for c in p]])
    for r in fr.overture('theme=base/type=land_use/', ['geometry', 'class']):
        if r['class'] in ('park', 'garden', 'grass', 'pitch', 'playground', 'school', 'cemetery', 'farmland', 'forest', 'wood', 'meadow'):
            for g in fr.wkb(r['geometry']):
                if len(g) > 3:
                    areas.append([r['class'], [round(c, 6) for p in g for c in p]])
    print('地面', len(areas))
    out['areas'] = areas

    h, lat0, lon0, step = fr.fetch_dem()
    out['dem'] = {'lat0': lat0, 'lon0': lon0, 'step': step, 'shape': list(h.shape), 'dm': np.round(h * 10).astype(int).ravel().tolist()}
    os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
    with open(os.path.join(HERE, 'data', 'changhua.json'), 'w') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    main()
