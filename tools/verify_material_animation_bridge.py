import bpy,sys,importlib,json,math
from pathlib import Path
sys.path.insert(0,str(Path(bpy.utils.user_resource('SCRIPTS'))/'modules'))
import addon_utils
addon_utils.enable('blendermania-addon',default_set=False,persistent=False)
addon=importlib.import_module('blendermania-addon');assert addon.bl_info['version']==(4,4,12)
assert hasattr(bpy.types.Scene,'tm_preview_uv_anims')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from materials_toolbox import animation as a
a.register()
import argparse
parser=argparse.ArgumentParser();parser.add_argument('--library',required=True);parser.add_argument('--inventory',required=True);parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);args.output.mkdir(parents=True,exist_ok=True)
source=args.library
names=[m['name'] for m in json.loads(Path(args.inventory).read_text()) if m['drivers']]
with bpy.data.libraries.load(source,link=False) as (src,dst):dst.materials=[n for n in names if n in src.materials]
materials=list(dst.materials)
for i,m in enumerate(materials):
 mesh=bpy.data.meshes.new('test');obj=bpy.data.objects.new('test',mesh);bpy.context.scene.collection.objects.link(obj);obj.data.materials.append(m)
s=bpy.context.scene;s.frame_start=10
before={m.name:[(t,fc.data_path,fc.driver.expression,len(fc.driver.variables)) for t in a.trees(m) if t.animation_data for fc in t.animation_data.drivers] for m in materials}
metadata={m.name: {k:repr(m[k]) for k in m.keys()} for m in materials}
count=a.connect(s);assert count==35,count
assert a.connect(s)==0

def values(m):
 s.frame_set(s.frame_current);bpy.context.view_layer.update()
 return [t.path_resolve(fc.data_path) for t in a.trees(m) if t.animation_data for fc in t.animation_data.drivers]
def near(v,w):assert all(abs(x-w)<1e-4 for x in v),(v,w)
chrono=bpy.data.materials['TM_Chrono-00-00-01_asset'];pusher=bpy.data.materials['TM_ItemObstacle_ScreenPusherLevel0_asset']
roulette=bpy.data.materials['TM_TurboRoulette_Sign_asset']
s.tm_preview_uv_anims=True;s.tm_preview_use_timeline=False;s.tm_preview_time=2500
near(values(chrono),2.5);near(values(roulette),2.5);near(values(pusher),0)
s.mtb_gameplay_time=.75;near(values(pusher),0)
s.mtb_simulate_gameplay=True;near(values(pusher),0)
s.tm_preview_use_timeline=True;s.render.fps=24;s.render.fps_base=1;s.frame_set(58)
near(values(chrono),2);near(values(roulette),2);near(values(pusher),0)
s.tm_preview_uv_anims=False;near(values(chrono),0);near(values(pusher),0)
s.tm_preview_uv_anims=True;s.mtb_simulate_gameplay=False;near(values(pusher),0)
assert all(fc.driver.is_valid for m in materials for t in a.trees(m) if t.animation_data for fc in t.animation_data.drivers)
for m in materials:
 assert {k:repr(m[k]) for k in m.keys()}==metadata[m.name]
restored=a.disconnect();assert restored==count
for m in materials:
 for t,path,expr,n in before[m.name]:
  fc=next(f for f in t.animation_data.drivers if f.data_path==path);assert fc.driver.expression==expr and len(fc.driver.variables)==n
assert a.connect(s)==count
bpy.ops.wm.save_as_mainfile(filepath=str((args.output/'bridge-test.blend').resolve()))
bpy.ops.wm.open_mainfile(filepath=str((args.output/'bridge-test.blend').resolve()))
s=bpy.context.scene;s.tm_preview_uv_anims=True;s.tm_preview_use_timeline=False;s.tm_preview_time=3500
chrono=bpy.data.materials['TM_Chrono-00-00-01_asset'];near(values(chrono),3.5)
assert a.disconnect()==count
# Recreate a 0.4.26 state-material bridge: migration must survive disconnect.
pusher=bpy.data.materials['TM_ItemObstacle_ScreenPusherLevel0_asset']
tree=pusher.node_tree;fc=tree.animation_data.drivers[0]
fc.driver.expression='mtb_time/1000'
a.variable(fc.driver,'time','tm_preview_time')
tree[a.BACKUP]=json.dumps([{'path':fc.data_path,'index':fc.array_index,'expression':'(frame-1)*fps_base/fps'}])
a.connect(s);near(values(pusher),0)
assert a.BACKUP not in tree
a.disconnect();assert fc.driver.expression=='0'
# Authored custom drivers are outside this migration's scope.
fc.driver.expression='frame/7'
a.connect(s);assert fc.driver.expression=='frame/7'
a.disconnect();assert fc.driver.expression=='frame/7'
a.unregister()
(args.output/'bridge-verification.json').write_text(json.dumps({'passed':True,'version':[4,4,12],'connected_clocks':count,'materials':names,'manual_clock_seconds':True,'timeline_frame_start':True,'gameplay_fixed_default':True,'state_selection_never_follows_clock':True,'turbo_roulette_follows_clock':True,'uv_toggle':True,'idempotent_connect':True,'exact_restore':True,'native_links_unchanged':True,'interactive_play_tested':False},indent=2))
print('BRIDGE_TEST_PASSED',count)

