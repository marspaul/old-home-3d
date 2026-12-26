"""門口和路邊的雜物：Poly Haven 的 CC0 模型，減面後把貼圖顏色存在頂點上，跟其他東西共用一個材質。"""
import os

import bpy
import numpy as np

MOD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cc0', 'mod')
# 名字: (模型, 面數, 高度公尺)。高度給 None 就用原尺寸
ITEMS = {
    'prop_box': ('cardboard_box_01', 260, .36), 'prop_crate': ('plastic_crate_01', 700, None), 'prop_basket': ('plastic_crate_02', 700, None), 'prop_wood': ('wooden_crate_01', 600, None),
    'prop_chair': ('plastic_monobloc_chair_01', 900, None), 'prop_stool': ('metal_stool_01', 700, .5), 'prop_bin': ('metal_trash_can', 800, None), 'prop_bag': ('trashbag', 500, None),
    'prop_gas': ('small_lpg_tank', 900, None), 'prop_broom': ('plastic_broom', 500, None), 'prop_plant': ('potted_plant_01', 2600, 1.0), 'prop_fern': ('potted_plant_02', 2400, .8), 'prop_pot': ('potted_plant_04', 900, .42),
    'prop_planter': ('planter_box_01', 500, None), 'prop_power': ('utility_box_01', 700, 1.25), 'prop_power2': ('utility_box_02', 800, 1.35),
}


def picture(material):
    """材質接的底色圖（線性值），沒有就回傳純色。"""
    for n in material.node_tree.nodes if material and material.node_tree else ():
        if n.type == 'BSDF_PRINCIPLED':
            s = n.inputs['Base Color']; stack = [l.from_node for l in s.links]
            while stack:
                q = stack.pop()
                if q.type == 'TEX_IMAGE' and q.image:
                    w, h = q.image.size; a = np.empty(w * h * 4, np.float32); q.image.pixels.foreach_get(a); a = a.reshape(h, w, 4)[..., :3]
                    return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4) if q.image.colorspace_settings.name == 'sRGB' else a
                stack += [l.from_node for i in q.inputs for l in i.links]
            return np.array(s.default_value[:3])[None, None]
    return np.full((1, 1, 3), .4)


def convert(name, mat):
    src, faces, tall = ITEMS[name]; had = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MOD, src, f'{src}.gltf'))
    new = [o for o in bpy.data.objects if o not in had]; bpy.context.view_layer.update()
    total = sum(len(o.data.loop_triangles) or (o.data.calc_loop_triangles() or len(o.data.loop_triangles)) for o in new if o.type == 'MESH')
    V, F, C, base = [], [], [], 0
    for o in new:
        if o.type != 'MESH':
            continue
        m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, faces / total)
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.calc_loop_triangles(); w = np.array(o.matrix_world)
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]
        uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        pics = [picture(s) for s in me.materials] or [np.full((1, 1, 3), .4)]
        for p in me.loop_triangles:     # 每個三角形自己的三個點，顏色才不會互相抹掉
            im = pics[min(p.material_index, len(pics) - 1)]; h, wd = im.shape[:2]; q = uv[list(p.loops)]; mid = q.mean(0)
            for vi, t in zip(p.vertices, q):
                t = t * .8 + mid * .2; i, j = int(t[1] % 1 * h) % h, int(t[0] % 1 * wd) % wd; r = max(1, h // 128)
                V.append(co[vi]); C.append(im[max(0, i - r):i + r + 1, max(0, j - r):j + r + 1].mean((0, 1)))
            F.append((base, base + 1, base + 2)); base += 3
    for o in new:
        bpy.data.objects.remove(o)
    V = np.array(V); lo, hi = V.min(0), V.max(0); V -= ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]); V *= tall / (hi[2] - lo[2]) if tall else 1
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F); me.materials.append(mat); me.name = name
    k = me.color_attributes.new('cover', 'FLOAT_COLOR', 'POINT'); k.data.foreach_set('color', np.concatenate([np.array(C), np.ones((len(C), 1))], 1).astype(np.float32).ravel()); me.update()
    return me


def load(mat):
    return {n: convert(n, mat) for n in ITEMS}
