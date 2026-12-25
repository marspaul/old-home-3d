"""幾何累積器：所有東西先丟進 (群組, 材質) 的桶子，最後各合成一個 mesh，減少 draw call。單位公尺、Z 朝上。"""
import glob
import math
import random
from contextlib import contextmanager

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

FONT_PATHS = {
    'hei': '/System/Library/Fonts/STHeiti Medium.ttc',
    'song': '/System/Library/Fonts/Supplemental/Songti.ttc',
    'kai': '/System/Library/AssetsV2/com_apple_MobileAsset_Font8/*/AssetData/BiauKai.ttc',
}
# 手漆的粗字：同一套字型把筆畫往外加粗
BOLD = {'heib': ('hei', .02), 'kaib': ('kai', .016), 'heix': ('hei', .055), 'kaix': ('kai', .034), 'kaiy': ('kai', .058)}


def overlap(p, q, gap=.004):
    """兩個凸多邊形有沒有真的疊到（只碰到邊不算）。"""
    for poly in (p, q):
        for a, b in zip(poly, poly[1:] + poly[:1]):
            nx, ny = b[1] - a[1], a[0] - b[0]
            ln = math.hypot(nx, ny)
            if ln < 1e-6:
                continue
            s, t = ([(x * nx + y * ny) / ln for x, y in r] for r in (p, q))
            if min(max(s), max(t)) - max(min(s), min(t)) < gap:
                return False
    return True


