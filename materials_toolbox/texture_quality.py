"""Native preview texture tiers; file workers never access Blender data."""
import hashlib
import json
from pathlib import Path
import queue
import re
import threading
import urllib.request

import bpy
from bpy.app.handlers import persistent
from . import material_registry, ui

QUALITIES = [('1024', 'Low - 1K', 'Maximum 1024 pixels; keep smaller textures unchanged', 0),
             ('2048', 'Medium - 2K', 'Maximum 2048 pixels; recommended', 1),
             ('ORIGINAL', 'Original', 'Original texture resolution; never upscale', 2)]
QUALITIES[0:0] = [(str(n), '512 px' if n == 512 else str(n) + ' px',
                   'Native mip level; longest side capped at ' + str(n) + ' pixels, preserving aspect ratio', n + 100)
                  for n in (512,)]
BASE_URL = 'https://github.com/BigthirstyTM/TM2020-Material-Assets-Library/releases/download/texture-quality-v1-{shard}/'
SOURCE = 'tm_texture_source'
QUALITY = 'tm_texture_quality'
STATE = dict(busy=False, message='', done=0, total=0)
_manifest = None
_events = queue.Queue()
_cancel = threading.Event()
_alive = False
_generation = 0
_known = set()
_pending = None
_initialized = False


def manifest():
    global _manifest
    if _manifest is None:
        path = Path(__file__).parent / 'data/texture-quality.json'
        _manifest = json.loads(path.read_text(encoding='utf8'))['textures'] if path.exists() else {}
    return _manifest


def cache_root():
    return Path(bpy.utils.user_resource('DATAFILES', path='tm-materials-textures-v1', create=True))


def native(material):
    if material is None: return False
    props_group = getattr(material, 'tm_asset_properties', None)
    if props_group and getattr(props_group, 'asset_type', '') == 'CUSTOMMATERIAL': return False
    row = material_registry.record(material)
    if not row or not row['binding'].get('link'): return False
    try: props = json.loads(material.get('MAT_PROPS_AS_JSON', '{}'))
    except (ValueError, TypeError): return False
    link = getattr(material, 'link', props.get('link', row['binding']['link']))
    return bool(link and link == row['binding']['link'])


def trees(tree, seen=None):
    seen = set() if seen is None else seen
    if tree is None or tree in seen: return
    seen.add(tree)
    yield tree
    for node in tree.nodes:
        yield from trees(getattr(node, 'node_tree', None), seen)


def images(materials):
    return {n.image for m in materials for t in trees(m.node_tree) for n in t.nodes
            if n.type == 'TEX_IMAGE' and n.image and n.image.source == 'FILE'}


def source_key(image):
    key = image.get(SOURCE)
    if key in manifest(): return key
    if image.packed_file:
        key = hashlib.sha256(image.packed_file.data).hexdigest()
        if key in manifest(): return key
    elif image.filepath:
        path = Path(bpy.path.abspath(image.filepath, library=image.library))
        if path.is_file():
            with path.open('rb') as handle: key = hashlib.file_digest(handle, 'sha256').hexdigest()
            if key in manifest(): return key
    return None


def image_quality(image, key):
    return image.get(QUALITY, 'ORIGINAL')


def descriptor(key, quality):
    row = manifest()[key]['variants'][quality]
    if (not re.fullmatch(r'[0-9a-f]{64}', row['sha256'])
            or row['file'] != row['sha256'] + '.dds'
            or not 0 < row['bytes'] <= 256 * 1024 * 1024):
        raise ValueError('Invalid texture resource descriptor')
    transport = row.get('download')
    if transport and (transport['file'] != row['file'] + '.gz'
            or not re.fullmatch(r'[0-9a-f]{64}', transport['sha256'])
            or not 0 < transport['bytes'] <= row['bytes'] + 1048576):
        raise ValueError('Invalid compressed texture descriptor')
    return dict(row)


def valid(path, row):
    if not path.is_file() or path.stat().st_size != row['bytes']: return False
    with path.open('rb') as handle: return hashlib.file_digest(handle, 'sha256').hexdigest() == row['sha256']


