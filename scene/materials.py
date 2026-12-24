"""Every surface in the room. Call get("name") to use one."""
from pathlib import Path

import bpy

TEX = Path(__file__).resolve().parents[1] / "assets/textures"
_made = {}


def _new(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    return m, t, t.nodes["Principled BSDF"]


def _set(bsdf, **values):
    for key, v in values.items():
        bsdf.inputs[key.replace("_", " ")].default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 else v


def _image(tree, file, color=False, scale=(1, 1, 1), rotate=(0, 0, 0), uv=False):
    n = tree.nodes
    tex, coord, place = n.new("ShaderNodeTexImage"), n.new("ShaderNodeTexCoord"), n.new("ShaderNodeMapping")
    tex.image = bpy.data.images.load(str(TEX / file), check_existing=True)
    if not color:
        tex.image.colorspace_settings.name = "Non-Color"
    if not uv:
        tex.projection, tex.projection_blend = "BOX", 0.15
    place.inputs["Scale"].default_value, place.inputs["Rotation"].default_value = scale, rotate
    tree.links.new(coord.outputs["UV" if uv else "Object"], place.inputs["Vector"])
    tree.links.new(place.outputs["Vector"], tex.inputs["Vector"])
    return tex


def _brush(tree, color, amount=0.22, size=0.055, hue=0.016):
    """Paint feel: broad dabs that shift the color a little lighter, darker, warmer or cooler."""
    n, link = tree.nodes, tree.links.new
    coord, wobble, dabs, shift, out = (n.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeTexNoise",
                                                        "ShaderNodeTexVoronoi", "ShaderNodeVectorMath",
                                                        "ShaderNodeHueSaturation"))
    wobble.inputs["Scale"].default_value, wobble.inputs["Detail"].default_value = 1.1 / size, 2
    shift.operation = "MULTIPLY_ADD"
    shift.inputs[1].default_value = (size * 1.3,) * 3
    link(coord.outputs["Object"], wobble.inputs["Vector"])
    link(wobble.outputs["Color"], shift.inputs[0])
    link(coord.outputs["Object"], shift.inputs[2])
    dabs.feature, dabs.inputs["Scale"].default_value = "SMOOTH_F1", 1 / size
    dabs.inputs["Smoothness"].default_value = 0.35
    link(shift.outputs[0], dabs.inputs["Vector"])
    split = n.new("ShaderNodeSeparateColor")
    link(dabs.outputs["Color"], split.inputs[0])
    for channel, socket, low, high in (("Red", "Value", 1 - amount, 1 + amount), ("Green", "Hue", 0.5 - hue, 0.5 + hue),
                                       ("Blue", "Saturation", 0.92, 1.22)):
        r = n.new("ShaderNodeMapRange")
        r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = low, high
        link(split.outputs[channel], r.inputs["Value"])
        link(r.outputs["Result"], out.inputs[socket])
    link(color, out.inputs["Color"])
    return out.outputs["Color"]


def _photo(name, base, size, tint=(1, 1, 1), value=1.0, saturation=1.0, rough=(0.3, 0.7), bump=0.4, coat=0.0,
           rotate=(0, 0, 0), vary=0.0, dab=0.055, hue=0.5):
    """A photographed surface: color, roughness and relief, repeating every `size` meters."""
    m, t, b = _new(name)
    n, link, s = t.nodes, t.links.new, (1 / size,) * 3
    hsv, mix = n.new("ShaderNodeHueSaturation"), n.new("ShaderNodeMix")
    hsv.inputs["Value"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Hue"].default_value = value, saturation, hue
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs["Factor"].default_value = 1
    mix.inputs[7].default_value = (*tint, 1)
    link(_image(t, base + "_color.jpg", True, s, rotate).outputs["Color"], hsv.inputs["Color"])
    link(hsv.outputs["Color"], mix.inputs[6])
    link(_brush(t, mix.outputs[2], size=dab), b.inputs["Base Color"])
    if vary:  # neighbours made of the same material differ slightly
        info, spread = n.new("ShaderNodeObjectInfo"), n.new("ShaderNodeMapRange")
        spread.inputs["To Min"].default_value, spread.inputs["To Max"].default_value = value * (1 - vary), value * (1 + vary)
        link(info.outputs["Random"], spread.inputs["Value"])
        link(spread.outputs["Result"], hsv.inputs["Value"])
    ramp = n.new("ShaderNodeMapRange")
    ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = rough
    link(_image(t, base + "_rough.jpg", False, s, rotate).outputs["Color"], ramp.inputs["Value"])
    link(ramp.outputs["Result"], b.inputs["Roughness"])
    height = n.new("ShaderNodeBump")
    height.inputs["Strength"].default_value, height.inputs["Distance"].default_value = bump, 0.0015
    link(_image(t, base + "_color.jpg", True, s, rotate).outputs["Color"], height.inputs["Height"])
    link(height.outputs["Normal"], b.inputs["Normal"])
    if coat:
        _set(b, Coat_Weight=coat, Coat_Roughness=0.16)
    return m


def _plain(name, color, rough=0.5, metal=0.0, **more):
    m, _, b = _new(name)
    _set(b, Base_Color=color, Roughness=rough, Metallic=metal, **more)
    return m


def _glow(name, color, strength):
    m, _, b = _new(name)
    _set(b, Base_Color=(0, 0, 0), Emission_Color=color, Emission_Strength=strength)
    return m


def _metal(name, color, rough, wear=0.12, scale=90):
    m, t, b = _new(name)
    noise, ramp = t.nodes.new("ShaderNodeTexNoise"), t.nodes.new("ShaderNodeMapRange")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = scale, 5
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.3, 0.7
    ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = rough - wear, rough + wear
    t.links.new(noise.outputs["Fac"], ramp.inputs["Value"])
    t.links.new(ramp.outputs["Result"], b.inputs["Roughness"])
    _set(b, Base_Color=color, Metallic=1.0)
    return m


def _leaf(name, dark, light, shine=0.36):
    m, t, b = _new(name)
    n, link = t.nodes, t.links.new
    info, mix, uv = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeMix"), n.new("ShaderNodeTexCoord")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value, mix.inputs[7].default_value = (*dark, 1), (*light, 1)
    link(info.outputs["Random Per Island"], mix.inputs["Factor"])
    # a pale midrib and faint side veins, from the leaf's own coordinates
    split, rib, vein = n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeMath"), n.new("ShaderNodeMapRange")
    link(uv.outputs["UV"], split.inputs["Vector"])
    rib.operation = "PINGPONG"
    rib.inputs[1].default_value = 0.5
    link(split.outputs["X"], rib.inputs[0])
    vein.inputs["From Min"].default_value, vein.inputs["From Max"].default_value = 0.43, 0.5
    link(rib.outputs[0], vein.inputs["Value"])
    pale = n.new("ShaderNodeMix")
    pale.data_type = "RGBA"
    pale.inputs[7].default_value = (*(min(1, c * 1.9 + 0.02) for c in light), 1)
    link(vein.outputs["Result"], pale.inputs["Factor"])
    link(mix.outputs[2], pale.inputs[6])
    link(pale.outputs[2], b.inputs["Base Color"])
    _set(b, Roughness=shine)
    through, both = n.new("ShaderNodeBsdfTranslucent"), n.new("ShaderNodeMixShader")
    link(pale.outputs[2], through.inputs["Color"])
    both.inputs["Fac"].default_value = 0.28
    link(b.outputs[0], both.inputs[1])
    link(through.outputs[0], both.inputs[2])
    link(both.outputs[0], n["Material Output"].inputs["Surface"])
    return m


def _paper(name, color, ruled=0.0):
    m, t, b = _new(name)
    n, link = t.nodes, t.links.new
    noise, bump = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeBump")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 700, 3
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.10, 0.0004
    link(noise.outputs["Fac"], bump.inputs["Height"])
    link(bump.outputs["Normal"], b.inputs["Normal"])
    _set(b, Base_Color=color, Roughness=0.82, Subsurface_Weight=0.08, Subsurface_Scale=0.004)
    if ruled:  # thin lines every `ruled` meters across the page
        uv, split, saw, line, mix = (n.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMath",
                                                       "ShaderNodeMath", "ShaderNodeMix"))
        link(uv.outputs["UV"], split.inputs["Vector"])
        saw.operation, line.operation = "MODULO", "LESS_THAN"
        saw.inputs[1].default_value, line.inputs[1].default_value = ruled, ruled * 0.055
        link(split.outputs["Y"], saw.inputs[0])
        link(saw.outputs[0], line.inputs[0])
        mix.data_type = "RGBA"
        mix.inputs[6].default_value, mix.inputs[7].default_value = (*color, 1), (0.36, 0.40, 0.48, 1)
        link(line.outputs[0], mix.inputs["Factor"])
        link(mix.outputs[2], b.inputs["Base Color"])
    return m


