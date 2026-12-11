import math
import os

import bpy
import bmesh
from mathutils import Vector


FBX_PATH = r"C:\ProgramD\UEProject\finalwork\ArtAssets\FBX\SM_HeavyWeight.fbx"
STONE, GOLD = 0, 1
TAU = math.tau
Z = Vector((0, 0, 1))
Y = Vector((0, 1, 0))

verts = []
faces = []
materials = []
smoothing = []


def vertex(p):
    verts.append(tuple(p))
    return len(verts) - 1


def face(indices, material, smooth=False):
    faces.append(tuple(indices))
    materials.append(material)
    smoothing.append(smooth)


def bridge(a, b, material, smooth=False):
    for i in range(len(a)):
        j = (i + 1) % len(a)
        face((a[i], a[j], b[j], b[i]), material, smooth)


def side_point(side, u, distance, z):
    # u follows the counterclockwise perimeter; distance is measured from the origin.
    return (
        (distance, u, z),
        (-u, distance, z),
        (-distance, -u, z),
        (u, -distance, z),
    )[side]


def plaque_wall(a, b, c, d):
    # Replace the actual wall with a stepped intaglio pocket, not an overlay.
    corners = [Vector(verts[k]) for k in (a, b, c, d)]
    centre = sum(corners, Vector((0, 0, 0))) * 0.25
    tangent = (corners[1] - corners[0]).normalized()
    outward = tangent.cross(Z)
    previous = [a, b, c, d]
    for width, height, depth, mat in (
        (0.365, 0.106, 0.000, STONE),
        (0.359, 0.100, 0.003, GOLD),
        (0.352, 0.093, 0.013, STONE),
    ):
        ring = [
            vertex(centre + tangent * (i * width) + Z * (j * height) - outward * depth)
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]
        bridge(previous, ring, mat)
        previous = ring
    face(previous, STONE)


def architecture():
    # Each station is one arris in the carved cross-section: half-width,
    # corner radius, elevation, and finish of the slope arriving there.
    stations = (
        (0.433, 0.026, -0.430, STONE),
        (0.450, 0.032, -0.414, STONE),
        (0.450, 0.032, -0.394, STONE),
        (0.447, 0.032, -0.389, GOLD),
        (0.438, 0.030, -0.385, GOLD),
        (0.435, 0.029, -0.374, STONE),
        (0.419, 0.027, -0.349, STONE),
        (0.413, 0.025, -0.345, GOLD),
        (0.413, 0.025, -0.334, GOLD),
        (0.405, 0.023, -0.324, STONE),
        (0.405, 0.023, -0.098, STONE),
        (0.414, 0.025, -0.090, STONE),
        (0.414, 0.025, -0.082, GOLD),
        (0.437, 0.032, -0.054, STONE),
        (0.444, 0.033, -0.050, GOLD),
        (0.448, 0.034, -0.043, GOLD),
        (0.448, 0.034, -0.027, STONE),
        (0.435, 0.031, -0.015, STONE),
        (0.387, 0.029, -0.015, STONE),
        (0.374, 0.027, -0.003, STONE),
        (0.374, 0.027, 0.006, GOLD),
        (0.355, 0.030, 0.021, STONE),
        (0.325, 0.032, 0.021, STONE),
        (0.313, 0.034, 0.035, STONE),
        (0.313, 0.034, 0.047, GOLD),
        (0.302, 0.032, 0.058, STONE),
    )
    previous = None
    for level, (half, r, h, mat) in enumerate(stations):
        ring = []
        for quadrant, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for step in range(4):
                angle = (quadrant + step / 3) * math.pi / 2
                ring.append(vertex((
                    sx * (half - r) + r * math.cos(angle),
                    sy * (half - r) + r * math.sin(angle), h,
                )))
        if previous is None:
            face(ring[::-1], STONE)
        else:
            for i in range(len(ring)):
                j = (i + 1) % len(ring)
                if level == 10 and i % 4 == 3:
                    plaque_wall(previous[i], previous[j], ring[j], ring[i])
                else:
                    face((previous[i], previous[j], ring[j], ring[i]), mat)
        previous = ring
    face(previous, STONE)


