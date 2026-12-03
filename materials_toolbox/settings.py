"""Native authoring controls with explicit export scope; no exporter monkeypatch."""
import importlib
import json
from pathlib import Path
import sys

import bpy

PALETTE_ITEMS = [('Default', 'Default (no override)', '')] + [(key, 'Slot '+str(i+1), 'Native whole-item colour slot') for i,key in enumerate(('White','Green','Blue','Red','Black'))]
BACKUP = '_mtb_palette_preview_backup'
_palettes = None
_swatches = None
_palette_windows = set()
_palette_panel_polls = {}
NATIVE_PALETTES = ('Classic', 'Stunt', 'Red', 'Orange', 'Yellow', 'Lime', 'Green',
                   'Cyan', 'Blue', 'Purple', 'Pink', 'White', 'Black')
VARIANT_ITEMS = [('classic', 'Classic', ''), ('colorblind', 'Classic (colorblind)', '')] + [
    (name.lower()+suffix, name+(' (colorblind)' if suffix else ''), '')
    for name in NATIVE_PALETTES for suffix in ('', '_colorblind')
    if name != 'Classic']


def palettes():
    global _palettes
    if _palettes is None:
        rows = json.loads((Path(__file__).parent / 'data/color-palettes.json').read_text(encoding='utf-8'))['materials']
        _palettes = {r['id']: r for r in rows}
    return _palettes


def record(material):
    if material is None:
        return None
    found = palettes().get(material.get('tm_asset_id'))
    if found:
        return found
    # A renamed/copied asset normally retains its ID; accept the exact asset name
    # only for old assets that did not yet carry an ID.
    if 'tm_asset_id' not in material:
        return next((r for r in palettes().values() if r['name'] == material.name), None)
    return None


def addon_module(suffix):
    for name in list(sys.modules):
        if name.endswith('.utils.ItemConfigBuilder'):
            return importlib.import_module(name.rsplit('.utils.', 1)[0] + '.' + suffix)
    raise RuntimeError('Enable Blendermania first')


def linear(value):
    return value / 12.92 if value <= .04045 else ((value + .055) / 1.055) ** 2.4


def palette_rgb(row, choice, variant='classic'):
    if choice == 'Default':
        raise ValueError('Default restores the original preview')
    index = [x[0] for x in PALETTE_ITEMS].index(choice) - 1
    colors = {t[variant][index][:7].lower() for t in row['tables']}
    if len(colors) != 1:
        raise ValueError('This slot has multiple native target-table colors; target binding is not resolved')
    color = colors.pop().lstrip('#')
    return tuple(linear(int(color[i:i+2], 16) / 255) for i in (0, 2, 4)) + (1.,)


def palette_icon(color):
    global _swatches
    if _swatches is None:
        from bpy.utils import previews
        _swatches = previews.new()
    key = repr(tuple(color))
    if key not in _swatches:
        icon = _swatches.new(key)
        icon.image_size = (16,16)
        icon.image_pixels_float = list(color)*256
        icon.icon_size = (16,16)
        icon.icon_pixels_float = list(color)*256
    return _swatches[key].icon_id


def editor_palette_rows(colorblind=False):
    """Game palette overview uses Default table, not the active shader table.

    A swatch selects a native slot; the material can resolve that slot to a
    different RGB. Never replace a shader-specific table with display colours.
    """
    data=json.loads((Path(__file__).parent/'data/editor-palettes.json').read_text(encoding='utf-8'))
    mode='colorblind' if colorblind else 'normal'
    for name in NATIVE_PALETTES:
        colors=[]
        for value in data['palettes'][name][mode]:
            value=value.lstrip('#')
            colors.append(tuple(linear(int(value[i:i+2],16)/255) for i in (0,2,4))+(1.,))
        variant='colorblind' if name=='Classic' and colorblind else name.lower()+('_colorblind' if colorblind else '')
        yield name,variant,colors


