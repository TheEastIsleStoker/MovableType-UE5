import math
import os

import bpy
import bmesh
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


EXPORT_PATH = r'C:\ProgramD\UEProject\finalwork\ArtAssets\FBX\SM_TypeBlock.fbx'
OBJECT_NAME = 'SM_TypeBlock'
PLATE_WIDTH = 0.35
TOP_Z = 0.124
WOOD, GLYPH, BRASS = range(3)


def make_material(name, color, metallic, roughness):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.metallic = metallic
    mat.roughness = roughness
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    output = nodes.new('ShaderNodeOutputMaterial')
    output.location = (660, 40)
    shader = nodes.new('ShaderNodeBsdfPrincipled')
    shader.location = (360, 40)
    shader.inputs['Base Color'].default_value = (*color, 1.0)
    shader.inputs['Metallic'].default_value = metallic
    shader.inputs['Roughness'].default_value = roughness
    mat.node_tree.links.new(shader.outputs['BSDF'], output.inputs['Surface'])
    return mat, shader


def make_materials():
    wood, shader = make_material('Mat_WoodBody', (0.105, 0.043, 0.021), 0.0, 0.37)
    nodes = wood.node_tree.nodes
    link = wood.node_tree.links.new

    coords = nodes.new('ShaderNodeTexCoord')
    coords.location = (-840, 80)
    stretch = nodes.new('ShaderNodeVectorMath')
    stretch.operation = 'MULTIPLY'
    stretch.location = (-640, 80)
    stretch.inputs[1].default_value = (78.0, 83.0, 4.5)
    link(coords.outputs['Object'], stretch.inputs[0])

    grain = nodes.new('ShaderNodeTexNoise')
    grain.location = (-430, 80)
    grain.inputs['Scale'].default_value = 2.6
    grain.inputs['Detail'].default_value = 2.2
    grain.inputs['Roughness'].default_value = 0.58
    grain.inputs['Distortion'].default_value = 0.28
    link(stretch.outputs['Vector'], grain.inputs['Vector'])

    stain = nodes.new('ShaderNodeValToRGB')
    stain.location = (-160, 160)
    dark, light = stain.color_ramp.elements
    dark.position = 0.24
    dark.color = (0.044, 0.015, 0.008, 1.0)
    light.position = 0.76
    light.color = (0.154, 0.066, 0.029, 1.0)
    link(grain.outputs['Fac'], stain.inputs['Fac'])
    link(stain.outputs['Color'], shader.inputs['Base Color'])

    pores = nodes.new('ShaderNodeBump')
    pores.location = (80, -150)
    pores.inputs['Strength'].default_value = 0.13
    pores.inputs['Distance'].default_value = 0.00018
    link(grain.outputs['Fac'], pores.inputs['Height'])
    link(pores.outputs['Normal'], shader.inputs['Normal'])

    glyph, _ = make_material('Mat_GlyphFace', (0.165, 0.077, 0.036), 0.0, 0.43)
    brass, _ = make_material('Mat_BrassAccent', (0.32, 0.194, 0.072), 0.79, 0.36)
    return wood, glyph, brass


class Surface:
    def __init__(self):
        self.verts = []
        self.faces = []
        self.materials = []
        self.lookup = {}

    def vertex(self, xyz):
        key = tuple(round(v, 9) for v in xyz)
        index = self.lookup.get(key)
        if index is None:
            index = len(self.verts)
            self.lookup[key] = index
            self.verts.append(key)
        return index

    def face(self, points, material):
        ids = tuple(dict.fromkeys(self.vertex(p) for p in points))
        if len(ids) >= 3:
            self.faces.append(ids)
            self.materials.append(material)

    def bridge(self, a, b, material):
        for i in range(len(a)):
            j = (i + 1) % len(a)
            self.face((a[i], a[j], b[j], b[i]), material)

    def field(self, outline, holes, project, material):
        # CDT preserves the exact rim edges: relief and substrate share vertices.
        points = []
        loops = []
        for ring in [outline, *holes]:
            start = len(points)
            points.extend(ring)
            loops.append(list(range(start, len(points))))
        verts, _, faces, sources, _, regions = delaunay_2d_cdt(
            [Vector(p) for p in points], [], loops, 0, 1.0e-8, True
        )
        mapped = [
            project(*(points[src[0]] if src else uv))
            for uv, src in zip(verts, sources)
        ]
        for face, region in zip(faces, regions):
            if len(region) == 1 and region[0] == 0:
                self.face([mapped[i] for i in face], material)


def rotate(side, x, y, z):
    if side == 0:
        return x, y, z
    if side == 1:
        return -y, x, z
    if side == 2:
        return -x, -y, z
    return y, -x, z


