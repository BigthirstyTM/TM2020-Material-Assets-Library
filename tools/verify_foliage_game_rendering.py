"""Exercise the real checkbox against temporary config copies, never user settings."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

import bpy

root = Path(sys.argv[sys.argv.index('--') + 1]) if '--' in sys.argv else Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
import materials_toolbox as toolbox
from materials_toolbox.foliage import game_rendering as game

real_before = game.DEFAULT_CONFIG.read_bytes()
sample = (b'\xef\xbb\xbf{\r\n  "IsSafeMode": false,\r\n'
          b'  "Display": {"Decals_3D (TextureDecals)": true, "Other": "keep"},\r\n'
          b'  "DisplaySafe": {"Decals_3D (TextureDecals)": false}, "Unrelated": [1,2,3]\r\n}\r\n')
changed = game.updated_config(sample, False)
assert changed == sample.replace(b'(TextureDecals)": true', b'(TextureDecals)": false', 1)
safe = sample.replace(b'"IsSafeMode": false', b'"IsSafeMode": true')
safe_result = game.updated_config(safe, True)
assert json.loads(safe_result)['DisplaySafe'][game.KEY] is True
assert json.loads(safe_result)['Display'] == json.loads(safe)['Display']
for invalid in (b'{}', b'not json', b'{"Display":{"Decals_3D (TextureDecals)":1}}',
                b'{"Display":{"Decals_3D (TextureDecals)":true},"IsSafeMode":1}'):
    try:
        game.updated_config(invalid, False)
        raise AssertionError('Invalid config accepted')
    except ValueError:
        pass

with tempfile.TemporaryDirectory(prefix='tm-foliage-config-test-') as folder:
    path = Path(folder) / 'Default.json'
    path.write_bytes(sample)
    closed = lambda **kw: False
    assert game.write_config(path, True, running_check=closed) is False
    backup = path.with_name(path.name + '.tm-toolbox-foliage.original')
    assert not backup.exists()
    assert game.write_config(path, False, running_check=closed)
    assert path.read_bytes() == changed and backup.read_bytes() == sample
    assert game.write_config(path, True, running_check=closed)
    assert backup.read_bytes() == sample
    try:
        game.write_config(path, False, running_check=lambda **kw: True)
        raise AssertionError('Running game was not blocked')
    except RuntimeError:
        pass
    assert path.read_bytes() == sample
    calls = []
    def concurrent(**kw):
        calls.append(1)
        if len(calls) == 2:
            path.write_bytes(sample + b' ')
        return False
    try:
        game.write_config(path, False, running_check=concurrent)
        raise AssertionError('Concurrent config edit was overwritten')
    except RuntimeError:
        pass
    assert path.read_bytes() == sample + b' '
    assert not list(Path(folder).glob('.tm-foliage-*'))

    toolbox.register()
    scene = bpy.context.scene
    scene.tm_foliage_game_config = str(path)
    assert scene.tm_foliage_game_rendering is True
    assert isinstance(game.game_running(fresh=True), bool)
    assert game.game_running() is False, 'Close Trackmania to run the checkbox write regression'
    scene.tm_foliage_game_rendering = False
    assert scene.tm_foliage_game_rendering is False
    assert json.loads(path.read_bytes())['Display'][game.KEY] is False
    scene.tm_foliage_game_rendering = True
    assert scene.tm_foliage_game_rendering is True
    saved_file = Path(folder) / 'setting.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(saved_file))
    before_load = path.read_bytes()
    bpy.ops.wm.open_mainfile(filepath=str(saved_file))
    assert path.read_bytes() == before_load, 'Opening a blend file changed game settings'
    toolbox.unregister()
    assert not hasattr(bpy.types.Scene, 'tm_foliage_game_rendering')

assert game.DEFAULT_CONFIG.read_bytes() == real_before, 'Real game config changed during test'
print('FOLIAGE_GAME_RENDERING_PASS: profile isolation, literal preservation, backups, running-game block, concurrent-edit block, actual checkbox writes, blend load, user-config unchanged')
print('REAL_CONFIG_SHA256', hashlib.sha256(real_before).hexdigest())
