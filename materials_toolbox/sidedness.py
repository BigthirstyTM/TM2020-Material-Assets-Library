"""Reversible Eevee/material-preview culling, driven by audited shader states."""
import json
import re
import bpy
from bpy.app.handlers import persistent

BACKUP = '_mtb_original_backface_culling'
_audit = None
_by_name = {}
_by_link = {}


def audit():
    global _audit
    if _audit is None:
        from . import material_registry
        _audit = material_registry.data()['sidedness']
        for rule in _audit['materials'].values():
            _by_name[rule['name']] = rule
            if rule.get('export_link'):
                _by_link[rule['export_link']] = rule
    return _audit


def record(material):
    if material is None:
        return None
    data = audit()
    props = getattr(material, 'tm_asset_properties', None)
    try:
        legacy = json.loads(material.get('MAT_PROPS_AS_JSON', '{}'))
    except (TypeError, ValueError):
        legacy = {}
    custom = bool(props and props.is_asset and props.asset_type == 'CUSTOMMATERIAL')
    if custom:
        return data['models'].get(props.custom_material.model)
    link = getattr(material, 'link', legacy.get('link', ''))
    model = getattr(material, 'model', legacy.get('model', ''))
    name = re.sub(r'\.\d+$', '', material.name)
    found = data['materials'].get(material.get('tm_asset_id')) or _by_name.get(name)
    # Old preview-only assets also contain generic legacy model defaults.
    # Those defaults are not a confirmed custom export binding.
    if found and found.get('binding') == 'native' and not found.get('export_link'):
        return found
    if not link and legacy and not legacy.get('isLibraryMaterial', True):
        return data['models'].get(model)
    if found:
        # Do not apply an asset's old rule to a manually changed native link.
        explicit_link = hasattr(material, 'link') or 'link' in legacy
        if explicit_link and found.get('export_link') and link != found['export_link']:
            return _by_link.get(link)
        return found
    return _by_link.get(link) or _by_name.get(name)


def restore(material):
    if BACKUP in material and material.is_editable:
        material.use_backface_culling = bool(material[BACKUP])
        del material[BACKUP]


def restore_all():
    for material in bpy.data.materials:
        restore(material)


def refresh(enabled):
    if not enabled:
        restore_all()
        return
    materials = {slot.material for obj in bpy.data.objects if obj.type == 'MESH'
                 for slot in obj.material_slots if slot.material}
    for material in bpy.data.materials:
        if material not in materials:
            restore(material)
    for material in materials:
        if not material.is_editable:
            continue
        rule = record(material)
        if not rule or rule['two_sided'] is None:
            restore(material)
            continue
        if BACKUP not in material:
            material[BACKUP] = material.use_backface_culling
        desired = not rule['two_sided']
        if material.use_backface_culling != desired:
            material.use_backface_culling = desired


def changed(self=None, context=None):
    from .panel_focus import preferences
    context = context or bpy.context
    prefs = preferences(context)
    refresh(bool(prefs and prefs.preview_game_sides))
    for window in context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()


@persistent
def loaded(_):
    changed()


def tick():
    if not bpy.app.is_job_running('RENDER'):
        from .panel_focus import preferences
        prefs = preferences(bpy.context)
        refresh(bool(prefs and prefs.preview_game_sides))
    return .75


class MTB_OT_sides_info(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.material_sides_info'
    bl_label = 'Native Material Sides'

    @classmethod
    def description(cls, context, properties):
        obj = context.object
        material = obj.active_material if obj and obj.type == 'MESH' else None
        rule = record(material)
        if not rule or rule['two_sided'] is None:
            return 'No confirmed shader-side setting for this material. The preview option leaves it unchanged'
        state = 'Both sides are enabled' if rule['two_sided'] else 'Only front faces are enabled'
        shaders = ', '.join(rule.get('shaders', []))
        return (state + ' in the archived native shader. ' + shaders +
                '. This does not prove runtime overrides, duplicated mesh faces or effect-specific rendering. '
                'Look from behind a single face to check it. Use Material Preview or Rendered with Eevee. '
                'Linked read-only materials are left unchanged')

    def execute(self, context):
        return {'FINISHED'}


def viewport_uses_material_culling(context):
    space = context.space_data
    if not space or space.type != 'VIEW_3D':
        return False
    mode = space.shading.type
    return mode == 'MATERIAL' or (mode == 'RENDERED' and context.scene.render.engine == 'BLENDER_EEVEE')


class MTB_OT_sides_material_preview(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.sides_material_preview'
    bl_label = 'Switch to Material Preview'
    bl_description = 'Use Blender Material Preview to see the per-material culling rule in this viewport'

    @classmethod
    def poll(cls, context):
        return context.space_data is not None and context.space_data.type == 'VIEW_3D'

    def execute(self, context):
        context.space_data.shading.type = 'MATERIAL'
        return {'FINISHED'}


def draw(layout, context, prefs):
    layout.prop(prefs, 'preview_game_sides')
    obj = context.object
    material = obj.active_material if obj and obj.type == 'MESH' else None
    if material:
        rule = record(material)
        flag = rule['two_sided'] if rule else None
        label = 'Native sides: ' + ('Both' if flag is True else 'Front only' if flag is False else 'Unknown')
        if not material.is_editable:
            label += ' (linked)'
        layout.operator(MTB_OT_sides_info.bl_idname, text=label, icon='INFO', emboss=False)
        if prefs.preview_game_sides and flag is not None:
            if not material.is_editable:
                layout.operator('tm_materials_toolbox.local_material', text='Make Editable Copy', icon='DUPLICATE')
            if not viewport_uses_material_culling(context):
                layout.operator(MTB_OT_sides_material_preview.bl_idname, icon='MATERIAL')


def register():
    bpy.utils.register_class(MTB_OT_sides_info)
    bpy.utils.register_class(MTB_OT_sides_material_preview)
    bpy.app.handlers.load_post.append(loaded)
    if not bpy.app.background:
        bpy.app.timers.register(tick, first_interval=.75, persistent=True)


def unregister():
    if bpy.app.timers.is_registered(tick):
        bpy.app.timers.unregister(tick)
    if loaded in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(loaded)
    restore_all()
    bpy.utils.unregister_class(MTB_OT_sides_material_preview)
    bpy.utils.unregister_class(MTB_OT_sides_info)
