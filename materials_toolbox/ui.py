"""Theme-friendly sidebar styling using Blender's native layout widgets."""
import textwrap

import bpy


ACCENTS = {
    'preview': (0.22, 0.58, 0.95, 1.0),
    'export': (0.28, 0.80, 0.48, 1.0),
    'update': (1.0, 0.57, 0.18, 1.0),
    'selection': (0.70, 0.47, 0.95, 1.0),
}


def accent(layout, tone):
    layout.template_node_socket(color=ACCENTS[tone])


def badge(layout, text, tone='preview'):
    row = layout.row(align=True)
    accent(row, tone)
    row.label(text=text)
    return row


def note(layout, text, context, icon='NONE'):
    """Wrap help text without widening narrow sidebars or changing the theme."""
    scale = context.preferences.system.ui_scale
    width = max(20, int((context.region.width / scale - 48) / 7)) if context.region else 38
    column = layout.column(align=True)
    for index, line in enumerate(textwrap.wrap(text, width=width)):
        column.label(text=line, icon=icon if index == 0 else 'NONE')


def section(layout, key, title, icon, tone='preview'):
    layout.separator(factor=0.5)
    header, body = layout.panel('mtb_' + key, default_closed=False)
    row = header.row(align=True)
    accent(row, tone)
    row.label(text=title, icon=icon)
    if body is not None:
        body.use_property_decorate = False
        body.separator(factor=0.25)
    return body


class MTB_PT_title(bpy.types.Panel):
    bl_idname = 'MTB_PT_title'
    bl_label = 'Materials Toolbox'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Materials Toolbox'
    bl_icon = 'TOOL_SETTINGS'
    bl_order = 0

    def draw_header(self, context):
        self.layout.label(text='', icon='TOOL_SETTINGS')

    def draw_header_preset(self, context):
        from .updater import installed_version
        self.layout.label(text='v' + installed_version())

    def draw(self, context):
        layout = self.layout
        layout.label(text='TRACKMANIA 2020', icon='MATERIAL')
        row = layout.row(align=True)
        badge(row, 'Preview', 'preview')
        badge(row, 'Export', 'export')
        selected = sum(obj.type == 'MESH' for obj in context.selected_objects)
        note(layout, f'{selected} selected mesh' + ('' if selected == 1 else 'es'), context)


def register():
    bpy.utils.register_class(MTB_PT_title)


def unregister():
    bpy.utils.unregister_class(MTB_PT_title)
