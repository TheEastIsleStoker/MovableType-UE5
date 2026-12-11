import math
import os
import random
from functools import lru_cache

import bpy
import bmesh
from mathutils import Vector


FBX_PATH = r'C:\ProgramD\UEProject\finalwork\ArtAssets\FBX\SM_TypeRack.fbx'
NAME = 'SM_TypeRack'
WOOD, PAPER, GOLD = range(3)
rng = random.Random(1041)

# Palette values are sRGB. All decoration stays within the three material slots.
TIMBER = (0.275, 0.161, 0.102)
EDGE = (0.353, 0.215, 0.132)
PANEL = (0.310, 0.183, 0.111)
DARK = (0.165, 0.099, 0.073)
DIE = (0.423, 0.283, 0.175)
INK = (0.100, 0.083, 0.071)
XUAN = (0.858, 0.797, 0.656)
PAPER_EDGE = (0.699, 0.610, 0.464)
BRASS = (0.622, 0.465, 0.240)
PATINA = (0.380, 0.307, 0.191)

verts = []
faces = []
slots = []
colors = []


def tint(color, factor):
    return tuple(min(1.0, channel * factor) for channel in color)


def part(points, polygons, slot, color):
    offset = len(verts)
    verts.extend(points)
    colors.extend([color] * (len(verts) - offset))
    for polygon in polygons:
        faces.append(tuple(offset + i for i in polygon))
        slots.append(slot)


@lru_cache(maxsize=256)
def box_template(dx, dy, dz, bevel, top_only):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= dx
        v.co.y *= dy
        v.co.z *= dz
    if bevel:
        edges = [e for e in bm.edges
                 if not top_only or all(v.co.z > 0 for v in e.verts)]
        bmesh.ops.bevel(
            bm, geom=edges, offset=min(bevel, min(dx, dy, dz) * 0.45),
            segments=1, affect='EDGES', profile=0.5, clamp_overlap=True,
        )
    bm.verts.index_update()
    points = tuple(tuple(v.co) for v in bm.verts)
    polygons = tuple(tuple(v.index for v in f.verts) for f in bm.faces)
    bm.free()
    return points, polygons


def box(center, size, color=TIMBER, bevel=0.003, slot=WOOD, frame=None, top_only=False):
    pts, polys = box_template(*size, bevel, top_only)
    x, y, z = center
    points = [(a + x, b + y, c + z) for a, b, c in pts]
    if frame is not None:
        points = [frame(*p) for p in points]
    part(points, polys, slot, color)


def extrude_yz(outline, x, thickness, color, slot=WOOD):
    n = len(outline)
    points = [(a, y, z) for a in (x - thickness / 2, x + thickness / 2)
              for y, z in outline]
    polys = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    polys.extend((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n))
    part(points, polys, slot, color)


def revolution(center, axis, profile, color, slot, steps=16, closed=False):
    # Profile is (axial distance, radius). A closed profile leaves a real open bore.
    w = Vector(axis).normalized()
    ref = Vector((0, 0, 1)) if abs(w.z) < 0.9 else Vector((1, 0, 0))
    u = w.cross(ref).normalized()
    v = w.cross(u)
    origin = Vector(center)
    circle = [u * math.cos(math.tau * i / steps) + v * math.sin(math.tau * i / steps)
              for i in range(steps)]
    points = [tuple(origin + w * d + direction * r)
              for d, r in profile for direction in circle]
    polys = []
    for row in range(len(profile) if closed else len(profile) - 1):
        a = row * steps
        b = ((row + 1) % len(profile)) * steps
        for i in range(steps):
            j = (i + 1) % steps
            polys.append((a + i, a + j, b + j, b + i))
    if not closed:
        polys.extend((tuple(reversed(range(steps))),
                      tuple(range(len(points) - steps, len(points)))))
    part(points, polys, slot, color)


