import math
import os

import bpy
import bmesh
from mathutils import Vector


FBX_PATH = r"C:\ProgramD\UEProject\finalwork\ArtAssets\FBX\SM_PrintSlot.fbx"
NAME = 'SM_PrintSlot'
WOOD, BRASS, STONE = range(3)
TAU = math.tau


def material(name, color, metallic, roughness):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.metallic = metallic
    mat.roughness = roughness
    mat.use_nodes = True
    shader = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value = (*color, 1.0)
    shader.inputs['Metallic'].default_value = metallic
    shader.inputs['Roughness'].default_value = roughness
    return mat


def clipped_rect(cx, cy, hx, hy, clip, z):
    return [
        (cx + x, cy + y, z)
        for x, y in (
            (-hx + clip, -hy), (hx - clip, -hy),
            (hx, -hy + clip), (hx, hy - clip),
            (hx - clip, hy), (-hx + clip, hy),
            (-hx, hy - clip), (-hx, -hy + clip),
        )
    ]


def side(k, u, v, z):
    if k == 0:
        return (u, v, z)
    if k == 1:
        return (-v, u, z)
    if k == 2:
        return (-u, -v, z)
    return (v, -u, z)


def spline(start, segments):
    points = [start]
    for a, b, end, steps in segments:
        x, y = points[-1]
        for i in range(1, steps + 1):
            t = i / steps
            s = 1.0 - t
            points.append((
                s**3 * x + 3*s*s*t*a[0] + 3*s*t*t*b[0] + t**3*end[0],
                s**3 * y + 3*s*s*t*a[1] + 3*s*t*t*b[1] + t**3*end[1],
            ))
    return points


class Workshop:
    def __init__(self):
        self.bm = bmesh.new()

    def loft(self, rings, slot, smooth=False, bevel=0.0):
        bm = self.bm
        rows = [[bm.verts.new(p) for p in ring] for ring in rings]
        faces = []

        def face(verts, rounded=False):
            f = bm.faces.new(verts)
            f.material_index = slot
            f.smooth = rounded
            faces.append(f)

        face(rows[0][::-1])
        for lo, hi in zip(rows, rows[1:]):
            for j in range(len(lo)):
                n = (j + 1) % len(lo)
                face((lo[j], lo[n], hi[n], hi[j]), smooth)
        face(rows[-1])

        if bevel:
            bmesh.ops.recalc_face_normals(bm, faces=faces)
            edges = {e for f in faces for e in f.edges}
            bmesh.ops.bevel(
                bm, geom=list(edges), offset=bevel, segments=1,
                affect='EDGES', clamp_overlap=True, material=slot,
            )

    def relief(self, path, k, depth, radius, projection, slot, sides=6):
        rings = []
        for i, (u, z) in enumerate(path):
            p = path[max(0, i - 1)]
            q = path[min(len(path) - 1, i + 1)]
            du, dz = q[0] - p[0], q[1] - p[1]
            length = math.hypot(du, dz)
            ring = []
            for j in range(sides):
                a = TAU * j / sides
                d = radius * math.cos(a) / length
                ring.append(side(
                    k, u - dz*d, depth + projection*math.sin(a), z + du*d,
                ))
            rings.append(ring)
        self.loft(rings, slot, smooth=True)

    def turning(self, profile, transform, slot, count):
        circle = [
            (math.cos(TAU*j/count), math.sin(TAU*j/count)) for j in range(count)
        ]
        self.loft([
            [transform(h, r*c, r*s) for c, s in circle] for h, r in profile
        ], slot, smooth=True)


