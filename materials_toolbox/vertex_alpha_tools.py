"""Edit exportable Color alpha, with material-scoped native viewport painting."""
import json
import base64
import zlib
from pathlib import Path
import bpy
from bpy.app.handlers import persistent
import numpy as np
from . import ui, vertex_alpha, uv

PAINT_STATE = '_mtb_vertex_alpha_paint_state'
BRUSH_TAG = 'mtb_vertex_alpha_brush'
ORIGINAL = '_mtb_original_vertex_alpha_v1'
ORIGINAL_ALPHA = '.mtb_original_alpha'
ORIGINAL_RGB = '.mtb_original_rgb'
_mask_owner = object()


def channel_connected(material, channel='Alpha'):
    if not material or not material.use_nodes:
        return False
    visited = set()

    def input_used(socket, parents):
        return any(output_used(link.from_socket, parents) for link in socket.links)

    def matching(sockets, socket):
        return next((s for s in sockets if s.identifier == socket.identifier), None)

    def output_used(socket, parents):
        key = (socket.as_pointer(), tuple(n.as_pointer() for n in parents))
        if key in visited:
            return False
        visited.add(key)
        node = socket.node
        if node.type == 'VERTEX_COLOR':
            return socket.name == channel and node.layer_name == 'Color'
        if node.type == 'ATTRIBUTE':
            return socket.name == channel and node.attribute_type == 'GEOMETRY' and node.attribute_name == 'Color'
        if node.type == 'GROUP' and node.node_tree:
            return any(input_used(s, parents + (node,)) for out in node.node_tree.nodes
                       if out.type == 'GROUP_OUTPUT' and out.is_active_output
                       for s in [matching(out.inputs, socket)] if s)
        if node.type == 'GROUP_INPUT':
            if not parents:
                return False
            target = matching(parents[-1].inputs, socket)
            return bool(target and input_used(target, parents[:-1]))
        return any(input_used(s, parents) for s in node.inputs if s.is_linked)

    return any(input_used(socket, ()) for node in material.node_tree.nodes
               if node.type == 'OUTPUT_MATERIAL' and node.is_active_output
               for socket in node.inputs if socket.is_linked)


def alpha_connected(material):
    return channel_connected(material, 'Alpha')


def rgb_connected(material):
    return channel_connected(material, 'Color')


def paint_support(material):
    if not material:
        return None
    from . import material_registry
    row = material_registry.record(material)
    return row['paint'] if row else None


paint_support.records = None


def selected_channel(context):
    return context.scene.mtb_vertex_paint_channel


def available_channels(material):
    from . import material_registry
    record = material_registry.record(material)
    if record:
        supported = str((record.get('paint') or {}).get('channel') or '').upper()
        return [channel for channel in ('ALPHA', 'RGB') if channel in supported]
    # Authored Blender materials can expose channels through their actual graph.
    # A known library asset with no native channel must not use this fallback.
    return [channel for channel, socket in [('ALPHA', 'Alpha'), ('RGB', 'Color')]
            if channel_connected(material, socket)]


def channel_get(scene):
    obj = bpy.context.object
    methods = available_channels(obj.active_material) if obj and obj.type == 'MESH' else []
    values = {'ALPHA': 1, 'RGB': 2}
    stored = scene.get('_mtb_vertex_paint_channel', scene.get('mtb_vertex_paint_channel', 1))
    allowed = [values[channel] for channel in methods]
    return stored if stored in (allowed or [1, 2]) else (allowed[0] if allowed else 1)


def channel_set(scene, value):
    scene['_mtb_vertex_paint_channel'] = value


def native_support(material):
    if not material:
        return None
    from . import material_registry
    row = material_registry.record(material)
    return row['native_alpha'] if row else None


native_support.records = None


def face_indices(obj, scope):
    if scope == 'MATERIAL':
        return [p.index for p in obj.data.polygons if p.material_index == obj.active_material_index]
    if scope == 'SELECTED':
        return [p.index for p in obj.data.polygons if p.select]
    if scope == 'VERTICES':
        return [p.index for p in obj.data.polygons if any(obj.data.vertices[i].select for i in p.vertices)]
    return list(range(len(obj.data.polygons)))


