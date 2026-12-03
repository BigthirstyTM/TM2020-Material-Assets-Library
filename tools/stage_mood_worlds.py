"""Stage measured native mood Worlds while preserving every material and identity."""
import bpy,json,sys,math,hashlib,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from apply_shader_fidelity import graph,identity,sha
from build_remote_pilot import trees
from library_hygiene import clean_packed_paths,PRIVATE
p=argparse.ArgumentParser()
for key in ('source','output','hdris','measurements','verification-dir'):p.add_argument('--'+key,type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.verification_dir.resolve();out.mkdir(parents=True,exist_ok=True);master=a.source.resolve();expected=sha(master)
bpy.ops.wm.open_mainfile(filepath=str(master),load_ui=False)
assets={a.bl_rna.identifier+':'+a.name:a for coll in [bpy.data.materials,bpy.data.worlds,bpy.data.node_groups] for a in coll if a.asset_data}
assert len(assets)==1234,len(assets)
ids={k:identity(a) for k,a in assets.items()}
graphs={k:graph(a) for k,a in assets.items() if not isinstance(a,bpy.types.World)}
groups={g.name:graph(g) for g in bpy.data.node_groups}
material_images={n.image for m in bpy.data.materials if m.use_nodes for t in trees(m.node_tree) for n in t.nodes if n.type=='TEX_IMAGE' and n.image}
rows=json.loads(a.measurements.read_text(encoding='utf-8'))['measurements'];checks=[]
for row in rows.values():
 world=bpy.data.worlds['TM_'+row['environment']+'_'+row['mood']+'_world']
 nodes=[n for n in world.node_tree.nodes if n.type=='TEX_ENVIRONMENT'];assert len(nodes)==1
 image=nodes[0].image;assert image not in material_images
 previous=image.filepath;path=a.hdris.resolve()/row['environment']/(row['mood']+'.exr')
 if image.packed_file:image.unpack(method='REMOVE')
 image.filepath=str(path);image.reload();image.colorspace_settings.name='Linear Rec.709';image.pack();image.filepath=previous;clean_packed_paths(image)
 assert hashlib.sha256(image.packed_file.data).hexdigest()==sha(path)
 world.sun_angle=math.radians(row['angular_size_degrees']);world.use_sun_shadow=True;world.sun_threshold=10
 world['tm_native_direct_light_direction']=row['direction_blender']
 world['tm_native_direct_light_rgb']=row['rgb_irradiance']
 world['tm_native_direct_light_angle_degrees']=row['angular_size_degrees']
 world['tm_native_mood_lighting_revision']='2026.12.03-measured-mood-lighting-1'
 world['tm_native_mood_lighting_scope']='Measured native direct sun/moon plus native ambient panorama; Blender cloud/fog/tone mapping differs from game'
 checks.append(dict(name=world.name,image=image.name,sha256=sha(path),angle=world.sun_angle))
assert {k:identity(a) for k,a in assets.items()}==ids
assert {k:graph(a) for k,a in assets.items() if not isinstance(a,bpy.types.World)}==graphs
assert {g.name:graph(g) for g in bpy.data.node_groups}==groups
assert not any(PRIVATE.search(im.filepath) for im in bpy.data.images if im.source=='FILE')
bpy.context.preferences.filepaths.save_version=0
stage=a.output.resolve();assert stage!=master,'Stage a separate file for independent verification'
bpy.ops.wm.save_as_mainfile(filepath=str(stage),copy=True,check_existing=False)
assert sha(master)==expected
(out/'staging.json').write_text(json.dumps(dict(passed=True,staged=str(stage),sha256=sha(stage),original_sha256=expected,asset_identities_preserved=len(ids),material_graphs_preserved=len(graphs),groups_preserved=len(groups),worlds=checks),indent=2),encoding='utf-8')
print('MEASURED_WORLDS_STAGED',len(checks),flush=True)
