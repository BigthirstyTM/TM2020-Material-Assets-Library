"""Background update checks and verified native extension replacement.

Workers use no bpy calls. Installation runs from a main-thread timer after the
button's operator has returned, so Blender can unregister the old classes.
"""
import hashlib
import importlib
import io
import json
from pathlib import Path, PurePosixPath
import queue
import re
import shutil
import sys
import tempfile
import threading
import time
import tomllib
import urllib.parse
import urllib.request
import zipfile

import bpy
from . import ui

INDEX='https://bigthirstytm.github.io/TM2020-Material-Assets-Library/materials-toolbox/index.json'
DOWNLOAD_PREFIX='https://github.com/BigthirstyTM/TM2020-Material-Assets-Library/releases/download/'
PACKAGE=__package__
STATE={'phase':'idle','message':'','entry':None}
_events=queue.Queue()
_alive=False
_busy=False
_last_check=0.


def installed_version():
    return tomllib.loads((Path(__file__).parent/'blender_manifest.toml').read_text(encoding='utf-8'))['version']


def version(value):
    if not re.fullmatch(r'\d+\.\d+\.\d+',value):raise ValueError('Unsupported version format')
    return tuple(map(int,value.split('.')))


def update_entry(raw, current=None, blender_version=None):
    data=json.loads(raw)
    rows=[r for r in data.get('data',[]) if r.get('id')=='materials_toolbox']
    if len(rows)!=1:raise ValueError('The update listing must contain exactly one TM Materials Toolbox')
    row=rows[0];target=version(row['version'])
    if target<=version(current or installed_version()):return None
    bv=blender_version or bpy.app.version[:3]
    if version(row.get('blender_version_min','5.3.0'))>tuple(bv):raise ValueError('The update requires a newer Blender version')
    if row.get('blender_version_max') and tuple(bv)>=version(row['blender_version_max']):raise ValueError('The update does not support this Blender version')
    url=row.get('archive_url','')
    if not url.startswith(DOWNLOAD_PREFIX) or not urllib.parse.urlsplit(url).path.endswith('.zip'):
        raise ValueError('Unexpected update download URL')
    if not re.fullmatch(r'sha256:[0-9a-f]{64}',row.get('archive_hash','')):raise ValueError('Missing update checksum')
    if not isinstance(row.get('archive_size'),int) or not 0<row['archive_size']<=128*1024*1024:raise ValueError('Invalid update download size')
    return row


class HTTPSRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        parsed=urllib.parse.urlsplit(newurl)
        if parsed.scheme!='https' or parsed.hostname not in ('github.com','release-assets.githubusercontent.com','objects.githubusercontent.com','bigthirstytm.github.io'):
            raise ValueError('Unexpected download redirect')
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def fetch(url,limit):
    request=urllib.request.Request(url,headers={'User-Agent':'Materials-Toolbox-Updater','Cache-Control':'no-cache'})
    with urllib.request.build_opener(HTTPSRedirect()).open(request,timeout=30) as response:
        result=response.read(limit+1)
    if len(result)>limit:raise ValueError('Update response exceeded the expected size')
    return result


def validate_archive(path,entry):
    raw=path.read_bytes()
    if len(raw)!=entry['archive_size'] or hashlib.sha256(raw).hexdigest()!=entry['archive_hash'][7:]:raise ValueError('Update download checksum or size does not match')
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        seen=set();total=0
        for item in archive.infolist():
            name=item.filename
            if '\\' in name or ':' in name or name.startswith('/') or '..' in PurePosixPath(name).parts or name in seen:raise ValueError('Unsafe update archive path')
            seen.add(name);total+=item.file_size
            if (item.external_attr>>16)&0o170000==0o120000:raise ValueError('Update archive contains a symbolic link')
        if total>256*1024*1024:raise ValueError('Update archive expands beyond its size limit')
        manifest=tomllib.loads(archive.read('blender_manifest.toml').decode('utf-8'))
        if manifest.get('id')!='materials_toolbox' or manifest.get('version')!=entry['version']:raise ValueError('Update package identity or version does not match')
    return manifest


def redraw():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:area.tag_redraw()


def allowed():
    return bool(bpy.app.online_access)


def emit(kind,value):
    if _alive:_events.put((kind,value))
    elif kind=='download':shutil.rmtree(value[0].parent,ignore_errors=True)


def ensure_timer(first_interval=.1):
    """Keep result processing alive across file loads and recover lost timers."""
    if _alive and not bpy.app.timers.is_registered(tick):
        bpy.app.timers.register(tick,first_interval=first_interval,persistent=True)


