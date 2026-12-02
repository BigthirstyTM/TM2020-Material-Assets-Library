"""Publish the optional extension after the active material release is verified."""
import argparse,datetime,hashlib,json,msvcrt,re,shutil,subprocess,sys,time,urllib.request
from pathlib import Path
from studio_lights_site import section
from check_private_bytes import check

p=argparse.ArgumentParser()
for key in ('workspace','state','blender','git','hdris','material-extension'):p.add_argument('--'+key,type=Path,required=True)
a=p.parse_args();base=a.workspace.resolve();out=a.state.resolve();plan=json.loads((out/'plan.json').read_text());gh=base/'.tools/gh/bin/gh.exe';source=Path(__file__).resolve().parents[1]
guard=(out/'publication.lock').open('a+b');guard.write(b'0');guard.flush();guard.seek(0);msvcrt.locking(guard.fileno(),msvcrt.LK_NBLCK,1)
def allowed():
    for path in (out/'PAUSED-BY-USER.json',base/'build/library-hygiene/PAUSED-BY-USER.json',base/'build/library-hygiene/remote/release/PAUSED-BY-USER.json'):
        assert not path.exists(),'Paused by user'
def save(phase,**kwargs):
    (out/'publication-status.json').write_text(json.dumps(dict(pid=__import__('os').getpid(),phase=phase,updated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),**kwargs),indent=2),encoding='utf-8')
def command(*args):
    allowed();return subprocess.check_output([str(gh),*map(str,args)],text=True,encoding='utf-8',stderr=subprocess.STDOUT)
