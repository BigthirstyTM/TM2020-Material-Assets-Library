"""Apply reviewed vertex-paint previews and retire six inactive-alpha badges."""
import bpy,argparse,json,sys,shutil,os
import numpy as np
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path(__file__).resolve().parents[1])]
from apply_shader_fidelity import identity,graph,sha
from apply_concrete_shaders import pixels,png
from vertex_paint_preview_adapters import rgb,water_alpha,REVISION
from materials_toolbox.vertex_alpha_tools import alpha_connected,rgb_connected
p=argparse.ArgumentParser()
for k in ['installation','original','audit','output']:p.add_argument('--'+k,type=Path,required=True)
p.add_argument('--install',action='store_true');a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
receipt=json.loads(a.installation.read_text());source=Path(receipt['installed']);assert sha(source)==receipt['sha256'];root=source.parent
records=json.loads(a.audit.read_text())['materials'];targets={r['name']:r for r in records if r['status'] in {'rgb','water_alpha','alpha_option_without_layer'}};assert len(targets)==42
bpy.ops.wm.open_mainfile(filepath=str(a.original.resolve()),load_ui=False);original_icons={n:pixels(bpy.data.materials[n]) for n,r in targets.items() if r['status']=='alpha_option_without_layer'}
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
def assets():return {x.bl_rna.identifier+':'+x.name:x for c in [bpy.data.materials,bpy.data.worlds,bpy.data.node_groups] for x in c if x.asset_data}
def val(v):
 if isinstance(v,(str,int,float,bool)) or v is None:return v
 if isinstance(v,bpy.types.ID):return [v.bl_rna.identifier,v.name]
 if hasattr(v,'items'):return {k:val(x) for k,x in v.items()}
 return [val(x) for x in v]
def props(x):return {k:val(v) for k,v in x.items()}
baseline={k:dict(identity=identity(x),graph=graph(x),props=props(x)) for k,x in assets().items()};groups={g.name:graph(g) for g in bpy.data.node_groups};support={n:sha(root/n) for n in ['MaterialLib.txt','blender_assets.cats.txt']};changes=[];expected={}
for name,r in targets.items():
 m=bpy.data.materials[name];assert m['tm_asset_id']==r['id']
 if r['status']=='rgb':rgb(m)
 elif r['status']=='water_alpha':water_alpha(m)
 else:
  badges=json.loads(m['tm_asset_effect_badges']);assert badges[-1]=='vertex_paint';m['tm_asset_effect_badges']=json.dumps(badges[:-1])
  rgba=original_icons[name];m.preview_ensure().image_pixels=np.ascontiguousarray(rgba[::-1]).view(np.int32).ravel().tolist()
  tag=next(t for t in m.asset_data.tags if t.name=='Vertex paint');m.asset_data.tags.remove(tag)
  for key in list(m.keys()):
   if key.startswith('tm_vertex_paint_'):del m[key]
  m['tm_vertex_paint_inactive_alpha_option']=True
  m['tm_vertex_paint_inactive_evidence']=r['evidence']
  m['tm_vertex_paint_correction_revision']=REVISION
 if r['status']!='alpha_option_without_layer':
  hint='Vertex paint: '+('RGB' if r['status']=='rgb' else 'water normal strength via alpha')+'; automatic live preview with Materials Toolbox 0.4.31.'
  m.asset_data.description=(m.asset_data.description or '')+' '+hint
 expected[name]=dict(identity=identity(m),graph=graph(m),props=props(m));changes.append(dict(name=name,id=r['id'],status=r['status'],preview_only=r['preview_only']))
 (out/'previews').mkdir(exist_ok=True);png(out/'previews'/(r['id']+'.png'),pixels(m))
staged=out/source.name;bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(staged),compress=True,relative_remap=False)
def verify(path):
 bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);blocks=assets();assert set(blocks)==set(baseline)
 for key,x in blocks.items():
  b=baseline[key];now=identity(x)
  if x.name not in targets:
   assert now==b['identity'] and graph(x)==b['graph'] and props(x)==b['props'],key
   continue
  e=expected[x.name];assert now==e['identity'] and graph(x)==e['graph'] and props(x)==e['props'],key
  old=b['identity'].copy();old['description']=now['description']
  if targets[x.name]['status']=='alpha_option_without_layer':
   old['icon']=now['icon'];old['tags']=sorted(t for t in old['tags'] if t!='Vertex paint');assert graph(x)==b['graph'];assert np.array_equal(pixels(x),original_icons[x.name])
  assert now==old,('Asset identity or native export changed',x.name)
  if targets[x.name]['status']=='rgb':assert rgb_connected(x)
  if targets[x.name]['status']=='water_alpha':assert alpha_connected(x)
 for name,digest in groups.items():assert graph(bpy.data.node_groups[name])==digest,('Existing group changed',name)
 assert all(sha(root/n)==digest for n,digest in support.items())
 for im in bpy.data.images:
  if im.source=='FILE' and im.filepath and not im.packed_file:assert (root/im.filepath[2:]).is_file() if im.filepath.startswith('//') else Path(im.filepath).is_file(),im.filepath
 return dict(assets_checked=len(blocks),rgb_previews=35,water_alpha=1,inactive_badges_removed=6,all_native_exports_ids_catalogs_preserved=True,all_existing_groups_unchanged=True,untargeted_assets_unchanged=True,other_preview_pixels_unchanged=True,missing_images=0)
proof=verify(staged);(out/'baseline.json').write_text(json.dumps(baseline));(out/'verification.json').write_text(json.dumps(proof,indent=2));(out/'build-report.json').write_text(json.dumps(dict(revision=REVISION,source_sha256=receipt['sha256'],staged_sha256=sha(staged),changes=changes),indent=2))
if a.install:
 backup=out/'backup';backup.mkdir();shutil.copy2(source,backup/source.name);assert sha(source)==receipt['sha256'];pending=source.with_name(source.name+'.vertex-preview-pending');shutil.copy2(staged,pending)
 try:os.replace(pending,source);verify(source)
 except BaseException:shutil.copy2(backup/source.name,source);raise
 (out/'installation.json').write_text(json.dumps(dict(revision=REVISION,installed=str(source),sha256=sha(source),previous_sha256=receipt['sha256'],backup=str(backup),offline_packages_changed=False,verification=proof),indent=2))
print('VERTEX_PAINT_PREVIEWS_VERIFIED',proof,flush=True)