def ridge(start, end, width, height, surface, color, slot):
    # A chisel-shaped stroke with a pitched crown; no coincident flat stroke tops.
    x, y = start
    u, v = end
    length = math.hypot(u - x, v - y)
    nx, ny = -(v - y) * width / (2 * length), (u - x) * width / (2 * length)
    points = [
        surface(x + nx, y + ny, 0), surface(u + nx, v + ny, 0),
        surface(u - nx, v - ny, 0), surface(x - nx, y - ny, 0),
        surface(x, y, height), surface(u, v, height),
    ]
    part(points, [(0, 1, 5, 4), (4, 5, 2, 3), (0, 4, 3), (1, 2, 5)],
         slot, color)


# Stroke skeletons on a six-unit em square, read bottom to top.
GLYPHS = {
    '山': [(0, 4, 0, 0), (0, 0, 6, 0), (6, 0, 6, 4), (3, 0, 3, 6)],
    '川': [(1, 6, 0, 0), (3, 5, 3, 1), (6, 6, 6, 0)],
    '木': [(0, 4, 6, 4), (3, 6, 3, 0), (3, 4, 0, 0), (3, 4, 6, 1)],
    '日': [(1, 0, 1, 6), (1, 6, 5, 6), (5, 6, 5, 0),
           (1, 0, 5, 0), (1, 3, 5, 3)],
    '田': [(0, 0, 0, 6), (0, 6, 6, 6), (6, 6, 6, 0),
           (0, 0, 6, 0), (0, 3, 6, 3), (3, 0, 3, 6)],
    '土': [(3, 6, 3, 0), (1, 4, 5, 4), (0, 0, 6, 0)],
    '王': [(0, 6, 6, 6), (1, 3, 5, 3), (0, 0, 6, 0), (3, 0, 3, 6)],
    '活': [(0, 5.8, 1, 5.1), (0, 3.8, 1, 3.2), (0, 0.4, 1.3, 2.1),
           (5.8, 6, 2.2, 5.2), (4, 5.6, 4, 2.9), (1.8, 4, 6, 4),
           (2.4, 2.8, 5.7, 2.8), (2.4, 2.8, 2.4, 0), (5.7, 2.8, 5.7, 0),
           (2.4, 0, 5.7, 0)],
    '字': [(2.6, 6, 3.4, 5.2), (0.4, 5, 0.2, 3.9), (0.4, 5, 5.8, 5),
           (5.8, 5, 5.3, 4), (1.6, 3.8, 4.5, 3.8), (4.5, 3.8, 3, 2.6),
           (3, 2.6, 3, 0), (3, 0, 2.1, 0.4), (0.3, 2.2, 5.9, 2.2)],
}
SORTS = ('山', '川', '木', '日', '田', '土', '王')


def glyph(char, size, surface, color, slot, mirror=False, height=0.0007):
    s = size / 6
    sign = -1 if mirror else 1
    for a, b, c, d in GLYPHS[char]:
        ridge(((a - 3) * s * sign, (b - 3) * s),
              ((c - 3) * s * sign, (d - 3) * s),
              size * 0.095, height, surface, color, slot)


