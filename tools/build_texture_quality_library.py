"""Build 2K native previews and separately addressed original/1K DDS resources."""
import argparse, copy, hashlib, json, os, sys
from pathlib import Path
import bpy
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))
from materials_toolbox.texture_quality_dds import mip_variant
from remote_materials_contract import contract, fingerprint
from build_remote_pilot import trees
from materials_toolbox import material_registry

p = argparse.ArgumentParser()
p.add_argument('--reference', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
a.output.mkdir(parents=True, exist_ok=True)
resources = a.output / 'resources'; resources.mkdir(exist_ok=True)
report = json.loads((a.reference / 'build-report.json').read_text())
manifest = dict(schema=1, version='1', textures={})
proof = []
def digest(raw): return hashlib.sha256(raw).hexdigest()
def resource(raw):
    h = digest(raw); path = resources / (h + '.dds')
    if not path.exists(): path.write_bytes(raw)
    return dict(sha256=h, bytes=len(raw), file=path.name)
def semantic(data):
    data = copy.deepcopy(data)
    for im in data['images'].values():
        im.pop('hash'); im.pop('size')
    return fingerprint(data)
for index, bundle in enumerate(report['bundles']):
    source = a.reference / 'host' / bundle['path']
    assert digest(source.read_bytes()) == bundle['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    members = [r for r in report['materials'] if r['path'] == bundle['path']]
    blocks = [bpy.data.materials[r['name']] for r in members]
    def images(m): return {n.image for t in trees(m.node_tree) for n in t.nodes if n.type == 'TEX_IMAGE' and n.image}
    native = {m for m in blocks if m.link and material_registry.record(m) and material_registry.record(m)['binding'].get('link')}
    protected = set().union(*(images(m) for m in blocks if m not in native))
    eligible = set().union(*(images(m) for m in native)) - protected
    changed = []
    for im in eligible:
        if not im.packed_file or im.source != 'FILE': continue
        raw = im.packed_file.data
        if raw[:4] != b'DDS ': continue
        import struct
        height, width = struct.unpack_from('<II', raw, 12)
        if max(width, height) <= 1: continue
        key = digest(raw)
        try:
            variants = {str(n): mip_variant(raw, n) for n in (1,2,4,8,16,32,64,128,256,512,1024,2048)}
        except ValueError as exc:
            proof.append(dict(image=im.name, skipped=str(exc))); continue
        entry = dict(size=[width, height], variants={'ORIGINAL': dict(resource(raw), size=[width, height])})
        for quality, (data, size) in variants.items():
            entry['variants'][quality] = dict(resource(data), size=list(size))
        assert key not in manifest['textures'] or manifest['textures'][key] == entry
        manifest['textures'][key] = entry
        data, size = variants['2048']
        original_path = im.filepath
        im.unpack(method='REMOVE')
        im.filepath = str(resources / entry['variants']['2048']['file'])
        im.reload(); im.pack()
        assert digest(im.packed_file.data) == digest(data), im.name
        assert tuple(im.size) == tuple(size), (im.name, tuple(im.size), size)
        im.filepath = original_path
        for pack in im.packed_files: pack.filepath = original_path
        im['tm_texture_source'] = key
        im['tm_texture_quality'] = '2048'
        changed.append(dict(name=im.name, before=len(raw), after=len(data), size=list(size)))
    hashes = {im.name: digest(im.packed_file.data) if im.packed_file else None for im in bpy.data.images}
    signatures = {}
    for row, block in zip(members, blocks):
        old = json.loads((a.reference / row['contract_path']).read_text())
        current = contract(block, hashes)
        assert semantic(old) == semantic(current), ('Unexpected shader/export change', block.name)
        dest = a.output / row['contract_path']; dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(current), encoding='utf8')
        row['fingerprint'] = fingerprint(current); signatures[row['id']] = row['fingerprint']
    dest = a.output / 'host' / bundle['path']; dest.parent.mkdir(parents=True, exist_ok=True)
    bpy.data.libraries.write(str(dest), set(blocks), path_remap='NONE', fake_user=True, compress=True)
    bundle.update(bytes=dest.stat().st_size, sha256=digest(dest.read_bytes()), fingerprint=fingerprint(signatures))
    for row in members: row.update(bytes=bundle['bytes'], sha256=bundle['sha256'])
    proof.append(dict(bundle=bundle['id'], images=changed, shader_export_contracts_preserved=True))
    print('TEXTURE_QUALITY_BUNDLE', index + 1, len(report['bundles']), len(changed), flush=True)
    (a.output / 'texture-quality.json').write_text(json.dumps(manifest), encoding='utf8')
import shutil
shutil.copy2(a.reference / 'host/blender_assets.cats.txt', a.output / 'host/blender_assets.cats.txt')
report.update(total_bytes=sum(b['bytes'] for b in report['bundles']), revision='2026.12.18-texture-quality-2k-1')
provenance = a.output / 'quality-source.json'
provenance.write_text(json.dumps(dict(reference=str(a.reference), manifest_sha256=digest((a.output/'texture-quality.json').read_bytes()))), encoding='utf8')
report.update(source=str(provenance), source_sha256=digest(provenance.read_bytes()))
(a.output / 'build-report.json').write_text(json.dumps(report), encoding='utf8')
(a.output / 'quality-verification.json').write_text(json.dumps(proof, indent=2), encoding='utf8')
print('TEXTURE_QUALITY_BUILD_PASS',len(blocks),len(manifest['textures']),report['total_bytes'],flush=True)