def corner_indices(mesh, faces):
    return np.array([i for face in faces for i in mesh.polygons[face].loop_indices], dtype=np.int32)


def scope_indices(mesh, scope, faces):
    if scope == 'VERTICES':
        return np.array([l.index for l in mesh.loops if mesh.vertices[l.vertex_index].select], dtype=np.int32)
    return corner_indices(mesh, faces)


def color_values(mesh, layer=None):
    layer = layer if layer is not None else mesh.color_attributes.get('Color')
    if layer is None:
        return None
    values = np.empty(len(layer.data) * 4, dtype=np.float32)
    layer.data.foreach_get('color', values)
    values = values.reshape(-1, 4)
    if layer.domain == 'POINT':
        vertices = np.empty(len(mesh.loops), dtype=np.int32)
        mesh.loops.foreach_get('vertex_index', vertices)
        values = values[vertices]
    return values


def stats(obj, scope):
    if not obj or obj.type != 'MESH' or obj.mode == 'EDIT':
        return None
    indices = scope_indices(obj.data, scope, face_indices(obj, scope))
    if not len(indices):
        return None
    values = color_values(obj.data)
    if values is None:
        return 1., 1., 1.
    alpha = values[indices, 3]
    return float(np.mean(alpha)), float(np.min(alpha)), float(np.max(alpha))


def editable(obj):
    if not obj or obj.type != 'MESH' or not obj.is_editable:
        raise ValueError('Select an editable mesh object')
    if obj.mode not in {'OBJECT', 'VERTEX_PAINT', 'EDIT'}:
        raise ValueError('Use Object, Edit or Vertex Paint mode')
    if obj.mode == 'EDIT':
        bpy.ops.object.mode_set(mode='OBJECT')


def packed(values):
    return base64.b64encode(zlib.compress(np.asarray(values, dtype='<f4').tobytes())).decode('ascii')


def unpacked(value):
    return np.frombuffer(zlib.decompress(base64.b64decode(value)), dtype='<f4')


def remember_original(mesh):
    if ORIGINAL in mesh:
        saved = json.loads(mesh[ORIGINAL])
        if saved['topology'] == uv.topology(mesh):
            backup_attribute(mesh, ORIGINAL_ALPHA, unpacked(saved['alpha']))
            if saved.get('created'):
                backup_attribute(mesh, ORIGINAL_RGB, unpacked(saved['rgb']).reshape(-1, 3))
        return
    layer = mesh.color_attributes.get('Color')
    values = color_values(mesh, layer) if layer else None
    previous = mesh.color_attributes.active_color
    render = mesh.color_attributes.render_color_index
    saved = dict(topology=uv.topology(mesh), created=layer is None,
                 alpha=packed(values[:, 3] if values is not None else np.ones(len(mesh.loops))),
                 active=previous.name if previous else None,
                 render=mesh.color_attributes[render].name if render >= 0 and render < len(mesh.color_attributes) else None)
    if layer is None:
        rgb = color_values(mesh, previous)[:, :3] if previous else np.ones((len(mesh.loops), 3))
        saved['rgb'] = packed(rgb)
    mesh[ORIGINAL] = json.dumps(saved)
    backup_attribute(mesh, ORIGINAL_ALPHA, unpacked(saved['alpha']))
    if saved.get('created'):
        backup_attribute(mesh, ORIGINAL_RGB, unpacked(saved['rgb']).reshape(-1, 3))


def backup_attribute(mesh, name, values):
    """Non-colour attributes follow Blender topology interpolation, not COLOR0 export."""
    if name in mesh.attributes:
        return
    vector = np.asarray(values).ndim == 2
    attribute = mesh.attributes.new(name, 'FLOAT_VECTOR' if vector else 'FLOAT', 'CORNER')
    attribute.data.foreach_set('vector' if vector else 'value', np.asarray(values).ravel())


