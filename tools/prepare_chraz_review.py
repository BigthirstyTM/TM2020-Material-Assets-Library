"""Repair Deco recipe inputs using native reflected selectors and array references."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from native_bitmap_array import select_image

p = argparse.ArgumentParser()
p.add_argument('--native-workspace', type=Path, required=True)
p.add_argument('--parses', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
a = p.parse_args()
repo = Path(__file__).resolve().parents[1]
resources = {}
for f in ['downloads/strict-native-data/resources.json', 'logs/v6/native-structures/resources.json', 'logs/experimental/resources/resources.json']:
    for row in json.loads((a.native_workspace / f).read_text(encoding='utf-8-sig'))['rows']:
        key = row['path'].replace('\\', '/').lower()
        if key not in resources or len(json.dumps(row['details'])) > len(json.dumps(resources[key])):
            resources[key] = row['details']
records = json.loads((repo / 'tools/data/deco-ice-inputs.json').read_text())
evidence = []
for record in records:
    if not re.fullmatch(r'TM_(GreenCoast|RedIsland)_Deco(Hill2?)?_asset', record['name']):
        continue
    for slot, d in record['slots'].items():
        if not d.get('array_reference'):
            continue
        ref = d['resource'].replace('\\', '/')
        parse = a.parses / (ref.replace('/', '__') + '.txt')
        text = parse.read_text(encoding='utf-8')
        selector = re.search(r'^\s*BitmapArrayElemName: (\S+)\s*$', text, re.M)
        assert selector, ref
        env = ref.split('/')[0]
        array_ref = env + '/Media/' + d['array_reference'].replace('\\', '/')
        image = select_image(selector[1], resources[array_ref.lower()])
        evidence.append(dict(material=record['name'], slot=slot, resource=ref,
                             selector=selector[1], array=array_ref, previous=d['image'], image=image,
                             parse_sha256=hashlib.sha256(parse.read_bytes()).hexdigest()))
        d.update(image=image, array_selector=selector[1])
(repo / 'tools/data/deco-ice-inputs.json').write_text(json.dumps(records, indent=2) + '\n')
a.output.mkdir(parents=True, exist_ok=True)
(a.output / 'array-evidence.json').write_text(json.dumps(evidence, indent=2))
print('NAMED_ARRAY_SLOTS', len(evidence))
