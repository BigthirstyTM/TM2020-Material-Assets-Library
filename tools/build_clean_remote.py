"""Rebuild every published bundle from the sanitized master, retaining memberships."""
import argparse, hashlib, json, shutil, sys
from pathlib import Path
import bpy
sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_shader_fidelity import sha
from build_remote_pilot import trees
from remote_materials_contract import contract, fingerprint
from library_hygiene import PRIVATE, clean_packed_paths

p = argparse.ArgumentParser()
for key in ('reference', 'installation', 'output'):
    p.add_argument('--' + key, type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
out = a.output.resolve(); out.mkdir(parents=True, exist_ok=True)
host = out / 'host'; host.mkdir(exist_ok=True)
receipt = json.loads(a.installation.read_text())
source = Path(receipt['installed']); assert sha(source) == receipt['sha256']
report = json.loads((a.reference / 'build-report.json').read_text())
assert len(report['materials']) == 873 and len(report['worlds']) == 20
bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
for group in bpy.data.node_groups:
    if group.asset_data: group.asset_clear()
hashes = {}
for index, bundle in enumerate(report['bundles']):
    members = [r for r in report['materials'] + report['worlds'] if r['path'] == bundle['path']]
    assert members
    blocks = set(); contracts = {}
    for row in members:
        is_world = row in report['worlds']
        block = (bpy.data.worlds if is_world else bpy.data.materials)[row['name']]
        blocks.add(block)
        image_hashes = {}
        for tree in trees(block.node_tree):
            for node in tree.nodes:
                image = getattr(node, 'image', None)
                if image is None: continue
                if image.name not in hashes:
                    if image.source == 'FILE':
                        # Resolve before packing, but never save the resolved machine path.
                        if not image.packed_file:
                            assert Path(bpy.path.abspath(image.filepath)).is_file()
                            image.pack()
                        assert image.filepath.startswith('//') and not PRIVATE.search(image.filepath)
                        clean_packed_paths(image)
                        hashes[image.name] = hashlib.sha256(image.packed_file.data).hexdigest()
                    else:
                        assert image.source == 'GENERATED'
                        hashes[image.name] = None
                image_hashes[image.name] = hashes[image.name]
        data = contract(block, image_hashes, image_node_types=('TEX_ENVIRONMENT',) if is_world else ('TEX_IMAGE',))
        assert data['properties'].get('library_weak_reference') is None
        assert not PRIVATE.search(json.dumps(data)), block.name
        dest = out / row['contract_path']; dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(data), encoding='utf-8')
        row['fingerprint'] = fingerprint(data); contracts[row['id']] = row['fingerprint']
    dest = host / bundle['path']; dest.parent.mkdir(parents=True, exist_ok=True)
    assert not dest.exists(), 'Inspect partial export before resuming'
    bpy.data.libraries.write(str(dest), blocks, path_remap='NONE', fake_user=True, compress=True)
    digest = sha(dest); size = dest.stat().st_size
    bundle.update(sha256=digest, bytes=size, fingerprint=fingerprint(contracts))
    for row in members: row.update(sha256=digest, bytes=size)
    print('CLEAN_BUNDLE_WRITTEN', index + 1, len(report['bundles']), bundle['id'], flush=True)
report.update(source=str(source), source_sha256=receipt['sha256'], revision=receipt['revision'],
              total_bytes=sum(b['bytes'] for b in report['bundles']), source_unchanged=True)
report.pop('badge_update', None)
shutil.copy2(source.parent / 'blender_assets.cats.txt', host / 'blender_assets.cats.txt')
(out / 'build-report.json').write_text(json.dumps(report), encoding='utf-8')
assert sha(source) == receipt['sha256']
