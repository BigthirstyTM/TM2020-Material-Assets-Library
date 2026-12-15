"""Native sprite and terrain-overlay previews for Trackmania materials."""

import json
import math
from pathlib import Path

import bpy
from bpy.app.handlers import persistent
from mathutils import Vector
from .. import ui

DATA = Path(__file__).parent / 'data'
TAG = 'tm_foliage_preview'
COLLECTION = '_ignore_Trackmania Foliage Preview'
MAX_SPRITES = 12000
MAX_CANDIDATES = 160000
_source = None
_effects = None
_prepared = {}
_signatures = {}
_dirty = set()
_busy = False
_scene = None


def effect_sources():
    global _effects
    if _effects is None:
        _effects = json.loads((DATA / 'native-effects.json').read_text(encoding='utf8'))
    return _effects


def _legacy_material_routes(material):
    if material is None:
        return []
    effects = effect_sources()
    # Material assets carry their native routes as custom properties; the plain
    # link attribute only exists on materials created inside Blendermania.
    embedded = material.get('tm_foliage_datasets')
    if embedded:
        try:
            return json.loads(embedded)
        except (TypeError, ValueError):
            pass
    props = material.get('MAT_PROPS_AS_JSON')
    if props:
        try:
            link = json.loads(props).get('link')
            if link:
                return effects['links'].get(link) or []
        except (TypeError, ValueError):
            pass
    link = getattr(material, 'link', '')
    return effects['links'].get(link) or effects['assets'].get(material.name.split('.')[0], [])


def material_routes(material):
    """Prefer audited central routes over stale properties in saved assets."""
    if material is None:
        return []
    effects = effect_sources()
    keys = [getattr(material, 'link', ''), material.name.split('.')[0],
            material.name.split('.')[0].removeprefix('TM_').removesuffix('_asset')]
    try:
        keys.insert(0, json.loads(material.get('MAT_PROPS_AS_JSON', '{}')).get('link', ''))
    except (TypeError, ValueError):
        pass
    from .. import material_registry
    row = material_registry.record(material)
    routes = row['foliage_routes'] if row else next((effects['links'][key] for key in keys if key in effects['links']), None)
    if routes is None:
        routes = _legacy_material_routes(material)
    routes = list(routes)
    # This native binding disagrees with the older inferred Grass route.
    if 'GreenCoast_TrackWallInWorld' in keys or any(
            key.replace('\\', '/').endswith('GreenCoast/Media/Modifier/StadiumOnTerrain/TrackWallInWorld')
            for key in keys):
        return []
    if getattr(bpy.context.scene, 'tm_foliage_embedded_preview', False):
        extra = next((effects.get('experimental_links', {}).get(key) for key in keys
                      if effects.get('experimental_links', {}).get(key)), [])
        routes.extend(extra)
    return routes


def supported(material):
    return bool(material_routes(material))


def slots(obj):
    return {i for i, s in enumerate(obj.material_slots) if supported(s.material)}


def collection(scene):
    for c in scene.collection.children:
        if c.get(TAG):
            return c
    c = bpy.data.collections.new(COLLECTION)
    c[TAG] = True
    if hasattr(c, 'tm_collection_ignore'):
        c.tm_collection_ignore = True
    scene.collection.children.link(c)
    return c


def sprite_material(kind):
    path = DATA / effect_sources()['atlases'][kind]['file']
    name = '_ignore_TM foliage atlas ' + path.stem
    mat = bpy.data.materials.get(name)
    if mat and mat.get(TAG):
        for node in mat.node_tree.nodes:
            if node.type == 'TEX_IMAGE':
                # Saved demo files may point to a staging directory or another machine.
                node.image = bpy.data.images.load(str(path), check_existing=True)
                shader = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                if shader:
                    mat.node_tree.links.new(node.outputs['Alpha'], shader.inputs['Alpha'])
        return mat
    mat = bpy.data.materials.new(name)
    mat[TAG] = True
    mat.use_nodes = True
    mat.diffuse_color = (0.25, 0.3, 0.1, 1)
    mat.surface_render_method = 'DITHERED'
    nodes = mat.node_tree.nodes
    nodes.clear()
    tex = nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(str(path), check_existing=True)
    tex.extension = 'CLIP'
    tex.interpolation = 'Linear'
    tex.image.colorspace_settings.name = 'sRGB'
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.85
    output = nodes.new('ShaderNodeOutputMaterial')
    mat.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    # The files supply opacity, but no native sprite cutoff was recovered.
    mat.node_tree.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
    mat.node_tree.links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
    return mat


def remove_preview(obj):
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    if mesh and mesh.users == 0:
        bpy.data.meshes.remove(mesh)


def preview_objects(scene):
    return [o for o in scene.objects if o.get(TAG)]


def signature(obj):
    return (obj.data.as_pointer(), len(obj.data.vertices), len(obj.data.polygons),
            tuple(v for row in obj.matrix_world for v in row),
            bpy.context.scene.tm_foliage_embedded_preview,
            obj.hide_get(), obj.hide_render,
            tuple((s.material.as_pointer(), getattr(s.material, 'link', ''), s.material.name)
                  if s.material else None for s in obj.material_slots))


def build(obj, scene, depsgraph):
    from .surfaces import build as build_surfaces
    return build_surfaces(obj, scene, depsgraph, effect_sources(), material_routes,
                          sprite_material, MAX_SPRITES, MAX_CANDIDATES, data_dir=DATA)