def api(path):return json.loads(command('api',path))
def git(*args):
    allowed();return subprocess.check_output([str(a.git),'-C',str(out/'pages-checkout'),*map(str,args)],text=True,encoding='utf-8',stderr=subprocess.STDOUT)
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'TM2020-Studio-Lights-Verification'}),timeout=90) as response:return response.read()
def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
try:
    assert json.loads((out/'local-verification.json').read_text())['phase']=='complete'
    archive=out/'assets'/plan['extension_name'];assert sha(archive)==plan['sha256'];check(archive)
    save('waiting-for-material-publication')
    receipt=base/'build/library-hygiene/remote/release/independent-final-verification.json'
    while not receipt.exists():
        allowed();status=json.loads((base/'build/library-hygiene/remote/pipeline-status.json').read_text())
        assert status['phase']!='failed',status
        time.sleep(10)
    assert json.loads(receipt.read_text())['phase']=='complete'
    save('uploading-extension')
    records=api('repos/'+plan['repo']+'/releases?per_page=100&fresh='+str(time.time_ns()));release=next((r for r in records if r['tag_name']==plan['tag']),None)
    if release is None:
        command('release','create',plan['tag'],'--repo',plan['repo'],'--target','main','--draft','--latest=false','--title','Trackmania 2020 - Studio Lights | Blender 5.3 Extension','--notes-file',out/'release-notes.md')
        for attempt in range(6):
            release=next((r for r in api('repos/'+plan['repo']+'/releases?per_page=100&fresh='+str(time.time_ns())) if r['tag_name']==plan['tag']),None)
            if release:break
            time.sleep(2)
        assert release,'New draft not visible yet; resume without creating another'
    assets=api(f"repos/{plan['repo']}/releases/{release['id']}/assets?per_page=100")
    assert all(r['name']==archive.name for r in assets),'Unrelated assets on Studio Lights release'
    found=next((r for r in assets if r['name']==archive.name),None)
    if not found or found.get('digest')!='sha256:'+plan['sha256']:
        command('release','upload',plan['tag'],archive,'--repo',plan['repo'],'--clobber')
    found=next(r for r in api(f"repos/{plan['repo']}/releases/{release['id']}/assets") if r['name']==archive.name)
    assert found['state']=='uploaded' and found['size']==plan['bytes'] and found['digest']=='sha256:'+plan['sha256']
    command('release','edit',plan['tag'],'--repo',plan['repo'],'--draft=false','--latest=false','--notes-file',out/'release-notes.md')
    save('publishing-installation-page')
    checkout=out/'pages-checkout'
    if not (checkout/'.git').exists():
        subprocess.run([str(a.git),'clone','--single-branch','--branch','remote-library','https://github.com/'+plan['repo']+'.git',str(checkout)],check=True,stdout=subprocess.DEVNULL)
    else:git('pull','--ff-only','origin','remote-library')
    for key in ('user.name','user.email'):
        value=subprocess.check_output([str(a.git),'-C',str(source),'config',key],text=True,encoding='utf-8').strip();git('config',key,value)
    index=checkout/'index.html';before=index.read_text(encoding='utf-8');material_repository=(checkout/'extensions/index.json').read_bytes()
    install_before=re.search(r'<a id="install".*?</a>',before).group()
    changed,count=re.subn(r'<section id="viewport-hdris".*?</section>',lambda _:section(plan['pages_url']),before,count=1,flags=re.S);assert count==1
    old="document.getElementById('install').addEventListener('dragstart',function(e){const u=this.href;e.dataTransfer.setData('text/uri-list',u);e.dataTransfer.setData('text/plain',u);e.dataTransfer.effectAllowed='copy';});"
    new="document.querySelectorAll('a[draggable=\"true\"]').forEach(function(button){button.addEventListener('dragstart',function(e){const u=this.href;e.dataTransfer.setData('text/uri-list',u);e.dataTransfer.setData('text/plain',u);e.dataTransfer.effectAllowed='copy';});});"
    changed=changed.replace(old,new);assert new in changed
    assert re.search(r'<a id="install".*?</a>',changed).group()==install_before
    assert (checkout/'extensions/index.json').read_bytes()==material_repository
    index.write_text(changed,encoding='utf-8');shutil.copytree(out/'site/studio-lights',checkout/'studio-lights',dirs_exist_ok=True)
    check(index);check(checkout/'studio-lights/index.json');check(checkout/'studio-lights/preview.png')
    from install_site_layout import organize
    organize(checkout)
    git('add','--','index.html','studio-lights','materials-toolbox')
    if git('diff','--cached','--name-only').strip():git('commit','-m','Add optional Studio Lights extension drag and drop installation')
    git('push','origin','remote-library')
    save('waiting-for-pages')
    for attempt in range(60):
        allowed()
        try:
            if get(plan['pages_url']+'index.html?studio='+str(time.time_ns()))==index.read_bytes() and get(plan['repository_url']+'?studio='+str(time.time_ns()))==(checkout/'studio-lights/index.json').read_bytes():break
        except Exception:pass
        time.sleep(10)
    else:raise RuntimeError('Studio Lights page did not appear')
    assert get(plan['pages_url']+'studio-lights/preview.png')==(checkout/'studio-lights/preview.png').read_bytes()
    assert get(plan['pages_url']+'extensions/index.json')==material_repository
    save('public-native-install-test')
    public=out/'public-validation';public.mkdir(exist_ok=True)
    for name in ('plan.json','hdri-manifest.json'):shutil.copy2(out/name,public/name)
    with (out/'public-verification.log').open('w',encoding='utf-8') as log:
        subprocess.run([sys.executable,str(source/'tools/verify_studio_lights_extension.py'),'--public','--state',str(public),'--blender',str(a.blender),'--hdris',str(a.hdris),'--material-extension',str(a.material_extension)],check=True,stdout=log,stderr=subprocess.STDOUT)
    assert json.loads((public/'local-verification.json').read_text())['phase']=='complete'
    proof=dict(phase='complete',extension_sha256=plan['sha256'],extension_bytes=plan['bytes'],release_url='https://github.com/'+plan['repo']+'/releases/tag/'+plan['tag'],pages_url=plan['pages_url'],repository_url=plan['repository_url'],drag_url=plan['drag_url'],public_native_install_repair_restart_verified=True,materials_extension_button_and_repository_unchanged=True,preview_public_bytes_verified=True,interactive_drag_drop_tested=False,completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    (out/'completion.json').write_text(json.dumps(proof,indent=2),encoding='utf-8');save('complete');print('STUDIO_LIGHTS_EXTENSION_PUBLICLY_VERIFIED',flush=True)
except Exception as error:save('failed',error=repr(error));raise
