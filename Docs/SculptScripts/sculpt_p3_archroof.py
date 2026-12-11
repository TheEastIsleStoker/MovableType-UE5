import math
import os

import bpy
import bmesh
from mathutils import Vector


OUTPUT = r"C:\ProgramD\UEProject\finalwork\ArtAssets\FBX\SM_ArchRoof.fbx"
NAME = "SM_ArchRoof"
TILE, WOOD, GOLD = range(3)
EAVE_X, EAVE_Y = 0.976, 2.776
GABLE_Y, BREAK = 2.015, 0.46
TAU = 2.0 * math.pi

verts = []
faces = []
slots = []
smooth = []
bevel_edges = []


def vertex(co):
    verts.append(tuple(co))
    return len(verts) - 1


def face(indices, material, curved=False):
    faces.append(tuple(indices))
    slots.append(material)
    smooth.append(curved)


def bridge(a, b, material, curved=False):
    for i in range(len(a)):
        j = (i + 1) % len(a)
        face((a[i], a[j], b[j], b[i]), material, curved)


def solid_sections(sections, material, curved=False):
    rings = [[vertex(p) for p in section] for section in sections]
    face(reversed(rings[0]), material)
    for a, b in zip(rings, rings[1:]):
        bridge(a, b, material, curved)
    face(rings[-1], material)
    return rings