def request_check():
    global _busy,_last_check
    ensure_timer()
    if _busy:return False
    if not allowed():
        STATE.update(phase='error',message='Enable Blender Online Access to check for updates');return False
    current=installed_version();bv=tuple(bpy.app.version[:3])
    STATE.update(phase='checking',message='Checking for updates...');_busy=True;_last_check=time.monotonic()
    def worker():
        try:emit('check',update_entry(fetch(INDEX+'?check='+str(time.time_ns()),1024*1024),current,bv))
        except Exception as error:emit('error',str(error))
    threading.Thread(target=worker,daemon=True,name='TM Materials Toolbox update check').start()
    return True


def request_download():
    global _busy
    if _busy or STATE.get('entry') is None:return False
    if not allowed():
        STATE.update(phase='error',message='Enable Blender Online Access to download updates');return False
    entry=dict(STATE['entry']);STATE.update(phase='downloading',message='Downloading and verifying '+entry['version']+'...');_busy=True
    def worker():
        directory=Path(tempfile.mkdtemp(prefix='materials-toolbox-update-'))
        try:
            path=directory/'materials_toolbox.zip';path.write_bytes(fetch(entry['archive_url'],entry['archive_size']))
            validate_archive(path,entry);emit('download',(path,entry))
        except Exception as error:
            shutil.rmtree(directory,ignore_errors=True);emit('error',str(error))
    threading.Thread(target=worker,daemon=True,name='TM Materials Toolbox update download').start()
    return True


def snapshot(package):
    scenes=[];palettes=[];clocks=[]
    for scene in bpy.data.scenes:
        values={}
        for prop in scene.bl_rna.properties:
            if prop.identifier=='mtb_uv_scale':continue  # Derived from mesh UV state; setter edits geometry.
            if prop.identifier.startswith('mtb_') or prop.identifier=='tm_foliage_enabled':
                value=getattr(scene,prop.identifier)
                values[prop.identifier]=list(value) if getattr(prop,'is_array',False) else value
        scenes.append((scene,values,bool(package.foliage.preview_objects(scene))))
    for material in bpy.data.materials:
        if material.library or package.settings.BACKUP not in material:continue
        backup=material[package.settings.BACKUP];sockets=[]
        for key in json.loads(backup):
            if key.startswith('socket:'):
                name,direction,index=json.loads(key[7:]);node=material.node_tree.nodes.get(name)
                socket=(node.inputs if direction=='in' else node.outputs)[index] if node else None
            else:
                node=material.node_tree.nodes.get(key);socket=node.outputs[0] if node else None
            if socket:
                value=socket.default_value;sockets.append((key,list(value) if hasattr(value,'__len__') and not isinstance(value,str) else value))
        palettes.append((material,backup,sockets))
    for tree in package.animation.connected_trees():
        drivers=[]
        for fc in tree.animation_data.drivers:
            variables=[(v.name,v.targets[0].context_property,v.targets[0].data_path) for v in fc.driver.variables if v.name.startswith('mtb_')]
            if variables:drivers.append((fc.data_path,fc.array_index,fc.driver.expression,variables))
        clocks.append((tree,tree[package.animation.BACKUP],drivers))
    windows=set(package.settings._palette_windows)
    return scenes,palettes,clocks,windows


def restore(package,saved):
    scenes,palettes,clocks,windows=saved
    for scene,values,had_foliage in scenes:
        for name,value in values.items():
            if hasattr(scene,name):setattr(scene,name,value)
    for material,backup,sockets in palettes:
        for key,value in sockets:
            if key.startswith('socket:'):
                name,direction,index=json.loads(key[7:]);node=material.node_tree.nodes.get(name)
                if node:(node.inputs if direction=='in' else node.outputs)[index].default_value=value
            else:
                node=material.node_tree.nodes.get(key)
                if node:node.outputs[0].default_value=value
        material[package.settings.BACKUP]=backup
    for tree,backup,drivers in clocks:
        for path,index,expression,variables in drivers:
            fc=next((f for f in tree.animation_data.drivers if f.data_path==path and f.array_index==index),None)
            if fc is None:continue
            for variable in list(fc.driver.variables):
                if variable.name.startswith('mtb_'):fc.driver.variables.remove(variable)
            for name,context_property,data_path in variables:
                v=fc.driver.variables.new();v.name=name;v.type='CONTEXT_PROP';v.targets[0].context_property=context_property;v.targets[0].data_path=data_path
            fc.driver.expression=expression
        tree[package.animation.BACKUP]=backup;tree.update_tag()
    package.settings._palette_windows.update(windows & {w.as_pointer() for w in bpy.context.window_manager.windows})
    for scene,values,had_foliage in scenes:
        if had_foliage:
            with bpy.context.temp_override(scene=scene,view_layer=scene.view_layers[0]):package.foliage.refresh(scene,force=True)


