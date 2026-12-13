"""Audit moving-group texture support from native shader, MulInside and SI data."""
import argparse, json, sys
from pathlib import Path
import bpy
import numpy as np

SHADERS = {'tech3_block_tdsn_cubeout_dispin', 'tech3_block_tdsn_cubeout_dispin_parallax'}

def canonical(value):
    return (value or '').replace('\\', '/').lower().removesuffix('.gbx').removesuffix('.material').removesuffix('.texture')

def main():
    p = argparse.ArgumentParser()
    for key in ('source', 'inventory', 'output'):
        p.add_argument('--'+key, type=Path, required=True)
    p.add_argument('--resources', type=Path, action='append', required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    index = {}
    for path in a.resources:
        for row in json.loads(path.read_text(encoding='utf-8-sig'))['rows']:
            if canonical(row['path']) not in index or row['details'].get('shader'):
                index[canonical(row['path'])] = row
    root = a.source.parent
    files = {}
    for path in (root/'Textures').rglob('*'):
        if path.is_file(): files.setdefault(path.name.lower(), []).append(path)
    bpy.ops.wm.open_mainfile(filepath=str(a.source.resolve()), load_ui=False)
    cache = {}

    def bitmap(slot):
        resource = index.get(canonical(slot.get('file')))
        if not resource: return dict(resource=slot.get('file'), resolved=False)
        image = resource['details'].get('image')
        array = [r['file'] for r in resource['details'].get('namedRefs', []) if r['name'].startswith('ImageArrayFids[')]
        if not image and array: image = array[0]
        result = dict(resource=resource['path'], image=image, array_layers=array, resolved=True)
        if not image: return result
        key = canonical(resource['path'])
        if key in cache: return cache[key]
        samples = []
        for image_file in sorted(set(array or [image])):
            filename = Path(image_file.replace('\\', '/')).name
            env = resource['path'].split('/')[0]
            preferred = root/'Textures'/env/filename
            candidates = files.get(filename.lower(), [])
            path = preferred if preferred.is_file() else next((p for p in candidates if '/'+env.lower()+'/' in p.as_posix().lower()), None)
            if path is None and len(candidates) == 1: path = candidates[0]
            if path is None:
                result['resolved'] = False
                continue
            im = bpy.data.images.load(str(path), check_existing=False)
            values = np.empty(len(im.pixels), dtype=np.float32);im.pixels.foreach_get(values)
            rgb = values.reshape(-1,4)[:,:3]
            samples.append(dict(image=image_file,rgb_max=float(rgb.max()),rgb_range=float((rgb.max(axis=0)-rgb.min(axis=0)).max()),size=list(im.size)))
            bpy.data.images.remove(im)
        if samples:
            result.update(rgb_max=max(s['rgb_max'] for s in samples),rgb_range=max(s['rgb_range'] for s in samples),sampled_layers=samples)
        cache[key] = result
        return result

    materials = []
    for row in json.loads(a.inventory.read_text())['materials']:
        native = index.get(canonical(row.get('native_link')))
        m = bpy.data.materials[row['name']]
        if not native:
            for key in ('tm_native_resource', 'tm_source_material', 'tm_audit_native_link'):
                native = index.get(canonical(m.get(key)))
                if native: break
        if not native: continue
        shader = canonical(native['details'].get('shader')).split('/')[-1]
        if shader not in SHADERS: continue
        slots = {s['name']:s for s in native['details']['slots']}
        # MulInside is shader texture register 3. Serialized slot-array order
        # can differ (e.g. color-table entries), so use its semantic binding.
        moving = bitmap(slots.get('MulInside', {}))
        light = bitmap(slots.get('SI', {}))
        known = moving['resolved'] and light['resolved'] and 'rgb_max' in moving and 'rgb_max' in light
        visible = known and moving['rgb_range'] > 1e-6 and light['rgb_max'] > 0
        reason = 'Moving-group flipbook affects MulInside only' if visible else 'Uniform or unresolved moving image / black SI light mask'
        # The tester's current-game observation overrides this archived static
        # snapshot. Do not promise visibility from image variation alone.
        if m.name == 'TM_Show4x1_asset':
            visible = False
            reason = 'Tester reports no visible moving-group animation; archived bitmap checks alone are insufficient'
        materials.append(dict(name=m.name, id=row['id'], preview_only=row['preview_only'], native=native['path'],
            shader=shader, moving_texture=moving, light_mask=light, verified=known, badge=visible,
            automatic_input=m.get('tm_animation_input', ''),
            reason=reason))
    report = dict(revision='2026.12.13-flipbook-support-1', materials=materials,
                  shader_materials=len(materials), verified=sum(r['verified'] for r in materials),
                  badge_count=sum(r['badge'] for r in materials))
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(report, indent=2))
    print('FLIPBOOK_SUPPORT_AUDITED', report['shader_materials'], report['verified'], report['badge_count'])

if __name__ == '__main__': main()
