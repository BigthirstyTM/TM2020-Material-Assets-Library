"""Compare raw PAK payload hashes, separately from parser-generated properties."""
import argparse, collections, json
from pathlib import Path

def canonical(path):
    return path.replace('\\', '/').lower().strip('/')

def compare(before, after):
    def index(snapshot):
        result = {}
        for row in snapshot['rows']:
            key = (row['archive'].lower(), canonical(row['path']))
            if key in result:
                raise ValueError(f'Duplicate archive resource: {key}')
            result[key] = row
        return result
    if before.get('errors') or after.get('errors'):
        raise ValueError('An input snapshot contains parse errors')
    old, new = index(before), index(after)
    changes = []
    for key in sorted(old.keys() | new.keys()):
        a, b = old.get(key), new.get(key)
        if a is not None and b is not None and a.get('hashBasis') != b.get('hashBasis'):
            raise ValueError('Hash bases differ; historical unbounded hashes cannot establish game changes')
        status = 'added' if a is None else 'removed' if b is None else 'changed' if a.get('sha256') != b.get('sha256') else 'unchanged'
        if a is not None and b is not None and (not a.get('sha256') or not b.get('sha256')):
            raise ValueError(f'Raw source hash missing: {key}')
        if status != 'unchanged':
            changes.append(dict(status=status, archive=(b or a)['archive'], path=(b or a)['path'], old_sha256=a.get('sha256') if a else None, new_sha256=b.get('sha256') if b else None, old_details=a.get('details') if a else None, new_details=b.get('details') if b else None))
    return dict(before_resources=len(old), after_resources=len(new), unchanged=len(old.keys() & new.keys()) - sum(r['status']=='changed' for r in changes), counts=dict(collections.Counter(r['status'] for r in changes)), changes=changes, raw_hash_basis='Pak.OpenFile exactly UncompressedSize bytes', runtime_rendering_verified=False)

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('before','after','output'):p.add_argument('--'+key,type=Path,required=True)
    args=p.parse_args()
    result=compare(json.loads(args.before.read_text(encoding='utf-8-sig')),json.loads(args.after.read_text(encoding='utf-8-sig')))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='changes'}))