def original_values(mesh, saved, name, key, width=1):
    attribute = mesh.attributes.get(name)
    if attribute and attribute.domain == 'CORNER' and len(attribute.data) == len(mesh.loops):
        values = np.empty(len(mesh.loops) * width, dtype=np.float32)
        attribute.data.foreach_get('value' if width == 1 else 'vector', values)
        return values if width == 1 else values.reshape(-1, width)
    if saved['topology'] != uv.topology(mesh):
        raise ValueError('This older backup predates a topology change. Its original colours cannot be recovered safely; undo the geometry edit or record the current values as a new original')
    values = unpacked(saved[key])
    return values if width == 1 else values.reshape(-1, width)


def record_current_original(obj):
    editable(obj)
    if obj.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    if obj.data.users > 1:
        obj.data = obj.data.copy()
    mesh = obj.data
    from . import vertex_rgb_tools as rgb
    for name in (ORIGINAL_ALPHA, ORIGINAL_RGB, rgb.ORIGINAL_ATTRIBUTE):
        if name in mesh.attributes:
            mesh.attributes.remove(mesh.attributes[name])
    for name in (ORIGINAL, rgb.ORIGINAL):
        mesh.pop(name, None)
    remember_original(mesh)
    if mesh.color_attributes.get('Color'):
        rgb.prepare(obj, 'OBJECT')


def show_edges_get(obj):
    return obj.show_wire


def show_edges_set(obj, enabled):
    obj.show_wire = enabled
    obj.show_all_edges = enabled
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                area.spaces.active.overlay.show_paint_wire = enabled
                if enabled:
                    area.spaces.active.overlay.show_overlays = True
                area.tag_redraw()


def redraw_alpha(obj):
    obj.data.update()
    obj.update_tag(refresh={'DATA'})
    vertex_alpha.sync_object(obj)
    material_preview(bpy.context)
    for area in bpy.context.screen.areas if bpy.context.screen else ():
        if area.type == 'VIEW_3D':
            area.tag_redraw()


def reset_original(obj, scope):
    editable(obj)
    mesh = obj.data
    saved = json.loads(mesh.get(ORIGINAL, '{}'))
    if not saved:
        raise ValueError('No original alpha recorded; it is saved before the first Toolbox edit')
    indices = scope_indices(mesh, scope, face_indices(obj, scope))
    if not len(indices):
        raise ValueError('No faces in this scope')
    alpha = original_values(mesh, saved, ORIGINAL_ALPHA, 'alpha')
    if len(alpha) != len(mesh.loops):
        raise ValueError('Original alpha does not match this mesh')
    mesh, layer, indices = prepare(obj, scope)
    values = color_values(mesh)
    values[indices, 3] = alpha[indices]
    layer.data.foreach_set('color', values.ravel())
    # A missing Color attribute is meaningful to the native preview. Remove
    # our temporary layer only when every alpha and RGB value is restored.
    if saved['created'] and np.array_equal(values[:, 3], alpha) and np.array_equal(
            values[:, :3], original_values(mesh, saved, ORIGINAL_RGB, 'rgb', 3)):
        resume = obj.mode == 'VERTEX_PAINT'
        if resume:
            bpy.ops.object.mode_set(mode='OBJECT')
        mesh.color_attributes.remove(layer)
        if saved['active'] and mesh.color_attributes.get(saved['active']):
            mesh.color_attributes.active_color = mesh.color_attributes[saved['active']]
        if saved['render'] and mesh.color_attributes.get(saved['render']):
            mesh.color_attributes.render_color_index = mesh.color_attributes.find(saved['render'])
        # Stay in Object Mode when no paintable canonical layer remains.
        if PAINT_STATE in obj:
            finish_paint(bpy.context)
    redraw_alpha(obj)


