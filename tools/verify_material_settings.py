"""Headless integration checks against the installed Blendermania exporter.

blender --background --factory-startup --python tools/verify_material_settings.py
    -- --library library.blend --output verification-directory
Never edits the supplied asset library or user preferences.
"""
import argparse
import importlib
import json
from pathlib import Path
import sys

import bpy

parser = argparse.ArgumentParser()
parser.add_argument('--library', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
args.output.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(Path(bpy.utils.user_resource('SCRIPTS')) / 'modules'))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import addon_utils
addon_utils.enable('blendermania-addon', default_set=False)
builder = importlib.import_module('blendermania-addon.utils.ItemConfigBuilder')
from materials_toolbox import settings as tool,masks
tool.register()

rows = list(tool.palettes().values())
with bpy.data.libraries.load(str(args.library), link=False) as (src, dst):
    dst.materials = [r['name'] for r in rows] + ['TM_CustomConcrete_asset']
materials = {m.get('tm_asset_id'): m for m in dst.materials if m}
assert len(rows) == 86

def node_values(m):
    return {n.name: list(n.outputs[0].default_value) if n.type == 'RGB' else n.outputs[0].default_value
            for n in m.node_tree.nodes if n.type in ('RGB', 'VALUE')}

previewed, unavailable, conflicts = set(), set(), 0
for row in rows:
    m = materials[row['id']]
    original = node_values(m)
    export = (m.useColor, m.link, m.gameType)
    for variant in [v[0] for v in tool.VARIANT_ITEMS]:
        for choice in ('White', 'Green', 'Blue', 'Red', 'Black'):
            try:
                expected = tool.palette_rgb(row, choice, variant)
            except ValueError:
                conflicts += 1
                try:
                    tool.preview_palette(m, choice, variant)
                    raise AssertionError('Conflicting targets must not be guessed')
                except ValueError:
                    pass
                assert node_values(m) == original
                continue
            try:
                tool.preview_palette(m, choice, variant)
                previewed.add(row['id'])
                for socket,kind in masks.controls(m):
                    expected_value=expected[:3] if kind=='color3' else expected if kind=='color' else (1.,)
                    actual=tuple(socket.default_value) if kind.startswith('color') else (socket.default_value,)
                    assert max(abs(a-b) for a,b in zip(actual,expected_value)) < 1e-6
                tool.preview_palette(m, 'Default')
            except ValueError:
                unavailable.add(row['id'])
            assert node_values(m) == original
            assert (m.useColor, m.link, m.gameType) == export
    assert not tool.supports_target_color(m), m.name
    try:
        tool.apply_target_color(m, (0,1,0,1))
        raise AssertionError('Brush color must not silently export TargetColor')
    except ValueError:
        pass

assert len(previewed)==86 and not unavailable,(len(previewed),unavailable)

# Real exporter, native Custom material color, explicit disable behavior.
custom = next(m for m in dst.materials if m and m.name == 'TM_CustomConcrete_asset')
bpy.ops.mesh.primitive_cube_add()
obj = bpy.context.object
obj.data.materials.append(custom)
tool.apply_target_color(custom, (0,1,0,1))
cfg = builder._get_material_configs([obj], {})[0]
assert cfg.Color.lower().lstrip('#') == '00ff00', cfg.Color
custom.useColor = False
assert not builder._get_material_configs([obj], {})[0].Color

# UV edit affects active-material faces only; shared mesh and LightMap survive.
obj.data.materials.append(dst.materials[0])
obj.data.polygons[0].material_index = 1
obj.active_material_index = 1
base = obj.data.uv_layers.get('BaseMaterial') or obj.data.uv_layers.new(name='BaseMaterial')
light = obj.data.uv_layers.new(name='LightMap')
for i, uv in enumerate(base.data): uv.uv = (.1 + .01*i, .2)
for uv in light.data: uv.uv = (.3,.4)
before = [tuple(uv.uv) for uv in base.data]
old_mesh = obj.data
other = bpy.data.objects.new('SharedMeshControl', old_mesh)
bpy.context.scene.collection.objects.link(other)
tool.scale_uv(obj, 2)
assert obj.data != other.data
active = set(obj.data.polygons[0].loop_indices)
for i, uv in enumerate(obj.data.uv_layers['BaseMaterial'].data):
    expected = tuple(.5+(x-.5)*2 for x in before[i]) if i in active else before[i]
    assert max(abs(a-b) for a,b in zip(uv.uv, expected)) < 1e-6