def _glass(name="glass", ior=1.38, tint=(0.93, 0.96, 0.97)):
    """Window glass: mostly see-through, with a faint reflection of the warm room."""
    m, t, _ = _new(name)
    n, link = t.nodes, t.links.new
    clear, shine, both, angle = (n.new(k) for k in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy",
                                                   "ShaderNodeMixShader", "ShaderNodeFresnel"))
    clear.inputs["Color"].default_value = (*tint, 1)
    shine.inputs["Roughness"].default_value = 0.03
    angle.inputs["IOR"].default_value = ior
    soft = n.new("ShaderNodeMath")  # thin glass must not turn into a black outline at its edges
    soft.operation = "MINIMUM"
    soft.inputs[1].default_value = 0.6 if name == "glass" else 0.22
    link(angle.outputs[0], soft.inputs[0])
    link(soft.outputs[0], both.inputs["Fac"])
    link(clear.outputs[0], both.inputs[1])
    link(shine.outputs[0], both.inputs[2])
    link(both.outputs[0], n["Material Output"].inputs["Surface"])
    return m


def _water():
    m, _, b = _new("water")
    _set(b, Base_Color=(1, 1, 1), Roughness=0.0, IOR=1.33, Transmission_Weight=1.0)
    return m


def _veil(name, file, color, strength, density=1.0):
    """See-through sheet that only adds a little light: steam, mist, rain."""
    m, t, _ = _new(name)
    n, link = t.nodes, t.links.new
    clear, glow, both, gain = (n.new(k) for k in ("ShaderNodeBsdfTransparent", "ShaderNodeEmission",
                                                 "ShaderNodeMixShader", "ShaderNodeMath"))
    glow.inputs["Color"].default_value, glow.inputs["Strength"].default_value = (*color, 1), strength
    gain.operation = "MULTIPLY"
    gain.inputs[1].default_value = density
    link(_image(t, file, uv=True).outputs["Color"], gain.inputs[0])
    link(gain.outputs[0], both.inputs["Fac"])
    link(clear.outputs[0], both.inputs[1])
    link(glow.outputs[0], both.inputs[2])
    link(both.outputs[0], n["Material Output"].inputs["Surface"])
    return m


def _streak():
    m, t, _ = _new("rain_streak")
    n, link = t.nodes, t.links.new
    clear, glow, both = (n.new(k) for k in ("ShaderNodeBsdfTransparent", "ShaderNodeEmission", "ShaderNodeMixShader"))
    glow.inputs["Color"].default_value, glow.inputs["Strength"].default_value = (0.62, 0.74, 1, 1), 0.085
    both.inputs["Fac"].default_value = 0.22
    link(clear.outputs[0], both.inputs[1])
    link(glow.outputs[0], both.inputs[2])
    link(both.outputs[0], n["Material Output"].inputs["Surface"])
    return m


