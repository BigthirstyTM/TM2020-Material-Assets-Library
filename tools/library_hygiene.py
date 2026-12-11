"""Portable material metadata and personal-path checks shared by release builders."""
import json,re,socket
from pathlib import Path

WARP_ORIGINALS={f'Warp{x}' for x in ('Ceiling','Details','Glass','Technic','Wall2','Wall')}
PRIVATE_TOKENS={Path.home().name,socket.gethostname()}
if 'scratch' in Path.cwd().parts:PRIVATE_TOKENS.add(Path.cwd().name)
PRIVATE_TOKENS={x for x in PRIVATE_TOKENS if len(x)>3}
PRIVATE=re.compile(r'(?i)(?:[a-z]:[/\\]+Users[/\\]+|/Users/|/home/|\.t3[/\\]+scratch|'+ '|'.join(re.escape(x) for x in PRIVATE_TOKENS)+')')

def register_export_properties():
    # Blender 5 stores registered RNA properties separately from ID custom
    # properties. Material['gameType'] alone does not set Material.gameType.
    import bpy
    for name in ('baseTexture','link','physicsId','gameplayId','libraryEnvironment'):
        if not hasattr(bpy.types.Material,name):setattr(bpy.types.Material,name,bpy.props.StringProperty(default=''))
    for name in ('usePhysicsId','useGameplayId','useColor','isLibraryMaterial'):
        if not hasattr(bpy.types.Material,name):setattr(bpy.types.Material,name,bpy.props.BoolProperty(default=False))
    for name,values in [('gameType',('ManiaPlanet','Trackmania2020')),('model',('TDSN','TDOSN','TDOBSN','TDSNI','TDSNI_Night','TIAdd')),('environment',('Stadium','Canyon','Valley','Lagoon','Storm','Common'))]:
        if not hasattr(bpy.types.Material,name):setattr(bpy.types.Material,name,bpy.props.EnumProperty(items=[(v,v,v) for v in values],default=values[0]))
    if not hasattr(bpy.types.Material,'surfaceColor'):
        bpy.types.Material.surfaceColor=bpy.props.FloatVectorProperty(size=3,subtype='COLOR',default=(0.0,0.319,0.855))

def clean(value):
    if isinstance(value,str):
        try:
            decoded=json.loads(value)
        except (ValueError,TypeError):decoded=None
        if isinstance(decoded,(dict,list)):
            return json.dumps(clean(decoded),ensure_ascii=False)
        normalized=value.replace('\\','/')
        normalized=re.sub('/+','/',normalized)
        if normalized.startswith('/Textures/'):return '/'+normalized
        # Keep the distributable texture layout, never a build-machine prefix.
        if re.search(r'(?i)(?:^[a-z]:/|^/Users/|^/home/)',normalized) or PRIVATE.search(value):
            marker=re.search(r'(?i)(?:^|/)Textures/',normalized)
            if marker:return '//Textures/'+normalized[marker.end():]
            return ''
        if value.startswith('//'):return '//'+normalized.lstrip('/')
        return value
    if isinstance(value,dict):return {k:clean(v) for k,v in value.items()}
    if isinstance(value,list):return [clean(v) for v in value]
    return value

def clean_properties(block,include_system=True):
    get_system=getattr(block,'bl_system_properties_get',None)
    if get_system and include_system:
        system=get_system()
        if system is not None:clean_properties(system,False)
    weak=getattr(block,'library_weak_reference',None)
    if weak is not None:
        weak.filepath=''
        weak.id_name=''
    for key in list(block.keys()):
        value=block[key]
        if isinstance(value,str):block[key]=clean(value)
        elif hasattr(value,'keys'):clean_properties(value,False)

def clean_packed_paths(image):
    for packed in image.packed_files:
        packed.filepath=image.filepath

def sanitize_current_data():
    import bpy
    for collection in bpy.data.bl_rna.properties:
        if collection.type!='COLLECTION':continue
        for block in getattr(bpy.data,collection.identifier):
            if isinstance(block,bpy.types.ID):clean_properties(block)
    for material in bpy.data.materials:normalize_material(material)
    for tree in list(bpy.data.node_groups)+[m.node_tree for m in bpy.data.materials if m.node_tree]+[w.node_tree for w in bpy.data.worlds if w.node_tree]:
        clean_properties(tree)
        for node in tree.nodes:clean_properties(node)
    for image in bpy.data.images:
        if image.packed_file:image.filepath=clean(image.filepath)
        clean_packed_paths(image)
    for scene in bpy.data.scenes:
        # Blender's fixed-size render path buffer can retain the old path past
        # its new null terminator. Overwrite the whole buffer before shortening.
        scene.render.filepath='/'*1023
        scene.render.filepath='//renders/'

def normalize_material(material):
    register_export_properties()
    clean_properties(material)
    props=json.loads(material.get('MAT_PROPS_AS_JSON','{}'))
    for key in ('physicsId','gameplayId','usePhysicsId','useGameplayId','useColor','isLibraryMaterial','libraryEnvironment','model','environment'):
        props[key]=getattr(material,key)
    props['surfaceColor']=list(material.surfaceColor)
    props.update(name=material.name,gameType='Trackmania2020')
    # Native linked materials must export through Link, not a custom texture route.
    link=material.link or material.get('link',props.get('link',''))
    props['link']=link
    material['gameType']=1  # Blendermania getGameTypes: ManiaPlanet=0, Trackmania2020=1.
    material.gameType='Trackmania2020'
    material.link=link
    material.baseTexture='' if link else clean(material.baseTexture)
    material['baseTexture']=material.baseTexture
    props['baseTexture']=material.baseTexture
    material['MAT_PROPS_AS_JSON']=json.dumps(clean(props),ensure_ascii=False)
    system=material.bl_system_properties_get()
    if system is not None and 'MAT_PROPS_AS_JSON' in system:
        system['MAT_PROPS_AS_JSON']=material['MAT_PROPS_AS_JSON']

def filter_materiallib(text):
    removed=[]
    def replace(match):
        if match[1] in WARP_ORIGINALS:
            removed.append(match[1]);return ''
        return match[0]
    text=re.sub(r'(?m)^[ \t]*DMaterial\(([^)]+)\).*?(?=^[ \t]*DMaterial\(|^[ \t]*DLibrary\(|\Z)',replace,text,flags=re.S)
    for alias in WARP_ORIGINALS:
        assert not re.search(r'DMaterial\('+re.escape(alias)+r'\)',text)
        assert re.search(r'DMaterial\('+re.escape(alias)+r'_WithLightmap\)',text),alias
    # These four native Deco materials are fully projected. Hill/Hill2 retain
    # their authored UV decoration layer and must not enter this allowlist.
    def projected_deco(match):
        if match[1] in {e+'_Deco' for e in ('BlueBay','GreenCoast','RedIsland','WhiteShore')}:
            return re.sub(r'^[ \t]*DUvLayer\s*\(\s*BaseMaterial\s*,\s*\d+\s*\)[ \t]*\n', '', match[0], flags=re.M)
        return match[0]
    text=re.sub(r'(?m)^[ \t]*DMaterial\(([^)]+)\).*?(?=^[ \t]*DMaterial\(|^[ \t]*DLibrary\(|\Z)',projected_deco,text,flags=re.S)
    from materiallib_uv_indices import normalize
    text, _ = normalize(text)
    return text,removed
