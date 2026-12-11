import math
import os

import bpy
import bmesh
from mathutils import Vector


OUTPUT = r"C:\ProgramD\UEProject\finalwork\ArtAssets\FBX\SM_FinalAltar.fbx"
NAME = "SM_FinalAltar"
STONE, RED, GOLD = range(3)
TAU = math.tau


class Sculpture:
    def __init__(self):
        self.bm = bmesh.new()

    def ring(self, coordinates):
        return [self.bm.verts.new(p) for p in coordinates]

    def face(self, vertices, material, smooth=False):
        face = self.bm.faces.new(vertices)
        face.material_index = material
        face.smooth = smooth

    def bridge(self, a, b, material, smooth=False):
        for i in range(len(a)):
            j = (i + 1) % len(a)
            self.face((a[i], a[j], b[j], b[i]), material, smooth)

    def loft(self, sections, material, smooth=False):
        first = last = None
        for section in sections:
            ring = self.ring(section)
            if last is None:
                first = ring
            else:
                self.bridge(last, ring, material, smooth)
            last = ring
        self.face(first[::-1], material)
        self.face(last, material)

    def tier(self, profile, material, x=0.0, y=0.0):
        # Each course is specified by elevation, half-width, half-depth and corner cut.
        sections = []
        for z, a, b, c in profile:
            perimeter = (
                (-a + c, -b), (a - c, -b), (a, -b + c), (a, b - c),
                (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c),
            )
            sections.append([(x + u, y + v, z) for u, v in perimeter])
        self.loft(sections, material)

    def box(self, x, y, z0, z1, width, depth, material, cut=0.0):
        a, b = width / 2, depth / 2
        if cut:
            self.tier(((z0, a, b, cut), (z1, a, b, cut)), material, x, y)
        else:
            footprint = ((x - a, y - b), (x + a, y - b),
                         (x + a, y + b), (x - a, y + b))
            self.loft(([(u, v, z) for u, v in footprint] for z in (z0, z1)), material)

    def turned(self, x, y, profile, material, sides=20, smooth=True):
        circle = [(math.cos(i * TAU / sides), math.sin(i * TAU / sides))
                  for i in range(sides)]
        self.loft(([(x + r * c, y + r * s, z) for c, s in circle]
                   for z, r in profile), material, smooth)

    def tube(self, path, radii, plane_normal, material, sides=8):
        points = [Vector(p) for p in path]
        normal = Vector(plane_normal).normalized()
        sections = []
        for i, (p, r) in enumerate(zip(points, radii)):
            tangent = (points[min(i + 1, len(points) - 1)] -
                       points[max(i - 1, 0)]).normalized()
            across = tangent.cross(normal).normalized()
            sections.append([p + r * (normal * math.cos(j * TAU / sides) +
                                      across * math.sin(j * TAU / sides))
                             for j in range(sides)])
        self.loft(sections, material, True)


# Local facade coordinates: horizontal distance, distance out from the axis, elevation.
FACADES = ((1, 0, 0, -1), (-1, 0, 0, 1), (0, 1, 1, 0), (0, -1, -1, 0))


def facade_point(side, u, d, z):
    tx, ty, nx, ny = side
    return (tx * u + nx * d, ty * u + ny * d, z)


def facade_course(s, side, u, back, profile, material):
    sections = []
    for z, half_width, front in profile:
        sections.append([facade_point(side, u + du, d, z)
                         for du, d in ((-half_width, back), (half_width, back),
                                       (half_width, front), (-half_width, front))])
    s.loft(sections, material)


def pedestal(s):
    s.tier((
        (-.365, 1.574, .884, .058), (-.352, 1.600, .910, .064),
        (-.319, 1.600, .910, .064), (-.307, 1.587, .897, .059),
        (-.304, 1.554, .864, .052), (-.285, 1.554, .864, .052),
        (-.276, 1.566, .876, .054), (-.257, 1.566, .876, .054),
        (-.246, 1.543, .853, .047), (-.230, 1.525, .835, .046),
        (-.125, 1.470, .780, .041), (-.118, 1.486, .796, .043),
        (-.103, 1.486, .796, .043), (-.095, 1.454, .764, .039),
    ), STONE)
    s.tier((
        (-.096, 1.454, .764, .039), (-.089, 1.468, .778, .041),
        (-.076, 1.468, .778, .041), (-.068, 1.448, .758, .038),
        (.076, 1.448, .758, .038), (.084, 1.468, .778, .041),
        (.101, 1.468, .778, .041), (.108, 1.456, .766, .040),
    ), RED)
    s.tier((
        (.105, 1.456, .766, .040), (.111, 1.483, .793, .043),
        (.121, 1.483, .793, .043), (.125, 1.474, .784, .042),
        (.221, 1.532, .842, .047), (.231, 1.554, .864, .050),
        (.246, 1.554, .864, .050), (.251, 1.543, .853, .050),
    ), STONE)
    s.tier((
        (.249, 1.545, .855, .050), (.255, 1.567, .877, .053),
        (.273, 1.567, .877, .053), (.279, 1.548, .858, .051),
    ), RED)
    s.tier((
        (.277, 1.549, .859, .051), (.286, 1.588, .898, .057),
        (.293, 1.596, .906, .060), (.309, 1.596, .906, .060),
        (.316, 1.588, .898, .056),
    ), STONE)


