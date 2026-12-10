"""Run in factory-startup Blender; source path and library are supplied by caller."""
import argparse, json, sys
from pathlib import Path
import bpy
from mathutils import Vector
p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--library',required=True);p.add_argument('--output',required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);sys.path.insert(0,a.source)
import materials_toolbox as toolbox
from materials_toolbox.foliage import surfaces
toolbox.register()
scene=bpy.context.scene

def plane(name,z=0):
    bpy.ops.mesh.primitive_plane_add(size=16,location=(0,0,z))
    obj=bpy.context.object;obj.name=name
    return obj

# Same native dataset, distinct authored overlays; unused M image must be ignored.
def material(name, alpha):
    m=bpy.data.materials.new(name);m.use_nodes=True
    m['tm_foliage_datasets']=json.dumps([{'dataset':'GreenCoast/Media/Texture/Grass_D.Texture.gbx','projection':'WORLD'}])
    t=m.node_tree;n=t.nodes.new('ShaderNodeTexImage');n.name='Native overlay TBaseColorOp'
    image=bpy.data.images.new(name+' opacity',width=2,height=2,alpha=True)
    image.pixels[:]=[c for v in alpha for c in (1,1,1,v)];n.image=image
    t.links.new(n.outputs['Alpha'],t.nodes.new('ShaderNodeMath').inputs[0])
    dead=t.nodes.new('ShaderNodeTexImage');dead.image=bpy.data.images.new(name+'_M.dds',width=2,height=2)
    return m
left=material('left mask',[0,1,0,1]);right=material('right mask',[1,0,1,0])
l=surfaces.mask_for_material(left,'WORLD');r=surfaces.mask_for_material(right,'WORLD')
assert l(.25,.25,1) and not l(.75,.25,1)
assert not r(.25,.25,1) and r(.75,.25,1)
assert l(-.75,2.25,1)==l(.25,.25,1)
assert l(0,0,1) and not l(.75,0,1)
# No flip: bottom row covered, top row clear.
vertical=material('vertical mask',[1,1,0,0]);v=surfaces.mask_for_material(vertical,'UV')
assert v(.25,.25,1) and not v(.25,.75,1)

# Mixed slots sharing a dataset must apply their own mask to their faces.
obj=plane('mixed')
obj.data.materials.append(left);obj.data.materials.append(right)
import bmesh
bm=bmesh.new();bm.from_mesh(obj.data)
bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=1)
bm.to_mesh(obj.data);bm.free()
for f in obj.data.polygons:f.material_index=0 if f.center.x<0 else 1
bpy.context.view_layer.update()
mesh,count,_=toolbox.foliage.build(obj,scene,bpy.context.evaluated_depsgraph_get())
assert count>0
for face in list(mesh.polygons)[::2]:
    center=sum((mesh.vertices[i].co for i in face.vertices),Vector())/4
    uv=(center.x/16+.5,center.y/16+.5)
    assert (l if center.x<0 else r)(*uv,1),tuple(center)

# Masked top floor must not block lower unmasked floor; both alpha domains work.
stack=plane('stack',2);base=plane('lower',0)
bpy.ops.object.select_all(action='DESELECT');stack.select_set(True);base.select_set(True)
bpy.context.view_layer.objects.active=stack;bpy.ops.object.join()
for domain in ['POINT','CORNER']:
    for attr in list(stack.data.color_attributes):stack.data.color_attributes.remove(attr)
    attr=stack.data.color_attributes.new(name='Color',type='FLOAT_COLOR',domain=domain)
    for i,entry in enumerate(attr.data):
        vi=i if domain=='POINT' else stack.data.loops[i].vertex_index
        z=(stack.matrix_world@stack.data.vertices[vi].co).z
        entry.color=(1,1,1,0 if z>1 else 1)
    bpy.context.view_layer.update()
    geo=surfaces.surface(stack,bpy.context.evaluated_depsgraph_get(),{0},'WORLD')
    hits=list(surfaces.hits(geo,1,1,'WORLD',.5))
    assert len(hits)==1 and abs(hits[0][0].z)<1e-4,(domain,hits)

# Real library materials: independent transition image, all environments nonempty.
names=['TM_GreenCoast_Grass_asset','TM_GreenCoast_CliffTransitionToGrass_asset',
       'TM_GreenCoast_CliffTransition2ToGrass_asset','TM_BlueBay_Land_asset',
       'TM_RedIsland_Dirt_asset','TM_WhiteShore_Land_asset']
with bpy.data.libraries.load(a.library,link=False) as (src,dst):dst.materials=list(names)
results={}
for mat in dst.materials:
    host=plane(mat.name);host.data.materials.append(mat);bpy.context.view_layer.update()
    built,n,cap=toolbox.foliage.build(host,scene,bpy.context.evaluated_depsgraph_get())
    assert n>0 and not cap,(mat.name,n,cap)
    points=[tuple(round(x,4) for x in v.co) for v in built.vertices]
    import hashlib
    results[mat.name]={'sprites':n,'geometry_sha256':hashlib.sha256(repr(points).encode()).hexdigest()}
    built2,n2,_=toolbox.foliage.build(host,scene,bpy.context.evaluated_depsgraph_get())
    assert n==n2 and list(built.vertices[0].co)==list(built2.vertices[0].co)
assert results[names[0]]['geometry_sha256']!=results[names[1]]['geometry_sha256']
assert results[names[1]]['geometry_sha256']!=results[names[2]]['geometry_sha256']
Path(a.output).write_text(json.dumps(dict(passed=True,mixed_slots=count,materials=results,repeat=True,orientation=True,stacked_alpha_domains=True),indent=2))
print('FOLIAGE_MASK_REGRESSIONS_PASSED',json.dumps(results))
toolbox.unregister()