def lower_case():
    for x in (-0.273, 0.255):
        for y in (-0.943, 0.943):
            box((x, y, 0.090), (0.111, 0.118, 0.180), EDGE, 0.007)
            box((x, y, 0.035), (0.125, 0.132, 0.070), TIMBER, 0.006)
    box((-0.015, 0, 0.160), (0.637, 2.002, 0.097), TIMBER, 0.007)
    box((-0.020, 0, 0.211), (0.612, 1.974, 0.022), EDGE)
    box((-0.289, 0, 0.498), (0.047, 1.901, 0.571), PANEL)
    for sign in (-1, 1):
        box((-0.011, sign * 0.956, 0.496), (0.595, 0.071, 0.573))
        box((0.252, sign * 0.930, 0.497), (0.089, 0.104, 0.572), EDGE)
        cy = sign * 0.446
        box((0.224, cy, 0.497), (0.053, 0.876, 0.558), DARK)
        for i in (-1, 0, 1):
            box((0.249, cy + i * 0.232, 0.497), (0.026, 0.230, 0.427),
                tint(PANEL, 1 + i * 0.045))
        for dy in (-0.405, 0.405):
            box((0.264, cy + dy, 0.497), (0.056, 0.064, 0.554), EDGE)
        for z in (0.253, 0.741):
            box((0.264, cy, z), (0.056, 0.748, 0.066), EDGE)
        for z in (0.320, 0.676):
            box((0.298, sign * 0.867, z), (0.008, 0.129, 0.033),
                BRASS, 0.002, GOLD)
            revolution((0.300, sign * 0.892, z), (0, 0, 1),
                       [(-0.024, 0.009), (0.024, 0.009)], PATINA, GOLD, 8)
            for y in (sign * 0.816, sign * 0.916):
                revolution((0.302, y, z), (1, 0, 0),
                           [(0, 0.004), (0.002, 0.003)], PATINA, GOLD, 8)
        y = sign * 0.092
        revolution((0.257, y, 0.568), (1, 0, 0),
                   [(0, 0.050), (0.009, 0.050), (0.012, 0.046)], BRASS, GOLD, 24)
        revolution((0.269, y, 0.573), (1, 0, 0),
                   [(0, 0.010), (0.031, 0.008)], PATINA, GOLD, 12)
        revolution((0.296, y, 0.547), (1, 0, 0),
                   [(-0.004, 0.023), (-0.004, 0.031), (0, 0.034),
                    (0.004, 0.031), (0.004, 0.023)], BRASS, GOLD, 20, True)
    box((0, 0, 0.813), (0.700, 2.100, 0.068), EDGE, 0.008)
    box((-0.010, 0, 0.778), (0.644, 2.033, 0.031), TIMBER)


def upper_frame():
    for y in (-0.960, 0.960):
        box((-0.265, y, 1.505), (0.084, 0.083, 1.370), EDGE)
        box((-0.025, y, 1.922), (0.450, 0.058, 0.068))
    for y in (-0.936, 0.695):
        box((0.115, y, 1.370), (0.047, 0.046, 1.080), TIMBER)
    for z in (0.922, 1.277, 1.626, 1.915):
        box((-0.255, 0, z), (0.049, 1.906, 0.047))
    for y in (-0.736, -0.498, -0.260, -0.022, 0.216, 0.454, 0.692):
        box((-0.267, y, 1.435), (0.025, 0.028, 0.990), PANEL, 0.002)

    box((-0.052, 0, 1.965), (0.478, 2.032, 0.043), EDGE)
    box((0.157, 0, 1.926), (0.048, 1.956, 0.054), TIMBER)

    # Swept yoke crest: a shallow central saddle rising to curled book ends.
    profile = []
    for i in range(41):
        t = (i - 20) / 20
        h = 2.128 + 0.027 * t * t + 0.095 * abs(t) ** 8
        profile.append((1.045 * t, h))
    extrude_yz(profile + [(y, h - 0.058) for y, h in reversed(profile)],
               -0.266, 0.092, EDGE)
    extrude_yz([(y, h - 0.008) for y, h in profile] +
               [(y, h - 0.015) for y, h in reversed(profile)],
               -0.218, 0.006, TIMBER)

    cloud = [(0, 0), (0.315, 0), (0.295, -0.021), (0.232, -0.025),
             (0.220, -0.048), (0.235, -0.061), (0.255, -0.051),
             (0.250, -0.079), (0.226, -0.089), (0.200, -0.080),
             (0.187, -0.058), (0.151, -0.066), (0.127, -0.102),
             (0.137, -0.119), (0.157, -0.108), (0.150, -0.138),
             (0.122, -0.149), (0.091, -0.137), (0.076, -0.114),
             (0.052, -0.128), (0.035, -0.177), (0, -0.198)]
    for sign in (-1, 1):
        extrude_yz([(sign * (0.956 - d), 2.108 + h) for d, h in cloud],
                   -0.263, 0.045, PANEL)
    extrude_yz([(-0.932 + d, 1.908 + h) for d, h in cloud], 0.115, 0.038, EDGE)
    extrude_yz([(0.696 - d, 1.908 + h) for d, h in cloud], 0.115, 0.038, EDGE)

    box((0.185, -0.118, 1.930), (0.027, 0.303, 0.084), BRASS, 0.004, GOLD)
    box((0.200, -0.118, 1.930), (0.012, 0.290, 0.073), DARK, 0.003)
    for ch, y in [('活', -0.063), ('字', -0.173)]:
        glyph(ch, 0.051, lambda a, b, h: (0.2061 + h, y + a, 1.930 + b),
              BRASS, GOLD, height=0.001)