def ribbon(side, path, width, floor=0.3915, height=0.0048):
    # Constant-width cast relief with mitered right-angle turns.
    points = [Vector(p) for p in path]
    normals = []
    for p, q in zip(points, points[1:]):
        t = (q - p).normalized()
        normals.append(Vector((-t.y, t.x)))
    previous = None
    for i, p in enumerate(points):
        n = normals[max(0, i - 1)]
        m = normals[min(i, len(normals) - 1)]
        offset = (m + n) * (width * 0.5 / (1.0 + m.dot(n)))
        ring = []
        for sign, depth in ((-1, floor), (1, floor), (1, floor + height), (-1, floor + height)):
            q = p + sign * offset
            ring.append(vertex(side_point(side, q.x, depth, q.y)))
        if previous is None:
            face(ring, GOLD)
        else:
            bridge(previous, ring, GOLD)
        previous = ring
    face(previous[::-1], GOLD)


def petal(side, centre, base_d, base_z, tip_d, tip_z, width):
    # A pointed, folded lotus petal on the inclined stone cavetto.
    outline = []
    for u, t in ((0, 0), (0.75, 0.16), (1, 0.47), (0, 1), (-1, 0.47), (-0.75, 0.16)):
        outline.append(vertex(side_point(
            side, centre + width * u, base_d + (tip_d - base_d) * t + 0.0008,
            base_z + (tip_z - base_z) * t,
        )))
    ridge = vertex(side_point(side, centre, (base_d + tip_d) / 2 + 0.005,
                              (base_z + tip_z) / 2))
    face(outline[::-1], GOLD)
    for i in range(len(outline)):
        face((outline[i - 1], outline[i], ridge), GOLD)


def ornament():
    mid = -0.211
    for side in range(4):
        # Paired borders of inward-turning square thunder scrolls.
        for sign in (-1, 1):
            baseline = mid + sign * 0.052
            for cell in range(6):
                u = -0.337 + cell * 0.113
                pattern = ((0, 0), (0.101, 0), (0.101, 0.032), (0.015, 0.032),
                           (0.015, 0.012), (0.075, 0.012), (0.075, 0.022))
                ribbon(side, [(u + x, baseline + sign * y) for x, y in pattern], 0.0042)
        for sign in (-1, 1):
            ribbon(side, [(sign * 0.340, mid - 0.082), (sign * 0.340, mid + 0.082)], 0.004)
        # Bilaterally balanced pseudo-seal script, with an independent central radical.
        for sign in (-1, 1):
            for path in (
                ((0.030, 0.035), (0.128, 0.035), (0.128, -0.034), (0.078, -0.034)),
                ((0.048, -0.035), (0.048, 0.009), (0.101, 0.009)),
                ((0.158, -0.026), (0.208, -0.026), (0.208, 0.025), (0.282, 0.025)),
                ((0.237, -0.023), (0.282, -0.023), (0.282, -0.002), (0.314, -0.002)),
            ):
                ribbon(side, [(sign * x, mid + y) for x, y in path], 0.007)
        ribbon(side, [(0, mid - 0.038), (0, mid + 0.038)], 0.012)
        for i in range(11):
            u = (i - 5) * 0.070
            petal(side, u, 0.435, -0.374, 0.419, -0.349, 0.033)
            petal(side, u, 0.437, -0.054, 0.414, -0.082, 0.033)


def samples(stations, steps):
    points = [Vector(p[:3]) for p in stations]
    result = []
    for i in range(len(points) - 1):
        a, b = points[i:i + 2]
        m = (b - points[max(0, i - 1)]) * (0.5 if i else 1.0)
        n = (points[min(i + 2, len(points) - 1)] - a) * (
            0.5 if i + 2 < len(points) else 1.0
        )
        for j in range(steps):
            t = j / steps
            s = t * t
            p = a.lerp(b, s * (3 - 2 * t)) + m * (t * (1 - t) ** 2) + n * (s * (t - 1))
            result.append((p, *(stations[i][k] * (1 - t) + stations[i + 1][k] * t
                                 for k in (3, 4))))
    result.append((points[-1], *stations[-1][3:]))
    return result