def prepare(obj, scope):
    editable(obj)
    faces = face_indices(obj, scope)
    if not faces:
        raise ValueError('No faces in this scope')
    existing = obj.data.attributes.get('Color')
    if existing and existing.data_type not in {'FLOAT_COLOR', 'BYTE_COLOR'}:
        raise ValueError('An incompatible attribute named Color exists; rename it first')
    color = obj.data.color_attributes.get('Color')
    structural = (obj.data.users > 1 or not obj.data.is_editable or color is None
                  or color.domain != 'CORNER' or color.data_type != 'FLOAT_COLOR')
    resume_paint = obj.mode == 'VERTEX_PAINT' and structural
    if resume_paint:
        bpy.ops.object.mode_set(mode='OBJECT')
    # Corner data prevents alpha leaking across a boundary shared by materials.
    # A private mesh copy also preserves other users of shared mesh geometry.
    if obj.data.users > 1 or not obj.data.is_editable:
        obj.data = obj.data.copy()
    mesh = obj.data
    remember_original(mesh)
    layer = mesh.color_attributes.get('Color')
    if layer is None:
        previous = mesh.color_attributes.active_color
        rgb = color_values(mesh, previous)[:, :3].copy() if previous else None
        layer = mesh.color_attributes.new(name='Color', type='FLOAT_COLOR', domain='CORNER')
        values = np.ones((len(mesh.loops), 4), dtype=np.float32)
        if rgb is not None:
            values[:, :3] = rgb
        layer.data.foreach_set('color', values.ravel())
    elif layer.domain != 'CORNER' or layer.data_type != 'FLOAT_COLOR':
        values = color_values(mesh)
        layer.name = 'Color - converting'
        old = layer
        layer = mesh.color_attributes.new(name='Color', type='FLOAT_COLOR', domain='CORNER')
        layer.data.foreach_set('color', values.ravel())
        mesh.color_attributes.remove(old)
    mesh.color_attributes.active_color = layer
    mesh.color_attributes.render_color_index = mesh.color_attributes.find(layer.name)
    slots = {mesh.polygons[i].material_index for i in faces}
    for index in slots:
        if index >= len(obj.material_slots):
            continue
        material = obj.material_slots[index].material
        if not alpha_connected(material):
            continue
        groups = [n for n in material.node_tree.nodes if n.type == 'GROUP'
                  and 'Use painted vertex alpha' in n.inputs
                  and 'Automatic vertex alpha' not in n.inputs
                  and n.inputs['Use painted vertex alpha'].default_value != 1]
        if groups and (material.library or material.users > 1):
            material = material.copy()
            material.asset_clear()
            # Object-linked slots avoid changing the slots on another mesh user.
            obj.material_slots[index].link = 'OBJECT'
            obj.material_slots[index].material = material
            groups = [n for n in material.node_tree.nodes if n.type == 'GROUP'
                      and 'Use painted vertex alpha' in n.inputs
                      and 'Automatic vertex alpha' not in n.inputs]
        for node in groups:
            node.inputs['Use painted vertex alpha'].default_value = 1
    mesh.update()
    vertex_alpha.sync_object(obj)
    if resume_paint:
        bpy.ops.object.mode_set(mode='VERTEX_PAINT')
    indices = scope_indices(mesh, scope, faces)
    if not len(indices):
        raise ValueError('No vertices in this selection')
    return mesh, layer, indices


def write_alpha(obj, scope, value=None, invert=False):
    mesh, layer, indices = prepare(obj, scope)
    values = color_values(mesh)
    values[indices, 3] = 1 - values[indices, 3] if invert else value
    layer.data.foreach_set('color', values.ravel())
    redraw_alpha(obj)


def scope_for(context):
    # Edit Mode selection is an explicit editing boundary. Whole object remains
    # available as an intentional override; an old MATERIAL setting must not
    # silently turn a selected-face fill into an object-wide edit.
    if context.object and context.object.mode == 'EDIT' and context.scene.mtb_vertex_alpha_scope != 'OBJECT':
        return 'SELECTED' if context.tool_settings.mesh_select_mode[2] else 'VERTICES'
    return context.scene.mtb_vertex_alpha_scope


def slider_get(obj):
    result = stats(obj, scope_for(bpy.context))
    return result[0] * 100 if result else 100


def slider_set(obj, value):
    try:
        write_alpha(obj, scope_for(bpy.context), max(0, min(1, value / 100)))
        bpy.context.scene.pop('mtb_vertex_alpha_status', None)
    except ValueError as error:
        bpy.context.scene['mtb_vertex_alpha_status'] = str(error)