def sorting_trays():
    slope = math.radians(19)
    cs, sn = math.cos(slope), math.sin(slope)
    left, cell = -0.918, 0.227
    right = left + 7 * cell
    mid = (left + right) / 2
    for level in range(3):
        front = 0.204 - 0.033 * level
        low = 1.005 + 0.306 * level

        def tray(x, y, z):
            return (front + x * cs + z * sn, y, low - x * sn + z * cs)

        box((-0.190, mid, -0.014), (0.388, right - left + 0.044, 0.028),
            DARK, 0.003, frame=tray)
        for x in (-0.379, 0):
            box((x, mid, 0.027), (0.018, right - left + 0.044, 0.074),
                EDGE, 0.003, frame=tray)
        for i in range(8):
            box((-0.190, left + i * cell, 0.026), (0.365, 0.014, 0.053),
                PANEL, 0.002, frame=tray)
        box((-0.190, mid, 0.023), (0.012, right - left, 0.048),
            TIMBER, 0.002, frame=tray)

        for bay in range(7):
            char = SORTS[(bay + level * 2) % len(SORTS)]
            for row in range(2):
                for col in range(3):
                    x = -0.100 - row * 0.181 + rng.uniform(-0.006, 0.006)
                    y = left + (bay + 0.5) * cell + (col - 1) * 0.067
                    y += (row - 0.5) * 0.004 + rng.uniform(-0.0015, 0.0015)
                    h = rng.uniform(0.050, 0.066)
                    box((x, y, h / 2), (0.127, 0.061, h),
                        tint(DIE, rng.uniform(0.82, 1.10)), 0.0025,
                        frame=tray, top_only=True)
                    glyph(char, 0.044,
                          lambda a, b, d: tray(x - b, y + a, h + 0.00008 + d),
                          DARK if (col + row) % 3 else INK, WOOD,
                          mirror=True, height=0.0018)


def scroll(center, axis, length, radius):
    axis = Vector(axis)
    half = length / 2
    bore = radius * 0.24
    revolution(center, axis, [(-half, bore), (-half, radius * 0.98),
                              (-half + 0.003, radius), (half - 0.003, radius),
                              (half, radius * 0.98), (half, bore)],
               XUAN, PAPER, 16, True)
    for sign in (-1, 1):
        # On each cut end a continuous Archimedean inkless paper edge.
        origin = Vector(center) + axis * sign * (half + 0.00015)
        up = Vector((0, 0, 1))
        side = axis.cross(up)
        points = []
        for i in range(37):
            t = i / 36
            a = math.tau * 2.25 * t
            radial = up * math.cos(a) + side * math.sin(a)
            r = bore + (radius * 0.92 - bore) * t
            points.extend(tuple(origin + radial * (r + d)) for d in (0, 0.0013))
        part(points, [(2*i, 2*i+1, 2*i+3, 2*i+2) if sign == 1
                      else (2*i+2, 2*i+3, 2*i+1, 2*i) for i in range(36)],
             PAPER, PAPER_EDGE)
    revolution(center, axis, [(-0.010, radius + 0.0003), (0.010, radius + 0.0003)],
               PAPER_EDGE, PAPER, 16)


