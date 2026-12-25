import math

import bpy

import materials

EXTRA = {
    'sheet_green': ('#5f8f78', .5, .2, 'corrugated', 1.8), 'sheet_blue': ('#54779a', .5, .2, 'corrugated', 1.8),
    'sheet_red': ('#8f5042', .55, .2, 'corrugated', 1.8), 'sheet_white': ('#c9ccc8', .5, .2, 'corrugated', 1.8),
    'roof_temple': ('#c8762f', .55, 0, 'corrugated', 1.0), 'roof_tile': ('#6e5148', .9, 0, 'corrugated', 1.2),
    'roof_old': ('#8f897c', .95, 0, 'concrete', 3.2), 'roof_green': ('#6c8a74', .9, 0, 'concrete', 3.2),
    'water': ('#3c4f45', .08, 0, None, 1), 'pitch_red': ('#9c5443', .95, 0, 'ground', 4.0), 'pitch_green': ('#4f7f58', .95, 0, 'ground', 4.0),
    'buddha': ('#664e52', .55, 0, None, 1), 'lotus': ('#cd951c', .55, 0, None, 1), 'lotus_dark': ('#7d4a24', .65, 0, None, 1), 'jade': ('#2f8a63', .5, 0, None, 1),
    'roof_jade': ('#245c40', .35, 0, None, 1), 'roof_orange': ('#a55f38', .6, 0, None, 1), 'arch_red': ('#93301f', .85, 0, 'plaster', 4.0), 'arch_white': ('#e9e7e0', .8, 0, 'plaster', 4.0),
    'beam_red': ('#6a2a1f', .7, 0, None, 1), 'column_red': ('#9a2a20', .5, 0, None, 1), 'beam_blue': ('#4d7f93', .7, 0, None, 1), 'letter': ('#7a2a1a', .6, 0, None, 1), 'letter_gold': ('#d9b45a', .45, .3, None, 1),
    'granite': ('#a8a399', .9, 0, 'concrete', 3.2), 'granite_dark': ('#6f6c66', .9, 0, 'concrete', 3.2), 'stone_warm': ('#b09a76', .95, 0, 'brick', 1.6), 'lion_stone': ('#a08e78', .92, 0, None, 1), 'saint_stone': ('#b9b5aa', .92, 0, None, 1),
    'paver': ('#a39c90', .92, 0, 'ground', 4.0), 'paver_warm': ('#bfa983', .92, 0, 'ground', 4.0), 'lawn': ('#5b7430', 1, 0, 'leaf', 2.6), 'hedge': ('#4a6a28', .9, 0, 'leaf', 1.2), 'hedge_gold': ('#9c9a2e', .9, 0, 'leaf', 1.2),
    'rock_red': ('#6b4238', .95, 0, None, 1), 'dragon': ('#c2a468', .6, .1, None, 1), 'palm_trunk': ('#a8a398', .95, 0, None, 1), 'palm_shaft': ('#6f8f45', .6, 0, None, 1),
    'court_blue': ('#3f62a8', .9, 0, 'ground', 4.0), 'court_purple': ('#57529a', .9, 0, 'ground', 4.0), 'court_red': ('#a5503f', .9, 0, 'ground', 4.0), 'court_sand': ('#8f8a72', .95, 0, 'ground', 4.0), 'infield': ('#76743f', 1, 0, 'leaf', 3.0),
    'solar': ('#1c2538', .2, .3, None, 1), 'brick_tower': ('#a05f49', .8, 0, 'tile_brown', 1.2), 'raw_concrete': ('#a39d90', .95, 0, 'concrete', 3.2), 'school_cream': ('#e2cf9c', .85, 0, 'plaster', 4.0), 'roof_slate': ('#5c5a57', .8, 0, 'corrugated', 1.2),
    'lotus_light': ('#d8b050', .6, 0, None, 1), 'petal_pink': ('#c47f70', .6, 0, None, 1), 'jade_pale': ('#8fb3a0', .7, 0, None, 1), 'bronze': ('#59655c', .55, .35, None, 1),
    'skin': ('#c69a7c', .6, 0, None, 1), 'pants_navy': ('#2b3448', .85, 0, None, 1), 'pants_grey': ('#5d5f62', .85, 0, None, 1), 'pants_khaki': ('#a08c69', .85, 0, None, 1),
    'bark': ('#5b4a38', .95, 0, None, 1),
}
CLEAN = ('glass', 'car_', 'light_', 'lamp', 'sign_', 'cloth_', 'tail', 'interior', 'water', 'steel', 'foliage', 'mark_', 'letter', 'solar', 'skin', 'pants_', 'black', 'tyre')
HAZE, HAZE_LENGTH = (.64, .71, .80), 3400


