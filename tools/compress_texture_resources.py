"""Deterministic transport compression; decoded cache bytes stay identical."""
import concurrent.futures,gzip,hashlib,json,sys
from pathlib import Path
root=Path(sys.argv[1]);path=root/'texture-quality.json';manifest=json.loads(path.read_text())
entries={t['variants']['ORIGINAL']['file']:t['variants']['ORIGINAL'] for t in manifest['textures'].values()}
def compress(item):
    name,row=item;src=root/'resources'/name;dest=src.with_suffix('.dds.gz')
    if not dest.exists():dest.write_bytes(gzip.compress(src.read_bytes(),compresslevel=6,mtime=0))
    data=dest.read_bytes()
    assert gzip.decompress(data)==src.read_bytes()
    return name,dict(file=dest.name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:transport=dict(pool.map(compress,entries.items()))
for texture in manifest['textures'].values():
    for quality,variant in texture['variants'].items():
        if quality=='ORIGINAL':variant['download']=transport[variant['file']]
        else:variant.pop('download',None)
path.write_text(json.dumps(manifest),encoding='utf8')
source=root/'quality-source.json';proof=json.loads(source.read_text());proof['manifest_sha256']=hashlib.sha256(path.read_bytes()).hexdigest();source.write_text(json.dumps(proof),encoding='utf8')
report=json.loads((root/'build-report.json').read_text());report['source_sha256']=hashlib.sha256(source.read_bytes()).hexdigest();(root/'build-report.json').write_text(json.dumps(report),encoding='utf8')
print('COMPRESSED_TEXTURE_RESOURCES',len(transport),sum(v['bytes'] for v in transport.values()),flush=True)
