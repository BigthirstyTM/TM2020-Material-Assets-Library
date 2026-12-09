import bpy,sys
sys.path.insert(0,r'C:\Users\micph\.t3\scratch\2026-11-16-ik-wil-de-nieuwe-assets-98988022\TM2020-Material-Assets-Library')
import materials_toolbox as toolbox
toolbox.register()
scene=bpy.context.scene
with bpy.data.libraries.load(r'C:/Users/micph/Documents/Trackmania/Items/_BlenderAssets/Trackmania2020_assets.blend',link=False) as (src,dst):
    dst.materials=['TM_BlueBay_Land_asset']
bpy.ops.mesh.primitive_plane_add(size=32)
obj=bpy.context.object
obj.data.materials.append(dst.materials[0])
scene.tm_foliage_enabled=True
bpy.context.view_layer.update()
toolbox.foliage.refresh(scene,force=True)
previews=toolbox.foliage.preview_objects(scene)
count_no_alpha=previews[0]['tm_foliage_count'] if previews else 0
# Subdivide so vertices exist in the interior, then zero the right half via an attribute layer.
import bmesh
bm=bmesh.new();bm.from_mesh(obj.data)
bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=16)
bm.to_mesh(obj.data);bm.free()
attr=obj.data.color_attributes.new(name='Color',type='BYTE_COLOR',domain='POINT')
for i,v in enumerate(obj.data.vertices):
    attr.data[i].color=(1,1,1,0.0) if v.co.x>0.01 else (1,1,1,1.0)
obj.data.update()
bpy.context.view_layer.update()
toolbox.foliage.refresh(scene,force=True)
previews=toolbox.foliage.preview_objects(scene)
count_masked=previews[0]['tm_foliage_count'] if previews else 0
print('COUNT_NO_ALPHA',count_no_alpha)
print('COUNT_MASKED',count_masked)
assert count_masked<count_no_alpha,'mask should remove sprites'
toolbox.unregister()
print('TRANSITION_MASK_CULLING_PASSED')