def _floodlit(name, color, strength, base_z, fade, file=None, size=14.0, uv=False, contrast=1.0):
    """Stone lit from the ground by warm floodlights. Cheap and free of noise at 220 meters."""
    m, t, b = _new(name)
    n, link = t.nodes, t.links.new
    geo, dot, up, split, drop, power, both, noise = (n.new(k) for k in (
        "ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeMapRange", "ShaderNodeSeparateXYZ",
        "ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeTexNoise"))
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = (-0.42, -0.78, -0.46)
    link(geo.outputs["Normal"], dot.inputs[0])
    up.inputs["From Min"].default_value, up.inputs["From Max"].default_value = -0.35, 1.0
    up.inputs["To Min"].default_value, up.inputs["To Max"].default_value = 0.05, 1.0
    link(dot.outputs["Value"], up.inputs["Value"])
    link(geo.outputs["Position"], split.inputs[0])
    drop.inputs["From Min"].default_value, drop.inputs["From Max"].default_value = base_z, base_z + fade
    drop.inputs["To Min"].default_value, drop.inputs["To Max"].default_value = 1.0, 0.16
    link(split.outputs["Z"], drop.inputs["Value"])
    noise.inputs["Scale"].default_value = 0.35
    link(geo.outputs["Position"], noise.inputs["Vector"])
    power.operation = both.operation = "MULTIPLY"
    link(up.outputs[0], power.inputs[0])
    link(drop.outputs[0], power.inputs[1])
    grain = n.new("ShaderNodeMapRange")
    grain.inputs["To Min"].default_value, grain.inputs["To Max"].default_value = 0.55 * strength, 1.45 * strength
    link(noise.outputs["Fac"], grain.inputs["Value"])
    link(power.outputs[0], both.inputs[0])
    link(grain.outputs[0], both.inputs[1])
    _set(b, Base_Color=tuple(c * 0.4 for c in color), Roughness=0.8, Emission_Color=color)
    level = both.outputs[0]
    if file:
        tex, spread, detail = _image(t, file, uv=uv, scale=(1, 1, 1) if uv else (1 / size,) * 3), n.new("ShaderNodeMapRange"), n.new("ShaderNodeMath")
        spread.inputs["To Min"].default_value, spread.inputs["To Max"].default_value = 1 - 0.85 * contrast, 1 + 0.62 * contrast
        detail.operation = "MULTIPLY"
        link(tex.outputs["Color"], spread.inputs["Value"])
        link(level, detail.inputs[0])
        link(spread.outputs["Result"], detail.inputs[1])
        level = detail.outputs[0]
    link(level, b.inputs["Emission Strength"])
    return m


def _printed(name, file, rough=0.6, tint=(1, 1, 1), scale=(1, 1, 1), bump=0.0, metal=0.0, coat=0.0, over=None, glow=0.0):
    """A picture laid on the surface by its own coordinates. `over` shows through where the picture is clear."""
    m, t, b = _new(name)
    n, link = t.nodes, t.links.new
    tex, times = _image(t, file, True, scale, uv=True), n.new("ShaderNodeMix")
    times.data_type, times.blend_type = "RGBA", "MULTIPLY"
    times.inputs["Factor"].default_value, times.inputs[7].default_value = 1, (*tint, 1)
    link(tex.outputs["Color"], times.inputs[6])
    color = times.outputs[2]
    if over:
        lay = n.new("ShaderNodeMix")
        lay.data_type = "RGBA"
        lay.inputs[6].default_value = (*over, 1)
        link(tex.outputs["Alpha"], lay.inputs["Factor"])
        link(color, lay.inputs[7])
        color = lay.outputs[2]
    link(color, b.inputs["Base Color"])
    _set(b, Roughness=rough, Metallic=metal, Coat_Weight=coat, Coat_Roughness=0.08)
    if bump:
        h = n.new("ShaderNodeBump")
        h.inputs["Strength"].default_value, h.inputs["Distance"].default_value = bump, 0.001
        link(tex.outputs["Color"], h.inputs["Height"])
        link(h.outputs["Normal"], b.inputs["Normal"])
    return m


def _engraved(name, file, color, rough=0.32, scale=(1, 1, 1)):
    """Metal with dark engraved lines."""
    m = _printed(name, file, rough, color, scale, 0.7, 1.0)
    t = m.node_tree
    noise, ramp = t.nodes.new("ShaderNodeTexNoise"), t.nodes.new("ShaderNodeMapRange")
    noise.inputs["Scale"].default_value = 70
    ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = rough - 0.12, rough + 0.18
    t.links.new(noise.outputs["Fac"], ramp.inputs["Value"])
    t.links.new(ramp.outputs[0], t.nodes["Principled BSDF"].inputs["Roughness"])
    return m


def _foil(name, file):
    """Gold lettering: clear around the letters, so the leather shows."""
    m, t, b = _new(name)
    n, link = t.nodes, t.links.new
    _set(b, Base_Color=(0.88, 0.62, 0.27), Metallic=0.85, Roughness=0.36)
    clear, both = n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeMixShader")
    link(_image(t, file, True, uv=True).outputs["Alpha"], both.inputs["Fac"])
    link(clear.outputs[0], both.inputs[1])
    link(b.outputs[0], both.inputs[2])
    link(both.outputs[0], n["Material Output"].inputs["Surface"])
    return m


def _pane(name, color, strength):
    """Colored lantern glass, lit from inside, brighter toward the flame."""
    m, t, b = _new(name)
    n, link = t.nodes, t.links.new
    face, ramp, noise, times = (n.new(k) for k in ("ShaderNodeLayerWeight", "ShaderNodeMapRange", "ShaderNodeTexNoise", "ShaderNodeMath"))
    noise.inputs["Scale"].default_value = 55
    ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = strength * 1.35, strength * 0.35
    link(face.outputs["Facing"], ramp.inputs["Value"])
    times.operation = "MULTIPLY_ADD"
    times.inputs[2].default_value = strength * 0.1
    link(ramp.outputs[0], times.inputs[0])
    link(noise.outputs["Fac"], times.inputs[1])
    _set(b, Base_Color=tuple(c * 0.5 for c in color), Roughness=0.12, Emission_Color=color, Coat_Weight=0.5)
    link(times.outputs[0], b.inputs["Emission Strength"])
    return m