def lotus_petal(s, side, u, half_width, start, end):
    z0, d0 = start
    z1, d1 = end

    def point(t, offset, relief):
        return facade_point(side, u + offset, d0 + (d1 - d0) * t + relief,
                            z0 + (z1 - z0) * t)

    root = s.bm.verts.new(point(0, 0, .002))
    tip = s.bm.verts.new(point(1, 0, .002))
    last = None
    for t, width, projection in ((.19, .73, .016), (.46, 1, .024), (.72, .65, .018)):
        w = width * half_width
        ring = s.ring((point(t, -w, .001), point(t, 0, projection),
                       point(t, w, .001), point(t, 0, -.005)))
        if last is None:
            for i in range(4):
                s.face((root, ring[i], ring[(i + 1) % 4]), STONE)
        else:
            s.bridge(last, ring, STONE)
        last = ring
    for i in range(4):
        s.face((last[i], tip, last[(i + 1) % 4]), STONE)


def fret(s, side, center, depth, points, width=.007):
    # Mitered rectangular bronze stock; a whole meander has no overlapping elbow faces.
    p = [Vector((center + x, z)) for x, z in points]
    tangents = [(b - a).normalized() for a, b in zip(p, p[1:])]
    normals = [Vector((-v.y, v.x)) for v in tangents]
    sections = []
    for i, v in enumerate(p):
        prev = normals[max(0, i - 1)]
        nxt = normals[min(i, len(normals) - 1)]
        bisector = (prev + nxt).normalized()
        delta = bisector * (.5 * width / bisector.dot(nxt))
        a, b = v - delta, v + delta
        sections.append((facade_point(side, a.x, depth, a.y),
                         facade_point(side, b.x, depth, b.y),
                         facade_point(side, b.x, depth + .004, b.y),
                         facade_point(side, a.x, depth + .004, a.y)))
    s.loft(sections, GOLD)


def waist(s):
    for k, side in enumerate(FACADES):
        long = k < 2
        depth = .758 if long else 1.448
        half = 1.387 if long else .697
        count = 7 if long else 3
        pitch = 2 * half / count
        for i in range(count + 1):
            u = -half + i * pitch
            facade_course(s, side, u, depth - .008, (
                (-.077, .027, depth + .026), (-.060, .027, depth + .026),
                (-.050, .017, depth + .018), (.055, .017, depth + .018),
                (.066, .028, depth + .027), (.082, .028, depth + .027),
            ), RED)
            facade_course(s, side, u, depth + .016, (
                (-.042, .004, depth + .021), (.048, .004, depth + .021),
            ), GOLD)
        for i in range(count):
            u = -half + (i + .5) * pitch
            w = pitch * .397
            facade_course(s, side, u, depth - .003, (
                (-.052, w, depth + .007), (.059, w, depth + .007),
            ), RED)
            if k == 0 and i == count // 2:
                # Imperial chase: a miniature bordered forme on the principal elevation.
                for z in (-.038, .047):
                    fret(s, side, u, depth + .006, [(-w * .91, z), (w * .91, z)])
                for j in range(5):
                    x = w * .87 * (j / 2 - 1)
                    fret(s, side, u, depth + .006, [(x, -.034), (x, .043)], .005)
                for j in range(4):
                    x = (j - 1.5) * w * .435
                    fret(s, side, u, depth + .006,
                         [(x - .013, -.018), (x - .013, .021),
                          (x + .013, .021), (x + .013, .002), (x, .002)], .006)
            else:
                motif = ((-.94, -.029), (-.94, .037), (-.32, .037),
                         (-.32, -.010), (-.67, -.010), (-.67, .012))
                for sign in (-1, 1):
                    fret(s, side, u, depth + .006,
                         [(sign * x * w, .005 + sign * z) for x, z in motif])
                fret(s, side, u, depth + .006,
                     [(-w * .20, -.025), (-w * .20, .022),
                      (w * .20, .022), (w * .20, -.025)])
        n = 22 if long else 12
        span = 2.825 if long else 1.450
        d = 0 if long else .690
        for j in range(n):
            u = ((j + .5) / n - .5) * span
            lotus_petal(s, side, u, span / n * .485,
                        (-.230, .835 + d), (-.125, .780 + d))
            lotus_petal(s, side, u, span / n * .485,
                        (.221, .842 + d), (.125, .784 + d))


