"""產生騎車版用的老家街角：跟 blender/build.py 同一套，但車和機車只記位置，改用 vehicles.py 的新模型。"""
import json
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'blender'))
import cars  # noqa: E402

spots = []


def note(sort):
    def f(k, paint, kind='sedan', lit=False):
        if k.group in ('home', 'city', 'y16_24', 'y24'):
            m = k.m
            spots.append((sort, paint, kind, *[round(v, 3) for v in m.translation], round(math.degrees(math.atan2(m[1][0], m[0][0])), 2)))
    return f


cars.car, cars.scooter = note('car'), note('scooter')
code = open(os.path.join(HERE, '..', 'blender', 'build.py')).read()
end = "bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'old_home.blend'))"
assert end in code
exec(compile(code[:code.index(end)], 'build', 'exec'), dict(__file__=os.path.join(HERE, '..', 'blender', 'build.py'), __name__='build'))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'home.blend'))
json.dump(spots, open(os.path.join(HERE, 'home_cars.json'), 'w'))
print('CARS', len(spots), sorted({s[:3] for s in spots}))
