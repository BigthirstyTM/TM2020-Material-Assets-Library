"""Stage verified December fixes. Installed library is read only in this step."""
import argparse
import json
import re
import sys
from pathlib import Path
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apply_shader_fidelity import identity, graph, sha
from materials_toolbox.animation import trees, freeze_state_clocks, STATE_INPUTS

p = argparse.ArgumentParser()
for key in ['library', 'output']:
    p.add_argument('--' + key, type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
root = a.library.resolve()
out = a.output.resolve()
out.mkdir(parents=True, exist_ok=True)
source = root / 'Trackmania2020_assets.blend'
source_sha = sha(source)
bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
assets = {x.bl_rna.identifier + ':' + x.name: x
          for coll in [bpy.data.materials, bpy.data.worlds, bpy.data.node_groups]
          for x in coll if x.asset_data}
baseline = {key: dict(identity=identity(x), id=x.get('tm_asset_id'), graph=graph(x))
            for key, x in assets.items()}
all_trees = {t.as_pointer(): t for m in bpy.data.materials for t in trees(m)}
tree_baseline = {key: graph(t) for key, t in all_trees.items()}
image_changes = []
changed_trees = set()
records = json.loads((Path(__file__).parent / 'data/deco-ice-inputs.json').read_text())
cache = {}
for record in records:
    if not re.fullmatch(r'TM_(GreenCoast|RedIsland)_Deco(Hill2?)?_asset', record['name']):
        continue
    m = bpy.data.materials[record['name']]
    active = m.node_tree.nodes['Deco native layer controls'].node_tree
    for slot, d in record['slots'].items():
        if not d.get('array_reference'):
            continue
        assert d['array_selector'] != 'first-layer-preview'
        path = root / 'Textures' / record['source'].split('/')[0] / Path(d['image'].replace('\\', '/')).name
        assert path.is_file(), path
        space = 'sRGB' if d['usage'] == 'Color' and slot not in ['PyX2', 'PyHx2'] else 'Non-Color'
        key = (str(path), space)
        if key not in cache:
            image = bpy.data.images.load(str(path), check_existing=False)
            image.colorspace_settings.name = space
            image.alpha_mode = 'CHANNEL_PACKED'
            cache[key] = image
        matches = [n for n in active.nodes if n.type == 'TEX_IMAGE'
                   and re.fullmatch(re.escape('Native ' + slot) + r'(\.\d+)?', n.name)]
        assert matches, (m.name, slot)
        for node in matches:
            image_changes.append(dict(material=m.name, node=node.name, slot=slot,
                                      previous=node.image.filepath, image=str(path), selector=d['array_selector']))
            node.image = cache[key]
        changed_trees.add(active.as_pointer())
    m['tm_named_array_revision'] = '2026.12.11'
state_materials = []
for m in bpy.data.materials:
    if m.get('tm_animation_input') in STATE_INPUTS:
        count = freeze_state_clocks(m)
        if count:
            state_materials.append(dict(material=m.name, clocks=count, input=m['tm_animation_input']))
assert len(state_materials) == 11, state_materials
metadata_targets = {r['material'] for r in state_materials} | {
    'TM_'+e+'_Deco_asset' for e in ['BlueBay','GreenCoast','RedIsland','WhiteShore']}
inventory_path = Path(__file__).resolve().parents[1] / 'data/source-materials.json'
inventory = json.loads(inventory_path.read_text())
old_hint = 'Use the timeline or manual frame controls; race/game-state inputs are approximated in Blender.'
for row in inventory['materials']:
    if row['name'] not in metadata_targets:
        continue
    m = bpy.data.materials[row['name']]
    row['usage'] = [s for s in row['usage'] if s != old_hint]
    row['usage_tags'] = [s for s in row['usage_tags'] if s != 'Animation']
    m.asset_data.description = (m.asset_data.description or '').replace(old_hint, '').strip()
    for tag in list(m.asset_data.tags):
        if tag.name == 'Animation':
            m.asset_data.tags.remove(tag)
    if m.get('tm_animation_input') in STATE_INPUTS:
        hint = 'Gameplay selects the texture state; no automatic timeline playback. Input zero is a static preview example, not a verified resting state.'
        row['usage'].append(hint)
        m.asset_data.description += ' ' + hint
(out/'source-materials.json').write_text(json.dumps(inventory, indent=2)+'\n')
for key, x in assets.items():
    current = identity(x)
    previous = baseline[key]['identity'].copy()
    if x.name in metadata_targets:
        for field in ['description', 'tags']:
            current.pop(field); previous.pop(field)
    assert current == previous, ('identity changed', key)
    assert x.get('tm_asset_id') == baseline[key]['id']
    assert graph(x) == baseline[key]['graph'], ('outer graph changed', key)
for key, t in all_trees.items():
    if key not in changed_trees:
        assert graph(t) == tree_baseline[key], ('unrelated tree changed', t.name)
# Make staging portable to the installed root without copying the texture tree.
for image in bpy.data.images:
    if image.source == 'FILE' and image.filepath and not image.packed_file:
        path = Path(bpy.path.abspath(image.filepath)).resolve()
        assert path.is_file(), path
        image.filepath = '//' + path.relative_to(root).as_posix()

text = (root / 'MaterialLib.txt').read_text(encoding='utf-8-sig')
aliases = {e + '_Deco' for e in ['BlueBay', 'GreenCoast', 'RedIsland', 'WhiteShore']}
edits = []
def patch(match):
    block = match[0]
    if match[1] in aliases:
        block, count = re.subn(r'^[ \t]*DUvLayer\s*\(\s*BaseMaterial\s*,\s*0\s*\)[ \t]*\n', '', block, flags=re.M)
        assert count == 1, match[1]
        block = re.sub(r'(DUvLayer\s*\(\s*Lightmap\s*,\s*)1', r'\g<1>0', block, flags=re.I)
        assert re.search(r'DUvLayer\s*\(\s*Lightmap\s*,\s*0\s*\)', block, re.I)
        edits.append(match[1])
    return block
text = re.sub(r'DMaterial\(([^)]+)\).*?(?=DMaterial\(|DLibrary\(|\Z)', patch, text, flags=re.S)
assert set(edits) == aliases
(out / 'MaterialLib.txt').write_text(text, encoding='utf-8')
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out / source.name), compress=True, relative_remap=False)
assert sha(source) == source_sha
report = dict(source_sha256=source_sha, staged_sha256=sha(out/source.name),
              materiallib_source_sha256=sha(root/'MaterialLib.txt'),
              materiallib_staged_sha256=sha(out/'MaterialLib.txt'),
              materials=sum(bool(m.asset_data) for m in bpy.data.materials),
              image_changes=image_changes, state_materials=state_materials, materiallib_edits=edits,
              metadata_targets=sorted(metadata_targets),
              identities_icons_export_links_preserved=True, unrelated_trees_preserved=True,
              game_visual_match_verified=False)
(out/'build-report.json').write_text(json.dumps(report, indent=2))
(out/'baseline.json').write_text(json.dumps(baseline, indent=2))
print('CHRAZ_FIXES_STAGED', len(image_changes), len(state_materials), len(edits), flush=True)