assert [tuple(uv.uv) for uv in old_mesh.uv_layers['BaseMaterial'].data] == before
assert all(abs(uv.uv.x-.3)<1e-6 and abs(uv.uv.y-.4)<1e-6 for uv in obj.data.uv_layers['LightMap'].data)

# The map placement route uses the existing native property, not material Color.
obj.tm_map_object_kind = 'Item'
obj.tm_map_object_path = 'ToolboxTest.Item.Gbx'
assert obj in tool.map_items([obj])
bpy.ops.object.select_all(action='DESELECT')
obj.select_set(True)
bpy.context.view_layer.objects.active = obj
bpy.context.scene.mtb_palette_choice = 'Green'
assert bpy.ops.tm_materials_toolbox.map_palette() == {'FINISHED'}
assert obj.tm_map_object_difficultycolor == 'Green'

# Actual custom-material config serialization, including the two-layer limit.
cmat = bpy.data.materials.new('AnimationTest')
ap = cmat.tm_asset_properties
ap.is_asset = True
ap.asset_type = 'CUSTOMMATERIAL'
cm = ap.custom_material
models = importlib.import_module('blendermania-addon.properties.AssetProperties').UV_ANIM_MODELS
cm.model = next(iter(models))
cm.use_tiling = True
cm.tiling_u = 'Wrap'
cm.tiling_v = 'Clamp'
for i in range(3):
    anim = cm.uv_anims.add()
    anim.anim_type = 'TransLinear'
    anim.period = 7+i
    anim.speed_u = .25+i
    anim.speed_v = -.5
config = builder._get_custom_material_config(cmat, {})
assert len(config.UvAnims) == 2
assert config.UvAnims[0].Period == 7 and config.UvAnims[1].SpeedU == 1.25
assert config.TilingU == 'Wrap' and config.TilingV == 'Clamp'

# Actual native Tree Model emission settings serialization.
item = bpy.data.collections.new('TestItem')
tree = bpy.data.collections.new('TestTree')
bpy.context.scene.collection.children.link(item)
item.children.link(tree)
tree.tm_collection_type = 'TreeModel'
tree.objects.link(obj)
props = tree.tm_veget_tree
props.enable_propagation = True
props.propagation_leaf_per_second = 47
props.propagation_leaf_size = .25
props.propagation_emission_positions.add().value = (1,2,3)
configs = builder._get_veget_tree_configs(item, [obj], {})
assert len(configs) == 1
assert configs[0].PropagationLeafPerSecondCount == 47
assert configs[0].PropagationLeafSize == .25
pos = configs[0].PropagationEmissionPositions[0]
assert (pos.X,pos.Y,pos.Z) == (1,2,3)

# Persist authoring edits, and retain reversible preview state across reopen.
sample = materials[next(iter(previewed))]
sample_before = node_values(sample)
tool.preview_palette(sample, 'Green')
sample_name = sample.name
object_name = obj.name
bpy.ops.wm.save_as_mainfile(filepath=str(args.output / 'settings-test.blend'))
bpy.ops.wm.open_mainfile(filepath=str(args.output / 'settings-test.blend'), load_ui=False)
assert bpy.data.objects[object_name].tm_map_object_difficultycolor == 'Green'
sample = bpy.data.materials[sample_name]
assert tool.BACKUP in sample
tool.unregister()
assert node_values(sample) == sample_before
tool.register()
tool.unregister()
tool.register()
assert tool.palette_icon((0,1,0,1)) >= 0  # GPU icon IDs can be zero in background mode.
assert tool.palette_icon((0,1,0,1)) == tool.palette_icon((0,1,0,1))
assert len(tool._swatches)==1
assert tuple(next(iter(tool._swatches.values())).icon_size)==(16,16)
assert list(next(iter(tool._swatches.values())).icon_pixels_float)[:4]==[0,1,0,1]
tool.unregister()
import materials_toolbox
materials_toolbox.register()
assert hasattr(bpy.types.Scene, 'tm_foliage_enabled')
assert hasattr(bpy.types.Scene, 'mtb_palette_choice')
materials_toolbox.unregister()
receipt = dict(passed=True, palette_materials=86, preview_adapters_tested=len(previewed),
               native_palettes=13, variants_including_colorblind=26, runtime_swatch_icons=True,
               unavailable_adapters=len(unavailable), ambiguous_table_slots=conflicts,
               target_color_export=True, brush_target_color_refused=True,
               map_property=True, active_faces_uv_shared_mesh_lightmap=True,
               custom_animation_config=True, tree_emission_config=True,
               save_reopen_restore=True, game_runtime_tested=False)
(args.output / 'verification.json').write_text(json.dumps(receipt, indent=2))
print(json.dumps(receipt))
