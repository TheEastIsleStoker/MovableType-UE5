import math
import os

import bpy
import bmesh
from mathutils import Vector


FBX_PATH = r"C:\ProgramD\UEProject\finalwork\ArtAssets\FBX\SM_WoodBridge.fbx"
NAME = 'SM_WoodBridge'
GENERATOR = 'SongHongqiao_540'
WOOD, RED = 0, 1
HALF_LENGTH = 2.70
HALF_WIDTH = 1.08
PLANK_COUNT = 36
POST_X = (-2.59, -1.295, 0.0, 1.295, 2.59)


def deck_z(x):
    return 0.20 * (1.0 - (x / HALF_LENGTH) ** 2)


def material(name, color, roughness):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = (*color, 1.0)
        mat.use_nodes = True
        shader = mat.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value = (*color, 1.0)
        shader.inputs['Roughness'].default_value = roughness
    return mat


class Joinery:
    def __init__(self):
        self.bm = bmesh.new()

    def ring(self, coords):
        return [self.bm.verts.new(p) for p in coords]

    def face(self, verts, slot, smooth=False):
        face = self.bm.faces.new(verts)
        face.material_index = slot
        face.smooth = smooth

    def stitch(self, a, b, slot, smooth=False):
        for i in range(len(a)):
            j = (i + 1) % len(a)
            self.face((a[i], a[j], b[j], b[i]), slot, smooth)

    def solid(self, sections, slot):
        first = previous = None
        for coords in sections:
            current = self.ring(coords)
            if previous is None:
                first = current
                self.face(tuple(reversed(first)), slot)
            else:
                self.stitch(previous, current, slot)
            previous = current
        self.face(previous, slot)

    @staticmethod
    def profile(width, height, chamfer):
        w, h = width * 0.5, height * 0.5
        c = min(chamfer, w * 0.8, h * 0.8)
        return (
            (-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c),
            (w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c),
        )

    def timber(self, start, end, width, height, chamfer, slot=WOOD):
        a, b = Vector(start), Vector(end)
        axis = (b - a).normalized()
        side = Vector((0, 0, 1)).cross(axis).normalized()
        up = axis.cross(side)
        offsets = [s * side + t * up for s, t in self.profile(width, height, chamfer)]
        self.solid(([p + delta for delta in offsets] for p in (a, b)), slot)

    def collar(self, x, y, levels, slot=RED):
        # Horizontal, chamfered square sections; levels may flare or neck inward.
        self.solid((
            [(x + u, y + v, z) for u, v in self.profile(w, w, cut)]
            for z, w, cut in levels
        ), slot)

    def arched_rail(self, y, xs, elevation, width, height, bevel, slot):
        section = self.profile(width, height, bevel)
        self.solid((
            [(x, y + s, deck_z(x) + elevation + t) for s, t in section]
            for x in xs
        ), slot)

    def fret(self, y, points, depth=0.036, stroke=0.025):
        # Miter each turn of the continuous key instead of overlapping little bars.
        # Construct in developed elevation, then bend onto the deck parabola.
        pts = [Vector(p) for p in points]
        normals = []
        for a, b in zip(pts, pts[1:]):
            d = (b - a).normalized()
            normals.append(Vector((-d.y, d.x)))

        section = self.profile(depth, stroke, 0.003)
        rings = []
        for i, p in enumerate(pts):
            incoming = normals[max(0, i - 1)]
            outgoing = normals[min(i, len(normals) - 1)]
            m = (incoming + outgoing) / (1.0 + incoming.dot(outgoing))
            ring = []
            for across, rise in section:
                x = p.x + m.x * rise
                ring.append((x, y + across, deck_z(x) + p.y + m.y * rise))
            rings.append(ring)
        self.solid(rings, RED)

    def plank(self, x0, x1):
        # Adjacent top faces butt exactly, with identical seam heights. The side
        # arrises are beveled; the relief below each butt leaves no internal
        # coplanar end faces and introduces no groove across the walking lane.
        rings = []
        for inset, half_y, drop in (
            (0.0040, HALF_WIDTH - 0.004, 0.072),
            (0.0015, HALF_WIDTH,         0.068),
            (0.0004, HALF_WIDTH,         0.004),
            (0.0000, HALF_WIDTH - 0.004, 0.000),
        ):
            a, b = x0 + inset, x1 - inset
            rings.append((
                (a, -half_y, deck_z(a) - drop),
                (b, -half_y, deck_z(b) - drop),
                (b, half_y, deck_z(b) - drop),
                (a, half_y, deck_z(a) - drop),
            ))
        self.solid(rings, WOOD)

    def lotus(self, x, y, base):
        # Eight folded petals: alternating petal ribs and valleys diminish into
        # a pointed bud. A single apex avoids a degenerate pole ring.
        previous = None
        count = 24
        for h, radius, relief, scallop in (
            (0.954, 0.045, 0.00, 0.000),
            (0.962, 0.062, 0.05, 0.001),
            (0.978, 0.070, 0.13, 0.003),
            (0.999, 0.064, 0.17, 0.008),
            (1.012, 0.052, 0.14, 0.004),
            (1.028, 0.051, 0.10, 0.002),
            (1.050, 0.043, 0.12, 0.003),
            (1.073, 0.026, 0.10, 0.001),
            (1.089, 0.010, 0.05, 0.000),
        ):
            coords = []
            for i in range(count):
                angle = math.tau * i / count
                petal = math.cos(8.0 * angle)
                r = radius * (1.0 + relief * petal)
                coords.append((
                    x + r * math.cos(angle),
                    y + r * math.sin(angle),
                    base + h + scallop * petal,
                ))
            current = self.ring(coords)
            if previous is None:
                self.face(tuple(reversed(current)), RED)
            else:
                self.stitch(previous, current, RED, smooth=True)
            previous = current
        tip = self.bm.verts.new((x, y, base + 1.100))
        for i in range(count):
            self.face((previous[i], previous[(i + 1) % count], tip), RED, True)