def draw_palette_grid(layout, context, columns=3, scale=1.):
    scene=context.scene
    grid=layout.grid_flow(row_major=True,columns=columns,even_columns=True,even_rows=True,align=True)
    material=context.object.active_material if context.object and context.object.type=='MESH' else None
    material_rows=[record(obj.active_material) for obj in selected_meshes(context)]
    material_rows=[row for row in material_rows if row]
    for name,variant,colors in editor_palette_rows(scene.mtb_palette_colorblind):
        cell=grid.box();cell.label(text=name)
        swatches=cell.row(align=True);swatches.scale_y=scale
        for choice,color in zip(('White','Green','Blue','Red','Black'),colors):
            valid=False
            for material_row in material_rows:
                try:palette_rgb(material_row,choice,variant);valid=True;break
                except ValueError:pass
            button=swatches.row(align=True);button.enabled=valid
            op=button.operator(MTB_OT_palette_slot.bl_idname,text='',icon_value=palette_icon(color),
                depress=scene.mtb_palette_variant==variant and scene.mtb_palette_choice==choice)
            op.choice=choice;op.variant=variant


def palette_window(context):
    return bool(context.window and context.window.as_pointer() in _palette_windows)


def isolate_palette_panels():
    """Hide unrelated panels only in our floating windows; preserve host polls."""
    pending=list(bpy.types.Panel.__subclasses__())
    while pending:
        cls=pending.pop();pending.extend(cls.__subclasses__())
        if cls is MTB_PT_palette_window or cls in _palette_panel_polls:
            continue
        if getattr(cls,'bl_space_type',None)!='PROPERTIES':
            continue
        if not getattr(cls,'is_registered',False):
            continue
        own=cls.__dict__.get('poll')
        original=getattr(cls,'poll',None)
        def wrap_poll(previous):
            # Blender RNA callbacks require exactly (cls, context), without
            # additional default arguments in their Python signature.
            def scoped_poll(panel,context):
                if palette_window(context):
                    return False
                return previous(context) if previous else True
            return classmethod(scoped_poll)
        replacement=wrap_poll(original)
        _palette_panel_polls[cls]=(own,replacement)
        cls.poll=replacement


def restore_palette_panels():
    for cls,(original,replacement) in _palette_panel_polls.items():
        # Do not overwrite a later change by another extension.
        if cls.__dict__.get('poll') is replacement:
            if original is None:delattr(cls,'poll')
            else:cls.poll=original
    _palette_panel_polls.clear()


def configure_palette_window(window):
    """A palette-only native window, with no search or material editor chrome."""
    area=window.screen.areas[0]
    area.type='PROPERTIES'
    space=area.spaces.active
    space.context='MATERIAL'
    space.show_region_header=False
    with bpy.context.temp_override(window=window,area=area):
        bpy.ops.screen.region_toggle(region_type='NAVIGATION_BAR')
    _palette_windows.add(window.as_pointer())
    isolate_palette_panels()
    area.tag_redraw()


class MTB_OT_palette_grid(bpy.types.Operator):
    bl_idname='tm_materials_toolbox.palette_grid'
    bl_label='Color Palettes'
    bl_description='Open a persistent, resizable palette window; close it with its window close button'

    @classmethod
    def poll(cls,context):
        return bool(context.window and context.area and not bpy.app.background)

    def invoke(self,context,event):
        return self.execute(context)

    def execute(self,context):
        alive={w.as_pointer() for w in context.window_manager.windows}
        _palette_windows.intersection_update(alive)
        if _palette_windows:
            self.report({'INFO'},'The Color Palettes window is already open')
            return {'FINISHED'}
        previous=set(alive)
        # SCREEN_OT_area_dupli registers invoke only, no exec callback.
        result=bpy.ops.screen.area_dupli('INVOKE_DEFAULT')
        if result!={'FINISHED'}:
            self.report({'ERROR'},'Blender could not open a palette window')
            return {'CANCELLED'}
        window=next((w for w in context.window_manager.windows if w.as_pointer() not in previous),None)
        if window is None:
            self.report({'ERROR'},'No new palette window was created')
            return {'CANCELLED'}
        configure_palette_window(window)
        return {'FINISHED'}


