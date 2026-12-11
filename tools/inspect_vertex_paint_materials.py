"""Read-only current-material inspection for build_vertex_paint_audit.py.

Run in background Blender with --source, --inventory, repeated --resources,
and --output. Decoded resources stay local; publish only the derived audit.
"""
import argparse,json,sys
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from materials_toolbox.vertex_alpha_tools import alpha_connected


def rgb_connected(material):
    if not material.use_nodes:return False
    visited=set()
    def used_input(socket,parents):return any(used_output(l.from_socket,parents) for l in socket.links)
    def matching(sockets,socket):return next((s for s in sockets if s.identifier==socket.identifier),None)
    def used_output(socket,parents):
        key=(socket.as_pointer(),tuple(n.as_pointer() for n in parents))
        if key in visited:return False
        visited.add(key);n=socket.node
        if n.type=='VERTEX_COLOR':return socket.name=='Color' and n.layer_name=='Color'
        if n.type=='ATTRIBUTE':return socket.name=='Color' and n.attribute_type=='GEOMETRY' and n.attribute_name=='Color'
        if n.type=='GROUP' and n.node_tree:
            return any(used_input(s,parents+(n,)) for out in n.node_tree.nodes if out.type=='GROUP_OUTPUT' and out.is_active_output for s in [matching(out.inputs,socket)] if s)
        if n.type=='GROUP_INPUT':
            target=matching(parents[-1].inputs,socket) if parents else None
            return bool(target and used_input(target,parents[:-1]))
        return any(used_input(s,parents) for s in n.inputs if s.is_linked)
    return any(used_input(s,()) for n in material.node_tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output for s in n.inputs if s.is_linked)


def canonical(value):
    return (value or '').replace('\\','/').lower().replace(':data:/projects/','').removesuffix('.gbx').removesuffix('.material')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['source','inventory','output']:p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--resources',type=Path,action='append',required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);index={}
    for path in a.resources:
        for r in json.loads(path.read_text(encoding='utf-8-sig'))['rows']:
            key=canonical(r['path'])
            if key not in index or r['details'].get('shader'):index[key]=r
    inventory={r['name']:r for r in json.loads(a.inventory.read_text())['materials']}
    bpy.ops.wm.open_mainfile(filepath=str(a.source.resolve()),load_ui=False);rows=[]
    for m in bpy.data.materials:
        if not m.asset_data:continue
        native=index.get(canonical(inventory[m.name].get('native_link')))
        if not native:
            for key in ['tm_native_resource','tm_source_material','tm_audit_native_link']:
                native=index.get(canonical(m.get(key)))
                if native:break
        row=dict(name=m.name,id=m.get('tm_asset_id'),preview_alpha=alpha_connected(m),preview_rgb=rgb_connected(m))
        if native:
            assert native['details']['kind']=='material'
            row['native']=dict(path=native['path'],details={k:native['details'].get(k) for k in ['shader','chunks','slots']})
        rows.append(row)
    assert {r['name'] for r in rows}==set(inventory)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(rows,indent=2))
    print('VERTEX_PAINT_READ_ONLY_INSPECTION',len(rows),sum(r['preview_alpha'] for r in rows),sum(r['preview_rgb'] for r in rows))

if __name__=='__main__':main()