def _autumn(name, stops, shine=0.42, by_tree=False):
    """Autumn leaves: every leaf (or every far-off tree) takes its own color from the range, and light shines through."""
    m, t, b = _new(name)
    n, link = t.nodes, t.links.new
    pick, ramp = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeValToRGB")
    source = pick.outputs["Random Per Island"]
    if by_tree:
        tree, blend = n.new("ShaderNodeObjectInfo"), n.new("ShaderNodeMath")
        blend.operation = "MULTIPLY_ADD"
        blend.inputs[1].default_value = 0.22
        shrink = n.new("ShaderNodeMath")
        shrink.operation = "MULTIPLY"
        shrink.inputs[1].default_value = 0.78
        link(tree.outputs["Random"], shrink.inputs[0])
        link(source, blend.inputs[0])
        link(shrink.outputs[0], blend.inputs[2])
        source = blend.outputs[0]
    link(source, ramp.inputs["Fac"])
    e = ramp.color_ramp.elements
    for i, c in enumerate(stops):
        k = e[0] if i == 0 else e[1] if i == len(stops) - 1 else e.new(i / (len(stops) - 1))
        k.color = (*c, 1)
    e[len(e) - 1].position = 1.0
    link(ramp.outputs["Color"], b.inputs["Base Color"])
    _set(b, Roughness=shine)
    through, both = n.new("ShaderNodeBsdfTranslucent"), n.new("ShaderNodeMixShader")
    link(ramp.outputs["Color"], through.inputs["Color"])
    both.inputs["Fac"].default_value = 0.42
    link(b.outputs[0], both.inputs[1])
    link(through.outputs[0], both.inputs[2])
    link(both.outputs[0], n["Material Output"].inputs["Surface"])
    return m


def _lit_picture(name, file, strength):
    """A painted scene that glows, such as the room behind a window."""
    m, t, b = _new(name)
    _set(b, Base_Color=(0.02, 0.02, 0.02), Roughness=0.08, Emission_Strength=strength)
    t.links.new(_image(t, file, True, uv=True).outputs["Color"], b.inputs["Emission Color"])
    return m


