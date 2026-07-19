"""Procedural primitive geometry builders for Bombardment3DGame."""

import math

from panda3d.core import (
    Geom,
    GeomNode,
    GeomTriangles,
    GeomVertexArrayFormat,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexWriter,
    InternalName,
)


def _make_vertex_color_format():
    array = GeomVertexArrayFormat()
    array.addColumn(InternalName.getVertex(), 3, Geom.NTFloat32, Geom.CPoint)
    array.addColumn(InternalName.getColor(), 4, Geom.NTFloat32, Geom.CColor)
    vertex_format = GeomVertexFormat()
    vertex_format.addArray(array)
    return GeomVertexFormat.registerFormat(vertex_format)


VERTEX_COLOR_FORMAT = _make_vertex_color_format()


def _geom_node(name, vertices, triangles):
    vertex_data = GeomVertexData(name, VERTEX_COLOR_FORMAT, Geom.UHStatic)
    vertex_data.setNumRows(len(vertices))
    vertex_writer = GeomVertexWriter(vertex_data, "vertex")
    color_writer = GeomVertexWriter(vertex_data, "color")
    for vertex in vertices:
        vertex_writer.addData3f(vertex[0], vertex[1], vertex[2])
        color_writer.addData4f(vertex[3], vertex[4], vertex[5], vertex[6])

    primitive = GeomTriangles(Geom.UHStatic)
    for triangle in triangles:
        primitive.addVertices(triangle[0], triangle[1], triangle[2])
    primitive.closePrimitive()

    geometry = Geom(vertex_data)
    geometry.addPrimitive(primitive)
    node = GeomNode(name)
    node.addGeom(geometry)
    return node


def _add_box(vertices, triangles, x0, x1, y0, y1, z0, z1, color):
    corners = [
        (x0, y0, z0),
        (x1, y0, z0),
        (x1, y1, z0),
        (x0, y1, z0),
        (x0, y0, z1),
        (x1, y0, z1),
        (x1, y1, z1),
        (x0, y1, z1),
    ]
    base = len(vertices)
    for point in corners:
        vertices.append(
            (point[0], point[1], point[2], color[0], color[1], color[2], color[3])
        )
    faces = [
        (0, 1, 2, 3),
        (4, 7, 6, 5),
        (0, 4, 5, 1),
        (1, 5, 6, 2),
        (2, 6, 7, 3),
        (3, 7, 4, 0),
    ]
    for first, second, third, fourth in faces:
        triangles.append((base + first, base + second, base + third))
        triangles.append((base + first, base + third, base + fourth))


def make_box_node(name, half, color):
    half_x, half_y, half_z = half
    vertices = []
    triangles = []
    _add_box(
        vertices,
        triangles,
        -half_x,
        half_x,
        -half_y,
        half_y,
        -half_z,
        half_z,
        color,
    )
    return _geom_node(name, vertices, triangles)


def make_sphere_node(name, radius, color, latitude_segments=12, longitude_segments=18):
    vertices = []
    triangles = []
    red, green, blue, alpha = color
    for latitude in range(latitude_segments + 1):
        theta = -math.pi / 2.0 + math.pi * (
            latitude / float(latitude_segments)
        )
        z = radius * math.sin(theta)
        ring_radius = radius * math.cos(theta)
        for longitude in range(longitude_segments + 1):
            phi = 2.0 * math.pi * (longitude / float(longitude_segments))
            x = ring_radius * math.cos(phi)
            y = ring_radius * math.sin(phi)
            vertices.append((x, y, z, red, green, blue, alpha))

    def index(latitude, longitude):
        return latitude * (longitude_segments + 1) + longitude

    for latitude in range(latitude_segments):
        for longitude in range(longitude_segments):
            lower_left = index(latitude, longitude)
            lower_right = index(latitude, longitude + 1)
            upper_left = index(latitude + 1, longitude)
            upper_right = index(latitude + 1, longitude + 1)
            triangles.append((lower_left, upper_left, lower_right))
            triangles.append((lower_right, upper_left, upper_right))
    return _geom_node(name, vertices, triangles)


def make_cylinder_node(name, radius, length, color, segments=20):
    vertices = []
    triangles = []
    red, green, blue, alpha = color
    back_y, front_y = 0.0, length
    back_ring = []
    front_ring = []
    for segment in range(segments + 1):
        angle = 2.0 * math.pi * (segment / float(segments))
        x = radius * math.cos(angle)
        z = radius * math.sin(angle)
        back_index = len(vertices)
        vertices.append((x, back_y, z, red, green, blue, alpha))
        back_ring.append(back_index)
        front_index = len(vertices)
        vertices.append((x, front_y, z, red, green, blue, alpha))
        front_ring.append(front_index)
    for segment in range(segments):
        back_left = back_ring[segment]
        back_right = back_ring[segment + 1]
        front_left = front_ring[segment]
        front_right = front_ring[segment + 1]
        triangles.append((back_left, back_right, front_left))
        triangles.append((back_right, front_right, front_left))

    back_center = len(vertices)
    vertices.append((0.0, back_y, 0.0, red, green, blue, alpha))
    for segment in range(segments):
        triangles.append((back_center, back_ring[segment + 1], back_ring[segment]))
    front_center = len(vertices)
    vertices.append((0.0, front_y, 0.0, red, green, blue, alpha))
    for segment in range(segments):
        triangles.append(
            (front_center, front_ring[segment], front_ring[segment + 1])
        )
    return _geom_node(name, vertices, triangles)
