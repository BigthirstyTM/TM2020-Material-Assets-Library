"""Import all native palette rows without inventing colors from screenshots."""
import argparse
import hashlib
import json
from pathlib import Path
import re

p=argparse.ArgumentParser()
p.add_argument('--native-root',type=Path,required=True)
p.add_argument('--audit',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
args=p.parse_args()
names=('Classic','Stunt','Red','Orange','Yellow','Lime','Green','Cyan','Blue','Purple','Pink','White','Black')
data=json.loads(args.output.read_text())
default_path=args.native_root/'Stadium/Media/ColorTargetTables/Default.ColorTable.gbx.json'
default=json.loads(re.sub(r',\s*([}\]])',r'\1',default_path.read_text()))
audit={r['id']:r for r in json.loads(args.audit.read_text())['materials']}
proof={}
for row in data['materials']:
    source=audit[row['id']]
    assert len(row['tables'])==len(source['tables'])
    for table,ref in zip(row['tables'],source['tables']):
        path=args.native_root/ref['path'].replace('\\','/')
        raw=path.read_bytes()
        native=json.loads(re.sub(r',\s*([}\]])',r'\1',raw.decode()))
        assert native['ClassId']=='CPlugMaterialColorTargetTable'
        table['palette_sources']={}
        for name in names:
            for suffix in ('','_ColorBlind'):
                source=native if name+suffix in native else default
                colors=source[name+suffix]
                assert len(colors)==5
                assert all(re.fullmatch(r'#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?',c) for c in colors)
                key=name.lower()+('_colorblind' if suffix else '')
                table[key]=colors
                table['palette_sources'][key]='material_table' if source is native else 'default_table_fallback'
        table['colorblind']=native['Classic_ColorBlind']
        table['native_sha256']=hashlib.sha256(raw).hexdigest()
        proof[table['name']]=table['native_sha256']
data['native_palettes']=list(names)
data['native_tables']=proof
data['default_table_sha256']=hashlib.sha256(default_path.read_bytes()).hexdigest()
args.output.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(materials=len(data['materials']),tables=len(proof),palettes=len(names),colorblind_variants=len(names))))
