"""Real GUI event-loop regression: load files and use the actual check operator.

Run in an isolated enabled extension profile, without -b. This script never
calls updater.drain() or updater.tick() itself: Blender must run their timer.
"""
import argparse
import importlib
import json
import os
import sys
import time
import traceback
from pathlib import Path

import bpy

p = argparse.ArgumentParser()
p.add_argument('--addon-module', default='bl_ext.toolbox_test.materials_toolbox')
p.add_argument('--output', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
a.output = a.output.resolve()
a.output.mkdir(parents=True, exist_ok=True)
u = importlib.import_module(a.addon_module + '.updater')
state = {'phase': 'startup', 'deadline': time.monotonic() + 90}
receipt = {'passed': False, 'manual_drain_used': False, 'user_blender_untouched': True}

def hide_test_windows():
    if sys.platform != 'win32': return
    import ctypes
    from ctypes import wintypes
    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def hide(hwnd, param):
        pid = wintypes.DWORD()
        ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == os.getpid(): ctypes.windll.user32.ShowWindow(hwnd, 0)
        return True
    ctypes.windll.user32.EnumWindows(callback(hide), 0)

def finish(error=None):
    receipt.update(passed=error is None, error=error)
    (a.output/'verification.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    print('UPDATER_FILE_LOAD_TEST', json.dumps(receipt), flush=True)
    bpy.ops.wm.quit_blender()

def check_operator():
    assert bpy.ops.tm_materials_toolbox.check_update() == {'FINISHED'}
    assert bpy.app.timers.is_registered(u.tick)

def advance():
    try:
        assert time.monotonic() < state['deadline'], (state, u.STATE)
        if state['phase'] == 'startup':
            assert not bpy.app.background and bpy.app.timers.is_registered(u.tick)
            bpy.context.preferences.addons[a.addon_module].preferences.auto_check = False
            receipt['timer_on_gui_startup'] = True
            bpy.ops.wm.save_as_mainfile(filepath=str(a.output/'timer-test.blend'))
            bpy.ops.wm.open_mainfile(filepath=str(a.output/'timer-test.blend'), load_ui=False)
            assert bpy.app.timers.is_registered(u.tick)
            receipt['timer_survives_file_load'] = True
            check_operator()
            state['phase'] = 'after_load'
        elif u.STATE['phase'] == 'error':
            raise RuntimeError(u.STATE['message'])
        elif u.STATE['phase'] in {'current', 'ready'}:
            if state['phase'] == 'after_load':
                receipt['real_check_after_load_completes'] = True
                bpy.app.timers.unregister(u.tick)
                assert not bpy.app.timers.is_registered(u.tick)
                check_operator()
                receipt['manual_check_rearms_missing_timer'] = True
                state['phase'] = 'rearmed'
            elif state['phase'] == 'rearmed':
                receipt['rearmed_check_completes'] = True
                check_operator()
                assert u.STATE['phase'] == 'checking'
                bpy.ops.wm.open_mainfile(filepath=str(a.output/'timer-test.blend'), load_ui=False)
                assert bpy.app.timers.is_registered(u.tick)
                state['phase'] = 'inflight_load'
            elif state['phase'] == 'inflight_load':
                receipt['check_inflight_during_file_load_completes'] = True
                assert not u._busy
                u.unregister()
                assert not bpy.app.timers.is_registered(u.tick)
                receipt['disable_cleans_timer'] = True
                u.register()
                assert bpy.app.timers.is_registered(u.tick)
                receipt['reenable_restores_timer'] = True
                finish()
                return None
        return .1
    except Exception:
        finish(traceback.format_exc())
        return None

hide_test_windows()
bpy.app.timers.register(advance, first_interval=.2, persistent=True)
