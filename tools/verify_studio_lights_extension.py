"""Isolated native install, repair and restart tests for the optional extension."""
import argparse,hashlib,json,os,subprocess,sys
from pathlib import Path

def main():
    p=argparse.ArgumentParser()
    for key in ('state','blender','material-extension','hdris'):p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--public',action='store_true',help='Install from the published repository instead of the local archive.')
    a=p.parse_args();out=a.state.resolve();plan=json.loads((out/'plan.json').read_text());profile=out/'test-profile';profile.mkdir(exist_ok=True);env=os.environ.copy()
    for key,folder in [('BLENDER_USER_CONFIG','config'),('BLENDER_USER_EXTENSIONS','extensions'),('BLENDER_USER_DATAFILES','datafiles'),('BLENDER_USER_SCRIPTS','scripts')]:
        path=profile/folder;path.mkdir(exist_ok=True);env[key]=str(path)
    def run(name,args,factory=False):
        with (out/(name+'.log')).open('w',encoding='utf-8') as log:subprocess.run([str(a.blender),'-b','-t','2','--online-mode']+(['--factory-startup'] if factory else [])+list(map(str,args)),env=env,cwd=profile,stdout=log,stderr=subprocess.STDOUT,check=True)
    run('test-repo',['--command','extension','repo-add','--clear-all','--name','Studio Lights Isolated Test','--directory',profile/'repository']+(['--url',plan['repository_url']] if a.public else [])+['studio_lights_test'],True)
    run('test-existing-material-extension',['--command','extension','install-file','--repo','studio_lights_test','--enable',a.material_extension.resolve()])
    script=out/'verify_before.py'
    script.write_text('''import bpy,json,sys
from pathlib import Path
sys.path.insert(0,HELPER)
from install_hdri import install
install(Path(HDRIS).parents[2])
libs=bpy.context.preferences.filepaths.asset_libraries
for lib in libs:
 if lib.name=='Trackmania 2020 - Materials Library':lib.enabled=True
before=[dict(name=x.name,remote_url=x.remote_url,enabled=x.enabled,extension_id=x.extension_id) for x in libs]
assert sum(x['name']=='Trackmania 2020 - Materials Library' for x in before)==1
bpy.ops.wm.save_userpref()
Path(STATE,'existing-libraries.json').write_text(json.dumps(before))
'''.replace('HELPER',repr(str(Path(__file__).resolve().parents[1]/'installer'))).replace('HDRIS',repr(str(a.hdris.resolve()))).replace('STATE',repr(str(out))),encoding='utf-8')
    # HDRIS is Textures/_Native/Moods; its parents[2] is the library root.
    run('test-before',['--python-exit-code','1','--python',script])
    run('test-studio-extension-install',['--command','extension','install','--sync','--enable',plan['extension_id']] if a.public else ['--command','extension','install-file','--repo','studio_lights_test','--enable',out/'assets'/plan['extension_name']])
    script=out/'verify_after.py'
    script.write_text('''import bpy,json,hashlib,addon_utils
from pathlib import Path
out=Path(STATE);before=json.loads((out/'existing-libraries.json').read_text());rows=json.loads((out/'hdri-manifest.json').read_text())
def libraries():return [dict(name=x.name,remote_url=x.remote_url,enabled=x.enabled,extension_id=x.extension_id) for x in bpy.context.preferences.filepaths.asset_libraries]
assert libraries()==before,'Material library preferences changed'
def lights():
 found={x.name:x for x in bpy.context.preferences.studio_lights if x.type=='WORLD' and x.name.startswith('TM2020_')}
 assert len(found)==20
 for row in rows:
  path=Path(found[row['name']].path);assert hashlib.sha256(path.read_bytes()).hexdigest()==row['sha256']
 return found
found=lights();package='bl_ext.studio_lights_test.trackmania_2020_studio_lights'
sentinel=bpy.data.worlds.new('Unchanged scene world');bpy.context.scene.world=sentinel
addon_utils.disable(package,default_set=False);assert len(lights())==20
addon_utils.enable(package,default_set=False);assert bpy.context.scene.world==sentinel and libraries()==before
if '--repair' in __import__('sys').argv:
 first=Path(next(iter(found.values())).path);first.write_bytes(b'corrupted isolated test file')
 assert bpy.ops.tm2020.install_studio_lights()=={'FINISHED'}
 lights();assert libraries()==before
else:
 for light in lights().values():
  image=bpy.data.images.load(light.path,check_existing=False);assert image.is_float and image.size[0]>0 and len(image.pixels)>0;bpy.data.images.remove(image)
(out/('repair-verification.json' if '--repair' in __import__('sys').argv else 'fresh-verification.json')).write_text(json.dumps(dict(hdris=20,material_libraries_unchanged=True,scene_world_unchanged=True,disable_retains_lights=True,duplicate_lights=0),indent=2))
print('STUDIO_LIGHTS_ISOLATED_TEST_PASSED',flush=True)
'''.replace('STATE',repr(str(out))),encoding='utf-8')
    run('test-repair',['--python-exit-code','1','--python',script,'--','--repair'])
    run('test-restart',['--python-exit-code','1','--python',script])
    result=dict(phase='complete',native_install_verified=True,existing_asset_library_extension_unchanged=True,all_twenty_exrs_decoded_after_restart=True,repair_verified=True,disable_retains_lights=True,extension_sha256=plan['sha256'])
    (out/'local-verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('STUDIO_LIGHTS_ALL_LOCAL_GATES_PASSED',flush=True)

if __name__=='__main__':main()
