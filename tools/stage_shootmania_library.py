"""Stage three shader-derived previews in a complete local library; verify on reopen."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_shader_fidelity import identity, graph
from shootmania_preview_adapters import apply, REVISION

p = argparse.ArgumentParser()
p.add_argument('--source', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
a.output.mkdir(parents=True, exist_ok=True)
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
source_hash = sha(a.source)
bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False)
targets = {'TM_Experimental_ShootMania_' + n + '_asset' for n in ('Bonus', 'BulletRail1Small', 'Rope')}
assert all(name in bpy.data.materials for name in targets)
assets = lambda: {x.bl_rna.identifier + ':' + x.name: x for coll in (bpy.data.materials, bpy.data.worlds, bpy.data.node_groups) for x in coll if x.asset_data}
before = {k: dict(identity=identity(x), graph=graph(x)) for k, x in assets().items()}
groups = {x.name: graph(x) for x in bpy.data.node_groups}
material_count = len(bpy.data.materials)
# Keep existing image references valid when staging in another directory.
for im in bpy.data.images:
    if im.source == 'FILE' and im.filepath:
        im.filepath = bpy.path.abspath(im.filepath)
for name in sorted(targets):
    m = bpy.data.materials[name]
    # Image interpretation changes must not affect other materials sharing images.
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image:
            n.image = n.image.copy()
            if not n.image.packed_file:
                n.image.pack()
    apply(m)
expected = {k: identity(x) for k, x in assets().items()}
for k, x in assets().items():
    old = before[k]['identity']
    new = expected[k]
    assert all(new[f] == old[f] for f in ('catalog', 'tags', 'icon', 'export')), k
    if x.name not in targets:
        assert new == old and graph(x) == before[k]['graph'], k
assert groups == {x.name: graph(x) for x in bpy.data.node_groups}
assert sha(a.source) == source_hash
bpy.context.preferences.filepaths.save_version = 0
output = a.output / 'Trackmania2020_assets.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True, relative_remap=False)
bpy.ops.wm.open_mainfile(filepath=str(output), load_ui=False)
assert material_count == len(bpy.data.materials)
assert expected == {k: identity(x) for k, x in assets().items()}
assert groups == {x.name: graph(x) for x in bpy.data.node_groups}
for k, x in assets().items():
    if x.name not in targets:
        assert graph(x) == before[k]['graph'], k
for name in targets:
    assert bpy.data.materials[name]['tm_shootmania_preview_revision'] == REVISION
report = dict(revision=REVISION, source=str(a.source), source_sha256=source_hash,
              staged=str(output), sha256=sha(output), materials=material_count,
              targets=sorted(targets), reopened=True, unrelated_assets_preserved=True,
              export_identities_preserved=True, thumbnails_preserved=True,
              native_game_visibility='Unconfirmed', online_release_changed=False)
(a.output / 'verification.json').write_text(json.dumps(report, indent=2))
print('SHOOTMANIA_LOCAL_LIBRARY_VERIFIED', len(targets), flush=True)