def add_materials():
    keep = dict(materials.TABLE)
    materials.TABLE.clear(); materials.TABLE.update(EXTRA)
    images = {i.name[2:]: (i, bpy.data.images['n_' + i.name[2:]]) for i in bpy.data.images if i.name.startswith('t_')}
    materials.make(images)
    materials.TABLE.clear(); materials.TABLE.update(keep); materials.TABLE.update(EXTRA)
    return {**{k: v[4] for k, v in materials.TABLE.items()}}


class Nodes:
    def __init__(self, m):
        self.n, self.l = m.node_tree.nodes, m.node_tree.links

    def new(self, kind, **inputs):
        x = self.n.new(kind)
        for k, v in inputs.items():
            x.inputs[k].default_value = v
        return x

    def noise(self, scale, detail, stretch=(1, 1, 1)):
        geo, mp, t = self.new('ShaderNodeNewGeometry'), self.new('ShaderNodeMapping', Scale=stretch), self.new('ShaderNodeTexNoise', Scale=scale, Detail=detail, Roughness=.65)
        self.l.new(geo.outputs['Position'], mp.inputs[0]); self.l.new(mp.outputs[0], t.inputs['Vector'])
        return t.outputs[0]

    def ramp(self, s, a, b, lo, hi):
        r = self.new('ShaderNodeMapRange')
        self.l.new(s, r.inputs[0])
        for i, v in zip((1, 2, 3, 4), (a, b, lo, hi)):
            r.inputs[i].default_value = v
        return r.outputs[0]

    def mul(self, a, b):
        x = self.new('ShaderNodeMath'); x.operation = 'MULTIPLY'
        self.l.new(a, x.inputs[0]); self.l.new(b, x.inputs[1])
        return x.outputs[0]

    def tint(self, socket, factor):
        v = self.new('ShaderNodeVectorMath'); v.operation = 'SCALE'
        if socket.links:
            self.l.new(socket.links[0].from_socket, v.inputs[0])
        else:
            v.inputs[0].default_value = socket.default_value[:3]
        self.l.new(factor, v.inputs['Scale']); self.l.new(v.outputs[0], socket)


def weather(m):
    b = next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
    if not b or m.name.startswith(CLEAN):
        return
    k = Nodes(m)
    flat = m.name in ('asphalt', 'pavement', 'lot', 'soil', 'ground_cover') or m.name.startswith('pitch')
    blot = k.ramp(k.noise(.35, 8), .3, .7, .70, 1.12)
    second = k.ramp(k.noise(6, 6), .3, .7, .86, 1.1) if flat else k.ramp(k.noise(1.0, 6, (2.4, 2.4, .12)), .34, .66, .80, 1.04)
    f = k.mul(blot, second)
    if m.name != 'ground_cover':
        ao = k.new('ShaderNodeAmbientOcclusion', Distance=.9); ao.samples = 4
        f = k.mul(f, k.ramp(ao.outputs['AO'], .25, .85, .30 if m.name == 'buddha' else .5, 1))
    if m.name == 'asphalt':
        # 補丁和細裂縫
        geo = k.new('ShaderNodeNewGeometry')
        patch, crack = k.new('ShaderNodeTexVoronoi', Scale=.13), k.new('ShaderNodeTexVoronoi', Scale=.22)
        crack.feature = 'DISTANCE_TO_EDGE'
        for t in (patch, crack):
            k.l.new(geo.outputs['Position'], t.inputs['Vector'])
        f = k.mul(f, k.mul(k.ramp(patch.outputs['Color'], 0, 1, .82, 1.14), k.ramp(crack.outputs['Distance'], .002, .009, .72, 1)))
    k.tint(b.inputs['Base Color'], f)
    bump = k.new('ShaderNodeBump', Strength=.25, Distance=.02)
    k.l.new(k.noise(28, 6), bump.inputs['Height'])
    if b.inputs['Normal'].links:
        k.l.new(b.inputs['Normal'].links[0].from_socket, bump.inputs['Normal'])
    k.l.new(bump.outputs[0], b.inputs['Normal'])