def material_preview(context):
    if context.area and context.area.type == 'VIEW_3D':
        context.space_data.shading.type = 'MATERIAL'


class MTB_OT_vertex_alpha(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.vertex_alpha'
    bl_label = 'Set Vertex Alpha'
    bl_description = 'Edit or restore Color alpha on the chosen faces; preserve RGB and other mesh users'
    bl_options = {'REGISTER', 'UNDO'}
    action: bpy.props.EnumProperty(items=[('PREPARE','Prepare',''),('SET','Set',''),('FILL','Fill selection',''),('INVERT','Invert',''),('RESET','Reset to original',''),('RECORD','Record current as original','')])
    value: bpy.props.FloatProperty(default=1, min=0, max=1)
    selection_only: bpy.props.BoolProperty(default=False)

    @classmethod
    def description(cls, context, properties):
        details = {
            'SET': 'Fill Color alpha on the chosen faces; preserve RGB. The first edit records original alpha for reset',
            'PREPARE': 'Create the exportable Color attribute if missing and make it active; preserve existing colours',
            'INVERT': 'Invert Color alpha on the chosen faces; preserve RGB',
            'RESET': 'Restore alpha recorded before the first Toolbox edit in this face scope; preserve RGB. The original is saved with the mesh',
            'FILL': 'Fill selected faces or vertices with the chosen Alpha value; preserve RGB. Edit Mode selection limits every fill unless Whole object is explicitly chosen',
            'RECORD': 'Replace BOTH original RGB and alpha backups with the current whole-mesh values. This establishes a new reset point; previous originals are discarded',
        }
        text = details.get(properties.action, cls.bl_description) + '. Alpha only reveals a layer when the shader supports it; DecoHill keeps projected grass outside its decoration mask'
        obj = context.object
        material = obj.active_material if obj and obj.type == 'MESH' else None
        if not alpha_connected(material):
            text += '. Current preview has no connected Color-alpha input'
        if native_support(material) is False:
            text += '. This native material does not declare Color0; mesh edits do not add shader support'
        return text

    @classmethod
    def poll(cls, context):
        return bool(context.object and context.object.type == 'MESH' and context.object.is_editable)

    def execute(self, context):
        was_edit = context.object.mode == 'EDIT'
        try:
            scope = scope_for(context)
            if self.selection_only:
                scope = 'SELECTED' if context.tool_settings.mesh_select_mode[2] else 'VERTICES'
            if self.action == 'RESET':
                reset_original(context.object, scope)
            elif self.action == 'RECORD':
                record_current_original(context.object)
            elif self.action == 'PREPARE':
                prepare(context.object, scope)
            else:
                value = context.scene.mtb_vertex_alpha_target / 100 if self.action == 'FILL' else self.value
                write_alpha(context.object, scope, value, self.action == 'INVERT')
                if self.action == 'SET':
                    context.scene.mtb_vertex_alpha_target = value * 100
            context.scene.pop('mtb_vertex_alpha_status', None)
            return {'FINISHED'}
        except ValueError as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        finally:
            if was_edit and context.object.mode != 'EDIT':
                bpy.ops.object.mode_set(mode='EDIT')


def start_paint(context, target):
    obj = context.object
    scope = scope_for(context)
    # Keep an Edit Mode selection boundary after switching to Vertex Paint.
    if obj.mode == 'EDIT' and context.scene.mtb_vertex_alpha_scope != 'OBJECT':
        context.scene.mtb_vertex_alpha_scope = scope
    prepare(obj, scope)
    mesh = obj.data
    if PAINT_STATE not in obj:
        obj[PAINT_STATE] = json.dumps(dict(mask=mesh.use_paint_mask, vertex_mask=mesh.use_paint_mask_vertex,
                                          selected=[p.select for p in mesh.polygons]))
    faces = set(face_indices(obj, scope))
    mesh.use_paint_mask_vertex = scope == 'VERTICES'
    mesh.use_paint_mask = scope not in {'OBJECT', 'VERTICES'}
    if mesh.use_paint_mask:
        for polygon in mesh.polygons:
            polygon.select = polygon.index in faces
    if obj.mode != 'VERTEX_PAINT':
        bpy.ops.object.mode_set(mode='VERTEX_PAINT')
    brush = next((b for b in bpy.data.brushes if b.get(BRUSH_TAG)), None)
    if brush is None:
        brush = bpy.data.brushes.new('TM Vertex Alpha', mode='VERTEX_PAINT')
        brush[BRUSH_TAG] = True
        brush.asset_mark()
        brush.use_fake_user = True
        brush.strength = .5
        brush.size = 60
        brush.use_unified_size = False
        brush.use_unified_strength = False
    brush.blend = 'ADD_ALPHA' if target else 'ERASE_ALPHA'
    brush.use_alpha = True
    result = bpy.ops.brush.asset_activate(asset_library_type='LOCAL', relative_asset_identifier='Brush/' + brush.name)
    if result != {'FINISHED'}:
        raise ValueError('Blender could not activate the alpha brush')
    material_preview(context)
    mesh.update()


def refresh_paint_mask(*args):
    obj = bpy.context.object
    if not obj or obj.type != 'MESH' or obj.mode != 'VERTEX_PAINT' or PAINT_STATE not in obj:
        return
    scope = scope_for(bpy.context)
    faces = set(face_indices(obj, scope))
    obj.data.use_paint_mask_vertex = scope == 'VERTICES'
    obj.data.use_paint_mask = scope not in {'OBJECT', 'VERTICES'}
    if obj.data.use_paint_mask:
        for polygon in obj.data.polygons:
            polygon.select = polygon.index in faces
    obj.data.update()
    sync_tool_brush(bpy.context)


def sync_tool_brush(context):
    obj = context.object
    if not obj or obj.mode != 'VERTEX_PAINT':
        return
    from . import vertex_rgb_tools as rgb
    brush = context.tool_settings.vertex_paint.brush
    if not brush or not (brush.get(BRUSH_TAG) or brush.get(rgb.BRUSH_TAG)):
        return
    channel = selected_channel(context)
    if channel == 'RGB' and not brush.get(rgb.BRUSH_TAG):
        rgb.start_paint(context)
    elif channel == 'ALPHA' and not brush.get(BRUSH_TAG):
        previous = next((b for b in bpy.data.brushes if b.get(BRUSH_TAG)), None)
        start_paint(context, not previous or previous.blend != 'ERASE_ALPHA')


def subscribe_mask():
    bpy.msgbus.clear_by_owner(_mask_owner)
    bpy.msgbus.subscribe_rna(key=(bpy.types.Object, 'active_material_index'), owner=_mask_owner,
                            args=(), notify=refresh_paint_mask)


@persistent
def on_load(*args):
    subscribe_mask()
    refresh_paint_mask()


def finish_paint(context):
    obj = context.object
    if obj.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    if PAINT_STATE in obj:
        state = json.loads(obj[PAINT_STATE])
        mesh = obj.data
        mesh.use_paint_mask = state['mask']
        mesh.use_paint_mask_vertex = state['vertex_mask']
        if len(state['selected']) == len(mesh.polygons):
            for polygon, selected in zip(mesh.polygons, state['selected']):
                polygon.select = selected
        del obj[PAINT_STATE]
        mesh.update()


class MTB_OT_vertex_alpha_paint(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.vertex_alpha_paint'
    bl_label = 'Paint Vertex Alpha'
    bl_description = 'Use Blender Vertex Paint with an alpha-only brush and the material preview'
    bl_options = {'REGISTER', 'UNDO'}
    action: bpy.props.EnumProperty(items=[('ZERO','Paint toward 0%',''),('ONE','Paint toward 100%',''),('EXIT','Finish Painting',''),('PREVIEW','Material Preview','')])

    @classmethod
    def description(cls, context, properties):
        if properties.action == 'EXIT':
            return 'Finish painting and restore the recorded face selection and paint masks'
        if properties.action == 'PREVIEW':
            return 'Switch this viewport to Material Preview to see the material textures and painted channels'
        text = ('Paint Color alpha toward ' + ('100%' if properties.action == 'ONE' else '0%') +
                ' while preserving RGB. Prepare Color and Material Preview automatically. Strokes interpolate mesh vertices: subdivide or enlarge the brush for broad faces. Leaves Edit Mode when needed')
        obj = context.object
        if obj and obj.type == 'MESH' and not alpha_connected(obj.active_material):
            text += '. Current material preview has no connected Color-alpha input'
        return text

    @classmethod
    def poll(cls, context):
        return MTB_OT_vertex_alpha.poll(context)

    def execute(self, context):
        try:
            if self.action == 'EXIT':
                finish_paint(context)
            elif self.action == 'PREVIEW':
                material_preview(context)
            else:
                start_paint(context, self.action == 'ONE')
            return {'FINISHED'}
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}


class MTB_PT_vertex_alpha(bpy.types.Panel):
    bl_idname = 'MTB_PT_vertex_alpha'
    bl_label = ''
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'TM Materials Toolbox'
    bl_order = 35
    bl_options = {'DEFAULT_CLOSED'}

    def draw_header(self, context):
        ui.panel_header(self.layout, 'Vertex Paint', 'color')

    def draw(self, context):
        layout = self.layout
        layout.use_property_decorate = False
        obj = context.object
        if not obj or obj.type != 'MESH':
            ui.note(layout, 'Select a mesh to edit its vertex RGB or alpha.', context)
            return
        material = obj.active_material
        layout.label(text=material.name if material else 'No active material', icon='MATERIAL')
        if len(obj.material_slots) > 1:
            layout.template_list('MATERIAL_UL_matslots', 'mtb_vertex_alpha', obj, 'material_slots',
                                 obj, 'active_material_index', rows=2)
        methods = available_channels(material)
        if not methods:
            ui.note(layout, 'No supported vertex paint channel for this material.', context)
            return
        row = layout.row(align=True)
        for method in methods:
            row.prop_enum(context.scene, 'mtb_vertex_paint_channel', method)
        if selected_channel(context) == 'RGB':
            from . import vertex_rgb_tools
            vertex_rgb_tools.draw(layout, context)
            return
        layout.prop(context.scene, 'mtb_vertex_alpha_scope', text='Faces')
        editable_layout = layout.column()
        editable_layout.enabled = obj.is_editable and obj.mode in {'OBJECT','VERTEX_PAINT','EDIT'}
        editable_layout.prop(context.scene, 'mtb_vertex_alpha_target', text='Alpha target', slider=True)
        row = editable_layout.row(align=True)
        op = row.operator(MTB_OT_vertex_alpha.bl_idname, text='Fill selection', icon='TPAINT_HLT')
        op.action = 'FILL'; op.selection_only = True
        row.operator(MTB_OT_vertex_alpha.bl_idname, text='Fill face scope').action = 'FILL'
        result = stats(obj, scope_for(context))
        if result and abs(result[2] - result[1]) > .001:
            ui.note(editable_layout, f'Mixed: {result[1]*100:.1f}% to {result[2]*100:.1f}%. Slider fills these faces.', context)
        row = editable_layout.row(align=True)
        for value, text in [(0,'0%'),(.5,'50%'),(1,'100%')]:
            op = row.operator(MTB_OT_vertex_alpha.bl_idname, text=text)
            op.action = 'SET'; op.value = value
        row = editable_layout.row(align=True)
        row.operator(MTB_OT_vertex_alpha.bl_idname, text='Invert', icon='ARROW_LEFTRIGHT').action = 'INVERT'
        row.operator(MTB_OT_vertex_alpha.bl_idname, text='Prepare Color', icon='ADD').action = 'PREPARE'
        row = editable_layout.row()
        row.enabled = ORIGINAL in obj.data
        row.operator(MTB_OT_vertex_alpha.bl_idname, text='Reset to original', icon='LOOP_BACK').action = 'RESET'
        editable_layout.operator(MTB_OT_vertex_alpha.bl_idname, text='Record current as original', icon='REC').action = 'RECORD'
        editable_layout.separator()
        editable_layout.operator('tm_materials_toolbox.paint_alpha_target', text='Paint Alpha', icon='BRUSH_DATA')
        if obj.mode == 'VERTEX_PAINT':
            editable_layout.prop(obj, 'mtb_vertex_paint_edges', text='Show mesh edges')
            paint = context.tool_settings.vertex_paint
            brush = paint.brush
            if brush and brush.get(BRUSH_TAG):
                settings = paint.unified_paint_settings
                editable_layout.prop(settings if brush.use_unified_size else brush, 'size', text='Brush Radius')
                editable_layout.prop(settings if brush.use_unified_strength else brush, 'strength', text='Brush Strength', slider=True)
        if obj.mode == 'VERTEX_PAINT' or PAINT_STATE in obj:
            editable_layout.operator(MTB_OT_vertex_alpha_paint.bl_idname, text='Finish Painting', icon='CHECKMARK').action = 'EXIT'
        editable_layout.operator(MTB_OT_vertex_alpha_paint.bl_idname, text='Material Preview', icon='SHADING_TEXTURE').action = 'PREVIEW'
        if context.scene.get('mtb_vertex_alpha_status'):
            ui.note(layout, context.scene['mtb_vertex_alpha_status'], context, icon='INFO')


CLASSES = (MTB_OT_vertex_alpha, MTB_OT_vertex_alpha_paint, MTB_PT_vertex_alpha)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.mtb_vertex_alpha_scope = bpy.props.EnumProperty(name='Faces', items=[
        ('MATERIAL','Active material','Only faces using the active material slot'),
        ('SELECTED','Selected faces','Only selected faces; select them in Edit Mode first'),
        ('VERTICES','Selected vertices','Only corners belonging to selected vertices; select them in Edit Mode first'),
        ('OBJECT','Whole object','Every face on the active object, including in Edit Mode')], default='SELECTED', update=lambda self, context: refresh_paint_mask())
    bpy.types.Scene.mtb_vertex_alpha_target = bpy.props.FloatProperty(name='Alpha target', min=0, max=100, default=100,
        subtype='PERCENTAGE', description='Target stored alpha for Paint Alpha and Fill selection. Choosing a value does not fill the mesh; brush strength and falloff control how strokes approach it')
    bpy.types.Object.mtb_vertex_paint_edges = bpy.props.BoolProperty(name='Show mesh edges', get=show_edges_get, set=show_edges_set,
        description='Show actual mesh wire edges in the material preview and enable viewport overlays')
    bpy.types.Scene.mtb_vertex_paint_channel = bpy.props.EnumProperty(name='Channel', items=[
        # Compatibility token for old in-process updaters restoring their scene
        # snapshot. Never drawn as a button and never returned by channel_get.
        ('AUTO', 'Auto (legacy)', 'Compatibility for old saved settings', 0),
        ('ALPHA', 'Alpha', 'Paint alpha while preserving RGB', 1),
        ('RGB', 'RGB', 'Paint colour while preserving alpha', 2)], get=channel_get, set=channel_set,
        update=lambda self, context: sync_tool_brush(context))
    bpy.types.Object.mtb_vertex_alpha_percent = bpy.props.FloatProperty(name='Vertex Alpha', min=0, max=100,
        subtype='PERCENTAGE', get=slider_get, set=slider_set, options=set(),
        description='Fill actual Color alpha in this face scope; preserve RGB. Mixed values show their mean. Original alpha is recorded before the first edit and saved with the mesh for Reset to original')
    subscribe_mask()
    if on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(on_load)


def unregister():
    bpy.msgbus.clear_by_owner(_mask_owner)
    if on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(on_load)
    del bpy.types.Object.mtb_vertex_alpha_percent
    del bpy.types.Object.mtb_vertex_paint_edges
    del bpy.types.Scene.mtb_vertex_alpha_target
    del bpy.types.Scene.mtb_vertex_alpha_scope
    del bpy.types.Scene.mtb_vertex_paint_channel
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
