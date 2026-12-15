"""Public-RNA sidebar sections; no native Panel memory or context-toggle hacks."""
from functools import wraps
from types import SimpleNamespace
import bpy
from bpy.app.handlers import persistent
from . import ui

PANELS = {
    'MTB_PT_updates': ('updates', 'Updates', 'updates', True),
    'TM_PT_foliage': ('foliage', 'Foliage Preview', 'foliage', False),
    'MTB_PT_animation': ('animation', 'Animation Preview', 'animation', False),
    'MTB_PT_material_settings': ('material', 'Material Settings', 'settings', True),
    'MTB_PT_vertex_alpha': ('vertex', 'Vertex Paint', 'palette', False),
    'MTB_PT_organize': ('cleanup', 'Material Cleanup', 'cleanup', False),
    'MTB_PT_toolbox_settings': ('settings', 'Settings', 'settings', False),
}
KEYS = tuple(row[0] for row in PANELS.values())
_wrapped = []
_signatures = {}


def preferences(context):
    addon = context.preferences.addons.get(__package__)
    return addon.preferences if addon else None


def reset(self=None, context=None):
    _signatures.clear()


def redraw(screen):
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            area.tag_redraw()


def toggle(state, key, focus):
    """Manual open wins over a previous automatic group; closing stays closed."""
    opening = not getattr(state, key)
    if opening and focus:
        for name in KEYS:
            setattr(state, name, False)
    setattr(state, key, opening)


def apply_material(state, related, focus):
    if focus:
        for key in KEYS:
            setattr(state, key, key in related)
    else:
        for key in related:
            setattr(state, key, True)


def related_panels(material):
    if material is None:
        return set()
    from . import animation, foliage, vertex_alpha_tools
    # Material Settings provides BaseMaterial UV tools for every material.
    related = {'material'}
    paint = vertex_alpha_tools.paint_support(material)
    if ((paint and paint.get('channel') in {'Alpha', 'RGB'})
            or (paint is None and vertex_alpha_tools.native_support(material) is True)):
        related.add('vertex')
    if foliage.material_routes(material):
        related.add('foliage')
    tags = {tag.name for tag in material.asset_data.tags} if material.asset_data else set()
    props = getattr(material, 'tm_asset_properties', None)
    custom = getattr(props, 'custom_material', None)
    if (material.get('tm_animation_input') or material.get('tm_water_animation')
            or material.get('tm_moving_group_flipbook')
            or 'Moving-group flipbook' in tags or animation.automatic(material)
            or (custom and len(custom.uv_anims))):
        related.add('animation')
    return related


def follow_selection(window, prefs):
    obj = window.view_layer.objects.active
    material = obj.active_material if obj and obj.type == 'MESH' else None
    related = related_panels(material)
    signature = (window.screen.as_pointer(), obj.as_pointer() if obj else 0,
                 material.as_pointer() if material else 0,
                 obj.active_material_index if material else -1, tuple(sorted(related)))
    key = window.as_pointer()
    if _signatures.get(key) == signature:
        return False
    _signatures[key] = signature
    # Empty selection does not erase the user's layout.
    if not related:
        return False
    apply_material(window.screen.mtb_panel_state, related, prefs.auto_focus_panels)
    redraw(window.screen)
    return True


def tick():
    prefs = preferences(bpy.context)
    if prefs and prefs.auto_material_panels and not bpy.app.is_job_running('RENDER'):
        windows = bpy.context.window_manager.windows
        live = {w.as_pointer() for w in windows}
        for key in list(_signatures):
            if key not in live:
                del _signatures[key]
        for window in windows:
            follow_selection(window, prefs)
    return .35


@persistent
def loaded(_):
    reset()


class MTB_PanelState(bpy.types.PropertyGroup):
    pass


for key, title, icon, default in PANELS.values():
    MTB_PanelState.__annotations__ = getattr(MTB_PanelState, '__annotations__', {})
    MTB_PanelState.__annotations__[key] = bpy.props.BoolProperty(default=default, options={'SKIP_SAVE'})