def clipped_rect(x, z, half_x, half_z, cut_x, cut_z):
    return [
        (x + u, z + v) for u, v in (
            (-half_x + cut_x, -half_z), (half_x - cut_x, -half_z),
            (half_x, -half_z + cut_z), (half_x, half_z - cut_z),
            (half_x - cut_x, half_z), (-half_x + cut_x, half_z),
            (-half_x, half_z - cut_z), (-half_x, -half_z + cut_z),
        )
    ]


def scaled(ring, x, z, sx, sz):
    return [(x + (u - x) * sx, z + (v - z) * sz) for u, v in ring]


def ribbon(path, half_width):
    left, right = [], []
    directions = []
    for a, b in zip(path, path[1:]):
        dx, dz = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dz)
        directions.append((dx / length, dz / length))
    for i, (x, z) in enumerate(path):
        ax, az = directions[max(0, i - 1)]
        bx, bz = directions[min(i, len(directions) - 1)]
        k = half_width / (1.0 + ax * bx + az * bz)
        ox, oz = -(az + bz) * k, (ax + bx) * k
        left.append((x + ox, z + oz))
        right.append((x - ox, z - oz))
    return left + right[::-1]


def lifted(project, ring, depth):
    return [project(x, z, depth) for x, z in ring]


def waist(s, outline, p):
    rim = clipped_rect(0, -0.013, 0.159, 0.044, 0.010, 0.006)
    lip = clipped_rect(0, -0.013, 0.1568, 0.0421, 0.009, 0.0056)
    bed = clipped_rect(0, -0.013, 0.1515, 0.0386, 0.008, 0.005)
    depth = -0.0045
    s.field(outline, [rim], p, WOOD)
    s.bridge(lifted(p, rim, 0), lifted(p, lip, -0.00075), WOOD)
    s.bridge(lifted(p, lip, -0.00075), lifted(p, bed, depth), WOOD)

    pockets = []
    for cx in (-0.105, -0.035, 0.035, 0.105):
        path = [(cx + x, 0.006 + z) for x, z in (
            (-0.031, -0.012), (-0.024, -0.012), (-0.024, 0.013),
            (0.025, 0.013), (0.025, -0.012), (-0.013, -0.012),
            (-0.013, 0.0045), (0.013, 0.0045), (0.013, -0.0035),
            (0.002, -0.0035),
        )]
        root = ribbon(path, 0.00225)
        crown = ribbon(path, 0.00145)
        pockets.append(root)
        s.bridge(lifted(p, root, depth), lifted(p, crown, -0.0013), WOOD)
        s.field(crown, [], lambda x, z: p(x, z, -0.0013), WOOD)

    for z, width in ((-0.018, 0.123), (-0.030, 0.138), (-0.042, 0.125)):
        mouth = clipped_rect(0, z, width, 0.0034, 0.007, 0.0025)
        trough = scaled(mouth, 0, z, 0.955, 0.34)
        pockets.append(mouth)
        s.bridge(lifted(p, mouth, depth), lifted(p, trough, depth - 0.0021), WOOD)
        s.face(lifted(p, trough, depth - 0.0021), WOOD)

    s.field(bed, pockets, lambda x, z: p(x, z, depth), WOOD)


def clouds(s, outline, p):
    # Three ruyi heads per rail, with stepped tails and a central crown.
    silhouette = (
        (-1, -0.44), (-0.74, -0.44), (-0.74, -0.07), (-0.44, -0.07),
        (-0.44, -0.39), (-0.20, -0.39), (0, -0.89), (0.20, -0.39),
        (0.44, -0.39), (0.44, -0.07), (0.74, -0.07), (0.74, -0.44),
        (1, -0.44), (1, 0.03), (0.85, 0.03), (0.85, 0.37),
        (0.39, 0.37), (0.39, 0.59), (0.18, 0.59), (0, 1),
        (-0.18, 0.59), (-0.39, 0.59), (-0.39, 0.37), (-0.85, 0.37),
        (-0.85, 0.03), (-1, 0.03),
    )
    roots = []
    for cx in (-0.118, 0.0, 0.118):
        z = 0.053
        root = [(cx + u * 0.0535, z + v * 0.0071) for u, v in silhouette]
        roots.append(root)
        s.bridge(lifted(p, root, 0), lifted(p, root, 0.00115), BRASS)
        s.field(root, [], lambda x, h: p(x, h, 0.00115), BRASS)
    s.field(outline, roots, p, WOOD)


