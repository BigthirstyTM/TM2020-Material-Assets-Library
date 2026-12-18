"""Real Blender registration, native-material routing and focus precedence checks."""
import argparse
import importlib
import json
from pathlib import Path
import sys
import bpy
import addon_utils

p = argparse.ArgumentParser()
p.add_argument('--library', required=True)
p.add_argument('--output', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
package = addon_utils.enable('materials_toolbox', default_set=True)
assert package is not None
f = package.panel_focus
prefs = f.preferences(bpy.context)
assert prefs and not prefs.auto_focus_panels and not prefs.auto_material_panels
state = bpy.context.screen.mtb_panel_state
assert state.material and state.updates and not state.vertex
assert len(f._wrapped) == len(f.PANELS)
assert prefs.classic_panel_layout
assert all('HIDE_HEADER' not in getattr(cls, 'bl_options', set()) for cls, _ in f._wrapped)
assert all('HIDE_HEADER' in cls.bl_options for cls in f._smart_classes)
assert all(cls.poll(bpy.context) for cls, _ in f._wrapped)
assert not any(cls.poll(bpy.context) for cls in f._smart_classes)
prefs.classic_panel_layout = False
assert not any(cls.poll(bpy.context) for cls, _ in f._wrapped)
assert all(cls.poll(bpy.context) for cls in f._smart_classes)
f.toggle(state, 'vertex', True)
assert [k for k in f.KEYS if getattr(state, k)] == ['vertex']
f.toggle(state, 'animation', False)
assert state.vertex and state.animation
f.apply_material(state, {'vertex', 'foliage', 'material'}, True)
assert {k for k in f.KEYS if getattr(state, k)} == {'vertex', 'foliage', 'material'}
f.toggle(state, 'settings', True)
assert {k for k in f.KEYS if getattr(state, k)} == {'settings'}
f.toggle(state, 'settings', True)
assert not any(getattr(state, k) for k in f.KEYS)

names = ['TM_PlatformDirt_DecoHill_asset', 'TM_Chrono-00-00-01_asset',
         'TM_BlueBay_Land_asset', 'TM_RoadTech_asset', 'TM_Water_asset']
with bpy.data.libraries.load(a.library, link=False) as (src, dst):
    assert all(name in src.materials for name in names)
    dst.materials = list(names)
materials = list(dst.materials)
routes = {m.name: sorted(f.related_panels(m)) for m in materials}
assert 'vertex' in routes[names[0]], routes
assert 'animation' in routes[names[1]], routes
assert 'foliage' in routes[names[2]], routes
assert 'material' in routes[names[3]], routes
assert {'vertex', 'animation', 'material'} <= set(routes[names[4]]), routes
assert f.related_panels(None) == set()
# Audited RGB and inactive-alpha cases, independent of display names.
rgb = bpy.data.materials.new('Renamed RGB material')
from materials_toolbox import material_registry
paint_records={key:row['paint'] for key,row in material_registry.data()['materials'].items() if row['paint']}
rgb['tm_asset_id'] = next(key for key, row in paint_records.items()
                          if row.get('channel') == 'RGB')
assert 'vertex' in f.related_panels(rgb)
inactive = bpy.data.materials.new('Inactive alpha option')
inactive['tm_asset_id'] = next(key for key, row in paint_records.items()
                               if row['status'] == 'alpha_option_without_layer')
assert 'vertex' not in f.related_panels(inactive)
flipbook = bpy.data.materials.new('Renamed moving-group screen')
flipbook['tm_moving_group_flipbook'] = True
assert 'animation' in f.related_panels(flipbook)
# Real object selection, material drop into same slot, and slot changes.
bpy.ops.mesh.primitive_cube_add()
obj = bpy.context.object
obj.data.materials.append(materials[0])
prefs.auto_focus_panels = True
prefs.auto_material_panels = True
window = bpy.context.window
assert f.follow_selection(window, prefs)
assert state.vertex
f.toggle(state, 'vertex', True)
assert not state.vertex
assert not f.follow_selection(window, prefs)
assert not state.vertex, 'Polling reopened a manually closed section'
obj.data.materials[0] = materials[1]
assert f.follow_selection(window, prefs)
assert state.animation and not state.vertex
obj.data.materials.append(materials[0])
obj.active_material_index = 1
assert f.follow_selection(window, prefs) and state.vertex
obj2 = obj.copy()
obj2.data = obj.data.copy()
bpy.context.collection.objects.link(obj2)
bpy.context.view_layer.objects.active = obj2
assert f.follow_selection(window, prefs), 'Selecting another mesh with same material must trigger focus'
prefs.auto_focus_panels = False
f.toggle(state, 'cleanup', False)
obj2.active_material_index = 0
assert f.follow_selection(window, prefs)
assert state.cleanup and state.animation, 'Non-focus auto-open must preserve unrelated panels'
prefs.auto_material_panels = False
f.toggle(state, 'animation', False)
obj2.active_material_index = 1
f.tick()
assert not state.animation and state.cleanup
prefs.auto_focus_panels = True
prefs.auto_material_panels = True
prefs.classic_panel_layout = True
before_classic = {k: getattr(state, k) for k in f.KEYS}
f.tick()
assert before_classic == {k: getattr(state, k) for k in f.KEYS}
assert prefs.auto_focus_panels and prefs.auto_material_panels
assert all(cls.poll(bpy.context) for cls, _ in f._wrapped)
prefs.classic_panel_layout = False
f.tick()
assert state.vertex and not state.cleanup

# Actual RNA operator and reload cleanup; no geometry edits caused by routing.
assert bpy.ops.tm_materials_toolbox.toggle_panel(key='settings') == {'FINISHED'}
assert state.settings
assert len(obj.data.vertices) == 8 and not obj.data.color_attributes
addon_utils.disable('materials_toolbox', default_set=True)
assert not hasattr(bpy.types.Screen, 'mtb_panel_state')
assert not f._wrapped and not f._signatures
assert f.loaded not in bpy.app.handlers.load_post
assert not bpy.app.timers.is_registered(f.tick)
package = addon_utils.enable('materials_toolbox', default_set=True)
assert package is not None and len(package.panel_focus._wrapped) == len(package.panel_focus.PANELS)
addon_utils.disable('materials_toolbox', default_set=True)
a.output.parent.mkdir(parents=True, exist_ok=True)
a.output.write_text(json.dumps(dict(passed=True, routes=routes,
    manual_focus=True, automatic_group_focus=True, manual_close_respected=True,
    selection_drop_and_slot_changes=True, disabled_does_not_follow=True,
    unregister_reregister=True), indent=2))
print('TOOLBOX_PANEL_FOCUS_VERIFIED', flush=True)