def tabletop(w):
    # One continuous writing field, with its own unbroken planar top face.
    w.loft([
        clipped_rect(0, 0, half, half, cut, z)
        for z, half, cut in (
            (0.335, 0.484, 0.009), (0.339, 0.496, 0.009),
            (0.345, 0.498, 0.009), (0.349, 0.494, 0.009),
            (0.351, 0.483, 0.008), (0.356, 0.478, 0.008),
            (0.375, 0.478, 0.008), (0.378, 0.482, 0.008),
            (0.380, 0.492, 0.008), (0.385, 0.494, 0.008),
            (0.389, 0.491, 0.008), (0.393, 0.510, 0.007),
            (0.401, 0.521, 0.006), (0.406, 0.527, 0.004),
            (0.414, 0.529, 0.003), (0.418, 0.526, 0.003),
            (0.421, 0.523, 0.003), (0.426, 0.528, 0.002),
            (0.442, 0.528, 0.002),
        )
    ], WOOD)

    def square(h, z):
        return [(-h, -h, z), (h, -h, z), (h, h, z), (-h, h, z)]

    w.loft([square(0.4075, 0.442), square(0.4075, 0.4493),
            square(0.4068, 0.450)], WOOD)

    for k in range(4):
        rings = []
        for z, inner, outer, seam in (
            (0.4420, 0.4080, 0.5280, 0.00025),
            (0.4440, 0.4080, 0.5300, 0.00025),
            (0.4487, 0.4080, 0.5300, 0.00025),
            (0.4500, 0.4090, 0.5286, 0.00065),
        ):
            rings.append([
                side(k, u, v, z) for u, v in (
                    (-inner + seam, inner), (inner - seam, inner),
                    (outer - seam, outer), (-outer + seam, outer),
                )
            ])
        w.loft(rings, WOOD)

    # Raised book-scroll lips. The return under the nose is cut into the
    # section, not painted onto the surface. The crown establishes Z = 0.500.
    section = spline((0.496, 0.449), [
        ((0.504, 0.453), (0.509, 0.468), (0.509, 0.481), 4),
        ((0.509, 0.493), (0.513, 0.500), (0.520, 0.500), 4),
        ((0.527, 0.500), (0.530, 0.494), (0.530, 0.487), 4),
        ((0.530, 0.480), (0.526, 0.476), (0.522, 0.477), 3),
        ((0.518, 0.477), (0.519, 0.483), (0.521, 0.484), 3),
    ])
    section += [(0.517, 0.484), (0.517, 0.471), (0.526, 0.449)]
    for sign in (-1, 1):
        w.loft([
            [(sign*x, y, z) for x, z in section] for y in (-0.442, 0.442)
        ], WOOD)

    # Flush-backed ruyi corner mounts with a scalloped inward silhouette.
    mount = [
        (0.451, 0.506), (0.506, 0.506), (0.506, 0.451),
        (0.501, 0.447), (0.495, 0.451), (0.495, 0.461),
        (0.489, 0.466), (0.492, 0.473), (0.486, 0.478),
        (0.481, 0.477), (0.477, 0.481), (0.478, 0.486),
        (0.473, 0.492), (0.466, 0.489), (0.461, 0.495),
        (0.451, 0.495), (0.447, 0.501),
    ]
    for sx in (-1, 1):
        for sy in (-1, 1):
            w.loft([
                [(sx*x, sy*y, z) for x, y in mount] for z in (0.450, 0.452)
            ], BRASS, bevel=0.00045)
            w.turning(
                [(0.452, 0.0040), (0.4532, 0.0038), (0.454, 0.0023)],
                lambda z, x, y: (sx*0.498 + x, sy*0.498 + y, z), BRASS, 12,
            )


