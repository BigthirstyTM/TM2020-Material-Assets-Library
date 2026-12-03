"""Independently verify a published Toolbox release and its installed bytes."""
import argparse,hashlib,json,os,re,subprocess,sys,time,urllib.request,zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,required=True);p.add_argument('--state',type=Path,required=True);p.add_argument('--blender',required=True);p.add_argument('--dependencies',type=Path,required=True)
a=p.parse_args();root=a.workspace.resolve();out=a.state.resolve();plan=json.loads((out/'publication-plan.json').read_text(encoding='utf-8'))
assert json.loads((out/'completion.json').read_text(encoding='utf-8'))['phase']=='complete'
release=json.loads(subprocess.check_output([str(root/'.tools/gh/bin/gh.exe'),'api','repos/'+plan['repo']+'/releases/tags/'+plan['tag']],text=True,encoding='utf-8'))
assert not release['draft'] and len(release['assets'])==1
asset=release['assets'][0];assert asset['digest']=='sha256:'+plan['sha256'] and asset['size']==plan['bytes']
def fetch(name):
 url=plan['pages_url']+name+'?verify='+str(time.time_ns())
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Toolbox-Independent-Verification'}),timeout=60) as response:return response.read()
checkout=out/'pages-checkout'
paths=['index.html','extensions/index.json','studio-lights/index.json','materials-toolbox/index.json','materials-toolbox/index.html','materials-toolbox/brush-mask-preview.png','materials-toolbox/brush-mask-examples.png','materials-toolbox/animation-comparison.gif']
public={}
for name in paths:
 data=fetch(name);assert data==(checkout/name).read_bytes(),name
 public[name]=hashlib.sha256(data).hexdigest()
repo=json.loads(fetch('materials-toolbox/index.json'));entry=repo['data'][0]
version=plan['tag'].removeprefix('materials-toolbox-v')
assert entry['version']==version and entry['archive_hash']=='sha256:'+plan['sha256'] and entry['archive_url']==plan['archive_url']
page=fetch('materials-toolbox/index.html').decode('utf-8')
for text in ['id="material-settings"','Version '+version,'not a fixed per-material colour override','id="material-animation-preview"','id="foliage-examples"']:
 assert text in page,text
profile=out/('public-native-test-'+plan['tag']);installed=profile/'repository/materials_toolbox'
with zipfile.ZipFile(root/plan['archive']) as z:
 for name in z.namelist():assert (installed/name).read_bytes()==z.read(name),name
 count=len(z.namelist())
# Repeat public-install restart with the normal installed Blendermania Python
# dependencies, avoiding optional importer warnings in an isolated profile.
script=profile/'independent_restart.py';original=profile/'check_restart.py'
script.write_text('import sys\nsys.path.insert(0,'+repr(str(a.dependencies.resolve()))+')\nexec(compile(open('+repr(str(original))+',encoding="utf-8").read(),'+repr(str(original))+',"exec"))\n',encoding='utf-8')
env=os.environ.copy()
for key,folder in [('BLENDER_USER_CONFIG','config'),('BLENDER_USER_EXTENSIONS','extensions'),('BLENDER_USER_DATAFILES','datafiles'),('BLENDER_USER_SCRIPTS','scripts')]:env[key]=str(profile/folder)
with (profile/'independent-restart.log').open('w',encoding='utf-8') as log:subprocess.run([a.blender,'-b','-t','2','--online-mode','--python-exit-code','1','--python',str(script)],env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
log=(profile/'independent-restart.log').read_text(encoding='utf-8')
for marker in ['MATERIALS_TOOLBOX_NATIVE_PUBLIC_TEST_PASSED','PUBLIC_SHARED_ANIMATION_CLOCK_PASSED','PUBLIC_ALL_86_MASK_SETTINGS_PASSED']:assert marker in log,marker
assert 'ModuleNotFoundError' not in log and 'Traceback' not in log
master=Path.home()/'Documents/Trackmania/Items/_BlenderAssets/Trackmania2020_assets.blend'
master_sha=hashlib.sha256(master.read_bytes()).hexdigest();assert master_sha=='7a7544948fbe45b8c66492e1416484e9d9e018ce66c54baaaabfdce74ad85b65'
for path in ['build/library-hygiene/offline/PAUSED-BY-USER.json','build/library-hygiene/offline/publication/PAUSED-BY-USER.json']:assert (root/path).is_file()
receipt=dict(passed=True,version=version,release_sha256=plan['sha256'],release_bytes=plan['bytes'],public_files=public,installed_zip_files_exact=count,native_public_restart=True,all_86_public_mask_controls=True,foliage_and_animation_passed=True,master_sha256=master_sha,offline_deferred=True,game_tested=False)
(out/'independent-final-verification.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(json.dumps(receipt))