def paper_stores():
    for z in (1.130, 1.463, 1.796):
        box((-0.046, 0.828, z), (0.413, 0.262, 0.027), PANEL)
        box((-0.044, 0.952, z + 0.023), (0.416, 0.016, 0.047), EDGE)
    for y in (-0.495, 0.457):
        for x in (-0.131, -0.035):
            scroll((x, y, 2.0345), (0, 1, 0), 0.810, 0.048)
        scroll((-0.083, y + 0.013, 2.113), (0, 1, 0), 0.782, 0.044)
    for y in (0.767, 0.868):
        scroll((-0.035, y, 1.1905), (1, 0, 0), 0.354, 0.047)
    scroll((-0.041, 0.818, 1.265), (1, 0, 0), 0.325, 0.043)

    # Continuous sheet across the side shelf, over its edge and down the flank.
    path = [(0.744, 1.813), (0.851, 1.814), (0.948, 1.820),
            (0.975, 1.818), (0.994, 1.805), (1.001, 1.778)]
    for i in range(1, 25):
        t = i / 24
        path.append((1.001 + 0.016 * math.sin(2.3 * math.pi * t) +
                     0.020 * t ** 7, 1.778 - 0.713 * t))

    def sheet(x, y, z):
        blend = max(0.0, min(1.0, (1.778 - z) / 0.15))
        return (x, y + blend * 0.003 * math.sin(21 * x + 4 * z),
                z + blend * x * 0.025)

    columns = 6
    points = [sheet(-0.187 + 0.306 * j / columns, y, z)
              for y, z in path for j in range(columns + 1)]
    polys = []
    for i in range(len(path) - 1):
        for j in range(columns):
            a = i * (columns + 1) + j
            polys.append((a, a + 1, a + columns + 2, a + columns + 1))
    part(points, polys, PAPER, XUAN)

    def printed(x, z, lift):
        t = max(0.0, min(24.0, (1.778 - z) * 24 / 0.713))
        i = min(23, int(t))
        f = t - i
        y = path[5 + i][0] * (1 - f) + path[6 + i][0] * f
        px, py, pz = sheet(x, y, z)
        return (px, py + 0.0006 + lift, pz)

    for col in range(3):
        for row in range(7 - (col == 2)):
            x = -0.128 + 0.092 * col
            z = 1.674 - 0.076 * row
            glyph(SORTS[(row + 3 * col) % 7], 0.045,
                  lambda a, b, h: printed(x - a, z + b, h), INK, PAPER,
                  height=0.00016)
    for x in (-0.163, 0.092):
        for i in range(18):
            z0 = 1.71 - i * 0.033
            z1 = z0 - 0.033
            part([printed(x + dx, z, 0) for dx, z in
                  [(0, z0), (0.002, z0), (0.002, z1), (0, z1)]],
                 [(0, 1, 2, 3)], PAPER, PAPER_EDGE)


def ink_service():
    for y, r in [(0.605, 0.064), (0.787, 0.076)]:
        center = (0.234, y, 0.847)
        revolution(center, (0, 0, 1),
                   [(0, 0.47*r), (0.005, 0.51*r), (0.011, 0.49*r),
                    (0.024, 0.79*r), (0.052, r), (0.055, r),
                    (0.055, r-0.005), (0.049, r-0.007), (0.017, 0.43*r)],
                   BRASS, GOLD, 18)
        revolution((0.234, y, 0.875), (0, 0, 1),
                   [(0, 0.59*r), (0.001, 0.60*r)], INK, GOLD, 18)


