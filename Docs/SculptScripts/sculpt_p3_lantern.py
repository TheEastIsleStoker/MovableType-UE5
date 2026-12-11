import bpy
import bmesh
import math
import os

from mathutils import Vector


NAME = 'SM_ChineseLantern'
OUTPUT = r'C:\ProgramD\UEProject\finalwork\ArtAssets\FBX\SM_ChineseLantern.fbx'

WOOD, PAPER, GOLD = range(3)
TAU = math.tau
CX = 0.52
BASE_STRETCH = 0.325 / 0.298

verts = []
faces = []
materials = []
smooth_faces = []


def vertex(co):
    verts.append(tuple(co))
    return len(verts) - 1


def face(indices, material, smooth=False):
    faces.append(tuple(indices))
    materials.append(material)
    smooth_faces.append(smooth)


def skin(rows, material, smooth=False, closed=False):
    rings = [[vertex(p) for p in row] for row in rows]
    n = len(rings[0])
    for k in range(len(rings) if closed else len(rings) - 1):
        a, b = rings[k], rings[(k + 1) % len(rings)]
        for i in range(n):
            j = (i + 1) % n
            face((a[i], a[j], b[j], b[i]), material, smooth)
    if not closed:
        face(reversed(rings[0]), material)
        face(rings[-1], material)


def turned(cx, cy, profile, sides, material, stretch=1.0, smooth=False):
    angles = [TAU * i / sides for i in range(sides)]
    skin([
        [(cx + r * math.cos(a), cy + stretch * r * math.sin(a), z)
         for a in angles]
        for z, r in profile
    ], material, smooth)


def tube(points, radii, material, sides=6, smooth=True, closed=False):
    pts = [Vector(p) for p in points]
    if isinstance(radii, (int, float)):
        radii = [radii] * len(pts)
    rows = []
    normal = None
    for i, (p, radius) in enumerate(zip(pts, radii)):
        if closed:
            tangent = pts[(i + 1) % len(pts)] - pts[i - 1]
        else:
            tangent = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        tangent.normalize()
        if normal is None:
            normal = Vector((0, 1, 0) if abs(tangent.y) < 0.85 else (1, 0, 0))
        normal = (normal - tangent * tangent.dot(normal)).normalized()
        side = tangent.cross(normal)
        rows.append([
            p + radius * (normal * math.cos(TAU * j / sides)
                          + side * math.sin(TAU * j / sides))
            for j in range(sides)
        ])
    skin(rows, material, smooth, closed)


def bezier_path(start, spans, steps):
    p = Vector(start)
    result = [p]
    for handle1, handle2, end in spans:
        a, b, q = Vector(handle1), Vector(handle2), Vector(end)
        for i in range(1, steps + 1):
            t = i / steps
            u = 1.0 - t
            result.append(u**3 * p + 3 * u*u*t * a + 3 * u*t*t * b + t**3 * q)
        p = q
    return result


def relief_plate(outline, half_depth, bevel, material):
    bm = bmesh.new()
    try:
        rims = [
            [bm.verts.new((x, y, z)) for x, z in outline]
            for y in (-half_depth, half_depth)
        ]
        bm.faces.new(rims[0])
        bm.faces.new(list(reversed(rims[1])))
        for i in range(len(outline)):
            j = (i + 1) % len(outline)
            bm.faces.new((rims[0][j], rims[0][i], rims[1][i], rims[1][j]))
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bmesh.ops.bevel(
            bm, geom=list(bm.edges), offset=bevel, segments=2,
            affect='EDGES', clamp_overlap=True,
        )
        ids = {v: vertex(v.co) for v in bm.verts}
        for f in bm.faces:
            face((ids[v] for v in f.verts), material)
    finally:
        bm.free()


def petals(cx, count, profile, material, phase=0.0, stretch=1.0):
    # Each row describes the radial spine, half-width and relief of one petal.
    for i in range(count):
        angle = phase + TAU * i / count
        c, s = math.cos(angle), math.sin(angle)
        rows = []
        for z, r, width, relief in profile:
            row = []
            for j in range(6):
                a = TAU * j / 6
                radial = r + relief * math.cos(a)
                across = width * math.sin(a)
                row.append((cx + c * radial - s * across,
                            stretch * (s * radial + c * across), z))
            rows.append(row)
        skin(rows, material)


