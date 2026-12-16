"""Repair the December game refresh icons using the documented family fixtures.

Run in an isolated background Blender. Input bundles are read only; only icon
pixels and thumbnail-style provenance may differ in the staged contracts.
"""
import argparse, ast, copy, hashlib, io, json, math, shutil, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.append('C:/Users/micph/AppData/Roaming/Python/Python313/site-packages')
from PIL import Image
from remote_materials_contract import contract, fingerprint
from build_remote_pilot import trees
from family_thumbnail_material import preview_copy, add_footer
from thumbnail_aspect import aspect_record, fit_panel
from thumbnail_lighting import without_studio_reflections
from terrain_thumbnail_inset import active_diffuse, place_inset

p = argparse.ArgumentParser()
for k in ('source', 'output', 'recipes', 'sprite-directory'):
    p.add_argument('--' + k, type=Path, required=True)
p.add_argument('--targets', type=Path, help='Optional JSON list for a focused correction.')
p.add_argument('--revision', default='2026.12.16-approved-icons-1')
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
repo = Path(__file__).resolve().parents[1]
out = a.output.resolve(); out.mkdir(parents=True, exist_ok=True)
for directory in ('contracts', 'host/materials', 'icons', 'before'):
    (out / directory).mkdir(parents=True, exist_ok=True)
read = lambda path: json.loads(path.read_text(encoding='utf-8'))
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
report = read(a.source / 'build-report.json')
recipes = read(a.recipes)
names = {r['name'] for r in recipes} | {r['name'] for r in report['texture_update']}
preserved = {n for n in names if n.startswith('TM_GreenCoast_Cliff') and n.endswith(('Cliff_asset', 'Cliff2_asset', 'Cliff3_asset', 'Cliff4_asset'))}
names -= preserved
if a.targets:
    selected = set(read(a.targets)); assert selected <= {r['name'] for r in report['materials']}
    names = selected
else:
    assert len(names) == 25
terrain = {r['name']: r for r in read(repo / 'data/terrain-thumbnail-sources.json')['targets'] if r.get('sprites')}
paths = {r['path'] for r in report['materials'] if r['name'] in names}
for r in report['materials'] + report['worlds']:
    shutil.copy2(a.source / r['contract_path'], out / r['contract_path'])
