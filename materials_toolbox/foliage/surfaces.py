"""Project native placement records onto matching mesh materials and UV layers."""
import math
import struct
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

_prepared = {}
_atlas_span = {}
ATLASES = {}


def atlas_span(data_dir, model):
    key = (model['atlas'], model['TexelByMeter'])
    if key not in _atlas_span:
        path = data_dir / ATLASES[model['atlas']]['file']
        with open(path, 'rb') as handle:
            header = handle.read(24)
        assert header[:4] == b'DDS ', (model['atlas'], header[:4])
        height, width = struct.unpack('<II', header[12:20])
        texel = model['TexelByMeter']
        _atlas_span[key] = (width / texel, height / texel)
    return _atlas_span[key]


def mask_for_material(material, projection, cutoff=0.5):
    """Use the authored T-layer opacity, never an arbitrary *_M source image.

    WORLD routes describe the projected terrain under the UV overlay; UV routes
    describe the overlay itself. The visibility cutoff is a preview convention,
    not a recovered engine vegetation test.
    """
    if material is None or not material.use_nodes:
        return None
    group = material.node_tree.nodes.get('Deco native layer controls')
    tree = group.node_tree if group and group.node_tree else material.node_tree
    overlay = next((n for n in tree.nodes if n.type == 'TEX_IMAGE' and n.image
                    and ('TBaseColor' in n.name or 'TBaseColor' in n.label)
                    and n.outputs['Alpha'].is_linked), None)
    if overlay is None:
        return None
    image = overlay.image
    width, height = image.size
    if not width or not height:
        return None
    import numpy
    pixels = numpy.empty(width * height * 4, dtype=numpy.float32)
    image.pixels.foreach_get(pixels)
    alpha = pixels.reshape(height, width, 4)[:, :, 3].copy()
    # Blender's image buffer and UVs both start at the bottom left.
    def sampler(u, v, vertex_alpha):
        if not math.isfinite(u) or not math.isfinite(v):
            return True
        if overlay.extension == 'CLIP' and not (0 <= u <= 1 and 0 <= v <= 1):
            opacity = 0.0
        else:
            if overlay.extension == 'REPEAT':
                u, v = u % 1.0, v % 1.0
            x = min(width - 1, max(0, int(u * width)))
            y = min(height - 1, max(0, int(v * height)))
            opacity = float(alpha[y, x])
        if group and 'Use painted vertex alpha' in group.inputs:
            painted = group.inputs['Use painted vertex alpha'].default_value
            fallback = group.inputs['Fallback alpha'].default_value
            # surface() supplies native default alpha 1 when Color is absent.
            automatic = group.inputs.get('Automatic vertex alpha')
            if automatic:
                painted = painted * (1 - automatic.default_value) + automatic.default_value
            vertex_alpha = fallback * (1 - painted) + vertex_alpha * painted
        opacity *= vertex_alpha
        visibility = opacity if projection == 'UV' else 1.0 - opacity
        return visibility >= cutoff
    return sampler


def placements(data, key, species='ALL'):
    cache_key = (key, species)
    if cache_key not in _prepared:
        s = data['datasets'][key]
        rows = []
        for group in s['sets']:
            for batch in group:
                for r in batch:
                    model = data['models'][s['models'][int(r['U01'])]]
                    atlas = data['atlases'].get(model['atlas'])
                    if model['mode'] != 'sprite' or not atlas:
                        continue
                    if species != 'ALL' and model.get('group') != species:
                        continue
                    entry = next((a for a in atlas['entries'] if a['U01'] == r['U02']), None)
                    if entry is None:
                        raise ValueError('Missing native atlas entry: ' + r['U02'])
                    rows.append((r, model, entry))
        _prepared[cache_key] = rows
    return _prepared[cache_key]


