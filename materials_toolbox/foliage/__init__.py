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
    groups = [m.node_group for m in obj.modifiers if m.type == 'NODES' and m.node_group]
    bpy.data.objects.remove(obj, do_unlink=True)
    if mesh and mesh.users == 0:
        bpy.data.meshes.remove(mesh)
    for group in groups:
        if group.users == 0:
            bpy.data.node_groups.remove(group)


def preview_objects(scene):
    return [o for o in scene.objects if o.get(TAG)]


def signature(obj):
    scene = bpy.context.scene
    return (obj.data.as_pointer(), len(obj.data.vertices), len(obj.data.polygons),
            tuple(v for row in obj.matrix_world for v in row),
            bpy.context.scene.tm_foliage_embedded_preview,
            scene.tm_foliage_show_sprites, scene.tm_foliage_show_points,
            scene.tm_foliage_marker_size, scene.tm_foliage_scatter_enabled,
            scene.tm_foliage_scatter_object.as_pointer() if scene.tm_foliage_scatter_object else 0,
            scene.tm_foliage_scatter_scale, scene.tm_foliage_scatter_align,
            scene.tm_foliage_follow_mask, scene.tm_foliage_mask_cutoff,
            scene.tm_foliage_species, scene.tm_foliage_source_transform,
            obj.hide_get(), obj.hide_render,
            tuple((s.material.as_pointer(), getattr(s.material, 'link', ''), s.material.name)
                  if s.material else None for s in obj.material_slots))


def build(obj, scene, depsgraph, point_sink=None):
    from .surfaces import build as build_surfaces
    return build_surfaces(obj, scene, depsgraph, effect_sources(), material_routes,
                          sprite_material, MAX_SPRITES, MAX_CANDIDATES, data_dir=DATA,
                          point_sink=point_sink, build_sprites=scene.tm_foliage_show_sprites)