def lotus(s, outline, p):
    petals = []
    for i in range(-3, 4):
        cx = i * 0.048
        petal = [(cx + u, z) for u, z in (
            (0, 0.0680), (0.011, 0.0705), (0.0198, 0.0772),
            (0.0215, 0.0840), (0.013, 0.0887), (0, 0.0968),
            (-0.013, 0.0887), (-0.0215, 0.0840), (-0.0198, 0.0772),
            (-0.011, 0.0705),
        )]
        petals.append(petal)
        rim = lifted(p, petal, 0)
        ridge = p(cx, 0.0825, 0.0036)
        for j, a in enumerate(rim):
            s.face((a, rim[(j + 1) % len(rim)], ridge), WOOD)
    s.field(outline, petals, p, WOOD)


def rivet(s, outline, p):
    cx = sum(x for x, _ in outline) / 4
    cz = sum(z for _, z in outline) / 4
    root = [(cx + 0.0043 * math.cos(i * math.tau / 12),
             cz + 0.0043 * math.sin(i * math.tau / 12)) for i in range(12)]
    head = scaled(root, cx, cz, 0.83, 0.83)
    table = scaled(root, cx, cz, 0.42, 0.42)
    s.field(outline, [root], p, BRASS)
    s.bridge(lifted(p, root, 0), lifted(p, head, 0.00125), BRASS)
    s.bridge(lifted(p, head, 0.00125), lifted(p, table, 0.00205), BRASS)
    s.face(lifted(p, table, 0.00205), BRASS)


def side_points(row, side):
    z, radius, clip, clasp = row
    w = radius - clip
    if clasp is None:
        samples = ((-w, 0), (w, 0))
    else:
        samples = (
            (-w, clasp), (-w + 0.042, clasp), (-w + 0.044, 0),
            (w - 0.044, 0), (w - 0.042, clasp), (w, clasp),
        )
    return [rotate(side, x, -radius - d, z) for x, d in samples]


def build_surface():
    s = Surface()
    # z, half-width, plan chamfer, proud metal at clasp ends, incoming surface
    profile = [
        (-0.1250, 0.1980, 0.0140, None, WOOD),
        (-0.1220, 0.2030, 0.0150, None, WOOD),
        (-0.1205, 0.2075, 0.0150, None, BRASS),
        (-0.1180, 0.2090, 0.0150, None, BRASS),
        (-0.1160, 0.2074, 0.0150, None, BRASS),
        (-0.1145, 0.2074, 0.0150, None, WOOD),
        (-0.1130, 0.2100, 0.0160, None, BRASS),
        (-0.1105, 0.2100, 0.0160, None, BRASS),
        (-0.1080, 0.2065, 0.0150, None, BRASS),
        (-0.1040, 0.2050, 0.0140, 0.0, WOOD),
        (-0.1020, 0.2050, 0.0140, 0.0017, 'clasp'),
        (-0.0820, 0.2050, 0.0140, 0.0017, 'stud'),
        (-0.0800, 0.2050, 0.0140, 0.0, 'clasp'),
        (-0.0775, 0.2030, 0.0140, None, WOOD),
        (-0.0745, 0.1910, 0.0130, None, WOOD),
        (-0.0690, 0.1870, 0.0130, None, WOOD),
        (-0.0672, 0.1880, 0.0130, None, BRASS),
        (-0.0655, 0.1870, 0.0130, None, BRASS),
        (-0.0610, 0.1850, 0.0130, None, WOOD),
        (0.0350, 0.1795, 0.0120, None, 'waist'),
        (0.0380, 0.1830, 0.0125, None, WOOD),
        (0.0400, 0.1900, 0.0130, None, BRASS),
        (0.0420, 0.1915, 0.0130, None, BRASS),
        (0.0640, 0.1935, 0.0130, None, 'cloud'),
        (0.0655, 0.2000, 0.0140, None, BRASS),
        (0.0670, 0.2020, 0.0140, None, BRASS),
        (0.0990, 0.1840, 0.0100, None, 'lotus'),
        (0.1010, 0.1830, 0.0090, None, WOOD),
        (0.1025, 0.1840, 0.0080, None, BRASS),
        (0.1040, 0.1830, 0.0075, None, BRASS),
        (0.1055, 0.1800, 0.0060, None, WOOD),
        (0.1080, 0.1750, 0.0000, None, WOOD),
        (TOP_Z, PLATE_WIDTH / 2, 0.0000, None, GLYPH),
    ]
    first = profile[0][:4]
    s.face([p for i in range(4) for p in side_points(first, i)], WOOD)
    ornaments = {'waist': waist, 'cloud': clouds, 'lotus': lotus}

    for lower, upper in zip(profile, profile[1:]):
        a, b = lower[:4], upper[:4]
        za, ra, ca, _ = a
        zb, rb, cb, _ = b
        mode = upper[4]
        for side in range(4):
            lo, hi = side_points(a, side), side_points(b, side)
            corner_mat = BRASS if mode in ('clasp', 'stud', 'cloud') else (
                WOOD if isinstance(mode, str) else mode
            )
            neighbor = (side + 1) % 4
            s.face((lo[-1], side_points(a, neighbor)[0],
                    side_points(b, neighbor)[0], hi[-1]), corner_mat)

            def project(x, z, d=0.0):
                radius = ra + (rb - ra) * ((z - za) / (zb - za))
                return rotate(side, x, -radius - d, z)

            if mode in ornaments:
                outline = [(-ra + ca, za), (ra - ca, za),
                           (rb - cb, zb), (-rb + cb, zb)]
                ornaments[mode](s, outline, project)
            elif mode in ('clasp', 'stud'):
                for j in range(5):
                    if mode == 'stud' and j in (0, 4):
                        w = ra - ca
                        x0, x1 = (-w, -w + 0.042) if j == 0 else (w - 0.042, w)
                        rivet(s, [(x0, za), (x1, za), (x1, zb), (x0, zb)],
                              lambda x, z, d=0: project(x, z, a[3] + d))
                    else:
                        s.face((lo[j], lo[j + 1], hi[j + 1], hi[j]),
                               WOOD if j == 2 else BRASS)
            elif len(lo) != len(hi):
                # Constrained triangulation keeps the collinear clasp-wing seams.
                tangent = ((1, 0), (0, 1), (-1, 0), (0, -1))[side]
                border = [(x * tangent[0] + y * tangent[1], z)
                          for x, y, z in lo + hi[::-1]]
                s.field(border, [], project, mode)
            else:
                s.face(lo + hi[::-1], mode)

    s.face([side_points(profile[-1][:4], side)[0] for side in range(4)], GLYPH)
    return s