def make_plinth():
    turned(0, 0, [
        (0.000, 0.282), (0.009, 0.296), (0.018, 0.298),
        (0.049, 0.298), (0.058, 0.289), (0.064, 0.273),
        (0.077, 0.273), (0.084, 0.280), (0.096, 0.280),
        (0.104, 0.260), (0.127, 0.239), (0.153, 0.213),
        (0.163, 0.209), (0.175, 0.216), (0.185, 0.216),
        (0.193, 0.204), (0.209, 0.190), (0.239, 0.161),
        (0.249, 0.154), (0.256, 0.161), (0.271, 0.161),
        (0.279, 0.147),
    ], 8, GOLD, BASE_STRETCH)

    petals(0, 8, [
        (0.101, 0.244, 0.009, 0.006), (0.113, 0.231, 0.059, 0.010),
        (0.129, 0.219, 0.077, 0.013), (0.143, 0.207, 0.052, 0.012),
        (0.160, 0.194, 0.006, 0.005),
    ], GOLD, math.pi / 8, BASE_STRETCH)
    petals(0, 8, [
        (0.189, 0.192, 0.009, 0.005), (0.200, 0.185, 0.047, 0.008),
        (0.214, 0.175, 0.057, 0.011), (0.230, 0.158, 0.039, 0.009),
        (0.247, 0.145, 0.005, 0.004),
    ], GOLD, math.pi / 8, BASE_STRETCH)


def make_column():
    # Four stations per facet cut a shallow longitudinal flute between arrises.
    rows = []
    for z, radius in [
        (0.266, 0.119), (0.307, 0.124), (0.360, 0.118),
        (1.380, 0.109), (2.473, 0.103), (2.670, 0.110),
        (2.865, 0.110), (2.932, 0.122),
    ]:
        row = []
        for i in range(32):
            a = TAU * i / 32
            u = (i % 4) / 4
            r = radius * math.cos(math.pi / 8) / math.cos((u - 0.5) * math.pi / 4)
            r -= 0.0045 * math.sin(math.pi * u)**2
            row.append((r * math.cos(a), r * math.sin(a), z))
        rows.append(row)
    skin(rows, WOOD)

    for z, r, h in [
        (0.277, 0.134, 0.064), (0.351, 0.123, 0.018),
        (0.488, 0.122, 0.027), (2.448, 0.112, 0.031),
        (2.625, 0.118, 0.044), (2.872, 0.127, 0.048),
    ]:
        turned(0, 0, [
            (z, r - 0.004), (z + h * 0.12, r + 0.002),
            (z + h * 0.27, r), (z + h * 0.73, r),
            (z + h * 0.88, r + 0.002), (z + h, r - 0.004),
        ], 12, GOLD)

    turned(0, 0, [
        (2.915, 0.118), (2.935, 0.135), (2.949, 0.137),
        (2.956, 0.125), (2.976, 0.119), (2.989, 0.095),
        (3.006, 0.086), (3.014, 0.070),
    ], 8, WOOD)
    turned(0, 0, [
        (3.009, 0.070), (3.017, 0.077), (3.025, 0.076),
        (3.033, 0.052), (3.047, 0.060), (3.061, 0.054),
        (3.077, 0.033), (3.092, 0.014), (3.100, 0.004),
    ], 12, GOLD)


