"""Stage catalog-only corrections; never modify the installed library."""
import argparse,copy,hashlib,json,shutil,sys
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from remote_materials_contract import contract,fingerprint
from build_remote_pilot import trees

p=argparse.ArgumentParser()
for name in ('source','output','fixes'):p.add_argument('--'+name,type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
out=a.output;out.mkdir(parents=True,exist_ok=True)
(out/'contracts').mkdir(exist_ok=True);(out/'host/materials').mkdir(parents=True,exist_ok=True)
build=read(a.source/'build-report.json');fixes={r['name']:r for r in read(a.fixes)}
paths={r['path'] for r in build['materials'] if r['name'] in fixes};checks=[]
for r in build['materials']+build['worlds']:shutil.copy2(a.source/r['contract_path'],out/r['contract_path'])
for filename in ('metadata.json','host/blender_assets.cats.txt'):shutil.copy2(a.source/filename,out/filename)
for bundle in build['bundles']:
    path=bundle['path'];dest=out/'host'/path
    if path not in paths:
        shutil.copy2(a.source/'host'/path,dest);continue
    bpy.ops.wm.open_mainfile(filepath=str(a.source/'host'/path),load_ui=False)
    members=[bpy.data.materials[r['name']] for r in build['materials'] if r['path']==path];signatures={}
    for m in members:
        row=next(r for r in build['materials'] if r['name']==m.name);expected=read(a.source/row['contract_path'])
        if m.name in fixes:
            assert m.asset_data.catalog_id==fixes[m.name]['before']
            m.asset_data.catalog_id=fixes[m.name]['catalog_id']
        hashes={n.image.name:hashlib.sha256(n.image.packed_file.data).hexdigest() if n.image.packed_file else None for t in trees(m.node_tree) for n in t.nodes if n.type=='TEX_IMAGE' and n.image}
        actual=contract(m,hashes);actual['properties']['library_weak_reference']=None
        compare=copy.deepcopy(actual)
        if m.name in fixes:
            compare['identity']['catalog']=expected['identity']['catalog']
            compare['properties']['asset_data']['catalog_id']=expected['properties']['asset_data']['catalog_id']
            checks.append(fixes[m.name])
        assert fingerprint(compare)==fingerprint(expected),('Non-catalog change',m.name)
        row['fingerprint']=fingerprint(actual);signatures[row['id']]=row['fingerprint']
        (out/row['contract_path']).write_text(json.dumps(actual),encoding='utf-8')
    bpy.data.libraries.write(str(dest),set(members),path_remap='NONE',fake_user=True,compress=True)
    bundle.update(sha256=sha(dest),bytes=dest.stat().st_size,fingerprint=fingerprint(signatures))
    for row in build['materials']:
        if row['path']==path:row.update(sha256=bundle['sha256'],bytes=bundle['bytes'])
    print('CATALOG_BUNDLE_WRITTEN',path,flush=True)
manifest=out/'catalog-build.json';manifest.write_text(json.dumps(dict(parent=build['source_sha256'],changes=checks),indent=2),encoding='utf-8')
build.update(source=str(manifest),source_sha256=sha(manifest),revision='2026.12.16-native-catalogs-1',catalog_update=checks,total_bytes=sum(b['bytes'] for b in build['bundles']))
(out/'build-report.json').write_text(json.dumps(build),encoding='utf-8')
assert len(checks)==len(fixes)
print('CATALOG_CORRECTIONS_READY',len(checks),flush=True)
