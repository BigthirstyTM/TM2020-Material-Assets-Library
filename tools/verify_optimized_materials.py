"""Full-library semantic equivalence with image identities normalized by bytes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy

p=argparse.ArgumentParser()
for k in ('before','after','output'):p.add_argument('--'+k,type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.output.parent.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from materials_toolbox import workflow as w
original_value=w.value
hashes={}

def image_value(item):
    if isinstance(item,bpy.types.Image):
        if item.as_pointer() not in hashes:
            if item.source=='FILE':
                if item.packed_file:digest=hashlib.sha256(item.packed_file.data).hexdigest()
                else:
                    with Path(bpy.path.abspath(item.filepath)).open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
                config=dict(hash=digest,source=item.source,alpha_mode=item.alpha_mode,
                            colorspace=item.colorspace_settings.name,
                            use_view_as_render=item.use_view_as_render,
                            custom=original_value(dict(item.items())))
                hashes[item.as_pointer()]=config
            else:hashes[item.as_pointer()]=['Image',item.name]
        return hashes[item.as_pointer()]
    return original_value(item)
w.value=image_value
def semantic(material):
    seen=set();trees=[]
    def walk(tree):
        if not tree or tree.as_pointer() in seen:return
        seen.add(tree.as_pointer())
        drivers=[]
        if tree.animation_data:
            assert not tree.animation_data.action and not tree.animation_data.nla_tracks
            for fc in tree.animation_data.drivers:
                drivers.append(dict(settings=w.rna(fc),driver=w.rna(fc.driver),
                    variables=[dict(settings=w.rna(v),targets=[w.rna(t) for t in v.targets]) for v in fc.driver.variables]))
        trees.append(dict(name=tree.name,properties=w.value(dict(tree.items())),
            nodes=[dict(name=n.name,properties=w.rna(n),inputs=[w.rna(s) for s in n.inputs],
                        outputs=[w.rna(s) for s in n.outputs]) for n in sorted(tree.nodes,key=lambda n:n.name)],
            links=sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in tree.links),
            interface=[w.rna(x) for x in tree.interface.items_tree],drivers=drivers))
        for n in tree.nodes:
            if n.type=='GROUP':walk(n.node_tree)
    walk(material.node_tree)
    return hashlib.sha256(json.dumps(dict(material=w.rna(material),trees=trees),sort_keys=True).encode()).hexdigest()
baseline={};identity={};counts={}
for label,path in [('before',a.before),('after',a.after)]:
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);hashes.clear()
    materials=[m for m in bpy.data.materials if m.asset_data]
    current={m.name:semantic(m) for m in materials}
    metadata={m.name:dict(id=m.get('tm_asset_id'),catalog=m.asset_data.catalog_id,
                        description=m.asset_data.description,tags=sorted(t.name for t in m.asset_data.tags)) for m in materials}
    counts[label]=dict(materials=len(materials),images=len(bpy.data.images))
    if label=='before':baseline=current;identity=metadata
    else:
        differences=[name for name,sig in current.items() if baseline.get(name)!=sig]
        assert not differences,('Changed material semantics',differences)
        assert baseline.keys()==current.keys() and identity==metadata
        for m in materials:assert tuple(m.preview_ensure().image_size)==(128,128),m.name
a.output.write_text(json.dumps(dict(passed=True,materials=len(baseline),
    graph_export_and_metadata_equivalent=True,image_bytes_and_colorspace_preserved=True,
    all_embedded_material_previews_128=True,counts=counts),indent=2))
print('ALL_OPTIMIZED_MATERIALS_EQUIVALENT',len(baseline),flush=True)