def make_cantilever():
    relief_plate([
        (-0.095, 2.854), (0.040, 2.848), (0.128, 2.862),
        (0.214, 2.886), (0.312, 2.924), (0.398, 2.949),
        (0.474, 2.958), (0.524, 2.949), (0.548, 2.961),
        (0.572, 2.990), (0.580, 3.017), (0.569, 3.035),
        (0.545, 3.039), (0.521, 3.021), (0.478, 3.014),
        (0.405, 3.011), (0.320, 2.997), (0.219, 2.972),
        (0.127, 2.953), (0.045, 2.946), (-0.095, 2.951),
    ], 0.048, 0.004, WOOD)

    # Openwork spandrel: a rising back, with a returning lingzhi cloud head.
    back = bezier_path((0.064, 2.557), [
        ((0.091, 2.564), (0.124, 2.601), (0.145, 2.655)),
        ((0.168, 2.726), (0.207, 2.769), (0.275, 2.804)),
        ((0.344, 2.837), (0.418, 2.864), (0.466, 2.961)),
    ], 5)
    cloud = bezier_path((0.103, 2.645), [
        ((0.156, 2.656), (0.148, 2.733), (0.169, 2.760)),
        ((0.179, 2.777), (0.201, 2.796), (0.227, 2.792)),
        ((0.268, 2.788), (0.278, 2.746), (0.248, 2.736)),
        ((0.226, 2.728), (0.211, 2.751), (0.231, 2.759)),
    ], 4)
    tendril = bezier_path((0.286, 2.813), [
        ((0.318, 2.835), (0.329, 2.887), (0.307, 2.898)),
        ((0.286, 2.913), (0.264, 2.891), (0.282, 2.880)),
    ], 4)

    for y in (-0.025, 0.025):
        for path, start, end in [(back, 0.026, 0.018),
                                 (cloud, 0.020, 0.006),
                                 (tendril, 0.014, 0.004)]:
            tube([(p.x, y, p.y) for p in path],
                 [start + (end - start) * i / (len(path) - 1)
                  for i in range(len(path))], WOOD, 8)
        outer = math.copysign(0.049, y)
        line = bezier_path((0.088, 2.927), [
            ((0.232, 2.937), (0.345, 2.993), (0.474, 2.990)),
            ((0.518, 2.989), (0.546, 2.979), (0.559, 3.012)),
        ], 6)
        tube([(p.x, outer, p.y) for p in line], 0.0028, GOLD)


def make_chain():
    for i in range(5):
        angle = math.radians(18 + 90 * i)
        z = 2.846 + 0.031 * i
        pts = []
        for j in range(16):
            t = TAU * j / 16
            d = 0.012 * math.cos(t)
            pts.append((CX + d * math.cos(angle), d * math.sin(angle),
                        z + 0.022 * math.sin(t)))
        tube(pts, 0.0034, GOLD, closed=True)


def hex_point(radius, angle, z):
    return (CX + radius * math.cos(angle), radius * math.sin(angle), z)


def make_roof():
    # Radius, height at the middle of a tile field, rise at the hip.
    courses = [
        (0.020, 2.777, 0.000), (0.041, 2.758, 0.003),
        (0.071, 2.717, 0.007), (0.113, 2.673, 0.014),
        (0.156, 2.646, 0.024), (0.198, 2.634, 0.036),
        (0.224, 2.631, 0.054), (0.224, 2.622, 0.054),
        (0.196, 2.624, 0.035), (0.151, 2.631, 0.014),
        (0.110, 2.649, 0.001),
    ]
    rows = []
    for radius, z, rise in courses:
        row = []
        for i in range(6):
            a, b = TAU * i / 6, TAU * (i + 1) / 6
            for j in range(6):
                u = j / 6
                x = (1 - u) * math.cos(a) + u * math.cos(b)
                y = (1 - u) * math.sin(a) + u * math.sin(b)
                row.append((CX + radius * x, radius * y, z + rise * (2*u - 1)**2))
        rows.append(row)
    skin(rows, WOOD)

    for i in range(6):
        a = TAU * i / 6
        tube([hex_point(r, a, z + lift + 0.002) for r, z, lift in courses[:7]],
             [0.005, 0.005, 0.006, 0.006, 0.006, 0.005, 0.004], WOOD, 8)
        x, y, z = hex_point(0.224, a, 2.683)
        turned(x, y, [
            (z - 0.006, 0.004), (z - 0.001, 0.008),
            (z + 0.005, 0.007), (z + 0.014, 0.002),
        ], 8, GOLD)
    turned(CX, 0, [
        (2.769, 0.027), (2.778, 0.032), (2.784, 0.031),
        (2.789, 0.018), (2.798, 0.015), (2.805, 0.022),
        (2.816, 0.023), (2.826, 0.016), (2.837, 0.008),
        (2.845, 0.004),
    ], 12, GOLD)


