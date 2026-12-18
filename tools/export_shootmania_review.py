"""Export isolated native/white-COLOR0/Bonus-TIAdd probes for manual game review."""
import bpy, sys, json, importlib, dataclasses, argparse, re, hashlib, shutil
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scripts=Path(bpy.utils.user_resource('SCRIPTS'));sys.path[:0]=[str(scripts/'modules'),str(scripts/'addons')]
import addon_utils
addon_utils.enable('blendermania-addon',default_set=False)
for h in list(bpy.app.handlers.load_post):
    if h.__module__.startswith('blendermania-addon'):bpy.app.handlers.load_post.remove(h)
D=importlib.import_module('blendermania-addon.utils.Dotnet');M=importlib.import_module('blendermania-addon.utils.ItemsExportV2Models');B=importlib.import_module('blendermania-addon.utils.ItemConfigBuilder')
names=['TM_Experimental_ShootMania_'+n+'_asset' for n in ['Bonus','BulletRail1Small','Rope']]
with bpy.data.libraries.load(str(a.source),link=False) as (src,dst):dst.materials=names
materials=list(dst.materials)
original=Path('C:/Users/micph/Documents/Trackmania/Items/_BlenderAssets/MaterialLib.txt');original_sha=hashlib.sha256(original.read_bytes()).hexdigest()
text=original.read_text(encoding='utf-8-sig');testtext=text
for name in ['Bonus','BulletRail1Small']:
    pattern=r'(DMaterial\(Experimental_ShootMania_'+name+r'\).*?)(?=\n\s*DMaterial\(|\nDLibrary\(|\Z)'
    testtext,n=re.subn(pattern,lambda m:m[1]+'\n        DColor0()\n',testtext,flags=re.S);assert n==1
testlib=out/'MaterialLib-COLOR0-test.txt';testlib.write_text(testtext,encoding='utf-8')
checks=[]
def export(material,suffix,materiallib,custom=False,white=False):
    for ob in list(bpy.data.objects):bpy.data.objects.remove(ob,do_unlink=True)
    bpy.ops.mesh.primitive_plane_add(size=4,rotation=(1.57079632679,0,0),location=(0,0,2))
    ob=bpy.context.object;ob.name=suffix;ob.data.materials.append(material);ob.data.uv_layers[0].name='BaseMaterial'
    # Match both native DUvLayer declarations; do not omit the lightmap input.
    if not custom:ob.data.uv_layers.new(name='Lightmap',do_init=True)
    if white:
        c=ob.data.color_attributes.new(name='Color',type='BYTE_COLOR',domain='CORNER')
        for v in c.data:v.color_srgb=(1,1,1,1)
        ob.data.color_attributes.active_color=c
    assets={};configs=B._get_material_configs([ob],assets);assert len(configs)==1
    config=dataclasses.asdict(configs[0]);assert config['Type']=='Custom' if custom else config['Type'] in (None,'Link')
    if custom:assert config['Model']=='TIAdd' and not config['Link'] and config['SelfIllumScale']==2
    else:assert config['Link']=='Experimental_ShootMania_'+('Bonus' if 'Bonus' in suffix else 'BulletRail1Small' if 'BulletRail' in suffix else 'Rope'),config
    fbx=out/(suffix+'.fbx');bpy.ops.export_scene.fbx(filepath=str(fbx),use_selection=True,object_types={'MESH'},add_leaf_bones=False)
    payload=dict(Version=1,Type='StaticObject',Collection='Stadium',AuthorName='ToolboxTest',Name=suffix,
                 Assets=[dataclasses.asdict(v) for v in assets.values()],Materials=[config],Meshes=[dict(Name=ob.name,MeshFlags='None')])
    def compact(value):
        if isinstance(value,dict):return {k:compact(v) for k,v in value.items() if v is not None}
        if isinstance(value,list):return [compact(v) for v in value]
        return value
    payload=compact(payload)
    fbx.with_suffix('.json').write_text(json.dumps(payload,indent=2))
    result=D.run_convert_fbx_to_gbx(str(fbx),str(materiallib),str(out/(suffix+'.Item.Gbx')),'',M.ItemModel.Prefab,D.OptimizationOptions(0))
    assert result.success,result.message
    checks.append(dict(name=suffix,custom=custom,white_COLOR0=white,config=config,converter_succeeded=True))
for m in materials:
    label=m.name.replace('TM_Experimental_ShootMania_','').removesuffix('_asset')
    export(m,label+'-native',original)
    if label!='Rope':export(m,label+'-native-white-COLOR0',testlib,white=True)
# Separate candidate, never replacing the library material or its native link.
m=materials[0].copy();m.name='Bonus_TIAdd_REVIEW';im=next(n.image for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and 'Bonus_I' in n.image.name)
carrier=bpy.data.materials.new('Review Bonus image carrier');carrier.use_fake_user=True
carrier.tm_asset_properties.is_asset=True;carrier.tm_asset_properties.asset_type='IMAGE';carrier.tm_asset_properties.image=im;carrier.tm_asset_properties.game_path='ShootMania/Media/Texture/Image/Bonus_I.dds'
m.link='';m.baseTexture='';m.model='TIAdd';m.gameType='Trackmania2020';m.isLibraryMaterial=False;m.usePhysicsId=True;m.physicsId='NotCollidable';m.useGameplayId=True;m.gameplayId='None'
props=m.tm_asset_properties;props.is_asset=True;props.asset_type='CUSTOMMATERIAL'
cm=props.custom_material;cm.model='TIAdd';cm.surface_material='NotCollidable';cm.gameplay_effect='None';cm.selfillum_image=carrier;cm.selfillum_scale=2;cm.uv_anims.clear()
legacy=json.loads(m.get('MAT_PROPS_AS_JSON','{}'));legacy['link']='';m['MAT_PROPS_AS_JSON']=json.dumps(legacy);m['link']=''
importlib.import_module('blendermania-addon.utils.AssetLibraryFunctions')._sync_custommaterial_preview(m)
export(m,'Bonus-static-TIAdd',original,custom=True)
assert hashlib.sha256(original.read_bytes()).hexdigest()==original_sha
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'ShootMania_Export_Probes.blend'),compress=True)
(out/'verification.json').write_text(json.dumps(dict(checks=checks,original_materiallib_unchanged=True,game_visibility='Not yet tested; converter success is not rendering proof'),indent=2))
print('SHOOTMANIA_PROBES_EXPORTED',len(checks))
