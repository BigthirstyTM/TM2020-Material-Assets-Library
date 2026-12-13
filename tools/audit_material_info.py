"""Build portable tooltip evidence from export UV declarations and native shaders."""
import argparse, hashlib, json, re
from pathlib import Path


def canonical(value):
    return (value or '').replace('\\', '/').lower()


def audit(inventory, materiallib, resources, light_audit):
    definitions = {m[1]: m[2] for m in re.finditer(
        r'DMaterial\s*\(([^)]+)\)(.*?)(?=\n\s*DMaterial\s*\(|\Z)', materiallib, re.S)}
    index = {}
    for resource in resources:
        for row in resource['rows']:
            key = canonical(row['path'])
            if key not in index or row['details'].get('shader'):
                index[key] = row
    lights = {r['name']: r for r in light_audit['materials']}
    result = {}
    for row in inventory['materials']:
        effective = row.get('effective') or {}
        link = effective.get('link')
        declarations = definitions.get(link)
        evidence = []
        if declarations is not None:
            uv = {name.strip(): int(slot) for name, slot in re.findall(
                r'DUvLayer\s*\(\s*([^,]+),\s*(\d+)\)', declarations)}
            evidence.append('MaterialLib DUvLayer declarations: ' + link)
        elif effective.get('type') == 'Custom' and effective.get('model') == 'TIAdd':
            uv = {'BaseMaterial': 0}
            evidence.append('Custom TIAdd: mesh UV0 drives SelfIllum; additive unlit model has no lightmap')
        else:
            assert row['preview_only'], ('Missing public UV declaration', row['name'], link)
            uv = {}
            evidence.append('Preview-only asset without an export UV declaration')
        native = index.get(canonical(row.get('native_link')) + '.material.gbx')
        shader = None
        if native:
            shader_name = canonical(native['details'].get('shader')).split('/')[-1]
            shader_name = re.sub(r'\.material\.gbx$', '.shader.gbx', shader_name)
            shader = index.get('techno3/media/shader/' + shader_name)
            if shader is None:
                for ref in native.get('refs') or []:
                    if canonical(ref).endswith('.shader.gbx'):
                        path = canonical(ref)
                        shader = index.get(path if path.startswith('techno3/') else 'techno3/media/' + path)
                        if shader: break
        # A custom export replaces its original native shader.
        two_sided = bool(shader and shader['details'].get('IsDoubleSided') is True
                         and effective.get('type') != 'Custom')
        if two_sided:
            evidence.append('Native IsDoubleSided=true: ' + shader['path'] + ' sha256=' + shader['sha256'])
        usage = row.get('usage_tags') or []
        illuminated = 'Additive' in usage or (effective.get('type') == 'Custom'
                                            and effective.get('model') == 'TIAdd'
                                            and effective.get('selfillum_scale', 0) > 0)
        if illuminated:
            evidence.append('Documented additive SelfIllum layer or effective custom TIAdd emission')
        light = lights.get(row['name'])
        if (light and light.get('verified') and light['light_mask'].get('rgb_max', 0) > 0
                and light['moving_texture'].get('rgb_max', 0) > 0):
            illuminated = True
            evidence.append('Audited nonblack SI light mask and light/screen image')
        result[row['name']] = dict(has_basematerial='BaseMaterial' in uv,
                                  has_lightmap='Lightmap' in uv, uv_layers=uv,
                                  illuminated=illuminated, two_sided=two_sided,
                                  evidence=evidence)
    return dict(revision='2026.12.13-material-info-2',
                scope='Export UV declarations, native positive double-sided flags and documented emission; no Blender backface default inference.',
                pending='Chraz reports two-sided TriggerFX; archived native IsDoubleSided=false. No runtime result yet; no Two-sided tag promised for that family.',
                materials=result)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for key in ('inventory', 'materiallib', 'light-audit', 'output'):
        p.add_argument('--' + key, type=Path, required=True)
    p.add_argument('--resources', type=Path, action='append', required=True)
    args = p.parse_args()
    read = lambda path: json.loads(path.read_text(encoding='utf-8-sig'))
    result = audit(read(args.inventory), args.materiallib.read_text(encoding='utf-8-sig'),
                   [read(path) for path in args.resources], read(args.light_audit))
    result['materiallib_sha256'] = hashlib.sha256(args.materiallib.read_bytes()).hexdigest()
    args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print('MATERIAL_INFO_AUDITED', len(result['materials']))