def undercarriage(w):
    for sx in (-1, 1):
        for sy in (-1, 1):
            def leg_rings(profile):
                return [
                    clipped_rect(sx*c, sy*c, h, h, clip, z)
                    for z, c, h, clip in profile
                ]

            w.loft(leg_rings([
                (-0.450, 0.447, 0.030, 0.005),
                (-0.447, 0.447, 0.033, 0.006),
                (-0.438, 0.448, 0.034, 0.006),
                (-0.433, 0.449, 0.033, 0.005),
                (-0.431, 0.449, 0.032, 0.005),
            ]), BRASS)
            w.loft(leg_rings([
                (-0.431, 0.449, 0.032, 0.005),
                (-0.420, 0.450, 0.033, 0.005),
                (-0.407, 0.455, 0.028, 0.005),
                (-0.395, 0.459, 0.021, 0.004),
                (-0.383, 0.460, 0.019, 0.003),
                (-0.363, 0.458, 0.020, 0.003),
                (-0.310, 0.453, 0.021, 0.003),
                (-0.160, 0.449, 0.022, 0.003),
                (0.110, 0.447, 0.025, 0.0035),
                (0.295, 0.447, 0.029, 0.004),
                (0.340, 0.447, 0.031, 0.004),
                (0.346, 0.447, 0.030, 0.004),
            ]), WOOD)

    half = spline((0.0, 0.290), [
        ((0.072, 0.290), (0.158, 0.300), (0.218, 0.298), 4),
        ((0.255, 0.297), (0.265, 0.270), (0.294, 0.272), 4),
        ((0.310, 0.273), (0.311, 0.286), (0.327, 0.282), 4),
        ((0.351, 0.278), (0.345, 0.251), (0.367, 0.248), 4),
        ((0.389, 0.247), (0.393, 0.222), (0.407, 0.207), 4),
        ((0.413, 0.200), (0.420, 0.199), (0.428, 0.200), 2),
    ])
    hem = [(-u, z) for u, z in half[:0:-1]] + half
    apron = hem + [(0.428, 0.339), (-0.428, 0.339)]
    tendril = spline((0.417, 0.227), [
        ((0.408, 0.248), (0.399, 0.272), (0.379, 0.278), 4),
        ((0.353, 0.284), (0.344, 0.314), (0.365, 0.319), 5),
        ((0.382, 0.323), (0.389, 0.302), (0.377, 0.299), 5),
        ((0.370, 0.296), (0.365, 0.303), (0.371, 0.307), 3),
    ])
    shoulder = spline((0.0, -0.160), [
        ((0.085, -0.160), (0.217, -0.160), (0.269, -0.161), 2),
        ((0.309, -0.161), (0.311, -0.198), (0.352, -0.199), 5),
        ((0.388, -0.200), (0.412, -0.199), (0.445, -0.199), 2),
    ])
    arch = [(-u, z) for u, z in shoulder[:0:-1]] + shoulder
    rail = arch + [(u, z - 0.024) for u, z in reversed(arch)]

    for k in range(4):
        w.loft([
            [side(k, u, v, z) for u, z in apron] for v in (0.438, 0.462)
        ], WOOD)
        w.relief([(u, z + 0.006) for u, z in hem],
                 k, 0.4618, 0.0035, 0.0028, WOOD)
        for sign in (-1, 1):
            w.relief([(sign*u, z) for u, z in tendril],
                     k, 0.4618, 0.0034, 0.0031, WOOD)
        w.loft([
            [side(k, u, v, z) for u, z in rail] for v in (0.439, 0.458)
        ], WOOD, bevel=0.0016)


def rollers(w):
    # Separate journals leave room beyond both ends for the scholar's tools.
    for sx in (-1, 1):
        cx = sx * 0.450

        def axis(h, a, b):
            return (cx + a, h, 0.474 + b)

        barrel = [
            (-0.246, 0.009), (-0.238, 0.010), (-0.234, 0.015),
            (-0.230, 0.017), (-0.225, 0.017), (-0.221, 0.014),
            (-0.215, 0.014), (-0.209, 0.0165), (-0.198, 0.018),
            (0.198, 0.018), (0.209, 0.0165), (0.215, 0.014),
            (0.221, 0.014), (0.225, 0.017), (0.230, 0.017),
            (0.234, 0.015), (0.238, 0.010), (0.246, 0.009),
        ]
        w.turning(barrel, axis, WOOD, 24)
        for end in (-1, 1):
            knob = [
                (0.245, 0.010), (0.248, 0.013), (0.251, 0.013),
                (0.253, 0.010), (0.257, 0.009), (0.260, 0.013),
                (0.264, 0.014), (0.268, 0.011), (0.270, 0.006),
            ]
            w.turning([(end*h, r) for h, r in knob], axis, BRASS, 20)
            w.turning([(end*h, r) for h, r in (
                (0.201, 0.0178), (0.202, 0.0183),
                (0.206, 0.0178), (0.207, 0.0172),
            )], axis, BRASS, 24)

            # A concave bearing cradles the neck without covering the spindle.
            bearing = [
                (-0.017, 0.450), (0.017, 0.450), (0.016, 0.454),
                (0.012, 0.458), (0.012, 0.471), (0.009, 0.470),
                (0.006, 0.466), (0, 0.464), (-0.006, 0.466),
                (-0.009, 0.470), (-0.012, 0.471), (-0.012, 0.458),
                (-0.016, 0.454),
            ]
            w.loft([
                [(cx + x, end*h, z) for x, z in bearing]
                for h in (0.238, 0.245)
            ], BRASS, bevel=0.0006)