def make_lantern_body():
    turned(CX, 0, [
        (2.234, 0.122), (2.258, 0.136), (2.295, 0.144),
        (2.567, 0.144), (2.606, 0.136), (2.633, 0.121),
    ], 6, PAPER)

    for i in range(6):
        a = TAU * i / 6
        post = [(2.228, 0.135), (2.255, 0.147), (2.295, 0.150),
                (2.566, 0.150), (2.608, 0.146), (2.641, 0.133)]
        tube([hex_point(r, a, z) for z, r in post],
             [0.010, 0.010, 0.008, 0.008, 0.010, 0.010], WOOD, 8)

    for z, r, h in [(2.226, 0.144, 0.023), (2.282, 0.153, 0.010),
                    (2.568, 0.153, 0.010), (2.612, 0.148, 0.022)]:
        turned(CX, 0, [
            (z, r - 0.003), (z + 0.0025, r + 0.002),
            (z + h - 0.0025, r + 0.002), (z + h, r - 0.003),
        ], 6, WOOD)
        # Gild only the rim, leaving the paper visible inside each window.
        edge = [hex_point(r + 0.002, i * TAU / 6, z + h * 0.53)
                for i in range(6)]
        tube(edge, 0.0023, GOLD, closed=True)

    for i in range(6):
        a, b = TAU * i / 6, TAU * (i + 1) / 6
        p, q = Vector(hex_point(0.149, a, 0)), Vector(hex_point(0.149, b, 0))
        for origin, sign in [(2.247, 1), (2.615, -1)]:
            # Folded ruyi fret, mirrored across the upper and lower rails.
            pattern = [(0.02, 0.003), (0.18, 0.003), (0.18, 0.019),
                       (0.34, 0.019), (0.34, 0.011), (0.50, 0.035),
                       (0.66, 0.011), (0.66, 0.019), (0.82, 0.019),
                       (0.82, 0.003), (0.98, 0.003)]
            path = []
            for u, h in pattern:
                v = p.lerp(q, u)
                path.append((v.x, v.y, origin + sign * h))
            tube(path, 0.0030, GOLD, 4, False)

    turned(CX, 0, [
        (2.177, 0.021), (2.185, 0.042), (2.195, 0.071),
        (2.209, 0.105), (2.221, 0.133), (2.228, 0.145),
        (2.234, 0.142),
    ], 6, GOLD)
    petals(CX, 6, [
        (2.182, 0.035, 0.005, 0.005), (2.193, 0.063, 0.022, 0.008),
        (2.207, 0.090, 0.034, 0.009), (2.216, 0.108, 0.027, 0.008),
        (2.228, 0.125, 0.004, 0.004),
    ], GOLD, math.pi / 6)


def make_tassel():
    turned(CX, 0, [
        (2.117, 0.015), (2.127, 0.023), (2.138, 0.022),
        (2.151, 0.012), (2.162, 0.016), (2.173, 0.010),
        (2.184, 0.008),
    ], 12, WOOD, smooth=True)
    turned(CX, 0, [
        (2.119, 0.021), (2.122, 0.025), (2.128, 0.024),
        (2.131, 0.021),
    ], 12, GOLD)

    rows = []
    for z, r, lean, twist, wave in [
        (2.123, 0.017, 0.000, 0.00, 0.000),
        (2.106, 0.024, 0.001, 0.06, 0.000),
        (2.078, 0.025, 0.003, 0.15, 0.000),
        (2.037, 0.022, 0.008, 0.25, 0.000),
        (2.006, 0.024, 0.014, 0.32, 0.002),
        (1.983, 0.028, 0.019, 0.38, 0.007),
    ]:
        row = []
        for i in range(32):
            a = TAU * i / 32 + twist
            rr = r * (1.0 if i % 2 == 0 else 0.81)
            row.append((CX + lean + rr * math.cos(a), rr * math.sin(a),
                        z + wave * (0.55 * math.sin(3*a) + 0.45 * (i % 2))))
        rows.append(row)
    # The cut silk hem is uneven; triangulate its underside as a recessed fan.
    idx = [[vertex(p) for p in row] for row in rows]
    face(idx[0], WOOD)
    for a, b in zip(idx, idx[1:]):
        for i in range(32):
            j = (i + 1) % 32
            face((a[i], b[i], b[j], a[j]), WOOD, True)
    center = vertex((CX + 0.019, 0, 1.989))
    for i in range(32):
        face((idx[-1][(i + 1) % 32], idx[-1][i], center), WOOD)


