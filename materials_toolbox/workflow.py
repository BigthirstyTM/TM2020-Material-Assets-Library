"""Scoped palette application and conservative material-slot consolidation."""
import hashlib
import json
import re

import bpy
from . import ui


def objects(context):
    scene = context.scene
    scope = scene.mtb_palette_scope
    if scope == 'SCENE':
        source = scene.objects
    elif scope == 'COLLECTION':
        collection = scene.mtb_palette_collection or context.collection
        source = collection.all_objects if collection else ()
    else:
        source = [o for o in context.view_layer.objects if o.select_get()]
    return [o for o in source if o.type == 'MESH' and not o.library and o.is_editable]


def scope_ui(layout, context):
    layout.prop(context.scene, 'mtb_palette_scope', text='Apply to')
    if context.scene.mtb_palette_scope == 'COLLECTION':
        layout.prop(context.scene, 'mtb_palette_collection', text='Collection')


def value(item):
    if isinstance(item, (str, int, float, bool)) or item is None:
        return item
    if isinstance(item, bpy.types.ID):
        return [item.bl_rna.identifier, item.name_full,
                item.library.filepath if item.library else '']
    if isinstance(item, dict):
        return {k: value(v) for k, v in item.items()}
    if isinstance(item, set):
        return sorted(item)
    if hasattr(item, 'to_dict'):
        return {k: value(v) for k, v in item.to_dict().items()}
    if hasattr(item, 'to_list'):
        return item.to_list()
    return [value(x) for x in item]


def rna(item, seen=None):
    seen = set() if seen is None else seen
    pointer = item.as_pointer()
    if pointer in seen:
        return item.bl_rna.identifier
    seen = seen | {pointer}
    result = {}
    ignored = {'rna_type', 'id_data', 'node', 'name', 'name_full', 'node_tree',
               'preview', 'asset_data', 'active', 'select', 'location', 'dimensions',
               'width', 'width_hidden', 'height', 'enabled', 'hide', 'hide_value', 'show_expanded'}
    for prop in item.bl_rna.properties:
        key = prop.identifier
        if key in ignored or prop.is_readonly:
            continue
        current = getattr(item, key)
        if isinstance(current, bpy.types.ID):
            result[key] = value(current)
        elif prop.type == 'POINTER':
            result[key] = rna(current, seen) if current else None
        elif prop.type == 'COLLECTION':
            result[key] = [rna(x, seen) for x in current]
        else:
            result[key] = value(current)
    try:
        result['custom'] = {k: value(v) for k, v in item.items()
                            if not k.startswith('_mtb_managed_')}
    except (TypeError, AttributeError):
        pass
    return result


def signature(material):
    """Fail closed for actions/drivers; never merge by a numeric suffix alone."""
    visited = set()

    def tree_data(tree):
        if tree is None:
            return None
        if tree.as_pointer() in visited:
            raise ValueError('Recursive node group')
        visited.add(tree.as_pointer())
        if tree.animation_data:
            raise ValueError('Animated node tree retained separately')
        nodes = []
        for node in sorted(tree.nodes, key=lambda n: n.name):
            nodes.append(dict(name=node.name, type=node.bl_idname, properties=rna(node),
                              inputs=[rna(s) for s in node.inputs],
                              outputs=[rna(s) for s in node.outputs],
                              group=tree_data(node.node_tree) if node.type == 'GROUP' else None))
        data = dict(nodes=nodes, links=sorted((l.from_node.name, l.from_socket.identifier,
                    l.to_node.name, l.to_socket.identifier) for l in tree.links),
                    properties=value(dict(tree.items())),
                    interface=[rna(x) for x in tree.interface.items_tree])
        visited.remove(tree.as_pointer())
        return data

    if material.animation_data:
        raise ValueError('Animated material retained separately')
    data = dict(properties=rna(material), tree=tree_data(material.node_tree))
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def outside_users(material, targets):
    keys = {(obj.as_pointer(), index) for obj, index in targets}
    return any((obj.as_pointer(), index) not in keys
               for obj in bpy.data.objects if hasattr(obj, 'material_slots')
               for index, slot in enumerate(obj.material_slots) if slot.material == material)


def assign(slots, material):
    for obj, index in slots:
        slot = obj.material_slots[index]
        if slot.material != material:
            # Shared mesh datablocks must not change objects outside the scope.
            slot.link = 'OBJECT'
            slot.material = material


