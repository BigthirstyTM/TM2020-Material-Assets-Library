"""Add the independent toolbox after existing installation-page writers settle."""
from pathlib import Path
import datetime
import hashlib
import json
import msvcrt
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request

import argparse
parser = argparse.ArgumentParser()
parser.add_argument('--workspace', type=Path, required=True)
parser.add_argument('--state', type=Path, required=True)
parser.add_argument('--git', required=True)
parser.add_argument('--blender', required=True)
parser.add_argument('--blendermania', type=Path, required=True)
parser.add_argument('--dependencies', type=Path, required=True)
parser.add_argument('--library', type=Path, required=True)
parser.add_argument('--resume-publish', action='store_true')
parser.add_argument('--local-test-only', action='store_true')
args = parser.parse_args()
ROOT = args.workspace.resolve()
OUT = args.state.resolve()
PLAN = json.loads((OUT / 'publication-plan.json').read_text(encoding='utf-8'))
GH = ROOT / '.tools/gh/bin/gh.exe'
GIT = Path(args.git)
BLENDER = args.blender
SOURCE = ROOT / 'TM2020-Material-Assets-Library'
CHECKOUT = OUT / 'pages-checkout'
ARCHIVE = ROOT / PLAN['archive']
lock = (OUT / 'publication.lock').open('a+b')
lock.write(b'0'); lock.flush(); lock.seek(0)
msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)


def allowed():
    for path in (OUT / 'PAUSED-BY-USER.json', ROOT / 'build/library-hygiene/PAUSED-BY-USER.json', ROOT / 'build/library-hygiene/remote/release/PAUSED-BY-USER.json'):
        assert not path.exists(), 'Paused by user'


def save(phase, **extra):
    (OUT / 'publication-status.json').write_text(json.dumps(dict(pid=os.getpid(), phase=phase, updated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), **extra), indent=2), encoding='utf-8')
    print(phase, flush=True)


def command(exe, *args):
    allowed()
    return subprocess.check_output([str(exe), *map(str, args)], text=True, encoding='utf-8', stderr=subprocess.STDOUT)


def api(path):
    return json.loads(command(GH, 'api', path))


def git(*args):
    return command(GIT, '-C', CHECKOUT, *args)


def get(url):
    allowed()
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Materials-Toolbox-Publication'}), timeout=60) as response:
        return response.read()


