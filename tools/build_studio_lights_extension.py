"""Build a separate optional Studio Lights add-on; never change the material extension."""
import argparse,hashlib,json,os,shutil,subprocess,sys,urllib.parse,tomllib
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE_URL='https://bigthirstytm.github.io/TM2020-Material-Assets-Library/'
REPOSITORY='BigthirstyTM/TM2020-Material-Assets-Library'
ID='trackmania_2020_studio_lights'

def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def main():
    p=argparse.ArgumentParser()
    for key in ('blender','hdris','output','preview'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();version=tomllib.loads((ROOT/'studio_lights_extension/blender_manifest.toml').read_text(encoding='utf-8'))['version'];tag='studio-lights-extension-v'+version;out=a.output.resolve();package=out/'package';assets=out/'assets';site=out/'site/studio-lights'
    for folder in (package,assets,site):folder.mkdir(parents=True,exist_ok=True)
    for name in ('__init__.py','blender_manifest.toml'):shutil.copy2(ROOT/'studio_lights_extension'/name,package/name)
    shutil.copy2(ROOT/'installer/install_hdri.py',package/'install_hdri.py')
    shutil.copy2(ROOT/'LICENSE-CODE',package/'LICENSE-CODE')
    (package/'GAME-ASSET-RIGHTS.txt').write_text('The native Trackmania environment data and derived lighting EXRs remain the property of Ubisoft/Nadeo and their respective owners. They are not MIT or CC0 assets. The MIT license applies to the installer code only.\n',encoding='utf-8')
    (package/'README.md').write_text('# Trackmania 2020 - Studio Lights\n\nInstall this optional add-on extension in Blender 5.3+. Enabling it copies the 20 bundled EXRs into Blender Studio Lights. In Material Preview, disable Scene World and choose a TM2020 light. Updating/enabling the extension installs changed EXRs. Its preferences provide an Install or repair button. Existing materials, World assets and the remote material extension are unaffected. Disabling the extension retains the installed lights; remove individual lights through Preferences > Lights > HDRIs.\n',encoding='utf-8')
    rows=[]
    for source in sorted(a.hdris.glob('*/*.exr')):
        name='TM2020_'+source.parent.name+'_'+source.name;target=package/'HDRIs'/name;target.parent.mkdir(exist_ok=True)
        if not target.exists():
            try:os.link(source,target)
            except OSError:shutil.copy2(source,target)
        assert sha(source)==sha(target)
        rows.append(dict(name=name,sha256=sha(source),bytes=source.stat().st_size))
    assert len(rows)==20
    (out/'hdri-manifest.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
    def run(name,args):
        with (out/(name+'.log')).open('w',encoding='utf-8') as log:subprocess.run([str(a.blender),'-b','--factory-startup','-t','2','--command',*map(str,args)],stdout=log,stderr=subprocess.STDOUT,check=True)
    run('build', ['extension','build','--source-dir',package,'--output-dir',assets])
    archive=assets/(ID+'-'+version+'.zip');assert archive.is_file()
    temporary=out/'repository';temporary.mkdir(exist_ok=True);target=temporary/archive.name
    if not target.exists():os.link(archive,target)
    run('server-generate',['extension','server-generate','--repo-dir',temporary])
    index=json.loads((temporary/'index.json').read_text(encoding='utf-8'));assert len(index['data'])==1
    item=index['data'][0];assert item['id']==ID and item['type']=='add-on'
    url='https://github.com/'+REPOSITORY+'/releases/download/'+tag+'/'+archive.name
    item['archive_url']=url
    (site/'index.json').write_text(json.dumps(index,indent=2),encoding='utf-8');shutil.copy2(a.preview,site/'preview.png')
    repository_url=BASE_URL+'studio-lights/index.json'
    drag=url+'?'+urllib.parse.urlencode(dict(repository=repository_url,blender_version_min='5.3.0'))
    plan=dict(repo=REPOSITORY,tag=tag,extension_id=ID,version=version,extension_name=archive.name,sha256=sha(archive),bytes=archive.stat().st_size,exr_bytes=sum(r['bytes'] for r in rows),hdris=rows,repository_url=repository_url,archive_url=url,drag_url=drag,pages_url=BASE_URL)
    (out/'plan.json').write_text(json.dumps(plan,indent=2),encoding='utf-8')
    (out/'release-notes.md').write_text('# Trackmania 2020 - Studio Lights\n\nOptional add-on extension for Blender 5.3 and newer. Drag the Studio Lights button from '+BASE_URL+' into Blender and confirm installation/enabling. It installs all 20 mood EXRs into the Material Preview lighting menu. The existing Materials Library extension is unchanged and remains separately installable.\n\nCompressed download: '+f"{plan['bytes']:,}"+' bytes. EXR sizes are listed in the bundled manifest. The extension keeps its bundled EXRs and copies them to Studio Lights, so allow space for both copies (twice the EXR total in plan.json). Updates replace changed lights when the extension is enabled. Use its preferences to repair the installation. Disabling retains the installed lights.\n',encoding='utf-8')
    print('STUDIO_LIGHTS_EXTENSION_BUILT',plan['bytes'],flush=True)

if __name__=='__main__':main()
