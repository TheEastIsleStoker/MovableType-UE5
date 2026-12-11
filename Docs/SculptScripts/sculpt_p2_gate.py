import math
import os

import bpy
import bmesh
from mathutils import Vector


OUTPUT = r'C:\ProgramD\UEProject\finalwork\ArtAssets\FBX\SM_StoneGate.fbx'
NAME = 'SM_StoneGate'
WOOD, GOLD, FRAME = range(3)
TAU = math.tau
bm = bmesh.new()


def face(vertices, material, smooth=False):
    f = bm.faces.new(vertices)
    f.material_index = material
    f.smooth = smooth
    return f


def loop(points, depth, side=1):
    return [bm.verts.new((side * depth, y, z)) for y, z in points]


def bridge(a, b, material, smooth=False):
    for i in range(len(a)):
        j = (i + 1) % len(a)
        face((a[i], a[j], b[j], b[i]), material, smooth)


def solid(sections, material, side=1):
    rings = [loop(points, depth, side) for depth, points in sections]
    face(rings[0][::-1], material)
    for a, b in zip(rings, rings[1:]):
        bridge(a, b, material)
    face(rings[-1], material)


def prism(points, back, front, material, side=1):
    solid(((back, points), (front, points)), material, side)


def rect(y0, y1, z0, z1):
    return [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]


def clipped(y0, y1, z0, z1, cut):
    return [
        (y0 + cut, z0), (y1 - cut, z0), (y1, z0 + cut),
        (y1, z1 - cut), (y1 - cut, z1), (y0 + cut, z1),
        (y0, z1 - cut), (y0, z0 + cut),
    ]


def tablet(y0, y1, z0, z1, back, front, cut, bevel, material, side=1):
    outer = clipped(y0, y1, z0, z1, cut)
    inner = clipped(y0 + bevel, y1 - bevel, z0 + bevel, z1 - bevel,
                    cut - bevel * (2.0 - math.sqrt(2.0)))
    solid(((back, inner), (back + bevel, outer),
           (front - bevel, outer), (front, inner)), material, side)


def mould(sections, material, side=1):
    # 闭合截面沿四角转折，斜接处共用顶点。
    rings = [loop(points, depth, side) for depth, points in sections]
    for i in range(len(rings)):
        bridge(rings[i - 1], rings[i], material)


def surround(y0, y1, z0, z1, profile, material, side=1):
    mould([(depth, rect(y0 + inset, y1 - inset, z0 + inset, z1 - inset))
           for inset, depth in profile], material, side)


def ribbon(path, width, back, front, material, side):
    directions = [(Vector(b) - Vector(a)).normalized() for a, b in zip(path, path[1:])]
    normals = [Vector((-d.y, d.x)) for d in directions]
    left, right = [], []
    for i, point in enumerate(path):
        before = normals[max(0, i - 1)]
        after = normals[min(i, len(normals) - 1)]
        miter = (before + after).normalized()
        offset = miter * (0.5 * width / miter.dot(after))
        left.append(Vector(point) + offset)
        right.append(Vector(point) - offset)
    prism(left + right[::-1], back, front, material, side)


def oval(y, z, ry, rz, count, phase=0.0):
    return [(y + ry * math.cos(phase + TAU * i / count),
             z + rz * math.sin(phase + TAU * i / count)) for i in range(count)]


def dome(y, z, base, ry, rz, height, side, count=12):
    rings = []
    for angle in (0.0, math.pi / 6, math.pi / 3):
        radius = math.cos(angle)
        rings.append(loop(oval(y, z, ry * radius, rz * radius, count),
                          base + height * math.sin(angle), side))
    face(rings[0][::-1], GOLD)
    for a, b in zip(rings, rings[1:]):
        bridge(a, b, GOLD, True)
    tip = bm.verts.new((side * (base + height), y, z))
    for i in range(count):
        face((rings[-1][i - 1], rings[-1][i], tip), GOLD, True)


def torus(center, axis_a, axis_b, radius, tube, segments, sides):
    a, b = Vector(axis_a).normalized(), Vector(axis_b).normalized()
    normal = a.cross(b).normalized()
    center = Vector(center)
    rings = []
    for i in range(segments):
        t = TAU * i / segments
        radial = a * math.cos(t) + b * math.sin(t)
        rings.append([
            bm.verts.new(center + radial * (radius + tube * math.cos(TAU * j / sides))
                         + normal * (tube * math.sin(TAU * j / sides)))
            for j in range(sides)
        ])
    for i in range(segments):
        bridge(rings[i - 1], rings[i], GOLD, True)


