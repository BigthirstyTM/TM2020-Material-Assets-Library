"""Adapt reviewed flame and sparkle bindings with native-image static TIAdd assets.

Run in background Blender with the installed Blendermania custom-material API.
No game process is modified. An installation receipt guards the source bytes.
"""
import bpy,addon_utils,sys,json,shutil,os
from pathlib import Path
repo=Path(__file__).resolve().parents[1];sys.path.insert(0,str(repo/'tools'))
from apply_shader_fidelity import identity,graph,sha
from library_hygiene import clean_properties,clean_packed_paths,normalize_material
REVISION='2026.12.13-static-effects-expansion-1'
TARGETS=json.loads((repo/'data/static-effect-adaptations.json').read_text())['materials']

def main():
 import argparse,importlib
 p=argparse.ArgumentParser()
 for k in ['installation','output']:p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--install',action='store_true');a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
 sys.path[:0]=[str(Path(bpy.utils.user_resource('SCRIPTS'))/'modules'),str(Path(bpy.utils.user_resource('SCRIPTS'))/'addons')];addon_utils.enable('blendermania-addon',default_set=False)
 for h in list(bpy.app.handlers.load_post):
  if h.__module__.startswith('blendermania-addon'):bpy.app.handlers.load_post.remove(h)
 receipt=json.loads(a.installation.read_text());source=Path(receipt['installed']);assert sha(source)==receipt['sha256'];bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
 def assets():return {x.bl_rna.identifier+':'+x.name:x for coll in [bpy.data.materials,bpy.data.worlds,bpy.data.node_groups] for x in coll if x.asset_data}
 before={k:dict(identity=identity(x),graph=graph(x)) for k,x in assets().items()};groups={g.name:graph(g) for g in bpy.data.node_groups};support={n:sha(source.parent/n) for n in ['MaterialLib.txt','blender_assets.cats.txt']};changes=[];expected={}
 # Retain orphaned source groups for other tools and future source inspection.
 for group in bpy.data.node_groups:group.use_fake_user=True
 for spec in TARGETS:
  suffix=spec['suffix'];texture=spec['image'].rsplit('/',1)[-1];strength=spec['scale']
  m=bpy.data.materials[spec['name']];assert not m.get('tm_static_exhaust_revision'),'Already applied'
  native=spec['native'];im=next(n.image for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and (n.image.name.endswith(texture) or Path(n.image.filepath).name==texture))
  if not im.packed_file:
   assert Path(bpy.path.abspath(im.filepath)).is_file();im.pack()
  im.filepath='//Textures/Exhaust/'+texture;clean_packed_paths(im)
  carrier=bpy.data.materials.new('TM internal exhaust image - '+suffix);carrier.use_fake_user=True;cp=carrier.tm_asset_properties;cp.is_asset=True;cp.asset_type='IMAGE';cp.image=im;cp.game_path=spec['image']
  m.link='';m.baseTexture='';m.model='TIAdd';m.gameType='Trackmania2020';m.isLibraryMaterial=False;m.useColor=False;m.usePhysicsId=True;m.physicsId='NotCollidable';m.useGameplayId=True;m.gameplayId='None'
  p=m.tm_asset_properties;p.is_asset=True;p.asset_type='CUSTOMMATERIAL';cm=p.custom_material;cm.model='TIAdd';cm.surface_material='NotCollidable';cm.gameplay_effect='None';cm.selfillum_image=carrier;cm.selfillum_scale=strength;cm.uv_anims.clear()
  if spec['frames']:
   anim=cm.uv_anims.add();anim.layer='SelfIllum';anim.anim_type='TransSubTexture';anim.period=spec['period'];anim.input_val='GameTime';anim.frame_count=spec['frames'];anim.frames_x=spec['frames_x'];anim.frames_y=spec['frames_y']
  importlib.import_module('blendermania-addon.utils.AssetLibraryFunctions')._sync_custommaterial_preview(m)
  m['tm_static_exhaust_revision']=REVISION;m['tm_static_exhaust_source']=native;m['tm_static_exhaust_texture']=cp.game_path;m['tm_static_exhaust_model']='TIAdd';m['tm_static_exhaust_evidence']=spec['mechanism']+'; native source data verified, per-variant ingame validation pending'
  m['tm_preview_type']='Animated static TIAdd';m['tm_native_link']=native
  m.asset_data.description='Static TIAdd adaptation | '+texture+' | '+(str(spec['frames'])+' frames, '+str(spec['period'])+'s GameTime' if spec['frames'] else 'Static sparkle on mesh; no emitter or billboarding')+' | Blendermania custom-material export required'
  if not any(t.name=='Static TIAdd' for t in m.asset_data.tags):m.asset_data.tags.new('Static TIAdd')
  legacy=json.loads(m.get('MAT_PROPS_AS_JSON','{}'));legacy['link']='';m['MAT_PROPS_AS_JSON']=json.dumps(legacy);m['link']=''
  normalize_material(m);clean_properties(carrier)
  for n in m.node_tree.nodes:
   if n.type=='TEX_IMAGE' and n.image:clean_properties(n.image);n.image.filepath='//Textures/Exhaust/'+texture;clean_packed_paths(n.image)
  expected[m.name]=dict(identity=identity(m),graph=graph(m));changes.append(dict(name=m.name,id=m['tm_asset_id'],native=native,image=cp.game_path,strength=strength,period=spec['period'],frames=spec['frames'],grid=[spec['frames_x'],spec['frames_y']],model='TIAdd'))
 staged=out/source.name;bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(staged),compress=True,relative_remap=False)
 def verify(path):
  bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);current=assets();assert current.keys()==before.keys()
  for k,x in current.items():
   e=expected.get(x.name,before[k]);assert identity(x)==e['identity'] and graph(x)==e['graph'],x.name
   if x.name in expected:
    cm=x.tm_asset_properties.custom_material;assert cm.model=='TIAdd' and not x.link and x.tm_asset_properties.asset_type=='CUSTOMMATERIAL',(x.name,cm.model,x.link,x.tm_asset_properties.asset_type);assert cm.selfillum_image.tm_asset_properties.game_path==x['tm_static_exhaust_texture'];assert cm.selfillum_image.tm_asset_properties.image.packed_file;sp=next(s for s in TARGETS if s['name']==x.name);assert len(cm.uv_anims)==int(bool(sp['frames']));assert not sp['frames'] or abs(cm.uv_anims[0].period-sp['period'])<1e-5
    assert x['tm_asset_id']==next(c['id'] for c in changes if c['name']==x.name)
    assert identity(x)['catalog']==before[k]['identity']['catalog'] and identity(x)['icon']==before[k]['identity']['icon']
  assert all(graph(bpy.data.node_groups[n])==g for n,g in groups.items());assert all(sha(source.parent/n)==v for n,v in support.items())
  return dict(assets_checked=len(current),changed_materials=len(TARGETS),unrelated_assets_unchanged=True,existing_groups_unchanged=True,ids_catalogs_icons_preserved=True,materiallib_unchanged=True,custom_image_pointers_and_animation_survive_reopen=True)
 proof=verify(staged);(out/'verification.json').write_text(json.dumps(proof,indent=2));(out/'build-report.json').write_text(json.dumps(dict(revision=REVISION,changes=changes,source_sha256=receipt['sha256'],staged_sha256=sha(staged)),indent=2))
 if a.install:
  backup=out/'backup';backup.mkdir();shutil.copy2(source,backup/source.name);assert sha(source)==receipt['sha256'];pending=source.with_suffix('.exhaust-pending');shutil.copy2(staged,pending);os.replace(pending,source)
  try:verify(source)
  except BaseException:shutil.copy2(backup/source.name,source);raise
  (out/'installation.json').write_text(json.dumps(dict(revision=REVISION,installed=str(source),sha256=sha(source),previous_sha256=receipt['sha256'],backup=str(backup),offline_packages_changed=False,verification=proof),indent=2))
 print('STATIC_EXHAUST_ASSETS_VERIFIED',proof,flush=True)
if __name__=='__main__':main()


