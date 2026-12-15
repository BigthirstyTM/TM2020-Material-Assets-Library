"""Resolve exact archived material -> parent material -> shader render states."""
import argparse
import csv
import json
from pathlib import Path


def canonical(path):
    return (path or '').replace('\\', '/').lower().removeprefix(':data:/projects/')


def audit(inventory, resources, contracts=None):
    index = {}
    conflicts = set()
    for data in resources:
        for row in (data if isinstance(data, list) else data.get('rows', [])):
            key = canonical(row['path'])
            previous = index.get(key)
            if previous and previous['details'].get('IsDoubleSided') != row['details'].get('IsDoubleSided'):
                if 'IsDoubleSided' in previous['details'] and 'IsDoubleSided' in row['details']:
                    conflicts.add(key)
            if previous is None or len(json.dumps(row['details'])) + bool(row.get('sha256')) > len(json.dumps(previous['details'])) + bool(previous.get('sha256')):
                index[key] = row

    def resolve(ref, owner):
        ref = canonical(ref)
        if ref in index:
            return ref
        if '/media/' in owner:
            project = owner.split('/media/')[0]
            for key in (project+'/media/'+ref, project+'/'+ref):
                if key in index:
                    return key
        return None

    def follow(start):
        seen, shaders, chain, missing = set(), {}, [], set()
        def visit(key):
            if key in seen or key not in index:
                return
            seen.add(key)
            row = index[key]
            chain.append(dict(path=row['path'], sha256=row.get('sha256')))
            details = row['details']
            if details.get('kind') == 'shader':
                flag = details.get('IsDoubleSided')
                if isinstance(flag, bool) and key not in conflicts:
                    shaders[key] = flag
                else:
                    missing.add(row['path'])
                return
            refs = [details.get('shader')] + (row.get('refs') or [])
            for ref in refs:
                if canonical(ref).endswith(('.material.gbx', '.shader.gbx')):
                    target = resolve(ref, key)
                    if target:
                        visit(target)
                    else:
                        missing.add(ref)
        visit(canonical(start))
        values = set(shaders.values())
        flag = next(iter(values)) if len(values) == 1 and not missing else None
        return dict(two_sided=flag, state='two_sided' if flag is True else 'one_sided' if flag is False else 'unknown',
                    shaders=[index[key]['path'] for key in shaders], chain=chain, missing_refs=sorted(missing))

    models = {}
    for key, row in index.items():
        if '/materialinstance/static_' in key and key.endswith('.material.gbx'):
            name = row['path'].replace('\\','/').split('/')[-1][len('Static_'):-len('.Material.Gbx')]
            models[name] = follow(key)
    results = {}
    for material in inventory['materials']:
        effective = material.get('effective') or {}
        snapshot = contracts.get(material['id']) if contracts else None
        if snapshot:
            properties = snapshot['properties']
            link = properties.get('link', '')
            model = properties.get('model')
        else:
            link, model = effective.get('link', ''), effective.get('model')
        custom = not link and model in models
        result = models[model].copy() if custom else follow((material.get('native_link') or '')+'.Material.Gbx')
        if material.get('preview_only') and not custom:
            result = dict(result, state='unknown', two_sided=None, reason='Preview-only asset; native rendering binding not established')
        elif not result['chain']:
            result['reason'] = 'Native material or shader chain not present in archived data'
        result.update(name=material['name'], id=material['id'], native_link=material.get('native_link'),
                      export_link=link,
                      binding='custom_static_model' if custom else 'native', model=model if custom else None)
        results[material['id']] = result
    return dict(revision='2026.12.15-native-sides-1',
                scope='Archived shader render state, not proof of runtime overrides or visible ingame rendering; unknown is never inferred one-sided',
                materials=results, models=models)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--inventory', type=Path, required=True)
    p.add_argument('--resources', type=Path, action='append', required=True)
    p.add_argument('--contracts', type=Path)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--csv', type=Path)
    a = p.parse_args()
    read = lambda path: json.loads(path.read_text(encoding='utf-8-sig'))
    contracts = {f.stem: read(f) for f in a.contracts.glob('*.json')} if a.contracts else None
    result = audit(read(a.inventory), [read(f) for f in a.resources], contracts)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    if a.csv:
        with a.csv.open('w', newline='', encoding='utf-8-sig') as stream:
            writer = csv.writer(stream)
            writer.writerow(['Material', 'State', 'Binding', 'Shader', 'Reason'])
            for row in result['materials'].values():
                writer.writerow([row['name'], row['state'], row['binding'], ' | '.join(row['shaders']), row.get('reason', '')])
    from collections import Counter
    print('NATIVE_MATERIAL_SIDES', dict(Counter(r['state'] for r in result['materials'].values())))
