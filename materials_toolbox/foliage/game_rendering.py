"""Read/write the client's 3D TextureDecals setting, never an item spawn flag."""
import ctypes
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import time

import bpy

KEY = 'Decals_3D (TextureDecals)'
DEFAULT_CONFIG = Path.home() / 'Documents/Trackmania2020/Config/Default.json'
_process_cache = (0.0, None, '')
_last_error = ''


def game_running(fresh=False):
    """Enumerate Windows process names without focus, input or a console window."""
    global _process_cache
    now = time.monotonic()
    if not fresh and now - _process_cache[0] < 1.0:
        if _process_cache[1] is None:
            raise RuntimeError(_process_cache[2])
        return _process_cache[1]
    if os.name != 'nt':
        raise RuntimeError('Game process detection is available on Windows only')
    from ctypes import wintypes

    class ProcessEntry(ctypes.Structure):
        _fields_ = [('dwSize', wintypes.DWORD), ('cntUsage', wintypes.DWORD),
                    ('th32ProcessID', wintypes.DWORD), ('th32DefaultHeapID', ctypes.c_size_t),
                    ('th32ModuleID', wintypes.DWORD), ('cntThreads', wintypes.DWORD),
                    ('th32ParentProcessID', wintypes.DWORD), ('pcPriClassBase', wintypes.LONG),
                    ('dwFlags', wintypes.DWORD), ('szExeFile', wintypes.WCHAR * 260)]

    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    snapshot = kernel.CreateToolhelp32Snapshot
    snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    snapshot.restype = wintypes.HANDLE
    first, following, close = kernel.Process32FirstW, kernel.Process32NextW, kernel.CloseHandle
    for function in (first, following):
        function.argtypes = [wintypes.HANDLE, ctypes.POINTER(ProcessEntry)]
        function.restype = wintypes.BOOL
    close.argtypes = [wintypes.HANDLE]
    close.restype = wintypes.BOOL
    handle = snapshot(2, 0)  # TH32CS_SNAPPROCESS
    if handle == ctypes.c_void_p(-1).value:
        raise OSError(ctypes.get_last_error(), 'Cannot inspect running game processes')
    found = False
    try:
        entry = ProcessEntry()
        entry.dwSize = ctypes.sizeof(entry)
        if not first(handle, ctypes.byref(entry)):
            raise OSError(ctypes.get_last_error(), 'Cannot enumerate running processes')
        while True:
            if entry.szExeFile.lower() in {'trackmania.exe', 'trackmanianext.exe'}:
                found = True
                break
            if not following(handle, ctypes.byref(entry)):
                if ctypes.get_last_error() != 18:  # ERROR_NO_MORE_FILES
                    raise OSError(ctypes.get_last_error(), 'Incomplete process enumeration')
                break
    finally:
        close(handle)
    _process_cache = (now, found, '')
    return found


def read_config(path):
    raw = Path(path).read_bytes()
    data = json.loads(raw.decode('utf-8-sig'))
    if type(data.get('IsSafeMode', False)) is not bool:
        raise ValueError('Invalid IsSafeMode value in game configuration')
    profile = 'DisplaySafe' if data.get('IsSafeMode', False) else 'Display'
    if not isinstance(data.get(profile), dict) or type(data[profile].get(KEY)) is not bool:
        raise ValueError('Game configuration has no Boolean 3D TextureDecals setting')
    return raw, data, profile