def foliage():
    m = bpy.data.materials.new('foliage'); m.use_nodes = True
    k = Nodes(m)
    b = next(x for x in k.n if x.type == 'BSDF_PRINCIPLED')
    info, ramp = k.new('ShaderNodeObjectInfo'), k.new('ShaderNodeValToRGB')
    e = ramp.color_ramp.elements
    e[0].color, e[1].color = (.030, .062, .013, 1), (.105, .135, .032, 1)
    for p, c in ((.35, (.048, .088, .018, 1)), (.7, (.070, .115, .022, 1))):
        e.new(p).color = c
    k.l.new(info.outputs['Random'], ramp.inputs[0]); k.l.new(ramp.outputs[0], b.inputs['Base Color'])
    k.tint(b.inputs['Base Color'], k.ramp(k.noise(.9, 4), .3, .7, .65, 1.35))
    b.inputs['Roughness'].default_value = .55
    tr, mix, out = k.new('ShaderNodeBsdfTranslucent'), k.new('ShaderNodeMixShader'), next(x for x in k.n if x.type == 'OUTPUT_MATERIAL')
    k.l.new(b.inputs['Base Color'].links[0].from_socket, tr.inputs['Color'])
    mix.inputs[0].default_value = .35
    k.l.new(b.outputs[0], mix.inputs[1]); k.l.new(tr.outputs[0], mix.inputs[2]); k.l.new(mix.outputs[0], out.inputs[0])
    return m


def ground_cover():
    m = bpy.data.materials.new('ground_cover'); m.use_nodes = True
    k = Nodes(m)
    b = next(x for x in k.n if x.type == 'BSDF_PRINCIPLED')
    a = k.new('ShaderNodeAttribute'); a.attribute_name = 'cover'
    k.l.new(a.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .95
    return m


def haze(m):
    """空氣透視：離鏡頭越遠越偏天空色，只影響鏡頭直接看到的光線。"""
    k = Nodes(m)
    out = next((x for x in k.n if x.type == 'OUTPUT_MATERIAL' and x.is_active_output), None)
    if not out or not out.inputs[0].links:
        return
    src = out.inputs[0].links[0].from_socket
    path, em, mix = k.new('ShaderNodeLightPath'), k.new('ShaderNodeEmission', Color=(*HAZE, 1), Strength=.62), k.new('ShaderNodeMixShader')
    e = k.new('ShaderNodeMath'); e.operation = 'EXPONENT'
    neg = k.new('ShaderNodeMath'); neg.operation = 'DIVIDE'; neg.inputs[1].default_value = -HAZE_LENGTH
    one = k.new('ShaderNodeMath'); one.operation = 'SUBTRACT'; one.inputs[0].default_value = 1
    k.l.new(path.outputs['Ray Length'], neg.inputs[0]); k.l.new(neg.outputs[0], e.inputs[0]); k.l.new(e.outputs[0], one.inputs[1])
    k.l.new(k.mul(one.outputs[0], path.outputs['Is Camera Ray']), mix.inputs[0])
    k.l.new(src, mix.inputs[1]); k.l.new(em.outputs[0], mix.inputs[2]); k.l.new(mix.outputs[0], out.inputs[0])


def sky(elevation=27, azimuth=-68, strength=.12):
    sc = bpy.context.scene
    w = bpy.data.worlds.new('film'); sc.world = w; w.use_nodes = True
    s = w.node_tree.nodes.new('ShaderNodeTexSky')
    s.sky_type = 'MULTIPLE_SCATTERING'
    s.sun_elevation, s.sun_rotation, s.sun_size = math.radians(elevation), math.radians(azimuth), math.radians(1.0)
    bg = w.node_tree.nodes['Background']
    # 薄雲：把視線投到高空的平面上取噪聲
    k = Nodes(w)
    tc, sep, comb, up = k.new('ShaderNodeTexCoord'), k.new('ShaderNodeSeparateXYZ'), k.new('ShaderNodeCombineXYZ'), k.new('ShaderNodeMath')
    up.operation = 'ADD'; up.inputs[1].default_value = .10
    k.l.new(tc.outputs['Generated'], sep.inputs[0]); k.l.new(sep.outputs['Z'], up.inputs[0])
    for i in 'XY':
        d = k.new('ShaderNodeMath'); d.operation = 'DIVIDE'
        k.l.new(sep.outputs[i], d.inputs[0]); k.l.new(up.outputs[0], d.inputs[1]); k.l.new(d.outputs[0], comb.inputs[i])
    noise = k.new('ShaderNodeTexNoise', Scale=.9, Detail=9, Roughness=.62, Distortion=.5)
    k.l.new(comb.outputs[0], noise.inputs['Vector'])
    amount = k.mul(k.ramp(noise.outputs[0], .50, .74, 0, .62), k.ramp(sep.outputs['Z'], .02, .16, 0, 1))
    mix = k.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    a, b = [x for x in mix.inputs if x.type == 'RGBA']
    k.l.new(amount, mix.inputs['Factor']); k.l.new(s.outputs[0], a); b.default_value = (7.6, 7.8, 8.2, 1)
    k.l.new([x for x in mix.outputs if x.type == 'RGBA'][0], bg.inputs[0]); bg.inputs[1].default_value = strength
