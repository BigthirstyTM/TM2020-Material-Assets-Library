"""Append static exhaust assets, build real exporter configs and convert all three."""
import bpy,sys,json,importlib,dataclasses,argparse
from pathlib import Path
p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--source',type=Path);g.add_argument('--selection',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
scripts=Path(bpy.utils.user_resource('SCRIPTS'));sys.path[:0]=[str(scripts/'modules'),str(scripts/'addons')];import addon_utils;addon_utils.enable('blendermania-addon',default_set=False)
D=importlib.import_module('blendermania-addon.utils.Dotnet');M=importlib.import_module('blendermania-addon.utils.ItemsExportV2Models');B=importlib.import_module('blendermania-addon.utils.ItemConfigBuilder')
for ob in list(bpy.data.objects):bpy.data.objects.remove(ob,do_unlink=True)
specs=json.loads((Path(__file__).resolve().parents[1]/'data/static-effect-adaptations.json').read_text())['materials'];names=[r['name'] for r in specs]
materials=[]
if a.selection:
 rows=json.loads(a.selection.read_text())
 assert {r['name'] for r in rows}==set(names)
 for row in rows:
  with bpy.data.libraries.load(str(row['path']),link=False) as (src,dst):dst.materials=[row['name']]
  materials.extend(dst.materials)
else:
 with bpy.data.libraries.load(str(a.source),link=False) as (src,dst):dst.materials=names
 materials=dst.materials
checks=[]
for m in materials:
 sp=next(r for r in specs if r['name']==m.name);suffix=sp['suffix'];bpy.ops.mesh.primitive_plane_add(size=4,rotation=(1.57079632679,0,0),location=(0,0,2));ob=bpy.context.object;ob.name=suffix;ob.data.materials.append(m);ob.data.uv_layers[0].name='BaseMaterial';assets={};cfgs=B._get_material_configs([ob],assets);assert len(cfgs)==1;mc=dataclasses.asdict(cfgs[0]);assert mc['Type']=='Custom' and mc['Model']=='TIAdd' and not mc['Link'];assert abs(mc['SelfIllumScale']-sp['scale'])<1e-5;assert len(mc['UvAnims'] or [])==int(bool(sp['frames']));assert not sp['frames'] or (mc['UvAnims'][0]['Period']==sp['period'] and mc['UvAnims'][0]['FrameCount']==sp['frames'] and mc['UvAnims'][0]['FramesX']==sp['frames_x'] and mc['UvAnims'][0]['FramesY']==sp['frames_y'])
 fbx=out/(suffix+'.fbx');bpy.ops.export_scene.fbx(filepath=str(fbx),use_selection=True,object_types={'MESH'},add_leaf_bones=False)
 config=dict(Version=1,Type='StaticObject',Collection='Stadium',AuthorName='ToolboxTest',Name=suffix+' static TIAdd',Assets=[dataclasses.asdict(v) for v in assets.values()],Materials=[mc],Meshes=[dict(Name=ob.name,MeshFlags='None')]);fbx.with_suffix('.json').write_text(json.dumps(config,indent=2));result=D.run_convert_fbx_to_gbx(str(fbx),'C:/Users/micph/Documents/Trackmania/Items/_BlenderAssets/MaterialLib.txt',str(out/(suffix+'.Item.Gbx')),'',M.ItemModel.Prefab,D.OptimizationOptions(0));assert result.success,result.message
 # Preview follows the installed Blender UV animation builder and preserves image pointers after append.
 assert m.node_tree.nodes.get('GBX_CM_Emission') and m.node_tree.nodes.get('GBX_CM_Glow');assert m.node_tree.nodes['GBX_CM_Emission'].inputs['Strength'].default_value==mc['SelfIllumScale'];assert m.tm_asset_properties.custom_material.selfillum_image.tm_asset_properties.image.packed_file
 checks.append(dict(name=m.name,material_config=mc,assets=config['Assets'],converter_succeeded=True));bpy.data.objects.remove(ob,do_unlink=True)
(out/'verification.json').write_text(json.dumps(dict(materials=checks,appended_custom_properties_and_preview_preserved=True,game_runtime_test='No new per-variant game test. ParticleExhaustCenter is a static sparkle mesh adaptation, not a particle emitter.'),indent=2));print('STATIC_EXHAUST_REAL_EXPORT_VERIFIED',len(checks))
