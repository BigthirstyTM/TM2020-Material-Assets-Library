"""Real packed-image round trip, selection isolation, cache and cancellation."""
import argparse, hashlib, json, sys, threading, time
from pathlib import Path
import bpy, addon_utils
import io, urllib.request
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
p = argparse.ArgumentParser()
p.add_argument('--manifest', type=Path, required=True)
p.add_argument('--resources', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--')+1:]); a.output.mkdir(parents=True, exist_ok=True)
toolbox = addon_utils.enable('materials_toolbox', default_set=True)
assert toolbox
q = toolbox.texture_quality
q._manifest = json.loads(a.manifest.read_text())['textures']
assert q.cache_root().is_dir()
cache = a.output / 'cache'; cache.mkdir(exist_ok=True)
q.cache_root = lambda: cache
scene = bpy.context.scene
scene.tm_foliage_enabled = False
native = bpy.data.materials['TM_BlueBay_RoadVistaToDeco_asset']
assert q.native(native)
host = next(o for o in scene.objects if o.type == 'MESH' and native in [s.material for s in o.material_slots])
# Exercise the remote-library linked-material path first.
source_library = native.library
assert source_library
topology = (len(host.data.vertices), len(host.data.edges), len(host.data.polygons))
props = dict(native.items())
def hashes(material):
    return sorted(hashlib.sha256(im.packed_file.data).hexdigest() for im in q.images([material]) if im.packed_file)
def signature(material):
    return [(len(t.nodes), sorted((n.bl_idname, n.name) for n in t.nodes),
             sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in t.links)) for t in q.trees(material.node_tree)]
before = hashes(native); graph = signature(native)
packed = lambda: sum(im.packed_file.size for im in q.images([native]) if im.packed_file)
sizes = {'ORIGINAL': packed()}
def switch(materials, quality):
    global native
    mats, changes, tasks = q.make_plan(materials, quality)
    paths = q.prepare_files(cache, tasks, False, threading.Event())
    result = q.apply_files(mats, changes, paths)
    native = host.active_material
    return result
