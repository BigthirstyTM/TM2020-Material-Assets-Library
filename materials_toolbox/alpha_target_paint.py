"""Alpha target painting using Blender's native brush hit/falloff calculation.

Each synchronous dab asks the native ADD_ALPHA brush for weights on zero alpha,
then applies those weights toward the chosen target on the real Color attribute.
No proxy colour layer, export adapter or deferred copy is involved.
"""
import bpy
import numpy as np
from bpy_extras.view3d_utils import region_2d_to_origin_3d, region_2d_to_vector_3d
from . import vertex_alpha_tools as alpha

_active = set()


def dab(context, mouse, location, target, pressure=1):
    obj = context.object
    layer = obj.data.color_attributes['Color']
    before = alpha.color_values(obj.data)
    zero = before.copy(); zero[:, 3] = 0
    layer.data.foreach_set('color', zero.ravel())
    brush = context.tool_settings.vertex_paint.brush
    previous_blend = brush.blend
    brush.blend = 'ADD_ALPHA'
    settings = context.tool_settings.vertex_paint.unified_paint_settings
    size = settings.size if brush.use_unified_size else brush.size
    stroke = dict(name='Alpha target', mouse=mouse, mouse_event=mouse, location=location,
                  pressure=pressure, size=size, time=0, is_start=True, x_tilt=0, y_tilt=0)
    try:
        # Disable a separate nested undo entry; the modal stroke owns undo.
        result = bpy.ops.paint.vertex_paint('EXEC_DEFAULT', False, stroke=[stroke], mode='NORMAL')
        if result != {'FINISHED'}:
            raise RuntimeError('Blender could not paint this alpha stroke')
        weights = alpha.color_values(obj.data)[:, 3]
        after = before.copy()
        after[:, 3] += weights * (target - before[:, 3])
        layer.data.foreach_set('color', after.ravel())
    except Exception:
        layer.data.foreach_set('color', before.ravel())
        raise
    finally:
        brush.blend = previous_blend
    alpha.redraw_alpha(obj)


class MTB_OT_paint_alpha_target(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.paint_alpha_target'
    bl_label = 'Paint Alpha'
    bl_description = 'Paint toward the chosen Alpha value, preserving RGB. Drag on the mesh; Enter/right-click finishes, Escape restores this paint session. Brush strength and falloff apply; strokes need mesh vertices within the brush'
    bl_options = {'REGISTER', 'UNDO', 'BLOCKING'}

    @classmethod
    def poll(cls, context):
        return alpha.MTB_OT_vertex_alpha.poll(context) and context.area and context.area.type == 'VIEW_3D'

    def invoke(self, context, event):
        if _active:
            self.report({'WARNING'}, 'Finish the current alpha paint session first')
            return {'CANCELLED'}
        try:
            alpha.start_paint(context, True)
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error)); return {'CANCELLED'}
        self.obj = context.object
        self.area = context.area
        self.region = next(r for r in self.area.regions if r.type == 'WINDOW')
        self.before = alpha.color_values(self.obj.data).copy()
        self.drawing = False
        self.last_mouse = None
        self.strokes = 0
        _active.add(self)
        context.window_manager.modal_handler_add(self)
        context.workspace.status_text_set('Paint Alpha: drag on mesh • Enter/right-click: finish • Esc: cancel • middle mouse/wheel: navigate')
        return {'RUNNING_MODAL'}

    def close(self, context, cancel=False):
        if cancel and self.obj and self.obj.name in bpy.data.objects:
            layer = self.obj.data.color_attributes.get('Color')
            if layer and len(layer.data) == len(self.before):
                layer.data.foreach_set('color', self.before.ravel())
                alpha.redraw_alpha(self.obj)
        context.workspace.status_text_set(None)
        _active.discard(self)

    def modal(self, context, event):
        if self not in _active:
            return {'FINISHED'}
        if context.object != self.obj or self.obj.mode != 'VERTEX_PAINT' or context.area != self.area or alpha.selected_channel(context) != 'ALPHA':
            self.close(context); return {'FINISHED'}
        if event.type == 'ESC':
            self.close(context, True); return {'CANCELLED'}
        if event.type in {'RET', 'NUMPAD_ENTER', 'RIGHTMOUSE'} and event.value == 'PRESS':
            self.close(context); return {'FINISHED'}
        mouse = (event.mouse_x - self.region.x, event.mouse_y - self.region.y)
        inside = 0 <= mouse[0] < self.region.width and 0 <= mouse[1] < self.region.height
        # Sidebar controls stay usable between strokes; never pass through a
        # mouse release belonging to a stroke we started.
        if event.type == 'LEFTMOUSE':
            if event.value == 'PRESS' and inside:
                self.drawing = True
                self.last_mouse = None
            elif event.value == 'RELEASE' and self.drawing:
                self.drawing = False
                return {'RUNNING_MODAL'}
            else:
                return {'PASS_THROUGH'}
        if self.drawing and inside and event.type in {'LEFTMOUSE', 'MOUSEMOVE', 'INBETWEEN_MOUSEMOVE'}:
            try:
                import math
                previous = self.last_mouse or mouse
                brush = context.tool_settings.vertex_paint.brush
                settings = context.tool_settings.vertex_paint.unified_paint_settings
                radius = settings.size if brush.use_unified_size else brush.size
                steps = min(16, max(1, math.ceil(math.dist(previous, mouse) / max(1, radius * .2))))
                for i in range(1, steps + 1):
                    sample = tuple(a + (b - a) * i / steps for a, b in zip(previous, mouse))
                    rv3d = self.area.spaces.active.region_3d
                    origin = region_2d_to_origin_3d(self.region, rv3d, sample)
                    direction = region_2d_to_vector_3d(self.region, rv3d, sample)
                    matrix = self.obj.matrix_world.inverted()
                    hit, point, normal, index = self.obj.ray_cast(matrix @ origin, matrix.to_3x3() @ direction)
                    if hit:
                        location = self.obj.matrix_world @ point
                        with context.temp_override(area=self.area, region=self.region):
                            dab(context, sample, tuple(location), context.scene.mtb_vertex_alpha_target / 100,
                                event.pressure if event.is_tablet else 1)
                        self.strokes += 1
                self.last_mouse = mouse
            except (ValueError, RuntimeError, ReferenceError) as error:
                self.report({'WARNING'}, str(error)); self.close(context); return {'FINISHED'}
            return {'RUNNING_MODAL'}
        return {'PASS_THROUGH'}


def register():
    bpy.utils.register_class(MTB_OT_paint_alpha_target)


def unregister():
    # No mesh proxy or delayed transfer can remain after unloading.
    for operator in tuple(_active):
        try: operator.close(bpy.context)
        except (ReferenceError, AttributeError): _active.discard(operator)
    bpy.utils.unregister_class(MTB_OT_paint_alpha_target)
