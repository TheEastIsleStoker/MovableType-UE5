import bpy
import bmesh
import math
import os
from mathutils import Vector

OUT_DIR = r"C:\ProgramD\UEProject\finalwork\ArtAssets\FBX"
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for block in list(bpy.data.meshes):
        if block.users == 0:
            bpy.data.meshes.remove(block)
    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat)


def get_mat(name, rgba):
    mat = bpy.data.materials.get(name)
    if not mat:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = rgba
    return mat


def add_box(name, size, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, mat=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (size[0], size[1], size[2])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0.0:
        mod = obj.modifiers.new(name="Bevel", type='BEVEL')
        mod.width = bevel
        mod.segments = 2
        bpy.ops.object.modifier_apply(modifier=mod.name)
    if mat:
        if len(obj.data.materials) == 0:
            obj.data.materials.append(mat)
        else:
            obj.data.materials[0] = mat
    return obj


def add_cyl(name, radius, depth, verts=16, loc=(0, 0, 0), rot=(0, 0, 0), mat=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if mat:
        obj.data.materials.append(mat)
    return obj


def join_and_export(objs, filename, auto_uv=True):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = filename.replace(".fbx", "")

    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if auto_uv:
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=66.0, island_margin=0.02)
        bpy.ops.object.mode_set(mode='OBJECT')

    # Smooth bevel shading via auto smooth
    bpy.ops.object.shade_flat()

    filepath = os.path.join(OUT_DIR, filename)
    bpy.ops.export_scene.fbx(
        filepath=filepath,
        use_selection=True,
        global_scale=1.0,
        apply_unit_scale=False,
        apply_scale_options='FBX_SCALE_NONE',
        axis_forward='-Y',
        axis_up='Z',
        mesh_smooth_type='FACE',
        use_mesh_modifiers=True,
        bake_space_transform=True,
    )
    print("EXPORTED:", filepath)


def build_type_block():
    clear_scene()
    m_wood = get_mat("Mat_WoodBody", (0.28, 0.14, 0.08, 1.0))
    m_face = get_mat("Mat_GlyphFace", (0.72, 0.18, 0.12, 1.0))

    # Carved wooden block body: 0.42 x 0.42 x 0.24 m, centered around origin
    body = add_box("Body", (0.42, 0.42, 0.21), (0, 0, -0.02), bevel=0.015, mat=m_wood)
    collar = add_box("Collar", (0.38, 0.38, 0.03), (0, 0, 0.095), bevel=0.006, mat=m_wood)

    # Raised top seal plate with dedicated UV 0..1 on Material Slot 1
    bpy.ops.mesh.primitive_plane_add(size=0.35, location=(0, 0, 0.116))
    plate = bpy.context.active_object
    plate.name = "SealFace"
    plate.data.materials.append(m_face)
    # Give slight thickness via solidify? No, box top face so no Z-fighting:
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.extrude_region_move(TRANSFORM_OT_translate={"value": (0, 0, 0.008)})
    bpy.ops.object.mode_set(mode='OBJECT')

    # Smart UV body + collar first
    for o in (body, collar):
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=66.0, island_margin=0.02)
        bpy.ops.object.mode_set(mode='OBJECT')

    # Ensure top face of plate has exact planar 0..1 UV
    bpy.ops.object.select_all(action='DESELECT')
    plate.select_set(True)
    bpy.context.view_layer.objects.active = plate
    mesh = plate.data
    uv_layer = mesh.uv_layers.active or mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            v = mesh.vertices[mesh.loops[li].vertex_index].co
            u = (v.x / 0.35) + 0.5
            w = (v.y / 0.35) + 0.5
            uv_layer.data[li].uv = (u, w)

    join_and_export([body, collar, plate], "SM_TypeBlock.fbx", auto_uv=False)