def tube(stations, sides=10, steps=3, mat=GOLD):
    rings = samples(stations, steps)
    previous = None
    for i, (p, breadth, depth) in enumerate(rings):
        tangent = (rings[min(i + 1, len(rings) - 1)][0] - rings[max(i - 1, 0)][0]).normalized()
        lateral = (Y - tangent * tangent.dot(Y)).normalized()
        dorsal = tangent.cross(lateral)
        ring = []
        for j in range(sides):
            angle = TAU * j / sides
            ring.append(vertex(p + lateral * (breadth * math.cos(angle))
                               + dorsal * (depth * math.sin(angle))))
        if previous is None:
            face(ring[::-1], mat)
        else:
            bridge(previous, ring, mat, True)
        previous = ring
    face(previous, mat)


def oval(centre, radii, sides=12, latitudes=6, mat=GOLD, pitch=0):
    cx, cy, cz = centre
    rx, ry, rz = radii
    c, s = math.cos(pitch), math.sin(pitch)

    def point(x, y, z):
        return vertex((cx + c * x - s * z, cy + y, cz + s * x + c * z))

    bottom = point(0, 0, -rz)
    previous = None
    for i in range(1, latitudes):
        phi = math.pi * i / latitudes
        ring = [point(rx * math.sin(phi) * math.cos(TAU * j / sides),
                      ry * math.sin(phi) * math.sin(TAU * j / sides),
                      -rz * math.cos(phi)) for j in range(sides)]
        if previous is None:
            for j in range(sides):
                face((bottom, ring[j], ring[j - 1]), mat, True)
        else:
            bridge(previous, ring, mat, True)
        previous = ring
    top = point(0, 0, rz)
    for j in range(sides):
        face((previous[j - 1], previous[j], top), mat, True)


def coil(cx, cy, cz, radius, sign):
    knots = []
    for i in range(11):
        t = i / 10
        a = -1.9 + 1.28 * TAU * t
        r = radius * (1 - 0.86 * t)
        w = 0.009 - 0.005 * t
        knots.append((cx + r * math.cos(a), cy + sign * 0.005 * t,
                      cz + r * math.sin(a), w, w))
    tube(knots, 6, 2)


def torus(centre, radius, wire, axis_u, axis_v, count=24, strands=8):
    centre = Vector(centre)
    u, v = Vector(axis_u), Vector(axis_v)
    normal = u.cross(v)
    rings = []
    for i in range(count):
        a = TAU * i / count
        radial = u * math.cos(a) + v * math.sin(a)
        rings.append([vertex(centre + radial * (radius + wire * math.cos(TAU * j / strands))
                             + normal * (wire * math.sin(TAU * j / strands)))
                      for j in range(strands)])
    for i in range(count):
        bridge(rings[i - 1], rings[i], GOLD, True)