def _wet(name, base, size, tint, value, puddles=0.45, rough=(0.16, 0.5)):
    """Wet ground: darker, shiny, with smooth puddles that mirror the lamps."""
    m = _photo(name, base, size, tint, value, 0.8, rough, 0.8, 0.0, dab=1.4)
    t = m.node_tree
    n, link, b = t.nodes, t.links.new, t.nodes["Principled BSDF"]
    coord, noise, ramp, mix = (n.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMix"))
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 0.42, 4
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 1 - puddles, 1 - puddles + 0.05
    link(coord.outputs["Object"], noise.inputs["Vector"])
    link(noise.outputs["Fac"], ramp.inputs["Value"])
    source = b.inputs["Roughness"].links[0].from_socket
    link(ramp.outputs["Result"], mix.inputs["Factor"])
    link(source, mix.inputs[2])
    mix.inputs[3].default_value = 0.035
    link(mix.outputs[0], b.inputs["Roughness"])
    bump = next(k for k in n if k.type == "BUMP")
    calm = n.new("ShaderNodeMapRange")
    calm.inputs["To Min"].default_value, calm.inputs["To Max"].default_value = 0.8, 0.04
    link(ramp.outputs["Result"], calm.inputs["Value"])
    link(calm.outputs["Result"], bump.inputs["Strength"])
    _set(b, Specular_IOR_Level=0.8)
    return m


def _halo(name, color, strength):
    return _veil(name, "halo.png", color, strength, 0.9)


def sink_into_fog(materials):
    """Fade each outdoor surface into the night fog: more with distance, most of all low in the valley."""
    for m in materials:
        if not m or m.get("fogged"):
            continue
        m["fogged"] = True
        t = m.node_tree
        n, link = t.nodes, t.links.new
        end = n["Material Output"].inputs["Surface"]
        before = end.links[0].from_socket
        cam, geo, split = n.new("ShaderNodeCameraData"), n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeSeparateXYZ")
        link(geo.outputs["Position"], split.inputs[0])

        def op(kind, a, b=None, c=None):
            k = n.new("ShaderNodeMath")
            k.operation = kind
            for i, v in enumerate((a, b, c)):
                if v is None:
                    continue
                if isinstance(v, (int, float)):
                    k.inputs[i].default_value = v
                else:
                    link(v, k.inputs[i])
            return k.outputs[0]

        far = op("MAXIMUM", op("SUBTRACT", cam.outputs["View Distance"], 24.0), 0.0)
        low = op("EXPONENT", op("MULTIPLY", op("ADD", split.outputs["Z"], 10.0), -0.16))
        low = op("MINIMUM", low, 2.2)
        thick = op("ADD", op("MULTIPLY", far, op("MULTIPLY_ADD", low, 0.0030, 0.0021)), op("MULTIPLY", op("MULTIPLY", far, far), 1.05e-5))
        fac = op("SUBTRACT", 1.0, op("EXPONENT", op("MULTIPLY", thick, -1.0)))
        warm = op("MULTIPLY", op("MINIMUM", low, 1.0), op("EXPONENT", op("MULTIPLY", far, -0.012)))
        color, fog, both = n.new("ShaderNodeMix"), n.new("ShaderNodeEmission"), n.new("ShaderNodeMixShader")
        color.data_type = "RGBA"
        color.inputs[6].default_value, color.inputs[7].default_value = (0.0200, 0.0275, 0.0450, 1), (0.0560, 0.0375, 0.0245, 1)
        link(warm, color.inputs["Factor"])
        link(color.outputs[2], fog.inputs["Color"])
        link(fac, both.inputs["Fac"])
        link(before, both.inputs[1])
        link(fog.outputs[0], both.inputs[2])
        link(both.outputs[0], end)


TURN = (0, 0, 1.5708)
RED, ORANGE, GOLD = ((0.16, 0.012, 0.010), (0.34, 0.030, 0.012), (0.46, 0.070, 0.014)), ((0.30, 0.040, 0.010), (0.52, 0.115, 0.016), (0.62, 0.20, 0.028)), ((0.46, 0.14, 0.018), (0.64, 0.30, 0.035), (0.58, 0.38, 0.07))
RECIPES = {
    "wood": lambda: _photo("wood", "dark_wood", 0.60, (1.0, 0.86, 0.70), 0.95, 0.76, (0.30, 0.58), 0.4, 0.10, vary=0.10, hue=0.520),
    "wood_up": lambda: _photo("wood_up", "dark_wood", 0.60, (1.0, 0.86, 0.70), 0.95, 0.76, (0.30, 0.58), 0.4, 0.10,
                              (0, 1.5708, 0), 0.08, hue=0.520),
    "shelf": lambda: _photo("shelf", "dark_wood", 0.70, (0.95, 0.82, 0.68), 0.66, 0.76, (0.38, 0.62), 0.4, hue=0.520),
    "stand": lambda: _photo("stand", "rosewood_veneer1", 0.34, (1.0, 0.76, 0.54), 0.74, 1.0, (0.26, 0.48), 0.25, 0.30),
    "frame": lambda: _photo("frame", "rosewood_veneer1", 0.25, (0.80, 0.62, 0.48), 0.55, 0.9, (0.30, 0.50), 0.25, 0.25),
    "leather_red": lambda: _photo("leather_red", "leather_red_03", 0.16, (0.9, 0.7, 0.66), 0.62, 1.0, (0.36, 0.6), 0.5, vary=0.22),
    "leather_brown": lambda: _photo("leather_brown", "brown_leather", 0.16, (0.9, 0.78, 0.66), 0.62, 1.0, (0.36, 0.6), 0.5, vary=0.25),
    "leather_green": lambda: _photo("leather_green", "leather_red_03", 0.16, (0.10, 0.80, 0.50), 0.72, 0.45, (0.36, 0.6), 0.5, vary=0.22),
    "leather_navy": lambda: _photo("leather_navy", "leather_red_03", 0.16, (0.13, 0.55, 1.35), 0.95, 0.42, (0.36, 0.6), 0.5, vary=0.22),
    "cloth_olive": lambda: _photo("cloth_olive", "book_pattern", 0.10, (0.9, 0.85, 0.75), 0.8, 0.8, (0.7, 0.95), 0.7, vary=0.2),
    "cloth_grey": lambda: _photo("cloth_grey", "book_pattern", 0.10, (0.9, 0.85, 0.95), 1.2, 0.15, (0.7, 0.95), 0.7, vary=0.3),
    "gold": lambda: _metal("gold", (0.86, 0.58, 0.22), 0.30),
    "brass": lambda: _metal("brass", (0.72, 0.46, 0.17), 0.34, 0.16, 60),
    "steel": lambda: _metal("steel", (0.52, 0.51, 0.49), 0.36, 0.14, 45),
    "pot": lambda: _metal("pot", (0.40, 0.36, 0.31), 0.44, 0.16, 35),
    "black": lambda: _plain("black", (0.018, 0.017, 0.016), 0.30, 0.0, Coat_Weight=0.35, Coat_Roughness=0.22),
    "rubber": lambda: _plain("rubber", (0.02, 0.019, 0.018), 0.62),
    "shade_inside": lambda: _plain("shade_inside", (0.86, 0.80, 0.70), 0.45),
    "paper": lambda: _paper("paper", (0.80, 0.71, 0.56)),
    "ruled": lambda: _paper("ruled", (0.66, 0.59, 0.47), 0.0075),
    "page": lambda: _paper("page", (0.74, 0.66, 0.52)),
    "page_edge": lambda: _paper("page_edge", (0.70, 0.58, 0.40)),
    "note": lambda: _paper("note", (0.83, 0.70, 0.42)),
    "ink": lambda: _plain("ink", (0.035, 0.040, 0.075), 0.5),
    "glaze": lambda: _plain("glaze", (0.030, 0.033, 0.036), 0.20, 0.0, Coat_Weight=0.6, Coat_Roughness=0.06),
    "decal": lambda: _plain("decal", (0.72, 0.68, 0.58), 0.45),
    "tea": lambda: _plain("tea", (0.10, 0.028, 0.007), 0.04, 0.0, Coat_Weight=0.8, Coat_Roughness=0.02),
    "soil": lambda: _plain("soil", (0.030, 0.019, 0.012), 0.95),
    "stem": lambda: _plain("stem", (0.10, 0.13, 0.045), 0.55),
    "bead": lambda: _plain("bead", (0.14, 0.050, 0.020), 0.24, 0.0, Coat_Weight=0.5, Coat_Roughness=0.10),
    "thread": lambda: _plain("thread", (0.16, 0.085, 0.030), 0.9),
    "pencil_a": lambda: _plain("pencil_a", (0.42, 0.13, 0.035), 0.4),
    "pencil_b": lambda: _plain("pencil_b", (0.045, 0.075, 0.12), 0.4),
    "leaf_soft": lambda: _leaf("leaf_soft", (0.030, 0.070, 0.016), (0.110, 0.175, 0.036)),
    "leaf_shiny": lambda: _leaf("leaf_shiny", (0.018, 0.058, 0.018), (0.060, 0.125, 0.032), 0.24),
    "tree": lambda: _leaf("tree", (0.016, 0.034, 0.014), (0.052, 0.090, 0.030), 0.30),
    "bark": lambda: _plain("bark", (0.020, 0.016, 0.012), 0.9),
    "ground": lambda: _plain("ground", (0.018, 0.022, 0.024), 1.0),
    "house": lambda: _photo("house", "beige_wall_001", 5.0, (0.62, 0.58, 0.54), 0.9, 0.7, (0.85, 1.0), 0.3, vary=0.0, dab=1.6),
    "tiles": lambda: _printed("tiles", "roof_tiles.png", 0.38, (0.62, 0.42, 0.34), bump=0.9, coat=0.35),
    "near_wall": lambda: _photo("near_wall", "beige_wall_001", 2.0, (0.66, 0.58, 0.48), 0.9, 0.9, (0.8, 1.0), 0.6, dab=0.35),
    "hedge": lambda: _leaf("hedge", (0.012, 0.026, 0.012), (0.034, 0.060, 0.022), 0.4),
    "curtain": lambda: _glow("curtain", (1.0, 0.50, 0.18), 1.15),
    "roof": lambda: _plain("roof", (0.125, 0.082, 0.066), 0.75),
    "lead": lambda: _plain("lead", (0.085, 0.120, 0.150), 0.42, 0.35),
    "glass": _glass,
    "water": _water,
    "rain": _streak,
    "bulb": lambda: _glow("bulb", (1.0, 0.66, 0.32), 42.0),
    "flame": lambda: _glow("flame", (1.0, 0.46, 0.13), 110.0),
    "digits": lambda: _glow("digits", (0.78, 0.90, 1.0), 2.6),
    "window_lit": lambda: _glow("window_lit", (1.0, 0.52, 0.17), 1.7),
    "window_dim": lambda: _glow("window_dim", (1.0, 0.44, 0.13), 0.55),
    "lamp_far": lambda: _glow("lamp_far", (1.0, 0.60, 0.24), 5.0),
    "tray": lambda: _engraved("tray", "engraving.png", (0.80, 0.54, 0.23)),
    "engraved": lambda: _engraved("engraved", "engraved_band.png", (0.78, 0.52, 0.22), 0.30, (2, 1, 1)),
    "engraved_silver": lambda: _engraved("engraved_silver", "engraved_band.png", (0.74, 0.70, 0.63), 0.26, (2, 1, 1)),
    "old_brass": lambda: _metal("old_brass", (0.58, 0.37, 0.14), 0.40, 0.18, 50),
    "cloth": lambda: _printed("cloth", "cloth.png", 0.92, (0.85, 0.85, 0.85), bump=0.35),
    "circuit": lambda: _printed("circuit", "circuit.png", 0.34, bump=0.5, coat=0.35),
    "breadboard": lambda: _printed("breadboard", "breadboard.png", 0.55, (0.86, 0.84, 0.80), bump=0.4),
    "pottery": lambda: _printed("pottery", "pottery.png", 0.22, (0.92, 0.90, 0.86), (2, 1, 1), coat=0.7),
    "clay": lambda: _plain("clay", (0.70, 0.66, 0.58), 0.25, 0.0, Coat_Weight=0.6, Coat_Roughness=0.08),
    "mushaf_right": lambda: _printed("mushaf_right", "text/mushaf_right.png", 0.75, (0.86, 0.79, 0.66)),
    "mushaf_left": lambda: _printed("mushaf_left", "text/mushaf_left.png", 0.75, (0.86, 0.79, 0.66)),
    "chimney": lambda: _glass("chimney", 1.16, (0.985, 0.975, 0.95)),
    "tea_glass": lambda: _glass("tea_glass", 1.25, (0.97, 0.97, 0.96)),
    "lens": lambda: _glass("lens", 1.22, (0.97, 0.98, 0.98)),
    "tea_amber": lambda: _plain("tea_amber", (0.17, 0.042, 0.006), 0.03, 0.0, Coat_Weight=1.0),
    "mint": lambda: _leaf("mint", (0.035, 0.10, 0.02), (0.10, 0.22, 0.045)),
    "date": lambda: _metal("date", (0.105, 0.032, 0.012), 0.34, 0.14, 120),
    "sand": lambda: _plain("sand", (0.72, 0.50, 0.26), 0.95),
    "parchment": lambda: _paper("parchment", (0.68, 0.53, 0.33)),
    "sheet": lambda: _paper("sheet", (0.74, 0.69, 0.59)),
    "pad_pink": lambda: _paper("pad_pink", (0.72, 0.26, 0.24)),
    "pad_yellow": lambda: _paper("pad_yellow", (0.80, 0.60, 0.16)),
    "pad_blue": lambda: _paper("pad_blue", (0.22, 0.42, 0.56)),
    "rubber_white": lambda: _plain("rubber_white", (0.72, 0.69, 0.64), 0.75),
    "ribbon_red": lambda: _plain("ribbon_red", (0.34, 0.030, 0.026), 0.55),
    "wax": lambda: _plain("wax", (0.82, 0.70, 0.50), 0.45, 0.0, Subsurface_Weight=0.5, Subsurface_Scale=0.02, Emission_Color=(1.0, 0.42, 0.10), Emission_Strength=0.18),
    "petal": lambda: _plain("petal", (0.86, 0.82, 0.74), 0.6, 0.0, Subsurface_Weight=0.2, Subsurface_Scale=0.004),
    "petal_core": lambda: _plain("petal_core", (0.72, 0.42, 0.06), 0.7),
    "plastic_yellow": lambda: _plain("plastic_yellow", (0.66, 0.33, 0.025), 0.48),
    "plastic_dark": lambda: _plain("plastic_dark", (0.030, 0.031, 0.034), 0.46),
    "plastic_grey": lambda: _plain("plastic_grey", (0.24, 0.24, 0.24), 0.5),
    "wire_red": lambda: _plain("wire_red", (0.50, 0.026, 0.020), 0.42),
    "wire_blue": lambda: _plain("wire_blue", (0.030, 0.10, 0.42), 0.42),
    "wire_green": lambda: _plain("wire_green", (0.035, 0.26, 0.07), 0.42),
    "wire_yellow": lambda: _plain("wire_yellow", (0.62, 0.40, 0.03), 0.42),
    "lcd": lambda: _plain("lcd", (0.26, 0.31, 0.24), 0.25, 0.0, Emission_Color=(0.55, 0.75, 0.45), Emission_Strength=0.10),
    "led_green": lambda: _glow("led_green", (0.12, 1.0, 0.30), 9.0),
    "led_red": lambda: _glow("led_red", (1.0, 0.10, 0.05), 5.0),
    "pane_amber": lambda: _pane("pane_amber", (1.0, 0.42, 0.09), 1.9),
    "pane_ruby": lambda: _pane("pane_ruby", (0.95, 0.060, 0.020), 1.25),
    "pane_teal": lambda: _pane("pane_teal", (0.030, 0.46, 0.38), 0.62),
    "incense": lambda: _veil("incense", "incense.png", (0.74, 0.76, 0.84), 0.14, 0.55),
    "steam": lambda: _veil("steam", "steam.png", (1.0, 0.76, 0.54), 0.20, 0.20),
    # ---- the modern room
    "wall": lambda: _photo("wall", "red_brick_03", 1.02, (0.95, 0.72, 0.60), 0.95, 0.95, (0.62, 0.92), 1.6, dab=0.16),
    "desk": lambda: _photo("desk", "black_walnut_veneer_01", 0.95, (0.31, 0.195, 0.125), 0.84, 0.95, (0.22, 0.44), 0.25, 0.22, dab=0.085),
    "walnut": lambda: _photo("walnut", "black_walnut_veneer_01", 0.70, (0.36, 0.225, 0.140), 0.86, 1.0, (0.28, 0.50), 0.25, 0.15, dab=0.07),
    "black_metal": lambda: _plain("black_metal", (0.016, 0.015, 0.015), 0.42, 0.6),
    "brushed_brass": lambda: _metal("brushed_brass", (0.66, 0.43, 0.18), 0.28, 0.08, 120),
    "led": lambda: _glow("led", (1.0, 0.58, 0.25), 7.0),
    "led_bar": lambda: _glow("led_bar", (1.0, 0.68, 0.36), 6.0),
    "aluminium": lambda: _metal("aluminium", (0.30, 0.30, 0.31), 0.36, 0.05, 160),
    "keys": lambda: _plain("keys", (0.020, 0.020, 0.022), 0.55),
    "laptop_screen": lambda: _lit_picture("laptop_screen", "laptop_screen.png", 1.05),
    "tablet_screen": lambda: _lit_picture("tablet_screen", "tablet_screen.png", 0.85),
    "robot_orange": lambda: _plain("robot_orange", (0.62, 0.155, 0.018), 0.34, 0.0, Coat_Weight=0.4),
    "robot_grey": lambda: _plain("robot_grey", (0.10, 0.10, 0.105), 0.45),
    "matte_cream": lambda: _plain("matte_cream", (0.62, 0.54, 0.43), 0.82),
    "matte_dark": lambda: _plain("matte_dark", (0.055, 0.050, 0.046), 0.80),
    "mat_board": lambda: _paper("mat_board", (0.84, 0.77, 0.64)),
    "candle_glass": lambda: _pane("candle_glass", (1.0, 0.40, 0.10), 0.55),
    "dried": lambda: _leaf("dried", (0.36, 0.20, 0.085), (0.56, 0.36, 0.17), 0.8),
    # ---- the brick town
    "room": lambda: _lit_picture("room", "rooms.png", 1.55),
    "cafe": lambda: _lit_picture("cafe", "cafe.png", 3.6),
    "bookshop": lambda: _lit_picture("bookshop", "bookshop.png", 3.4),
    "brick_a": lambda: _photo("brick_a", "red_brick", 2.3, (0.86, 0.66, 0.60), 0.86, 1.05, (0.55, 0.9), 1.2, dab=0.9),
    "brick_b": lambda: _photo("brick_b", "red_brick_03", 1.7, (0.96, 0.74, 0.66), 1.0, 1.1, (0.5, 0.9), 1.2, dab=0.9),
    "brick_c": lambda: _photo("brick_c", "castle_brick_02_red", 2.6, (0.82, 0.68, 0.60), 0.85, 1.0, (0.55, 0.9), 1.2, dab=0.9),
    "brick_mosque": lambda: _photo("brick_mosque", "red_brick", 2.3, (0.98, 0.74, 0.62), 1.0, 1.1, (0.55, 0.9), 1.2, dab=1.1),
    "brick_trim": lambda: _plain("brick_trim", (0.30, 0.115, 0.070), 0.8),
    "stone": lambda: _photo("stone", "beige_wall_001", 2.0, (0.66, 0.60, 0.52), 0.85, 0.8, (0.6, 0.95), 0.6, dab=0.7),
    "trim": lambda: _plain("trim", (0.50, 0.44, 0.35), 0.55),
    "shingle": lambda: _printed("shingle", "grey_roof_01_color.jpg", 0.30, (0.46, 0.44, 0.46), bump=0.9, coat=0.35),
    "copper": lambda: _plain("copper", (0.10, 0.17, 0.145), 0.45, 0.3),
    "gutter": lambda: _plain("gutter", (0.055, 0.052, 0.050), 0.35, 0.5),
    "iron": lambda: _plain("iron", (0.014, 0.014, 0.015), 0.40, 0.5),
    "planks": lambda: _photo("planks", "dark_wood", 1.1, (0.9, 0.78, 0.66), 0.55, 0.7, (0.25, 0.5), 0.4, dab=0.4),
    "door": lambda: _plain("door", (0.045, 0.105, 0.090), 0.32, 0.0, Coat_Weight=0.4),
    "mat": lambda: _plain("mat", (0.07, 0.05, 0.035), 0.95),
    "clay_far": lambda: _plain("clay_far", (0.26, 0.105, 0.060), 0.8),
    "brass_far": lambda: _plain("brass_far", (0.60, 0.40, 0.16), 0.3, 1.0),
    "gold_far": lambda: _plain("gold_far", (0.90, 0.62, 0.22), 0.25, 1.0, Emission_Color=(1.0, 0.6, 0.2), Emission_Strength=0.16),
    "bulb_warm": lambda: _glow("bulb_warm", (1.0, 0.60, 0.26), 9.0),
    "lamp_glass": lambda: _glow("lamp_glass", (1.0, 0.66, 0.34), 15.0),
    "hedge_leaf": lambda: _leaf("hedge_leaf", (0.014, 0.034, 0.012), (0.050, 0.085, 0.026), 0.35),
    "ivy": lambda: _autumn("ivy", ((0.10, 0.012, 0.012), (0.24, 0.026, 0.014), (0.05, 0.075, 0.020))),
    "maple_red": lambda: _autumn("maple_red", RED + ((0.54, 0.14, 0.02),)),
    "maple_orange": lambda: _autumn("maple_orange", ORANGE),
    "maple_gold": lambda: _autumn("maple_gold", GOLD),
    "fallen": lambda: _autumn("fallen", (RED[1], ORANGE[0], ORANGE[1], GOLD[0], GOLD[1], (0.16, 0.075, 0.025)), 0.25),
    "forest_leaf": lambda: _autumn("forest_leaf", ((0.12, 0.014, 0.010), RED[1], ORANGE[0], ORANGE[1], GOLD[0], (0.24, 0.17, 0.035), (0.07, 0.075, 0.022)), 0.6, by_tree=True),
    "forest_pine": lambda: _leaf("forest_pine", (0.010, 0.024, 0.014), (0.024, 0.045, 0.024), 0.6),
    "forest_floor": lambda: _printed("forest_floor", "forest_leaves_02_color.jpg", 0.85, (0.46, 0.36, 0.28)),
    "road": lambda: _wet("road", "asphalt_02", 5.0, (0.62, 0.60, 0.62), 0.55, 0.50, (0.12, 0.40)),
    "paving": lambda: _wet("paving", "patterned_cobblestone", 2.6, (0.86, 0.78, 0.72), 0.80, 0.36, (0.18, 0.5)),
    "paving_round": lambda: _wet("paving_round", "patterned_cobblestone", 2.6, (0.86, 0.78, 0.72), 0.80, 0.40, (0.18, 0.5)),
    "puddle": lambda: _plain("puddle", (0.010, 0.012, 0.016), 0.02),
    "line": lambda: _plain("line", (0.42, 0.40, 0.35), 0.3),
    "shutter": lambda: _plain("shutter", (0.032, 0.070, 0.056), 0.45),
    "shutter_blue": lambda: _plain("shutter_blue", (0.035, 0.055, 0.095), 0.45),
    "awning_red": lambda: _plain("awning_red", (0.32, 0.040, 0.028), 0.6), "awning_green": lambda: _plain("awning_green", (0.035, 0.13, 0.085), 0.6),
    "paint_red": lambda: _plain("paint_red", (0.26, 0.022, 0.016), 0.18, 0.2, Coat_Weight=1.0), "paint_blue": lambda: _plain("paint_blue", (0.030, 0.060, 0.12), 0.18, 0.2, Coat_Weight=1.0),
    "paint_grey": lambda: _plain("paint_grey", (0.16, 0.16, 0.165), 0.18, 0.4, Coat_Weight=1.0),
    "car_glass": lambda: _plain("car_glass", (0.010, 0.011, 0.013), 0.04), "tyre": lambda: _plain("tyre", (0.012, 0.012, 0.012), 0.8), "tail_dark": lambda: _plain("tail_dark", (0.14, 0.008, 0.006), 0.2),
    "headlight": lambda: _glow("headlight", (1.0, 0.90, 0.74), 30.0), "taillight": lambda: _glow("taillight", (1.0, 0.045, 0.020), 9.0),
    "coat_a": lambda: _plain("coat_a", (0.20, 0.105, 0.045), 0.8), "coat_b": lambda: _plain("coat_b", (0.035, 0.040, 0.055), 0.8), "trousers": lambda: _plain("trousers", (0.018, 0.017, 0.020), 0.8), "skin": lambda: _plain("skin", (0.36, 0.20, 0.13), 0.6),
    "umbrella_red": lambda: _plain("umbrella_red", (0.42, 0.030, 0.022), 0.3), "umbrella_yellow": lambda: _plain("umbrella_yellow", (0.58, 0.34, 0.035), 0.3), "umbrella_dark": lambda: _plain("umbrella_dark", (0.030, 0.034, 0.046), 0.3),
    "cat": lambda: _plain("cat", (0.012, 0.011, 0.011), 0.7),
    "green_tiles": lambda: _printed("green_tiles", "green_tiles.png", 0.22, (0.90, 0.95, 0.88), bump=0.8, coat=0.7),
    "sebka": lambda: _printed("sebka", "sebka.png", 0.5, (0.92, 0.88, 0.84), bump=0.9), "zellige": lambda: _printed("zellige", "zellige.png", 0.25, (0.90, 0.88, 0.84), coat=0.6),
    "zellige_plain": lambda: _plain("zellige_plain", (0.030, 0.17, 0.115), 0.25, 0.0, Coat_Weight=0.6),
    "mosque_glow": lambda: _glow("mosque_glow", (1.0, 0.56, 0.22), 1.7),
    "halo_warm": lambda: _halo("halo_warm", (1.0, 0.56, 0.25), 0.34), "halo_red": lambda: _halo("halo_red", (1.0, 0.08, 0.03), 0.22),
    "chimney_smoke": lambda: _veil("chimney_smoke", "steam.png", (0.42, 0.45, 0.58), 0.10, 0.45),
}


def get(name):
    if name not in _made and name.startswith("spine_"):
        _made[name] = _foil(name, f"text/{name}.png")
    if name not in _made and name.startswith(("card_", "verse_", "calendar")):
        _made[name] = _printed(name, f"text/{name}.png", 0.85, (0.92, 0.88, 0.80))
    if name not in _made:
        _made[name] = RECIPES[name]()
    return _made[name]


def device(color):
    """A color of the PLC case, from its own design file. Resin and paint are matte, metal shines a little."""
    name = "device_" + color
    if name not in _made:
        r, g, b = ((int(color[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))
        metal = color in ("d2d1c7", "aeb6c1", "c3c9cf", "c9a34a", "d9b340", "ccccc7", "b3b3af")
        _made[name] = _plain(name, (r, g, b), 0.34 if metal else 0.52, 0.7 if metal else 0.0)
    return _made[name]


def floodlit(name, *args, **more):
    if name not in _made:
        _made[name] = _floodlit(name, *args, **more)
    return _made[name]


def mist(name, color, strength, density):
    if name not in _made:
        _made[name] = _veil(name, "mist.png", color, strength, density)
    return _made[name]
