"""Surface-only ShootMania research adapters; preserve native export bindings.

Runtime scene inputs are explicit reference controls, never fabricated game values.
These adapters are staged for review, not a claim of static-item game visibility.
"""
import bpy

REVISION = '2026.12.14-shootmania-preview-review-1'


def node(tree, kind, name):
    n = tree.nodes.new(kind); n.name = n.label = name
    return n


def wire(tree, value, socket):
    if isinstance(value, bpy.types.NodeSocket): tree.links.new(value, socket)
    else: socket.default_value = value


def math(tree, op, a, b=0, name=None):
    n = node(tree, 'ShaderNodeMath', name or op); n.operation = op
    wire(tree, a, n.inputs[0]); wire(tree, b, n.inputs[1]); return n.outputs[0]


def value(tree, name, default):
    n = node(tree, 'ShaderNodeValue', name); n.outputs[0].default_value = default
    return n.outputs[0]


def combine(tree, x, y, z):
    n = node(tree, 'ShaderNodeCombineXYZ', 'Shader coordinates / channels')
    for source, socket in zip((x, y, z), n.inputs): wire(tree, source, socket)
    return n.outputs[0]


def multiply(tree, a, b, name):
    n = node(tree, 'ShaderNodeVectorMath', name); n.operation = 'MULTIPLY'
    wire(tree, a, n.inputs[0]); wire(tree, b, n.inputs[1]); return n.outputs['Vector']


def additive(material, color, strength):
    t = material.node_tree
    emission = node(t, 'ShaderNodeEmission', 'SM additive emission')
    wire(t, color, emission.inputs['Color']); wire(t, strength, emission.inputs['Strength'])
    transparent = node(t, 'ShaderNodeBsdfTransparent', 'SM background transmission')
    add = node(t, 'ShaderNodeAddShader', 'SM additive surface')
    wire(t, transparent.outputs[0], add.inputs[0]); wire(t, emission.outputs[0], add.inputs[1])
    output = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
    wire(t, add.outputs[0], output.inputs['Surface'])
    material.surface_render_method = 'BLENDED'


def apply(material):
    assert not material.get('tm_shootmania_preview_revision'), 'Use an unchanged source for staging'
    t = material.node_tree
    if material.name.endswith('_Bonus_asset'):
        texture = t.nodes['Native SelfIllum']; texture.image.alpha_mode = 'NONE'
        # White COLOR reference: the native squared RGB multiplier is one.
        additive(material, texture.outputs['Color'], 2)
        limitation = 'White vertex-colour reference; native SelfIllumScale=2. SoftDepth=0.2 needs game scene depth and is not reconstructed.'
    elif material.name.endswith('_BulletRail1Small_asset'):
        uv = node(t, 'ShaderNodeUVMap', 'SM BaseMaterial UV'); uv.uv_map = 'BaseMaterial'
        split_uv = node(t, 'ShaderNodeSeparateXYZ', 'SM UV components'); wire(t, uv.outputs[0], split_uv.inputs[0])
        energy = t.nodes['Source EnergyOp']; hue = t.nodes['Source HueIntens_sRGB']
        energy.image.alpha_mode = 'CHANNEL_PACKED'; energy.image.colorspace_settings.name = 'Non-Color'
        hue.image.alpha_mode = 'NONE'; hue.image.colorspace_settings.name = 'sRGB'
        wire(t, uv.outputs[0], energy.inputs['Vector'])
        split_energy = node(t, 'ShaderNodeSeparateColor', 'SM EnergyOp G'); split_energy.mode = 'RGB'
        wire(t, energy.outputs['Color'], split_energy.inputs[0])
        red = value(t, 'SM reference vertex R (encoded)', 0)
        alpha = value(t, 'SM reference vertex Alpha', 1)
        runtime = value(t, 'SM reference gameplay light scale (unknown ingame)', 1)
        # Weapon_Laser_p: sample r0.zw from t1.xzyw -> EnergyOp.g,alpha.
        # Weapon_Laser_v/p .00: LUT=(R+1/3, EnergyOp.g*A).
        wire(t, combine(t, math(t, 'ADD', red, 1/3), math(t, 'MULTIPLY', split_energy.outputs[1], alpha), 0), hue.inputs['Vector'])
        # fade=saturate(2*abs(V)+.5 - 4*(1-exp(-(1-saturate(A)))))
        a = math(t, 'MINIMUM', math(t, 'MAXIMUM', alpha, 0), 1)
        decay = math(t, 'EXPONENT', math(t, 'SUBTRACT', a, 1))
        fade = math(t, 'SUBTRACT', math(t, 'ADD', math(t, 'MULTIPLY', math(t, 'ABSOLUTE', split_uv.outputs['Y']), 2), .5), math(t, 'MULTIPLY', math(t, 'SUBTRACT', 1, decay), 4))
        fade = math(t, 'MINIMUM', math(t, 'MAXIMUM', fade, 0), 1)
        # SRCALPHA/ONE: EnergyOp alpha multiplies outgoing light.
        strength = math(t, 'MULTIPLY', math(t, 'MULTIPLY', math(t, 'MULTIPLY', 2, runtime), fade), energy.outputs['Alpha'], 'SM ColorIntens 2 x gameplay x fade x opacity')
        additive(material, hue.outputs['Color'], strength)
        limitation = 'Manual native vertex R/Alpha and gameplay-light reference inputs; scale=1 is a preview choice. Native visibility still unconfirmed.'
    elif material.name.endswith('_Rope_asset'):
        # BodyParticule_p .00 samples normal A,G,B (not BC5 R,G).
        normal = t.nodes['Native Normal']; normal.image.alpha_mode = 'CHANNEL_PACKED'
        normal.image.colorspace_settings.name = 'Non-Color'
        split = node(t, 'ShaderNodeSeparateColor', 'SM packed normal channels'); split.mode = 'RGB'
        wire(t, normal.outputs['Color'], split.inputs[0])
        reconstructed = combine(t, normal.outputs['Alpha'], split.outputs[1], split.outputs[2])
        adapter = node(t, 'ShaderNodeNormalMap', 'SM native AGB normal'); adapter.uv_map = 'BaseMaterial'
        wire(t, reconstructed, adapter.inputs['Color'])
        bsdf = t.nodes['Principled BSDF']; wire(t, adapter.outputs['Normal'], bsdf.inputs['Normal'])
        # Native diffuse alpha weights the specular lobe, never surface opacity.
        wire(t, t.nodes['Native Diffuse'].outputs['Alpha'], bsdf.inputs['Specular IOR Level'])
        bsdf.inputs['Alpha'].default_value = 1
        limitation = 'Native AGB tangent normal and diffuse-alpha specular weight. Blender lighting/specular lobe approximate native exponent20, shadow/cloud/fog scene inputs.'
    else:
        raise ValueError(material.name)
    material['tm_shootmania_preview_revision'] = REVISION
    material['tm_shootmania_preview_scope'] = limitation
    material.asset_data.description += '\nReview preview; native game visibility unconfirmed'
    # Tidy new nodes without altering their values or exporter data.
    for i, n in enumerate(t.nodes):
        if n.name.startswith('SM '): n.location = ((i % 5)*240, -(i//5)*220)
    return limitation