def scholar_tools(w):
    # A closed stone with the surface turned back into a hollow. The pool is
    # offset toward the head; the longer shallow slope is the grinding bed.
    circle = [(math.cos(TAU*i/32), math.sin(TAU*i/32)) for i in range(32)]
    rings = []
    for z, rx, ry, dy in (
        (0.450, 0.0230, 0.050, 0.000),
        (0.452, 0.0260, 0.054, 0.000),
        (0.459, 0.0270, 0.055, 0.000),
        (0.464, 0.0270, 0.055, 0.000),
        (0.467, 0.0257, 0.053, 0.000),
        (0.468, 0.0235, 0.050, 0.000),
        (0.466, 0.0215, 0.046, 0.001),
        (0.464, 0.0202, 0.043, 0.002),
        (0.461, 0.0182, 0.032, 0.010),
        (0.455, 0.0148, 0.018, 0.019),
        (0.454, 0.0125, 0.015, 0.019),
    ):
        rings.append([
            (0.430 + rx*c*(1 + 0.075*s), 0.360 + dy + ry*s, z)
            for c, s in circle
        ])
    w.loft(rings, STONE, smooth=True)

    # Faceted ink cake with three pressed transverse maker's marks.
    w.loft([
        clipped_rect(0.475, 0.360, hx, hy, cut, z)
        for z, hx, hy, cut in (
            (0.450, 0.0060, 0.0370, 0.0012),
            (0.451, 0.0070, 0.0380, 0.0015),
            (0.459, 0.0070, 0.0380, 0.0015),
            (0.461, 0.0058, 0.0368, 0.0014),
        )
    ], STONE)
    for y, span in ((0.371, 0.0035), (0.375, 0.0025), (0.379, 0.0035)):
        w.loft([
            clipped_rect(0.475, y, span, 0.00065, 0.0003, z)
            for z in (0.461, 0.46165)
        ], STONE)

    # Lidded bronze paste box: foot ring, belly, dark lid seam and pearl knob.
    def box_axis(z, x, y):
        return (-0.430 + x, 0.360 + y, z)

    w.turning([
        (0.4500, 0.0185), (0.4510, 0.0205), (0.4530, 0.0205),
        (0.4540, 0.0185), (0.4560, 0.0220), (0.4590, 0.0260),
        (0.4630, 0.0270), (0.4650, 0.0268), (0.4660, 0.0252),
    ], box_axis, BRASS, 32)
    w.turning([
        (0.4660, 0.0252), (0.4670, 0.0274), (0.4690, 0.0274),
        (0.4700, 0.0262), (0.4710, 0.0257), (0.4723, 0.0260),
        (0.4735, 0.0240), (0.4740, 0.0218), (0.4770, 0.0170),
        (0.4785, 0.0090), (0.4790, 0.0050), (0.4810, 0.0038),
        (0.4830, 0.0050), (0.4850, 0.0030),
    ], box_axis, BRASS, 32)

    # Three mountain peaks and two brush saddles, in a narrow bronze casting.
    peaks = spline((-0.043, 0.455), [
        ((-0.038, 0.456), (-0.035, 0.477), (-0.028, 0.479), 4),
        ((-0.024, 0.481), (-0.022, 0.464), (-0.016, 0.464), 4),
        ((-0.009, 0.464), (-0.006, 0.490), (0.000, 0.493), 5),
        ((0.005, 0.494), (0.009, 0.467), (0.015, 0.466), 5),
        ((0.021, 0.465), (0.024, 0.480), (0.029, 0.482), 4),
        ((0.034, 0.483), (0.036, 0.461), (0.043, 0.455), 4),
    ])
    outline = peaks + [(0.040, 0.453), (-0.040, 0.453)]
    w.loft([
        [(0.430 + x, -0.340 + u, z) for u, z in outline]
        for x in (-0.005, 0.005)
    ], BRASS, bevel=0.0010)
    w.loft([
        clipped_rect(0.430, -0.340, hx, hy, 0.004, z)
        for z, hx, hy in (
            (0.450, 0.010, 0.042), (0.451, 0.011, 0.044),
            (0.453, 0.011, 0.044), (0.455, 0.008, 0.041),
        )
    ], BRASS)