def refresh(scene, force=False):
    global _busy, _scene
    if _busy:
        return
    _busy = True
    try:
        if _scene != scene.as_pointer():
            _signatures.clear()
            _scene = scene.as_pointer()
        enabled = scene.tm_foliage_enabled
        hosts = {o.name: o for o in scene.objects
                 if o.type == 'MESH' and not o.get(TAG) and slots(o)} if enabled else {}
        previews = {o.get('tm_foliage_host'): o for o in preview_objects(scene)}
        for host, preview in list(previews.items()):
            if host not in hosts:
                remove_preview(preview)
                _signatures.pop(host, None)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        for name, obj in hosts.items():
            sig = signature(obj)
            preview = previews.get(name)
            if not force and name not in _dirty and sig == _signatures.get(name) and preview:
                continue
            built = build(obj, scene, depsgraph)
            if preview:
                remove_preview(preview)
            if built:
                mesh, count, clipped = built
                preview = bpy.data.objects.new('_ignore_Foliage ' + name, mesh)
                preview[TAG] = True
                preview['tm_foliage_host'] = name
                preview['tm_foliage_count'] = count
                preview['tm_foliage_capped'] = clipped
                preview['tm_foliage_quality'] = 'Native placements and atlas; approximate crossed-sprite projection'
                collection(scene).objects.link(preview)
                if hasattr(preview, 'tm_ignore'):
                    preview.tm_ignore = True
                preview.hide_select = True
                preview.hide_render = obj.hide_render
                preview.hide_set(obj.hide_get())
            _signatures[name] = sig
        _dirty.clear()
    finally:
        _busy = False


@persistent
def changed(scene, depsgraph):
    if _busy:
        return
    for update in depsgraph.updates:
        ident = update.id
        if isinstance(ident, bpy.types.Object) and not ident.get(TAG) and ident.type == 'MESH':
            if update.is_updated_geometry:
                _dirty.add(ident.name)
        elif isinstance(ident, bpy.types.Mesh) and not ident.name.startswith('_ignore_TM foliage'):
            for obj in scene.objects:
                if obj.type == 'MESH' and obj.data == ident and not obj.get(TAG):
                    _dirty.add(obj.name)


@persistent
def loaded(_):
    _signatures.clear()
    _dirty.clear()


def tick():
    try:
        if not bpy.app.is_job_running('RENDER') and bpy.context.mode == 'OBJECT':
            refresh(bpy.context.scene)
    except Exception as exc:
        print('Trackmania foliage preview:', exc)
    return 0.75


class TM_OT_foliage_refresh(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.foliage_refresh'
    bl_label = 'Refresh Foliage Preview'
    bl_description = 'Rebuild native atlas sprites using authored sizes and per-tile placements; this is an approximate Blender preview, not export vegetation'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        refresh(context.scene, force=True)
        return {'FINISHED'}


class TM_PT_foliage(bpy.types.Panel):
    bl_label = ''
    bl_idname = 'TM_PT_foliage'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'TM Materials Toolbox'
    bl_order = 10
    bl_options = {'DEFAULT_CLOSED'}

    bl_icon = 'OUTLINER_OB_CURVES'

    def draw_header(self, context):
        ui.panel_header(self.layout, 'Foliage Preview', 'foliage')

    def draw(self, context):
        layout = self.layout
        box = layout.box()
        box.prop(context.scene, 'tm_foliage_enabled', text='Automatic foliage')
        box.prop(context.scene, 'tm_foliage_embedded_preview', text='Experimental transition placements')
        row = box.row()
        row.scale_y = 1.2
        row.operator('tm_materials_toolbox.foliage_refresh', icon='FILE_REFRESH')
        previews = preview_objects(context.scene)
        row = layout.row(align=True)
        row.label(text=f"{sum(o.get('tm_foliage_count', 0) for o in previews):,} sprites", icon='OUTLINER_OB_POINTCLOUD')
        row.label(text=f"{len(effect_sources()['material_records'])} materials", icon='MATERIAL')
        if any(o.get('tm_foliage_capped') for o in previews):
            ui.note(layout, 'Preview limit reached on a large surface.', context, icon='INFO')


CLASSES = (TM_OT_foliage_refresh, TM_PT_foliage)


def register():
    if hasattr(bpy.types.Scene, 'tm_foliage_enabled'):
        raise RuntimeError('Disable Trackmania Foliage Preview before enabling TM Materials Toolbox; both provide the same foliage preview.')
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.tm_foliage_enabled = bpy.props.BoolProperty(name='Automatic foliage preview', default=True,
        description='Generate native atlas sprite previews for supported mesh materials; placement and game mask filtering remain approximations')
    bpy.types.Scene.tm_foliage_embedded_preview = bpy.props.BoolProperty(
        name='Experimental transition placements', default=False,
        description='Include authored placements embedded in transition textures. Combination and filtering in the game are not verified')
    bpy.app.handlers.depsgraph_update_post.append(changed)
    bpy.app.handlers.load_post.append(loaded)
    if not bpy.app.background:
        bpy.app.timers.register(tick, first_interval=1, persistent=True)


def unregister():
    if bpy.app.timers.is_registered(tick):
        bpy.app.timers.unregister(tick)
    for handler, func in ((bpy.app.handlers.depsgraph_update_post, changed),
                          (bpy.app.handlers.load_post, loaded)):
        if func in handler:
            handler.remove(func)
    for scene in bpy.data.scenes:
        for obj in preview_objects(scene):
            remove_preview(obj)
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
    del bpy.types.Scene.tm_foliage_embedded_preview
    del bpy.types.Scene.tm_foliage_enabled
    _signatures.clear()