def corner_post(s, x, y):
    s.tier((
        (.314, .090, .090, .014), (.322, .093, .093, .015),
        (.335, .093, .093, .015), (.340, .078, .078, .013),
        (.347, .078, .078, .013), (.354, .055, .055, .009),
        (.394, .048, .048, .009), (.400, .062, .062, .011),
        (.410, .062, .062, .011), (.415, .052, .052, .010),
    ), STONE, x, y)
    s.turned(x, y, ((.413, .039), (.420, .047), (.425, .047), (.430, .034)),
             GOLD, 16)
    # Eight chased sepals swell out of the collar and converge below the bud tip.
    sections = []
    for z, r, flute, lift in (
        (.427, .029, .002, .000), (.435, .043, .006, .001),
        (.448, .046, .008, .003), (.459, .037, .007, .004),
        (.469, .023, .004, .002), (.479, .009, .001, .001),
        (.485, .002, .000, .000),
    ):
        sections.append([
            (x + (r + flute * (i % 2)) * math.cos(i * TAU / 16),
             y + (r + flute * (i % 2)) * math.sin(i * TAU / 16),
             z + lift * (i % 2)) for i in range(16)
        ])
    s.loft(sections, GOLD)


def censer(s, x, y):
    s.tier((
        (.315, .107, .097, .018), (.321, .108, .098, .018),
        (.329, .101, .091, .017), (.333, .101, .091, .017),
    ), STONE, x, y)
    for i in range(3):
        a = -math.pi / 2 + TAU * i / 3
        c, sn = math.cos(a), math.sin(a)
        foot = [(x + c * d, y + sn * d, z)
                for d, z in ((.053, .332), (.054, .338), (.046, .348),
                             (.040, .358), (.046, .369))]
        s.tube(foot, (.009, .011, .007, .008, .012), (-sn, c, 0), GOLD)
    # The profile returns inside the lip and ends at the floor of the open bowl.
    s.turned(x, y, (
        (.357, .023), (.361, .044), (.370, .060), (.383, .071),
        (.395, .072), (.403, .066), (.408, .059), (.415, .061),
        (.417, .073), (.423, .073), (.425, .068), (.422, .058),
        (.411, .054), (.391, .058), (.378, .045), (.373, .021),
    ), GOLD, 20)
    for sign in (-1, 1):
        handle = [(x + sign * d, y, z) for d, z in (
            (.062, .393), (.077, .401), (.084, .420), (.084, .445),
            (.079, .451), (.064, .451), (.060, .445), (.060, .420),
        )]
        s.tube(handle, (.006,) * len(handle), (0, 1, 0), GOLD)


GLYPHS = (
    ("00000", "11111", "00000", "11111", "00000"),  # 二
    ("11111", "00100", "00100", "00100", "11111"),  # 工
    ("00100", "00100", "11111", "00100", "00100"),  # 十
    ("11111", "10001", "11111", "10001", "11111"),  # 日
    ("00100", "10101", "10101", "10101", "11111"),  # 山
    ("11111", "00100", "11111", "00100", "11111"),  # 王
    ("11111", "10101", "11111", "10101", "11111"),  # 田
    ("00100", "00100", "01110", "00100", "11111"),  # 土
)


def relief_stamp(s, x, y, z, pattern):
    # Shared vertices and perimeter walls turn adjacent strokes into a single relief.
    cells = {(i, 4 - j) for j, row in enumerate(pattern)
             for i, bit in enumerate(row) if bit == "1"}
    verts = {}

    def vertex(i, j, level):
        key = (i, j, level)
        if key not in verts:
            verts[key] = s.bm.verts.new((x + (i - 2.5) * .009,
                                        y + (j - 2.5) * .008, z + level * .003))
        return verts[key]

    for i, j in sorted(cells):
        corners = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
        low = [vertex(*p, 0) for p in corners]
        high = [vertex(*p, 1) for p in corners]
        s.face(low[::-1], GOLD)
        s.face(high, GOLD)
        for k, neighbor in enumerate(((i, j - 1), (i + 1, j), (i, j + 1), (i - 1, j))):
            if neighbor not in cells:
                n = (k + 1) % 4
                s.face((low[k], low[n], high[n], high[k]), GOLD)


