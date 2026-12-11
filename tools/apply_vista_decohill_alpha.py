"""Stage exact native overlay masks and automatic Color-alpha preview routing."""
import argparse, hashlib, json, re, shutil, sys
from pathlib import Path
import bpy
sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_shader_fidelity import identity, graph, sha
from shader_fidelity_adapters import scalar_mix
from material_preview_adapters import node, wire

REVISION = '2026.12.11-native-decohill-alpha-1'
PROPERTY = '_mtb_deco_color_present'
p=argparse.ArgumentParser()
for key in ['library','audit','output']:p.add_argument('--'+key,type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);root=a.library.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
source=root/'Trackmania2020_assets.blend';source_sha=sha(source);audit=json.loads(a.audit.read_text());targets=sorted({r['material'] for r in audit});assert len(targets)==14
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
assets={x.bl_rna.identifier+':'+x.name:x for coll in [bpy.data.materials,bpy.data.worlds,bpy.data.node_groups] for x in coll if x.asset_data}
baseline={key:dict(identity=identity(x),id=x.get('tm_asset_id'),graph=graph(x)) for key,x in assets.items()}
baseline_trees={t.as_pointer():dict(name=t.name,graph=graph(t)) for t in bpy.data.node_groups}
changed_groups=set();changes=[];cache={}
for image in bpy.data.images:
    if image.source=='FILE' and image.filepath:image.filepath=bpy.path.abspath(image.filepath)
for name in targets:
    m=bpy.data.materials[name];n=m.node_tree.nodes['Deco native layer controls'];g=n.node_tree;assert g.users==1,(name,g.users)
    changed_groups.add(g.as_pointer())
    for row in [r for r in audit if r['material']==name and r['native_sha256']!=r['installed_sha256']]:
        assert row['slot']=='TBaseColor' and name.endswith('DecoHill2_asset')
        path=root/'Textures/NativeDecoHill'/row['env']/row['image'];path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():assert sha(path)==row['native_sha256']
        else:shutil.copy2(row['native'],path)
        assert sha(path)==row['native_sha256']
        if str(path) not in cache:
            image=bpy.data.images.load(str(path),check_existing=False);image.colorspace_settings.name='sRGB';image.alpha_mode='CHANNEL_PACKED';cache[str(path)]=image
        image_node=g.nodes['Native TBaseColor - mesh UV only'];previous=image_node.image.filepath;image_node.image=cache[str(path)]
        changes.append(dict(material=name,slot=row['slot'],previous=previous,path=str(path),sha256=row['native_sha256']))
    automatic=g.interface.new_socket(name='Automatic vertex alpha',in_out='INPUT',socket_type='NodeSocketFloat');automatic.default_value=1;automatic.min_value=0;automatic.max_value=1
    present=g.interface.new_socket(name='Color attribute available',in_out='INPUT',socket_type='NodeSocketFloat');present.default_value=0;present.min_value=0;present.max_value=1
    # Existing group instances retain the socket's creation-time zero default.
    n.inputs['Automatic vertex alpha'].default_value=1
    inp=next(q for q in g.nodes if q.type=='GROUP_INPUT');old_links=list(inp.outputs['Use painted vertex alpha'].links)
    selected=scalar_mix(g,inp.outputs['Automatic vertex alpha'],inp.outputs['Use painted vertex alpha'],inp.outputs['Color attribute available'])
    for link in old_links:wire(g,selected,link.to_socket)
    flag=node(m.node_tree,'ShaderNodeAttribute','Automatic Color alpha presence');flag.attribute_type='OBJECT';flag.attribute_name=PROPERTY
    wire(m.node_tree,flag.outputs['Fac'],n.inputs['Color attribute available'])
    m['tm_deco_alpha_revision']=REVISION
    m['tm_deco_layer_roles']='Projected vista Py/Pxz terrain, then native UV decoration weighted by T.alpha * Color.alpha. Missing Color exports as alpha 1. Automatic presence detection requires Materials Toolbox 0.4.28; explicit manual controls remain available.'
    hint='Native vista base + UV decoration mask. Color vertex alpha previews automatically with Toolbox 0.4.28; missing Color uses native alpha 1.'
    m.asset_data.description=(m.asset_data.description or '')+' '+hint

for key,x in assets.items():
    current=identity(x);previous=baseline[key]['identity'].copy()
    if x.name in targets:current.pop('description');previous.pop('description')
    assert current==previous,('identity/export/icon changed',key)
    assert x.get('tm_asset_id')==baseline[key]['id']
    if x.name not in targets:assert graph(x)==baseline[key]['graph'],('unrelated asset graph',key)
for t in bpy.data.node_groups:
    if t.as_pointer() not in changed_groups and t.as_pointer() in baseline_trees:assert graph(t)==baseline_trees[t.as_pointer()]['graph'],('unrelated group',t.name)
for image in bpy.data.images:
    if image.source=='FILE' and image.filepath and not image.packed_file:
        path=Path(bpy.path.abspath(image.filepath)).resolve();assert path.is_file(),path
        image.filepath='//'+path.relative_to(root).as_posix()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/source.name),compress=True,relative_remap=False)
assert sha(source)==source_sha
(out/'baseline.json').write_text(json.dumps(baseline,indent=2))
unique={(r['env'],r['image']):r for r in audit};different=[r for r in unique.values() if r['native_sha256']!=r['installed_sha256']]
(out/'build-report.json').write_text(json.dumps(dict(revision=REVISION,source_sha256=source_sha,staged_sha256=sha(out/source.name),targets=targets,image_changes=changes,native_unique_images=len(unique),native_matching_images=len(unique)-len(different),native_repaired_images=len(different),asset_ids_and_export_links_preserved=True,unrelated_graphs_preserved=True),indent=2))
print('VISTA_DECOHILL_ALPHA_STAGED',len(targets),len(changes),flush=True)
