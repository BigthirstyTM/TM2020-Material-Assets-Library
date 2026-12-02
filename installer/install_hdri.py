"""Install TM2020 EXRs as viewport Studio Lights. Run with Blender's Python."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
import bpy


def install(root):
    root = Path(root)
    sources = sorted((root / 'Textures' / '_Native' / 'Moods').glob('*/*.exr'))
    if not sources:
        sources = sorted((root / 'HDRIs').glob('TM2020_*.exr'))
    assert len(sources) == 20, 'Expected the 20 original TM2020 mood EXRs'
    destination = Path(bpy.utils.user_resource('DATAFILES', path='studiolights/world', create=True))
    result = []
    for source in sources:
        name = source.name if source.parent.name == 'HDRIs' else 'TM2020_' + source.parent.name + '_' + source.name
        target = destination / name
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        changed = not target.exists() or hashlib.sha256(target.read_bytes()).hexdigest() != digest
        if changed:
            temporary = target.with_suffix('.tmp')
            temporary.write_bytes(source.read_bytes())
            temporary.replace(target)
            # Refresh an already loaded Studio Light when an extension update
            # replaces its EXR. This removes only the in-memory light entry.
            for light in list(bpy.context.preferences.studio_lights):
                if light.type == 'WORLD' and Path(light.path) == target:
                    bpy.context.preferences.studio_lights.remove(light)
        if not any(Path(light.path) == target for light in bpy.context.preferences.studio_lights if light.type == 'WORLD'):
            bpy.context.preferences.studio_lights.load(str(target), 'WORLD')
        result.append(dict(name=name, sha256=digest, bytes=source.stat().st_size))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--library', type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    print('TM2020_STUDIO_LIGHTS', json.dumps(install(args.library)), flush=True)