def add_preview(scene, host, mesh, role, count, clipped):
    preview = bpy.data.objects.new('_ignore_Foliage ' + role + ' ' + host.name, mesh)
    preview[TAG] = True
    preview['tm_foliage_host'] = host.name
    preview['tm_foliage_role'] = role
    preview['tm_foliage_count'] = count if role == 'sprites' else 0
    preview['tm_foliage_capped'] = clipped
    preview['tm_foliage_quality'] = 'Approximate Blender placements; native game generation unverified'
    collection(scene).objects.link(preview)
    if hasattr(preview, 'tm_ignore'):
        preview.tm_ignore = True
    preview.hide_select = True
    preview.hide_render = host.hide_render or role == 'markers' or (role == 'sprites' and not scene.tm_foliage_show_sprites)
    preview.hide_set(host.hide_get() or (role == 'sprites' and not scene.tm_foliage_show_sprites))
    if role == 'markers':
        preview.display_type = 'WIRE'
        preview.show_in_front = True
    return preview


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
                 if o.type == 'MESH' and not o.get(TAG) and slots(o)
                 and not (scene.tm_foliage_scatter_enabled and o == scene.tm_foliage_scatter_object)} if enabled else {}
        previews = {}
        for preview in preview_objects(scene):
            previews.setdefault(preview.get('tm_foliage_host'), []).append(preview)
        for host, helpers in list(previews.items()):
            if host not in hosts:
                for helper in helpers:
                    remove_preview(helper)
                _signatures.pop(host, None)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        for name, obj in hosts.items():
            sig = signature(obj)
            helpers = previews.get(name, [])
            if not force and name not in _dirty and sig == _signatures.get(name) and helpers:
                continue
            points = []
            built = build(obj, scene, depsgraph, point_sink=points)
            for helper in helpers:
                remove_preview(helper)
            if built:
                mesh, count, clipped = built
                add_preview(scene, obj, mesh, 'sprites', count, clipped)
                from . import scatter
                if scene.tm_foliage_show_points:
                    add_preview(scene, obj, scatter.markers(points, scene.tm_foliage_marker_size), 'markers', count, clipped)
                if scene.tm_foliage_scatter_enabled and scene.tm_foliage_scatter_object:
                    helper = add_preview(scene, obj, scatter.instances(points, scene), 'scatter', count, clipped)
                    scatter.attach_instances(helper, scene)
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
        if not bpy.app.is_job_running('RENDER') and bpy.context.mode in {'OBJECT', 'PAINT_VERTEX'}:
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
        from . import game_rendering
        game_rendering.draw(layout, context)
        box = layout.box()
        box.prop(context.scene, 'tm_foliage_enabled', text='Automatic foliage')
        box.prop(context.scene, 'tm_foliage_embedded_preview', text='Experimental transition placements')
        box.prop(context.scene, 'tm_foliage_source_transform', text='Source texture transform (preview)')
        box.prop(context.scene, 'tm_foliage_follow_mask', text='Follow surface mask (preview)')
        if context.scene.tm_foliage_follow_mask:
            box.prop(context.scene, 'tm_foliage_mask_cutoff', text='Visibility cutoff (preview)')
        box.prop(context.scene, 'tm_foliage_species', text='Species (preview)')
        obj = context.object
        if obj and obj.type == 'MESH':
            from .. import vertex_alpha_tools
            if 'ALPHA' in vertex_alpha_tools.available_channels(obj.active_material):
                paint = layout.box()
                paint.prop(context.scene, 'mtb_vertex_alpha_target', text='Surface alpha')
                paint.operator('tm_materials_toolbox.paint_alpha_target', text='Paint surface alpha', icon='BRUSH_DATA')
                op = paint.operator('tm_materials_toolbox.vertex_alpha', text='Fill selection alpha', icon='TPAINT_HLT')
                op.action = 'FILL'
        box.operator('tm_materials_toolbox.foliage_report', text='Export native data report', icon='FILE_TEXT')
        display = box.column(align=True)
        display.prop(context.scene, 'tm_foliage_show_sprites', text='Show foliage sprites')
        display.prop(context.scene, 'tm_foliage_show_points', text='Show placement markers')
        if context.scene.tm_foliage_show_points:
            display.prop(context.scene, 'tm_foliage_marker_size', text='Marker size')
        scatter_box = layout.box()
        scatter_box.prop(context.scene, 'tm_foliage_scatter_enabled', text='Instance custom geometry')
        if context.scene.tm_foliage_scatter_enabled:
            scatter_box.prop(context.scene, 'tm_foliage_scatter_object', text='Source object')
            scatter_box.prop(context.scene, 'tm_foliage_scatter_scale', text='Scale')
            scatter_box.prop(context.scene, 'tm_foliage_scatter_align', text='Align to surface')
        row = box.row()
        row.scale_y = 1.2
        row.operator('tm_materials_toolbox.foliage_refresh', icon='FILE_REFRESH')
        previews = preview_objects(context.scene)
        row = layout.row(align=True)
        row.label(text=f"{sum(o.get('tm_foliage_count', 0) for o in previews):,} placements", icon='OUTLINER_OB_POINTCLOUD')
        row.label(text=f"{len(effect_sources()['material_records'])} materials", icon='MATERIAL')
        if any(o.get('tm_foliage_capped') for o in previews):
            ui.note(layout, 'Preview limit reached on a large surface.', context, icon='INFO')


class TM_OT_foliage_report(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.foliage_report'
    bl_label = 'Export Native Foliage Data'
    bl_description = 'Save the active material routes, native placement records, models, transforms and known export limitations to a JSON report'
    filepath: bpy.props.StringProperty(subtype='FILE_PATH')

    def invoke(self, context, event):
        self.filepath = str(Path(bpy.path.abspath('//')) / 'foliage-native-report.json')
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        obj = context.object
        if not obj or obj.type != 'MESH' or not obj.active_material:
            self.report({'WARNING'}, 'Select a mesh with an active foliage material')
            return {'CANCELLED'}
        routes = material_routes(obj.active_material)
        data = effect_sources()
        sets = {r['dataset']: data['datasets'][r['dataset']] for r in routes}
        models = {name: data['models'][name] for d in sets.values() for name in d['models']}
        report = dict(material=obj.active_material.name, routes=routes, datasets=sets, models=models,
            decoded_resource_data=True, exact_native_spawn_positions_verified=False,
            export=dict(surface_vertex_alpha='Color attribute: supported material/exporter required',
                force_generation='No proven serializable item control', species_override='Blender preview only',
                mask_bypass='Blender preview only', custom_instances='Blender preview only; excluded from item export'),
            unresolved=['Native density samples and candidate key provenance', 'RandomInstances generation consumer',
                        'Runtime instance transform and cache selection', 'Exact mask rejection and spawn coverage'])
        try:
            Path(self.filepath).write_text(json.dumps(report, indent=2), encoding='utf-8')
        except OSError as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}
        self.report({'INFO'}, 'Native foliage report saved')
        return {'FINISHED'}


