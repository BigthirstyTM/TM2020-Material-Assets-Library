"""Verify native palette grid display and real swatch operations independently."""
import sys,json,argparse
from pathlib import Path
from types import SimpleNamespace
import bpy
p=argparse.ArgumentParser();p.add_argument('--library',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.output=a.output.resolve();a.output.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(bpy.utils.user_resource('SCRIPTS'))/'modules'));sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import addon_utils
addon_utils.enable('blendermania-addon',default_set=False)
from materials_toolbox import settings as s,masks
from materials_toolbox import workflow
workflow.register();s.register()
with bpy.data.libraries.load(a.library,link=True) as (src,dst):dst.materials=['TM_RoadTech_asset']
source=dst.materials[0];bpy.ops.mesh.primitive_plane_add();obj=bpy.context.object;obj.data.materials.append(source)
class Layout:
 def __init__(self):self.buttons=[];self.labels=[];self.columns=None
 def grid_flow(self,**kw):self.columns=kw['columns'];return self
 def box(self):return self
 def label(self,**kw):self.labels.append(kw.get('text'))
 def row(self,**kw):return self
 def operator(self,ident,**kw):
  result=SimpleNamespace(id=ident,kwargs=kw);self.buttons.append(result);return result
layout=Layout();s.draw_palette_grid(layout,bpy.context)
assert layout.columns==3
assert [b.kwargs['text'] for b in layout.buttons if b.id==s.MTB_OT_choose_palette.bl_idname]==list(s.NATIVE_PALETTES)
assert len(layout.buttons)==78
for button in layout.buttons:
 if button.id==s.MTB_OT_choose_palette.bl_idname:continue
 assert bpy.ops.tm_materials_toolbox.choose_palette(variant=button.variant)=={'FINISHED'}
 assert button.kwargs['text']=='' and button.variant in {v[0] for v in s.VARIANT_ITEMS}
 assert bpy.ops.tm_materials_toolbox.palette_slot(choice=button.choice,variant=button.variant)=={'FINISHED'}
 assert bpy.context.scene.mtb_palette_variant==button.variant
 assert bpy.context.scene.mtb_palette_choice==button.choice
 local=obj.active_material;expected=s.palette_rgb(s.record(local),button.choice,button.variant)
 for socket,kind in masks.controls(local):
  actual=list(socket.default_value) if kind.startswith('color') else [socket.default_value]
  assert max(abs(x-y) for x,y in zip(actual,expected if kind=='color' else [1]))<1e-6
assert source.library and obj.active_material!=source and obj.active_material.library is None
bpy.context.scene.mtb_palette_colorblind=True
blind=Layout();s.draw_palette_grid(blind,bpy.context)
assert len(blind.buttons)==78 and all(x.variant=='colorblind' or x.variant.endswith('_colorblind') for x in blind.buttons)
for button in blind.buttons:
 if button.id==s.MTB_OT_choose_palette.bl_idname:continue
 assert bpy.ops.tm_materials_toolbox.choose_palette(variant=button.variant)=={'FINISHED'}
 assert bpy.ops.tm_materials_toolbox.palette_slot(choice=button.choice,variant=button.variant)=={'FINISHED'}
# A placed map item keeps the native slot identifier independent of palette RGB.
obj.tm_map_object_kind='Item';obj.tm_map_object_path='PaletteGridTest.Item.Gbx'
assert bpy.ops.tm_materials_toolbox.choose_palette(variant='cyan_colorblind')=={'FINISHED'}
assert bpy.ops.tm_materials_toolbox.palette_slot(choice='Red',variant='cyan_colorblind')=={'FINISHED'}
assert obj.tm_map_object_difficultycolor=='Red'
assert bpy.context.scene.mtb_palette_variant=='cyan_colorblind'
assert bpy.ops.tm_materials_toolbox.palette_preview(restore=True)=={'FINISHED'}
assert s.BACKUP not in obj.active_material and bpy.context.scene.mtb_palette_choice=='Default'
# UI colours are from Default native table, while shader RGB remains its own.
def srgb(v):return round((12.92*v if v<=.0031308 else 1.055*v**(1/2.4)-.055)*255)
classic=next(s.editor_palette_rows())[2]
assert len(classic)==5
assert s.palette_rgb(s.record(obj.active_material),'Green','classic')!=classic[1]
# Configure a real isolated Blender editor, without opening a user GUI window.
window=bpy.context.window;area=window.screen.areas[0];old_type=area.type
s.configure_palette_window(window)
assert area.type=='PROPERTIES' and area.spaces.active.context=='MATERIAL'
assert area.spaces.active.search_filter==''  # Background regions must not run RNA UI search callbacks
assert s.MTB_PT_palette_window.poll(bpy.context)
bpy.context.scene.mtb_palette_window_scale=2.2
bpy.context.scene.mtb_palette_window_columns=5
scaled=Layout();s.draw_palette_grid(scaled,bpy.context,columns=5,scale=2.2)
assert scaled.columns==5 and abs(scaled.scale_y-2.2)<1e-6 and len(scaled.buttons)==78
area.type=old_type
name=obj.active_material.name;bpy.ops.wm.save_as_mainfile(filepath=str(a.output/'palette-grid.blend'))
bpy.ops.wm.open_mainfile(filepath=str(a.output/'palette-grid.blend'),load_ui=False)
assert bpy.context.scene.mtb_palette_colorblind and bpy.context.scene.mtb_palette_variant=='cyan_colorblind'
assert abs(bpy.context.scene.mtb_palette_window_scale-2.2)<1e-6 and bpy.context.scene.mtb_palette_window_columns==5
s.unregister();workflow.unregister();assert not hasattr(bpy.types.Scene,'mtb_palette_colorblind')
assert not hasattr(bpy.types.Scene,'mtb_palette_window_scale') and not s._palette_windows
receipt=dict(passed=True,palette_cards=13,normal_buttons=65,colorblind_buttons=65,columns=3,linked_material_localized=True,native_item_slot_separate=True,display_table_separate=True,restore_and_save_reopen=True,persistent_editor_configured=True,scale_columns_save_reopen=True,interactive_window_tested=False,game_tested=False)
(a.output/'verification.json').write_text(json.dumps(receipt,indent=2));print('PALETTE_GRID_PASSED',json.dumps(receipt))