shutil.copy2(a.source / 'host/blender_assets.cats.txt', out / 'host/blender_assets.cats.txt')
shutil.copy2(a.source / 'metadata.json', out / 'metadata.json')
changes = []
for bundle in report['bundles']:
    path = bundle['path']; dest = out / 'host' / path
    if path not in paths:
        shutil.copy2(a.source / 'host' / path, dest)
        continue
    bpy.ops.wm.open_mainfile(filepath=str(a.source / 'host' / path), load_ui=False)
    members = [bpy.data.materials[r['name']] for r in report['materials'] if r['path'] == path]
    targets = [m for m in members if m.name in names]
    scene = bpy.data.scenes.new('Disposable approved icon fixtures'); bpy.context.window.scene = scene
    scene.render.engine = 'CYCLES'; scene.cycles.samples = 16; scene.cycles.seed = 31
    scene.cycles.use_denoising = True; scene.cycles.transparent_max_bounces = 16
    scene.render.threads_mode = 'FIXED'; scene.render.threads = 2
    scene.render.resolution_x = scene.render.resolution_y = 256
    scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = 'PNG'
    world = bpy.data.worlds.new('Disposable neutral studio'); world.use_nodes = True; scene.world = world
    compositor = without_studio_reflections(scene)
    def aim(ob, target=(0, 0, 0)):
        ob.rotation_euler = (Vector(target) - ob.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.object.camera_add(); cam = bpy.context.object; cam.data.type = 'ORTHO'; scene.camera = cam
    lamps = []
    for loc, size, energy in [((-20,-25,42),38,22000), ((22,12,26),30,8000), ((0,-38,12),34,1500)]:
        bpy.ops.object.light_add(type='AREA', location=loc); light = bpy.context.object
        light.data.size = size; light.data.energy = energy; aim(light); lamps.append(light)
    bpy.ops.mesh.primitive_plane_add(size=27); panel = bpy.context.object
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=13); sphere = bpy.context.object
    for face in sphere.data.polygons: face.use_smooth = True
    bpy.ops.mesh.primitive_cube_add(size=2); tile = bpy.context.object; tile.scale=(12,12,11); tile.location.z=-5
    bevel=tile.modifiers.new('Soft edges','BEVEL'); bevel.width=.12; bevel.segments=4
    for ob in (panel, sphere, tile):
        ob.data.uv_layers[0].name='BaseMaterial'; ob.data.uv_layers.new(name='Lightmap')
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,-17.5)); ground=bpy.context.object
    matte=bpy.data.materials.new('Disposable neutral ground'); matte.use_nodes=True
    matte.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.12,.14,.16,1)
    matte.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.85; ground.data.materials.append(matte)
    atlas_images={}
    for f in ast.parse((repo/'tools/apply_thumbnail_styles.py').read_text()).body:
        if isinstance(f,ast.FunctionDef) and f.name in ('image_material','add_cards'):
            exec(compile(ast.Module(body=[f],type_ignores=[]),'<approved sprite fixture>','exec'),globals())
    for m in targets:
        old=np.array(m.preview_ensure().image_pixels[:],dtype=np.int32).view(np.uint8).reshape(128,128,4)[::-1].copy()
        Image.fromarray(old).save(out/'before'/(m.name+'.png'))
        for ob in (panel,sphere,tile): ob.hide_render=True; ob.data.materials.clear()
        style='terrain-C' if m.name in terrain else 'C' if m.get('tm_asset_preview_style','').startswith('C:') else 'soft-A' if 'DecoHill2' in m.name else 'composed-A' if m.name=='TM_WarpSpotLightLogo_asset' else 'A'
        active=tile if style=='terrain-C' else sphere if style=='C' else panel
        active.hide_render=False; ground.hide_render=style not in ('terrain-C','C'); lamps[2].hide_render=style!='terrain-C'
        # Custom spheres use the original visible neutral ground at z=-15.
        # It supplies both the cast shadow and the dark lower reflections.
        ground.location.z=-15 if style=='C' else -17.5
        panel.scale=(1,1,1); panel.location=(0,0,0); cam.data.shift_x=cam.data.shift_y=0
        soft=style=='soft-A'; flat=style=='A'
        preview,groups,fixture=preview_copy(m, flat=flat, zoom=.055 if style=='C' else 1)
        active.data.materials.append(preview)
        scene.compositing_node_group=compositor if soft else None
        scene.cycles.samples=16 if soft else 32 if style in ('C','terrain-C','composed-A') else 8
        scene.view_settings.view_transform='Standard' if flat else 'AgX'
        scene.view_settings.look='AgX - Medium High Contrast' if soft else 'None'
        scene.view_settings.exposure=-.1 if soft else .25 if flat and 'Screen' in m.name else 0
        world.node_tree.nodes['Background'].inputs[0].default_value=(.24,.25,.26,1) if flat and 'Decal' in m.name else (.025,.028,.032,1) if flat else (.3,.3,.3,1)
        world.node_tree.nodes['Background'].inputs[1].default_value=1 if flat else .65
        created=None
        if style=='terrain-C':
            row=copy.deepcopy(terrain[m.name])
            for spr in row['sprites']:
                spr['path']=str(a.sprite_directory/Path(spr['path']).name)
                assert sha(Path(spr['path']))==spr['sha256']
            created=add_cards(preview,row['sprites'],None)
            cam.location=(35,-45,30); aim(cam,(0,0,-3)); cam.data.ortho_scale=60;cam.data.shift_x=-.08;cam.data.shift_y=.04
        elif style=='C':
            cam.location=(29,-39,26); aim(cam);cam.data.ortho_scale=32
        elif soft:
            cam.location=(0,-7,43);aim(cam);cam.data.ortho_scale=30
        else:
            record=aspect_record(m);fixture['aspect']=record
            fit_panel(panel,record,footer=bool(fixture.get('label')))
            cam.location=(0,0,43);aim(cam);cam.data.ortho_scale=27
        render=out/'render-current.png';scene.render.filepath=str(render);bpy.ops.render.render(write_still=True)
        rgba=np.array(Image.open(render).convert('RGBA'))
        if style=='terrain-C':
            image,evidence=active_diffuse(m)
            assert image.packed_file
            source=np.array(Image.open(io.BytesIO(image.packed_file.data)).convert('RGBA'));source[:,:,3]=255
            place_inset(rgba,source);fixture['inset']=evidence
        if fixture.get('label'):add_footer(rgba,fixture['label'])
        reduced=np.rint(rgba.reshape(128,2,128,2,4).astype(np.float32).mean(axis=(1,3))).astype(np.uint8)
        # Exact badge rectangles at the published 128px resolution, no resampling.
        for i in range(len(json.loads(m.get('tm_asset_effect_badges','[]')))):
            x=109-i*18;reduced[3:19,x:x+16]=old[3:19,x:x+16]
        m.preview.image_size=(128,128);m.preview.image_pixels=np.ascontiguousarray(reduced[::-1]).view(np.int32).reshape(-1).tolist()
        Image.fromarray(reduced).save(out/'icons'/(m.name+'.png'))
        if flat:m['tm_asset_preview_style']='A: flat layered-color preview; displayed source/frame proportions preserved.'
        elif style=='composed-A':m['tm_asset_preview_style']='A: composed active material shader with native emission; displayed source proportions preserved.'
        m['tm_thumbnail_style_revision']=a.revision
        active.data.materials.clear();bpy.data.materials.remove(preview)
        for group in reversed(groups):bpy.data.node_groups.remove(group)
        if created:
            ob,mesh,mats=created;bpy.data.objects.remove(ob,do_unlink=True);bpy.data.meshes.remove(mesh)
            for mat in mats:bpy.data.materials.remove(mat)
        changes.append(dict(name=m.name,id=m['tm_asset_id'],style=style,fixture=fixture))
        (out/'progress.json').write_text(json.dumps(dict(done=len(changes),total=len(names),name=m.name)))
        print('APPROVED_ICON',len(changes),m.name,style,flush=True)
    signatures={}
    for m in members:
        row=next(r for r in report['materials'] if r['name']==m.name)
        before=read(a.source/row['contract_path'])
        hashes={n.image.name:hashlib.sha256(n.image.packed_file.data).hexdigest() if n.image.packed_file else None for t in trees(m.node_tree) for n in t.nodes if n.type=='TEX_IMAGE' and n.image}
        data=contract(m,hashes);data['properties']['library_weak_reference']=None
        compare=copy.deepcopy(data);expected=copy.deepcopy(before)
        if m.name in names:
            for d in (compare,expected):
                d['identity'].pop('icon')
                for key in ('tm_asset_preview_style','tm_thumbnail_style_revision'):d['properties']['custom_properties'].pop(key,None)
        if fingerprint(compare)!=fingerprint(expected):
            (out/'mismatch.json').write_text(json.dumps(dict(name=m.name,before=expected,after=compare)),encoding='utf-8')
        assert fingerprint(compare)==fingerprint(expected),('Non-thumbnail change',m.name)
        row['fingerprint']=fingerprint(data);signatures[row['id']]=row['fingerprint']
        (out/row['contract_path']).write_text(json.dumps(data),encoding='utf-8')
    bpy.data.libraries.write(str(dest),set(members),path_remap='NONE',fake_user=True,compress=True)
    bundle.update(sha256=sha(dest),bytes=dest.stat().st_size,fingerprint=fingerprint(signatures))
    for row in report['materials']:
        if row['path']==path:row.update(sha256=bundle['sha256'],bytes=bundle['bytes'])
    print('ICON_BUNDLE_WRITTEN',path,flush=True)
manifest=out/'thumbnail-build.json';manifest.write_text(json.dumps(dict(parent=report['source_sha256'],changes=changes,bundles=report['bundles']),indent=2),encoding='utf-8')
report.update(source=str(manifest),source_sha256=sha(manifest),revision=a.revision,total_bytes=sum(b['bytes'] for b in report['bundles']),thumbnail_update=changes)
(out/'build-report.json').write_text(json.dumps(report),encoding='utf-8')
(out/'verification.json').write_text(json.dumps(dict(materials=882,worlds=20,thumbnail_only_contracts_verified=True,corrected=len(changes),preserved_cliffs=sorted(preserved))),encoding='utf-8')
print('APPROVED_ICONS_READY',len(changes),flush=True)