def fetch_resource(root, row, online, cancel):
    path = root / row['file']
    if valid(path, row): return path
    if not online: raise RuntimeError('Texture is not cached. Enable Blender Online Access to download it')
    if cancel.is_set(): raise RuntimeError('Cancelled')
    # Redirect hosts are fixed to GitHub's release infrastructure.
    class Redirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, url):
            from urllib.parse import urlsplit
            parsed = urlsplit(url)
            if parsed.scheme != 'https' or parsed.hostname not in {'github.com', 'release-assets.githubusercontent.com', 'objects.githubusercontent.com'}:
                raise ValueError('Unexpected texture download redirect')
            return super().redirect_request(req, fp, code, msg, headers, url)
    transfer = row.get('download', row)
    request = urllib.request.Request(BASE_URL.format(shard=row['sha256'][0]) + transfer['file'], headers={'User-Agent': 'TM-Materials-Texture-Quality'})
    import uuid
    temporary = path.with_suffix('.' + uuid.uuid4().hex + '.part')
    expanded = temporary.with_suffix('.expanded')
    try:
        with urllib.request.build_opener(Redirect()).open(request, timeout=30) as response, temporary.open('wb') as out:
            total = 0
            while True:
                if cancel.is_set(): raise RuntimeError('Cancelled')
                chunk = response.read(1024 * 1024)
                if not chunk: break
                total += len(chunk)
                if total > transfer['bytes']: raise ValueError('Texture download exceeded its expected size')
                out.write(chunk)
        if not valid(temporary, transfer): raise ValueError('Texture download checksum or size does not match')
        if 'download' in row:
            import gzip
            with gzip.open(temporary, 'rb') as compressed, expanded.open('wb') as out:
                total = 0
                while True:
                    if cancel.is_set(): raise RuntimeError('Cancelled')
                    chunk = compressed.read(1024 * 1024)
                    if not chunk: break
                    total += len(chunk)
                    if total > row['bytes']: raise ValueError('Expanded texture exceeded its expected size')
                    out.write(chunk)
            if not valid(expanded, row): raise ValueError('Expanded texture checksum does not match')
            expanded.replace(path)
        else: temporary.replace(path)
        return path
    finally:
        if temporary.exists(): temporary.unlink()
        if expanded.exists(): expanded.unlink()


def prepare_files(root, tasks, online, cancel, progress=lambda n: None):
    """Pure file operation: usable in a worker and in offline regression tests."""
    from .texture_quality_dds import mip_variant
    result = {}
    for index, task in enumerate(tasks):
        if cancel.is_set(): raise RuntimeError('Cancelled')
        key, quality, row = task['key'], task['quality'], task['row']
        path = root / row['file']
        raw = task.get('packed')
        current = task.get('current', task['original'])
        if raw and hashlib.sha256(raw).hexdigest() == current['sha256']:
            cached = root / current['file']
            if not valid(cached, current):
                cached.write_bytes(raw)

        if not valid(path, row):
            if quality != 'ORIGINAL':
                # A previously used larger tier can supply the requested mip
                # without downloading the original or accessing Blender data.
                for source in task.get('larger_tiers', (current,)):
                    cached = root / source['file']
                    if max(source['size']) < max(row['size']) or not valid(cached, source):
                        continue
                    data, _ = mip_variant(cached.read_bytes(), int(quality))
                    if hashlib.sha256(data).hexdigest() == row['sha256']:
                        path.write_bytes(data)
                        break
                else:
                    original = fetch_resource(root, task['original'], online, cancel)
                    data, _ = mip_variant(original.read_bytes(), int(quality))
                    if hashlib.sha256(data).hexdigest() != row['sha256']:
                        raise ValueError('Mip resource does not match the audited original')
                    path.write_bytes(data)
            else:
                fetch_resource(root, row, online, cancel)
        result[(key, quality)] = path
        progress(index + 1)
    return result


