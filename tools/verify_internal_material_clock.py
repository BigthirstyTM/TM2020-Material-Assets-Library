"""Exercise real shared-clock ticks with a stationary timeline and newly applied assets."""
import argparse, importlib, json, sys
from pathlib import Path
import bpy, addon_utils
p=argparse.ArgumentParser();p.add_argument('--library',required=True);p.add_argument('--output',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.output.mkdir(parents=True,exist_ok=True)
scripts=Path(bpy.utils.user_resource('SCRIPTS'));sys.path[:0]=[str(scripts/'modules'),str(scripts/'addons'),str(Path(__file__).resolve().parents[1])]
addon_utils.enable('blendermania-addon',default_set=False)
from materials_toolbox import animation as bridge
bridge.register()
shared=importlib.import_module('blendermania-addon.utils.Animations')
names=['TM_Chrono-00-00-01_asset','TM_ItemObstacle_ScreenPusherLevel0_asset','TM_Water_asset','TM_TurboRoulette_Sign_asset','TM_Experimental_Vehicles_ExhaustFlame2_asset']
with bpy.data.libraries.load(a.library) as (src,dst):dst.materials=list(names)
chrono,pusher,water,roulette,exhaust=dst.materials
scene=bpy.context.scene;frame=scene.frame_current
def apply(material):
    bpy.ops.mesh.primitive_plane_add();bpy.context.object.data.materials.append(material)
def clocks(material):
    bpy.context.view_layer.update()
    return [t.path_resolve(fc.data_path) for t in bridge.trees(material) if t.animation_data for fc in t.animation_data.drivers]
apply(chrono);apply(pusher);apply(water);apply(exhaust)
scene.tm_preview_uv_anims=True;scene.tm_preview_use_timeline=False;scene.tm_preview_playing=False
assert bridge.discover()==1.0
assert sum(len(json.loads(t[bridge.BACKUP])) for t in bridge.connected_trees())==2
assert bridge.connect(scene)==0
for ms in (100,2500,3500):
    scene.tm_preview_time=ms
    assert abs(clocks(chrono)[0]-ms/1000)<1e-4
    assert abs(scene['_tm_uv_anim_time']-ms/1000)<1e-4
    assert abs(clocks(pusher)[0])<1e-4
    assert scene.frame_current==frame
# New material is connected without clicking Connect Materials again.
apply(roulette);bridge.discover();scene.tm_preview_time=4250
assert abs(clocks(roulette)[0]-4.25)<1e-4
assert bpy.ops.tm_materials_toolbox.animation_play()=={'FINISHED'}
assert scene.tm_preview_playing and not scene.tm_preview_use_timeline
before=scene.tm_preview_time;shared._last[0]-=.125
assert shared._tick() is not None
assert scene.tm_preview_time>before+100 and scene.frame_current==frame
assert abs(clocks(chrono)[0]-scene.tm_preview_time/1000)<1e-4
assert abs(clocks(roulette)[0]-scene.tm_preview_time/1000)<1e-4
assert abs(clocks(pusher)[0])<1e-4
scene.tm_preview_playing=False;assert shared._tick() is None
# Timeline mode remains available, with the scene start frame as time zero.
scene.frame_start=10;scene.render.fps=24;scene.tm_preview_use_timeline=True;scene.frame_set(58)
assert abs(clocks(chrono)[0]-2)<1e-4
scene.tm_preview_uv_anims=False;assert abs(clocks(chrono)[0])<1e-4
scene.tm_preview_uv_anims=True
bpy.ops.wm.save_as_mainfile(filepath=str((a.output/'clock.blend').resolve()))
bpy.ops.wm.open_mainfile(filepath=str((a.output/'clock.blend').resolve()),load_ui=False)
scene=bpy.context.scene;scene.tm_preview_use_timeline=False;scene.tm_preview_time=5500
assert abs(clocks(bpy.data.materials[names[0]])[0]-5.5)<1e-4
assert bpy.ops.tm_materials_toolbox.animation_disconnect()=={'FINISHED'}
assert not scene.mtb_auto_connect_animation
assert not list(bridge.connected_trees())
assert bridge.discover()==1.0 and not list(bridge.connected_trees())
scene.tm_preview_playing=False;bridge.unregister()
assert bridge.loaded not in bpy.app.handlers.load_post and not bpy.app.timers.is_registered(bridge.discover)
(a.output/'verification.json').write_text(json.dumps(dict(passed=True,manual_clock_without_frame_set=True,
    actual_internal_tick_without_timeline=True,auto_connect_new_material=True,gameplay_state_fixed=True,
    custom_attribute_clock=True,timeline_and_uv_toggle=True,save_reopen=True,restore_disables_reconnect=True,handlers_cleaned=True),indent=2))
print('INTERNAL_MATERIAL_CLOCK_VERIFIED')
