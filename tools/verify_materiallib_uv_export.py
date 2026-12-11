"""Export bounded UV fixtures through the installed V2 converter, without game edits."""
import argparse, dataclasses, importlib, json, sys, time
from pathlib import Path
import bpy, addon_utils
p=argparse.ArgumentParser()
p.add_argument('--library',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);root=a.library.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(bpy.utils.user_resource('SCRIPTS'))/'modules'))
addon_utils.enable('blendermania-addon',default_set=False)
for handler in list(bpy.app.handlers.load_post):
    if handler.__module__.startswith('blendermania-addon'):bpy.app.handlers.load_post.remove(handler)
bpy.ops.wm.open_mainfile(filepath=str(root/'Trackmania2020_assets.blend'),load_ui=False)
names=['TM_'+e+'_Deco_asset' for e in ['BlueBay','GreenCoast','RedIsland','WhiteShore']]+['TM_BlueBay_DecoHill2_asset','TM_PlatformDirt_DecoCliff_asset']
for obj in list(bpy.data.objects):bpy.data.objects.remove(obj,do_unlink=True)
scene=bpy.context.scene
F=importlib.import_module('blendermania-addon.utils.Functions');C=importlib.import_module('blendermania-addon.utils.CustomImporter')
# Route this factory-process fixture to a disposable document root. The live
# editor, installed add-on files and persistent user preferences are untouched.
sandbox=out/'Sandbox';sandbox.mkdir(exist_ok=True)
F.get_game_doc_path=lambda: sandbox.as_posix()
props=F.get_global_props();props.LI_gameType='Trackmania2020';props.LI_exportFolderType='Custom'
work=out/'Work/Items';work.mkdir(parents=True,exist_ok=True);props.ST_exportFolder_TM=work.as_posix();props.ST_materialLibPath=str(root/'MaterialLib.txt')
props.CB_icon_overwriteIcons=False;props.CB_uv_genLightMap=False;props.CB_uv_fixLightMap=False;props.CB_uv_genBaseMaterialCubeMap=False
preview_checks=[]
for name in names:
    m=bpy.data.materials[name]
    if name.endswith('_Deco_asset'):
        group=m.node_tree.nodes['Deco native layer controls'].node_tree
        node=next(n for n in group.nodes if n.type=='GROUP_INPUT')
        assert not node.outputs['BaseMaterial UV'].is_linked,(name,'Unexpected UV dependency')
        preview_checks.append(dict(material=name,base_material_uv_unused=True,preview_change_required=False))
    coll=bpy.data.collections.new(name.removeprefix('TM_').removesuffix('_asset'));scene.collection.children.link(coll)
    bpy.ops.mesh.primitive_cube_add(size=8,location=(0,0,4));obj=bpy.context.object
    for previous in list(obj.users_collection):previous.objects.unlink(obj)
    coll.objects.link(obj);obj.data.materials.append(m);obj.data.uv_layers[0].name='BaseMaterial';lm=obj.data.uv_layers.new(name='LightMap',do_init=True)
    for uv in lm.data:uv.uv=uv.uv*.5+( __import__('mathutils').Vector((.125,.25)) )
bpy.ops.wm.save_as_mainfile(filepath=str(out/'UV-Slot-Export.blend'),relative_remap=True)
result=bpy.ops.view3d.tm_export_v2(scope='VISIBLE');assert result=={'FINISHED'},result
deadline=time.monotonic()+300
while any(t.is_alive() for t in C._CONVERT_THREADS):
    if time.monotonic()>deadline:raise TimeoutError('V2 converter did not finish')
    time.sleep(.2)
updates=[]
while not C._CONVERT_QUEUE.empty():
    entry=C._CONVERT_QUEUE.get()
    if len(entry)>3:
        r=entry[3];updates.append(dict(name=r.name_raw,failed=r.convert_has_failed,message=r.item_error_message,config=dataclasses.asdict(r.config)))
assert len(updates)==len(names) and not any(r['failed'] for r in updates),updates
items=[str(path) for path in out.rglob('*.Item.Gbx')];assert len(items)==len(names),items
(out/'export-verification.json').write_text(json.dumps(dict(conversions=updates,items=items,preview_checks=preview_checks,game_rendering_verified=False),indent=2))
print('UV_SLOT_V2_EXPORT_PASSED',len(items),flush=True)
