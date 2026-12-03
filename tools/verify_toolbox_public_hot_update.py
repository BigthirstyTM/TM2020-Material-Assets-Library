"""Exercise a real public updater download in one Blender PID."""
import argparse,importlib,json,sys,time,os,traceback
from pathlib import Path
import bpy
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--from-version',default='0.3.9');p.add_argument('--to-version',default='0.4.0');a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.output=a.output.resolve();a.output.mkdir(parents=True,exist_ok=True)
name='bl_ext.toolbox_test.materials_toolbox';package=importlib.import_module(name);u=package.updater;assert u.installed_version()==a.from_version
pid=os.getpid();original_module=package
assert u.request_check()
deadline=time.monotonic()+45
while time.monotonic()<deadline:
 u.drain()
 if u.STATE['phase']!='checking':break
 time.sleep(.05)
assert u.STATE['phase']=='ready',u.STATE
entry=u.STATE['entry'];assert entry['version']==a.to_version
assert u.MTB_OT_install_update.poll(bpy.context)
# Download uses the same worker and verification as the button. Inspect the
# completed event here, then execute the native install on this main thread.
assert u.request_download();deadline=time.monotonic()+120;download=None
while time.monotonic()<deadline:
 try:
  kind,value=u._events.get_nowait()
  if kind=='error':raise RuntimeError(value)
  if kind=='download':download=value;break
 except u.queue.Empty:time.sleep(.05)
assert download,'Public update download timed out'
path,entry=download
try:new=u.install_verified(path,entry)
finally:u.shutil.rmtree(path.parent,ignore_errors=True)
assert os.getpid()==pid and new is not original_module and new.updater.installed_version()==a.to_version
assert new.updater.STATE['phase']=='current'
# A low system uptime must still schedule the very first automatic check.
new_u=new.updater;calls=[];real_check=new_u.request_check;real_monotonic=new_u.time.monotonic
try:
 bpy.context.preferences.addons[name].preferences.auto_check=True
 new_u._last_check=0.;new_u.time.monotonic=lambda:1.;new_u.request_check=lambda:calls.append(True)
 new_u.tick();assert calls==[True]
finally:new_u.time.monotonic=real_monotonic;new_u.request_check=real_check
receipt=dict(passed=True,public_listing_detected_new_version=True,update_button_poll=True,public_download_sha_verified=True,native_public_update_same_process=True,old_version=a.from_version,new_version=a.to_version,no_restart=True,first_check_with_low_system_uptime=True)
(a.output/'verification.json').write_text(json.dumps(receipt,indent=2));print('PUBLIC_REAL_HOT_UPDATE_PASSED',json.dumps(receipt))