def build_underframe(g):
    # Each rib is a sister pair of polygonal arches. Three long timbers
    # bridge the staggered knees of four shorter timbers in the adjacent lane.
    # Their relative vertical order reverses toward the middle of the span.
    long_chain = ((-2.62, -0.278), (-1.20, 0.041), (1.20, 0.041), (2.62, -0.278))
    short_chain = (
        (-2.61, -0.272), (-1.79, -0.100), (0.0, 0.085),
        (1.79, -0.100), (2.61, -0.272),
    )
    for lane in (-0.86, -0.32, 0.32, 0.86):
        outward = math.copysign(1.0, lane)
        for chain, shift, depth in (
            (long_chain, 0.060, 0.116), (short_chain, -0.060, 0.100),
        ):
            y = lane + outward * shift
            for (xa, za), (xb, zb) in zip(chain, chain[1:]):
                direction = Vector((xb - xa, 0, zb - za)).normalized()
                lap = direction * 0.042
                g.timber(
                    Vector((xa, y, za)) - lap, Vector((xb, y, zb)) + lap,
                    0.112, depth, 0.009,
                )

    # Needle beams engage the staggered rib joints across the breadth.
    for x, z in (
        (-2.54, -0.295), (-1.79, -0.090), (-1.20, 0.012),
        (0.00, 0.058), (1.20, 0.012), (1.79, -0.090), (2.54, -0.295),
    ):
        g.timber((x, -1.057, z), (x, 1.057, z), 0.119, 0.110, 0.009)

    # Short bearing blocks carry the outer deck sleepers down to the springers.
    for x in (-2.54, -1.79, 1.79, 2.54):
        bottom = -0.253 if abs(x) > 2.0 else -0.059
        for y in (-0.86, -0.32, 0.32, 0.86):
            g.collar(x, y, (
                (bottom, 0.139, 0.009),
                (deck_z(x) - 0.105, 0.139, 0.009),
            ), WOOD)

    for x in (-2.54, -1.79, -1.20, -0.60, 0.0, 0.60, 1.20, 1.79, 2.54):
        z = deck_z(x) - 0.109
        g.timber((x, -1.020, z), (x, 1.020, z), 0.110, 0.083, 0.006)


