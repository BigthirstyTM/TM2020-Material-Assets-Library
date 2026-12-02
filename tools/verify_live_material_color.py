"""Verify direct asset color editing against Blendermania and a real item export.

Run in headless Blender with -- --library assets.blend --output test-directory.
The library is only read; all exports and renders go in the output directory.
"""
import argparse
from dataclasses import asdict
import importlib
import json
from pathlib import Path
import sys

import bpy

parser = argparse.ArgumentParser()
parser.add_argument('--library', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
args.output = args.output.resolve()
args.output.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(Path(bpy.utils.user_resource('SCRIPTS'))/'modules'))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import addon_utils
addon_utils.enable('blendermania-addon', default_set=False)
from materials_toolbox import settings as tool
tool.register()
builder = tool.addon_module('utils.ItemConfigBuilder')
constants = tool.addon_module('utils.Constants')
aliases = []
for full in constants.LINKED_MATERIALS_WITH_TARGET_COLOR_LINKFULL:
    parts = full.split('\\')
    aliases.append('_'.join(parts[3:]) if parts[2]=='modifier' else parts[-1])
names = {f'tm_{a}_asset' for a in aliases}
with bpy.data.libraries.load(str(args.library), link=False) as (src,dst):
    dst.materials = [n for n in src.materials if n.lower() in names]
assert len(dst.materials)==16, [m.name for m in dst.materials]
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16)
obj = bpy.context.object
obj.name = 'ColorProbe'
for polygon in obj.data.polygons: polygon.use_smooth = True

def graph_links(material):
    return [(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name)
            for l in material.node_tree.links]

tested=[]
for m in dst.materials:
    assert tool.supports_target_color(m)
    links = graph_links(m)
    asset_id = m['tm_asset_id']
    obj.data.materials.clear()
    obj.data.materials.append(m)
    # Edit the very property drawn in the UI. No Apply button/operator.
    m.useColor = False
    m.mtb_target_color = (0,1,0)
    assert m.useColor
    assert tuple(m.node_tree.nodes['cus_color'].outputs[0].default_value) == (0,1,0,1)
    assert tuple(m.surfaceColor) == (0,1,0)
    cfg = builder._get_material_configs([obj], {})[0]
    assert cfg.Color.lower().lstrip('#')=='00ff00'
    # Arbitrary color verifies linear -> display RGB conversion, unlike primaries.
    m.mtb_target_color = tuple(tool.linear(x) for x in (0,.6,238/255))
    cfg = builder._get_material_configs([obj], {})[0]
    assert cfg.Color.lower().lstrip('#')=='0099ee', cfg.Color
    # Only the known target inputs may be rewired; retain masks, UV, normals,
    # roughness and all unrelated shader connections.
    def unchanged_links(rows):
        return [l for l in rows if not (
            l[2].startswith('Deco native layer controls') and 'Hue' in l[3]
            or l[2]=='Glass Clarity and Refraction Preview' and 'Transmission' in l[3]
            or l[2]=='Principled BSDF' and l[3]=='Base Color'
            or l[0]=='MTB TargetColor complementary transmittance'
            or l[2]=='MTB TargetColor complementary transmittance')]
    assert unchanged_links(graph_links(m))==unchanged_links(links),m.name
    assert m['tm_asset_id']==asset_id
    stable_links=graph_links(m)
    m.mtb_target_color=(0,1,0)
    assert graph_links(m)==stable_links
    # A Blendermania change is reflected by the same Toolbox color getter.
    m.node_tree.nodes['cus_color'].outputs[0].default_value=(1,0,0,1)
    assert tuple(m.mtb_target_color)==(1,0,0)
    tested.append(m.name)

