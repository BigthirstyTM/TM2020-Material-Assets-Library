"""Opt-in bridge for native library clocks; never rebuild custom UV animations."""
import json
import sys
import bpy
from bpy.app.handlers import persistent
from . import ui

BACKUP = '_tm_toolbox_animation_backup'
PREFIX = 'mtb_'
EXPRESSIONS = {'(frame-1)*fps_base/fps', '(frame-1)*fps_base/max(fps,1)'}
AUTOMATIC_INPUTS = {'RaceTime', 'TurboRoulette'}
STATE_INPUTS = {'ChallengeStartLight5'}
_scene_signatures = {}


def discover():
    """Connect newly applied materials; playback stays on Blendermania's timer."""
    scene = bpy.context.scene
    if scene and available(scene) and scene.mtb_auto_connect_animation and scene.tm_preview_uv_anims:
        signature = tuple(sorted({slot.material.as_pointer() for obj in scene.objects
                                  for slot in obj.material_slots if slot.material}))
        key = scene.as_pointer()
        if _scene_signatures.get(key) != signature:
            connect(scene)
            _scene_signatures[key] = signature
            # A running shared clock can have stopped when its previews were off.
            module = sys.modules.get('blendermania-addon.utils.Animations')
            if module and scene.tm_preview_playing and not scene.tm_preview_use_timeline:
                module.on_preview_toggled(scene)
    return 1.0


@persistent
def loaded(_dummy):
    _scene_signatures.clear()


def freeze_state_clocks(material):
    """Migrate our old state-selection preview clocks, including saved bridges."""
    if material.get('tm_animation_input') not in STATE_INPUTS:
        return 0
    count = 0
    for tree in trees(material):
        if tree.library or not tree.animation_data:
            continue
        records = json.loads(tree.get(BACKUP, '[]'))
        for fc in tree.animation_data.drivers:
            driver = fc.driver
            if driver.expression not in EXPRESSIONS and not any(v.name.startswith(PREFIX) for v in driver.variables):
                continue
            driver.expression = '0'
            # Unused materials may not be evaluated by Blender's depsgraph.
            # Store the fixed example value as well as correcting its driver.
            owner_path, attribute = fc.data_path.rsplit('.', 1)
            owner = tree.path_resolve(owner_path)
            if isinstance(getattr(owner, attribute), (int, float)):
                setattr(owner, attribute, 0)
            for v in list(driver.variables):
                if v.name.startswith(PREFIX):
                    driver.variables.remove(v)
            records = [record for record in records
                       if (record['path'], record['index']) != (fc.data_path, fc.array_index)]
            count += 1
        if BACKUP in tree:
            if records:
                tree[BACKUP] = json.dumps(records)
            else:
                del tree[BACKUP]
        tree.update_tag()
    return count


def automatic(material):
    if material.get('tm_animation_input') in AUTOMATIC_INPUTS:
        return True
    if material.get('tm_animation_input'):
        return False
    # Water is an explicitly authored procedural preview. An empty native input
    # alone is insufficient evidence that a material animates automatically.
    return bool(material.get('tm_water_animation')) or any(
        'water' in n.name.lower() and ('time' in n.name.lower() or 'seconds' in n.name.lower())
        for t in trees(material) for n in t.nodes)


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
        freeze_state_clocks(material)
        if not automatic(material):
            continue
        for tree in trees(material):
            if tree.library or not tree.animation_data:
                continue
            for fc in tree.animation_data.drivers:
                if fc.driver.expression in EXPRESSIONS:
                    key = (tree.as_pointer(), fc.data_path, fc.array_index)
                    candidates[key] = (tree, fc)
    count = 0
    for tree, fc in candidates.values():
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
    for material in bpy.data.materials:
        if not material.library:
            freeze_state_clocks(material)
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
        context.scene.mtb_auto_connect_animation = False
        self.report({'INFO'}, f'Restored {disconnect()} material clocks')
        return {'FINISHED'}


