"""Theme-friendly sidebar styling using Blender's native layout widgets."""
import textwrap
from pathlib import Path

import bpy
import bpy.utils.previews

_icons = None
_banner_handler = None
_logo_texture = None


def icon(layout, name):
    layout.label(text='', icon_value=_icons[name].icon_id if _icons else 0)


def panel_header(layout, title, name):
    row = layout.row(align=True)
    row.ui_units_x = max(9, len(title) * .48 + 1.5)
    icon(row, name)
    row.label_markdown(text='**' + title + '**')


def draw_banner():
    """Opaque local banner, anchored to scrollable sidebar content, not the theme."""
    context = bpy.context
    region = context.region
    if region is None or region.type != 'UI' or region.active_panel_category != 'TM Materials Toolbox':
        return
    import gpu
    import blf
    import math
    from gpu_extras.batch import batch_for_shader
    from .updater import installed_version
    scale = context.preferences.system.ui_scale
    top = region.view2d.view_to_region(0, 0, clip=False)[1] - 8 * scale
    left, right, bottom = 8 * scale, region.width - 28 * scale, top - 42 * scale
    if bottom >= region.height or top <= 0:
        return
    shader = gpu.shader.from_builtin('UNIFORM_COLOR')
    def rect(x0, y0, x1, y1, color):
        batch = batch_for_shader(shader, 'TRI_FAN', {'pos': [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]})
        shader.bind(); shader.uniform_float('color', color); batch.draw(shader)
    gpu.state.blend_set('ALPHA')
    try:
        # Extend to the Updates panel and round only the two upper corners.
        radius = 8 * scale
        points = [(left, bottom-14*scale), (right, bottom-14*scale), (right, top-radius)]
        for index in range(9):
            angle = math.pi/2 * index/8
            points.append((right-radius+radius*math.cos(angle), top-radius+radius*math.sin(angle)))
        for index in range(9):
            angle = math.pi/2 + math.pi/2 * index/8
            points.append((left+radius+radius*math.cos(angle), top-radius+radius*math.sin(angle)))
        batch = batch_for_shader(shader, 'TRI_FAN', {'pos': points})
        shader.bind(); shader.uniform_float('color', (.065, .070, .078, 1)); batch.draw(shader)
        global _logo_texture
        if _logo_texture is None and _icons:
            preview = _icons['logo']
            pixels = list(preview.image_pixels_float)
            if pixels:
                _logo_texture = gpu.types.GPUTexture(tuple(preview.image_size), format='RGBA16F',
                    data=gpu.types.Buffer('FLOAT', len(pixels), pixels))
        if _logo_texture is not None:
            from gpu_extras.presets import draw_texture_2d
            draw_texture_2d(_logo_texture, (left+5*scale, bottom+9*scale), 26*scale, 26*scale)
        text = 'TM MATERIALS TOOLBOX'
        version = 'v' + installed_version()
        blf.size(0, 11 * scale)
        version_width = blf.dimensions(0, version)[0]
        title_x = left + 34*scale
        size = 14*scale
        blf.size(0, size)
        available = right - title_x - version_width - 18*scale
        if blf.dimensions(0,text)[0] > available:
            blf.size(0, max(10*scale, size * available / blf.dimensions(0,text)[0]))
        blf.color(0,.95,.97,1,1)
        blf.position(0,title_x,bottom+16*scale,0); blf.draw(0,text)
        # Slight overstrike gives the banner the same bold emphasis as Markdown headings.
        blf.position(0,title_x+.35*scale,bottom+16*scale,0); blf.draw(0,text)
        blf.size(0,11*scale);blf.color(0,.65,.72,.80,1)
        blf.position(0,right-version_width-9*scale,bottom+16*scale,0);blf.draw(0,version)
    finally:
        gpu.state.blend_set('NONE')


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
    name = {'MESH EXPORT':'mesh','MASKED MATERIAL PREVIEW':'palette','BLENDERMANIA EXPORT':'export'}.get(text,
        {'preview':'animation','export':'export','update':'updates','selection':'settings'}[tone])
    icon(row, name)
    row.label_markdown(text='**' + text + '**')
    return row


def note(layout, text, context, icon='NONE'):
    """Wrap help text without widening narrow sidebars or changing the theme."""
    scale = context.preferences.system.ui_scale
    width = max(20, int((context.region.width / scale - 48) / 7)) if context.region else 38
    column = layout.column(align=True)
    for index, line in enumerate(textwrap.wrap(text, width=width)):
        column.label(text=line, icon=icon if index == 0 else 'NONE')


def markdown(layout, text):
    layout.label_markdown(text=text, translate=False)


def section(layout, key, title, icon, tone='preview'):
    layout.separator(factor=0.5)
    header, body = layout.panel('mtb_' + key, default_closed=False)
    row = header.row(align=True)
    name = {'playback':'clock','gameplay':'car','palettes':'palette','uv':'uv',
        'target_color':'color','surface':'surface','custom_animation':'clock'}.get(key, 'settings')
    globals()['icon'](row, name)
    row.ui_units_x = max(9, len(title)*.48+1.5)
    row.label_markdown(text='**' + title + '**')
    if body is not None:
        body.use_property_decorate = False
        body.separator(factor=0.25)
    return body


class MTB_PT_title(bpy.types.Panel):
    bl_idname = 'MTB_PT_title'
    bl_label = 'TM Materials Toolbox'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'TM Materials Toolbox'
    bl_order = 0
    bl_options = {'HIDE_HEADER'}

    def draw(self, context):
        # Reserve space for the opaque draw handler; no clickable title content.
        row = self.layout.row()
        row.scale_y = 2.2
        row.label(text='')


def register():
    global _icons, _banner_handler
    _icons = bpy.utils.previews.new()
    for path in (Path(__file__).parent / 'icons').glob('*.png'):
        _icons.load(path.stem, str(path), 'IMAGE')
    bpy.utils.register_class(MTB_PT_title)
    if not bpy.app.background:
        _banner_handler = bpy.types.SpaceView3D.draw_handler_add(draw_banner, (), 'UI', 'POST_PIXEL')


def unregister():
    global _icons, _banner_handler, _logo_texture
    _logo_texture = None
    if _banner_handler is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_banner_handler, 'UI')
        _banner_handler = None
    bpy.utils.unregister_class(MTB_PT_title)
    if _icons is not None:
        bpy.utils.previews.remove(_icons)
        _icons = None