def beast():
    # The belly is an unfilled arch from haunch to breast. Four separately
    # planted limbs split the load over the two ends of the upper platform.
    tube((
        (-0.216, 0, 0.196, 0.058, 0.058),
        (-0.220, 0, 0.274, 0.075, 0.067),
        (-0.160, 0.005, 0.356, 0.069, 0.057),
        (-0.070, 0.010, 0.414, 0.061, 0.047),
        (0.018, 0.006, 0.421, 0.058, 0.047),
        (0.106, 0, 0.383, 0.061, 0.053),
        (0.165, 0, 0.312, 0.072, 0.062),
        (0.198, 0, 0.254, 0.057, 0.051),
    ), 14, 4)

    for sign in (-1, 1):
        for x, lean in ((-0.212, -1), (0.184, 1)):
            tube((
                (x, sign * 0.035, 0.282, 0.041, 0.048),
                (x - lean * 0.021, sign * 0.059, 0.222, 0.044, 0.048),
                (x + lean * 0.009, sign * 0.073, 0.186, 0.031, 0.032),
                (x + lean * 0.028, sign * 0.083, 0.124, 0.022, 0.028),
                (x + lean * 0.017, sign * 0.092, 0.085, 0.034, 0.029),
            ), 10, 3)
            px = x + lean * 0.029
            oval((px, sign * 0.094, 0.078), (0.046, 0.038, 0.025), 10, 4)
            for j in (-1, 0, 1):
                oval((px + lean * (0.035 - 0.007 * abs(j)), sign * 0.094 + j * 0.020, 0.069),
                     (0.025, 0.012, 0.014), 8, 4, pitch=-lean * 0.16)
            coil(x - lean * 0.007, sign * 0.077, 0.249, 0.035, sign)

    # Flame-shaped dorsal scutes, each with a broad foot and swept-back tip.
    for x, y, h, scale in (
        (-0.184, 0.004, 0.364, 0.78), (-0.144, 0.006, 0.399, 0.90),
        (-0.098, 0.009, 0.433, 1.00), (-0.048, 0.010, 0.453, 1.00),
        (0.002, 0.007, 0.456, 0.90), (0.050, 0.004, 0.443, 0.80),
        (0.095, 0.002, 0.425, 0.72),
    ):
        tube(((x, y, h, 0.024, 0.031),
              (x - 0.008, y, h + 0.029 * scale, 0.015, 0.022),
              (x - 0.035, y, h + 0.059 * scale, 0.002, 0.003)), 8, 2)

    # Upturned, diminishing brush-tail balances the outthrust head.
    tube((
        (-0.221, 0.015, 0.243, 0.033, 0.038),
        (-0.277, 0.020, 0.253, 0.028, 0.030),
        (-0.317, 0.018, 0.299, 0.023, 0.025),
        (-0.324, 0.006, 0.360, 0.020, 0.021),
        (-0.303, -0.005, 0.393, 0.016, 0.017),
        (-0.278, -0.013, 0.382, 0.011, 0.013),
        (-0.279, -0.016, 0.355, 0.003, 0.004),
    ), 10, 3)

    # Raised poll, blunt Song-style leonine muzzle and projecting lower jaw.
    oval((0.212, 0, 0.337), (0.069, 0.065, 0.070), 16, 8, pitch=0.21)
    oval((0.269, 0, 0.320), (0.061, 0.046, 0.023), pitch=0.06)
    oval((0.277, 0, 0.348), (0.057, 0.052, 0.029), 14, 6, pitch=-0.08)
    oval((0.318, 0, 0.354), (0.023, 0.042, 0.018))
    for sign in (-1, 1):
        oval((0.329, sign * 0.024, 0.362), (0.009, 0.007, 0.005), 8, 4, STONE)
        oval((0.246, sign * 0.054, 0.366), (0.016, 0.009, 0.012), 10, 5)
        oval((0.250, sign * 0.061, 0.367), (0.007, 0.004, 0.007), 8, 4, STONE)
        tube((
            (0.267, sign * 0.046, 0.368, 0.007, 0.008),
            (0.245, sign * 0.058, 0.382, 0.011, 0.010),
            (0.220, sign * 0.061, 0.385, 0.009, 0.009),
            (0.195, sign * 0.068, 0.395, 0.002, 0.003),
        ), 8, 2)
        # Forked antlers sweep back over the mane.
        tube((
            (0.201, sign * 0.032, 0.385, 0.019, 0.019),
            (0.185, sign * 0.043, 0.426, 0.014, 0.015),
            (0.153, sign * 0.052, 0.452, 0.011, 0.011),
            (0.135, sign * 0.061, 0.493, 0.007, 0.008),
            (0.111, sign * 0.060, 0.529, 0.0015, 0.002),
        ), 9, 3)
        tube((
            (0.154, sign * 0.052, 0.450, 0.011, 0.012),
            (0.125, sign * 0.067, 0.453, 0.008, 0.009),
            (0.104, sign * 0.075, 0.472, 0.002, 0.002),
        ), 8, 2)
        for j in range(3):
            tube((
                (0.221 - 0.017 * j, sign * 0.052, 0.342 + 0.010 * j, 0.015, 0.017),
                (0.202 - 0.020 * j, sign * (0.072 + 0.004 * j), 0.324 + 0.012 * j, 0.011, 0.013),
                (0.182 - 0.023 * j, sign * 0.075, 0.316 + 0.016 * j, 0.003, 0.003),
            ), 8, 2)

    # Orthogonal captive bail and pendant cord ring below the lower lip.
    torus((0.306, 0, 0.300), 0.014, 0.0045, (0, 1, 0), (0, 0, 1), 16, 6)
    torus((0.306, 0, 0.252), 0.044, 0.0065, (1, 0, 0), (0, 0, 1), 28, 8)


