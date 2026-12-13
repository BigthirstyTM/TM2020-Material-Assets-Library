"""Stage disconnected-node cleanup and audited pink moving-group flipbook badges."""
import argparse, hashlib, json, os, shutil, sys
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_shader_fidelity import identity, graph, sha
from apply_concrete_shaders import pixels, png
from material_node_cleanup import cleanup, reachable

REVISION = '2026.12.13-library-performance-flipbook-1'

def active_graph(material):
    tree = material.node_tree
    if tree is None: return None
    used = reachable(tree)
    # Serialize the full retained active graph with the existing graph helper,
    # on a disposable copy so the audit itself never changes production data.
    clone = material.copy()
    for node in list(clone.node_tree.nodes):
        if node.name not in {n.name for n in used}: clone.node_tree.nodes.remove(node)
    result = graph(clone);bpy.data.materials.remove(clone)
    return result

def dependency_count(material):
    seen = set()
    def visit(tree):
        if not tree or tree.as_pointer() in seen: return 0
        seen.add(tree.as_pointer())
        return len(tree.nodes)+sum(visit(n.node_tree) for n in tree.nodes if n.type=='GROUP')
    return visit(material.node_tree)

def main():
    p = argparse.ArgumentParser()
    for key in ('installation', 'audit', 'badge', 'output'):p.add_argument('--'+key, type=Path, required=True)
    p.add_argument('--install', action='store_true')
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    receipt=json.loads(a.installation.read_text());source=Path(receipt['installed']);assert sha(source)==receipt['sha256']
    audit=json.loads(a.audit.read_text());badges={r['name']:r for r in audit['materials'] if r['badge']}
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    materials=[m for m in bpy.data.materials if m.asset_data]
    groups={g.name:graph(g) for g in bpy.data.node_groups}
    before={m.name:dict(identity=identity(m),active=active_graph(m),nodes=dependency_count(m),graph=graph(m)) for m in materials}
    image=bpy.data.images.load(str(a.badge.resolve()));image.colorspace_settings.name='Non-Color'
    badge=np.array(image.pixels[:],dtype=np.float32).reshape(32,32,4)[::-1];bpy.data.images.remove(image)
    changes=[]
    for m in materials:
        removed=cleanup(m)
        if m.name in badges:
            existing=json.loads(m.get('tm_asset_effect_badges','[]'));assert 'flipbook' not in existing and len(existing)<6
            rgba=pixels(m);left=218-36*len(existing);box=rgba[6:38,left:left+32];alpha=badge[:,:,3:4]
            box[:,:,:3]=np.rint(badge[:,:,:3]*255*alpha+box[:,:,:3]*(1-alpha)).astype(np.uint8)
            box[:,:,3]=np.rint(badge[:,:,3]*255+box[:,:,3]*(1-badge[:,:,3])).astype(np.uint8)
            m.preview.image_pixels=np.ascontiguousarray(rgba[::-1]).view(np.int32).ravel().tolist()
            m['tm_asset_effect_badges']=json.dumps(existing+['flipbook'])
            m['tm_moving_group_flipbook']=True
            m['tm_moving_group_flipbook_layer']='MulInside (shader texture register 3)'
            m['tm_moving_group_flipbook_evidence']=json.dumps(badges[m.name])
            m.asset_data.tags.new('Moving-group flipbook')
            path=out/'previews'/(m['tm_asset_id']+'.png');path.parent.mkdir(exist_ok=True);png(path,rgba)
        assert active_graph(m)==before[m.name]['active'],('Active shader changed',m.name)
        if removed or m.name in badges:
            m['tm_library_performance_revision']=REVISION
            changes.append(dict(name=m.name,id=m['tm_asset_id'],removed_nodes=removed,nodes_before=before[m.name]['nodes'],nodes_after=dependency_count(m),flipbook_badge=m.name in badges))
    assert all(graph(bpy.data.node_groups[n])==g for n,g in groups.items())
    # Shared node groups are never edited. No material export properties change.
    expected={m.name:dict(identity=identity(m),graph=graph(m)) for m in materials}
    for m in materials:
        old=before[m.name]['identity'];now=expected[m.name]['identity']
        assert old['export']==now['export'] and old['catalog']==now['catalog'] and old['description']==now['description']
        assert now['tags']==sorted(old['tags']+(['Moving-group flipbook'] if m.name in badges else []))
        if m.name not in badges:assert old['icon']==now['icon']
    bpy.context.preferences.filepaths.save_version=0;staged=out/source.name
    bpy.ops.wm.save_as_mainfile(filepath=str(staged),compress=True,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(staged),load_ui=False)
    for name,record in expected.items():
        m=bpy.data.materials[name];assert identity(m)==record['identity'] and graph(m)==record['graph'],name
    proof=dict(materials=len(materials),changed_materials=len(changes),badges=len(badges),active_graphs_identical=True,
        export_properties_unchanged=True,shared_groups_unchanged=True,unbadged_icons_unchanged=True,
        removed_top_level_nodes=sum(len(r['removed_nodes']) for r in changes),
        dependency_nodes_before=sum(r['nodes_before'] for r in changes),dependency_nodes_after=sum(r['nodes_after'] for r in changes))
    (out/'verification.json').write_text(json.dumps(proof,indent=2))
    (out/'build-report.json').write_text(json.dumps(dict(revision=REVISION,changes=changes,source_sha256=receipt['sha256'],sha256=sha(staged)),indent=2))
    if a.install:
        backup=out/'backup';backup.mkdir();shutil.copy2(source,backup/source.name);assert sha(source)==receipt['sha256']
        pending=source.with_suffix('.performance-pending');shutil.copy2(staged,pending);os.replace(pending,source)
        (out/'installation.json').write_text(json.dumps(dict(revision=REVISION,installed=str(source),sha256=sha(source),previous_sha256=receipt['sha256'],backup=str(backup),offline_packages_changed=False,verification=proof),indent=2))
    print('LIBRARY_PERFORMANCE_STAGED',json.dumps(proof),flush=True)

if __name__=='__main__':main()
