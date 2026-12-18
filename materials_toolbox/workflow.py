"""Scoped palette application and conservative material-slot consolidation."""
import hashlib
import json
import re

import bpy
from . import settings as s
from . import ui


def remove_unused_linked_duplicate(local):
    """Drop the linked twin that localization leaves behind, when it is truly unused."""
    if local is None or local.library:
        return 0
    removed = 0
    for source in list(bpy.data.materials):
        if not source.library or source == local:
            continue
        orphan = source.users == 0 or ((source.use_fake_user or source.asset_data) and source.users == 1)
        if not orphan:
            continue
        if source.name != local.name:
            continue
        bpy.data.materials.remove(source)
        removed += 1
    # Linked material IDs pulled in through an append keep their library alive;
    # once no local ID references them, removing the library clears the unused
    # linked leftovers instead of storing them in the next save.
    collections = (bpy.data.materials, bpy.data.images, bpy.data.objects,
                   bpy.data.collections, bpy.data.worlds, bpy.data.node_groups)
    for _ in range(8):
        libs = list(bpy.data.libraries)
        if not libs:
            break
        lib = libs[0]
        referenced = any(any(block.library == lib for block in coll) for coll in collections)
        if referenced:
            break
        try:
            bpy.data.libraries.remove(lib)
        except (ReferenceError, RuntimeError):
            break
    return removed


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
               'width', 'width_hidden', 'height', 'enabled', 'hide', 'hide_value', 'show_expanded',
               'use_fake_user'}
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
        # Internal restore metadata only records preview state. It must not make
        # otherwise equivalent material copies compare differently.
        from .settings import BACKUP
        result['custom'] = {k: value(v) for k, v in item.items()
                            if k not in (BACKUP, '_mtb_managed_palette', '_mtb_palette_slot', '_mtb_palette_variant')}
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



def consolidation_key(material):
    asset_id = material.get('tm_asset_id')
    if asset_id:
        root = re.sub(r'(?:\.\d{3,})+$', '', material.name)
        if material.get('useColor'):
            return ('colored', str(asset_id), signature(material))
        return ('asset', str(asset_id), root, signature(material))
    return ('signature', signature(material))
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
                    was_linked = bool(source.library)
                    target = candidate
                    target['_mtb_managed_palette'] = True
                    candidate = None
                    if was_linked:
                        remove_unused_linked_duplicate(target)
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
    signatures = {}
    suffix = re.compile(r'(?:\.\d{3,})+$')
    skipped = 0
    for material in slots:
        try:
            # A shared native ID is not proof of equivalent preview or export
            # settings. Preserve authored edits using the full signature.
            signatures[material] = consolidation_key(material)
            buckets.setdefault(signatures[material], []).append(material)
        except (ValueError, TypeError, RuntimeError):
            skipped += 1
    replaced = 0
    removed = 0
    for group in buckets.values():
        # The original may be unused, unselected, or outside the collection.
        roots = {suffix.sub('', material.name) for material in group}
        candidates = list(group)
        for material in bpy.data.materials:
            if material in candidates or material.name not in roots:continue
            try:
                if consolidation_key(material) == signatures[group[0]]:
                    candidates.append(material)
            except (ValueError,TypeError,RuntimeError):pass
        target = min(candidates, key=lambda m: (bool(suffix.search(m.name)), bool(m.library), m.name))
        root=suffix.sub('',target.name)
        if not target.library and root!=target.name and not any(m.name==root for m in bpy.data.materials):
            target.name=root
        for source in group:
            if source != target:
                targets=slots[source]
                keys={(obj.as_pointer(),index) for obj,index in targets}
                meshes={obj.data for obj,index in targets}
                for obj,index in targets:
                    slot=obj.material_slots[index]
                    if slot.material!=source:continue
                    data_users=[other for other in bpy.data.objects if other.type=='MESH' and other.data==obj.data
                                and index<len(other.material_slots) and other.material_slots[index].link=='DATA']
                    if slot.link=='DATA' and obj.data.is_editable and all((other.as_pointer(),index) in keys for other in data_users):
                        obj.data.materials[index]=target
                    else:assign([(obj,index)],target)
                # OBJECT overrides can leave a duplicate in the hidden mesh slot.
                # Replace only entries with no effective DATA users anywhere.
                for mesh in meshes:
                    if not mesh.is_editable:continue
                    users=[obj for obj in bpy.data.objects if obj.type=='MESH' and obj.data==mesh]
                    for index,material in enumerate(mesh.materials):
                        if material==source and all(obj.material_slots[index].link=='OBJECT' for obj in users):
                            mesh.materials[index]=target
                replaced += len(targets)
                if not source.library and suffix.search(source.name) and source.users==int(source.use_fake_user):
                    source.use_fake_user=False
                    bpy.data.materials.remove(source)
                    removed+=1
    # Also repair numbered duplicates hidden behind OBJECT overrides, bounded
    # to the meshes in this operation rather than purging arbitrary orphans.
    for mesh in {obj.data for obj in objects(context)}:
        if not mesh.is_editable:continue
        users=[obj for obj in bpy.data.objects if obj.type=='MESH' and obj.data==mesh]
        for index,source in enumerate(mesh.materials):
            if not source or source.library or not suffix.search(source.name):continue
            if any(obj.material_slots[index].link=='DATA' for obj in users):continue
            target=bpy.data.materials.get(suffix.sub('',source.name))
            if target is None or target==source:continue
            try:
                if consolidation_key(source) != consolidation_key(target):continue
            except (ValueError,TypeError,RuntimeError):continue
            mesh.materials[index]=target
            if source.users==int(source.use_fake_user):
                source.use_fake_user=False;bpy.data.materials.remove(source);removed+=1
    context.scene['mtb_consolidation_removed']=removed
    return replaced, skipped


class MTB_OT_consolidate(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.consolidate_materials'
    bl_label = 'Consolidate Duplicate Materials'
    bl_description = 'Assign equivalent duplicates to the original material and remove unused numbered copies; different settings and users outside the scope are preserved'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        count, skipped = consolidate(context)
        removed=context.scene.get('mtb_consolidation_removed',0)
        context.scene['mtb_consolidation_status'] = f'Updated {count} material slots; removed {removed} unused duplicates; {skipped} animated/unsupported materials retained'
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








