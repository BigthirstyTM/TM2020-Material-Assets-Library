"""Test actual library-linked materials, object slots and Blendermania config.

Run with Blender --background --factory-startup --python-exit-code 1
--python this_script -- --library assets.blend --output test-directory.
"""
import argparse
import json
from pathlib import Path
import sys

import bpy

p=argparse.ArgumentParser()
p.add_argument('--library', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
args.output=args.output.resolve();args.output.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(bpy.utils.user_resource('SCRIPTS'))/'modules'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import addon_utils
addon_utils.enable('blendermania-addon',default_set=False)
from materials_toolbox import settings as tool
tool.register()
with bpy.data.libraries.load(str(args.library),link=True) as (src,dst):
    dst.materials=['TM_RoadBump_asset','TM_CustomIce_asset']
road,ice=dst.materials
assert road.library and ice.library

def values(material):
    return {n.name:tuple(n.outputs[0].default_value) if n.type=='RGB' else n.outputs[0].default_value
            for n in material.node_tree.nodes if n.type in ('RGB','VALUE')}

original={m.name:values(m) for m in (road,ice)}
mesh=bpy.data.meshes.new('SharedMesh')
mesh.from_pydata([(0,0,0),(1,0,0),(0,1,0)],[],[(0,1,2)])
mesh.materials.append(ice)
mesh.materials.append(road)
host=bpy.data.objects.new('EditedObject',mesh)
control=bpy.data.objects.new('OtherObject',mesh)
for obj in (host,control):bpy.context.scene.collection.objects.link(obj)
host.active_material_index=1
control.active_material_index=1
bpy.context.view_layer.objects.active=host
host.select_set(True)
scene=bpy.context.scene
scene.mtb_palette_choice='Green'
scene.mtb_palette_variant='colorblind'
assert bpy.ops.tm_materials_toolbox.palette_preview()=={'FINISHED'}
local_road=host.active_material
assert local_road!=road and not local_road.library
assert host.material_slots[1].link=='OBJECT'
assert control.active_material==road and control.material_slots[1].link=='DATA'
assert mesh.materials[1]==road and mesh.materials[0]==ice
assert local_road['tm_asset_id']==road['tm_asset_id']
assert local_road.link==road.link and local_road.gameType==road.gameType
assert values(road)==original[road.name]
count=len(bpy.data.materials)
assert bpy.ops.tm_materials_toolbox.palette_preview()=={'FINISHED'}
assert host.active_material==local_road and len(bpy.data.materials)==count
scene.mtb_palette_choice='Default'
assert bpy.ops.tm_materials_toolbox.palette_preview()=={'FINISHED'}
assert values(local_road)==original[road.name]
host.tm_map_object_kind='Item'
host.tm_map_object_path='PaletteTest.Item.Gbx'
bpy.ops.tm_materials_toolbox.choose_palette(variant='green')
assert bpy.ops.tm_materials_toolbox.palette_slot(choice='Blue')=={'FINISHED'}
assert host.tm_map_object_difficultycolor=='Blue'
assert scene.mtb_palette_choice=='Blue'
assert host.active_material==local_road
tool.preview_active_palette(host,'Default')

# The actual UI's object-bound picker can localize a linked native material.
host.active_material_index=0
control.active_material_index=0
assert tool.supports_target_color(ice)
host.mtb_active_target_color=(0,1,0)
local_ice=host.active_material
assert local_ice!=ice and not local_ice.library
assert local_ice.node_tree.library is None
assert control.active_material==ice and mesh.materials[0]==ice
assert tuple(host.mtb_active_target_color)==(0,1,0)
assert local_ice['tm_asset_id']==ice['tm_asset_id']
assert local_ice.link==ice.link and local_ice.useColor
builder=tool.addon_module('utils.ItemConfigBuilder')
cfg=next(c for c in builder._get_material_configs([host],{}) if c.Link=='CustomIce')
assert cfg.Color.lower().lstrip('#')=='00ff00'
count=len(bpy.data.materials)
host.mtb_active_target_color=(0,0,1)
assert host.active_material==local_ice and len(bpy.data.materials)==count
assert values(ice)==original[ice.name]

# Explicit local button applies immediately, without changing another object.
control.active_material_index=1
host.select_set(False);control.select_set(True)
bpy.context.view_layer.objects.active=control
assert bpy.ops.tm_materials_toolbox.local_material()=={'FINISHED'}
assert not control.active_material.library
assert control.active_material not in (road,local_road)
assert control.active_material['tm_asset_id']==road['tm_asset_id']

# Persist local assignment plus native export properties alongside source links.
bpy.ops.wm.save_as_mainfile(filepath=str(args.output/'local-slots.blend'))
bpy.ops.wm.open_mainfile(filepath=str(args.output/'local-slots.blend'),load_ui=False)
host=bpy.data.objects['EditedObject']
assert not host.active_material.library and host.active_material.useColor
assert tuple(host.mtb_active_target_color)==(0,0,1)
assert host.material_slots[0].link=='OBJECT'
assert host.data==bpy.data.objects['OtherObject'].data
assert host.data.materials[0].library
tool.unregister()
receipt=dict(passed=True,actual_linked_RoadBump=True,actual_linked_CustomIce=True,
             auto_local_palette=True,auto_local_live_picker=True,source_unchanged=True,
             shared_mesh_other_objects_unchanged=True,active_slot_only=True,
             no_duplicate_copies=True,native_identity_preserved=True,
             export_config_color=True,explicit_local_operator=True,save_reopen=True)
receipt['swatch_sets_active_map_item_slot']=True
(args.output/'verification.json').write_text(json.dumps(receipt,indent=2))
print('LOCAL_MATERIAL_SLOT_TEST_PASSED',json.dumps(receipt))
