"""Change only material asset descriptions/tags, preserving shaders and export data."""
import argparse, hashlib, json, os, shutil, sys
from pathlib import Path
import bpy
sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_shader_fidelity import identity, graph, sha
from asset_search_metadata import metadata, BADGE_TAGS, MATERIAL_INFO

p = argparse.ArgumentParser()
for key in ('installation', 'output'):
    p.add_argument('--' + key, type=Path, required=True)
p.add_argument('--install', action='store_true')
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
out = a.output.resolve(); out.mkdir(parents=True, exist_ok=True)
receipt = json.loads(a.installation.read_text()); source = Path(receipt['installed'])
assert sha(source) == receipt['sha256']
assert sha(source.parent / 'MaterialLib.txt') == MATERIAL_INFO['materiallib_sha256'], 'Re-audit UV fields after changing MaterialLib'
inventory = {r['name']: r for r in json.loads((Path(__file__).resolve().parents[1] / 'data/source-materials.json').read_text(encoding='utf-8'))['materials']}
bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
def assets():
    return {x.bl_rna.identifier + ':' + x.name: x for c in (bpy.data.materials, bpy.data.worlds, bpy.data.node_groups) for x in c if x.asset_data}
def graph_hash(x):
    return hashlib.sha256(graph(x).encode()).hexdigest()
before = {k: dict(identity=identity(x), graph=graph_hash(x)) for k, x in assets().items()}
groups = {g.name: graph_hash(g) for g in bpy.data.node_groups}
support = {name: sha(source.parent / name) for name in ('MaterialLib.txt', 'blender_assets.cats.txt')}
expected = {}; changes = []
for m in bpy.data.materials:
    if not m.asset_data:
        continue
    data = metadata(m.name, dict(m.items()), inventory[m.name])
    assert len(data['description']) < 1024, m.name
    m.asset_data.description = data['description']
    for tag in list(m.asset_data.tags):
        m.asset_data.tags.remove(tag)
    for tag in data['tags']:
        m.asset_data.tags.new(tag)
    expected[m.name] = data
    changes.append(dict(name=m.name, id=m['tm_asset_id'], **data))
    badges = json.loads(m.get('tm_asset_effect_badges', '[]'))
    for badge, tag in BADGE_TAGS.items():
        if badge == 'world_mood':
            continue
        assert (tag in data['tags']) == (badge in badges), (m.name, badge)
staged = out / source.name
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(staged), compress=True, relative_remap=False)
def verify(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    current = assets(); assert current.keys() == before.keys()
    for key, x in current.items():
        old = before[key]['identity'].copy(); now = identity(x)
        assert graph_hash(x) == before[key]['graph'], key
        if x.name in expected:
            want = expected[x.name]
            assert now['description'] == want['description'] and now['tags'] == want['tags'], key
            for field in ('description', 'tags'):
                old.pop(field); now.pop(field)
        assert now == old, ('Changed non-metadata identity', key)
    assert {g.name: graph_hash(g) for g in bpy.data.node_groups} == groups
    assert all(sha(source.parent / n) == digest for n, digest in support.items())
    return dict(materials=len(expected), all_shader_graphs_preserved=True, icons_catalogs_ids_exports_preserved=True,
                shared_groups_preserved=True, worlds_preserved=True, support_files_preserved=True,
                every_badge_has_exact_search_tag=True)
proof = verify(staged)
(out / 'metadata.json').write_text(json.dumps(changes, ensure_ascii=False, indent=2), encoding='utf-8')
(out / 'verification.json').write_text(json.dumps(proof, indent=2))
if a.install:
    backup = out / 'backup'; backup.mkdir(); shutil.copy2(source, backup / source.name)
    assert sha(source) == receipt['sha256']
    pending = source.with_suffix('.metadata-pending'); shutil.copy2(staged, pending); os.replace(pending, source)
    try:
        verify(source)
    except BaseException:
        shutil.copy2(backup / source.name, source); raise
    (out / 'installation.json').write_text(json.dumps(dict(revision='2026.12.13-material-info-2',
        installed=str(source), sha256=sha(source), previous_sha256=receipt['sha256'], backup=str(backup),
        offline_packages_changed=False, verification=proof), indent=2))
print('ASSET_SEARCH_METADATA_VERIFIED', len(expected), flush=True)
