"""Restore the approved soft A studio for the fourteen DecoHill previews only."""
import argparse, json, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_shader_fidelity import identity, graph, sha
from apply_concrete_shaders import pixels, png, badge_mask
from thumbnail_lighting import without_studio_reflections

p = argparse.ArgumentParser()
p.add_argument('--library', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
source = a.library.resolve() / 'Trackmania2020_assets.blend'
out = a.output.resolve(); out.mkdir(parents=True, exist_ok=True)
renders = out / 'previews'; renders.mkdir(exist_ok=True)
revision = '2026.12.11-decohill-soft-icons-1'
source_hash = sha(source)
bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
assets = {x.bl_rna.identifier + ':' + x.name: x for c in [bpy.data.materials, bpy.data.worlds, bpy.data.node_groups] for x in c if x.asset_data}
baseline = {k: dict(identity=identity(x), graph=graph(x), badges=x.get('tm_asset_effect_badges', '')) for k, x in assets.items()}
(out / 'baseline.json').write_text(json.dumps(baseline))
targets = sorted(m.name for m in bpy.data.materials if m.asset_data and m.get('tm_deco_alpha_revision') == '2026.12.11-native-decohill-alpha-1')
assert len(targets) == 14, targets
for im in bpy.data.images:
    if im.source == 'FILE' and im.filepath:
        im.filepath = bpy.path.abspath(im.filepath)
original = {prop: set(getattr(bpy.data, prop)) for prop in ['objects', 'scenes', 'meshes', 'cameras', 'lights', 'worlds', 'node_groups', 'images']}
old_scene = bpy.context.window.scene
scene = bpy.data.scenes.new('Approved thumbnail studio'); bpy.context.window.scene = scene
scene.render.engine = 'CYCLES'; scene.cycles.samples = 16; scene.cycles.seed = 31
scene.cycles.transparent_max_bounces = 16
scene.render.threads_mode = 'FIXED'; scene.render.threads = 2
scene.render.resolution_x = scene.render.resolution_y = 256
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Medium High Contrast'
scene.view_settings.exposure = -.1; scene.render.film_transparent = False
without_studio_reflections(scene)
world = bpy.data.worlds.new('Neutral thumbnail studio'); world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (.3, .3, .3, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = .65; scene.world = world
def aim(ob): ob.rotation_euler = (-ob.location).to_track_quat('-Z', 'Y').to_euler()
for loc, size, energy in [((-20, -25, 42), 38, 22000), ((22, 12, 26), 30, 8000)]:
    bpy.ops.object.light_add(type='AREA', location=loc)
    light = bpy.context.object; light.data.size = size; light.data.energy = energy; aim(light)
bpy.ops.mesh.primitive_plane_add(size=27); panel = bpy.context.object
panel.data.uv_layers[0].name = 'BaseMaterial'
bpy.ops.object.camera_add(location=(0, -7, 43)); cam = bpy.context.object
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 30; aim(cam); scene.camera = cam
changes = []
for name in targets:
    m = bpy.data.materials[name]; old = pixels(m); mask = badge_mask(m)
    panel.data.materials.clear(); panel.data.materials.append(m)
    path = renders / (m['tm_asset_id'] + '.png'); scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    with bpy.context.temp_override(id=m): bpy.ops.ed.lib_id_load_custom_preview(filepath=str(path))
    fresh = pixels(m); fresh[mask] = old[mask]
    m.preview.image_pixels = np.ascontiguousarray(fresh[::-1]).view(np.uint32).reshape(-1).view(np.int32).tolist()
    png(path, fresh); assert np.array_equal(pixels(m)[mask], old[mask])
    m['tm_asset_preview_style'] = 'A: approved soft neutral studio; direct studio-lamp reflections removed from thumbnail only.'
    m['tm_thumbnail_style_revision'] = revision
    changes.append(dict(name=name, id=m['tm_asset_id'], style='A'))
    print('SOFT_ICON_RENDERED', name, flush=True)
bpy.context.window.scene = old_scene
for prop in ['objects', 'scenes', 'meshes', 'cameras', 'lights', 'worlds', 'node_groups', 'images']:
    coll = getattr(bpy.data, prop)
    for x in list(coll):
        if x not in original[prop]: coll.remove(x, do_unlink=True)
for key, x in assets.items():
    assert graph(x) == baseline[key]['graph'], key
    old = baseline[key]['identity'].copy(); now = identity(x)
    if x.name in targets: old.pop('icon'); now.pop('icon')
    assert old == now, key
assert sha(source) == source_hash
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out / source.name), compress=True, relative_remap=False)
report = dict(revision=revision, source_sha256=source_hash, staged_sha256=sha(out / source.name), targets=targets, changes=changes, counts={'A':14,'B':0,'C':0}, preserved=[x.name for x in assets.values() if x.name not in targets])
(out / 'build-report.json').write_text(json.dumps(report, indent=2))
print('DECOHILL_SOFT_ICONS_READY', flush=True)
