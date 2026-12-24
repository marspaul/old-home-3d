import bpy

# 名稱: (顏色 sRGB, 粗糙度, 金屬度, 貼圖, 貼圖每次重複的公尺數)
# glass_lit_* / sign_* 的夜間發光在網頁端控制
TABLE = {
    'beige_wall': ('#dccbb0', .92, 0, 'plaster', 4.0),
    'concrete_old': ('#aaa394', .95, 0, 'concrete', 3.2),
    'concrete_dark': ('#8a8477', .95, 0, 'concrete', 3.2),
    'concrete_light': ('#c4bfb3', .95, 0, 'concrete', 3.2),
    'plaster_white': ('#e6e2d8', .9, 0, 'plaster', 4.0),
    'plaster_cream': ('#e3d2a4', .9, 0, 'plaster', 4.0),
    'plaster_yellow': ('#cfc194', .9, 0, 'plaster', 4.0),
    'plaster_tan': ('#b89a72', .9, 0, 'plaster', 4.0),
    'plaster_grey': ('#a9aaa6', .9, 0, 'plaster', 4.0),
    'plaster_pink': ('#b5727a', .9, 0, 'plaster', 4.0),
    'plaster_slate': ('#5f6366', .9, 0, 'plaster', 4.0),
    'tile_white': ('#e4e0d6', .45, 0, 'tile', 1.2),
    'tile_grey': ('#8d867c', .5, 0, 'tile', 1.2),
    'tile_brown': ('#6d4a3f', .55, 0, 'tile_brown', 1.2),
    'tile_red': ('#9a5340', .55, 0, 'tile_brown', 1.2),
    'trim_tan': ('#a58d7c', .85, 0, 'plaster', 3.0),
    'awning_green': ('#3fa35c', .6, 0, None, 1),
    'paint_red': ('#b9584a', .9, 0, None, 1),
    'brick': ('#9c5a45', .95, 0, 'brick', 1.0),
    'metal_cream': ('#d8cfa6', .6, .1, 'corrugated', 1.8),
    'metal_green': ('#a9b893', .6, .1, 'corrugated', 1.8),
    'metal_mint': ('#cfdccb', .6, .1, 'corrugated', 1.8),
    'metal_grey': ('#8c8f8f', .55, .3, 'corrugated', 1.8),
    'metal_dark': ('#4d4843', .6, .3, 'corrugated', 1.8),
    'rust_sheet': ('#ffffff', .9, .1, 'rust', 1.8),
    'shutter': ('#b0a894', .5, .35, 'shutter', 1.4),
    'shutter_dark': ('#6e675c', .5, .35, 'shutter', 1.4),
    'teal': ('#5fb7a2', .6, 0, None, 1),
    'teal_dark': ('#2f7d6c', .6, 0, None, 1),
    'frame_beige': ('#cbbfa2', .5, .2, None, 1),
    'frame_brown': ('#6b4f3f', .5, .2, None, 1),
    'frame_dark': ('#35332f', .5, .3, None, 1),
    'frame_white': ('#e8e8e4', .5, .1, None, 1),
    'steel': ('#c5c9cb', .28, .85, None, 1),
    'rail': ('#9b978d', .55, .5, None, 1),
    'rust': ('#7a4a34', .9, .3, None, 1),
    'rebar': ('#4a3a30', .9, .4, None, 1),
    'wire': ('#24242a', .9, 0, None, 1),
    'pvc': ('#d8d5cc', .6, 0, None, 1),
    'black': ('#1d1c1b', .8, 0, None, 1),
    'interior': ('#2b2723', .95, 0, None, 1),
    'wood': ('#6a4329', .8, 0, None, 1),
    'glass': ('#33444a', .12, .35, None, 1),
    'glass_lit_a': ('#3a4648', .15, .3, None, 1),
    'glass_lit_b': ('#34464e', .15, .3, None, 1),
    'glass_home': ('#4d6562', .15, .3, None, 1),
    'glass_shop': ('#59655f', .15, .2, None, 1),
    'red_paper': ('#c5281f', .8, 0, None, 1),
    'gold': ('#d9a83c', .6, 0, None, 1),
    'terracotta': ('#b5643f', .85, 0, None, 1),
    'soil': ('#5a4735', 1, 0, 'ground', 3.0),
    'leaf': ('#5d7f3c', .9, 0, 'leaf', 1.2),
    'leaf_dark': ('#3e5f31', .9, 0, 'leaf', 1.6),
    'leaf_dry': ('#8a7a4a', .95, 0, 'leaf', 1.0),
    'grass': ('#7a8450', 1, 0, 'leaf', 2.0),
    'asphalt': ('#5d5d60', .95, 0, 'asphalt', 5.0),
    'pavement': ('#b3ada2', .95, 0, 'ground', 4.0),
    'lot': ('#b7b2a6', .95, 0, 'ground', 4.0),
    'mark_white': ('#e9e8e2', .8, 0, None, 1),
    'mark_yellow': ('#d9a02c', .8, 0, None, 1),
    'mark_red': ('#b8463c', .8, 0, None, 1),
    'base_side': ('#4a3b30', .95, 0, 'ground', 6.0),
    'paint_green': ('#3f7a5c', .9, 0, None, 1),
    'paint_blue': ('#5a7a9c', .9, 0, None, 1),
    'paint_faded': ('#77705f', .95, 0, None, 1),
    # cloth_*：布、油漆、烤漆板，晚上不會自己發光
    'cloth_green': ('#1f6b4a', .8, 0, None, 1),
    'cloth_red': ('#a92c2a', .7, 0, None, 1),
    'cloth_orange': ('#cf5a30', .8, 0, None, 1),
    'cloth_blue': ('#3f63b8', .7, 0, None, 1),
    'cloth_ice': ('#a9c3d4', .5, 0, None, 1),
    'cloth_white': ('#ecebe3', .8, 0, None, 1),
    'cloth_yellow': ('#e3b83c', .8, 0, None, 1),
    'sign_navy': ('#26357f', .5, 0, None, 1),
    'sign_blue': ('#3f63b8', .5, 0, None, 1),
    'sign_green': ('#1f6b4a', .5, 0, None, 1),
    'sign_red': ('#b32a2a', .5, 0, None, 1),
    'sign_orange': ('#d9572b', .5, 0, None, 1),
    'sign_pink': ('#ea8f98', .5, 0, None, 1),
    'sign_white': ('#f0eee6', .5, 0, None, 1),
    'sign_cream': ('#efe1a8', .5, 0, None, 1),
    'sign_yellow': ('#f1c533', .5, 0, None, 1),
    'sign_ice': ('#bfd4e2', .5, 0, None, 1),
    'sign_ink': ('#2a2622', .7, 0, None, 1),
    'sign_purple': ('#6f3f86', .5, 0, None, 1),
    'sign_lavender': ('#cfc0e2', .5, 0, None, 1),
    'sign_lilac': ('#9a7bb8', .5, 0, None, 1),
    'sign_plum': ('#a02a5c', .5, 0, None, 1),
    'sign_teal': ('#2b7481', .5, 0, None, 1),
    'sign_maroon': ('#8a2a35', .5, 0, None, 1),
    'sign_lantern': ('#c62a1e', .6, 0, None, 1),
    'canopy_metal': ('#6a655c', .6, .2, 'corrugated', 1.8),
    'awning_maroon': ('#5b3236', .7, 0, None, 1),
    'trim_teal': ('#6f8a86', .8, 0, None, 1),
    'glass_cake': ('#b98a4a', .3, 0, None, 1),
    'car_maroon': ('#6d1f28', .28, .45, None, 1),
    'car_olive': ('#8d8c3c', .3, .35, None, 1),
    'van_green': ('#24444a', .3, .4, None, 1),
    'cloth_pink': ('#d98a97', .8, 0, None, 1),
    'awning_cream': ('#d9cfb0', .8, 0, None, 1),
    'paint_rust': ('#c98d70', .95, 0, None, 1),
    'sign_brick': ('#a8504a', .6, 0, None, 1),
    'sign_ghost': ('#a9a392', .8, 0, None, 1),
    'blank_board': ('#cfcabd', .8, 0, None, 1),
    'lamp_glow': ('#fff1d0', .4, 0, None, 1),
    'light_red': ('#ff3b30', .4, 0, None, 1),
    'light_green': ('#2fe07a', .4, 0, None, 1),
    'light_off': ('#2a2a28', .5, 0, None, 1),
    'tail_red': ('#a3201c', .3, 0, None, 1),
    'tyre': ('#1b1b1c', .9, 0, None, 1),
    'car_silver': ('#b4b7b8', .28, .55, None, 1),
    'car_black': ('#1e2124', .22, .5, None, 1),
    'car_gold': ('#b5a98d', .3, .5, None, 1),
    'car_white': ('#e6e6e2', .3, .2, None, 1),
    'car_blue': ('#2f4668', .28, .5, None, 1),
    'car_glass': ('#1c2428', .08, .5, None, 1),
    'scooter_red': ('#a3322c', .35, .2, None, 1),
    'cone': ('#e2602a', .7, 0, None, 1),
}


def srgb(hexcode):
    c = [int(hexcode[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]


def make(images):
    mats = {}
    for name, (hexcode, rough, metal, tex, _) in TABLE.items():
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Roughness'].default_value = rough
        b.inputs['Metallic'].default_value = metal
        col = srgb(hexcode)
        m.diffuse_color = col
        if tex:
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = images[tex][0]
            mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
            mix.inputs['Factor'].default_value = 1
            a, bb = [s for s in mix.inputs if s.type == 'RGBA']
            nt.links.new(t.outputs['Color'], a); bb.default_value = col
            nt.links.new([s for s in mix.outputs if s.type == 'RGBA'][0], b.inputs['Base Color'])
            nimg = nt.nodes.new('ShaderNodeTexImage'); nimg.image = images[tex][1]
            nm = nt.nodes.new('ShaderNodeNormalMap')
            nt.links.new(nimg.outputs['Color'], nm.inputs['Color'])
            nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
        else:
            b.inputs['Base Color'].default_value = col
        mats[name] = m
    return mats


UV_SCALE = {k: v[4] for k, v in TABLE.items()}