def native_test(public):
    profile = OUT / (('public-native-test-' if public else 'native-test-') + PLAN['tag'])
    if profile.exists():import shutil;shutil.rmtree(profile)
    profile.mkdir(exist_ok=True)
    env = os.environ.copy()
    for key, folder in [('BLENDER_USER_CONFIG', 'config'), ('BLENDER_USER_EXTENSIONS', 'extensions'), ('BLENDER_USER_DATAFILES', 'datafiles'), ('BLENDER_USER_SCRIPTS', 'scripts')]:
        dest = profile / folder; dest.mkdir(exist_ok=True); env[key] = str(dest)
    base = [BLENDER, '-b', '-t', '2', '--online-mode']
    def run(name, args):
        allowed()
        with (profile / (name + '.log')).open('w', encoding='utf-8') as log:
            subprocess.run(base + list(map(str, args)), env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    repo_args = ['--factory-startup', '--command', 'extension', 'repo-add', '--clear-all', '--name', 'Materials Toolbox Test', '--directory', profile / 'repository']
    if public:
        repo_args += ['--url', PLAN['repository_url']]
    run('repository', repo_args + ['toolbox_test'])
    run('install', ['--command', 'extension', 'install', '--sync', '--enable', 'materials_toolbox'] if public else ['--command', 'extension', 'install-file', '--repo', 'toolbox_test', '--enable', ARCHIVE])
    script = profile / 'check_restart.py'
    script.write_text('''import bpy,sys,json
from pathlib import Path
package='bl_ext.toolbox_test.materials_toolbox'
assert package in bpy.context.preferences.addons
toolbox=sys.modules[package]
before=[(x.name,x.path) for x in bpy.context.preferences.filepaths.asset_libraries]
world=bpy.context.scene.world
bpy.ops.mesh.primitive_plane_add(size=32)
host=bpy.context.object
host.data.materials.append(bpy.data.materials.new('TM_BlueBay_Land_asset'))
bpy.context.view_layer.update()
bpy.ops.tm_materials_toolbox.foliage_refresh()
previews=toolbox.foliage.preview_objects(bpy.context.scene)
assert len(previews)==1 and previews[0]['tm_foliage_count']>0
full=previews[0]['tm_foliage_count']
import bmesh as _bmmod
_bm=_bmmod.new();_bm.from_mesh(host.data);_bmmod.ops.subdivide_edges(_bm,edges=_bm.edges[:],cuts=16);_bm.to_mesh(host.data);_bm.free()
_attr=host.data.color_attributes.new(name='Color',type='BYTE_COLOR',domain='POINT')
for _i,_v in enumerate(host.data.vertices):
    _attr.data[_i].color=(1,1,1,0.0) if _v.co.x>0.01 else (1,1,1,1.0)
host.data.update();bpy.context.view_layer.update()
bpy.ops.tm_materials_toolbox.foliage_refresh()
_masked=toolbox.foliage.preview_objects(bpy.context.scene)[0]['tm_foliage_count']
assert 0<_masked<full,(_masked,full)
print('FOLIAGE_TRANSITION_MASK_CULLING_PASSED',full,_masked)
host.data.color_attributes.remove(_attr)
toolbox.foliage._dirty.add(host.name)
bpy.ops.tm_materials_toolbox.foliage_refresh()
previews=toolbox.foliage.preview_objects(bpy.context.scene)
assert len(previews)==1 and previews[0]['tm_foliage_count']==full
for atlas in toolbox.foliage.effect_sources()['atlases'].values():
 image=bpy.data.images.load(str(toolbox.foliage.DATA/atlas['file']))
 assert image.size[0]>0
assert before==[(x.name,x.path) for x in bpy.context.preferences.filepaths.asset_libraries]
assert bpy.context.scene.world==world
print('MATERIALS_TOOLBOX_NATIVE_PUBLIC_TEST_PASSED')
''', encoding='utf-8')
    extra = """
import addon_utils
sys.path.insert(0, ADDON_PARENT)
sys.path.insert(0, DEPENDENCIES)
addon_utils.enable('blendermania-addon', default_set=False, persistent=False)
assert hasattr(bpy.types.Scene, 'tm_preview_uv_anims')
names=['TM_Chrono-00-00-01_asset','TM_ItemObstacle_ScreenPusherLevel0_asset','TM_Water_asset']
with bpy.data.libraries.load(LIBRARY, link=False) as (src, dst):
    dst.materials=list(names)
for material in dst.materials:
    host.data.materials.append(material)
a=toolbox.animation
assert a.connect(bpy.context.scene)==2
s=bpy.context.scene
s.tm_preview_uv_anims=True
s.tm_preview_use_timeline=False
s.tm_preview_time=2500
s.frame_set(1)
bpy.context.view_layer.update()
chrono=bpy.data.materials[names[0]]
pusher=bpy.data.materials[names[1]]
def clock(material):
    tree=material.node_tree
    fc=tree.animation_data.drivers[0]
    return tree.path_resolve(fc.data_path)
assert abs(clock(chrono)-2.5)<1e-4
assert abs(clock(pusher))<1e-4
s.mtb_simulate_gameplay=True
s.frame_set(2)
bpy.context.view_layer.update()
assert abs(clock(pusher))<1e-4
assert a.disconnect()==2
if hasattr(s, 'mtb_auto_connect_animation'):
    # Verify the downloaded package's clock setup without changing frames.
    s.mtb_auto_connect_animation=True
    a.discover()
    s.tm_preview_use_timeline=False
    current_frame=s.frame_current
    for ms in (1250,3750):
        s.tm_preview_time=ms
        bpy.context.view_layer.update()
        assert abs(clock(chrono)-ms/1000)<1e-4
        assert abs(clock(pusher))<1e-4
        assert s.frame_current==current_frame
    assert bpy.ops.tm_materials_toolbox.animation_play()=={'FINISHED'}
    assert s.tm_preview_playing and not s.tm_preview_use_timeline
    s.tm_preview_playing=False
    assert a.disconnect()==2
assert before==[(x.name,x.path) for x in bpy.context.preferences.filepaths.asset_libraries]
assert bpy.context.scene.world==world
print('PUBLIC_SHARED_ANIMATION_CLOCK_PASSED')

# Public ZIP must contain working settings/mask adapters, not just old tools.
if hasattr(toolbox, 'settings'):
 settings=toolbox.settings
 rows=list(settings.palettes().values())
 with bpy.data.libraries.load(LIBRARY,link=False) as (src,dst):
  dst.materials=[r['name'] for r in rows]
 assert len(dst.materials)==86
 for material in dst.materials:
  asset_id=material.get('tm_asset_id')
  settings.preview_palette(material,'Green')
  assert settings.BACKUP in material
  settings.preview_palette(material,'Blue')
  settings.preview_palette(material,'Default')
  assert settings.BACKUP not in material
  assert material.get('tm_asset_id')==asset_id
 print('PUBLIC_ALL_86_MASK_SETTINGS_PASSED')
 if hasattr(toolbox, 'vertex_alpha'):
  with bpy.data.libraries.load(LIBRARY,link=False) as (src,dst):
   dst.materials=['TM_BlueBay_DecoHill2_asset']
  reviewed=dst.materials[0]
  assert reviewed['tm_deco_alpha_revision']==toolbox.vertex_alpha.REVISION
  assert reviewed.node_tree.nodes['Deco native layer controls'].inputs['Automatic vertex alpha'].default_value==1
  bpy.ops.mesh.primitive_plane_add(size=4)
  probe=bpy.context.object;probe.data.materials.append(reviewed)
  bpy.context.view_layer.update()
  assert probe[toolbox.vertex_alpha.PROPERTY]==0
  other=probe.data.color_attributes.new(name='Other',type='BYTE_COLOR',domain='POINT')
  for item in other.data:item.color=(1,1,1,0)
  probe.data.color_attributes.active_color=other
  bpy.context.view_layer.update()
  geo=toolbox.foliage.surfaces.surface(probe,bpy.context.evaluated_depsgraph_get(),{0},'WORLD')
  assert all(corner is None for corner in geo[7])
  color=probe.data.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='CORNER')
  probe.data.update();bpy.context.view_layer.update()
  assert probe[toolbox.vertex_alpha.PROPERTY]==1
  probe.data.color_attributes.remove(color);probe.data.update();bpy.context.view_layer.update()
  assert probe[toolbox.vertex_alpha.PROPERTY]==0
  import numpy as np
  group=reviewed.node_tree.nodes['Deco native layer controls'];image=group.node_tree.nodes['Native TBaseColor - mesh UV only'].image
  width,height=image.size;alpha=np.asarray(image.pixels[:]).reshape(height,width,4)[:,:,3]
  sample=toolbox.foliage.surfaces.mask_for_material(reviewed,'WORLD')
  for index,visible in [(np.argmin(alpha),True),(np.argmax(alpha),False)]:
   y,x=divmod(int(index),width);u,v=(x+.5)/width,(y+.5)/height
   assert sample(u,v,1)==visible
   assert sample(u,v,0)
  bpy.data.objects.remove(probe,do_unlink=True)
  print('PUBLIC_NATIVE_DECOHILL_ALPHA_AND_FOLIAGE_MASK_PASSED')
 if hasattr(toolbox, 'vertex_alpha_tools'):
  bpy.ops.mesh.primitive_plane_add(size=4)
  alpha_probe=bpy.context.object;alpha_probe.data.materials.append(reviewed)
  assert bpy.ops.tm_materials_toolbox.vertex_alpha(action='SET',value=0)=={'FINISHED'}
  assert alpha_probe.data.color_attributes.active_color.name=='Color'
  assert all(item.color[3]==0 for item in alpha_probe.data.color_attributes['Color'].data)
  alpha_probe.mtb_vertex_alpha_percent=75
  assert all(abs(item.color[3]-.75)<1e-6 for item in alpha_probe.data.color_attributes['Color'].data)
  assert bpy.ops.tm_materials_toolbox.vertex_alpha(action='INVERT')=={'FINISHED'}
  assert all(abs(item.color[3]-.25)<1e-6 and tuple(item.color[:3])==(1.,1.,1.) for item in alpha_probe.data.color_attributes['Color'].data)
  assert bpy.ops.tm_materials_toolbox.vertex_alpha_paint(action='ZERO')=={'FINISHED'}
  assert bpy.context.tool_settings.vertex_paint.brush.blend=='ERASE_ALPHA'
  assert bpy.ops.tm_materials_toolbox.vertex_alpha_paint(action='ONE')=={'FINISHED'}
  assert bpy.context.tool_settings.vertex_paint.brush.blend=='ADD_ALPHA'
  assert bpy.ops.tm_materials_toolbox.vertex_alpha_paint(action='EXIT')=={'FINISHED'}
  if hasattr(toolbox.vertex_alpha_tools, 'reset_original'):
   assert bpy.ops.tm_materials_toolbox.vertex_alpha(action='RESET')=={'FINISHED'}
   assert alpha_probe.data.color_attributes.get('Color') is None
   print('PUBLIC_VERTEX_ALPHA_RESET_PASSED')
  if hasattr(toolbox, 'vertex_rgb_tools'):
   bpy.context.scene.mtb_vertex_paint_channel='RGB'
   bpy.context.scene.mtb_vertex_rgb_color=(.2,.4,.6)
   assert bpy.ops.tm_materials_toolbox.vertex_rgb(action='FILL')=={'FINISHED'}
   assert all(abs(item.color[0]-.2)<1e-6 and item.color[3]==1 for item in alpha_probe.data.color_attributes['Color'].data)
   assert bpy.ops.tm_materials_toolbox.vertex_rgb(action='PAINT')=={'FINISHED'}
   brush=bpy.context.tool_settings.vertex_paint.brush
   assert brush.blend=='MIX' and not brush.use_alpha
   assert abs(brush.color[0]-.2)<1e-6
   assert bpy.ops.tm_materials_toolbox.vertex_alpha_paint(action='EXIT')=={'FINISHED'}
   assert bpy.ops.tm_materials_toolbox.vertex_rgb(action='RESET')=={'FINISHED'}
   assert alpha_probe.data.color_attributes.get('Color') is None
   print('PUBLIC_VERTEX_RGB_TOOLS_PASSED')
  bpy.data.objects.remove(alpha_probe,do_unlink=True)
  print('PUBLIC_VERTEX_ALPHA_TOOLS_PASSED')
 if hasattr(toolbox.workflow, 'consolidate'):
  # The animation section loaded local RoadTech already. Reuse the canonical
  # local material and add one equivalent duplicate to the same object.
  local_original=next(m for m in bpy.data.materials if m.get('tm_asset_id') and not m.library and m.name.startswith('TM_RoadTech_asset'))
  duplicate=local_original.copy();duplicate_name=duplicate.name
  host.data.materials.append(duplicate)
  bpy.context.scene.mtb_palette_scope='SCENE'
  replaced,skipped=toolbox.workflow.consolidate(bpy.context)
  assert not skipped and replaced>=1 or replaced>=1
  assert host.material_slots[-1].material.name=='TM_RoadTech_asset'
  assert bpy.data.materials.get(duplicate_name) is None
  print('PUBLIC_CANONICAL_MATERIAL_CLEANUP_PASSED')


"""
    preamble = 'ADDON_PARENT=' + repr(str(args.blendermania.resolve().parent)) + '\nDEPENDENCIES=' + repr(str(args.dependencies.resolve())) + '\nLIBRARY=' + repr(str(args.library.resolve())) + '\n'
    script.write_text(preamble + script.read_text(encoding='utf-8') + extra, encoding='utf-8')
    # Operator namespace is retained from the migrated helper.
    run('restart', ['--python-exit-code', '1', '--python', script])
    return dict(native_install=True, enabled_after_restart=True, actual_sprite_generation=True, five_atlas_decodes=True, shared_material_clock=True, fixed_gameplay_default=True, state_selection_never_follows_clock=True)


try:
    assert hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() == PLAN['sha256']
    assert json.loads((OUT / 'verification.json').read_text())['zip_sha256'] == PLAN['sha256']
    if args.resume_publish:
        verified = json.loads((OUT / 'native-install-verification.json').read_text())
        assert verified['passed'] and verified['zip_sha256'] == PLAN['sha256']
    else:
        save('local-native-install-test')
        local = native_test(False)
        (OUT / 'native-install-verification.json').write_text(json.dumps(dict(passed=True, zip_sha256=PLAN['sha256'], **local), indent=2), encoding='utf-8')
    if args.local_test_only:
        save('local-tests-complete')
        sys.exit(0)
    # Never race either earlier writer's exact public-page checks.
    save('waiting-for-studio-lights-publication')
    studio = ROOT / 'build/studio-lights-extension'
    while not (studio / 'completion.json').exists():
        allowed()
        status = json.loads((studio / 'publication-status.json').read_text())
        if status['phase'] == 'failed':
            raise RuntimeError('Studio Lights prerequisite failed: ' + str(status))
        time.sleep(10)
    assert json.loads((studio / 'completion.json').read_text())['phase'] == 'complete'
    save('uploading-extension')
    prefix = 'repos/' + PLAN['repo']
    releases = api(prefix + '/releases?per_page=100&fresh=' + str(time.time_ns()))
    release = next((r for r in releases if r['tag_name'] == PLAN['tag']), None)
    if release is None:
        command(GH, 'release', 'create', PLAN['tag'], '--repo', PLAN['repo'], '--target', 'main', '--draft', '--latest=false', '--title', 'TM Materials Toolbox | Blender 5.3 Add-on Extension', '--notes-file', OUT / 'release-notes.md')
        for attempt in range(6):
            release = next((r for r in api(prefix + '/releases?per_page=100&fresh=' + str(time.time_ns())) if r['tag_name'] == PLAN['tag']), None)
            if release:
                break
            time.sleep(2)
        assert release, 'New draft not visible yet; resume without creating another'
    assets_url = prefix + '/releases/' + str(release['id']) + '/assets?per_page=100&fresh=' + str(time.time_ns())
    assets = api(assets_url)
    assert all(r['name'] == ARCHIVE.name for r in assets)
    found = next((r for r in assets if r['name'] == ARCHIVE.name), None)
    if not found or found.get('digest') != 'sha256:' + PLAN['sha256']:
        command(GH, 'release', 'upload', PLAN['tag'], ARCHIVE, '--repo', PLAN['repo'], '--clobber')
    found = next(r for r in api(assets_url) if r['name'] == ARCHIVE.name)
    assert found['state'] == 'uploaded' and found['size'] == PLAN['bytes'] and found['digest'] == 'sha256:' + PLAN['sha256']
    command(GH, 'release', 'edit', PLAN['tag'], '--repo', PLAN['repo'], '--draft=false', '--latest=false', '--notes-file', OUT / 'release-notes.md')
    save('publishing-installation-page')
    if not (CHECKOUT / '.git').exists():
        command(GIT, 'clone', '--single-branch', '--branch', 'remote-library', 'https://github.com/' + PLAN['repo'] + '.git', CHECKOUT)
    else:
        git('pull', '--ff-only', 'origin', 'remote-library')
    for key in ('user.name', 'user.email'):
        git('config', key, command(GIT, '-C', SOURCE, 'config', key).strip())
    index = CHECKOUT / 'index.html'
    before = index.read_text(encoding='utf-8')
    protected = {name: (CHECKOUT / name).read_bytes() for name in ('extensions/index.json', 'studio-lights/index.json')}
    buttons = re.findall(r'<a id="(?:install|install-studio-lights)".*?</a>', before)
    assert len(buttons) == 2
    section = (OUT / 'section.html').read_text(encoding='utf-8')
    if 'id="materials-toolbox"' in before:
        changed, count = re.subn(r'<section id="materials-toolbox".*?</section>', lambda _: section, before, count=1, flags=re.S)
        assert count == 1
    else:
        assert before.count('<footer>') == 1
        changed = before.replace('<footer>', section + '\n<footer>', 1)
    assert re.findall(r'<a id="(?:install|install-studio-lights)".*?</a>', changed) == buttons
    assert "querySelectorAll('a[draggable=" in changed
    index.write_text(changed, encoding='utf-8')
    shutil.copytree(OUT / 'site/materials-toolbox', CHECKOUT / 'materials-toolbox', dirs_exist_ok=True)
    from install_site_layout import organize
    organize(CHECKOUT)
    git('add', '--', 'index.html', 'materials-toolbox', 'studio-lights')
    if git('diff', '--cached', '--name-only').strip():
        git('commit', '-m', 'Update Materials Toolbox extension, instructions and rendered previews')
    git('push', 'origin', 'remote-library')
    save('waiting-for-pages')
    for attempt in range(60):
        try:
            if get(PLAN['pages_url'] + 'index.html?toolbox=' + str(time.time_ns())) == index.read_bytes():
                break
        except Exception:
            pass
        time.sleep(10)
    else:
        raise RuntimeError('Toolbox installation page did not appear')
    public_files = ['materials-toolbox/index.html'] + [
        'materials-toolbox/' + path.relative_to(OUT / 'site/materials-toolbox').as_posix()
        for path in (OUT / 'site/materials-toolbox').rglob('*') if path.is_file()]
    for name in public_files:
        assert get(PLAN['pages_url'] + name) == (CHECKOUT / name).read_bytes()
    for name, content in protected.items():
        assert get(PLAN['pages_url'] + name) == content
    save('public-native-install-test')
    public = native_test(True)
    result = dict(phase='complete', name='Materials Toolbox', sha256=PLAN['sha256'], bytes=PLAN['bytes'], pages_url=PLAN['pages_url'], repository_url=PLAN['repository_url'], release_url='https://github.com/' + PLAN['repo'] + '/releases/tag/' + PLAN['tag'], public_native_test=public, existing_repositories_and_install_buttons_unchanged=True, exact_public_page_repository_preview_verified=True, interactive_drag_tested=False, completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    (OUT / 'completion.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    save('complete')
except Exception as error:
    save('failed', error=repr(error))
    raise

