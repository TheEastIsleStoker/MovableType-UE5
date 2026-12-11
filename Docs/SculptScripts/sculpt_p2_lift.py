import math
import os

import bpy
import bmesh
from mathutils import Vector


EXPORT_PATH = r'C:\ProgramD\UEProject\finalwork\ArtAssets\FBX\SM_LiftPlatform.fbx'
NAME = 'SM_LiftPlatform'
TOP = 0.140
STONE, GOLD = 0, 1

verts = []
faces = []
materials = []


def vertex(co):
    verts.append(co)
    return len(verts) - 1


def face(indices, material=STONE):
    faces.append(tuple(indices))
    materials.append(material)


def bridge(a, b, material=STONE):
    for i in range(len(a)):
        j = (i + 1) % len(a)
        face((a[i], a[j], b[j], b[i]), material)


def rotate(x, y, quarter):
    return ((x, y), (-y, x), (-x, -y), (y, -x))[quarter % 4]


def clipped_square(half, cut):
    c = half - cut
    return ((half, c), (c, half), (-c, half), (-half, c),
            (-half, -c), (-c, -half), (c, -half), (half, -c))


def mix(a, b, t):
    return a + (b - a) * t


def interpolate_edge(poly, i, t):
    x, y = poly[i]
    u, v = poly[(i + 1) % len(poly)]
    return mix(x, u, t), mix(y, v, t)


def build_plinth():
    # Cross section from the small ceiling-facing foot to the upper lip.
    # The deep setback between the two fine fillets houses the side fretwork.
    profile = (
        (0.850, 0.135, -0.160, STONE),
        (0.873, 0.141, -0.154, STONE),
        (0.885, 0.145, -0.146, STONE),
        (0.944, 0.150, -0.144, STONE),
        (0.958, 0.151, -0.135, STONE),
        (0.960, 0.151, -0.123, STONE),
        (1.012, 0.157, -0.118, STONE),
        (1.032, 0.158, -0.102, STONE),
        (1.124, 0.162, -0.081, STONE),
        (1.156, 0.163, -0.061, STONE),
        (1.156, 0.163, -0.052, STONE),
        (1.185, 0.168, -0.048, STONE),
        (1.197, 0.170, -0.036, STONE),
        (1.197, 0.170, -0.024, STONE),
        (1.188, 0.168, -0.018, STONE),
        (1.188, 0.168, -0.014, GOLD),
        (1.176, 0.166, -0.009, STONE),
        (1.176, 0.166,  0.069, STONE),
        (1.188, 0.168,  0.074, STONE),
        (1.188, 0.168,  0.078, GOLD),
        (1.200, 0.170,  0.084, STONE),
        (1.200, 0.170,  0.112, STONE),
    )
    previous = None
    for half, cut, z, material in profile:
        row = [vertex((x, y, z)) for x, y in clipped_square(half, cut)]
        if previous is None:
            face(reversed(row))
        else:
            bridge(previous, row, material)
        previous = row
    return previous


# All top bands share an edge partition. The closely spaced samples at each
# edge midpoint are the shoulders and floor of a genuine incised spoke.
STATIONS = (0.0, 0.125, 0.22, 0.25, 0.375, 0.484, 0.492,
            0.508, 0.516, 0.625, 0.75, 0.78, 0.875)
OCTAGON = tuple((math.cos(math.pi / 8 + i * math.pi / 4),
                 math.sin(math.pi / 8 + i * math.pi / 4)) for i in range(8))


def top_row(shape, size, z, cut=0.0, seat=0.0, groove=0.0):
    poly = clipped_square(size, cut) if shape == 'square' else OCTAGON
    row = []
    for i in range(8):
        for t in STATIONS:
            x, y = interpolate_edge(poly, i, t)
            if shape != 'square':
                scale = size / math.hypot(x, y) if shape == 'circle' else size
                x, y = x * scale, y * scale
            corner = i % 2 == 0 or t <= 0.22 or t >= 0.78
            depth = seat if corner else 0.0
            if t in (0.492, 0.508):
                depth += groove
            row.append(vertex((x, y, z - depth)))
    return row


