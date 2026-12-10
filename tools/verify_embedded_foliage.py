"""Factory Blender regression for audited routing and opt-in embedded placements."""
import sys,json,math
from pathlib import Path
import bpy
repo=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(repo))
import materials_toolbox as addon
addon.register()
f=addon.foliage
scene=bpy.context.scene
assert not scene.tm_foliage_embedded_preview
data=f.effect_sources()
assert len(data['datasets'])==21
for dataset in data['datasets'].values():
    for path in dataset['models']: assert path in data['models'],path
for model in data['models'].values():
    if model['mode']=='sprite':
        assert model['atlas'] in data['atlases']
        assert (repo/'materials_toolbox/foliage/data'/data['atlases'][model['atlas']]['file']).is_file()
mat=bpy.data.materials.new('TM_GreenCoast_CliffTransitionToGrass_asset')
# Simulate stale properties in an existing saved material.
mat['tm_foliage_datasets']=json.dumps([{'dataset':'invalid-old-route','projection':'WORLD'}])
assert f.material_routes(mat)[0]['dataset']=='GreenCoast/Media/Texture/Grass_D.Texture.gbx'
assert len(f.material_routes(mat))==1
bpy.ops.mesh.primitive_plane_add(size=16)
obj=bpy.context.object;obj.data.materials.append(mat)
bpy.context.view_layer.update()
baseline=f.build(obj,scene,bpy.context.evaluated_depsgraph_get())
scene.tm_foliage_embedded_preview=True
routes=f.material_routes(mat)
assert len(routes)==2,routes
assert routes[1]['mask']=='authored_placements'
experimental=f.build(obj,scene,bpy.context.evaluated_depsgraph_get())
assert experimental[1]>baseline[1],(baseline[1],experimental[1])
assert all(math.isfinite(v) for vert in experimental[0].vertices for v in vert.co)
for face in experimental[0].polygons:
    center=sum((experimental[0].vertices[i].co for i in face.vertices), __import__('mathutils').Vector())/4
    assert -8.01<=center.x<=8.01 and -8.01<=center.y<=8.01, tuple(center)
# Every new route builds its sprite subset without missing atlas entries.
counts={}
for alias in sorted(data['experimental_links']):
    if '\\' in alias:continue
    candidate=bpy.data.materials.new('TM_'+alias+'_asset')
    obj.data.materials[0]=candidate
    bpy.context.view_layer.update()
    built=f.build(obj,scene,bpy.context.evaluated_depsgraph_get())
    assert built is not None,alias
    assert built[1]>0,alias
    counts[alias]=built[1]
    bpy.data.meshes.remove(built[0])
wall=bpy.data.materials.new('TM_GreenCoast_TrackWallInWorld_asset')
wall['tm_foliage_datasets']=mat['tm_foliage_datasets']
assert f.material_routes(wall)==[]
# Toggle invalidates automatic rebuild signature and restores baseline routes.
obj.data.materials[0]=mat
signature=f.signature(obj)
scene.tm_foliage_embedded_preview=False
assert f.signature(obj)!=signature
assert len(f.material_routes(mat))==1
addon.unregister()
assert not hasattr(bpy.types.Scene,'tm_foliage_embedded_preview')
receipt={'passed':True,'baselineSprites':baseline[1],'experimentalSprites':experimental[1],'routeSpriteCounts':counts,'datasets':len(data['datasets'])}
output=Path(sys.argv[sys.argv.index('--')+1]);output.parent.mkdir(parents=True,exist_ok=True)
output.write_text(json.dumps(receipt,indent=2))
print('EMBEDDED_FOLIAGE_PASSED',json.dumps(receipt))