def build_print_slot():
    clear_scene()
    m_wood = get_mat("Mat_DeskWood", (0.24, 0.12, 0.07, 1.0))
    m_gold = get_mat("Mat_BrassTrim", (0.72, 0.54, 0.22, 1.0))
    m_ink = get_mat("Mat_InkStone", (0.06, 0.06, 0.07, 1.0))

    parts = []
    # Table top frame: 1.06 x 1.06 x 0.12 at top Z = +0.44 (total height 0.90m: -0.45..+0.45)
    parts.append(add_box("TopSlab", (1.06, 1.06, 0.10), (0, 0, 0.40), bevel=0.015, mat=m_wood))
    parts.append(add_box("Waist", (0.92, 0.92, 0.08), (0, 0, 0.31), bevel=0.01, mat=m_wood))
    # 4 legs
    for sx in (-0.42, 0.42):
        for sy in (-0.42, 0.42):
            parts.append(add_box("Leg", (0.10, 0.10, 0.78), (sx, sy, -0.06), bevel=0.01, mat=m_wood))
            parts.append(add_box("Foot", (0.13, 0.13, 0.07), (sx, sy, -0.415), bevel=0.01, mat=m_gold))
    # Cross stretchers
    parts.append(add_box("Stretch1", (0.84, 0.06, 0.06), (0, -0.42, -0.22), bevel=0.008, mat=m_wood))
    parts.append(add_box("Stretch2", (0.84, 0.06, 0.06), (0, 0.42, -0.22), bevel=0.008, mat=m_wood))
    parts.append(add_box("Stretch3", (0.06, 0.84, 0.06), (-0.42, 0, -0.22), bevel=0.008, mat=m_wood))
    parts.append(add_box("Stretch4", (0.06, 0.84, 0.06), (0.42, 0, -0.22), bevel=0.008, mat=m_wood))
    # Decorative scroll rollers on sides of desktop
    parts.append(add_cyl("RollerL", 0.035, 0.86, 12, (-0.43, 0, 0.465), (math.pi / 2, 0, 0), mat=m_gold))
    parts.append(add_cyl("RollerR", 0.035, 0.86, 12, (0.43, 0, 0.465), (math.pi / 2, 0, 0), mat=m_gold))
    # Corner inkstone ornament
    parts.append(add_box("Inkstone", (0.16, 0.22, 0.04), (0.34, 0.34, 0.46), bevel=0.008, mat=m_ink))

    join_and_export(parts, "SM_PrintSlot.fbx")


def build_wood_bridge():
    clear_scene()
    m_wood = get_mat("Mat_BridgeWood", (0.34, 0.18, 0.10, 1.0))
    m_pillar = get_mat("Mat_BridgeRed", (0.58, 0.14, 0.10, 1.0))

    parts = []
    # 5.4m long (X), 2.2m wide (Y), flat walkable deck with slight arch profile + side beams + railings
    num_planks = 18
    length = 5.4
    for i in range(num_planks):
        t = (i + 0.5) / num_planks
        x = (t - 0.5) * length
        arch_z = math.sin(t * math.pi) * 0.16
        parts.append(add_box(f"Plank_{i}", (length / num_planks - 0.02, 2.1, 0.12), (x, 0, arch_z), bevel=0.01, mat=m_wood))

    # Longitudinal support beams
    for sy in (-0.95, 0.95):
        parts.append(add_box("Beam", (5.4, 0.16, 0.22), (0, sy, -0.06), bevel=0.015, mat=m_wood))
        # Handrail top & mid bars
        parts.append(add_box("RailTop", (5.4, 0.10, 0.09), (0, sy, 0.92), bevel=0.012, mat=m_pillar))
        parts.append(add_box("RailMid", (5.4, 0.07, 0.07), (0, sy, 0.52), bevel=0.008, mat=m_wood))
        # Posts with lotus finial caps
        for px in (-2.55, -1.28, 0.0, 1.28, 2.55):
            parts.append(add_box("Post", (0.14, 0.14, 1.05), (px, sy, 0.48), bevel=0.012, mat=m_pillar))
            parts.append(add_box("Cap", (0.18, 0.18, 0.12), (px, sy, 1.06), bevel=0.02, mat=m_pillar))

    join_and_export(parts, "SM_WoodBridge.fbx")


def build_lift_platform():
    clear_scene()
    m_stone = get_mat("Mat_LiftStone", (0.25, 0.27, 0.29, 1.0))
    m_gold = get_mat("Mat_LiftGold", (0.76, 0.58, 0.24, 1.0))

    parts = []
    # Main chamfered stone platform 2.4 x 2.4 x 0.24m
    parts.append(add_box("PlatformBase", (2.4, 2.4, 0.22), (0, 0, 0), bevel=0.04, mat=m_stone))
    parts.append(add_box("PlatformInset", (1.9, 1.9, 0.05), (0, 0, 0.11), bevel=0.015, mat=m_gold))
    parts.append(add_cyl("CenterSeal", 0.55, 0.06, 24, (0, 0, 0.125), (0, 0, 0), mat=m_stone))
    for sx in (-1.05, 1.05):
        for sy in (-1.05, 1.05):
            parts.append(add_box("CornerTrim", (0.28, 0.28, 0.26), (sx, sy, 0.02), bevel=0.02, mat=m_gold))

    join_and_export(parts, "SM_LiftPlatform.fbx")