def apply_palette(context, choice, variant, *, targets=None, material_choices=None, atomic=False):
    from . import settings as s
    before_groups = {g.as_pointer() for g in bpy.data.node_groups}
    groups = {}
    skipped = []
    for obj in objects(context) if targets is None else targets:
        for index, slot in enumerate(obj.material_slots):
            material = slot.material
            if material is None or not s.record(material):
                continue
            if material_choices is not None and material not in material_choices:
                continue
            if choice == 'Default' and s.BACKUP not in material:
                continue
            groups.setdefault(material, []).append((obj, index))
    cache = {}
    pending = []
    applied = set()
    for source, slots in groups.items():
        source_choice = material_choices[source] if material_choices is not None else choice
        candidate = None
        try:
            # Prepare once per material, rather than once per object or slot.
            candidate = source.copy()
            s.preview_palette(candidate, source_choice, variant)
            try:
                key = (source.get('tm_asset_id'), signature(candidate))
            except (ValueError, TypeError, RuntimeError):
                key = ('unique', source.as_pointer())
            target = cache.get(key)
            if target is None:
                if not atomic and not source.library and not outside_users(source, slots):
                    s.preview_palette(source, source_choice, variant)
                    target = source
                else:
                    target = candidate
                    target['_mtb_managed_palette'] = True
                    candidate = None
                cache[key] = target
            if atomic:pending.append((source,slots,target,source_choice))
            else:assign(slots, target)
            applied.update(obj for obj, index in slots)
        except (ValueError, RuntimeError) as error:
            skipped.append(source.name + ': ' + str(error))
        finally:
            if candidate is not None:
                bpy.data.materials.remove(candidate)
    if atomic:
        if skipped:
            for target in set(cache.values()):
                if target.users==0:bpy.data.materials.remove(target)
            applied.clear()
        else:
            committed={}
            for source,slots,target,source_choice in pending:
                if target not in committed:
                    if not source.library and not outside_users(source,slots):
                        s.preview_palette(source,source_choice,variant)
                        committed[target]=source
                    else:committed[target]=target
                assign(slots,committed[target])
            for target in set(cache.values()):
                if target.users==0:bpy.data.materials.remove(target)
    # Remove only unused adapter groups made for discarded temporary copies.
    for _ in range(8):
        unused = [g for g in bpy.data.node_groups if g.as_pointer() not in before_groups and g.users == 0]
        if not unused:
            break
        for group in unused:
            bpy.data.node_groups.remove(group)
    return list(applied), skipped


def consolidate(context):
    slots = {}
    for obj in objects(context):
        for index, slot in enumerate(obj.material_slots):
            if slot.material:
                slots.setdefault(slot.material, []).append((obj, index))
    buckets = {}
    skipped = 0
    for material in slots:
        try:
            # Native ID, export settings, current colors and complete graph must agree.
            key = (material.get('tm_asset_id'), signature(material))
            buckets.setdefault(key, []).append(material)
        except (ValueError, TypeError, RuntimeError):
            skipped += 1
    replaced = 0
    for group in buckets.values():
        if len(group) < 2:
            continue
        # Prefer an already-editable canonical asset; retain linked originals.
        target = min(group, key=lambda m: (bool(m.library), bool(re.search(r'\.\d{3}$', m.name)), m.name))
        for source in group:
            if source != target:
                assign(slots[source], target)
                replaced += 1
    # Retain orphan datablocks: this is a slot repair, not a global data purge.
    return replaced, skipped


class MTB_OT_consolidate(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.consolidate_materials'
    bl_label = 'Consolidate Duplicate Materials'
    bl_description = 'Reuse one material for equivalent graphs and export settings in the chosen scope; differing and animated materials are preserved'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        count, skipped = consolidate(context)
        context.scene['mtb_consolidation_status'] = f'Replaced {count} duplicate material assignments; {skipped} animated/unsupported materials retained'
        self.report({'INFO'}, context.scene['mtb_consolidation_status'])
        return {'FINISHED'}


class MTB_PT_organize(bpy.types.Panel):
    bl_idname = 'MTB_PT_organize'
    bl_label = ''
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'TM Materials Toolbox'
    bl_order = 40
    bl_options = {'DEFAULT_CLOSED'}

    def draw_header(self, context):
        ui.panel_header(self.layout, 'Material Cleanup', 'cleanup')

    def draw(self, context):
        scope_ui(self.layout, context)
        self.layout.operator(MTB_OT_consolidate.bl_idname, icon='AUTOMERGE_ON')
        ui.note(self.layout, 'Equivalent materials share one datablock. Different shaders, export settings and animations stay separate.', context)
        if context.scene.get('mtb_consolidation_status'):
            ui.note(self.layout, context.scene['mtb_consolidation_status'], context)


def register():
    bpy.types.Scene.mtb_palette_scope = bpy.props.EnumProperty(name='Palette scope',
        items=[('SCENE', 'Scene', 'All compatible material slots in the scene'),
               ('COLLECTION', 'Collection', 'Chosen collection and its child collections'),
               ('SELECTED', 'Selected', 'All compatible slots on selected meshes')], default='SCENE')
    bpy.types.Scene.mtb_palette_collection = bpy.props.PointerProperty(type=bpy.types.Collection)
    bpy.utils.register_class(MTB_OT_consolidate)
    bpy.utils.register_class(MTB_PT_organize)


def unregister():
    bpy.utils.unregister_class(MTB_PT_organize)
    bpy.utils.unregister_class(MTB_OT_consolidate)
    del bpy.types.Scene.mtb_palette_collection
    del bpy.types.Scene.mtb_palette_scope
