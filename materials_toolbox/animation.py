"""Opt-in bridge for native library clocks; never rebuild custom UV animations."""
import json
import bpy

BACKUP = '_tm_toolbox_animation_backup'
PREFIX = 'mtb_'
EXPRESSIONS = {'(frame-1)*fps_base/fps', '(frame-1)*fps_base/max(fps,1)'}


def available(scene):
    return all(hasattr(scene, k) for k in ('tm_preview_time', 'tm_preview_uv_anims',
                                         'tm_preview_use_timeline'))


def trees(material):
    seen = set()
    def visit(tree):
        if tree is None or tree.as_pointer() in seen:
            return
        seen.add(tree.as_pointer())
        yield tree
        for node in tree.nodes:
            if node.type == 'GROUP':
                yield from visit(node.node_tree)
    yield from visit(material.node_tree)


def variable(driver, name, path):
    v = driver.variables.new()
    v.name = PREFIX + name
    v.type = 'CONTEXT_PROP'
    v.targets[0].context_property = 'ACTIVE_SCENE'
    v.targets[0].data_path = path


def connect(scene):
    """Only local materials used by this scene, and only recognized clock drivers."""
    if not available(scene):
        raise RuntimeError('Enable Blendermania with the shared UV preview clock first')
    materials = {slot.material for obj in scene.objects for slot in obj.material_slots
                 if slot.material and not slot.material.library}
    candidates = {}
    for material in materials:
        # Presence is required: never infer an unknown material's gameplay semantics.
        if 'tm_animation_input' not in material and not material.get('tm_water_animation'):
            # Water clocks are recognizable by their dedicated node label below.
            if not any('water' in n.name.lower() and ('time' in n.name.lower() or 'seconds' in n.name.lower()) for t in trees(material) for n in t.nodes):
                continue
        gameplay = bool(material.get('tm_animation_input', '')) and material.get('tm_animation_input') != 'RaceTime'
        for tree in trees(material):
            if tree.library or not tree.animation_data:
                continue
            for fc in tree.animation_data.drivers:
                if fc.driver.expression in EXPRESSIONS:
                    key = (tree.as_pointer(), fc.data_path, fc.array_index)
                    # Shared trees with conflicting semantics must be left untouched.
                    if key in candidates and candidates[key][2] != gameplay:
                        raise RuntimeError('Shared animation tree has conflicting gameplay inputs')
                    candidates[key] = (tree, fc, gameplay)
    count = 0
    for tree, fc, gameplay in candidates.values():
        driver = fc.driver
        if any(v.name.startswith(PREFIX) for v in driver.variables):
            continue
        records = json.loads(tree.get(BACKUP, '[]'))
        records.append({'path': fc.data_path, 'index': fc.array_index,
                        'expression': driver.expression})
        tree[BACKUP] = json.dumps(records)
        for name, path in [('sync', 'tm_preview_use_timeline'), ('time', 'tm_preview_time'),
                           ('uv', 'tm_preview_uv_anims'), ('start', 'frame_start')]:
            variable(driver, name, path)
        clock = '((frame-mtb_start)*fps_base/max(fps,1) if mtb_sync else mtb_time/1000)'
        if gameplay:
            variable(driver, 'simulate', 'mtb_simulate_gameplay')
            variable(driver, 'state', 'mtb_gameplay_time')
            clock = f'({clock} if mtb_simulate else mtb_state)'
        driver.expression = f'({clock}) if mtb_uv else 0'
        tree.update_tag()
        count += 1
    return count


def connected_trees():
    # Embedded material node trees are not in bpy.data.node_groups.
    seen = set()
    for material in bpy.data.materials:
        for tree in trees(material):
            if tree.as_pointer() not in seen and BACKUP in tree:
                seen.add(tree.as_pointer())
                yield tree


def disconnect():
    count = 0
    for tree in connected_trees():
        if tree.library:
            continue
        records = json.loads(tree[BACKUP])
        for record in records:
            fc = next((f for f in tree.animation_data.drivers
                       if f.data_path == record['path'] and f.array_index == record['index']), None) if tree.animation_data else None
            if fc:
                fc.driver.expression = record['expression']
                for v in list(fc.driver.variables):
                    if v.name.startswith(PREFIX):
                        fc.driver.variables.remove(v)
                count += 1
        del tree[BACKUP]
        tree.update_tag()
    return count


class MTB_OT_animation_connect(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.animation_connect'
    bl_label = 'Connect Scene Material Animations'
    bl_description = 'Use the Blendermania UV preview clock for local library materials used in this scene'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        try:
            count = connect(context.scene)
        except RuntimeError as error:
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
        self.report({'INFO'}, f'Connected {count} material clocks')
        return {'FINISHED'}


class MTB_OT_animation_disconnect(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.animation_disconnect'
    bl_label = 'Restore Original Material Clocks'
    bl_description = 'Restore connected material clocks throughout this blend file'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        self.report({'INFO'}, f'Restored {disconnect()} material clocks')
        return {'FINISHED'}


class MTB_PT_animation(bpy.types.Panel):
    bl_label = 'Material Animation Preview'
    bl_idname = 'MTB_PT_animation'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Materials Toolbox'
    bl_order = 20

    def draw(self, context):
        layout, scene = self.layout, context.scene
        if not available(scene):
            layout.label(text='Enable the latest Blendermania preview', icon='INFO')
            return
        count = sum(len(json.loads(tree[BACKUP])) for tree in connected_trees())
        layout.label(text=f'Connected clocks in this file: {count}', icon='LINKED' if count else 'INFO')
        if not count:
            layout.label(text='1. Apply materials, then connect below')
        layout.operator(MTB_OT_animation_connect.bl_idname)
        layout.operator(MTB_OT_animation_disconnect.bl_idname)
        layout.prop(scene, 'tm_preview_uv_anims', text='UV / Material Animations')
        layout.prop(scene, 'tm_preview_use_timeline')
        layout.label(text='Same clock and switches as Blendermania')
        if scene.tm_preview_use_timeline:
            layout.label(text='Space: play / pause timeline')
        else:
            layout.prop(scene, 'tm_preview_time')
            layout.prop(scene, 'tm_preview_playing')
            layout.prop(scene, 'tm_preview_speed')
        layout.prop(scene, 'mtb_simulate_gameplay')
        if not scene.mtb_simulate_gameplay:
            layout.prop(scene, 'mtb_gameplay_time')
        layout.label(text='Gameplay timing is a preview approximation', icon='INFO')
        layout.label(text='Connect again after adding more materials')


CLASSES = (MTB_OT_animation_connect, MTB_OT_animation_disconnect, MTB_PT_animation)


def changed(scene, context):
    scene.update_tag()


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.mtb_simulate_gameplay = bpy.props.BoolProperty(
        name='Simulate Gameplay Inputs', default=False, update=changed,
        description='Demonstrate gameplay-driven texture states using the shared clock; not a game simulation')
    bpy.types.Scene.mtb_gameplay_time = bpy.props.FloatProperty(
        name='Gameplay Preview Time (s)', default=0, min=0, update=changed,
        description='Fixed input time for gameplay-driven material previews; zero is not verified as the in-game resting state')


def unregister():
    disconnect()
    for name in ('mtb_simulate_gameplay', 'mtb_gameplay_time'):
        delattr(bpy.types.Scene, name)
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)