class MTB_OT_animation_play(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.animation_play'
    bl_label = 'Play Internal Clock'
    bl_description = 'Connect supported scene materials and play the shared Blendermania clock without changing the timeline'

    def execute(self, context):
        scene = context.scene
        if not available(scene):
            return {'CANCELLED'}
        connect(scene)
        scene.tm_preview_use_timeline = False
        scene.tm_preview_uv_anims = True
        scene.tm_preview_playing = True
        return {'FINISHED'}


class MTB_PT_animation(bpy.types.Panel):
    bl_label = ''
    bl_idname = 'MTB_PT_animation'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'TM Materials Toolbox'
    bl_order = 20
    bl_options = {'DEFAULT_CLOSED'}

    bl_icon = 'PLAY'

    def draw_header(self, context):
        ui.panel_header(self.layout, 'Animation Preview', 'animation')

    def draw(self, context):
        layout, scene = self.layout, context.scene
        if not available(scene):
            ui.note(layout, 'Enable the latest Blendermania animation preview to use these controls.', context, icon='INFO')
            return
        count = sum(len(json.loads(tree[BACKUP])) for tree in connected_trees())
        box = layout.box()
        box.label(text=f'{count} connected material clocks', icon='LINKED')
        row = box.row()
        row.scale_y = 1.2
        row.operator(MTB_OT_animation_connect.bl_idname, text='Connect Materials', icon='LINKED')
        box.operator(MTB_OT_animation_disconnect.bl_idname, text='Restore Original Clocks', icon='LOOP_BACK')
        box.prop(scene, 'mtb_auto_connect_animation')
        box.operator(MTB_OT_animation_play.bl_idname, icon='PLAY')
        ui.note(layout, 'Uses the shared Blendermania clock. Automatic connection includes newly applied materials.', context)
        body = ui.section(layout, 'playback', 'Playback', 'TIME')
        if body:
            body.prop(scene, 'tm_preview_uv_anims', text='Material animations')
            body.prop(scene, 'tm_preview_use_timeline')
            if scene.tm_preview_use_timeline:
                ui.note(body, 'Space: play / pause timeline', context, icon='EVENT_SPACEKEY')
            else:
                body.prop(scene, 'tm_preview_time')
                body.prop(scene, 'tm_preview_playing')
                body.prop(scene, 'tm_preview_speed')
        ui.note(layout, 'A flipbook badge indicates moving-group support; it does not make a gameplay-state material animate automatically.', context)


CLASSES = (MTB_OT_animation_connect, MTB_OT_animation_disconnect, MTB_OT_animation_play, MTB_PT_animation)


def changed(scene, context):
    _scene_signatures.pop(scene.as_pointer(), None)
    scene.update_tag()


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.mtb_auto_connect_animation = bpy.props.BoolProperty(
        name='Auto-connect Applied Materials', default=True, update=changed,
        description='Connect recognized automatic clocks when materials are applied and material animation preview is enabled; gameplay-state textures stay fixed')
    if loaded not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(loaded)
    if not bpy.app.background and not bpy.app.timers.is_registered(discover):
        bpy.app.timers.register(discover, first_interval=1.0, persistent=True)
    bpy.types.Scene.mtb_simulate_gameplay = bpy.props.BoolProperty(
        name='Simulate Gameplay Inputs', default=False, update=changed,
        description='Demonstrate gameplay-driven texture states using the shared clock; not a game simulation')
    bpy.types.Scene.mtb_gameplay_time = bpy.props.FloatProperty(
        name='Gameplay Preview Time (s)', default=0, min=0, update=changed,
        description='Fixed input time for gameplay-driven material previews; zero is not verified as the in-game resting state')


def unregister():
    if bpy.app.timers.is_registered(discover):
        bpy.app.timers.unregister(discover)
    if loaded in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(loaded)
    _scene_signatures.clear()
    disconnect()
    for name in ('mtb_simulate_gameplay', 'mtb_gameplay_time', 'mtb_auto_connect_animation'):
        delattr(bpy.types.Scene, name)
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)