def updated_config(raw, enabled):
    """Change just the active profile's existing literal, preserving formatting."""
    if type(enabled) is not bool:
        raise ValueError('Expected a Boolean')
    text = raw.decode('utf-8-sig')
    data = json.loads(text)
    if type(data.get('IsSafeMode', False)) is not bool:
        raise ValueError('Invalid IsSafeMode value')
    profile = 'DisplaySafe' if data.get('IsSafeMode', False) else 'Display'
    if not isinstance(data.get(profile), dict) or type(data[profile].get(KEY)) is not bool:
        raise ValueError('Missing Boolean 3D TextureDecals setting')
    matches = list(re.finditer(r'"' + profile + r'"\s*:\s*(?=\{)', text))
    if len(matches) != 1:
        raise ValueError('Ambiguous display profile in game configuration')
    start = matches[0].end()
    decoded, length = json.JSONDecoder().raw_decode(text[start:])
    if decoded != data[profile]:
        raise ValueError('Display profile could not be identified safely')
    segment = text[start:start + length]
    setting = list(re.finditer(r'"' + re.escape(KEY) + r'"\s*:\s*(true|false)\b', segment))
    if len(setting) != 1:
        raise ValueError('Ambiguous 3D TextureDecals setting')
    match = setting[0]
    a, b = start + match.start(1), start + match.end(1)
    result = text[:a] + ('true' if enabled else 'false') + text[b:]
    data[profile][KEY] = enabled
    if json.loads(result) != data:
        raise ValueError('Unexpected change to another game setting')
    encoded = result.encode('utf-8')
    return (b'\xef\xbb\xbf' + encoded) if raw.startswith(b'\xef\xbb\xbf') else encoded


def write_config(path, enabled, running_check=game_running):
    if running_check(fresh=True):
        raise RuntimeError('Close Trackmania before changing its saved render setting')
    path = Path(path)
    raw, data, profile = read_config(path)
    if data[profile][KEY] == enabled:
        return False
    updated = updated_config(raw, enabled)
    backup = path.with_name(path.name + '.tm-toolbox-foliage.original')
    # Keep the first backup; never replace it with a later toggled configuration.
    try:
        with backup.open('xb') as stream:
            stream.write(raw)
    except FileExistsError:
        pass
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.tm-foliage-', delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(updated)
            stream.flush()
            os.fsync(stream.fileno())
        shutil.copymode(path, temporary)
        if running_check(fresh=True) or path.read_bytes() != raw:
            raise RuntimeError('Game or configuration changed during the update; nothing applied')
        os.replace(temporary, path)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    if path.read_bytes() != updated:
        raise RuntimeError('Could not verify the saved game setting')
    return True


def config_path(scene):
    return Path(bpy.path.abspath(scene.tm_foliage_game_config))


def state(scene):
    try:
        _, data, profile = read_config(config_path(scene))
        running = game_running()
        return data[profile][KEY], not running, ('Close Trackmania to change this setting' if running else '')
    except (OSError, ValueError, RuntimeError) as exc:
        return False, False, str(exc)


def get_enabled(scene):
    try:
        _, data, profile = read_config(config_path(scene))
        return data[profile][KEY]
    except (OSError, ValueError):
        return False


def set_enabled(scene, enabled):
    global _last_error
    try:
        write_config(config_path(scene), bool(enabled))
        _last_error = ''
    except (OSError, ValueError, RuntimeError) as exc:
        _last_error = str(exc)
        print('Trackmania foliage render setting:', exc)


def draw(layout, context):
    from .. import ui
    box = layout.box()
    _, editable, message = state(context.scene)
    row = box.row()
    row.enabled = editable
    row.prop(context.scene, 'tm_foliage_game_rendering', text='3D texture decals (game, global)')
    if message:
        ui.note(box, message, context, icon='INFO')
    if message and message != 'Close Trackmania to change this setting':
        box.prop(context.scene, 'tm_foliage_game_config', text='Game config')
    if _last_error:
        ui.note(box, _last_error, context, icon='ERROR')


def register():
    bpy.types.Scene.tm_foliage_game_config = bpy.props.StringProperty(
        name='Trackmania render configuration', subtype='FILE_PATH', default=str(DEFAULT_CONFIG),
        description='Trackmania Config/Default.json containing the client 3D TextureDecals setting')
    bpy.types.Scene.tm_foliage_game_rendering = bpy.props.BoolProperty(
        name='3D texture decals (game, global)', get=get_enabled, set=set_enabled,
        options={'SKIP_SAVE'},
        description='Allow native 3D texture decals in the active saved game graphics profile. Close Trackmania before changing; applies at next launch on this PC. Global client setting, not exported with items. Does not force generation at every placement or override masks/random selection')


def unregister():
    global _last_error, _process_cache
    del bpy.types.Scene.tm_foliage_game_rendering
    del bpy.types.Scene.tm_foliage_game_config
    _last_error = ''
    _process_cache = (0.0, None, '')