def make_plan(materials, quality):
    materials = [m for m in set(materials) if native(m)]
    changes, tasks = {}, {}
    for image in images(materials):
        if image.is_dirty or getattr(image, 'animation_data', None) or image.use_multiview: continue
        key = source_key(image)
        if not key: continue
        row = descriptor(key, quality)
        current = descriptor(key, image_quality(image, key))
        if row['sha256'] == current['sha256']: continue
        changes[image] = (key, quality)
        task = dict(key=key, quality=quality, row=row, current=current, original=descriptor(key,'ORIGINAL'))
        if quality != 'ORIGINAL':
            candidates = (descriptor(key, tier) for tier, *_ in QUALITIES if tier in manifest()[key]['variants'])
            task['larger_tiers'] = sorted(
                (source for source in candidates if max(source['size']) > max(row['size'])),
                key=lambda source: max(source['size']),
            )
        # Preserve an existing full image before removing it from the project.
        if image.packed_file:
            task['packed'] = image.packed_file.data
        elif image.filepath:
            path = Path(bpy.path.abspath(image.filepath, library=image.library))
            if path.is_file(): task['packed'] = path.read_bytes()
        tasks.setdefault((key, quality), task)
    return materials, changes, list(tasks.values())


def apply_files(materials, changes, files):
    """Change image references only, isolating groups used by other materials."""
    materials = [m for m in materials if m.name in bpy.data.materials and native(m)]
    used = images(materials)
    changes = {im: value for im, value in changes.items() if im in used and not im.is_dirty}
    replacements = {}
    made = []
    try:
        for old, (key, quality) in changes.items():
            # Share only resources with matching interpretation/settings.
            config = (key, quality, old.colorspace_settings.name, old.alpha_mode, old.use_view_as_render,
                      getattr(old, 'use_half_precision', False))
            target = replacements.get(config)
            if target is None:
                target = next((im for im in bpy.data.images if im.get(SOURCE) == key and im.get(QUALITY) == quality
                               and not im.library and not im.is_dirty and im.colorspace_settings.name == config[2]
                               and im.alpha_mode == config[3] and im.use_view_as_render == config[4]
                               and getattr(im, 'use_half_precision', False) == config[5]), None)
            if target is None:
                target = bpy.data.images.load(str(files[(key, quality)]), check_existing=False)
                made.append(target)
                target.name = old.name + ' [' + quality + ']'
                target.colorspace_settings.name = old.colorspace_settings.name
                target.alpha_mode = old.alpha_mode
                target.use_view_as_render = old.use_view_as_render
                if hasattr(target, 'use_half_precision'): target.use_half_precision = config[5]
                for k, v in old.items(): target[k] = v
                target[SOURCE], target[QUALITY] = key, quality
                target.filepath = str(files[(key, quality)])
                target.pack()
                for pack in target.packed_files: pack.filepath = target.filepath
            replacements[config] = target
        mapping = {old: replacements[(key, quality, old.colorspace_settings.name, old.alpha_mode, old.use_view_as_render,
                                     getattr(old, 'use_half_precision', False))]
                   for old, (key, quality) in changes.items()}
    except Exception:
        for im in made:
            if im.users == 0: bpy.data.images.remove(im)
        raise
    editable = []
    for material in materials:
        if material.library:
            slots = [slot for obj in bpy.data.objects if obj.type == 'MESH' and not obj.library and obj.is_editable
                     for slot in obj.material_slots if slot.material == material]
            if not slots: continue
            local = material.copy()
            for slot in slots:
                slot.link = 'OBJECT'
                slot.material = local
            _known.add(local.as_pointer())
            editable.append(local)
        else: editable.append(material)
    materials = editable
    external = set()
    for block in list(bpy.data.materials) + list(bpy.data.worlds):
        if block not in materials: external.update(trees(block.node_tree))
    for group in bpy.data.node_groups:
        if group.use_fake_user or group.asset_data or group.bl_idname != 'ShaderNodeTree': external.update(trees(group))
    clones, visited = {}, set()
    def update(tree):
        if not tree or tree in visited: return
        visited.add(tree)
        for node in tree.nodes:
            if node.type == 'TEX_IMAGE' and node.image in mapping:
                node.image = mapping[node.image]
            group = getattr(node, 'node_tree', None)
            if group and any(n.type == 'TEX_IMAGE' and n.image in mapping for t in trees(group) for n in t.nodes):
                if group in external:
                    if group not in clones: clones[group] = group.copy()
                    node.node_tree = clones[group]
                update(node.node_tree)
    for material in materials: update(material.node_tree)
    for old in changes:
        if not old.library and old.users == 0 and not _image_still_referenced(old):
            bpy.data.images.remove(old)
    # Geometry and material bindings remain intact; foliage will resample masks.
    from . import foliage
    foliage._dirty.update(o.name for s in bpy.data.scenes for o in s.objects if o.type == 'MESH')
    return len(changes)