def build_deck(shoulder):
    row = top_row('square', 1.184, TOP, cut=0.166, seat=0.009)
    n = len(STATIONS)
    for i in range(8):
        for k in range(n):
            a = i * n + k
            b = (a + 1) % len(row)
            face((shoulder[i], row[b], row[a]))
        face((shoulder[i], shoulder[(i + 1) % 8], row[((i + 1) % 8) * n]))

    def band(shape, size, z, material=STONE, **kwargs):
        nonlocal row
        inner = top_row(shape, size, z, **kwargs)
        bridge(row, inner, material)
        row = inner

    band('square', 0.942, TOP, cut=0.143, seat=0.009)
    band('square', 0.927, TOP, cut=0.142)

    # Cast octagonal seal frame: dark hairline, wide gold face, fine inner bead.
    band('octagon', 0.986, TOP)
    band('octagon', 0.981, 0.138)
    band('octagon', 0.976, TOP, GOLD)
    band('octagon', 0.945, TOP, GOLD)
    band('octagon', 0.940, 0.138, GOLD)
    band('octagon', 0.928, 0.138)
    band('octagon', 0.924, TOP, GOLD)
    band('octagon', 0.918, TOP, GOLD)
    band('octagon', 0.908, TOP, groove=0.0045)
    band('circle', 0.504, TOP, groove=0.0045)
    band('circle', 0.495, TOP)

    # Compass register and recessed seal bed. The seal rises out of its bed
    # without rising above the walking datum.
    band('circle', 0.488, TOP, GOLD)
    band('circle', 0.466, TOP)
    band('circle', 0.455, TOP, GOLD)
    band('circle', 0.448, 0.135, GOLD)
    band('circle', 0.428, 0.132)
    band('circle', 0.405, 0.132)
    band('circle', 0.392, 0.137)
    band('circle', 0.384, 0.138, GOLD)
    band('circle', 0.374, 0.138, GOLD)
    band('circle', 0.364, 0.137)
    center = vertex((0.0, 0.0, 0.137))
    for i, a in enumerate(row):
        face((a, row[(i + 1) % len(row)], center))


def ribbon(points, width, bottom, crown, place, bevel_width):
    # A closed, mitred casting with a narrow bevel on each exposed edge.
    path = [Vector(p) for p in points]
    normals = []
    for a, b in zip(path, path[1:]):
        d = (b - a).normalized()
        normals.append(Vector((-d.y, d.x)))
    half = width * 0.5
    shoulder = crown - min(bevel_width, (crown - bottom) * 0.45)
    section = ((-half, bottom), (half, bottom), (half, shoulder),
               (half - bevel_width, crown), (-half + bevel_width, crown),
               (-half, shoulder))
    previous = None
    for i, p in enumerate(path):
        if i == 0:
            miter = normals[0]
        elif i == len(path) - 1:
            miter = normals[-1]
        else:
            miter = normals[i - 1] + normals[i]
            miter /= miter.dot(normals[i])
        row = []
        for w, h in section:
            q = p + w * miter
            row.append(vertex(place(q.x, q.y, h)))
        if previous is None:
            face(reversed(row), GOLD)
        else:
            bridge(previous, row, GOLD)
        previous = row
    face(previous, GOLD)


def build_huiwen():
    # Paired inward turns create a double-key repeat in the recessed fascia.
    motif = ((-0.036, 0.027), (-0.057, 0.027), (-0.057, 0.046),
             (-0.018, 0.046), (-0.018, 0.009), (-0.077, 0.009),
             (-0.077, 0.059), (0.077, 0.059), (0.077, 0.009),
             (0.018, 0.009), (0.018, 0.046), (0.057, 0.046),
             (0.057, 0.027), (0.036, 0.027))
    for side in range(4):
        def place(u, v, h):
            x, y = rotate(u, -h, side)
            return x, y, v

        for k in range(8):
            offset = (k - 3.5) * 0.245
            ribbon([(u + offset, v) for u, v in motif], 0.008,
                   1.175, 1.183, place, 0.0014)


def build_lotus():
    # Rounded transverse sections describe each pendant petal. The lower
    # arris is visible from below; the back is let into the stone courses.
    sections = (
        (0.910, 0.012, -0.152, -0.139),
        (0.945, 0.036, -0.155, -0.132),
        (1.010, 0.062, -0.139, -0.108),
        (1.070, 0.080, -0.115, -0.082),
        (1.115, 0.069, -0.101, -0.070),
        (1.146, 0.036, -0.078, -0.056),
        (1.153, 0.010, -0.065, -0.053),
    )
    for side in range(4):
        for k in range(-2, 3):
            previous = None
            for radius, width, low, high in sections:
                row = []
                for j in range(8):
                    angle = math.tau * j / 8
                    u = k * 0.327 + width * math.sin(angle)
                    x, y = rotate(u, -radius, side)
                    z = mix(low, high, 0.5 - 0.5 * math.cos(angle))
                    row.append(vertex((x, y, z)))
                if previous is None:
                    face(reversed(row))
                else:
                    bridge(previous, row)
                previous = row
            face(previous)


