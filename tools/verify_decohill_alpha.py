"""Render native layer weights and verify automatic attribute-presence lifecycle."""
import bpy,sys,json,importlib.util,numpy as np
from pathlib import Path
import argparse
p=argparse.ArgumentParser()
for key in ['staged','installation','output']:p.add_argument('--'+key,type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);root=a.output.resolve();root.mkdir(parents=True,exist_ok=True);repo=Path(__file__).resolve().parents[1];installed=a.installation.resolve();staged=a.staged.resolve()

spec=importlib.util.spec_from_file_location('deco_presence_test',repo/'materials_toolbox/vertex_alpha.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
bpy.ops.wm.open_mainfile(filepath=str(staged/'Trackmania2020_assets.blend'),load_ui=False)
for im in bpy.data.images:
 if im.source=='FILE' and im.filepath.startswith('//') and not im.packed_file:im.filepath=str(installed/im.filepath[2:])
for ob in list(bpy.data.objects):bpy.data.objects.remove(ob,do_unlink=True)
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=1;s.render.resolution_x=64;s.render.resolution_y=16;s.render.resolution_percentage=100;s.render.image_settings.file_format='OPEN_EXR';s.view_settings.view_transform='Raw'
bpy.ops.object.camera_add(location=(3,0,5));s.camera=bpy.context.object;s.camera.data.type='ORTHO';s.camera.data.ortho_scale=8
objects=[]
for i,(case,alpha) in enumerate([('Missing',None),('Zero',0),('Half',.5),('One',1)]):
 bpy.ops.mesh.primitive_plane_add(size=1.9,location=(2*i,0,0));ob=bpy.context.object;ob.name=case;ob.data.uv_layers[0].name='BaseMaterial'
 if alpha is not None:
  c=ob.data.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='CORNER')
  for x in c.data:x.color=(1,1,1,alpha)
 objects.append(ob)
v.register();v.register();assert all(getattr(bpy.app.handlers,n).count(h)==1 for n,h in v.HANDLERS)
rows=[];targets=json.loads((staged/'build-report.json').read_text())['targets']
for engine in ['CYCLES','BLENDER_EEVEE']:
 s.render.engine=engine
 names=targets if engine=='CYCLES' else ['TM_BlueBay_DecoHill2_asset','TM_GreenCoast_DecoHill2_asset','TM_RedIsland_DecoHill2_asset','TM_WhiteShore_DecoHill2_asset']
 for name in names:
  m=bpy.data.materials[name];t=m.node_tree;g=t.nodes['Deco native layer controls'];out=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL');old=out.inputs['Surface'].links[0].from_socket;e=t.nodes.new('ShaderNodeEmission');t.links.new(g.outputs['Layer weight'],e.inputs['Color']);t.links.new(e.outputs[0],out.inputs['Surface'])
  im=g.node_tree.nodes['Native TBaseColor - mesh UV only'].image;w,h=im.size;pixels=np.asarray(im.pixels[:]).reshape(h,w,4);alpha=pixels[:,:,3]
  for kind,index in [('min',np.argmin(alpha)),('max',np.argmax(alpha))]:
   y,x=divmod(int(index),w);uv=((x+.5)/w,(y+.5)/h);a=float(alpha[y,x])
   for ob in objects:
    ob.data.materials.clear();ob.data.materials.append(m)
    for loop in ob.data.uv_layers[0].data:loop.uv=uv
   bpy.context.view_layer.update();v.sync_all();bpy.context.view_layer.update()
   assert [o[v.PROPERTY] for o in objects]==[0,1,1,1]
   path=root/'weight.exr';s.render.filepath=str(path);bpy.ops.render.render(write_still=True);image=bpy.data.images.load(str(path),check_existing=False);p=np.asarray(image.pixels[:]).reshape(16,64,4);actual=[float(p[8,j,0]) for j in [8,24,40,56]];expected=[a,0,a*.5,a]
   assert max(abs(x-y) for x,y in zip(actual,expected))<.015,(engine,name,kind,actual,expected)
   rows.append(dict(engine=engine,material=name,mask=kind,texture_alpha=a,expected=expected,rendered=actual))
  t.links.new(old,out.inputs['Surface']);t.nodes.remove(e)
  print('ALPHA_RENDER_VERIFIED',engine,name,flush=True)
# Real depsgraph updates, without directly calling the synchronization helper.
ob=objects[0];c=ob.data.color_attributes.new(name='Color',type='BYTE_COLOR',domain='POINT');ob.data.update();bpy.context.view_layer.update();assert ob[v.PROPERTY]==1
ob.data.color_attributes.remove(c);ob.data.update();bpy.context.view_layer.update();assert ob[v.PROPERTY]==0
copy=ob.copy();copy.data=ob.data.copy();s.collection.objects.link(copy);bpy.context.view_layer.update();assert copy[v.PROPERTY]==0
copy.data.materials.clear();bpy.context.view_layer.update();assert v.PROPERTY not in copy
for n,h in v.HANDLERS:assert getattr(bpy.app.handlers,n).count(h)==1
path=root/'lifecycle.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path));bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);assert bpy.data.objects['Missing'][v.PROPERTY]==0;assert bpy.data.objects['Zero'][v.PROPERTY]==1
v.unregister();assert all(h not in getattr(bpy.app.handlers,n) for n,h in v.HANDLERS);assert all(v.PROPERTY not in o for o in bpy.data.objects)
v.register();assert bpy.data.objects['Missing'][v.PROPERTY]==0;assert bpy.data.objects['Zero'][v.PROPERTY]==1;v.unregister()
(root/'alpha-preview-verification.json').write_text(json.dumps(dict(renders=rows,shared_material=True,add_remove_color=True,byte_point=True,duplicate=True,material_removal=True,save_reopen=True,register_unregister=True),indent=2));print('ALPHA_PREVIEW_AND_LIFECYCLE_PASSED',len(rows),flush=True)