def build_balustrade(g, y, stations):
    rail_x = [-2.64] + [x for x in stations if -2.64 < x < 2.64] + [2.64]
    g.arched_rail(y, stations, 0.046, 0.176, 0.100, 0.012, WOOD)
    g.arched_rail(y, rail_x, 0.319, 0.078, 0.070, 0.007, RED)
    g.arched_rail(y, rail_x, 0.827, 0.115, 0.086, 0.016, RED)

    for x in POST_X:
        base = deck_z(x)
        levels = (
            (0.042, 0.165, 0.014), (0.118, 0.165, 0.014),
            (0.141, 0.132, 0.011), (0.170, 0.120, 0.010),
            (0.792, 0.120, 0.010), (0.811, 0.139, 0.012),
            (0.866, 0.139, 0.012), (0.881, 0.165, 0.019),
            (0.901, 0.174, 0.021), (0.914, 0.174, 0.021),
            (0.930, 0.124, 0.016), (0.941, 0.105, 0.014),
            (0.956, 0.105, 0.014),
        )
        g.collar(x, y, [(base + z, w, c) for z, w, c in levels])
        g.lotus(x, y, base)

    key = (
        (0.00, 0.363), (0.76, 0.363), (0.76, 0.651), (0.48, 0.651),
        (0.48, 0.503), (0.26, 0.503), (0.26, 0.773), (0.95, 0.773),
        (0.95, 0.363),
    )
    for left, right in zip(POST_X, POST_X[1:]):
        start, end = left + 0.055, right - 0.055
        pitch = (end - start) / 3.0
        points = []
        for repeat in range(3):
            for u, h in key:
                points.append((start + (repeat + u) * pitch, h))
        points.append((end, key[0][1]))
        g.fret(y, points)


def unwrap(obj):
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    try:
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(
            angle_limit=math.radians(66),
            island_margin=0.0015,
            area_weight=0.25,
            correct_aspect=True,
            scale_to_bounds=False,
        )
    finally:
        bpy.ops.object.mode_set(mode='OBJECT')


def validate_asset(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    triangles = len(mesh.loop_triangles)
    if not 6000 <= triangles <= 40000:
        raise ValueError(f'Triangle budget exceeded or underfilled: {triangles}')
    expected = ['Mat_BridgeWood', 'Mat_BridgeRed']
    if [m.name for m in mesh.materials] != expected:
        raise ValueError('Incorrect bridge material slot order')
    if {p.material_index for p in mesh.polygons} != {WOOD, RED}:
        raise ValueError('Both bridge material slots must have assigned faces')
    if not mesh.uv_layers.active:
        raise ValueError('Bridge has no active UV map')
    for axis, low, high in ((0, -2.70, 2.70), (1, -1.08, 1.08), (2, -0.35, 1.30)):
        actual = [corner[axis] for corner in obj.bound_box]
        if max(abs(min(actual) - low), abs(max(actual) - high)) > 0.0001:
            raise ValueError(f'Unexpected bounds on axis {axis}: {min(actual)}, {max(actual)}')
    return triangles


def main():
    if bpy.context.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    old = bpy.data.objects.get(NAME)
    if old is not None and old.get('generator') != GENERATOR:
        raise ValueError(f'{NAME} already exists and was not created by this script')

    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    stations = [
        HALF_LENGTH * (2.0 * i / PLANK_COUNT - 1.0)
        for i in range(PLANK_COUNT + 1)
    ]
    mesh = bpy.data.meshes.new(NAME + '_Mesh')
    mesh.materials.append(material('Mat_BridgeWood', (0.235, 0.100, 0.044), 0.68))
    mesh.materials.append(material('Mat_BridgeRed', (0.420, 0.039, 0.019), 0.37))

    g = Joinery()
    try:
        for a, b in zip(stations, stations[1:]):
            g.plank(a, b)
        build_underframe(g)
        for y in (-0.96, 0.96):
            build_balustrade(g, y, stations)
        bmesh.ops.recalc_face_normals(g.bm, faces=list(g.bm.faces))
        g.bm.to_mesh(mesh)
    finally:
        g.bm.free()

    mesh.update()
    obj = bpy.data.objects.new(NAME + '_Build', mesh)
    scene.collection.objects.link(obj)
    obj['generator'] = GENERATOR
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.context.view_layer.update()
    unwrap(obj)
    triangles = validate_asset(obj)

    if old is not None:
        old_mesh = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if isinstance(old_mesh, bpy.types.Mesh) and old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)
    obj.name = NAME
    mesh.name = NAME + '_Mesh'

    os.makedirs(os.path.dirname(FBX_PATH), exist_ok=True)
    status = bpy.ops.export_scene.fbx(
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
    if 'FINISHED' not in status:
        raise RuntimeError(f'FBX export failed: {status}')
    print(f'{NAME}: {triangles:,} tris -> {FBX_PATH}')


if __name__ == '__main__':
    main()