def print_frame(s):
    # Low side stiles and sill frame a single uninterrupted central working stone.
    for x in (-1.295, 1.295):
        s.box(x, -.028, .315, .330, .042, 1.380, RED, .005)
        s.box(x, -.028, .329, .332, .007, 1.355, GOLD)
    s.box(0, -.745, .315, .326, 2.620, .039, RED, .008)
    s.box(0, -.745, .325, .328, 2.590, .006, GOLD)

    # Rear composing chase with two ranks of separately shouldered sorts.
    pitch, rows, columns = .230, (.578, .694), 8
    half = pitch * columns / 2
    s.box(0, .636, .315, .324, 2 * half + .046, .273, RED, .009)
    for y in (.513, .759):
        s.box(0, y, .323, .350, 2 * half + .044, .022, RED, .004)
        s.box(0, y, .349, .352, 2 * half + .026, .005, GOLD)
    s.box(0, .636, .323, .343, 2 * half, .008, GOLD)
    for j in range(columns + 1):
        x = -half + j * pitch
        s.box(x, .636, .323, .347, .012, .224, RED)
        s.box(x, .636, .346, .349, .004, .224, GOLD)
    for row, y in enumerate(rows):
        for col in range(columns):
            x = -half + (col + .5) * pitch
            top = .344 + .0015 * ((col + 2 * row) % 3)
            s.box(x, y, .323, top, .191, .092, RED, .006)
            relief_stamp(s, x, y, top - .0004, GLYPHS[(col + 3 * row) % len(GLYPHS)])


def material(name, color, metallic, roughness):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    tree = mat.node_tree
    shader = next((n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if shader is None:
        shader = tree.nodes.new('ShaderNodeBsdfPrincipled')
    output = next((n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL'
                   and n.is_active_output), None)
    if output is None:
        output = tree.nodes.new('ShaderNodeOutputMaterial')
    tree.links.new(shader.outputs['BSDF'], output.inputs['Surface'])
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Metallic'].default_value = metallic
    shader.inputs['Roughness'].default_value = roughness
    return mat


def main():
    if bpy.context.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    old = bpy.data.objects.get(NAME)
    if old is not None and not old.get('song_altar_generator'):
        raise RuntimeError(f'已有同名对象 {NAME}，请先重命名，以免覆盖。')

    s = Sculpture()
    try:
        pedestal(s)
        waist(s)
        print_frame(s)
        for x in (-1.423, 1.423):
            for y in (-.735, .735):
                corner_post(s, x, y)
        for x in (-1.137, 1.137):
            censer(s, x, .679)
        bmesh.ops.recalc_face_normals(s.bm, faces=list(s.bm.faces))
        mesh = bpy.data.meshes.new(NAME + '_Geometry')
        s.bm.to_mesh(mesh)
    finally:
        s.bm.free()

    mesh.update()
    mesh.calc_loop_triangles()
    triangles = len(mesh.loop_triangles)
    if not 5000 <= triangles <= 40000:
        bpy.data.meshes.remove(mesh)
        raise RuntimeError(f'三角面预算不符：{triangles}')

    if old is not None:
        old_mesh = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if isinstance(old_mesh, bpy.types.Mesh) and old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)

    obj = bpy.data.objects.new(NAME, mesh)
    obj['song_altar_generator'] = True
    bpy.context.scene.collection.objects.link(obj)
    for mat in (
        material('Mat_AltarStone', (.190, .252, .267), .03, .71),
        material('Mat_AltarRed', (.355, .026, .014), .04, .32),
        material('Mat_AltarGold', (.760, .435, .109), .86, .30),
    ):
        mesh.materials.append(mat)

    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.context.view_layer.update()
    for actual, target in zip(obj.dimensions, (3.20, 1.82, .85)):
        if abs(actual - target) > .001:
            raise RuntimeError(f'外廓尺寸不符：{tuple(obj.dimensions)}')

    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    try:
        result = bpy.ops.uv.smart_project(angle_limit=math.radians(62),
                                          island_margin=.002, scale_to_bounds=True)
        if 'FINISHED' not in result:
            raise RuntimeError('UV 展开失败。')
    finally:
        bpy.ops.object.mode_set(mode='OBJECT')
    if mesh.uv_layers.active is None:
        raise RuntimeError('缺少 UV 图层。')

    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    result = bpy.ops.export_scene.fbx(
        filepath=OUTPUT, use_selection=True, object_types={'MESH'},
        global_scale=1.0, apply_unit_scale=False, apply_scale_options='FBX_SCALE_NONE',
        axis_forward='-Y', axis_up='Z', mesh_smooth_type='FACE',
        use_mesh_modifiers=True, bake_space_transform=True, bake_anim=False,
    )
    if 'FINISHED' not in result:
        raise RuntimeError(f'FBX 导出失败：{OUTPUT}')
    print(f'{NAME}: {triangles} tris -> {OUTPUT}')


if __name__ == '__main__':
    main()