def validate(mesh):
    mesh.calc_loop_triangles()
    count = len(mesh.loop_triangles)
    if not 5000 <= count <= 40000:
        raise ValueError(f'Triangle budget exceeded or underfilled: {count}')

    for axis, target in enumerate(((-0.530, 0.530), (-0.530, 0.530),
                                   (-0.450, 0.500))):
        values = [v.co[axis] for v in mesh.vertices]
        actual = (min(values), max(values))
        if any(abs(a - b) > 0.00001 for a, b in zip(actual, target)):
            raise ValueError(f'Unexpected bounds on axis {axis}: {actual}')

    # Test the whole projected triangle, not just its individual vertices.
    for tri in mesh.loop_triangles:
        coords = [mesh.vertices[i].co for i in tri.vertices]
        if max(p.z for p in coords) <= 0.450001:
            continue
        if not any(
            all(sign*p[axis] > 0.400 for p in coords)
            for sign in (-1, 1) for axis in (0, 1)
        ):
            raise ValueError('Raised geometry enters the paper clearance zone')
    return count


def main():
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    old = bpy.data.objects.get(NAME)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)

    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    mesh = bpy.data.meshes.new(NAME)
    for mat in (
        material('Mat_DeskWood', (0.115, 0.034, 0.016), 0.0, 0.33),
        material('Mat_BrassTrim', (0.385, 0.210, 0.078), 0.82, 0.34),
        material('Mat_InkStone', (0.039, 0.033, 0.046), 0.06, 0.43),
    ):
        mesh.materials.append(mat)

    w = Workshop()
    try:
        tabletop(w)
        undercarriage(w)
        rollers(w)
        scholar_tools(w)
        bmesh.ops.recalc_face_normals(w.bm, faces=list(w.bm.faces))
        w.bm.normal_update()
        for e in w.bm.edges:
            if e.is_manifold and e.calc_face_angle() > math.radians(38):
                e.smooth = False
        w.bm.to_mesh(mesh)
    finally:
        w.bm.free()
    mesh.update()
    count = validate(mesh)

    obj = bpy.data.objects.new(NAME, mesh)
    scene.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(
        angle_limit=math.radians(66), island_margin=0.002,
        correct_aspect=True, scale_to_bounds=True,
    )
    bpy.ops.object.mode_set(mode='OBJECT')

    os.makedirs(os.path.dirname(FBX_PATH), exist_ok=True)
    result = bpy.ops.export_scene.fbx(
        filepath=FBX_PATH,
        use_selection=True,
        object_types={'MESH'},
        global_scale=1.0,
        apply_unit_scale=False,
        apply_scale_options='FBX_SCALE_NONE',
        axis_forward='-Y',
        axis_up='Z',
        mesh_smooth_type='FACE',
        use_mesh_modifiers=True,
        bake_space_transform=True,
        bake_anim=False,
    )
    if 'FINISHED' not in result:
        raise RuntimeError(f'FBX export failed: {result}')
    print(f'{NAME}: {count:,} triangles exported to {FBX_PATH}')


if __name__ == '__main__':
    main()