def _migrate_legacy_tm_images():
    """Tag pre-manifest addon images by content hash so the purge can manage them.
    User textures never match a library content hash and are never touched."""
    tagged = 0
    for im in bpy.data.images:
        if im.get(SOURCE) is not None or im.library or im.is_dirty:
            continue
        if '.dds' not in im.name.lower() or not re.search(r'( \[(ORIGINAL|512|1024|2048)\]){1,2}$', im.name) or not im.packed_file:
            continue
        digest = hashlib.sha256(bytes(im.packed_file.data)).hexdigest()
        if digest in manifest():
            im[SOURCE] = digest
            variant = manifest()[digest]['variants'].get('ORIGINAL')
            im[QUALITY] = 'ORIGINAL' if variant and variant['sha256'] == digest else digest
            tagged += 1
            continue
        # Quality tags were generated only by this addon's older tiers; user textures do not carry them.
        if re.search(r'\[(ORIGINAL|512|1024|2048)\]( \[(ORIGINAL|512|1024|2048)\])?$', im.name[:-4]):
            im[SOURCE] = 'legacy-addon'
            im[QUALITY] = 'ORIGINAL'
            tagged += 1
    return tagged


def _image_still_referenced(im):
    """True when any material, world or node group node points at this image.
    Removing a referenced datablock leaves nodes with a null image, which shows
    up as white/untextured materials, so the purge must skip these."""
    for block in list(bpy.data.materials) + list(bpy.data.worlds):
        if any(n.image == im for t in trees(block.node_tree) for n in t.nodes if n.type == 'TEX_IMAGE'):
            return True
    for group in bpy.data.node_groups:
        if group.bl_idname != 'ShaderNodeTree': continue
        if any(n.image == im for t in trees(group) for n in t.nodes if n.type == 'TEX_IMAGE'):
            return True
    return False


def purge_unused_tm_images(active_materials):
    """Remove TM quality images from the swapped set that no material uses anymore.
    Legacy addon images are recognized by content hash; user textures never match.
    Images still referenced by any node are never removed, even when the reference
    arrived outside the swapped material list."""
    _migrate_legacy_tm_images()
    used = images(active_materials)
    removed = 0
    for im in list(bpy.data.images):
        if im in used or im.library or im.is_dirty:
            continue
        if im.users != 0:
            continue
        key = im.get(SOURCE)
        if key not in manifest() or im.get(QUALITY) is None:
            continue
        if _image_still_referenced(im):
            continue
        bpy.data.images.remove(im)
        removed += 1
    return removed


def start(materials, quality):
    global _pending, _cancel
    if STATE['busy']: return False
    materials, changes, tasks = make_plan(materials, quality)
    if not changes:
        STATE['message'] = 'Already at this quality, or no supported native textures to change'
        return False
    root = cache_root()
    _cancel = threading.Event()
    cancel = _cancel
    _pending = (materials, changes)
    generation = _generation
    online = bool(bpy.app.online_access)
    STATE.update(busy=True, message='Preparing textures...', done=0, total=len(tasks))
    def worker():
        try:
            result = prepare_files(root, tasks, online, cancel, lambda n: _events.put((generation, 'progress', n)))
            _events.put((generation, 'ready', result))
        except Exception as exc: _events.put((generation, 'error', str(exc)))
    threading.Thread(target=worker, daemon=True, name='TM texture quality').start()
    return True


def preferences():
    addon = bpy.context.preferences.addons.get(__package__)
    return addon.preferences if addon else None


