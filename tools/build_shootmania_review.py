"""Create an isolated native-vs-preview ShootMania review, leaving library untouched."""
import bpy, argparse, json, sys, hashlib, math
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shootmania_preview_adapters import apply, REVISION
from apply_shader_fidelity import identity

p = argparse.ArgumentParser()
p.add_argument('--installation', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--')+1:]); out = a.output.resolve(); out.mkdir(parents=True, exist_ok=True)
receipt = json.loads(a.installation.read_text()); source = Path(receipt['installed'])
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(source) == receipt['sha256']
bpy.ops.wm.read_factory_settings(use_empty=True)
names = ['TM_Experimental_ShootMania_'+n+'_asset' for n in ['Bonus', 'BulletRail1Small', 'Rope']]
with bpy.data.libraries.load(str(source), link=False) as (src,dst): dst.materials = names
originals = list(dst.materials); checks = []; modified = []
for original in originals:
    m = original.copy(); m.name = original.name.removesuffix('_asset') + '_REVIEW'
    m.asset_mark();m.asset_data.catalog_id=original.asset_data.catalog_id
    m.asset_data.description=original.asset_data.description
    for tag in original.asset_data.tags:m.asset_data.tags.new(tag.name)
    # The adapter matches authored names; rename only after it has been applied.
    m.name = original.name + '.001'
    # Pass the original identity temporarily without changing the original datablock.
    original.name += '_baseline'
    m.name = original.name.removesuffix('_baseline')
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image:
            n.image = n.image.copy()
            if not n.image.packed_file: n.image.pack()
    old = identity(m);assert old['export']==identity(original)['export']
    limitation = apply(m); now = identity(m)
    assert all(now[key] == old[key] for key in ['catalog', 'tags', 'icon', 'export']), m.name
    original.name = m.name + '_baseline'
    checks.append(dict(name=m.name,scope=limitation,native_export_identity_preserved=True))
    modified.append(m)

scene=bpy.context.scene; scene.render.engine='CYCLES'; scene.cycles.samples=16
scene.render.resolution_x=256;scene.render.resolution_y=256;scene.render.resolution_percentage=100
scene.view_settings.view_transform='Standard';scene.render.image_settings.file_format='PNG'
scene.world=bpy.data.worlds.new('Neutral review lighting');scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.3,.3,.3,1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.4
checker=bpy.data.materials.new('Review background');checker.use_nodes=True
tree=checker.node_tree;tex=tree.nodes.new('ShaderNodeTexChecker');tex.inputs['Color1'].default_value=(.035,.05,.07,1);tex.inputs['Color2'].default_value=(.12,.14,.17,1);tex.inputs['Scale'].default_value=6
tree.links.new(tex.outputs['Color'],tree.nodes['Principled BSDF'].inputs['Base Color'])
for x in bpy.data.objects: bpy.data.objects.remove(x,do_unlink=True)
bpy.ops.mesh.primitive_plane_add(size=2.4,location=(0,0,-.05));back=bpy.context.object;back.name='Checker background';back.data.materials.append(checker)
bpy.ops.mesh.primitive_plane_add(size=2);surface=bpy.context.object;surface.name='Native and review material comparison';surface.data.uv_layers[0].name='BaseMaterial'
light=bpy.data.lights.new('Soft reference light','AREA');light.energy=130;light.size=2
ob=bpy.data.objects.new('Soft reference light',light);scene.collection.objects.link(ob);ob.location=(1,-1,3)
cam=bpy.data.cameras.new('Review camera');camera=bpy.data.objects.new('Review camera',cam);scene.collection.objects.link(camera);camera.location=(0,0,4);cam.type='ORTHO';cam.ortho_scale=2.4;scene.camera=camera
rendered={}
def render(name, material):
    surface.data.materials.clear();surface.data.materials.append(material)
    scene.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
    image=bpy.data.images.load(scene.render.filepath,check_existing=False)
    pixels=list(image.pixels[:]);bpy.data.images.remove(image);return pixels
def delta(a,b):return sum(abs(x-y) for x,y in zip(a,b))/len(a)
for before,after in zip(originals,modified):
    label=after.name.replace('TM_Experimental_ShootMania_','').removesuffix('_asset')
    first=render(label+'-before',before);second=render(label+'-review',after)
    difference=delta(first,second);assert difference>1e-5,(label,difference)
    rendered[label]=dict(mean_image_difference=difference,rendered_before_after=True)
rail=modified[1];runtime=rail.node_tree.nodes['SM reference gameplay light scale (unknown ingame)']
runtime.outputs[0].default_value=0;zero=render('BulletRail-gameplay-scale-zero',rail)
surface.hide_render=True;scene.render.filepath=str(out/'background.png');bpy.ops.render.render(write_still=True)
im=bpy.data.images.load(scene.render.filepath,check_existing=False);background=list(im.pixels[:]);bpy.data.images.remove(im)
assert delta(zero,background)<.002,delta(zero,background)
surface.hide_render=False;runtime.outputs[0].default_value=1
surface.data.materials.clear();surface.data.materials.append(modified[0])
for i,m in enumerate(modified):
    if i==0:continue
    ob=surface.copy();ob.data=surface.data.copy();scene.collection.objects.link(ob);ob.location.x=i*3;ob.data.materials.clear();ob.data.materials.append(m)
    bg=back.copy();bg.data=back.data.copy();scene.collection.objects.link(bg);bg.location.x=i*3
camera.location=(3,0,6);cam.ortho_scale=9.5;scene.render.resolution_x=960;scene.render.resolution_y=300
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.shading.type='MATERIAL'
            area.spaces.active.region_3d.view_perspective='CAMERA'
text=bpy.data.texts.new('START HERE - ShootMania review')
text.write('Three isolated shader-derived review previews. Native export links preserved. No proof of visible Trackmania static-item rendering. Left Bonus: additive SelfIllum2. Middle Rail: EnergyOp G/alpha, LUT and manual vertex R/alpha/gameplay scale. Right Rope: AGB normal and diffuse-alpha specular approximation. Original materials remain with _baseline suffix. AttractorBeam and GoalDeathZone excluded: runtime-dependent and no visible native surface proven. This file does not replace the online/offline library.\n')
bpy.context.view_layer.objects.active=surface;surface.select_set(True)
bpy.context.preferences.filepaths.save_version=0
for m in modified:m.use_fake_user=True
for m in originals:m.use_fake_user=True
blend=out/'ShootMania_Shader_Review.blend';bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False)
for row in checks:
    m=bpy.data.materials[row['name']];assert m['tm_shootmania_preview_revision']==REVISION
    assert m.asset_data and m['tm_asset_id']
assert sha(source)==receipt['sha256']
(out/'preview-verification.json').write_text(json.dumps(dict(revision=REVISION,source_sha256=receipt['sha256'],source_library_unchanged=True,checks=checks,renders=rendered,rail_zero_runtime_matches_background=True,game_visibility='Unconfirmed; previous map load cycle only'),indent=2))
print('SHOOTMANIA_REVIEW_VERIFIED',len(checks))
