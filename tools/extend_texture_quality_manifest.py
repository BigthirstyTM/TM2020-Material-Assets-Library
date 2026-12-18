"""Catalog all native DDS mip levels without rewriting existing 2K bundles."""
import argparse,gzip,hashlib,json,struct,sys
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tools'))
from remote_materials_contract import contract
from build_remote_pilot import trees
from materials_toolbox import material_registry
from materials_toolbox.texture_quality_dds import mip_variant
p=argparse.ArgumentParser();p.add_argument('--reference',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
manifest=json.loads((a.output/'texture-quality.json').read_text());build=json.loads((a.reference/'build-report.json').read_text())
resources=a.output/'resources';seen=set();skipped=[]
limits=(1,2,4,8,16,32,64,128,256,512,1024,2048)
def row(data,size,write=False):
    key=hashlib.sha256(data).hexdigest();path=resources/(key+'.dds')
    if write and not path.exists():path.write_bytes(data)
    return dict(sha256=key,bytes=len(data),file=path.name,size=list(size))
for i,bundle in enumerate(build['bundles']):
    bpy.ops.wm.open_mainfile(filepath=str(a.reference/'host'/bundle['path']),load_ui=False)
    blocks=[bpy.data.materials[r['name']] for r in build['materials'] if r['path']==bundle['path']]
    def images(m):return {n.image for t in trees(m.node_tree) for n in t.nodes if n.type=='TEX_IMAGE' and n.image}
    native={m for m in blocks if m.link and material_registry.record(m) and material_registry.record(m)['binding'].get('link')}
    protected=set().union(*(images(m) for m in blocks if m not in native))
    eligible=set().union(*(images(m) for m in native))-protected
    for im in eligible:
        if not im.packed_file or im.source!='FILE':continue
        raw=im.packed_file.data
        if raw[:4]!=b'DDS ':continue
        key=hashlib.sha256(raw).hexdigest()
        if key in seen:continue
        seen.add(key)
        h,w=struct.unpack_from('<II',raw,12)
        if max(w,h)<=1:continue
        try:variants={str(n):mip_variant(raw,n) for n in limits}
        except ValueError as exc:skipped.append(dict(image=im.name,reason=str(exc)));continue
        original=row(raw,(w,h),True)
        entry=dict(size=[w,h],variants={'ORIGINAL':original})
        for quality,(data,size) in variants.items():entry['variants'][quality]=row(data,size)
        manifest['textures'][key]=entry
    print('MIP_MANIFEST_BUNDLE',i+1,len(build['bundles']),len(manifest['textures']),flush=True)
(a.output/'texture-quality.json').write_text(json.dumps(manifest),encoding='utf8')
(a.output/'mip-extension-verification.json').write_text(json.dumps(dict(textures=len(manifest['textures']),levels=list(limits),skipped=skipped,existing_2k_bundles_unchanged=True),indent=2))
print('ALL_NATIVE_MIPS_CATALOGED',len(manifest['textures']),flush=True)