def make_material(name, colour, metal, roughness, grain_scale, grain_depth):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (*colour, 1)
    mat.metallic = metal
    mat.roughness = roughness
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    link = mat.node_tree.links.new
    surface = nodes.new('ShaderNodeBsdfPrincipled')
    surface.inputs['Base Color'].default_value = (*colour, 1)
    surface.inputs['Metallic'].default_value = metal
    surface.inputs['Roughness'].default_value = roughness
    output = nodes.new('ShaderNodeOutputMaterial')
    link(surface.outputs['BSDF'], output.inputs['Surface'])
    coords = nodes.new('ShaderNodeTexCoord')
    grain = nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value = grain_scale
    grain.inputs['Detail'].default_value = 3
    link(coords.outputs['Object'], grain.inputs['Vector'])
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.19
    bump.inputs['Distance'].default_value = grain_depth
    link(grain.outputs['Fac'], bump.inputs['Height'])
    link(bump.outputs['Normal'], surface.inputs['Normal'])
    if name == 'Mat_HeavyStone':
        cloud = nodes.new('ShaderNodeTexNoise')
        cloud.inputs['Scale'].default_value = 5.8
        cloud.inputs['Detail'].default_value = 4
        cloud.inputs['Distortion'].default_value = 1.4
        link(coords.outputs['Object'], cloud.inputs['Vector'])
        ramp = nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position = 0.27
        ramp.color_ramp.elements[0].color = (0.008, 0.015, 0.017, 1)
        ramp.color_ramp.elements[1].position = 0.73
        ramp.color_ramp.elements[1].color = (0.055, 0.101, 0.082, 1)
        link(cloud.outputs['Fac'], ramp.inputs['Fac'])
        link(ramp.outputs['Color'], surface.inputs['Base Color'])
    return mat


def main():
    if bpy.context.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    architecture()
    ornament()
    beast()

    name = 'SM_HeavyWeight'
    old = bpy.data.objects.get(name)
    if old is not None:
        if not old.get('imperial_seal_generated'):
            raise RuntimeError('场景中已有同名对象；请先重命名：' + name)
        old_mesh = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(make_material('Mat_HeavyStone', (0.028, 0.057, 0.050),
                                        0.10, 0.31, 460, 0.00055))
    mesh.materials.append(make_material('Mat_SealGold', (0.63, 0.335, 0.080),
                                        0.86, 0.32, 690, 0.00022))
    mesh.polygons.foreach_set('material_index', materials)
    mesh.polygons.foreach_set('use_smooth', smoothing)
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    obj['imperial_seal_generated'] = True
    scene.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.002,
                             area_weight=0.15, correct_aspect=True)
    bpy.ops.object.mode_set(mode='OBJECT')

    mesh.calc_loop_triangles()
    tris = len(mesh.loop_triangles)
    if not 2000 <= tris <= 20000:
        raise RuntimeError(f'三角面数超出预算：{tris}')
    low = tuple(min(v.co[i] for v in mesh.vertices) for i in range(3))
    high = tuple(max(v.co[i] for v in mesh.vertices) for i in range(3))
    if any(abs(a - b) > 0.004 for a, b in zip(low + high, (-0.45, -0.45, -0.43, 0.45, 0.45, 0.53))):
        raise RuntimeError(f'模型尺寸异常：{low}, {high}')
    if mesh.uv_layers.active is None:
        raise RuntimeError('未生成 UV 层')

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
        use_triangles=True,
        bake_anim=False,
        add_leaf_bones=False,
    )
    if 'FINISHED' not in result:
        raise RuntimeError(f'FBX 导出失败：{result}')
    print(f'{name} | {tris} tris | {FBX_PATH}')


if __name__ == '__main__':
    main()
