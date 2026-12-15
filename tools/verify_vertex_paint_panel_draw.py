"""Real native UILayout regression: ensure Alpha/RGB panels draw through painting controls."""
import bpy,sys,json,traceback
from pathlib import Path
from types import SimpleNamespace
root=Path(sys.argv[sys.argv.index('--')+1]);root.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import materials_toolbox as toolbox
toolbox.register();bpy.context.preferences.view.show_splash=False
objects={}
for key,name in [('RGB','TM_CustomSand_asset'),('ALPHA','TM_DecoHill2_asset')]:
 bpy.ops.mesh.primitive_plane_add();ob=bpy.context.object;ob.data.materials.append(bpy.data.materials.new(name));objects[key]=ob
class TrackedLayout:
 def __init__(self,layout,records):object.__setattr__(self,'native',layout);object.__setattr__(self,'records',records)
 def __setattr__(self,name,value):setattr(self.native,name,value)
 def __getattr__(self,name):
  original=getattr(self.native,name)
  if name in {'row','column','box','split','grid_flow'}:
   return lambda *a,**k:TrackedLayout(original(*a,**k),self.records)
  if name=='operator':
   def operator(*args,**kwargs):
    self.records.append(dict(operator=args[0],text=kwargs.get('text'),icon=kwargs.get('icon')))
    return original(*args,**kwargs)
   return operator
  return original
class TEST_PT_paint_draw(bpy.types.Panel):
 bl_idname='TEST_PT_paint_draw';bl_label='Vertex Paint regression';bl_space_type='VIEW_3D';bl_region_type='UI'
 def draw(self,context):
  try:
   proof={}
   for key,ob in objects.items():
    self.layout.label(text=key)
    records=[]
    with context.temp_override(object=ob,active_object=ob):
     toolbox.vertex_alpha_tools.MTB_PT_vertex_alpha.draw(SimpleNamespace(layout=TrackedLayout(self.layout,records)),bpy.context)
    texts={r['text'] for r in records}
    required={'Fill selection','Material Preview','Paint RGB','Reset RGB to original'} if key=='RGB' else {'Fill selection','Paint Alpha','Prepare Color','Invert','Reset to original','Material Preview'}
    assert required<=texts,(key,required-texts)
    assert 'Record current as original' not in texts,key
    proof[key]=records
   (root/'ui-draw.json').write_text(json.dumps(dict(passed=True,actual_native_layout=True,channels=proof),indent=2))
  except Exception:(root/'ui-error.txt').write_text(traceback.format_exc())
bpy.utils.register_class(TEST_PT_paint_draw)
stage=0
def step():
 global stage
 if not stage:
  stage=1
  area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D');region=next(r for r in area.regions if r.type=='WINDOW')
  with bpy.context.temp_override(area=area,region=region):bpy.ops.wm.call_panel(name='TEST_PT_paint_draw',keep_open=True)
  return 4
 bpy.ops.screen.screenshot(filepath=str(root/'native-paint-panels.png'));bpy.ops.wm.quit_blender()
bpy.app.timers.register(step,first_interval=7)