ice = next(m for m in dst.materials if m.link=='CustomIce')
concrete = next(m for m in dst.materials if m.link=='CustomConcrete')
obj.data.materials.clear()
obj.data.materials.append(ice)
ice.mtb_target_color=(0,1,0)
concrete.mtb_target_color=(1,0,0)
assert tuple(ice.mtb_target_color)==(0,1,0)
assert tuple(concrete.mtb_target_color)==(1,0,0)
obj.data.materials.append(concrete)
for polygon in obj.data.polygons:
    polygon.material_index=polygon.index % 2
ice.mtb_target_color=tuple(tool.linear(x) for x in (0,.6,238/255))
fbx=args.output/'asset-colors.fbx'
bpy.ops.export_scene.fbx(filepath=str(fbx),use_selection=True,object_types={'MESH'},add_leaf_bones=False)
configs=[{k:v for k,v in asdict(c).items() if v is not None}
         for c in builder._get_material_configs([obj],{})]
cfg=dict(Version=1,Type='StaticObject',Collection='Stadium',AuthorName='ToolboxTest',
         Materials=configs,Meshes=[dict(Name=obj.name,MeshFlags='None')])
fbx.with_suffix('.json').write_text(json.dumps(cfg,indent=2))
D=tool.addon_module('utils.Dotnet')
M=tool.addon_module('utils.ItemsExportV2Models')
gbx=args.output/'asset-colors.Item.Gbx'
result=D.run_convert_fbx_to_gbx(str(fbx),str(args.library.with_name('MaterialLib.txt')),str(gbx),'',M.ItemModel.Prefab,D.OptimizationOptions(0))
assert result.success, result.message

# Render two colors to test the connected material surface, not just stored RGB.
obj.data.materials.clear()
obj.data.materials.append(ice)
for polygon in obj.data.polygons: polygon.material_index=0
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=16
scene.render.resolution_x=128
scene.render.resolution_y=128
scene.render.resolution_percentage=100
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.6,.6,.6,1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.8
bpy.ops.object.camera_add(location=(0,-4,1.5))
camera=bpy.context.object
from mathutils import Vector
camera.rotation_euler=(Vector((0,0,0))-camera.location).to_track_quat('-Z','Y').to_euler()
scene.camera=camera
scene.view_settings.view_transform='Standard'
means=[]
for name,color in [('green',(0,1,0)),('blue',(0,0,1))]:
    ice.mtb_target_color=color
    scene.render.filepath=str(args.output/f'ice-{name}.png')
    bpy.ops.render.render(write_still=True)
    image=bpy.data.images.load(scene.render.filepath,check_existing=False)
    pixels=list(image.pixels)
    indices=[(y*128+x)*4 for y in range(40,88) for x in range(40,88)]
    means.append([sum(pixels[i+c] for i in indices)/len(indices) for c in range(3)])
    bpy.data.images.remove(image)
assert means[0][1]>means[0][2]*1.2,means
assert means[1][2]>means[1][1]*1.2,means

# Saving preserves the actual source node / export state, not an independent tint.
ice.mtb_target_color=tuple(tool.linear(x) for x in (0,.6,238/255))
ice.use_fake_user=True
concrete.use_fake_user=True
saved=args.output/'live-colors.blend'
ice_name,concrete_name=ice.name,concrete.name
bpy.ops.wm.save_as_mainfile(filepath=str(saved))
bpy.ops.wm.open_mainfile(filepath=str(saved),load_ui=False)
ice=bpy.data.materials[ice_name]
assert ice.useColor
assert abs(ice.mtb_target_color[1]-tool.linear(.6))<1e-6
tool.unregister()
assert abs(ice.node_tree.nodes['cus_color'].outputs[0].default_value[1]-tool.linear(.6))<1e-6
receipt=dict(passed=True,materials=tested,live_property=True,independent_material_colors=True,
             export_config_exact_hex='0099EE',real_item_export=True,
             render_color_means=means,save_reopen=True,graphs_ids_preserved=True,
             disable_preserves_export_color=True,game_tested=False)
(args.output/'verification.json').write_text(json.dumps(receipt,indent=2))
print('LIVE_MATERIAL_COLOR_PASSED',json.dumps(receipt))