def surface(obj, depsgraph, indices, projection, mapping=None):
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        mesh.calc_loop_triangles()
        vertices = [evaluated.matrix_world @ v.co for v in mesh.vertices]
        uv = mesh.uv_layers.get('BaseMaterial') or mesh.uv_layers.active
        # Preserve per-corner alpha for interpolation at each candidate hit.
        alpha = mesh.color_attributes.get('Color')
        exact_color = any(obj.material_slots[i].material and
                          obj.material_slots[i].material.get('tm_deco_alpha_revision')
                          for i in indices if 0 <= i < len(obj.material_slots))
        if alpha is None and not exact_color:
            alpha = mesh.color_attributes.active_color
        triangles, positions, world_triangles, normals, alphas, uv_triangles = [], [], [], [], [], []
        for triangle in mesh.loop_triangles:
            if triangle.material_index not in indices:
                continue
            if alpha is not None and alpha.domain == 'POINT':
                corner_alpha = tuple(alpha.data[i].color[3] for i in triangle.vertices)
            elif alpha is not None and alpha.domain == 'CORNER':
                corner_alpha = tuple(alpha.data[i].color[3] for i in triangle.loops)
            else:
                corner_alpha = None
            if uv is not None:
                corner_uv = tuple(Vector((*uv.data[i].uv, 0)) for i in triangle.loops)
            else:
                corner_uv = None
            world = tuple(vertices[i] for i in triangle.vertices)
            normal = (world[1] - world[0]).cross(world[2] - world[0])
            if normal.length < 1e-10:
                continue
            normal.normalize()
            if projection == 'UV':
                if uv is None:
                    continue
                points = tuple(Vector((*uv.data[i].uv, 0)) for i in triangle.loops)
                if (points[1] - points[0]).cross(points[2] - points[0]).length < 1e-10:
                    continue
            else:
                if mapping:
                    angle = math.radians(mapping.get('rotation', 0))
                    c, s = math.cos(angle), math.sin(angle)
                    sx, sy = mapping['scale']
                    points = tuple(Vector(((p.x*c-p.y*s)*sx, (p.x*s+p.y*c)*sy, p.z)) for p in world)
                else:
                    points = world
            offset = len(positions)
            positions.extend(points)
            triangles.append((offset, offset + 1, offset + 2))
            world_triangles.append(world)
            normals.append(normal)
            alphas.append(corner_alpha)
            uv_triangles.append(corner_uv)
        if not triangles:
            return None
        lo = Vector(tuple(min(p[a] for p in positions) for a in range(3)))
        hi = Vector(tuple(max(p[a] for p in positions) for a in range(3)))
        tree = BVHTree.FromPolygons(positions, triangles, all_triangles=True)
        return tree, lo, hi, positions, triangles, world_triangles, normals, alphas, uv_triangles
    finally:
        evaluated.to_mesh_clear()


def hits(surface_data, x, y, projection, alpha_threshold, mask_sampler=None):
    tree, lo, hi, positions, triangles, world_triangles, normals, alphas, uv_triangles = surface_data

    def allowed(point, index):
        tri = triangles[index]
        source = tuple(positions[i] for i in tri)
        corners = alphas[index]
        vertex_alpha = (barycentric_transform(point, *source,
                        *(Vector((a, 0, 0)) for a in corners)).x
                        if corners is not None else 1.0)
        if mask_sampler is not None and uv_triangles[index] is not None:
            uv = barycentric_transform(point, *source, *uv_triangles[index])
            return mask_sampler(uv.x, uv.y, vertex_alpha)
        return vertex_alpha >= alpha_threshold

    if projection == 'UV':
        seen = set()
        for point, _, index, _ in tree.find_nearest_range(Vector((x, y, 0)), 1e-4):
            tri = triangles[index]
            target = barycentric_transform(point, *(positions[i] for i in tri), *world_triangles[index])
            identity = tuple(round(v, 5) for v in (*target, *normals[index]))
            if identity not in seen and allowed(point, index):
                seen.add(identity)
                yield target, normals[index]
    else:
        origin = Vector((x, y, hi.z + 1))
        for _ in range(32):
            point, normal, index, _ = tree.ray_cast(origin, Vector((0, 0, -1)), hi.z - lo.z + 2)
            if point is None:
                break
            # Advance even when the upper face is masked out.
            origin = point - Vector((0, 0, 0.0005))
            if allowed(point, index):
                tri = triangles[index]
                target = barycentric_transform(point, *(positions[i] for i in tri), *world_triangles[index])
                yield target, normals[index]


