"""Live, absolute BaseMaterial UV repetition with persistent per-slot restore."""
import hashlib
import json
import math

BACKUP = '_mtb_original_uvs_v1'


def topology(mesh):
    values = ([loop.vertex_index for loop in mesh.loops],
              [(face.loop_start, face.loop_total) for face in mesh.polygons])
    return hashlib.sha256(json.dumps(values).encode()).hexdigest()


def read(mesh):
    return json.loads(mesh.get(BACKUP, '{}'))


def factor(obj):
    if obj is None or obj.type != 'MESH': return 1.
    return read(obj.data).get('slots', {}).get(str(obj.active_material_index), {}).get('factor', 1.)


def edit(obj, multiplier=None):
    if obj is None or obj.type != 'MESH' or obj.mode != 'OBJECT' or obj.library or obj.data.library or not obj.is_editable:
        raise ValueError('Select an editable local mesh in Object Mode')
    if multiplier is not None and (not math.isfinite(multiplier) or multiplier <= 0):
        raise ValueError('UV repeat multiplier must be greater than zero')
    mesh = obj.data
    layer = mesh.uv_layers.get('BaseMaterial')
    if layer is None: raise ValueError('Create the exported BaseMaterial UV map first')
    key = str(obj.active_material_index)
    saved = read(mesh)
    if multiplier is None and key not in saved.get('slots', {}): return False
    indices = [i for face in mesh.polygons if face.material_index == obj.active_material_index
               for i in face.loop_indices]
    if not indices: raise ValueError('No faces use the active material slot')
    signature = topology(mesh)
    if saved and saved['topology'] != signature:
        raise ValueError('Mesh topology changed; restore UVs before editing topology')
    slot = saved.get('slots', {}).get(key)
    if slot and slot['indices'] != indices:
        raise ValueError('Face material assignments changed; restore UVs before reassigning faces')
    # Preserve other objects that instance this mesh; keep LightMap untouched.
    if mesh.users - int(mesh.use_fake_user) > 1:
        obj.data = mesh.copy()
        mesh = obj.data
        layer = mesh.uv_layers['BaseMaterial']
    if not saved: saved = {'topology': signature, 'slots': {}}
    if slot is None:
        slot = {'indices': indices, 'uv': [list(layer.data[i].uv) for i in indices], 'factor': 1.}
        saved['slots'][key] = slot
    repeat = 1. if multiplier is None else multiplier
    for index, original in zip(slot['indices'], slot['uv']):
        layer.data[index].uv = original if repeat == 1. else tuple(.5 + (value - .5) * repeat for value in original)
    if multiplier is None:
        del saved['slots'][key]
    else:
        slot['factor'] = multiplier
    if saved['slots']: mesh[BACKUP] = json.dumps(saved)
    elif BACKUP in mesh: del mesh[BACKUP]
    mesh.update()
    return True
