"""Reopen and verify the staged library; optionally install with rollback."""
import argparse
import datetime
import json
import os
import re
import shutil
import sys
from pathlib import Path
import bpy
sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_shader_fidelity import identity, graph, sha

p = argparse.ArgumentParser()
for key in ['library', 'stage', 'output']:
    p.add_argument('--'+key, type=Path, required=True)
p.add_argument('--install', action='store_true')
a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
root, stage, out = a.library.resolve(), a.stage.resolve(), a.output.resolve()
out.mkdir(parents=True, exist_ok=True)
report = json.loads((stage/'build-report.json').read_text())
baseline = json.loads((stage/'baseline.json').read_text())
assert sha(stage/'Trackmania2020_assets.blend') == report['staged_sha256']
assert sha(stage/'MaterialLib.txt') == report['materiallib_staged_sha256']

def verify(directory):
    bpy.ops.wm.open_mainfile(filepath=str(directory/'Trackmania2020_assets.blend'), load_ui=False)
    assets = {x.bl_rna.identifier+':'+x.name:x
              for coll in [bpy.data.materials, bpy.data.worlds, bpy.data.node_groups]
              for x in coll if x.asset_data}
    assert set(assets) == set(baseline)
    for key, x in assets.items():
        current, previous = identity(x), baseline[key]['identity'].copy()
        if x.name in report['metadata_targets']:
            for field in ['description', 'tags']:
                current.pop(field); previous.pop(field)
        assert current == previous, ('identity mismatch', key)
        assert x.get('tm_asset_id') == baseline[key]['id']
        assert graph(x) == baseline[key]['graph'], ('outer graph mismatch', key)
    for change in report['image_changes']:
        group = bpy.data.materials[change['material']].node_tree.nodes['Deco native layer controls'].node_tree
        image = group.nodes[change['node']].image
        assert Path(bpy.path.abspath(image.filepath)).resolve() == Path(change['image']).resolve()
    for frame in [1, 120]:
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()
        for row in report['state_materials']:
            material = bpy.data.materials[row['material']]
            assert material['tm_animation_input'] == row['input']
            tree = material.node_tree
            for fc in tree.animation_data.drivers:
                assert fc.driver.expression == '0', (material.name, fc.driver.expression)
                assert tree.path_resolve(fc.data_path) == 0
    images = 0
    for image in bpy.data.images:
        if image.source == 'FILE' and image.filepath and not image.packed_file:
            assert Path(bpy.path.abspath(image.filepath)).is_file(), image.filepath
            images += 1
    text = (directory/'MaterialLib.txt').read_text(encoding='utf-8-sig')
    for alias in report['materiallib_edits']:
        block = re.search(r'DMaterial\('+alias+r'\).*?(?=DMaterial\(|DLibrary\(|\Z)', text, re.S)[0]
        assert 'BaseMaterial' not in block
        assert re.search(r'DUvLayer\s*\(\s*Lightmap\s*,\s*0\s*\)', block, re.I)
    return dict(passed=True, sha256=sha(directory/'Trackmania2020_assets.blend'),
                assets=len(assets), materials=report['materials'], checked_images=images,
                missing_images=0, named_array_nodes=len(report['image_changes']),
                static_state_materials=len(report['state_materials']),
                materiallib_edits=report['materiallib_edits'], game_visual_match_verified=False)

proof = verify(stage)
(out/'verification.json').write_text(json.dumps(proof, indent=2))
if a.install:
    assert sha(root/'Trackmania2020_assets.blend') == report['source_sha256']
    assert sha(root/'MaterialLib.txt') == report['materiallib_source_sha256']
    backup = out/'backup'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    backup.mkdir(parents=True)
    names = ['Trackmania2020_assets.blend', 'MaterialLib.txt']
    for name in names:
        shutil.copy2(root/name, backup/name)
    try:
        for name in names:
            pending = root/(name+'.chraz-pending')
            shutil.copy2(stage/name, pending)
            os.replace(pending, root/name)
        installed = verify(root)
    except Exception:
        for name in names:
            shutil.copy2(backup/name, root/name)
        raise
    installed['backup'] = str(backup)
    (out/'installation.json').write_text(json.dumps(installed, indent=2))
    shutil.copy2(stage/'source-materials.json', Path(__file__).resolve().parents[1]/'data/source-materials.json')
    print('CHRAZ_FIXES_INSTALLED', installed['sha256'], flush=True)
else:
    print('CHRAZ_FIXES_VERIFIED', proof['sha256'], flush=True)