CLASSES = (TM_OT_foliage_refresh, TM_OT_foliage_report, TM_PT_foliage)


def register():
    if hasattr(bpy.types.Scene, 'tm_foliage_enabled'):
        raise RuntimeError('Disable Trackmania Foliage Preview before enabling TM Materials Toolbox; both provide the same foliage preview.')
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.tm_foliage_enabled = bpy.props.BoolProperty(name='Automatic foliage preview', default=True,
        description='Generate native atlas sprite previews for supported mesh materials; placement and game mask filtering remain approximations')
    bpy.types.Scene.tm_foliage_source_transform = bpy.props.BoolProperty(default=True,
        description='Apply the source texture rotation and signed scale in the world placement preview, matching the source-informed material projection convention. Native runtime transforms remain unverified; not exported')
    bpy.types.Scene.tm_foliage_follow_mask = bpy.props.BoolProperty(default=True,
        description='Filter preview points through the surface overlay alpha and painted Color alpha. Disabling reveals candidates; this does not bypass the native game mask or change export')
    bpy.types.Scene.tm_foliage_mask_cutoff = bpy.props.FloatProperty(default=0.5, min=0, max=1,
        description='Preview visibility threshold, not a recovered native spawn threshold. Not exported')
    species = sorted({m['group'] for m in effect_sources()['models'].values() if m.get('mode') == 'sprite' and m.get('group')})
    bpy.types.Scene.tm_foliage_species = bpy.props.EnumProperty(items=[('ALL', 'All native species', 'Show every native sprite model in the material dataset')] +
        [(s, s, 'Filter the Blender preview to this native sprite group; does not replace the game material dataset') for s in species],
        default='ALL', description='Native species filter for the Blender preview only. The native material selects the game foliage dataset')
    bpy.types.Scene.tm_foliage_embedded_preview = bpy.props.BoolProperty(
        name='Experimental transition placements', default=False,
        description='Include authored placements embedded in transition textures. Combination and filtering in the game are not verified')
    from .scatter import source_poll
    bpy.types.Scene.tm_foliage_show_sprites = bpy.props.BoolProperty(
        name='Show foliage sprites', default=True,
        description='Show atlas sprite cards in Blender; disable to inspect only placement markers or custom instances. Does not change native game foliage')
    bpy.types.Scene.tm_foliage_show_points = bpy.props.BoolProperty(
        name='Show placement markers', default=False,
        description='Show wire crosses at the same accepted preview positions as foliage sprites; viewport only, not exact native game spawn positions')
    bpy.types.Scene.tm_foliage_marker_size = bpy.props.FloatProperty(
        name='Marker size', default=0.12, min=0.01, soft_max=1.0, subtype='DISTANCE',
        description='Half-length of each viewport marker axis')
    bpy.types.Scene.tm_foliage_scatter_enabled = bpy.props.BoolProperty(
        name='Instance custom geometry', default=False,
        description='Instance a source object on the accepted Blender foliage preview points using Geometry Nodes. This preview is excluded from game export')
    bpy.types.Scene.tm_foliage_scatter_object = bpy.props.PointerProperty(
        name='Source object', type=bpy.types.Object, poll=source_poll,
        description='Geometry to instance, using its local origin and geometry. Keep the source in this scene; it is excluded as a foliage host while scatter is enabled')
    bpy.types.Scene.tm_foliage_scatter_scale = bpy.props.FloatProperty(
        name='Scale', default=1.0, min=0.001, soft_max=10.0,
        description='Uniform scale of the custom instances')
    bpy.types.Scene.tm_foliage_scatter_align = bpy.props.BoolProperty(
        name='Align to surface', default=False,
        description='Align the source local Z axis to the sampled surface normal; otherwise keep instances upright. Preserve the authored preview yaw')
    from . import game_rendering
    game_rendering.register()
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
    from . import game_rendering
    game_rendering.unregister()
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
    del bpy.types.Scene.tm_foliage_embedded_preview
    del bpy.types.Scene.tm_foliage_enabled
    for name in ('show_sprites', 'show_points', 'marker_size', 'scatter_enabled',
                 'scatter_object', 'scatter_scale', 'scatter_align', 'follow_mask',
                 'mask_cutoff', 'species', 'source_transform'):
        delattr(bpy.types.Scene, 'tm_foliage_' + name)
    _signatures.clear()