class MTB_PT_palette_window(bpy.types.Panel):
    bl_label='Color Palettes'
    bl_idname='MTB_PT_palette_window'
    bl_space_type='PROPERTIES'
    bl_region_type='WINDOW'
    bl_context='material'
    bl_order=-100
    bl_options={'HIDE_HEADER'}

    @classmethod
    def poll(cls,context):
        return palette_window(context)

    def draw(self,context):
        layout=self.layout;scene=context.scene
        material=context.object.active_material if context.object and context.object.type=='MESH' else None
        layout.label(text=material.name if material else 'Select a mesh material in the main window',icon='MATERIAL')
        controls=layout.row(align=True)
        controls.prop(scene,'mtb_palette_colorblind',text='Colorblind')
        controls.prop(scene,'mtb_palette_window_scale',text='Swatch size')
        controls.prop(scene,'mtb_palette_window_columns',text='Columns')
        if material and record(material):
            draw_palette_grid(layout,context,columns=scene.mtb_palette_window_columns,scale=scene.mtb_palette_window_scale)
            op=layout.operator(MTB_OT_palette_preview.bl_idname,text='Restore Original Preview',icon='LOOP_BACK');op.restore=True
        else:
            layout.label(text='Choose a brush-badge material to preview its colours',icon='INFO')
        layout.label(text='Resize this window by dragging its edges')
        layout.label(text='Clicking elsewhere keeps this window open')


def restore_preview(material):
    if BACKUP not in material:
        return
    for key, value in json.loads(material[BACKUP]).items():
        # Read old development backups as well as persistent socket addresses.
        if key.startswith('socket:'):
            name, direction, index = json.loads(key[7:])
            node = material.node_tree.nodes.get(name)
            if node:
                sockets = node.inputs if direction == 'in' else node.outputs
                sockets[index].default_value = value
        else:
            node = material.node_tree.nodes.get(key)
            if node: node.outputs[0].default_value = value
    del material[BACKUP]


def preview_palette(material, choice, variant='classic'):
    if material is None or material.library or not material.node_tree:
        raise ValueError('Use a local material copy')
    if choice == 'Default':
        restore_preview(material)
        return
    row = record(material)
    if not row:
        raise ValueError('No audited native color table for this material')
    color = palette_rgb(row, choice, variant)
    from . import masks
    controls = masks.prepare(material)
    if not controls:
        raise ValueError('No verified connected palette-preview adapter; the material is left unchanged')
    backup = json.loads(material.get(BACKUP, '{}'))
    for socket,kind in controls:
        node=socket.node;direction='out' if socket.is_output else 'in'
        sockets=node.outputs if socket.is_output else node.inputs
        index=next(i for i,sock in enumerate(sockets) if sock==socket)
        key='socket:'+json.dumps([node.name,direction,index])
        # Preserve the original value when upgrading an older saved preview.
        if key not in backup:
            value=backup.get(node.name,socket.default_value) if socket.is_output else socket.default_value
            backup[key]=list(value) if kind.startswith('color') else value
        socket.default_value = color[:3] if kind=='color3' else color if kind=='color' else 1.
    material[BACKUP]=json.dumps(backup)


def supports_target_color(material):
    if material is None:
        return False
    if getattr(material, 'gameType', '').lower() != 'trackmania2020':
        return False
    try:
        constants = addon_module('utils.Constants')
        link = getattr(material, 'link', '').lower()
        for full in constants.LINKED_MATERIALS_WITH_TARGET_COLOR_LINKFULL:
            parts = full.split('\\')
            alias = '_'.join(parts[3:]) if parts[2] == 'modifier' else parts[-1]
            if link in (full, alias, 'stadium_' + alias):
                return True
    except RuntimeError:
        pass
    return False


def connect_target_preview(material, color_node):
    """Connect modern source-preview adapters to the existing export color.

    Older library graphs retain cus_color on an obsolete surface branch. Wire
    only the known native target inputs; never substitute a full-surface tint.
    Group instances keep their own inputs, so shared group data is not edited.
    """
    tree = material.node_tree
    def wire(source, destination):
        if not any(link.from_socket == source for link in destination.links):
            tree.links.new(source, destination)
    for node in tree.nodes:
        if node.type == 'GROUP' and node.name.startswith('Deco native layer controls'):
            target = node.inputs.get('Hue target (native default)')
            if target and any(s.is_linked for s in node.outputs):
                wire(color_node.outputs[0], target)
    glass = tree.nodes.get('Glass Clarity and Refraction Preview')
    if glass and glass.type == 'GROUP' and glass.inputs.get('Transmission tint'):
        # The source GlassBasic preview uses complementary transmittance,
        # unlike PyPxz Hue's direct target color. Retain that native convention.
        inverse = tree.nodes.get('MTB TargetColor complementary transmittance')
        if inverse is None:
            inverse = tree.nodes.new('ShaderNodeVectorMath')
            inverse.name = 'MTB TargetColor complementary transmittance'
            inverse.label = 'Native glass transmittance: 1 - TargetColor'
            inverse.location = (glass.location.x-220, glass.location.y+220)
        inverse.operation = 'SUBTRACT'
        inverse.inputs[0].default_value = (1,1,1)
        wire(color_node.outputs[0], inverse.inputs[1])
        wire(inverse.outputs[0], glass.inputs['Transmission tint'])
        principled = tree.nodes.get('Principled BSDF')
        if principled:
            wire(inverse.outputs[0], principled.inputs['Base Color'])