def stonework():
    tablet(-1.56, 1.56, 1.656, 1.91, -.167, .167, .023, .009, FRAME)
    tablet(-1.56, 1.56, -1.91, -1.714, -.18, .18, .017, .009, FRAME)
    for hand in (-1, 1):
        lo, hi = sorted((hand * 1.36, hand * 1.552))
        tablet(lo, hi, -1.723, 1.665, -.15, .15, .014, .006, FRAME)
        for side in (-1, 1):
            surround(lo + .026, hi - .026, -1.646, 1.598,
                     ((0, .148), (0, .153), (.008, .16),
                      (.015, .16), (.023, .15), (.023, .148)), FRAME, side)
    for side in (-1, 1):
        for z0, z1 in ((1.672, 1.702), (1.863, 1.894)):
            tablet(-1.535, 1.535, z0, z1, .164, .18, .009, .003, FRAME, side)
        # 连续回纹浅浮雕，留出上下两道素线。
        for i in range(8):
            c = (i - 3.5) * .363
            path = [(c + u, 1.781 + v) for u, v in (
                (-.17, -.049), (-.112, -.049), (-.112, .047),
                (.112, .047), (.112, -.045), (-.057, -.045),
                (-.057, .006), (.055, .006))]
            ribbon(path, .013, .166, .175, FRAME, side)


def lattice(c):
    half = .565
    bottom, top = .873, 1.503
    cw = 2 * half / 3
    ch = (top - bottom) / 2
    for i in (1, 2):
        y = c - half + i * cw
        prism(rect(y - .014, y + .014, bottom, top), -.044, .044, WOOD)
    z = bottom + ch
    prism(rect(c - half, c + half, z - .014, z + .014), -.04, .04, WOOD)
    # 通透菱花芯：每朵与所在格的四边榫接，背面并非贴图复制。
    for col in range(3):
        for row in range(2):
            y = c - half + (col + .5) * cw
            z = bottom + (row + .5) * ch
            def diamond(inset):
                w, h = cw / 2 - inset, ch / 2 - inset
                return [(y - w, z), (y, z - h), (y + w, z), (y, z + h)]
            outer, inner = diamond(0), diamond(.025)
            mould(((-.026, outer), (.026, outer), (.026, inner), (-.026, inner)), WOOD)


def pushou(y, side):
    z = .115
    phase = math.pi / 8
    solid([
        (depth, oval(y, z, w, h, 8, phase))
        for depth, w, h in ((.061, .144, .161), (.078, .15, .168),
                            (.09, .14, .158))
    ], GOLD, side)
    # 八瓣莲座，外缘起伏，内圈收至兽面之下。
    petals = []
    for depth, scale in ((.088, .94), (.098, 1.0), (.107, .83)):
        points = []
        for i in range(32):
            angle = TAU * i / 32
            r = scale * (1.0 - .14 * (1.0 - math.cos(8 * angle)) / 2)
            points.append((y + .131 * r * math.cos(angle),
                           z + .148 * r * math.sin(angle)))
        petals.append((depth, points))
    solid(petals, GOLD, side)

    for hand in (-1, 1):
        def mirror(coords):
            return [(y + hand * u, z + v) for u, v in coords]
        brow = mirror(((.004, .029), (.039, .071), (.086, .061),
                       (.116, .093), (.103, .044), (.056, .034), (.024, .012)))
        prism(brow, .101, .12, GOLD, side)
        dome(y + hand * .051, z + .016, .104, .026, .02, .022, side, 8)
        cheek = mirror(((.098, .013), (.081, -.036), (.045, -.077),
                        (.043, -.046), (.023, -.036), (.058, -.021)))
        prism(cheek, .101, .114, GOLD, side)
    dome(y, z - .012, .103, .031, .051, .033, side, 10)
    # 纵向鼻钮扣住横向大环；环下缘向外倾，不穿入门板。
    tilt = math.radians(9)
    radius = .105
    ring_z, ring_depth = -.055, .144
    top_z = ring_z + radius * math.cos(tilt)
    top_depth = ring_depth - radius * math.sin(tilt)
    torus((side * top_depth, y, top_z), (side, 0, 0), (0, 0, 1),
          .024, .008, 16, 8)
    torus((side * ring_depth, y, ring_z), (0, 1, 0),
          (-side * math.sin(tilt), 0, math.cos(tilt)),
          radius, .014, 32, 8)


def fittings(c, side):
    for row_z in (-.99, -.69, -.39, .41, .71):
        base = .09 if row_z in (-.39, .71) else .062
        for col in range(-2, 3):
            dome(c + col * .229, row_z, base, .034, .034, .032, side)
    pushou(c, side)
    # 折角包铜位于门扇外框上，避免遮挡花窗和裙板。
    for h in (-1, 1):
        for v, edge_z in ((1, -1.679), (-1, 1.62)):
            edge_y = c + h * .646
            shape = [(edge_y - h * u, edge_z + v * w) for u, w in (
                (0, 0), (.228, 0), (.25, .015), (.226, .032),
                (.039, .032), (.039, .14), (.019, .162), (0, .14))]
            prism(shape, .087, .099, GOLD, side)
    hand = 1 if c > 0 else -1
    a, b = sorted((hand * .003, hand * .137))
    tablet(a, b, .782, .883, .087, .105, .015, .004, GOLD, side)
    dome(hand * .1, .833, .104, .012, .012, .008, side, 8)