def box(x, y, z, dx, dy, dz, material=WOOD, soften=False):
    sections = [
        [(x + a * dx / 2, y + b * dy / 2, z + c * dz / 2)
         for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for c in (-1, 1)
    ]
    a, b = solid_sections(sections, material)
    if soften:
        for i in range(4):
            j = (i + 1) % 4
            bevel_edges.extend(((a[i], a[j]), (b[i], b[j]), (a[i], b[i])))


def lathe(origin, axis, profile, sides, material, curved=True):
    o = Vector(origin)
    d = Vector(axis).normalized()
    ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    u = d.cross(ref).normalized()
    v = d.cross(u)
    circle = [u * math.cos(TAU * i / sides) + v * math.sin(TAU * i / sides)
              for i in range(sides)]
    solid_sections([[o + d * h + c * r for c in circle] for h, r in profile],
                   material, curved)


def rod(a, b, radius, material, sides=6):
    delta = Vector(b) - Vector(a)
    lathe(a, delta, ((0, radius), (delta.length, radius)), sides, material)


def span(p):
    return GABLE_Y + (EAVE_Y - GABLE_Y) * max(0.0, (p - BREAK) / (1.0 - BREAK))


def roof_z(p, transverse):
    # The central bay has a convex-up section; corner lift develops only
    # towards the wing tips, leaving the central drip line almost level.
    t = min(1.0, max(0.0, (abs(transverse) - 0.66) / 0.34))
    return 0.583 + 0.642 * (1.0 - p) ** 1.72 + 0.174 * p ** 1.8 * t * t


def long_point(side, p, y):
    return Vector((side * EAVE_X * p, y, roof_z(p, y / span(p))))


def hip_point(side, p, x):
    return Vector((x, side * span(p), roof_z(p, x / (EAVE_X * p))))


def roof_shell():
    # Stitch all four pitches before thickening. Only free boundaries get
    # fascia: no doubled walls along the hips or down the main ridge.
    points, quads, lookup = [], [], {}
    boundary = {}

    def index(co):
        key = tuple(round(c, 7) for c in co)
        if key not in lookup:
            lookup[key] = len(points)
            points.append(co)
        return lookup[key]

    def grid(rows):
        rows = [[index(p) for p in row] for row in rows]
        for a, b in zip(rows, rows[1:]):
            for i in range(len(a) - 1):
                q = (a[i], b[i], b[i + 1], a[i + 1])
                quads.append(q)
                for j in range(4):
                    edge = tuple(sorted((q[j], q[(j + 1) % 4])))
                    if edge in boundary:
                        del boundary[edge]
                    else:
                        boundary[edge] = True

    upper = [0.0, 0.15, 0.31, BREAK]
    lower = [BREAK + (1 - BREAK) * i / 5 for i in range(6)]
    for side in (-1, 1):
        grid([[long_point(side, p, span(p) * i / 10) for i in range(-10, 11)]
              for p in upper[:-1] + lower])
        grid([[hip_point(side, p, EAVE_X * p * i / 6) for i in range(-6, 7)]
              for p in lower])

    # The hip head is a free edge below the vertical gable, not a ridge.
    top = [vertex(p) for p in points]
    bottom = [vertex((p.x, p.y, p.z - 0.034)) for p in points]
    for q in quads:
        face([top[i] for i in q], TILE)
        face([bottom[i] for i in reversed(q)], TILE)
    for a, b in boundary:
        face((top[a], top[b], bottom[b], bottom[a]), TILE)


def barrel(path, radius, material=TILE, drip=False):
    # A half-round cover tile with a buried flat sole. Frames follow the
    # local fall, so the antefix is perpendicular to its own tile course.
    sections = []
    up = Vector((0, 0, 1))
    for i, center in enumerate(path):
        d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        width = d.cross(up).normalized()
        normal = width.cross(d).normalized()
        sections.append([
            center + radius * (width * math.cos(math.pi * j / 5)
                               + normal * math.sin(math.pi * j / 5))
            for j in range(6)
        ])
    solid_sections(sections, material, True)
    if drip:
        center = path[-1] + normal * 0.003
        lathe(center, d, ((-0.005, radius * 1.09), (0.009, radius * 1.09),
                          (0.014, radius * 0.72)), 8, GOLD)


def tiled_pitches():
    for side in (-1, 1):
        for i in range(-19, 20):
            y = i * 0.142
            start = 0.0 if abs(y) <= GABLE_Y else (
                BREAK + (1 - BREAK) * (abs(y) - GABLE_Y) / (EAVE_Y - GABLE_Y)
            )
            steps = 5 if start == 0 else 3
            barrel([long_point(side, start + (1 - start) * j / steps, y)
                    for j in range(steps + 1)], 0.030, drip=True)

        for i in range(-6, 7):
            x = i * 0.146
            start = max(BREAK, abs(x) / EAVE_X)
            barrel([hip_point(side, start + (1 - start) * j / 3, x)
                    for j in range(4)], 0.029, drip=True)

        for sx in (-1, 1):
            hip = [hip_point(side, p, sx * EAVE_X * p)
                   for p in [BREAK + (1 - BREAK) * j / 6 for j in range(7)]]
            barrel(hip, 0.035)
            x, y, z = hip[-1]
            # Suspended wind bell with flared lip and visible tongue.
            rod((x, y, z - 0.025), (x, y, z - 0.067), 0.0035, GOLD)
            lathe((x, y, z - 0.068), (0, 0, -1),
                  ((0, 0.009), (0.013, 0.014), (0.035, 0.018),
                   (0.041, 0.023)), 10, GOLD)
            lathe((x, y, z - 0.109), (0, 0, -1),
                  ((0, 0.004), (0.010, 0.008), (0.015, 0.004)), 8, GOLD)


def gable(side):
    # Recessed timber tympanum with a straight sill below the bargeboards.
    base = roof_z(BREAK, 0) - 0.024
    ps = [-BREAK, -0.31, -0.15, 0, 0.15, 0.31, BREAK]
    outline = [(EAVE_X * p, roof_z(abs(p), 1) - 0.020) for p in ps]
    outline += [(EAVE_X * BREAK, base), (-EAVE_X * BREAK, base)]
    solid_sections([[(x, side * (GABLE_Y - inset), z) for x, z in outline]
                    for inset in (0.038, 0.010)], WOOD)
    box(0, side * GABLE_Y, base + 0.018, 0.905, 0.048, 0.036, WOOD)
    for p in (-0.30, -0.15, 0, 0.15, 0.30):
        top = roof_z(abs(p), 1) - 0.038
        box(EAVE_X * p, side * (GABLE_Y - 0.006), (base + top) / 2,
            0.021, 0.025, top - base, WOOD)
    for sx in (-1, 1):
        barrel([long_point(sx, p, side * GABLE_Y) for p in (0, 0.15, 0.31, BREAK)],
               0.029)


def dou(x, y, z, w, h):
    solid_sections([
        [(x + a * r, y + b * r, z + level * h)
         for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for level, r in ((0, w * 0.31), (0.62, w * 0.5), (1, w * 0.5))
    ], WOOD)


def gong(x, y, z, axis_x, length, width, height):
    # Stepped, rising shoulders rather than stacked rectangular corbels.
    profile = [(-1, 1), (1, 1), (1, 0.62), (0.76, 0.62), (0.63, 0.30),
               (0.43, 0.30), (0.28, 0), (-0.28, 0), (-0.43, 0.30),
               (-0.63, 0.30), (-0.76, 0.62), (-1, 0.62)]
    sections = []
    for s in (-width / 2, width / 2):
        sections.append([(x + (a * length / 2 if axis_x else s),
                          y + (s if axis_x else a * length / 2),
                          z + b * height) for a, b in profile])
    solid_sections(sections, WOOD)


def timberwork():
    for side in (-1, 1):
        x = side * 0.53
        box(x, 0, 0.066, 0.165, 4.47, 0.132, soften=True)
        for y in (-2.02, -1.01, 0, 1.01, 2.02):
            dou(x, y, 0.132, 0.157, 0.080)
            gong(x, y, 0.212, True, 0.432, 0.090, 0.101)
            for dx in (-0.161, 0.161):
                dou(x + dx, y, 0.313, 0.099, 0.052)
                gong(x + dx, y, 0.365, False, 0.345, 0.073, 0.086)
            for dy in (-0.131, 0.131):
                dou(side * 0.691, y + dy, 0.451, 0.090, 0.051)
                gong(side * 0.691, y + dy, 0.502, True, 0.350, 0.062, 0.068)
        box(side * 0.826, 0, 0.592, 0.080, 4.54, 0.054, soften=True)
        box(side * 0.369, 0, 0.511, 0.085, 4.42, 0.120, soften=True)
    for y in (-2.02, 0, 2.02):
        box(0, y, 0.087, 1.08, 0.125, 0.090)
        box(0, y, 0.592, 1.66, 0.098, 0.053)
    for side in (-1, 1):
        box(0, side * 2.02, 0.716, 0.133, 0.118, 0.203)
        box(0, side * 2.02, 0.826, 0.91, 0.10, 0.048)


def plaque():
    for y in (-0.32, 0.32):
        box(-0.665, y, 0.102, 0.210, 0.066, 0.060)
    box(-0.777, 0, 0.220, 0.056, 0.994, 0.312, soften=True)
    for z in (0.081, 0.359):
        box(-0.816, 0, z, 0.037, 1.025, 0.034, soften=True)
        box(-0.836, 0, z, 0.006, 0.989, 0.008, GOLD)
    for y in (-0.479, 0.479):
        box(-0.817, y, 0.220, 0.036, 0.034, 0.251, soften=True)
        box(-0.837, y, 0.220, 0.006, 0.007, 0.249, GOLD)

    # Raised seal-script-inspired 山門, legible without external CJK fonts.
    def stroke(cy, u, v, w, h):
        box(-0.809, cy - u, 0.218 + v, 0.009, w, h, GOLD)

    for u, v, w, h in ((0, 0.014, 0.014, 0.162),
                       (-0.075, -0.014, 0.014, 0.114),
                       (0.075, -0.014, 0.014, 0.114),
                       (0, -0.067, 0.162, 0.014)):
        stroke(0.151, u, v, w, h)
    for sign in (-1, 1):
        stroke(-0.151, sign * 0.077, 0, 0.013, 0.169)
        stroke(-0.151, sign * 0.019, 0.042, 0.012, 0.083)
        for v in (0.002, 0.041, 0.081):
            stroke(-0.151, sign * 0.048, v, 0.060, 0.010)
    stroke(-0.151, 0.064, -0.081, 0.035, 0.010)


def ridge():
    box(0, 0, 1.238, 0.097, 4.072, 0.062, GOLD, soften=True)
    lathe((0, -2.027, 1.268), (0, 1, 0),
          ((0, 0.038), (4.054, 0.038)), 12, GOLD)
    for side in (-1, 1):
        # Broad fish-dragon muzzle biting the ridge, narrowing into a
        # backswept tail with a hooked, bifid silhouette.
        contour = [
            (1.847, 1.264), (1.859, 1.299), (1.901, 1.306),
            (1.922, 1.340), (1.969, 1.354), (2.017, 1.342),
            (2.074, 1.352), (2.119, 1.385), (2.149, 1.429),
            (2.157, 1.450), (2.174, 1.427), (2.165, 1.393),
            (2.195, 1.411), (2.181, 1.369), (2.149, 1.338),
            (2.105, 1.309), (2.061, 1.270), (2.007, 1.248),
            (1.935, 1.249),
        ]

        def thickness(y):
            return 0.047 - 0.036 * min(1.0, max(0.0, (y - 1.97) / 0.20))

        solid_sections([[(sx * thickness(y), side * y, z) for y, z in contour]
                        for sx in (-1, 1)], GOLD)
        for sx in (-1, 1):
            lathe((sx * 0.046, side * 1.943, 1.313), (sx, 0, 0),
                  ((0, 0.017), (0.006, 0.014)), 10, GOLD)
            lathe((sx * 0.052, side * 1.943, 1.313), (sx, 0, 0),
                  ((0, 0.007), (0.003, 0.005)), 8, TILE)
            for offset in (0.0, 0.020):
                line = [(2.004 + offset, 1.277), (2.044 + offset, 1.303),
                        (2.079 + offset, 1.324), (2.112 + offset, 1.345)]
                points = [(sx * thickness(y), side * y, z) for y, z in line]
                for a, b in zip(points, points[1:]):
                    rod(a, b, 0.004, GOLD)


def material(name, color, metallic, roughness):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    return mat


def export():
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    old = bpy.data.objects.get(NAME)
    if old:
        old_mesh = old.data if old.type == 'MESH' else None
        bpy.data.objects.remove(old, do_unlink=True)
        if old_mesh and old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)

    mesh = bpy.data.meshes.new(NAME)
    mesh.from_pydata(verts, [], faces)
    for mat in (
        material("Mat_RoofTile", (0.049, 0.084, 0.113), 0.13, 0.32),
        material("Mat_RoofBeam", (0.390, 0.037, 0.018), 0.04, 0.34),
        material("Mat_RoofGold", (0.803, 0.444, 0.091), 0.82, 0.27),
    ):
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index', slots)
    mesh.polygons.foreach_set('use_smooth', smooth)

    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        edges = [bm.edges.get((bm.verts[a], bm.verts[b])) for a, b in bevel_edges]
        bmesh.ops.bevel(bm, geom=edges, offset=0.0025, segments=1,
                        affect='EDGES', clamp_overlap=True)
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()

    obj = bpy.data.objects.new(NAME, mesh)
    bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66),
                             island_margin=0.002, correct_aspect=True)
    bpy.ops.object.mode_set(mode='OBJECT')
    mesh.uv_layers.active.name = 'UV0'

    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    result = bpy.ops.export_scene.fbx(
        filepath=OUTPUT, use_selection=True, global_scale=1.0,
        apply_unit_scale=False, apply_scale_options='FBX_SCALE_NONE',
        axis_forward='-Y', axis_up='Z', mesh_smooth_type='FACE',
        use_mesh_modifiers=True, bake_space_transform=True,
        use_triangles=True, bake_anim=False,
    )
    if 'FINISHED' not in result:
        raise RuntimeError(f'FBX export failed: {result}')
    mesh.calc_loop_triangles()
    print(f'{NAME}: {len(mesh.loop_triangles):,} triangles; '
          f'{tuple(round(d, 3) for d in obj.dimensions)} m; {OUTPUT}')


if __name__ == '__main__':
    roof_shell()
    tiled_pitches()
    for end in (-1, 1):
        gable(end)
    timberwork()
    plaque()
    ridge()
    export()