@persistent
def loaded(_):
    global _generation, _pending, _initialized
    _cancel.set(); _generation += 1; _pending = None
    STATE.update(busy=False, message='')
    _known.clear(); _known.update(m.as_pointer() for m in getattr(bpy.data, 'materials', ()))
    _initialized = hasattr(bpy.data, 'materials')


def tick():
    global _pending, _initialized
    if not _alive: return None
    if bpy.app.is_job_running('RENDER'): return 0.5
    if not _initialized:
        _known.update(m.as_pointer() for m in bpy.data.materials)
        _initialized = True
    redraw = STATE['busy'] or not _events.empty()
    while not _events.empty():
        generation, kind, value = _events.get_nowait()
        if generation != _generation: continue
        if kind == 'progress': STATE['done'] = value
        else:
            try:
                if kind == 'error': STATE['message'] = value
                elif _cancel.is_set(): STATE['message'] = 'Cancelled; project textures unchanged'
                elif _pending:
                    count = apply_files(*_pending, value)
                    purge_unused_tm_images(_pending[0])
                    cleared = clear_unused_texture_cache()
                    note = f', {cleared / 1048576:.1f} MiB cache cleared' if cleared else ''
                    STATE['message'] = f'Updated {count} textures{note}'
            except Exception as exc: STATE['message'] = str(exc)
            STATE['busy'] = False; _pending = None
    if not STATE['busy'] and not bpy.app.is_job_running('RENDER'):
        current = {m.as_pointer() for m in bpy.data.materials}
        added = [m for m in bpy.data.materials if m.as_pointer() not in _known and native(m)]
        _known.intersection_update(current); _known.update(current)
        if added:
            from . import settings
            for material in added:
                node = material.node_tree.nodes.get('cus_color') if material.node_tree else None
                if not material.library and node is not None and settings.supports_target_color(material):
                    try: settings.connect_target_preview(material, node)
                    except Exception: pass
        prefs = preferences()
        if added and prefs: start(added, prefs.texture_quality_default)
    if STATE['busy'] or redraw:
        for window in bpy.context.window_manager.windows:
            for area in window.screen.areas:
                if area.type == 'VIEW_3D': area.tag_redraw()
    return 0.5