def leaf(c):
    y0, y1 = c - .673, c + .673
    z0, z1 = -1.706, 1.648
    outer = rect(y0, y1, z0, z1)
    inner = rect(c - .56, c + .56, -1.55, 1.491)
    mould(((-.074, outer), (.074, outer), (.074, inner), (-.074, inner)), WOOD)
    prism(rect(c - .564, c + .564, -1.554, .882), -.063, .063, WOOD)
    lattice(c)
    for side in (-1, 1):
        surround(y0 + .004, y1 - .004, z0 + .004, z1 - .004,
                 ((0, .073), (.005, .084), (.017, .089), (.083, .089),
                  (.094, .08), (.104, .078), (.106, .073)), WOOD, side)
        surround(c - .554, c + .554, -1.547, -1.071,
                 ((0, .062), (.009, .084), (.024, .093), (.042, .093),
                  (.055, .081), (.064, .08), (.077, .066), (.077, .062)), WOOD, side)
        tablet(c - .444, c + .444, -1.444, -1.176,
               .062, .072, .045, .004, WOOD, side)
        for z, height in ((-.39, .098), (.71, .088), (.85, .072)):
            tablet(c - .563, c + .563, z - height / 2, z + height / 2,
                   .06, .091, .015, .005, WOOD, side)
        fittings(c, side)


def material(name, color, metallic, roughness, coat):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*color, 1)
    nodes = mat.node_tree.nodes
    nodes.clear()
    shader = nodes.new('ShaderNodeBsdfPrincipled')
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Metallic'].default_value = metallic
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Coat Weight'].default_value = coat
    shader.inputs['Coat Roughness'].default_value = .2
    output = nodes.new('ShaderNodeOutputMaterial')
    mat.node_tree.links.new(shader.outputs['BSDF'], output.inputs['Surface'])
    return mat


def main():
    if bpy.context.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    old = bpy.data.objects.get(NAME)
    if old:
        if not old.get('song_gate_generated'):
            raise RuntimeError(f'场景中已有同名对象：{NAME}')
        old_mesh = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)

    stonework()
    for c in (-.681, .681):
        leaf(c)
    for side in (-1, 1):
        # 正反两道错口盖缝条，各自搭接在相反的门扇上。
        y = side * .009
        tablet(y - .03, y + .03, -1.695, 1.638,
               .075, .097, .011, .004, WOOD, side)

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(NAME)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(NAME, mesh)
    bpy.context.collection.objects.link(obj)
    obj['song_gate_generated'] = True
    for mat in (
        material('Mat_GateWood', (.36, .023, .012), .0, .31, .35),
        material('Mat_GateGold', (.64, .325, .09), .88, .29, .05),
        material('Mat_GateFrame', (.063, .071, .075), .0, .68, .0),
    ):
        mesh.materials.append(mat)

    mesh.calc_loop_triangles()
    triangles = len(mesh.loop_triangles)
    if not 6000 <= triangles <= 40000:
        raise ValueError(f'三角面数量超出预算：{triangles}')
    for axis, extent in enumerate((.18, 1.56, 1.91)):
        coords = [corner[axis] for corner in obj.bound_box]
        if abs(min(coords) + extent) > 1e-5 or abs(max(coords) - extent) > 1e-5:
            raise ValueError(f'包围盒轴 {axis} 超出规格')

    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    try:
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(66),
                                 island_margin=.002, margin_method='FRACTION',
                                 correct_aspect=True, scale_to_bounds=False)
    finally:
        bpy.ops.object.mode_set(mode='OBJECT')
    if not mesh.uv_layers.active:
        raise RuntimeError('未生成 UV 通道')

    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    result = bpy.ops.export_scene.fbx(
        filepath=OUTPUT, use_selection=True, object_types={'MESH'},
        global_scale=1.0, apply_unit_scale=False, apply_scale_options='FBX_SCALE_NONE',
        axis_forward='-Y', axis_up='Z', mesh_smooth_type='FACE',
        use_mesh_modifiers=True, bake_space_transform=True, use_triangles=True,
        bake_anim=False, add_leaf_bones=False,
    )
    if 'FINISHED' not in result:
        raise RuntimeError(f'FBX 导出失败：{result}')
    print(f'{NAME}: {triangles} tris -> {OUTPUT}')


if __name__ == '__main__':
    main()

