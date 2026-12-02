"""Scan public file bytes, including decompressed Blender and ZIP payloads."""
import argparse, io, json, re, zipfile
from pathlib import Path
import zstandard
from library_hygiene import PRIVATE as PRIVATE_TEXT, PRIVATE_TOKENS

PRIVATE = re.compile(PRIVATE_TEXT.pattern.encode())

def private_hit(data):
    lower=data.lower()
    for token in (x.lower().encode() for x in PRIVATE_TOKENS):
        if token in lower:return token
    for match in re.finditer(b'users|scratch',lower):
        hit=PRIVATE.search(data[max(0,match.start()-32):match.end()+32])
        if hit:return hit.group()
    return None


def check(path, data=None):
    data = Path(path).read_bytes() if data is None else data
    if data.startswith(b'\x28\xb5\x2f\xfd'):
        with zstandard.ZstdDecompressor().stream_reader(io.BytesIO(data)) as reader:
            data = reader.read()
    if str(path).lower().endswith('.zip'):
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for name in archive.namelist():
                assert not PRIVATE.search(name.encode()), (path, name)
                if not name.endswith('/'): check(str(path) + '/' + name, archive.read(name))
    else:
        for start in range(0,len(data),16*1024*1024):
            hit=private_hit(data[max(0,start-256):start+16*1024*1024])
            assert hit is None, ('Personal data in payload', str(path), hit)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('paths', nargs='+', type=Path)
    args = parser.parse_args()
    count = 0
    for root in args.paths:
        for path in ([root] if root.is_file() else root.rglob('*')):
            if path.is_file(): check(path); count += 1
    print('PRIVATE_BYTE_SCAN_PASSED', count)
