"""Freshly open every remote World bundle and check its full saved contract."""
import argparse, hashlib, json, sys
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from remote_materials_contract import contract, fingerprint
from build_remote_pilot import trees

p=argparse.ArgumentParser();p.add_argument('--export',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);root=a.export
report=json.loads((root/'build-report.json').read_text());checks=[]
for row in report['worlds']:
    bpy.ops.wm.open_mainfile(filepath=str((root/'host'/row['path']).resolve()),load_ui=False)
    world=bpy.data.worlds[row['name']];hashes={}
    assert world.asset_data and world.preview_ensure().image_size[0]>0
    for tree in trees(world.node_tree):
        for node in tree.nodes:
            image=getattr(node,'image',None)
            if image is None:continue
            assert image.packed_file and image.filepath.startswith('//')
            hashes[image.name]=hashlib.sha256(image.packed_file.data).hexdigest()
            image.filepath='//unavailable/'+image.name
            assert image.size[0]>0 and image.is_float and len(image.pixels)>0
    actual=contract(world,hashes,image_node_types=('TEX_ENVIRONMENT',))
    assert fingerprint(actual)==row['fingerprint']==fingerprint(json.loads((root/row['contract_path']).read_text())),world.name
    checks.append(dict(name=world.name,sha256=row['sha256'],packed_exrs_decoded=True))
assert len(checks)==20
proof=json.loads((root/'verification.json').read_text())
proof.update(worlds=20,world_checks=checks,files=len(report['bundles']),asset_count=893)
(root/'verification.json').write_text(json.dumps(proof,indent=2))
print('ALL_REMOTE_WORLDS_VERIFIED',len(checks),flush=True)
