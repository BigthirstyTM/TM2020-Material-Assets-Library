"""Reconstruct one verified release binary from a verified baseline and VCDIFF.

This changes no Blender data: decoded and compressed SHA256 values must both
match the independently built local artifact before the release upload.
"""
import argparse, hashlib, json, os, re, shutil, subprocess, tarfile, urllib.request
from pathlib import Path
import zstandard as z

REPO = Path(__file__).resolve().parents[1]
INPUTS = REPO / 'tools/data/native-material-review-deltas'

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def download(url, destination, expected):
    request = urllib.request.Request(url, headers={'User-Agent': 'TM2020-Verified-Bundle-Reconstruction'})
    with urllib.request.urlopen(request, timeout=180) as source, destination.open('wb') as target:
        shutil.copyfileobj(source, target)
    assert sha(destination) == expected, destination.name

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--bundle', required=True)
    parser.add_argument('--upload', action='store_true')
    args = parser.parse_args()
    assert re.fullmatch(r'bundle-\d{4}', args.bundle)
    manifest = json.loads((INPUTS / 'manifest.json').read_text())
    row = next(x for x in manifest['bundles'] if x['id'] == args.bundle)
    root = Path(os.environ.get('RUNNER_TEMP', '.')) / 'verified-material-bundles' / args.bundle
    root.mkdir(parents=True, exist_ok=True)
    patch = INPUTS / (args.bundle + '.vcdiff')
    assert sha(patch) == row['patch_sha256']
    decoder = manifest['decoder']; archive = root / 'decoder.tar.gz'
    download(decoder['url'], archive, decoder['sha256'])
    with tarfile.open(archive) as package:
        members = [m for m in package.getmembers() if Path(m.name).name == 'xdelta3' and m.isfile()]
        assert len(members) == 1
        with package.extractfile(members[0]) as source, (root / 'xdelta3').open('wb') as target:
            shutil.copyfileobj(source, target)
    (root / 'xdelta3').chmod(0o755)
    baseline = root / 'baseline.blend'
    download(row['baseline_url'], baseline, row['baseline_sha256'])
    with baseline.open('rb') as source, (root / 'baseline.raw').open('wb') as target:
        z.ZstdDecompressor(max_window_size=512*1024*1024).copy_stream(source, target)
    subprocess.run([str((root / 'xdelta3').resolve()), '-d', '-f', '-s', 'baseline.raw', str(patch), 'updated.raw'], cwd=root, check=True)
    raw = root / 'updated.raw'
    assert raw.stat().st_size == row['raw_size'] and sha(raw) == row['decoded_sha256']
    output = root / row['name']
    parameters = z.ZstdCompressionParameters.from_level(9, window_log=27, enable_ldm=True, threads=2)
    with raw.open('rb') as source, output.open('wb') as target:
        z.ZstdCompressor(compression_params=parameters).copy_stream(source, target, size=raw.stat().st_size)
    assert sha(output) == row['sha256'] and output.stat().st_size == row['bytes'], 'Reconstructed binary differs from verified local build'
    print('EXACT_RELEASE_BINARY_RECONSTRUCTED', row['name'], row['sha256'], flush=True)
    if args.upload:
        subprocess.run(['gh', 'release', 'upload', manifest['tag'], str(output), '--repo', manifest['repo'], '--clobber'], check=True)

if __name__ == '__main__':
    main()