def make_object():
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    old = bpy.data.objects.get(OBJECT_NAME)
    if old is not None:
        if not old.get('song_seal_generated'):
            raise RuntimeError(f'场景中已有非本脚本生成的对象：{OBJECT_NAME}')
        old_mesh = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)

    surface = build_surface()
    mesh = bpy.data.meshes.new(OBJECT_NAME)
    mesh.from_pydata(surface.verts, [], surface.faces)
    mesh.update()
    for mat in make_materials():
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index', surface.materials)

    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-5)
        nm_edges = sum(1 for e in bm.edges if not e.is_manifold)
        print(f'SM_TypeBlock welded non-manifold edges: {nm_edges}')
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        if bm.calc_volume(signed=True) < 0:
            bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()

    obj = bpy.data.objects.new(OBJECT_NAME, mesh)
    obj['song_seal_generated'] = True
    bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.context.view_layer.update()
    return obj


def unwrap_and_check(obj):
    mesh = obj.data
    mesh.uv_layers.new(name='UV0')
    bpy.ops.object.mode_set(mode='EDIT')
    try:
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(58), island_margin=0.006)
    finally:
        bpy.ops.object.mode_set(mode='OBJECT')

    caps = [f for f in mesh.polygons if f.material_index == GLYPH
            and all(abs(mesh.vertices[i].co.z - TOP_Z) < 1e-7 for i in f.vertices)]
    if len(caps) != 1 or len(caps[0].vertices) != 4 or caps[0].normal.z < 0.9999:
        raise RuntimeError('印面必须是单一朝上的正方形。')
    uv = mesh.uv_layers.active.data
    for loop_index in caps[0].loop_indices:
        co = mesh.vertices[mesh.loops[loop_index].vertex_index].co
        u, v = co.x / PLATE_WIDTH + 0.5, co.y / PLATE_WIDTH + 0.5
        # Remove only the storage error of the four float32 corner coordinates.
        if max(abs(u - round(u)), abs(v - round(v))) > 1e-7:
            raise RuntimeError('印面角点未与纹理边界对齐。')
        uv[loop_index].uv = (round(u), round(v))

    mesh.update()
    mesh.calc_loop_triangles()
    triangles = len(mesh.loop_triangles)
    print(f'SM_TypeBlock | {triangles} tris | dims={tuple(obj.dimensions)}')
    if not 500 <= triangles <= 20000:
        raise RuntimeError(f'三角面数超出预算：{triangles}')
    expected = (0.42, 0.42, 0.249)
    if any(abs(a - b) > 1e-6 for a, b in zip(obj.dimensions, expected)):
        raise RuntimeError(f'印章尺寸不正确：{tuple(obj.dimensions)}')


def main():
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    obj = make_object()
    unwrap_and_check(obj)
    os.makedirs(os.path.dirname(EXPORT_PATH), exist_ok=True)
    result = bpy.ops.export_scene.fbx(
        filepath=EXPORT_PATH,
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
        raise RuntimeError(f'FBX 导出失败：{result}')


if __name__ == '__main__':
    main()