def materials():
    result = []
    for name, color, roughness, metallic in (
        ('Mat_RackWood', TIMBER, 0.56, 0.0),
        ('Mat_RackPaper', XUAN, 0.88, 0.0),
        ('Mat_RackGold', BRASS, 0.38, 0.76),
    ):
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        mat.diffuse_color = (*color, 1)
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        nodes.clear()
        shader = nodes.new('ShaderNodeBsdfPrincipled')
        shader.inputs['Base Color'].default_value = (*color, 1)
        shader.inputs['Metallic'].default_value = metallic
        shader.inputs['Roughness'].default_value = roughness
        pigment = nodes.new('ShaderNodeVertexColor')
        pigment.layer_name = 'Pigment'
        output = nodes.new('ShaderNodeOutputMaterial')
        pigment.location = (-230, 50)
        output.location = (300, 0)
        mat.node_tree.links.new(pigment.outputs['Color'], shader.inputs['Base Color'])
        mat.node_tree.links.new(shader.outputs['BSDF'], output.inputs['Surface'])
        result.append(mat)
    return result


def build():
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    old = bpy.data.objects.get(NAME)
    if old and not old.get('song_type_rack_generated'):
        raise RuntimeError(f'已有非本脚本生成的对象 {NAME}，请先重命名。')

    lower_case()
    upper_frame()
    sorting_trays()
    paper_stores()
    ink_service()

    mesh = bpy.data.meshes.new(NAME + '_Mesh')
    mesh.from_pydata(verts, [], faces)
    mesh.materials.clear()
    for mat in materials():
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index', slots)
    mesh.update()
    attr = mesh.color_attributes.new(name='Pigment', type='BYTE_COLOR', domain='POINT')
    for entry, color in zip(attr.data, colors):
        entry.color_srgb = (*color, 1)
    mesh.color_attributes.active_color = attr

    # Orient each closed turned, extruded or bevelled component consistently.
    bm = bmesh.new()
    bm.from_mesh(mesh)
    closed_faces = set()
    seen = set()
    for face in bm.faces:
        if face in seen:
            continue
        stack = [face]
        seen.add(face)
        group = []
        closed = True
        while stack:
            f = stack.pop()
            group.append(f)
            for e in f.edges:
                if not e.is_manifold:
                    closed = False
                for neighbor in e.link_faces:
                    if neighbor not in seen:
                        seen.add(neighbor)
                        stack.append(neighbor)
        if closed:
            closed_faces.update(group)
    if closed_faces:
        bmesh.ops.recalc_face_normals(bm, faces=list(closed_faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mesh.calc_loop_triangles()
    tris = len(mesh.loop_triangles)
    if not 6000 <= tris <= 60000:
        raise ValueError(f'三角面数量超出预算：{tris}')
    for axis, expected in enumerate([(-0.35, 0.35), (-1.05, 1.05), (0.0, 2.25)]):
        coords = [p[axis] for p in verts]
        if max(abs(min(coords) - expected[0]), abs(max(coords) - expected[1])) > 0.001:
            raise ValueError(f'包围盒不符：轴 {axis}，范围 {min(coords)} 至 {max(coords)}')

    if old:
        old_mesh = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)
    obj = bpy.data.objects.new(NAME, mesh)
    obj['song_type_rack_generated'] = True
    scene = bpy.context.scene
    scene.collection.objects.link(obj)
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0015)
    bpy.ops.object.mode_set(mode='OBJECT')
    if not mesh.uv_layers.active:
        raise RuntimeError('UV 展开失败。')

    os.makedirs(os.path.dirname(FBX_PATH), exist_ok=True)
    status = bpy.ops.export_scene.fbx(
        filepath=FBX_PATH, use_selection=True, object_types={'MESH'},
        global_scale=1.0, apply_unit_scale=False, apply_scale_options='FBX_SCALE_NONE',
        axis_forward='-Y', axis_up='Z', mesh_smooth_type='FACE',
        use_mesh_modifiers=True, bake_space_transform=True, use_triangles=True,
        colors_type='SRGB', bake_anim=False,
    )
    if 'FINISHED' not in status:
        raise RuntimeError(f'FBX 导出失败：{FBX_PATH}')
    print(f'{NAME}: {tris:,} tris -> {FBX_PATH}')


if __name__ == '__main__':
    build()

