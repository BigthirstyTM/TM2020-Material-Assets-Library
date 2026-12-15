"""Material-scoped RGB edits and native RGB-only viewport painting."""
import json
import bpy
import numpy as np
from . import vertex_alpha_tools as alpha, ui, uv

BRUSH_TAG = 'mtb_vertex_rgb_brush'
ORIGINAL = '_mtb_original_vertex_rgb_v1'
ORIGINAL_ATTRIBUTE = '.mtb_original_rgb_edit'


def prepare(obj, scope):
    mesh, layer, indices = alpha.prepare(obj, scope)
    if ORIGINAL not in mesh:
        mesh[ORIGINAL] = json.dumps(dict(topology=uv.topology(mesh), rgb=alpha.packed(alpha.color_values(mesh)[:, :3])))
    saved = json.loads(mesh[ORIGINAL])
    if saved['topology'] == uv.topology(mesh):
        alpha.backup_attribute(mesh, ORIGINAL_ATTRIBUTE, alpha.unpacked(saved['rgb']).reshape(-1, 3))
    return mesh, layer, indices


def write_rgb(obj, scope, color):
    mesh, layer, indices = prepare(obj, scope)
    values = alpha.color_values(mesh)
    values[indices, :3] = color
    layer.data.foreach_set('color', values.ravel())
    alpha.redraw_alpha(obj)


def reset_original(obj, scope):
    alpha.editable(obj)
    saved = json.loads(obj.data.get(ORIGINAL, '{}'))
    if not saved:
        raise ValueError('No original RGB recorded; it is saved before the first Toolbox RGB edit')
    rgb = alpha.original_values(obj.data, saved, ORIGINAL_ATTRIBUTE, 'rgb', 3)
    if len(rgb) != len(obj.data.loops):
        raise ValueError('Original RGB does not match this mesh')
    mesh, layer, indices = prepare(obj, scope)
    values = alpha.color_values(mesh)
    values[indices, :3] = rgb[indices]
    layer.data.foreach_set('color', values.ravel())
    # Remove a Toolbox-created canonical layer only after BOTH channels match
    # their initial state. A channel-specific reset must not discard other paint.
    original = json.loads(mesh.get(alpha.ORIGINAL, '{}'))
    if original.get('created') and np.array_equal(values[:, :3], alpha.original_values(mesh, original, alpha.ORIGINAL_RGB, 'rgb', 3)) and np.array_equal(values[:, 3], alpha.original_values(mesh, original, alpha.ORIGINAL_ALPHA, 'alpha')):
        if obj.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
        mesh.color_attributes.remove(layer)
        if original['active'] and mesh.color_attributes.get(original['active']):
            mesh.color_attributes.active_color = mesh.color_attributes[original['active']]
        if original['render'] and 0 <= mesh.color_attributes.find(original['render']):
            mesh.color_attributes.render_color_index = mesh.color_attributes.find(original['render'])
        if alpha.PAINT_STATE in obj:
            alpha.finish_paint(bpy.context)
    alpha.redraw_alpha(obj)


def brush_color(context):
    # Blender 5.3's Float Color vertex brush writes these scene-linear values
    # directly. Native stroke tests guard against an extra sRGB conversion.
    return context.scene.mtb_vertex_rgb_color[:]


def update_color(self, context):
    if not context.object:
        return
    paint = context.tool_settings.vertex_paint
    brush = paint.brush if paint else None
    if brush and brush.get(BRUSH_TAG):
        brush.color = brush_color(context)


def start_paint(context):
    prepare(context.object, alpha.scope_for(context))
    # Reuse the established face-mask transaction; then activate an RGB-only
    # brush. The user's original face selection is saved exactly once.
    alpha.start_paint(context, True)
    brush = next((b for b in bpy.data.brushes if b.get(BRUSH_TAG)), None)
    if brush is None:
        brush = bpy.data.brushes.new('TM Vertex RGB', mode='VERTEX_PAINT')
        brush[BRUSH_TAG] = True
        brush.asset_mark(); brush.use_fake_user = True
        brush.strength = .5; brush.size = 60
    brush.blend = 'MIX'
    brush.use_alpha = False
    brush.use_unified_color = False
    brush.use_unified_size = False
    brush.use_unified_strength = False
    brush.color = brush_color(context)
    result = bpy.ops.brush.asset_activate(asset_library_type='LOCAL', relative_asset_identifier='Brush/' + brush.name)
    if result != {'FINISHED'}:
        raise ValueError('Blender could not activate the RGB brush')
    alpha.material_preview(context)