def build(obj, scene, depsgraph, data, routes_for, material_for, max_sprites, max_candidates, data_dir=None, point_sink=None, build_sprites=True):
    ATLASES.update(data['atlases'])
    routes = {}
    for index, slot in enumerate(obj.material_slots):
        for route in routes_for(slot.material):
            routes.setdefault((route['dataset'], route['projection'], index,
                               route.get('mask', 'overlay')), set()).add(index)
    verts, faces, uv_faces, face_materials = [], [], [], []
    materials = []
    count = candidates = 0
    capped = False
    route_counts = {}
    for (key, projection, slot_index, mask_mode), indices in routes.items():
        s = data['datasets'][key]
        transform = bool(getattr(scene, 'tm_foliage_source_transform', False)) and projection == 'WORLD' and mask_mode != 'authored_placements'
        geo = surface(obj, depsgraph, indices, projection, s if transform else None)
        if geo is None:
            continue
        _, lo, hi, *_ = geo  # alphas ride along inside geo
        physical_tile = 1.0 / abs(s['scale'][0])
        tiles = ((1.0, 1.0) if mask_mode == 'authored_placements' or transform else
                 (physical_tile, 1.0 / abs(s['scale'][1])))
        route_count = 0
        mask_sampler = (lambda u, v, a: True) if mask_mode == 'authored_placements' or not getattr(scene, 'tm_foliage_follow_mask', True) else mask_for_material(obj.material_slots[slot_index].material, projection, getattr(scene, 'tm_foliage_mask_cutoff', 0.5))
        for tx in range(math.floor(lo.x / tiles[0]), math.ceil(hi.x / tiles[0])):
            if capped:
                break
            for ty in range(math.floor(lo.y / tiles[1]), math.ceil(hi.y / tiles[1])):
                if capped:
                    break
                for r, model, a in placements(data, key, getattr(scene, 'tm_foliage_species', 'ALL')):
                    candidates += 1
                    if candidates > max_candidates or count >= max_sprites:
                        capped = True
                        break
                    x, y = (tx + (float(r['U07']) % 1.0)) * tiles[0], (ty + (float(r['U08']) % 1.0)) * tiles[1]
                    if not (lo.x - 1e-6 <= x <= hi.x + 1e-6 and lo.y - 1e-6 <= y <= hi.y + 1e-6):
                        continue
                    # RandomInstances does not establish a probability formula.
                    # U03/U05 are undecoded fields; do not invent a spawn gate.
                    seen = set()
                    for point, normal in hits(geo, x, y, projection, 0.5, mask_sampler):
                        if normal.z < model['MaxAngleN3dCos']:
                            continue
                        identity = tuple(round(v, 4) for v in (*point, *normal))
                        if identity in seen:
                            continue
                        seen.add(identity)
                        if count >= max_sprites:
                            capped = True
                            break
                        yaw = math.atan2(float(r['U11']), float(r['U09']))
                        if transform:
                            yaw -= math.radians(s.get('rotation', 0))
                        if point_sink is not None:
                            point_sink.append((tuple(point + normal * 0.005), tuple(normal), yaw))
                        if not build_sprites:
                            count += 1
                            route_count += 1
                            continue
                        kind = model['atlas']
                        if kind not in materials:
                            materials.append(kind)
                        mat_index = materials.index(kind)
                        # Native record sizes are fractions of the atlas image span,
                        # where the atlas covers width/TexelByMeter by height/TexelByMeter meters.
                        span_w, span_h = atlas_span(data_dir, model)
                        u, v = int(a['U05']) / int(a['U03']), int(a['U06']) / int(a['U04'])
                        du, dv = int(a['U07']) / int(a['U03']), int(a['U08']) / int(a['U04'])
                        height = float(r['U04']) * span_h
                        width = float(r['U03']) * span_w * du / dv
                        coords = [(u, v), (u + du, v), (u + du, v + dv), (u, v + dv)]
                        for angle in (yaw, yaw + math.pi / 2):
                            side = Vector((math.cos(angle), math.sin(angle), 0)) * width / 2
                            base = point + normal * 0.005
                            top = Vector((0, 0, height))
                            start = len(verts)
                            verts.extend([base - side, base + side, base + side + top, base - side + top])
                            faces.append((start, start + 1, start + 2, start + 3))
                            uv_faces.append(coords)
                            face_materials.append(mat_index)
                        count += 1
                        route_count += 1
        route_counts[key + ':' + projection + ':' + str(slot_index)] = route_count
    result = bpy.data.meshes.new('_ignore_TM foliage mesh')
    result.from_pydata(verts, [], faces)
    for kind in materials:
        result.materials.append(material_for(kind))
    uv = result.uv_layers.new(name='UVMap')
    for poly, coords, index in zip(result.polygons, uv_faces, face_materials):
        poly.material_index = index
        for loop, coord in zip(poly.loop_indices, coords):
            uv.data[loop].uv = coord
    result['tm_foliage_route_counts'] = str(route_counts)
    result.update()
    return result, count, capped
