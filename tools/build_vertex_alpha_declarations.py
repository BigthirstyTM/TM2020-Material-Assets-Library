"""Record native Color0 declarations without assuming the shader uses alpha."""
import argparse
import json
import re
from pathlib import Path

p = argparse.ArgumentParser()
for key in ['materiallib', 'inventory', 'output']:
    p.add_argument('--' + key, type=Path, required=True)
a = p.parse_args()
definitions = re.findall(r'DMaterial\(([^)]+)\)(.*?)(?=\n\s*DMaterial\(|\Z)',
                         a.materiallib.read_text(encoding='utf-8-sig'), re.S)
declarations = {name: bool(re.search(r'\bDColor0\s*\(', body)) for name, body in definitions}
rows = json.loads(a.inventory.read_text(encoding='utf-8'))['materials']
result = {row['id']: declarations[row['effective']['link']] for row in rows
          if row.get('effective', {}).get('link') in declarations}
a.output.parent.mkdir(parents=True, exist_ok=True)
a.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print('NATIVE_COLOR0_DECLARATIONS', len(definitions), len(result), sum(result.values()))