class MTB_OT_vertex_rgb(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.vertex_rgb'
    bl_label = 'Edit Vertex RGB'
    bl_description = 'Edit Color RGB in this face scope while preserving alpha'
    bl_options = {'REGISTER', 'UNDO'}
    action: bpy.props.EnumProperty(items=[('FILL','Fill color',''),('WHITE','White / neutral',''),('BLACK','Black',''),('RESET','Reset RGB to original',''),('PAINT','Paint RGB','')])
    selection_only: bpy.props.BoolProperty(default=False)

    @classmethod
    def description(cls, context, properties):
        text = {
            'FILL': 'Fill Color RGB in this face scope using the colour picker; preserve alpha',
            'WHITE': 'Fill white RGB (neutral for native colour modulation); preserve alpha',
            'BLACK': 'Fill black RGB (removes light from native colour modulation); preserve alpha',
            'RESET': 'Restore RGB recorded before the first Toolbox RGB edit; preserve alpha',
            'PAINT': 'Paint the exportable Color RGB with an alpha-preserving brush and Material Preview. Mesh vertices interpolate strokes; subdivide for finer detail',
        }.get(properties.action, cls.bl_description)
        obj = context.object
        record = alpha.paint_support(obj.active_material) if obj and obj.type == 'MESH' else None
        text += ('. White is neutral; dark colours reduce the source colour' if record and record.get('channel') == 'RGB' else '. Native RGB recolouring is not established for this material')
        if obj and obj.type == 'MESH' and not alpha.rgb_connected(obj.active_material):
            text += '. Current preview has no connected Color-RGB input'
        return text

    @classmethod
    def poll(cls, context):
        return alpha.MTB_OT_vertex_alpha.poll(context)

    def execute(self, context):
        was_edit = context.object.mode == 'EDIT'
        try:
            scope = alpha.scope_for(context)
            if self.selection_only:
                scope = 'SELECTED' if context.tool_settings.mesh_select_mode[2] else 'VERTICES'
            if self.action == 'RESET':
                reset_original(context.object, scope)
            elif self.action == 'PAINT':
                start_paint(context)
            else:
                color = (1,1,1) if self.action=='WHITE' else (0,0,0) if self.action=='BLACK' else context.scene.mtb_vertex_rgb_color
                write_rgb(context.object, scope, color)
            context.scene.pop('mtb_vertex_alpha_status', None)
            return {'FINISHED'}
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        finally:
            if was_edit and self.action != 'PAINT' and context.object.mode != 'EDIT':
                bpy.ops.object.mode_set(mode='EDIT')


def draw(layout, context):
    obj=context.object;material=obj.active_material
    layout.prop(context.scene, 'mtb_vertex_alpha_scope', text='Faces')
    column=layout.column();column.enabled=obj.is_editable and obj.mode in {'OBJECT','EDIT','VERTEX_PAINT'}
    column.prop(context.scene, 'mtb_vertex_rgb_color', text='RGB colour')
    row=column.row()
    op=row.operator(MTB_OT_vertex_rgb.bl_idname,text='Fill selection',icon='TPAINT_HLT');op.action='FILL';op.selection_only=True
    row=column.row(align=True)
    row.operator(MTB_OT_vertex_rgb.bl_idname,text='Fill colour').action='FILL'
    row.operator(MTB_OT_vertex_rgb.bl_idname,text='White / neutral').action='WHITE'
    row.operator(MTB_OT_vertex_rgb.bl_idname,text='Black').action='BLACK'
    row=column.row();row.enabled=ORIGINAL in obj.data
    row.operator(MTB_OT_vertex_rgb.bl_idname,text='Reset RGB to original',icon='LOOP_BACK').action='RESET'
    column.operator(alpha.MTB_OT_vertex_alpha.bl_idname,text='Record current as original',icon='REC').action='RECORD'
    column.operator(MTB_OT_vertex_rgb.bl_idname,text='Paint RGB',icon='BRUSH_DATA').action='PAINT'
    if obj.mode=='VERTEX_PAINT':
        column.prop(obj,'mtb_vertex_paint_edges',text='Show mesh edges')
        brush=context.tool_settings.vertex_paint.brush
        if brush and brush.get(BRUSH_TAG):
            column.prop(brush,'size',text='Brush radius')
            column.prop(brush,'strength',text='Brush strength',slider=True)
    if obj.mode=='VERTEX_PAINT' or alpha.PAINT_STATE in obj:
        column.operator(alpha.MTB_OT_vertex_alpha_paint.bl_idname,text='Finish Painting',icon='CHECKMARK').action='EXIT'
    column.operator(alpha.MTB_OT_vertex_alpha_paint.bl_idname,text='Material Preview',icon='SHADING_TEXTURE').action='PREVIEW'
    if context.scene.get('mtb_vertex_alpha_status'):
        ui.note(column,context.scene['mtb_vertex_alpha_status'],context,icon='INFO')


def register():
    bpy.utils.register_class(MTB_OT_vertex_rgb)
    bpy.types.Scene.mtb_vertex_rgb_color = bpy.props.FloatVectorProperty(name='RGB colour',subtype='COLOR',size=3,min=0,max=1,default=(1,.2,.1),update=update_color)


def unregister():
    del bpy.types.Scene.mtb_vertex_rgb_color
    bpy.utils.unregister_class(MTB_OT_vertex_rgb)