def native_install(path,repo):
    return bpy.ops.extensions.package_install_files('EXEC_DEFAULT',filepath=str(path),repo=repo,enable_on_install=True)


def install_verified(path,entry):
    """Native installer unloads/reimports all modules, with rollback on failure."""
    validate_archive(path,entry)
    import addon_utils
    parts=PACKAGE.split('.')
    if len(parts)!=3 or parts[0]!='bl_ext':raise RuntimeError('Install TM Materials Toolbox as a Blender extension to use in-app updates')
    repo=parts[1];package=sys.modules[PACKAGE]
    if version(entry['version'])<=version(installed_version()):raise ValueError('This update is no longer newer than the installed version')
    saved=snapshot(package);directory=Path(tempfile.mkdtemp(prefix='materials-toolbox-rollback-'));backup=directory/'previous.zip'
    with zipfile.ZipFile(backup,'w',zipfile.ZIP_DEFLATED) as archive:
        for file in Path(package.__file__).parent.rglob('*'):
            if file.is_file() and '__pycache__' not in file.parts:archive.write(file,file.relative_to(Path(package.__file__).parent).as_posix())
    keep_backup=False
    try:
        result=native_install(path,repo)
        new=sys.modules.get(PACKAGE)
        if result!={'FINISHED'} or new is None or not addon_utils.check(PACKAGE)[1] or new.updater.installed_version()!=entry['version']:
            raise RuntimeError('Blender could not activate the updated extension')
        restore(new,saved)
        new.updater.STATE.update(phase='current',entry=None,message='Updated to '+entry['version']+' - no restart needed')
        redraw()
        return new
    except Exception as error:
        try:
            native_install(backup,repo)
            previous=sys.modules.get(PACKAGE)
            if previous is None or not addon_utils.check(PACKAGE)[1]:raise RuntimeError('Previous version could not be re-enabled')
            restore(previous,saved)
            previous.updater.STATE.update(phase='error',message='Update failed; previous version restored: '+str(error),entry=None)
        except Exception as rollback_error:
            keep_backup=True
            # Keep the verified old ZIP for a manual install if native rollback
            # fails as well. Never discard the only recoverable previous package.
            raise RuntimeError('Update failed. Previous ZIP retained at '+str(backup)+': '+str(rollback_error)) from error
        else:
            shutil.rmtree(directory,ignore_errors=True)
        raise
    finally:
        if not keep_backup:shutil.rmtree(directory,ignore_errors=True)


def install_callback(path,entry):
    try:
        if not _alive or not allowed():return None
        install_verified(path,entry)
    except Exception as error:
        current=sys.modules.get(PACKAGE)
        if current and hasattr(current,'updater') and not current.updater.STATE['message'].startswith('Update failed; previous version restored:'):
            current.updater.STATE.update(phase='error',message=str(error))
        print('TM Materials Toolbox update:',error)
    finally:shutil.rmtree(path.parent,ignore_errors=True)
    return None


def drain():
    global _busy
    while True:
        try:kind,value=_events.get_nowait()
        except queue.Empty:break
        _busy=False
        if not _alive:
            if kind=='download':shutil.rmtree(value[0].parent,ignore_errors=True)
            continue
        if kind=='error':STATE.update(phase='error',message=value)
        elif kind=='check':STATE.update(phase='ready' if value else 'current',entry=value,message='Update available: '+value['version'] if value else 'TM Materials Toolbox is up to date')
        elif kind=='download':
            if not allowed():
                shutil.rmtree(value[0].parent,ignore_errors=True);STATE.update(phase='error',message='Online Access was disabled; update cancelled')
            else:
                STATE.update(phase='installing',message='Installing update...')
                path,entry=value
                bpy.app.timers.register(lambda:install_callback(path,entry),first_interval=.1,persistent=True)
        redraw()


def tick():
    if not _alive:return None
    drain()
    preferences=bpy.context.preferences.addons.get(PACKAGE)
    auto=preferences.preferences.auto_check if preferences else False
    if auto and allowed() and not _busy and STATE['phase']!='installing' and (_last_check==0. or time.monotonic()-_last_check>3600):request_check()
    return .5


def panel_preferences_changed(self, context):
    from . import panel_focus
    panel_focus.reset()