def make_material(name, color, metallic, roughness):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    output = nodes.new('ShaderNodeOutputMaterial')
    shader = nodes.new('ShaderNodeBsdfPrincipled')
    shader.location.x = -300
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Metallic'].default_value = metallic
    shader.inputs['Roughness'].default_value = roughness
    mat.node_tree.links.new(shader.outputs['BSDF'], output.inputs['Surface'])
    if name == 'Mat_LanternPaper':
        shader.inputs['Emission Color'].default_value = (1.0, 0.48, 0.13, 1.0)
        shader.inputs['Emission Strength'].default_value = 0.85
        shader.inputs['Transmission Weight'].default_value = 0.17
        shader.inputs['Subsurface Weight'].default_value = 0.06
    elif name == 'Mat_LanternPillar':
        shader.inputs['Coat Weight'].default_value = 0.28
        shader.inputs['Coat Roughness'].default_value = 0.23
    return mat


def main():
    if bpy.context.object is not None and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    previous = bpy.data.objects.get(NAME)
    if previous is not None:
        old_mesh = previous.data if previous.type == 'MESH' else None
        bpy.data.objects.remove(previous, do_unlink=True)
        if old_mesh is not None and old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)

    make_plinth()
    make_column()
    make_cantilever()
    make_chain()
    make_roof()
    make_lantern_body()
    make_tassel()

    mesh = bpy.data.meshes.new(NAME)
    mesh.from_pydata(verts, [], faces)
    for mat in (
        make_material('Mat_LanternPillar', (0.385, 0.031, 0.015), 0.03, 0.34),
        make_material('Mat_LanternPaper', (0.98, 0.74, 0.41), 0.0, 0.73),
        make_material('Mat_LanternGold', (0.55, 0.30, 0.088), 0.77, 0.35),
    ):
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index', materials)
    mesh.polygons.foreach_set('use_smooth', smooth_faces)

    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()

    obj = bpy.data.objects.new(NAME, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    units = bpy.context.scene.unit_settings
    units.system = 'METRIC'
    units.scale_length = 1.0

    bpy.ops.object.mode_set(mode='EDIT')
    try:
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(
            angle_limit=math.radians(66), island_margin=0.003,
            correct_aspect=True, scale_to_bounds=False,
        )
    finally:
        bpy.ops.object.mode_set(mode='OBJECT')

    mesh.calc_loop_triangles()
    tris = len(mesh.loop_triangles)
    if not 4000 <= tris <= 50000:
        raise ValueError(f'Triangle budget exceeded or underfilled: {tris}')
    low, high = Vector(obj.bound_box[0]), Vector(obj.bound_box[6])
    for actual, target in zip(high - low, (1.05, 0.65, 3.10)):
        if abs(actual - target) > 0.005:
            raise ValueError(f'Unexpected bounds: {tuple(high - low)}')
    if abs(low.z) > 1e-6 or mesh.uv_layers.active is None:
        raise ValueError('Invalid ground contact or missing UV map')

    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    result = bpy.ops.export_scene.fbx(
        filepath=OUTPUT, use_selection=True, global_scale=1.0,
        apply_unit_scale=False, apply_scale_options='FBX_SCALE_NONE',
        axis_forward='-Y', axis_up='Z', mesh_smooth_type='FACE',
        use_mesh_modifiers=True, bake_space_transform=True,
        object_types={'MESH'}, use_triangles=True, bake_anim=False,
    )
    if 'FINISHED' not in result:
        raise RuntimeError(f'FBX export failed: {result}')


if __name__ == '__main__':
    main()

