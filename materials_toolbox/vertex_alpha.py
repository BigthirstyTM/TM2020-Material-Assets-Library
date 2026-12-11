"""Supply exact Color-attribute presence to reviewed material previews.

The shader reads the actual corner/point alpha itself. The object property
only distinguishes a missing attribute from deliberately painted zero alpha.
No colour data, geometry, export settings or native material links are changed.
"""
import bpy
from bpy.app.handlers import persistent

PROPERTY = '_mtb_deco_color_present'
REVISION = '2026.12.11-native-decohill-alpha-1'
PAINT_REVISION = '2026.12.11-vertex-paint-preview-1'
_updating = False


def supported(obj):
    return obj.type == 'MESH' and any(
        slot.material and (slot.material.get('tm_deco_alpha_revision') == REVISION
                          or slot.material.get('tm_vertex_paint_preview_revision') == PAINT_REVISION)
        for slot in obj.material_slots)


def sync_object(obj, depsgraph=None):
    if not supported(obj):
        if PROPERTY in obj and obj.is_editable:
            del obj[PROPERTY]
        return
    if not obj.is_editable:
        return
    mesh = obj.evaluated_get(depsgraph).data if depsgraph else obj.data
    color = mesh.color_attributes.get('Color')
    present = float(color is not None and color.domain in {'CORNER', 'POINT'}
                    and color.data_type in {'FLOAT_COLOR', 'BYTE_COLOR'})
    if obj.get(PROPERTY) != present:
        obj[PROPERTY] = present


def sync_all(depsgraph=None):
    global _updating
    if _updating:
        return
    _updating = True
    try:
        for obj in bpy.data.objects:
            if obj.type == 'MESH' or PROPERTY in obj:
                sync_object(obj, depsgraph)
    finally:
        _updating = False


@persistent
def on_update(scene, depsgraph):
    global _updating
    if _updating:
        return
    objects, meshes, materials = set(), set(), set()
    for update in depsgraph.updates:
        item = update.id.original
        if isinstance(item, bpy.types.Object):
            objects.add(item)
        elif isinstance(item, bpy.types.Mesh):
            meshes.add(item)
        elif isinstance(item, bpy.types.Material) and (
                item.get('tm_deco_alpha_revision') == REVISION
                or item.get('tm_vertex_paint_preview_revision') == PAINT_REVISION):
            materials.add(item)
    if meshes or materials:
        objects.update(obj for obj in scene.objects if obj.type == 'MESH' and
                       (obj.data in meshes or any(slot.material in materials for slot in obj.material_slots)))
    _updating = True
    try:
        for obj in objects:
            sync_object(obj, depsgraph)
    finally:
        _updating = False


@persistent
def on_load(*args):
    sync_all()


@persistent
def on_render(scene, *args):
    sync_all(bpy.context.evaluated_depsgraph_get())


HANDLERS = (('depsgraph_update_post', on_update), ('load_post', on_load),
            ('undo_post', on_load), ('redo_post', on_load), ('render_pre', on_render))


def initial_sync():
    if not hasattr(bpy.data, 'objects'):
        return 0.1
    sync_all()
    return None


def register():
    for name, handler in HANDLERS:
        handlers = getattr(bpy.app.handlers, name)
        if handler not in handlers:
            handlers.append(handler)
    if hasattr(bpy.data, 'objects'):
        sync_all()
    elif not bpy.app.timers.is_registered(initial_sync):
        # Blender restricts data access while enabling an extension at startup.
        bpy.app.timers.register(initial_sync, first_interval=0.1)


def unregister():
    if bpy.app.timers.is_registered(initial_sync):
        bpy.app.timers.unregister(initial_sync)
    for name, handler in HANDLERS:
        handlers = getattr(bpy.app.handlers, name)
        if handler in handlers:
            handlers.remove(handler)
    for obj in getattr(bpy.data, 'objects', ()):
        if PROPERTY in obj and obj.is_editable:
            del obj[PROPERTY]