def build_heavy_weight():
    clear_scene()
    m_stone = get_mat("Mat_HeavyStone", (0.14, 0.15, 0.16, 1.0))
    m_gold = get_mat("Mat_SealGold", (0.78, 0.58, 0.22, 1.0))

    parts = []
    # Imperial seal / carved stone weight (~0.9 x 0.9 x 0.9 m)
    parts.append(add_box("SealBase", (0.90, 0.90, 0.42), (0, 0, -0.22), bevel=0.03, mat=m_stone))
    parts.append(add_box("SealBand", (0.82, 0.82, 0.10), (0, 0, 0.04), bevel=0.015, mat=m_gold))
    parts.append(add_box("SealStep", (0.72, 0.72, 0.16), (0, 0, 0.16), bevel=0.025, mat=m_stone))
    # Carved arch knob on top
    parts.append(add_box("KnobL", (0.14, 0.28, 0.24), (-0.18, 0, 0.34), bevel=0.02, mat=m_gold))
    parts.append(add_box("KnobR", (0.14, 0.28, 0.24), (0.18, 0, 0.34), bevel=0.02, mat=m_gold))
    parts.append(add_box("KnobTop", (0.50, 0.30, 0.14), (0, 0, 0.46), bevel=0.03, mat=m_gold))

    join_and_export(parts, "SM_HeavyWeight.fbx")


def build_stone_gate():
    clear_scene()
    m_wood = get_mat("Mat_GateWood", (0.42, 0.11, 0.09, 1.0))
    m_gold = get_mat("Mat_GateGold", (0.78, 0.60, 0.24, 1.0))
    m_frame = get_mat("Mat_GateFrame", (0.18, 0.19, 0.20, 1.0))

    parts = []
    # Double palace gate: 0.32m thick (X), 3.1m wide (Y), 3.8m tall (Z)
    parts.append(add_box("LeftLeaf", (0.24, 1.48, 3.66), (0, -0.76, 0), bevel=0.02, mat=m_wood))
    parts.append(add_box("RightLeaf", (0.24, 1.48, 3.66), (0, 0.76, 0), bevel=0.02, mat=m_wood))
    parts.append(add_box("TopBeam", (0.34, 3.12, 0.24), (0, 0, 1.80), bevel=0.02, mat=m_frame))
    parts.append(add_box("BottomBeam", (0.34, 3.12, 0.22), (0, 0, -1.80), bevel=0.02, mat=m_frame))

    # Decorative bronze door studs (门钉) on both sides
    for side_x in (-0.13, 0.13):
        for leaf_y in (-0.76, 0.76):
            for row_z in (-0.9, -0.45, 0.0, 0.45, 0.9):
                for col_dy in (-0.42, -0.14, 0.14, 0.42):
                    parts.append(add_cyl("Stud", 0.045, 0.04, 8, (side_x, leaf_y + col_dy, row_z), (0, math.pi / 2, 0), mat=m_gold))
            # Knocker ring plate
            parts.append(add_cyl("Knocker", 0.16, 0.05, 12, (side_x, leaf_y, -0.18), (0, math.pi / 2, 0), mat=m_gold))

    join_and_export(parts, "SM_StoneGate.fbx")


def build_final_altar():
    clear_scene()
    m_stone = get_mat("Mat_AltarStone", (0.20, 0.21, 0.23, 1.0))
    m_red = get_mat("Mat_AltarRed", (0.56, 0.13, 0.10, 1.0))
    m_gold = get_mat("Mat_AltarGold", (0.80, 0.62, 0.25, 1.0))

    parts = []
    # Grand tiered typesetting altar: 3.2 x 1.8 x 0.72m
    parts.append(add_box("Tier1", (3.20, 1.80, 0.24), (0, 0, -0.24), bevel=0.03, mat=m_stone))
    parts.append(add_box("Tier2", (2.86, 1.54, 0.28), (0, 0, 0.02), bevel=0.025, mat=m_red))
    parts.append(add_box("TopFrame", (2.96, 1.62, 0.14), (0, 0, 0.23), bevel=0.02, mat=m_gold))
    # Corner incense bollards
    for sx in (-1.45, 1.45):
        for sy in (-0.78, 0.78):
            parts.append(add_box("CornerPost", (0.22, 0.22, 0.72), (sx, sy, 0.02), bevel=0.02, mat=m_stone))
            parts.append(add_box("PostCap", (0.26, 0.26, 0.10), (sx, sy, 0.42), bevel=0.02, mat=m_gold))

    join_and_export(parts, "SM_FinalAltar.fbx")


