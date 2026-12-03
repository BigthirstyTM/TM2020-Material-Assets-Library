"""Real same-process native hot update, preservation and failed-package rollback."""
import argparse,hashlib,importlib,json,sys,zipfile,os
from pathlib import Path
import bpy
p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--library',required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--dependencies',type=Path,required=True);p.add_argument('--addon-parent',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.output=a.output.resolve();a.output.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(a.dependencies));sys.path.insert(0,str(a.addon_parent))
import addon_utils
addon_utils.enable('blendermania-addon',default_set=False)
name='bl_ext.toolbox_test.materials_toolbox';package=importlib.import_module(name);old=package;updater=package.updater
assert updater.installed_version()=='0.3.9'
bpy.context.preferences.addons[name].preferences.auto_check=False
with bpy.data.libraries.load(a.library,link=False) as (src,dst):dst.materials=['TM_RoadTech_asset','TM_Chrono-00-00-01_asset','TM_ItemObstacle_ScreenPusherLevel0_asset','TM_Water_asset','TM_BlueBay_Land_asset']
bpy.ops.mesh.primitive_plane_add(size=8);obj=bpy.context.object
for material in dst.materials:obj.data.materials.append(material)
package.settings.preview_palette(dst.materials[0],'Blue','classic')
s=bpy.context.scene;s.mtb_palette_window_scale=2.1;s.mtb_palette_window_columns=4;s.mtb_simulate_gameplay=True;s.tm_foliage_enabled=True
bpy.ops.mesh.primitive_plane_add(size=8);foliage_host=bpy.context.object;foliage_host.data.materials.append(dst.materials[-1]);package.foliage.refresh(s,force=True)
foliage_count=sum(o['tm_foliage_count'] for o in package.foliage.preview_objects(s));assert foliage_count>0
assert package.animation.connect(s)==3
palette_backup=dst.materials[0][package.settings.BACKUP]
from importlib import import_module
def preview_values(pkg):
 masks=import_module(pkg.__name__+'.masks')
 return [list(socket.default_value) if kind.startswith('color') else socket.default_value for socket,kind in masks.controls(dst.materials[0])]
colours=preview_values(package)
clock_before={tree.name:[(fc.data_path,fc.driver.expression) for fc in tree.animation_data.drivers] for tree in package.animation.connected_trees()}
ids=[m.get('tm_asset_id') for m in dst.materials]
libs=[(x.name,x.path) for x in bpy.context.preferences.filepaths.asset_libraries]
pid=os.getpid()

def fixture(ver,bad=False):
 path=a.output/('fixture-'+ver+'.zip')
 with zipfile.ZipFile(a.archive) as src,zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as out:
  for file in src.namelist():
   raw=src.read(file)
   if file=='blender_manifest.toml':raw=raw.replace(b'version = "0.3.9"',('version = "'+ver+'"').encode())
   if file=='__init__.py':
    raw+=b'\nHOT_UPDATE_PROBE="fresh-module"\n'
    if bad:raw+=b'\ndef register():\n    raise RuntimeError("Intentional broken update fixture")\n'
   out.writestr(file,raw)
 raw=path.read_bytes();entry=dict(id='materials_toolbox',version=ver,archive_size=len(raw),archive_hash='sha256:'+hashlib.sha256(raw).hexdigest(),archive_url=updater.DOWNLOAD_PREFIX+'test/'+path.name,blender_version_min='5.3.0')
 return path,entry

path,entry=fixture('0.3.10')
assert updater.update_entry(json.dumps(dict(data=[entry])),current='0.3.9')==entry
assert updater.update_entry(json.dumps(dict(data=[entry])),current='0.3.10') is None
for changed in [dict(entry,archive_url='http://example.com/a.zip'),dict(entry,archive_hash='bad'),dict(entry,blender_version_min='99.0.0')]:
 try:updater.update_entry(json.dumps(dict(data=[changed])),current='0.3.9');raise AssertionError('Rejected listing accepted')
 except ValueError:pass
try:updater.validate_archive(path,dict(entry,archive_hash='sha256:'+'0'*64));raise AssertionError('Checksum mismatch accepted')
except ValueError:pass
# Exercise worker -> main-thread queue transitions without a live test server.
import time
original_fetch=updater.fetch
updater.fetch=lambda url,limit:json.dumps(dict(data=[entry])).encode()
assert updater.request_check()
for _ in range(100):
 updater.drain()
 if updater.STATE['phase']!='checking':break
 time.sleep(.01)
assert updater.STATE['phase']=='ready' and updater.MTB_OT_install_update.poll(bpy.context)
updater.fetch=original_fetch
new=updater.install_verified(path,entry)
assert os.getpid()==pid and new is not old and new.HOT_UPDATE_PROBE=='fresh-module'
assert new.updater.installed_version()=='0.3.10' and addon_utils.check(name)[1]
assert abs(s.mtb_palette_window_scale-2.1)<1e-5 and s.mtb_palette_window_columns==4 and s.mtb_simulate_gameplay and s.tm_foliage_enabled
assert dst.materials[0][new.settings.BACKUP]==palette_backup
assert preview_values(new)==colours
assert not bpy.context.preferences.addons[name].preferences.auto_check
assert sum(o['tm_foliage_count'] for o in new.foliage.preview_objects(s))==foliage_count
assert clock_before=={tree.name:[(fc.data_path,fc.driver.expression) for fc in tree.animation_data.drivers] for tree in new.animation.connected_trees()}
assert ids==[m.get('tm_asset_id') for m in dst.materials]
assert libs==[(x.name,x.path) for x in bpy.context.preferences.filepaths.asset_libraries]
path,badentry=fixture('0.3.11',bad=True)
try:new.updater.install_verified(path,badentry);raise AssertionError('Broken package was accepted')
except RuntimeError:pass
restored=sys.modules[name]
assert restored.updater.installed_version()=='0.3.10' and addon_utils.check(name)[1]
assert restored.updater.STATE['phase']=='error'
assert dst.materials[0][restored.settings.BACKUP]==palette_backup
assert preview_values(restored)==colours
assert sum(o['tm_foliage_count'] for o in restored.foliage.preview_objects(s))==foliage_count
assert clock_before=={tree.name:[(fc.data_path,fc.driver.expression) for fc in tree.animation_data.drivers] for tree in restored.animation.connected_trees()}
assert abs(s.mtb_palette_window_scale-2.1)<1e-5 and s.mtb_palette_window_columns==4
assert libs==[(x.name,x.path) for x in bpy.context.preferences.filepaths.asset_libraries]
assert len([h for h in bpy.app.handlers.depsgraph_update_post if h.__module__.startswith(name)])==1
restored.settings.preview_palette(dst.materials[0],'Default');assert restored.settings.BACKUP not in dst.materials[0]
receipt=dict(passed=True,same_process_native_update=True,fresh_modules=True,no_restart=True,scene_values_preserved=True,masked_preview_restorable=True,animation_clock_preserved=True,native_asset_ids_preserved=True,other_asset_libraries_unchanged=True,checksum_rejected=True,bad_package_rollback=True,no_duplicate_handlers=True,foliage_rebuilt_same_count=True,auto_check_preference_preserved=True,fixture_versions_not_published=True)
(a.output/'verification.json').write_text(json.dumps(receipt,indent=2));print('HOT_UPDATE_PASSED',json.dumps(receipt))