def apply_target_color(material, color):
    if material is None or material.library:
        raise ValueError('Use a local material copy')
    if not supports_target_color(material):
        raise ValueError('This linked material does not support the exporter TargetColor route')
    node = material.node_tree.nodes.get('cus_color') if material.node_tree else None
    if node is None:
        raise ValueError('The native export color node is missing; no fallback shader is inserted')
    connect_target_preview(material, node)
    # One material owns the value: both the live shader and Blendermania's
    # exporter read this existing node. Never keep an independent scene tint.
    rgba = tuple(color[:3]) + (1.,)
    material.useColor = True
    material.surfaceColor = rgba[:3]
    material.diffuse_color = rgba
    node.outputs[0].default_value = rgba


def get_target_color(material):
    node = material.node_tree.nodes.get('cus_color') if material.node_tree else None
    return tuple(node.outputs[0].default_value[:3]) if node else tuple(material.diffuse_color[:3])


def set_target_color(material, color):
    apply_target_color(material, color)


def local_active_material(obj):
    """Isolate this object slot from linked/shared materials and shared meshes."""
    if obj is None or obj.type != 'MESH' or obj.library or not obj.is_editable:
        raise ValueError('Select an editable local mesh object')
    source = obj.active_material
    if source is None:
        raise ValueError('Select a material slot first')
    slot = obj.material_slots[obj.active_material_index]
    shared = source.users - int(source.use_fake_user) > 1 or (slot.link == 'DATA' and obj.data.users > 1)
    if not source.library and not shared:
        return source
    local = source.copy()
    previous_link = slot.link
    try:
        # DATA slots can belong to other objects too. An OBJECT slot isolates
        # the assignment without copying/changing the entire shared mesh.
        slot.link = 'OBJECT'
        slot.material = local
    except Exception:
        slot.link = previous_link
        if previous_link == 'OBJECT':
            slot.material = source
        bpy.data.materials.remove(local)
        raise
    return local


def get_active_target_color(obj):
    material = obj.active_material if obj and obj.type == 'MESH' else None
    return get_target_color(material) if material else (1., 1., 1.)


def selected_meshes(context, anchor=None):
    # Works in both the 3D sidebar and the floating Properties window.
    objects=[o for o in context.view_layer.objects if o.type=='MESH' and o.select_get()
             and not o.library and o.is_editable]
    if anchor is not None and anchor not in objects:
        return [anchor]
    return objects


def set_active_target_color(obj, color):
    if not supports_target_color(obj.active_material):
        raise ValueError('This material does not support native TargetColor export')
    for target in selected_meshes(bpy.context, anchor=obj):
        if supports_target_color(target.active_material):
            apply_target_color(local_active_material(target), color)


def preview_active_palette(obj, choice, variant='classic'):
    source = obj.active_material if obj and obj.type == 'MESH' else None
    if source is None:
        raise ValueError('Select a mesh material first')
    if choice == 'Default' and BACKUP not in source:
        return
    if choice != 'Default':
        row = record(source)
        if not row or not source.node_tree:
            raise ValueError('No audited native color table for this material')
        palette_rgb(row, choice, variant)
    preview_palette(local_active_material(obj), choice, variant)


def preview_selected_palette(context, choice, variant):
    """Each selected mesh resolves its own native table/mask on its active slot."""
    applied=[];skipped=[]
    for obj in selected_meshes(context):
        source=obj.active_material
        if source is None or (choice!='Default' and not record(source)):
            skipped.append(obj.name);continue
        if choice=='Default' and BACKUP not in source:
            continue
        try:
            preview_active_palette(obj,choice,variant)
        except (ValueError,RuntimeError) as error:
            skipped.append(obj.name+': '+str(error));continue
        applied.append(obj)
    return applied,skipped