def build_chinese_lantern():
    clear_scene()
    m_pillar = get_mat("Mat_LanternPillar", (0.56, 0.13, 0.10, 1.0))
    m_glow = get_mat("Mat_LanternPaper", (0.98, 0.68, 0.26, 1.0))
    m_gold = get_mat("Mat_LanternGold", (0.76, 0.58, 0.22, 1.0))

    parts = []
    # Stone pedestal + vermilion column + curved arm + hexagonal palace lantern (base at Z=0, top Z=3.2m)
    parts.append(add_box("StoneBase", (0.52, 0.52, 0.28), (0, 0, 0.14), bevel=0.03, mat=m_gold))
    parts.append(add_cyl("Column", 0.13, 2.75, 12, (0, 0, 1.65), (0, 0, 0), mat=m_pillar))
    parts.append(add_box("CrossArm", (0.75, 0.10, 0.10), (0.30, 0, 2.95), bevel=0.015, mat=m_pillar))
    parts.append(add_box("ArmTip", (0.14, 0.14, 0.16), (0.66, 0, 2.96), bevel=0.02, mat=m_gold))
    # Hanging hexagonal lantern at X=0.52, Z=2.55
    parts.append(add_cyl("HangCord", 0.018, 0.24, 6, (0.52, 0, 2.82), (0, 0, 0), mat=m_gold))
    parts.append(add_cyl("LanternCapTop", 0.30, 0.10, 6, (0.52, 0, 2.70), (0, 0, 0), mat=m_pillar))
    parts.append(add_cyl("LanternBody", 0.23, 0.44, 6, (0.52, 0, 2.44), (0, 0, 0), mat=m_glow))
    parts.append(add_cyl("LanternCapBot", 0.25, 0.08, 6, (0.52, 0, 2.19), (0, 0, 0), mat=m_gold))
    parts.append(add_cyl("Tassel", 0.03, 0.24, 6, (0.52, 0, 2.02), (0, 0, 0), mat=m_pillar))

    join_and_export(parts, "SM_ChineseLantern.fbx")


def build_arch_roof():
    clear_scene()
    m_tile = get_mat("Mat_RoofTile", (0.14, 0.16, 0.19, 1.0))
    m_red = get_mat("Mat_RoofBeam", (0.58, 0.14, 0.10, 1.0))
    m_gold = get_mat("Mat_RoofGold", (0.78, 0.60, 0.24, 1.0))

    parts = []
    # Grand Chinese arch roof: 1.8m deep (X), 5.2m wide (Y), ~1.1m tall (Z)
    parts.append(add_box("BeamBase", (0.70, 4.60, 0.34), (0, 0, 0.17), bevel=0.02, mat=m_red))
    parts.append(add_box("EaveLower", (1.65, 5.20, 0.14), (0, 0, 0.42), bevel=0.02, mat=m_tile))
    # Sloped pitched roof plates
    parts.append(add_box("SlopeFront", (1.05, 5.10, 0.12), (-0.42, 0, 0.72), (0, math.radians(-26), 0), bevel=0.015, mat=m_tile))
    parts.append(add_box("SlopeBack", (1.05, 5.10, 0.12), (0.42, 0, 0.72), (0, math.radians(26), 0), bevel=0.015, mat=m_tile))
    # Main ridge beam + upturned corner finials (鸱吻/翘角)
    parts.append(add_box("Ridge", (0.24, 5.30, 0.24), (0, 0, 1.00), bevel=0.02, mat=m_gold))
    for sy in (-2.55, 2.55):
        parts.append(add_box("Finial", (0.30, 0.24, 0.38), (0, sy, 1.18), (0, 0, 0), bevel=0.03, mat=m_gold))
        for sx in (-0.82, 0.82):
            parts.append(add_box("EaveTip", (0.32, 0.36, 0.14), (sx, sy * 1.02, 0.52), (math.radians(-18 if sy < 0 else 18), 0, 0), bevel=0.02, mat=m_gold))

    join_and_export(parts, "SM_ArchRoof.fbx")


def main():
    build_type_block()
    build_print_slot()
    build_wood_bridge()
    build_lift_platform()
    build_heavy_weight()
    build_stone_gate()
    build_final_altar()
    build_chinese_lantern()
    build_arch_roof()
    print("ALL_9_FBX_EXPORTED_SUCCESSFULLY")


main()