assert switch([native], '2048') > 0
assert native.library is None and source_library is not None
sizes['2048'] = packed()
assert sizes['2048'] < sizes['ORIGINAL'] / 3
assert all(max(im.size) <= 2048 for im in q.images([native]))
assert signature(native) == graph
assert dict(native.items()) == props
assert topology == (len(host.data.vertices), len(host.data.edges), len(host.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath=str(a.output / 'preview-2k.blend'), compress=True, relative_remap=False)
sizes['project_2k'] = (a.output / 'preview-2k.blend').stat().st_size
# No inactive original survives solely because of the quality system.
assert not any(im.get(q.QUALITY) == 'ORIGINAL' and im.users == 0 for im in bpy.data.images)
assert switch([native], '1024') > 0
sizes['1024'] = packed()
assert sizes['1024'] < sizes['2048'] / 3
bpy.ops.wm.save_as_mainfile(filepath=str(a.output / 'preview-1k.blend'), compress=True, relative_remap=False)
sizes['project_1k'] = (a.output / 'preview-1k.blend').stat().st_size
assert switch([native], 'ORIGINAL') > 0
assert hashes(native) == before, 'Original packed bytes did not round-trip exactly'
assert signature(native) == graph
# Other materials sharing a node group must keep their images.
other = native.copy(); other.name = 'Custom export protection'; other['MAT_PROPS_AS_JSON'] = '{"link":""}'
assert not q.native(other)
other_before = hashes(other)
assert switch([native, other], '2048') > 0
assert hashes(other) == other_before
assert hashes(native) != before
assert signature(native) == graph
# Cache-only original switch, no network needed.
assert switch([native], 'ORIGINAL') > 0
assert hashes(native) == before
# Cancellation and missing/corrupt resource failures do not mutate shader data.
mats, changes, tasks = q.make_plan([native], '1024')
cancel = threading.Event(); cancel.set()
try: q.prepare_files(cache, tasks, False, cancel); raise AssertionError('Cancellation ignored')
except RuntimeError as exc: assert str(exc) == 'Cancelled'
assert hashes(native) == before
missing = a.output / 'missing'; missing.mkdir(exist_ok=True)
try:
    q.prepare_files(missing, [dict(t, packed=None) for t in tasks], False, threading.Event())
    raise AssertionError('Offline cache miss ignored')
except RuntimeError: pass
assert hashes(native) == before
# Entire switch through the actual asynchronous queue, not only helper calls.
assert q.start([native], '1024')
deadline = time.monotonic() + 30
while q.STATE['busy'] and time.monotonic() < deadline:
    time.sleep(.02); q.tick()
assert not q.STATE['busy'] and q.STATE['message'].startswith('Updated'), q.STATE
assert all(max(im.size) <= 1024 for im in q.images([native]))
assert q.start([native], 'ORIGINAL')
q.loaded(None)
time.sleep(.1); q.tick()
assert not q.STATE['busy'], 'Stale worker survived file-load invalidation'
# All original resources remain byte-identical to their source digest.
for key in q._manifest:
    path = a.resources / (key + '.dds')
    if path.exists(): assert hashlib.sha256(path.read_bytes()).hexdigest() == key
# Exercise the actual compressed download/checksum/expansion code with a
# captured public-resource payload, without opening a local network service.
key = min(q._manifest, key=lambda k: q._manifest[k]['variants']['ORIGINAL']['download']['bytes'])
row = q.descriptor(key,'ORIGINAL')
payload = (a.resources / row['download']['file']).read_bytes()
transport = a.output / 'transport'; transport.mkdir(exist_ok=True)
build_opener = urllib.request.build_opener
class Opener:
    def open(self, request, timeout): return io.BytesIO(payload)
urllib.request.build_opener = lambda *args: Opener()
try:
    result = q.fetch_resource(transport,row,True,threading.Event())
    assert q.valid(result,row)
    result.unlink()
    payload = payload[:-1] + bytes([payload[-1] ^ 1])
    try:q.fetch_resource(transport,row,True,threading.Event());raise AssertionError('Corrupt transport accepted')
    except ValueError:pass
    assert not result.exists() and not list(transport.glob('*.part'))
finally:urllib.request.build_opener = build_opener
sentinel = cache/'important.txt'; sentinel.write_text('keep')
unknown = cache/('0'*64+'.dds'); unknown.write_bytes(b'not a managed resource')
assert bpy.ops.tm_materials_toolbox.texture_cache_clear()=={'FINISHED'}
assert sentinel.read_text()=='keep' and unknown.exists()
prefs = bpy.context.preferences.addons['materials_toolbox'].preferences
for im in q.images([native]):
    key=im.get(q.SOURCE)
    if key:
        original=q.descriptor(key,'ORIGINAL')
        target=cache/original['file']
        if not target.exists():target.write_bytes((a.resources/original['file']).read_bytes())
prefs.texture_quality_default='ORIGINAL'
added = native.copy()
q.tick()
deadline = time.monotonic()+30
while q.STATE['busy'] and time.monotonic()<deadline:
    time.sleep(.02);q.tick()
assert hashes(added)==before,('New material did not follow saved default',q.STATE)
assert all(max(im.size)<=1024 for im in q.images([native])), 'Default changed an existing material'
proof = dict(passed=True, packed_bytes=sizes, original_bytes_restored=True, topology_unchanged=True,
             export_metadata_unchanged=True, graph_links_unchanged=True, shared_custom_material_isolated=True,
             offline_cache_roundtrip=True, cancellation=True, file_load_cancels_pending=True,
             asynchronous_worker_applied=True, unavailable_texture_does_not_modify_project=True)
proof.update(compressed_download_verified=True, corrupt_download_rejected=True, cache_cleanup_preserves_unknown_files=True, default_applies_only_to_new_materials=True)
(a.output / 'verification.json').write_text(json.dumps(proof,indent=2))
toolbox.unregister()
assert not hasattr(bpy.types.Scene,'mtb_texture_quality')
print('TEXTURE_QUALITY_PASS',json.dumps(proof),flush=True)