class MTB_OT_toggle_panel(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.toggle_panel'
    bl_label = 'Open / Close Toolbox Section'
    bl_description = 'Open or close this section; Focus closes other sections when opening manually'
    key: bpy.props.EnumProperty(items=[(k, k.title(), '') for k in KEYS])

    def execute(self, context):
        prefs = preferences(context)
        toggle(context.screen.mtb_panel_state, self.key, prefs.auto_focus_panels if prefs else False)
        redraw(context.screen)
        return {'FINISHED'}


class MTB_PT_toolbox_settings(bpy.types.Panel):
    bl_idname = 'MTB_PT_toolbox_settings'
    bl_label = 'Settings'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'TM Materials Toolbox'
    bl_order = 50

    def draw(self, context):
        prefs = preferences(context)
        if not prefs:
            ui.note(self.layout, 'Enable TM Materials Toolbox in Preferences to configure it.', context)
            return
        self.layout.prop(prefs, 'auto_focus_panels')
        self.layout.prop(prefs, 'auto_material_panels')
        ui.note(self.layout, 'Focus: opening a section manually closes the others. Material auto-open: opens all sections relevant to the active mesh material.', context)
        ui.note(self.layout, 'With both enabled, material changes focus the whole relevant group. A manual click then focuses one section. Closing a section stays respected until the object or material changes.', context)
        self.layout.prop(prefs, 'auto_check')
        self.layout.operator('wm.save_userpref', text='Save Preferences', icon='FILE_TICK')


def wrap_panels(modules):
    """Wrap before registration, so HIDE_HEADER is read through public RNA."""
    classes = [cls for module in modules for cls in vars(module).values()
               if isinstance(cls, type) and cls.__module__ == module.__name__
               and issubclass(cls, bpy.types.Panel) and getattr(cls, 'bl_idname', '') in PANELS]
    classes.append(MTB_PT_toolbox_settings)
    for cls in classes:
        original = cls.draw
        options = set(getattr(cls, 'bl_options', set()))
        key, title, icon, default = PANELS[cls.bl_idname]

        def make_draw(draw, key, title, icon):
            @wraps(draw)
            def managed(self, context):
                state = context.screen.mtb_panel_state
                opened = getattr(state, key)
                # HIDE_HEADER removes Blender's outer panel background too.
                # Keep the whole section on a native themed panel surface,
                # including its original contents and nested controls.
                panel = self.layout.box()
                row = panel.row(align=True)
                op = row.operator(MTB_OT_toggle_panel.bl_idname, text=title,
                                  icon='TRIA_DOWN' if opened else 'TRIA_RIGHT', emboss=False)
                op.key = key
                ui.icon(row, icon)
                if opened:
                    draw(SimpleNamespace(layout=panel), context)
            return managed
        cls.draw = make_draw(original, key, title, icon)
        cls.bl_options = {'HIDE_HEADER'}
        _wrapped.append((cls, original, options))


def restore_panels():
    while _wrapped:
        cls, draw, options = _wrapped.pop()
        cls.draw = draw
        cls.bl_options = options


def register():
    for cls in (MTB_PanelState, MTB_OT_toggle_panel, MTB_PT_toolbox_settings):
        bpy.utils.register_class(cls)
    bpy.types.Screen.mtb_panel_state = bpy.props.PointerProperty(type=MTB_PanelState, options={'SKIP_SAVE'})
    bpy.app.handlers.load_post.append(loaded)
    if not bpy.app.background:
        bpy.app.timers.register(tick, first_interval=.5, persistent=True)


def unregister():
    if bpy.app.timers.is_registered(tick):
        bpy.app.timers.unregister(tick)
    if loaded in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(loaded)
    reset()
    del bpy.types.Screen.mtb_panel_state
    for cls in (MTB_PT_toolbox_settings, MTB_OT_toggle_panel, MTB_PanelState):
        bpy.utils.unregister_class(cls)