def build_corners():
    outline = ((0.640, 1.145), (1.018, 1.145), (1.145, 1.018),
               (1.145, 0.640), (1.091, 0.695), (1.069, 0.803),
               (1.019, 0.849), (0.995, 0.949), (0.949, 0.995),
               (0.849, 1.019), (0.803, 1.069), (0.695, 1.091))
    scroll = ((0.707, 1.117), (0.755, 1.117), (0.792, 1.101),
              (0.823, 1.101), (0.851, 1.122), (0.880, 1.122),
              (0.901, 1.104), (0.901, 1.082), (0.884, 1.069),
              (0.865, 1.077), (0.865, 1.093), (0.877, 1.097))
    for corner in range(4):
        def place(u, v, h):
            x, y = rotate(u, v, corner)
            return x, y, h

        previous = None
        for scale, z, material in ((1.0, 0.130, STONE), (1.0, 0.133, STONE),
                                   (0.981, 0.135, GOLD), (0.949, 0.135, GOLD),
                                   (0.937, 0.136, STONE)):
            row = [vertex(place(mix(1.044, x, scale), mix(1.044, y, scale), z))
                   for x, y in outline]
            if previous is None:
                face(reversed(row))
            else:
                bridge(previous, row, material)
            previous = row
        face(previous)
        for path in (scroll, [(y, x) for x, y in scroll]):
            ribbon(path, 0.009, 0.1355, 0.139, place, 0.0015)

        previous = None
        for radius, z, material in ((0.074, 0.1355, GOLD), (0.074, 0.137, GOLD),
                                    (0.067, 0.138, GOLD), (0.052, 0.138, GOLD),
                                    (0.046, TOP, STONE)):
            row = [vertex(place(1.035 + radius * x, 1.035 + radius * y, z))
                   for x, y in OCTAGON]
            if previous is None:
                face(reversed(row), GOLD)
            else:
                bridge(previous, row, material)
            previous = row
        face(previous, STONE)


def build_seal():
    # Seal-script mountain sign with two opposed clouds and a ground stroke.
    paths = (
        ((-0.168, 0.087), (-0.168, -0.088), (0.168, -0.088), (0.168, 0.087)),
        ((0.0, -0.075), (0.0, 0.207)),
        ((-0.040, 0.137), (-0.113, 0.137), (-0.113, 0.197),
         (-0.193, 0.197), (-0.193, 0.147)),
        ((0.040, 0.137), (0.113, 0.137), (0.113, 0.197),
         (0.193, 0.197), (0.193, 0.147)),
        ((-0.174, -0.152), (-0.174, -0.201), (0.174, -0.201),
         (0.174, -0.152)),
    )
    for path in paths:
        ribbon(path, 0.023, 0.1365, TOP, lambda x, y, z: (x, y, z), 0.002)


def make_material(name, color, metallic, roughness):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    shader = nodes.new('ShaderNodeBsdfPrincipled')
    shader.inputs['Base Color'].default_value = (*color, 1.0)
    shader.inputs['Metallic'].default_value = metallic
    shader.inputs['Roughness'].default_value = roughness
    output = nodes.new('ShaderNodeOutputMaterial')
    mat.node_tree.links.new(shader.outputs['BSDF'], output.inputs['Surface'])
    return mat


def main():
    if bpy.context.object is not None and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    old = bpy.data.objects.get(NAME)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)

    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0

    build_deck(build_plinth())
    build_lotus()
    build_huiwen()
    build_corners()
    build_seal()

    mesh = bpy.data.meshes.new(NAME)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(make_material('Mat_LiftStone', (0.095, 0.169, 0.182), 0.0, 0.70))
    mesh.materials.append(make_material('Mat_LiftGold', (0.63, 0.355, 0.098), 0.84, 0.33))
    mesh.polygons.foreach_set('material_index', materials)
    mesh.update()

    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bmesh.ops.triangulate(bm, faces=list(bm.faces), quad_method='BEAUTY',
                              ngon_method='EAR_CLIP')
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()

    obj = bpy.data.objects.new(NAME, mesh)
    scene.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=0.0025,
                             correct_aspect=True, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode='OBJECT')

    mesh.calc_loop_triangles()
    tris = len(mesh.loop_triangles)
    if not 4000 <= tris <= 40000:
        raise ValueError(f'Triangle count outside budget: {tris}')
    bounds = tuple((min(p[i] for p in verts), max(p[i] for p in verts)) for i in range(3))
    for actual, target in zip(bounds, ((-1.2, 1.2), (-1.2, 1.2), (-0.16, TOP))):
        if any(abs(a - b) > 1e-6 for a, b in zip(actual, target)):
            raise ValueError(f'Unexpected platform bounds: {bounds}')

    os.makedirs(os.path.dirname(EXPORT_PATH), exist_ok=True)
    result = bpy.ops.export_scene.fbx(
        filepath=EXPORT_PATH, use_selection=True, global_scale=1.0,
        apply_unit_scale=False, apply_scale_options='FBX_SCALE_NONE',
        axis_forward='-Y', axis_up='Z', mesh_smooth_type='FACE',
        use_mesh_modifiers=True, bake_space_transform=True,
        object_types={'MESH'}, bake_anim=False,
    )
    if 'FINISHED' not in result:
        raise RuntimeError(f'FBX export did not finish: {result}')


if __name__ == '__main__':
    main()

