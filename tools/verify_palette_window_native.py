"""Isolated native-window test. Run without -b; quits only this Blender process."""
import argparse,json,sys,traceback,os
from pathlib import Path
import bpy
p=argparse.ArgumentParser();p.add_argument('--library',required=True);p.add_argument('--output',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.output=a.output.resolve();a.output.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from materials_toolbox import settings as s
s.register();main=bpy.context.window;before=[(area.as_pointer(),area.type) for area in main.screen.areas]
with bpy.data.libraries.load(a.library,link=False) as (src,dst):dst.materials=['TM_RoadTech_asset']
obj=bpy.context.scene.objects.get('Cube');obj.data.materials.clear();obj.data.materials.append(dst.materials[0]);bpy.context.view_layer.objects.active=obj
state={}
def host_poll(cls):
 try:return cls.poll(bpy.context)
 except Exception as error:return (type(error).__name__,str(error))
with bpy.context.temp_override(window=main,area=next(x for x in main.screen.areas if x.type=='PROPERTIES')):
 baseline={cls:host_poll(cls) for cls in s._palette_panel_polls}
def hide_test_windows():
 if sys.platform!='win32':return
 import ctypes
 from ctypes import wintypes
 callback=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
 def hide(hwnd,param):
  pid=wintypes.DWORD();ctypes.windll.user32.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
  if pid.value==os.getpid():ctypes.windll.user32.ShowWindow(hwnd,0)
  return True
 ctypes.windll.user32.EnumWindows(callback(hide),0)
def fail():
 (a.output/'verification.json').write_text(json.dumps(dict(passed=False,error=traceback.format_exc()),indent=2))
 bpy.ops.wm.quit_blender()
def open_window():
 try:
  assert not bpy.app.background
  area=next(x for x in main.screen.areas if x.type=='VIEW_3D')
  region=next(r for r in area.regions if r.type=='WINDOW')
  with bpy.context.temp_override(window=main,area=area,region=region):
   assert bpy.ops.tm_materials_toolbox.palette_grid('INVOKE_DEFAULT')=={'FINISHED'}
  state['window']=next(w for w in bpy.context.window_manager.windows if w!=main)
  hide_test_windows()
  bpy.app.timers.register(check_open,first_interval=.6)
 except Exception:fail()
 return None
def check_open():
 try:
  window=state['window'];area=window.screen.areas[0]
  assert len(bpy.context.window_manager.windows)==2
  assert area.type=='PROPERTIES' and area.spaces.active.context=='MATERIAL'
  assert not area.spaces.active.show_region_header
  assert next(r for r in area.regions if r.type=='NAVIGATION_BAR').width<=1
  region=next(r for r in area.regions if r.type=='WINDOW')
  with bpy.context.temp_override(window=window,area=area,region=region):
   assert s.MTB_PT_palette_window.poll(bpy.context)
   assert s._palette_panel_polls
   assert all(not cls.poll(bpy.context) for cls in s._palette_panel_polls)
   assert bpy.ops.tm_materials_toolbox.choose_palette(variant='classic')=={'FINISHED'}
   assert bpy.ops.tm_materials_toolbox.palette_slot(choice='Blue',variant='classic')=={'FINISHED'}
   bpy.context.scene.mtb_palette_window_scale=2.;bpy.context.scene.mtb_palette_window_columns=4
  # Operating in the main window must neither dismiss nor duplicate palettes.
  with bpy.context.temp_override(window=main,area=main.screen.areas[0]):
   bpy.context.scene.frame_set(5)
   assert bpy.ops.tm_materials_toolbox.palette_grid('INVOKE_DEFAULT')=={'FINISHED'}
  assert len(bpy.context.window_manager.windows)==2
  assert before==[(x.as_pointer(),x.type) for x in main.screen.areas]
  with bpy.context.temp_override(window=main,area=next(x for x in main.screen.areas if x.type=='PROPERTIES')):
   assert baseline=={cls:host_poll(cls) for cls in baseline}
  with bpy.context.temp_override(window=window,area=area,region=region):
   assert bpy.ops.wm.window_close()=={'FINISHED'}
  bpy.app.timers.register(reopen,first_interval=.3)
 except Exception:fail()
 return None
def reopen():
 try:
  assert len(bpy.context.window_manager.windows)==1
  area=next(x for x in main.screen.areas if x.type=='VIEW_3D')
  with bpy.context.temp_override(window=main,area=area):
   assert bpy.ops.tm_materials_toolbox.palette_grid('INVOKE_DEFAULT')=={'FINISHED'}
  hide_test_windows()
  assert len(bpy.context.window_manager.windows)==2
  assert len(s._palette_windows)==1
  bpy.app.timers.register(finish,first_interval=.5)
 except Exception:fail()
 return None
def finish():
 try:
  window=next(w for w in bpy.context.window_manager.windows if w!=main)
  assert not window.screen.areas[0].spaces.active.show_region_header
  with bpy.context.temp_override(window=window,area=window.screen.areas[0]):
   bpy.ops.screen.screenshot(filepath=str(a.output/'palette-window.png'))
  receipt=dict(passed=True,native_gui_window_open=True,only_palette_panel=True,editor_chrome_hidden=True,swatch_operator_in_new_window=True,
   main_context_does_not_dismiss=True,duplicate_open_prevented=True,native_close_and_reopen=True,
   scale_columns_set=True,main_workspace_unchanged=True,manual_edge_drag_tested=False,user_blender_untouched=True)
  (a.output/'verification.json').write_text(json.dumps(receipt,indent=2))
  with bpy.context.temp_override(window=window):bpy.ops.wm.window_close()
  s.unregister();assert not s._palette_panel_polls;bpy.ops.wm.quit_blender()
 except Exception:fail()
 return None
bpy.app.timers.register(open_window,first_interval=1.)