class MTB_Preferences(bpy.types.AddonPreferences):
    bl_idname=PACKAGE
    auto_check:bpy.props.BoolProperty(name='Automatically check for Toolbox updates',default=True)
    texture_quality_default:bpy.props.EnumProperty(name='Default Texture Quality', default='2048',
        items=[(str(n),str(n)+' px','Native mip level; longest side, preserving aspect ratio',n+100) for n in (512,)]+[('1024','Low - 1K','',0),('2048','Medium - 2K','',1),('ORIGINAL','Original','',2)],
        description='Quality for newly added native preview materials; custom export textures are unchanged')
    preview_game_sides:bpy.props.BoolProperty(name='Backface Culling (Native)', default=False,
        description='Preview audited native shader sides in Material Preview / Eevee. Unknown and linked materials stay unchanged. Restore original culling when disabled; no mesh, shader-node or export edits. Cycles and Solid mode are not affected',
        update=lambda self, context: importlib.import_module(__package__+'.sidedness').changed(self, context))
    classic_panel_layout:bpy.props.BoolProperty(name='Original Panel Layout', default=True,
        description='Restore the original native Blender panels exactly. Turn off for the optional smart layout with automatic panel focus',
        update=panel_preferences_changed)
    auto_focus_panels:bpy.props.BoolProperty(name='Auto-collapse / Focus', default=False,
        description='Smart layout only. Manually opening a Toolbox section closes the others. With Auto-open Material Tools enabled, material changes open all matching sections as a group; a manual open then focuses one section',
        update=panel_preferences_changed)
    auto_material_panels:bpy.props.BoolProperty(name='Auto-open Material Tools', default=False,
        description='Smart layout only. When selecting a mesh or applying a material, open all matching material tools without changing the material or activating paint mode',
        update=panel_preferences_changed)
    def draw(self,context):
        self.layout.prop(self,'classic_panel_layout')
        options=self.layout.column()
        options.enabled=not self.classic_panel_layout
        options.prop(self,'auto_focus_panels')
        options.prop(self,'auto_material_panels')
        self.layout.prop(self,'preview_game_sides')
        self.layout.prop(self,'auto_check')
        self.layout.prop(self,'texture_quality_default')


class MTB_OT_check_update(bpy.types.Operator):
    bl_idname='tm_materials_toolbox.check_update'
    bl_label='Check for Updates'
    bl_description='Check the official TM Materials Toolbox repository; requires Blender Online Access'
    def execute(self,context):request_check();redraw();return {'FINISHED'}


class MTB_OT_install_update(bpy.types.Operator):
    bl_idname='tm_materials_toolbox.install_update'
    bl_label='Update TM Materials Toolbox'
    bl_description='Download the verified update and reload TM Materials Toolbox using the Blender extension installer without restarting Blender'
    @classmethod
    def poll(cls,context):return not _busy and STATE['phase']=='ready' and allowed()
    def execute(self,context):request_download();redraw();return {'FINISHED'}


class MTB_PT_updates(bpy.types.Panel):
    bl_label=''
    bl_idname='MTB_PT_updates'
    bl_space_type='VIEW_3D';bl_region_type='UI';bl_category='TM Materials Toolbox';bl_order=1
    bl_icon='FILE_REFRESH'
    def draw_header(self,context):
        ui.panel_header(self.layout, 'Updates', 'updates')

    def draw(self,context):
        ensure_timer()
        layout=self.layout;layout.use_property_decorate=False
        if STATE['phase']=='ready':
            ui.badge(layout,'New version available','update')
            row=layout.row();row.alert=True;row.scale_y=1.35
            row.operator(MTB_OT_install_update.bl_idname,text='Update to '+STATE['entry']['version'],icon='IMPORT')
        else:
            row=layout.row();row.enabled=not _busy and STATE['phase']!='installing';row.operator(MTB_OT_check_update.bl_idname,icon='FILE_REFRESH')
        if STATE['message']:
            # Wrapped labels keep network errors from widening the sidebar.
            ui.note(layout,STATE['message'],context)
        preferences=context.preferences.addons.get(PACKAGE)
        if preferences:layout.prop(preferences.preferences,'auto_check')
        if not allowed():ui.note(layout,'Enable Online Access in Preferences.',context,icon='INFO')


CLASSES=(MTB_Preferences,MTB_OT_check_update,MTB_OT_install_update,MTB_PT_updates)


def register():
    global _alive
    _alive=True
    for cls in CLASSES:bpy.utils.register_class(cls)
    if not bpy.app.background:ensure_timer(first_interval=15.)


def unregister():
    global _alive
    _alive=False
    if bpy.app.timers.is_registered(tick):bpy.app.timers.unregister(tick)
    for cls in reversed(CLASSES):bpy.utils.unregister_class(cls)

