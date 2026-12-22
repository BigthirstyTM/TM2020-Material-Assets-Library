"""Wire markers for accepted foliage preview points."""
import bpy
from mathutils import Vector


def wire_markers(points, size):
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