class Kit:
    def __init__(self, uv_scale):
        self.uv_scale = uv_scale
        self.flat, self.smooth = {}, {}
        self.seq, self.count = {}, 0
        self.m = Matrix.Identity(4)
        self.group = 'city'
        self.fonts, self.glyphs = {}, {}
        self.lamps = []
        self.used_text = set()

    @contextmanager
    def at(self, x=0, y=0, z=0, deg=0):
        old = self.m
        self.m = old @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(deg), 4, 'Z')
        yield
        self.m = old

    def place(self, p):
        return tuple(self.m @ Vector(p))

    @contextmanager
    def part(self, name):
        old, self.group = self.group, name
        yield
        self.group = old

    def face(self, pts, mat, normal=None):
        pts = [Vector(p) for p in pts]
        n = Vector((0, 0, 0))
        for i, p in enumerate(pts):
            n += p.cross(pts[(i + 1) % len(pts)])
        if normal is not None and n.dot(Vector(normal)) < 0:
            pts.reverse()
            n = -n
        if n.length < 1e-9:
            return
        n.normalize()
        s = self.uv_scale.get(mat, 1.0)
        if abs(n.z) > 0.8:
            uv = [(p.x / s, p.y / s) for p in pts]
        else:
            t = Vector((-n.y, n.x, 0)).normalized()
            uv = [(p.dot(t) / s, p.z / s) for p in pts]
        v, f, u = self.flat.setdefault((self.group, mat), ([], [], []))
        base = len(v)
        v.extend(self.place(p) for p in pts)
        f.append(tuple(range(base, base + len(pts))))
        u.extend(uv)
        self.count += 1
        self.seq.setdefault((self.group, mat), []).append(self.count)

    def box(self, x0, x1, y0, y1, z0, z1, mat, skip=''):
        x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
        f = self.face
        if 'w' not in skip: f([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], mat, (-1, 0, 0))
        if 'e' not in skip: f([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], mat, (1, 0, 0))
        if 's' not in skip: f([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], mat, (0, -1, 0))
        if 'n' not in skip: f([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], mat, (0, 1, 0))
        if 't' not in skip: f([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], mat, (0, 0, 1))
        if 'b' not in skip: f([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], mat, (0, 0, -1))

    def prism(self, poly, z0, z1, side, top=None):
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))
        if area < 0:
            poly = poly[::-1]
        for a, b in zip(poly, poly[1:] + poly[:1]):
            n = (b[1] - a[1], a[0] - b[0], 0)
            self.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], side, n)
        self.flat_poly(poly, z1, top or side)

    def flat_poly(self, poly, z, mat):
        pts = [Vector((p[0], p[1], z)) for p in poly]
        for tri in tessellate_polygon([pts]):
            self.face([pts[i] for i in tri], mat, (0, 0, 1))

    def wall(self, x0, x1, z0, z1, y, holes, mat, depth=0.18, sign=1):
        """面向 sign*Y 的牆，holes 為 (x0,x1,z0,z1) 開口，自動補開口側面。"""
        xs = sorted({x0, x1, *[h[0] for h in holes], *[h[1] for h in holes]})
        zs = sorted({z0, z1, *[h[2] for h in holes], *[h[3] for h in holes]})
        for a, b in zip(xs, xs[1:]):
            for c, d in zip(zs, zs[1:]):
                mx, mz = (a + b) / 2, (c + d) / 2
                if any(h[0] < mx < h[1] and h[2] < mz < h[3] for h in holes):
                    continue
                self.face([(a, y, c), (b, y, c), (b, y, d), (a, y, d)], mat, (0, sign, 0))
        yb = y - sign * depth
        for a, b, c, d in holes:
            self.face([(a, y, c), (a, yb, c), (a, yb, d), (a, y, d)], mat, (1, 0, 0))
            self.face([(b, y, c), (b, yb, c), (b, yb, d), (b, y, d)], mat, (-1, 0, 0))
            self.face([(a, y, c), (b, y, c), (b, yb, c), (a, yb, c)], mat, (0, 0, 1))
            self.face([(a, y, d), (b, y, d), (b, yb, d), (a, yb, d)], mat, (0, 0, -1))

    def window(self, x0, x1, z0, z1, y, frame, glass, cols=2, rows=(0.7,), w=0.05):
        """面向 +Y 的窗，rows 為橫桿高度比例。"""
        self.face([(x0, y - 0.03, z0), (x1, y - 0.03, z0), (x1, y - 0.03, z1), (x0, y - 0.03, z1)], glass, (0, 1, 0))
        for a, b in ((x0, x0 + w), (x1 - w, x1)):
            self.box(a, b, y - 0.03, y + 0.03, z0, z1, frame, 'sb')
        for a, b in ((z0, z0 + w), (z1 - w, z1)):
            self.box(x0, x1, y - 0.03, y + 0.03, a, b, frame, 'swe')
        for i in range(1, cols):
            c = x0 + (x1 - x0) * i / cols
            self.box(c - w / 2, c + w / 2, y - 0.03, y + 0.02, z0, z1, frame, 'stb')
        for r in rows:
            c = z0 + (z1 - z0) * r
            self.box(x0, x1, y - 0.03, y + 0.02, c - w / 2, c + w / 2, frame, 'swe')

    def holed_panel(self, x0, x1, z0, z1, y0, y1, holes, mat):
        """開有任意形狀洞的板子（XZ 平面），y1 是外側。"""
        outer = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        loops = [outer] + holes
        for y, n in ((y1, 1), (y0, -1)):
            pts = [[Vector((x, z, 0)) for x, z in lp] for lp in loops]
            allp = [p for lp in loops for p in lp]
            for tri in tessellate_polygon(pts):
                self.face([(allp[i][0], y, allp[i][1]) for i in tri], mat, (0, n, 0))
        self.box(x0, x1, y0, y1, z0, z1, mat, 'ns')
        for h in holes:
            cx, cz = sum(p[0] for p in h) / len(h), sum(p[1] for p in h) / len(h)
            for a, b in zip(h, h[1:] + h[:1]):
                mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                self.face([(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])], mat, (cx - mid[0], 0, cz - mid[1]))

    def solid(self, verts, faces, mat):
        s = self.uv_scale.get(mat, 1.0)
        v, f, u = self.smooth.setdefault((self.group, mat), ([], [], []))
        base = len(v)
        v.extend(self.place(p) for p in verts)
        for fc in faces:
            f.append(tuple(base + i for i in fc))
            u.extend(((verts[i][0] + verts[i][1]) / s, verts[i][2] / s) for i in fc)

    def tube(self, p0, p1, r, mat, n=8, caps=False, r1=None):
        p0, p1 = Vector(p0), Vector(p1)
        d = (p1 - p0)
        if d.length < 1e-6:
            return
        d.normalize()
        a = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
        b = d.cross(a)
        r1 = r if r1 is None else r1
        ring = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
        vs = [p0 + (a * c + b * s) * r for c, s in ring] + [p1 + (a * c + b * s) * r1 for c, s in ring]
        self.solid(vs, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat)
        if caps:
            self.face(vs[:n], mat, -d)
            self.face(vs[n:], mat, d)

    def path(self, pts, r, mat, n=5):
        for a, b in zip(pts, pts[1:]):
            self.tube(a, b, r, mat, n)

    def wire(self, a, b, sag=0.6, r=0.011, mat='wire', seg=14):
        a, b = Vector(a), Vector(b)
        pts = []
        for i in range(seg + 1):
            t = i / seg
            p = a.lerp(b, t)
            p.z -= sag * 4 * t * (1 - t)
            pts.append(p)
        self.path(pts, r, mat, 4)

    def disc(self, c, r, mat, normal, n=24, half=False):
        c, nv = Vector(c), Vector(normal).normalized()
        a = Vector((0, 0, 1)).cross(nv).normalized() if abs(nv.z) < 0.9 else Vector((1, 0, 0))
        b = nv.cross(a)
        span = math.pi if half else 2 * math.pi
        cnt = n + 1 if half else n
        self.face([c + (a * math.cos(span * i / n) + b * math.sin(span * i / n)) * r for i in range(cnt)], mat, nv)

    def blob(self, c, r, mat, seed, squash=0.85, rough=0.28):
        rnd = random.Random(seed)
        import bmesh
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
        dirs = [Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized() for _ in range(9)]
        vs = []
        for v in bm.verts:
            bump = max(v.co.normalized().dot(d) for d in dirs)
            k = r * (1 - rough + rough * bump + rnd.uniform(-0.05, 0.05))
            vs.append((c[0] + v.co.x * k, c[1] + v.co.y * k, c[2] + v.co.z * k * squash))
        fs = [[v.index for v in f.verts] for f in bm.faces]
        bm.free()
        self.solid(vs, fs, mat)

    def text(self, s, font, size, origin, u, mat, v=(0, 0, 1), align='CENTER', stretch=1.0):
        """origin 是文字中心，u 是閱讀方向，v 是朝上方向。"""
        self.used_text.add(s)
        key = (s, font, align)
        if key not in self.glyphs:
            font, fat = BOLD.get(font, (font, 0))
            if font not in self.fonts:
                self.fonts[font] = bpy.data.fonts.load(sorted(glob.glob(FONT_PATHS[font]))[0])
            cu = bpy.data.curves.new('txt', 'FONT')
            cu.body, cu.font, cu.resolution_u = s, self.fonts[font], 2
            cu.align_x, cu.offset = align, fat
            ob = bpy.data.objects.new('txt', cu)
            bpy.context.scene.collection.objects.link(ob)
            me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
            vs = [tuple(p.co) for p in me.vertices]
            fs = [tuple(p.vertices) for p in me.polygons]
            if not fs:
                raise RuntimeError(f'字型 {font} 畫不出 {s!r}')
            ys = [p[1] for p in vs]
            mid = (min(ys) + max(ys)) / 2
            self.glyphs[key] = ([(x, y - mid) for x, y, _ in vs], fs)
            bpy.data.objects.remove(ob)
        vs, fs = self.glyphs[key]
        o, u, v = Vector(origin), Vector(u).normalized(), Vector(v).normalized()
        n = u.cross(v)
        pts = [o + u * x * size * stretch + v * y * size for x, y in vs]
        for f in fs:
            self.face([pts[i] for i in f], mat, n)

    def vtext(self, s, font, size, origin, u, mat, pitch=1.12):
        for i, ch in enumerate(s):
            if ch != ' ':
                o = Vector(origin)
                o.z -= i * size * pitch
                self.text(ch, font, size, o, u, mat)

    def settle(self, together, step=.004):
        """兩種材質疊在同一平面會閃：天花板或先畫的那一面往內縮 step，讓後畫的蓋在上面。"""
        planes = {}
        for key, (v, f, _) in self.flat.items():
            for i, idx in enumerate(f):
                p = [Vector(v[j]) for j in idx]
                n = sum((a.cross(b) for a, b in zip(p, p[1:] + p[:1])), Vector())
                if n.length < 2e-3:
                    continue
                n.normalize()
                tag = tuple(round(c * 500) for c in n)
                planes.setdefault(tag, []).append((n.dot(p[0]), key, i, p, n))
        beaten = {}
        for faces in planes.values():
            n = faces[0][4]
            a = n.orthogonal().normalized()
            b = n.cross(a)
            faces.sort(key=lambda t: t[0])
            runs, start = [], 0
            for i in range(1, len(faces) + 1):
                if i == len(faces) or faces[i][0] - faces[i - 1][0] > 4e-4:
                    runs.append(faces[start:i])
                    start = i
            for run in runs:
                if len({t[1][1] for t in run}) < 2:
                    continue
                items = []
                for _, key, i, p, _ in run:
                    q = [(c.dot(a), c.dot(b)) for c in p]
                    items.append((min(c[0] for c in q), max(c[0] for c in q), min(c[1] for c in q), max(c[1] for c in q), key, i, q))
                items.sort(key=lambda t: t[0])
                live = []
                for it in items:
                    live = [o for o in live if o[1] > it[0] + .004]
                    for o in live:
                        if o[4][1] == it[4][1] or o[3] < it[2] + .004 or it[3] < o[2] + .004 or not together(o[4][0], it[4][0]) or not overlap(o[6], it[6]):
                            continue
                        one, two = ((t[4][1] != 'ceiling', self.seq[t[4]][t[5]], t[4], t[5]) for t in (o, it))
                        low, high = sorted((one, two))
                        beaten.setdefault(low[2:], set()).add(high[2:])
                    live.append(it)
        depth = {}

        def level(f):
            if f not in depth:
                depth[f] = 1 + max((level(h) for h in beaten[f] if h in beaten), default=0)
            return depth[f]
        for key, i in beaten:
            v, f, _ = self.flat[key]
            p = [Vector(v[j]) for j in f[i]]
            n = sum((a.cross(b) for a, b in zip(p, p[1:] + p[:1])), Vector()).normalized()
            for j in f[i]:
                v[j] = tuple(Vector(v[j]) - n * step * min(level((key, i)), 3))
        return len(beaten), max(depth.values(), default=0)

    def flush(self, materials):
        for shade, store in (('flat', self.flat), ('smooth', self.smooth)):
            for (group, mat), (v, f, u) in store.items():
                me = bpy.data.meshes.new(f'{group}__{mat}__{shade}')
                me.from_pydata(v, [], f)
                uv = me.uv_layers.new(name='UVMap')
                uv.data.foreach_set('uv', [c for p in u for c in p])
                me.materials.append(materials[mat])
                if shade == 'smooth':
                    me.polygons.foreach_set('use_smooth', [True] * len(f))
                me.update()
                ob = bpy.data.objects.new(me.name, me)
                bpy.context.scene.collection.objects.link(ob)
        for i, p in enumerate(self.lamps):
            e = bpy.data.objects.new(f'lamp_{i}', None)
            e.location = p
            bpy.context.scene.collection.objects.link(e)
