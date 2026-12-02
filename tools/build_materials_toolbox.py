"""Build the standalone Materials Toolbox extension from portable source."""
import argparse
import hashlib
import json
from pathlib import Path
import tomllib
import zipfile

parser = argparse.ArgumentParser()
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
source = Path(__file__).resolve().parents[1] / 'materials_toolbox'
manifest = tomllib.loads((source / 'blender_manifest.toml').read_text(encoding='utf-8'))
args.output.mkdir(parents=True, exist_ok=True)
archive = args.output / (manifest['id'] + '-' + manifest['version'] + '.zip')
with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as zipped:
    for path in sorted(source.rglob('*')):
        if path.is_file() and '__pycache__' not in path.parts:
            zipped.write(path, path.relative_to(source).as_posix())
receipt = dict(name=archive.name, bytes=archive.stat().st_size,
               sha256=hashlib.sha256(archive.read_bytes()).hexdigest())
(args.output / 'build.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
print(json.dumps(receipt))
