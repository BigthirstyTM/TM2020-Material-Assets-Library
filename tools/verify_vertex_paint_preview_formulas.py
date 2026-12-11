"""Render native RGB byte/gamma transfer and water alpha against numeric references."""
import bpy,sys,json,math
import numpy as np
from pathlib import Path
repo=Path(__file__).resolve().parents[1];sys.path[:0]=[str(repo),str(repo/'tools')]
import materials_toolbox as toolbox
from vertex_paint_preview_adapters import rgb_multiplier,water_alpha,REVISION,PRESENCE
root=Path(sys.argv[sys.argv.index('--')+1]);root.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);toolbox.register();scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=4;scene.cycles.use_denoising=False;scene.render.dither_intensity=0;scene.render.resolution_x=scene.render.resolution_y=16;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='OPEN_EXR';scene.render.image_settings.color_mode='RGBA';scene.render.image_settings.color_depth='32'
bpy.ops.mesh.primitive_plane_add(size=4);ob=bpy.context.object
bpy.ops.object.camera_add(location=(0,0,5));camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=2;scene.camera=camera
bpy.context.view_layer.objects.active=ob;ob.select_set(True)
m=bpy.data.materials.new('Native RGB numeric proof');m.use_nodes=True;m['tm_vertex_paint_preview_revision']=REVISION;ob.data.materials.append(m);tree=m.node_tree;tree.nodes.clear()
a=tree.nodes.new('ShaderNodeVertexColor');a.layer_name='Color';p=tree.nodes.new('ShaderNodeAttribute');p.attribute_type='OBJECT';p.attribute_name=PRESENCE;g=tree.nodes.new('ShaderNodeGroup');g.node_tree=rgb_multiplier();tree.links.new(a.outputs['Color'],g.inputs['Mesh linear RGB']);tree.links.new(p.outputs['Fac'],g.inputs['Color attribute present']);e=tree.nodes.new('ShaderNodeEmission');tree.links.new(g.outputs[0],e.inputs[0]);out=tree.nodes.new('ShaderNodeOutputMaterial');tree.links.new(e.outputs[0],out.inputs[0])
checks=[]
def values(rgb,alpha=1):
 layer=ob.data.color_attributes.get('Color')
 if layer:ob.data.color_attributes.remove(layer)
 if rgb is not None:
  layer=ob.data.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='CORNER')
  for v in layer.data:v.color=(*rgb,alpha)
 ob.data.update();toolbox.vertex_alpha.sync_object(ob)
def render(name):
 path=root/(name+'.exr');scene.render.filepath=str(path);bpy.ops.render.render(write_still=True);im=bpy.data.images.load(str(path),check_existing=False);pixels=np.array(im.pixels[:]).reshape(16,16,4);result=pixels[8,8,:3].copy();bpy.data.images.remove(im);return result
for power in [2,2.2]:
 g.inputs['Native exponent'].default_value=power
 for index,c in enumerate([None,(0,0,0),(1,1,1),(.25,.5,.75),(.001,.003,.1)]):
  values(c);actual=render(f'rgb-{power}-{index}')
  def native(x):
   srgb=12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055
   return (min(255,int(srgb*255+1e-5))/255)**power
  expected=np.array([native(x) for x in c]) if c else np.ones(3)
  assert np.allclose(actual,expected,atol=.00015),(power,c,actual,expected)
  checks.append(dict(kind='RGB',exponent=power,input=c,actual=actual.tolist(),expected=expected.tolist()))
# The actual adapter must scale the normal, including a missing-attribute fallback.
w=bpy.data.materials.new('Native water normal proof');w.use_nodes=True;t=w.node_tree;ob.data.materials[0]=w
n=t.nodes.new('ShaderNodeVectorMath');n.name='Static / animated water normal';n.operation='NORMALIZE';n.inputs[0].default_value=(.6,0,.8);principled=t.nodes['Principled BSDF'];t.links.new(n.outputs['Vector'],principled.inputs['Normal']);water_alpha(w)
em=t.nodes.new('ShaderNodeEmission');t.links.new(principled.inputs['Normal'].links[0].from_socket,em.inputs[0]);t.links.new(em.outputs[0],t.nodes['Material Output'].inputs[0])
for i,alpha in enumerate([None,0,.5,1]):
 values(None if alpha is None else (1,1,1),1 if alpha is None else alpha);actual=render('water-'+str(i));expected=np.array([.6*(1 if alpha is None else alpha),0,.8]);expected/=np.linalg.norm(expected);assert np.allclose(actual,expected,atol=.00015),(alpha,actual,expected);checks.append(dict(kind='Water normal alpha',alpha=alpha,actual=actual.tolist(),expected=expected.tolist()))
(root/'verification.json').write_text(json.dumps(dict(render_checks=checks,tests=len(checks),native_rgb_transfer=True,water_normal_alpha=True,missing_color_fallback=True),indent=2));print('NATIVE_VERTEX_PAINT_FORMULAS_RENDERED',len(checks))