class MTB_OT_local_material(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.local_material'
    bl_label = 'Make Local Material Copy'
    bl_description = 'Apply an editable material copy to this object slot, retaining its native export identity'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        try:
            local_active_material(context.object)
        except (ValueError, RuntimeError) as error:
            self.report({'ERROR'}, str(error)); return {'CANCELLED'}
        return {'FINISHED'}


def map_items(objects):
    try:
        kind = addon_module('utils.Constants').MAP_OBJECT_ITEM
    except (RuntimeError, AttributeError):
        return []
    return [o for o in objects if getattr(o, 'tm_map_object_kind', None) == kind
            and getattr(o, 'tm_map_object_path', '').strip() and o.library is None]


def scale_uv(obj, factor):
    from . import uv
    return uv.edit(obj,factor)


def get_uv_scale(scene):
    from . import uv
    return uv.factor(bpy.context.object)


def set_uv_scale(scene,value):
    applied=0;errors=[]
    for obj in selected_meshes(bpy.context):
        try:scale_uv(obj,value);applied+=1
        except ValueError as error:errors.append(obj.name+': '+str(error))
    scene['mtb_uv_status']='; '.join(errors) if errors else ''
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:area.tag_redraw()


class MTB_OT_palette_preview(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.palette_preview'
    bl_label = 'Restore Original Material Preview'
    bl_description = 'Change the existing masked Blender preview only; does not set an exported item color'
    bl_options = {'REGISTER', 'UNDO'}
    restore: bpy.props.BoolProperty(default=False, options={'SKIP_SAVE'})

    def execute(self, context):
        choice='Default' if self.restore else context.scene.mtb_palette_choice
        applied,skipped=preview_selected_palette(context,choice,context.scene.mtb_palette_variant)
        if not applied and choice!='Default':
            self.report({'ERROR'},'No selected mesh has a compatible palette material');return {'CANCELLED'}
        if self.restore:context.scene.mtb_palette_choice='Default'
        return {'FINISHED'}


class MTB_OT_palette_slot(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.palette_slot'
    bl_label = 'Choose Native Palette Slot'
    bl_description = 'Preview this native slot on all selected compatible meshes; placed map items also receive the native item color index. The target map must use the matching palette'
    bl_options = {'REGISTER', 'UNDO'}
    choice: bpy.props.EnumProperty(items=PALETTE_ITEMS)
    variant: bpy.props.StringProperty(default='', options={'SKIP_SAVE'})

    def execute(self, context):
        variant=self.variant or context.scene.mtb_palette_variant
        if variant not in {v[0] for v in VARIANT_ITEMS}:
            self.report({'ERROR'},'Unknown native palette');return {'CANCELLED'}
        applied,skipped=preview_selected_palette(context,self.choice,variant)
        if not applied:
            self.report({'ERROR'},'No selected mesh has a compatible palette material');return {'CANCELLED'}
        context.scene.mtb_palette_variant=variant
        context.scene.mtb_palette_choice=self.choice
        for obj in map_items(applied):
            obj.tm_map_object_difficultycolor=self.choice
        if skipped:self.report({'INFO'},f'Applied to {len(applied)} meshes; skipped {len(skipped)} incompatible meshes')
        return {'FINISHED'}


class MTB_OT_map_palette(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.map_palette'
    bl_label = 'Set Selected Map Item Colors'
    bl_description = 'Set the native editor color on selected placed map items; exports through Blendermania map placement, not standalone item export'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        objects = map_items(context.selected_objects)
        if not objects:
            self.report({'ERROR'}, 'Select placed map items with a game item path'); return {'CANCELLED'}
        for obj in objects:
            obj.tm_map_object_difficultycolor = context.scene.mtb_palette_choice
        self.report({'INFO'}, f'Set {len(objects)} placed-item colors; use Blendermania map placement export')
        return {'FINISHED'}


class MTB_OT_target_color(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.target_color'
    bl_label = 'Apply Export Material Color'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        try:
            set_active_target_color(context.object, context.scene.mtb_export_color)
        except ValueError as error:
            self.report({'ERROR'}, str(error)); return {'CANCELLED'}
        return {'FINISHED'}


class MTB_OT_scale_uv(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.scale_uv'
    bl_label = 'Restore Original UVs'
    bl_description = 'Restore original BaseMaterial UVs on active material faces of selected meshes; LightMap is preserved'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        from . import uv
        errors=[];restored=0
        for obj in selected_meshes(context):
            try:restored+=int(uv.edit(obj,None))
            except ValueError as error:errors.append(obj.name+': '+str(error))
        context.scene['mtb_uv_status']='; '.join(errors)
        if not restored and errors:
            self.report({'WARNING'},errors[0]);return {'CANCELLED'}
        return {'FINISHED'}


class MTB_OT_uv_animation(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.uv_animation'
    bl_label = 'Edit Export UV Animations'
    bl_options = {'REGISTER', 'UNDO'}
    remove: bpy.props.BoolProperty(default=False)

    def execute(self, context):
        material = context.object.active_material if context.object else None
        props = getattr(material, 'tm_asset_properties', None)
        if not props or not props.is_asset or props.asset_type != 'CUSTOMMATERIAL' or material.library:
            self.report({'ERROR'}, 'Select an editable Blendermania custom material'); return {'CANCELLED'}
        cm = props.custom_material
        if cm.model not in addon_module('properties.AssetProperties').UV_ANIM_MODELS:
            self.report({'ERROR'}, 'This shader model does not export UV animations'); return {'CANCELLED'}
        if self.remove:
            if cm.uv_anims: cm.uv_anims.remove(len(cm.uv_anims)-1)
        elif len(cm.uv_anims) < 2:
            cm.uv_anims.add()
        else:
            self.report({'ERROR'}, 'The exporter supports at most two UV animations'); return {'CANCELLED'}
        return {'FINISHED'}


class MTB_PT_material_settings(bpy.types.Panel):
    bl_label = 'Material Settings'
    bl_idname = 'MTB_PT_material_settings'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Materials Toolbox'
    bl_order = 30

    def draw(self, context):
        layout, scene = self.layout, context.scene
        material = context.object.active_material if context.object and context.object.type == 'MESH' else None
        box = layout.box(); box.label(text='Map item colour - export slot', icon='OUTLINER_OB_MESH')
        box.prop(scene, 'mtb_palette_choice')
        row = box.row(); row.enabled = bool(map_items(context.selected_objects)); row.operator(MTB_OT_map_palette.bl_idname)
        box.label(text='Applies to the whole placed map item')
        box.label(text='Export via Blendermania map placement')
        if material is None:
            layout.label(text='Select a mesh material for more tools'); return
        layout.label(text=material.name, icon='MATERIAL')
        if material.library:
            layout.label(text='Library-linked material', icon='LINKED')
            layout.label(text='Color edits create a local copy for this slot')
            layout.operator(MTB_OT_local_material.bl_idname)
        row = record(material)
        if row:
            box = layout.box(); box.label(text='Color Palettes - material preview', icon='BRUSH_DATA')
            header=box.row(align=True)
            header.prop(scene,'mtb_palette_colorblind',text='Colorblind')
            header.operator(MTB_OT_palette_grid.bl_idname,text='Expand',icon='FULLSCREEN_ENTER')
            draw_palette_grid(box,context)
            box.label(text='Click a colour to preview its masked slot')
            current=dict((v[0],v[1]) for v in VARIANT_ITEMS)[scene.mtb_palette_variant]
            box.label(text='Selected: '+current+' / '+next(v[1] for v in PALETTE_ITEMS if v[0]==scene.mtb_palette_choice))
            op=box.operator(MTB_OT_palette_preview.bl_idname,text='Restore Original Preview',icon='LOOP_BACK');op.restore=True
            if context.object in map_items([context.object]):
                box.label(text="Also sets this placed item export slot",icon="INFO")
            box.label(text='Standalone brush colour export unsupported')
            details=box.column()
            details.label(text='Game swatches show the default palette')
            details.label(text='Material tables and masks can change RGB')
            if any(t.get('palette_sources',{}).get(scene.mtb_palette_variant)=='default_table_fallback' for t in row['tables']):
                details.label(text='Default-table fallback preview',icon='INFO')
        if supports_target_color(material):
            box = layout.box(); box.label(text='Material color - native TargetColor')
            node = material.node_tree.nodes.get('cus_color') if material.node_tree else None
            if node:
                box.prop(context.object, 'mtb_active_target_color', text='Color')
                if not material.library:
                    box.prop(material, 'useColor', text='Export color override')
                box.label(text='Live material color / Blendermania export')
                box.label(text='Choosing a color enables its export')
            else:
                box.label(text='Native color node is missing', icon='ERROR')
        box = layout.box(); box.label(text='UV coordinates - exported mesh')
        box.prop(scene, 'mtb_uv_scale'); box.operator(MTB_OT_scale_uv.bl_idname)
        box.label(text='Live / selected meshes / active material faces')
        if scene.get('mtb_uv_status'):box.label(text=scene['mtb_uv_status'],icon='INFO')
        box.label(text='World-projected texture scale is unchanged')
        props = getattr(material, 'tm_asset_properties', None)
        custom = bool(props and props.is_asset and props.asset_type == 'CUSTOMMATERIAL')
        if hasattr(material, 'usePhysicsId') and not custom:
            box = layout.box(); box.label(text='Native material overrides - export')
            box.prop(material, 'usePhysicsId')
            if material.usePhysicsId: box.prop(material, 'physicsId')
            box.prop(material, 'useGameplayId')
            if material.useGameplayId: box.prop(material, 'gameplayId')
        if custom:
            cm = props.custom_material
            box = layout.box(); box.label(text='Custom material surface - export')
            box.prop(cm, 'surface_material'); box.prop(cm, 'gameplay_effect')
            if cm.model in addon_module('properties.AssetProperties').SELFILLUM_SCALE_MODELS:
                box.prop(cm, 'selfillum_scale')
            box = layout.box(); box.label(text='Custom texture animation - export')
            try:
                supported = cm.model in addon_module('properties.AssetProperties').UV_ANIM_MODELS
            except RuntimeError:
                supported = False
            if supported:
                box.prop(cm, 'use_tiling')
                if cm.use_tiling:
                    box.prop(cm, 'tiling_u'); box.prop(cm, 'tiling_v')
                for index, anim in enumerate(list(cm.uv_anims)[:2]):
                    box.label(text=f'Animation {index+1}')
                    for field in ('layer', 'anim_type', 'period', 'input_val'):
                        box.prop(anim, field)
                    for field in (('speed_u', 'speed_v') if anim.anim_type == 'TransLinear' else ('frame_count', 'frames_x', 'frames_y')):
                        box.prop(anim, field)
                if len(cm.uv_anims) > 2:
                    box.label(text='Only the first two animations export', icon='INFO')
                row = box.row(align=True)
                row.operator(MTB_OT_uv_animation.bl_idname, text='Add Animation', icon='ADD')
                row.operator(MTB_OT_uv_animation.bl_idname, text='Remove Last', icon='REMOVE').remove = True
            else:
                box.label(text='This custom shader model does not export UV animation')
        else:
            box = layout.box(); box.label(text='Linked shader projection / speed')
            box.label(text='Native shader constants have no override')
            box.label(text='in the current Blendermania item config')
        box = layout.box(); box.label(text='Native terrain vegetation')
        box.label(text='Density / placement belongs to the game shader')
        box.label(text='Foliage Preview does not export those settings')


def tree_model(context):
    active = context.collection
    if active and getattr(active, 'tm_tree_model_group', False) and not active.library:
        return active
    candidates = [c for c in context.object.users_collection
                  if getattr(c, 'tm_tree_model_group', False) and not c.library] if context.object else []
    return candidates[0] if len(candidates) == 1 else None


class MTB_OT_leaf_position(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.leaf_position'
    bl_label = 'Edit Leaf Emission Positions'
    bl_options = {'REGISTER', 'UNDO'}
    remove: bpy.props.BoolProperty(default=False)

    def execute(self, context):
        collection = tree_model(context)
        if collection is None:
            self.report({'ERROR'}, 'Select one editable Blendermania Tree Model collection'); return {'CANCELLED'}
        tree = collection.tm_veget_tree
        if self.remove:
            if tree.propagation_emission_positions:
                tree.propagation_emission_positions.remove(len(tree.propagation_emission_positions) - 1)
        else:
            tree.propagation_emission_positions.add()
        return {'FINISHED'}


class MTB_PT_tree_settings(bpy.types.Panel):
    bl_label = 'Tree Leaf Settings (Export)'
    bl_idname = 'MTB_PT_tree_settings'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Materials Toolbox'
    bl_order = 40

    def draw(self, context):
        layout = self.layout
        collection = tree_model(context)
        if collection is None:
            layout.label(text='Select a Blendermania Tree Model')
            layout.label(text='For tree leaves, not terrain grass density')
            return
        tree = collection.tm_veget_tree
        layout.label(text=collection.name, icon='OUTLINER_COLLECTION')
        for name in ('propagation_max_random_scale_reduction_per_instance', 'enable_random_rotation_y', 'enable_propagation'):
            layout.prop(tree, name)
        if tree.enable_propagation:
            for name in ('propagation_leaf_per_second', 'propagation_leaf_size', 'propagation_emission_spawn_radius', 'propagation_cone_half_angle_degree'):
                layout.prop(tree, name)
            layout.label(text='Emission positions relative to tree model')
            for pos in tree.propagation_emission_positions:
                layout.prop(pos, 'value', text='Position')
            row = layout.row(align=True)
            row.operator(MTB_OT_leaf_position.bl_idname, text='Add Position', icon='ADD')
            row.operator(MTB_OT_leaf_position.bl_idname, text='Remove Last', icon='REMOVE').remove = True
        layout.label(text='Uses Blendermania VegetTrees export fields')


CLASSES = (MTB_OT_palette_grid, MTB_PT_palette_window, MTB_OT_local_material, MTB_OT_palette_preview, MTB_OT_palette_slot, MTB_OT_map_palette, MTB_OT_target_color, MTB_OT_scale_uv, MTB_OT_uv_animation,
           MTB_PT_material_settings, MTB_OT_leaf_position, MTB_PT_tree_settings)


def register():
    for cls in CLASSES: bpy.utils.register_class(cls)
    isolate_palette_panels()
    bpy.types.Material.mtb_target_color = bpy.props.FloatVectorProperty(
        name='Color', description='Live native material color, also exported by Blendermania; editing enables Use Color',
        subtype='COLOR', size=3, min=0, max=1, get=get_target_color, set=set_target_color)
    bpy.types.Object.mtb_active_target_color = bpy.props.FloatVectorProperty(
        name='Color', description='Live color of the active material; linked materials are copied into this object slot',
        subtype='COLOR', size=3, min=0, max=1, get=get_active_target_color, set=set_active_target_color)
    bpy.types.Scene.mtb_palette_choice = bpy.props.EnumProperty(name='Editor color', items=PALETTE_ITEMS, default='Green')
    bpy.types.Scene.mtb_palette_window_scale = bpy.props.FloatProperty(name='Swatch size',default=1.3,min=.6,max=3.,description='Height of swatches in the separate palette window')
    bpy.types.Scene.mtb_palette_window_columns = bpy.props.IntProperty(name='Columns',default=3,min=1,max=6)
    bpy.types.Scene.mtb_palette_colorblind = bpy.props.BoolProperty(name='Colorblind palettes',default=False)
    bpy.types.Scene.mtb_palette_variant = bpy.props.EnumProperty(name='Native palette', items=VARIANT_ITEMS, default='classic')
    bpy.types.Scene.mtb_export_color = bpy.props.FloatVectorProperty(name='Export color', subtype='COLOR', size=4, default=(0., 1., 0., 1.), min=0, max=1)
    bpy.types.Scene.mtb_uv_scale = bpy.props.FloatProperty(name='UV repeat multiplier',get=get_uv_scale,set=set_uv_scale,min=.001,soft_max=10,description='Live repeat relative to original BaseMaterial UVs on selected meshes; preserved in mesh export')


def unregister():
    global _swatches
    _palette_windows.clear()
    restore_palette_panels()
    if _swatches is not None:
        from bpy.utils import previews
        previews.remove(_swatches)
        _swatches = None
    for material in bpy.data.materials:
        if not material.library and BACKUP in material: restore_preview(material)
    for name in ('mtb_palette_window_scale', 'mtb_palette_window_columns', 'mtb_palette_colorblind', 'mtb_palette_choice', 'mtb_palette_variant', 'mtb_export_color', 'mtb_uv_scale'):
        delattr(bpy.types.Scene, name)
    del bpy.types.Material.mtb_target_color
    del bpy.types.Object.mtb_active_target_color
    for cls in reversed(CLASSES): bpy.utils.unregister_class(cls)
