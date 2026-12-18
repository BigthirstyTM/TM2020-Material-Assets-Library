"""Blender-only helpers built from the same accepted points as the atlas preview."""
import bpy
from mathutils import Matrix, Vector

ROTATION = 'tm_foliage_rotation'


def source_poll(scene, obj):
    return (obj.name in scene.objects and obj.type in {'MESH', 'CURVE', 'SURFACE', 'FONT', 'META'}
            and not obj.get('tm_foliage_preview'))


def markers(points, size):
    """One wire mesh, rather than thousands of separately evaluated empties."""
    vertices, edges = [], []
    for position, _normal, _yaw in points:
        center = Vector(position)
        for axis in ((size, 0, 0), (0, size, 0), (0, 0, size)):
            start = len(vertices)
            vertices.extend((center - Vector(axis), center + Vector(axis)))
            edges.append((start, start + 1))
    mesh = bpy.data.meshes.new('_ignore_TM foliage markers')
    mesh.from_pydata(vertices, edges, [])
    mesh.update()
    return mesh


def instances(points, scene):
    mesh = bpy.data.meshes.new('_ignore_TM foliage scatter points')
    mesh.from_pydata([p[0] for p in points], [], [])
    rotation = mesh.attributes.new(ROTATION, 'FLOAT_VECTOR', 'POINT')
    for value, (_position, normal, yaw) in zip(rotation.data, points):
        turn = Matrix.Rotation(yaw, 4, 'Z')
        if scene.tm_foliage_scatter_align:
            turn = Vector(normal).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ turn
        value.vector = turn.to_euler()
    mesh.update()
    return mesh


def attach_instances(obj, scene):
    group = bpy.data.node_groups.new('_ignore_TM foliage scatter', 'GeometryNodeTree')
    group.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    nodes, links = group.nodes, group.links
    incoming = nodes.new('NodeGroupInput')
    outgoing = nodes.new('NodeGroupOutput')
    source = nodes.new('GeometryNodeObjectInfo')
    source.transform_space = 'ORIGINAL'
    source.inputs['Object'].default_value = scene.tm_foliage_scatter_object
    source.inputs['As Instance'].default_value = True
    rotation = nodes.new('GeometryNodeInputNamedAttribute')
    rotation.data_type = 'FLOAT_VECTOR'
    rotation.inputs['Name'].default_value = ROTATION
    instance = nodes.new('GeometryNodeInstanceOnPoints')
    instance.inputs['Scale'].default_value = (scene.tm_foliage_scatter_scale,) * 3
    links.new(incoming.outputs['Geometry'], instance.inputs['Points'])
    links.new(source.outputs['Geometry'], instance.inputs['Instance'])
    links.new(rotation.outputs['Attribute'], instance.inputs['Rotation'])
    links.new(instance.outputs['Instances'], outgoing.inputs['Geometry'])
    modifier = obj.modifiers.new('Foliage instances (Blender preview)', 'NODES')
    modifier.node_group = group