class MTB_OT_texture_quality(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.texture_quality'
    bl_label = 'Apply Texture Quality'
    bl_description = 'Replace packed Blender preview textures for native materials only. Shared materials affect every object using that material. Custom export textures and edited images are skipped'
    scope: bpy.props.EnumProperty(items=[('SELECTED','Selected',''),('PROJECT','Project','')])
    def execute(self, context):
        if STATE['busy']: return {'CANCELLED'}
        materials = (list(bpy.data.materials) if self.scope == 'PROJECT' else
                     [s.material for obj in context.selected_objects if obj.type == 'MESH' for s in obj.material_slots if s.material])
        try: start(materials, context.scene.mtb_texture_quality)
        except Exception as exc: self.report({'ERROR'}, str(exc)); return {'CANCELLED'}
        return {'FINISHED'}


class MTB_OT_texture_default(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.texture_quality_default'
    bl_label = 'Set as Default'
    bl_description = 'Save this quality for newly added native materials; existing project materials stay unchanged'
    def execute(self, context):
        prefs = preferences()
        if prefs is None: return {'CANCELLED'}
        prefs.texture_quality_default = context.scene.mtb_texture_quality
        bpy.ops.wm.save_userpref()
        return {'FINISHED'}


class MTB_OT_texture_cancel(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.texture_quality_cancel'
    bl_label = 'Cancel'
    bl_description = 'Cancel pending texture changes; already verified downloads remain cached'
    def execute(self, context): _cancel.set(); return {'FINISHED'}


def clear_unused_texture_cache():
    """Delete cached variants of textures the project no longer uses at all.
    Other quality tiers of in-use textures stay cached, so switching tiers never re-downloads."""
    root = cache_root().resolve()
    keys = set()
    referenced = set()
    for im in bpy.data.images:
        try:
            if im.filepath: referenced.add(Path(bpy.path.abspath(im.filepath)).resolve())
            key = im.get(SOURCE)
            if key in manifest(): keys.add(key)
        except (ReferenceError, RuntimeError):
            continue
    keep = set(referenced)
    for key in keys:
        for variant in manifest()[key]['variants'].values():
            keep.add(root / variant['file'])
    known = {v['file'] for t in manifest().values() for v in t['variants'].values()}
    removed = 0
    for path in root.iterdir():
        if (path.name in known and re.fullmatch(r'[0-9a-f]{64}\.dds', path.name) and path.is_file() and not path.is_symlink()
                and path.resolve().parent == root and path.resolve() not in keep):
            removed += path.stat().st_size; path.unlink()
    return removed


class MTB_OT_texture_cache_clear(bpy.types.Operator):
    bl_idname = 'tm_materials_toolbox.texture_cache_clear'
    bl_label = 'Clear Unused Texture Cache'
    bl_description = 'Delete only known cached texture variants not currently used by any loaded image. Originals can be downloaded again; project data is not removed'
    def execute(self, context):
        if STATE['busy']: return {'CANCELLED'}
        removed = clear_unused_texture_cache()
        STATE['message'] = f'Cleared {removed / 1048576:.1f} MiB of unused cache'
        return {'FINISHED'}


class MTB_PT_texture_quality(bpy.types.Panel):
    bl_idname = 'MTB_PT_texture_quality'
    bl_label = ''
    bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = 'TM Materials Toolbox'
    bl_order = 15
    bl_options = {'DEFAULT_CLOSED'}
    def draw_header(self, context): ui.panel_header(self.layout, 'Texture Quality', 'texture')
    def draw(self, context):
        layout = self.layout
        controls = layout.column(); controls.enabled = not STATE['busy']
        controls.prop(context.scene, 'mtb_texture_quality', text='Quality')
        controls.operator(MTB_OT_texture_default.bl_idname, icon='FILE_TICK')
        prefs = preferences()
        if prefs: controls.label(text='Default: ' + dict((q[0], q[1]) for q in QUALITIES)[prefs.texture_quality_default])
        material = context.object.active_material if context.object and context.object.type == 'MESH' else None
        if native(material):
            tiers = {im.get(QUALITY, 'ORIGINAL') for im in images([material]) if im.get(SOURCE) in manifest()}
            current = next(iter(tiers)) if len(tiers) == 1 else None
            label = dict((q[0], q[1]) for q in QUALITIES).get(current, 'Mixed' if tiers else 'Original / unchanged')
            controls.label(text='Active material: ' + label)
        controls.operator(MTB_OT_texture_quality.bl_idname, text='Apply to Selected Objects', icon='RESTRICT_SELECT_OFF').scope = 'SELECTED'
        controls.operator(MTB_OT_texture_quality.bl_idname, text='Apply to Entire Project', icon='SCENE_DATA').scope = 'PROJECT'
        controls.operator(MTB_OT_texture_cache_clear.bl_idname, icon='TRASH')
        if STATE['busy']:
            layout.label(text=f"Textures: {STATE['done']} / {STATE['total']}")
            layout.operator(MTB_OT_texture_cancel.bl_idname)
        if STATE['message']: ui.note(layout, STATE['message'], context)


CLASSES = (MTB_OT_texture_quality, MTB_OT_texture_default, MTB_OT_texture_cancel, MTB_OT_texture_cache_clear, MTB_PT_texture_quality)
def register():
    global _alive, _initialized
    _alive = True
    for cls in CLASSES: bpy.utils.register_class(cls)
    bpy.types.Scene.mtb_texture_quality = bpy.props.EnumProperty(name='Texture Quality', items=QUALITIES, default='2048')
    _known.clear()
    _initialized = False
    bpy.app.handlers.load_post.append(loaded)
    if not bpy.app.background: bpy.app.timers.register(tick, first_interval=2, persistent=True)


def unregister():
    global _alive
    _alive = False
    loaded(None)
    if bpy.app.timers.is_registered(tick): bpy.app.timers.unregister(tick)
    if loaded in bpy.app.handlers.load_post: bpy.app.handlers.load_post.remove(loaded)
    del bpy.types.Scene.mtb_texture_quality
    for cls in reversed(CLASSES): bpy.utils.unregister_class(cls)
