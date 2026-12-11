import os
import unreal

FBX_DIR = r"C:\ProgramD\UEProject\finalwork\ArtAssets\FBX"
TEX_DIR = r"C:\ProgramD\UEProject\finalwork\ArtAssets\Textures"

MESH_DEST = "/Game/MovableType/Meshes"
TEX_DEST = "/Game/MovableType/Textures"
MAT_DEST = "/Game/MovableType/Materials"


def ensure_dir(path: str):
    if not unreal.EditorAssetLibrary.does_directory_exist(path):
        unreal.EditorAssetLibrary.make_directory(path)


def import_all_assets():
    ensure_dir(MESH_DEST)
    ensure_dir(TEX_DEST)
    ensure_dir(MAT_DEST)

    tasks = []

    # 1. Import FBX meshes
    for fname in sorted(os.listdir(FBX_DIR)):
        if not fname.lower().endswith(".fbx"):
            continue
        src = os.path.join(FBX_DIR, fname)
        task = unreal.AssetImportTask()
        task.filename = src
        task.destination_path = MESH_DEST
        task.destination_name = os.path.splitext(fname)[0]
        task.replace_existing = True
        task.automated = True
        task.save = True

        opts = unreal.FbxImportUI()
        opts.import_mesh = True
        opts.import_textures = False
        opts.import_materials = False
        opts.import_as_skeletal = False
        opts.static_mesh_import_data.combine_meshes = True
        opts.static_mesh_import_data.auto_generate_collision = True
        opts.static_mesh_import_data.convert_scene = True
        opts.static_mesh_import_data.force_front_x_axis = False
        opts.static_mesh_import_data.import_uniform_scale = 1.0
        task.options = opts
        tasks.append(task)

    # 2. Import PNG textures
    for fname in sorted(os.listdir(TEX_DIR)):
        if not fname.lower().endswith(".png"):
            continue
        src = os.path.join(TEX_DIR, fname)
        task = unreal.AssetImportTask()
        task.filename = src
        task.destination_path = TEX_DEST
        task.destination_name = os.path.splitext(fname)[0]
        task.replace_existing = True
        task.automated = True
        task.save = True
        tasks.append(task)

    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)

    # Set ComplexAsSimple collision on walkable/detailed meshes so railings & frames never block walking
    for complex_mesh_name in ("SM_WoodBridge", "SM_PrintSlot", "SM_FinalAltar", "SM_LiftPlatform"):
        mesh_path = f"{MESH_DEST}/{complex_mesh_name}"
        mesh = unreal.EditorAssetLibrary.load_asset(mesh_path)
        if mesh:
            body_setup = mesh.get_editor_property("body_setup")
            if body_setup:
                body_setup.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
                unreal.EditorAssetLibrary.save_loaded_asset(mesh)

    print("IMPORTED_ALL_FBX_AND_TEXTURES")


def create_or_recreate_material(name: str):
    path = f"{MAT_DEST}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        mat = unreal.EditorAssetLibrary.load_asset(path)
        unreal.MaterialEditingLibrary.delete_all_material_expressions(mat)
        return mat
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, MAT_DEST, unreal.Material, unreal.MaterialFactoryNew())


def create_or_update_mi(name: str, parent_mat, scalars=None, vectors=None, textures=None):
    path = f"{MAT_DEST}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        mi = unreal.EditorAssetLibrary.load_asset(path)
    else:
        mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            name, MAT_DEST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()
        )
    unreal.MaterialEditingLibrary.set_material_instance_parent(mi, parent_mat)
    for k, v in (scalars or {}).items():
        unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, k, float(v))
    for k, v in (vectors or {}).items():
        unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(
            mi, k, unreal.LinearColor(v[0], v[1], v[2], v[3] if len(v) > 3 else 1.0)
        )
    for k, tex in (textures or {}).items():
        if tex:
            unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(mi, k, tex)
    unreal.MaterialEditingLibrary.update_material_instance(mi)
    unreal.EditorAssetLibrary.save_loaded_asset(mi)
    return mi


def build_materials():
    mel = unreal.MaterialEditingLibrary

    # 1. M_MT_WoodBody (supports HighlightIntensity glow when player looks at block)
    m_wood = create_or_recreate_material("M_MT_WoodBody")
    base_col = mel.create_material_expression(m_wood, unreal.MaterialExpressionVectorParameter, -450, -100)
    base_col.set_editor_property("parameter_name", "BaseTint")
    base_col.set_editor_property("default_value", unreal.LinearColor(0.24, 0.12, 0.06, 1.0))
    mel.connect_material_property(base_col, "", unreal.MaterialProperty.MP_BASE_COLOR)

    rough = mel.create_material_expression(m_wood, unreal.MaterialExpressionConstant, -450, 80)
    rough.r = 0.58
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)

    hl = mel.create_material_expression(m_wood, unreal.MaterialExpressionScalarParameter, -500, 220)
    hl.set_editor_property("parameter_name", "HighlightIntensity")
    hl.set_editor_property("default_value", 0.0)

    hl_col = mel.create_material_expression(m_wood, unreal.MaterialExpressionVectorParameter, -500, 340)
    hl_col.set_editor_property("parameter_name", "AccentColor")
    hl_col.set_editor_property("default_value", unreal.LinearColor(0.86, 0.56, 0.20, 1.0))

    mul_hl = mel.create_material_expression(m_wood, unreal.MaterialExpressionMultiply, -240, 260)
    mel.connect_material_expressions(hl, "", mul_hl, "A")
    mel.connect_material_expressions(hl_col, "", mul_hl, "B")

    mul_boost = mel.create_material_expression(m_wood, unreal.MaterialExpressionMultiply, -100, 260)
    mul_boost.set_editor_property("const_b", 0.9)
    mel.connect_material_expressions(mul_hl, "", mul_boost, "A")
    mel.connect_material_property(mul_boost, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    mel.recompile_material(m_wood)
    unreal.EditorAssetLibrary.save_loaded_asset(m_wood)

    # 2. M_MT_GlyphFace (Carved Chinese calligraphy face with emissive stroke glow)
    m_glyph = create_or_recreate_material("M_MT_GlyphFace")
    t_diff = mel.create_material_expression(m_glyph, unreal.MaterialExpressionTextureSampleParameter2D, -520, -140)
    t_diff.set_editor_property("parameter_name", "GlyphTexture")
    default_diff = unreal.EditorAssetLibrary.load_asset(f"{TEX_DEST}/T_Glyph_Bridge_D")
    if default_diff:
        t_diff.texture = default_diff
    mel.connect_material_property(t_diff, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)

    t_mask = mel.create_material_expression(m_glyph, unreal.MaterialExpressionTextureSampleParameter2D, -520, 140)
    t_mask.set_editor_property("parameter_name", "GlyphMask")
    default_mask = unreal.EditorAssetLibrary.load_asset(f"{TEX_DEST}/T_Glyph_Bridge_M")
    if default_mask:
        t_mask.texture = default_mask

    g_col = mel.create_material_expression(m_glyph, unreal.MaterialExpressionVectorParameter, -520, 380)
    g_col.set_editor_property("parameter_name", "GlowColor")
    g_col.set_editor_property("default_value", unreal.LinearColor(1.4, 0.32, 0.20, 1.0))

    mul_em = mel.create_material_expression(m_glyph, unreal.MaterialExpressionMultiply, -220, 220)
    mel.connect_material_expressions(t_mask, "R", mul_em, "A")
    mel.connect_material_expressions(g_col, "", mul_em, "B")
    mel.connect_material_property(mul_em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    g_rough = mel.create_material_expression(m_glyph, unreal.MaterialExpressionConstant, -220, 40)
    g_rough.r = 0.42
    mel.connect_material_property(g_rough, "", unreal.MaterialProperty.MP_ROUGHNESS)

    mel.recompile_material(m_glyph)
    unreal.EditorAssetLibrary.save_loaded_asset(m_glyph)

    # 4 Glyph Material Instances
    glyph_configs = {
        "Bridge": ((1.6, 0.35, 0.22), "T_Glyph_Bridge_D", "T_Glyph_Bridge_M"),
        "Lift":   ((0.30, 1.45, 1.15), "T_Glyph_Lift_D",   "T_Glyph_Lift_M"),
        "Heavy":  ((1.75, 1.25, 0.35), "T_Glyph_Heavy_D",  "T_Glyph_Heavy_M"),
        "Seal":   ((2.10, 0.30, 0.18), "T_Glyph_Seal_D",   "T_Glyph_Seal_M"),
    }
    mi_glyphs = {}
    for key, (glow_rgb, diff_n, mask_n) in glyph_configs.items():
        mi_glyphs[key] = create_or_update_mi(
            f"MI_Glyph_{key}",
            m_glyph,
            vectors={"GlowColor": glow_rgb},
            textures={
                "GlyphTexture": unreal.EditorAssetLibrary.load_asset(f"{TEX_DEST}/{diff_n}"),
                "GlyphMask": unreal.EditorAssetLibrary.load_asset(f"{TEX_DEST}/{mask_n}"),
            },
        )

    # 3. M_MT_InkDissolve (Masked organic noise dissolve + glowing ink/vermilion edge!)
    m_dissolve = create_or_recreate_material("M_MT_InkDissolve")
    m_dissolve.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m_dissolve.set_editor_property("two_sided", True)

    d_base = mel.create_material_expression(m_dissolve, unreal.MaterialExpressionVectorParameter, -540, -240)
    d_base.set_editor_property("parameter_name", "BaseTint")
    d_base.set_editor_property("default_value", unreal.LinearColor(0.32, 0.17, 0.10, 1.0))
    mel.connect_material_property(d_base, "", unreal.MaterialProperty.MP_BASE_COLOR)

    d_rough = mel.create_material_expression(m_dissolve, unreal.MaterialExpressionConstant, -540, -80)
    d_rough.r = 0.62
    mel.connect_material_property(d_rough, "", unreal.MaterialProperty.MP_ROUGHNESS)

    d_alpha = mel.create_material_expression(m_dissolve, unreal.MaterialExpressionScalarParameter, -760, 140)
    d_alpha.set_editor_property("parameter_name", "DissolveAmount")
    d_alpha.set_editor_property("default_value", 1.0)

    # Scale DissolveAmount to [-0.15 .. 1.35] so 0 is fully hidden and 1 is fully solid
    d_mul = mel.create_material_expression(m_dissolve, unreal.MaterialExpressionMultiply, -580, 140)
    d_mul.set_editor_property("const_b", 1.5)
    mel.connect_material_expressions(d_alpha, "", d_mul, "A")

    d_sub_bias = mel.create_material_expression(m_dissolve, unreal.MaterialExpressionSubtract, -440, 140)
    d_sub_bias.set_editor_property("const_b", 0.15)
    mel.connect_material_expressions(d_mul, "", d_sub_bias, "A")

    # World-space ink noise [0..1]
    noise = mel.create_material_expression(m_dissolve, unreal.MaterialExpressionNoise, -720, 320)
    noise.set_editor_property("scale", 0.015)
    noise.set_editor_property("levels", 3)
    noise.set_editor_property("output_min", 0.0)
    noise.set_editor_property("output_max", 1.0)

    # Mask = scaled_alpha - noise
    mask_sub = mel.create_material_expression(m_dissolve, unreal.MaterialExpressionSubtract, -280, 220)
    mel.connect_material_expressions(d_sub_bias, "", mask_sub, "A")
    mel.connect_material_expressions(noise, "", mask_sub, "B")
    mel.connect_material_property(mask_sub, "", unreal.MaterialProperty.MP_OPACITY_MASK)

    # Glowing edge near clip threshold (0.333): 1 - saturate(abs(mask - 0.333) / 0.12)
    edge_diff = mel.create_material_expression(m_dissolve, unreal.MaterialExpressionSubtract, -140, 360)
    edge_diff.set_editor_property("const_b", 0.333)
    mel.connect_material_expressions(mask_sub, "", edge_diff, "A")

    edge_abs = mel.create_material_expression(m_dissolve, unreal.MaterialExpressionAbs, 0, 360)
    mel.connect_material_expressions(edge_diff, "", edge_abs, "")

    edge_div = mel.create_material_expression(m_dissolve, unreal.MaterialExpressionDivide, 130, 360)
    edge_div.set_editor_property("const_b", 0.14)
    mel.connect_material_expressions(edge_abs, "", edge_div, "A")

    edge_sat = mel.create_material_expression(m_dissolve, unreal.MaterialExpressionSaturate, 270, 360)
    mel.connect_material_expressions(edge_div, "", edge_sat, "")

    edge_inv = mel.create_material_expression(m_dissolve, unreal.MaterialExpressionOneMinus, 400, 360)
    mel.connect_material_expressions(edge_sat, "", edge_inv, "")

    edge_col = mel.create_material_expression(m_dissolve, unreal.MaterialExpressionVectorParameter, 270, 500)
    edge_col.set_editor_property("parameter_name", "EdgeGlowColor")
    edge_col.set_editor_property("default_value", unreal.LinearColor(3.5, 0.72, 0.22, 1.0))

    edge_em = mel.create_material_expression(m_dissolve, unreal.MaterialExpressionMultiply, 540, 420)
    mel.connect_material_expressions(edge_inv, "", edge_em, "A")
    mel.connect_material_expressions(edge_col, "", edge_em, "B")
    mel.connect_material_property(edge_em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    mel.recompile_material(m_dissolve)
    unreal.EditorAssetLibrary.save_loaded_asset(m_dissolve)

    mi_dissolve_bridge = create_or_update_mi(
        "MI_InkDissolve_Bridge", m_dissolve,
        scalars={"DissolveAmount": 1.0},
        vectors={"BaseTint": (0.35, 0.18, 0.10), "EdgeGlowColor": (3.8, 0.85, 0.25)},
    )
    mi_dissolve_bridge_red = create_or_update_mi(
        "MI_InkDissolve_BridgeRed", m_dissolve,
        scalars={"DissolveAmount": 1.0},
        vectors={"BaseTint": (0.56, 0.13, 0.10), "EdgeGlowColor": (3.8, 0.85, 0.25)},
    )
    mi_dissolve_heavy = create_or_update_mi(
        "MI_InkDissolve_Heavy", m_dissolve,
        scalars={"DissolveAmount": 1.0},
        vectors={"BaseTint": (0.16, 0.17, 0.19), "EdgeGlowColor": (3.4, 2.2, 0.45)},
    )

    # 4. M_MT_XuanPaperTex (for PrintSlot desk paper with InkActive glow)
    m_paper = create_or_recreate_material("M_MT_XuanPaperTex")
    tp = mel.create_material_expression(m_paper, unreal.MaterialExpressionTextureSample, -480, -100)
    tp.texture = unreal.EditorAssetLibrary.load_asset(f"{TEX_DEST}/T_XuanPaper_D")
    mel.connect_material_property(tp, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)

    pr = mel.create_material_expression(m_paper, unreal.MaterialExpressionConstant, -480, 120)
    pr.r = 0.78
    mel.connect_material_property(pr, "", unreal.MaterialProperty.MP_ROUGHNESS)

    ink_act = mel.create_material_expression(m_paper, unreal.MaterialExpressionScalarParameter, -520, 240)
    ink_act.set_editor_property("parameter_name", "InkActive")
    ink_act.set_editor_property("default_value", 0.0)

    ink_hl = mel.create_material_expression(m_paper, unreal.MaterialExpressionScalarParameter, -520, 340)
    ink_hl.set_editor_property("parameter_name", "HighlightIntensity")
    ink_hl.set_editor_property("default_value", 0.0)

    ink_add = mel.create_material_expression(m_paper, unreal.MaterialExpressionAdd, -340, 280)
    mel.connect_material_expressions(ink_act, "", ink_add, "A")
    mel.connect_material_expressions(ink_hl, "", ink_add, "B")

    ink_col = mel.create_material_expression(m_paper, unreal.MaterialExpressionVectorParameter, -340, 420)
    ink_col.set_editor_property("parameter_name", "InkColor")
    ink_col.set_editor_property("default_value", unreal.LinearColor(0.88, 0.52, 0.22, 1.0))

    ink_em = mel.create_material_expression(m_paper, unreal.MaterialExpressionMultiply, -150, 320)
    mel.connect_material_expressions(ink_add, "", ink_em, "A")
    mel.connect_material_expressions(ink_col, "", ink_em, "B")

    ink_scale = mel.create_material_expression(m_paper, unreal.MaterialExpressionMultiply, -10, 320)
    ink_scale.set_editor_property("const_b", 0.45)
    mel.connect_material_expressions(ink_em, "", ink_scale, "A")
    mel.connect_material_property(ink_scale, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    mel.recompile_material(m_paper)
    unreal.EditorAssetLibrary.save_loaded_asset(m_paper)

    # 5. M_MT_VictoryScroll (illuminated "活字成篇" ancient scroll)
    m_scroll = create_or_recreate_material("M_MT_VictoryScroll")
    ts = mel.create_material_expression(m_scroll, unreal.MaterialExpressionTextureSample, -420, 0)
    ts.texture = unreal.EditorAssetLibrary.load_asset(f"{TEX_DEST}/T_VictoryScroll_D")
    mel.connect_material_property(ts, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)

    sm = mel.create_material_expression(m_scroll, unreal.MaterialExpressionMultiply, -150, 140)
    sm.set_editor_property("const_b", 0.55)
    mel.connect_material_expressions(ts, "RGB", sm, "A")
    mel.connect_material_property(sm, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    mel.recompile_material(m_scroll)
    unreal.EditorAssetLibrary.save_loaded_asset(m_scroll)

    print("BUILT_ALL_DAY2_MATERIALS")
    return {
        "wood": m_wood,
        "glyphs": mi_glyphs,
        "dissolve_bridge": mi_dissolve_bridge,
        "dissolve_bridge_red": mi_dissolve_bridge_red,
        "dissolve_heavy": mi_dissolve_heavy,
        "paper": m_paper,
        "scroll": m_scroll,
    }


def apply_art_to_level(mats):
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = eas.get_all_level_actors()

    def load_mesh(name):
        return unreal.EditorAssetLibrary.load_asset(f"{MESH_DEST}/{name}")

    def load_mat(name):
        return unreal.EditorAssetLibrary.load_asset(f"{MAT_DEST}/{name}")

    sm_block = load_mesh("SM_TypeBlock")
    sm_slot = load_mesh("SM_PrintSlot")
    sm_bridge = load_mesh("SM_WoodBridge")
    sm_lift = load_mesh("SM_LiftPlatform")
    sm_heavy = load_mesh("SM_HeavyWeight")
    sm_gate = load_mesh("SM_StoneGate")
    sm_altar = load_mesh("SM_FinalAltar")
    sm_lantern = load_mesh("SM_ChineseLantern")
    sm_roof = load_mesh("SM_ArchRoof")

    m_wall = load_mat("M_MT_CourtyardWall")
    m_pillar = load_mat("M_MT_VermilionPillar")
    m_gold = load_mat("M_MT_GoldTrim")
    m_lantern_glow = load_mat("M_MT_LanternGlow")
    m_floor = load_mat("M_MT_StoneFloor")
    m_wood_flat = load_mat("M_MT_WarmWood")

    char_enum = getattr(unreal, "MTCharType", None) or getattr(unreal, "EMTCharType")
    char_to_key = {
        char_enum.BRIDGE: "Bridge",
        char_enum.LIFT:   "Lift",
        char_enum.HEAVY:  "Heavy",
        char_enum.SEAL:   "Seal",
    }

    lantern_positions = []
    to_delete = []

    for a in actors:
        label = a.get_actor_label()
        cls_name = a.get_class().get_name()

        # 1. TypeBlock -> SM_TypeBlock + Carved Calligraphy Material on Slot 1
        if cls_name == "MTTypeBlock":
            a.block_mesh.set_static_mesh(sm_block)
            a.block_mesh.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
            a.block_mesh.set_material(0, mats["wood"])
            ctype = a.get_editor_property("char_type")
            gkey = char_to_key.get(ctype, "Bridge")
            a.block_mesh.set_material(1, mats["glyphs"][gkey])
            # Hide whitebox world text widget now that real carved calligraphy is on top!
            a.set_editor_property("b_show_world_glyph_widget", False) if hasattr(a, "b_show_world_glyph_widget") else a.set_editor_property("show_world_glyph_widget", False)
            # Lower slightly so carved block sits cleanly on pedestal
            loc = a.get_actor_location()
            a.set_actor_location(unreal.Vector(loc.x, loc.y, loc.z - 2.0), False, False)

        # 2. PrintSlot -> SM_PrintSlot + Xuan Paper texture
        elif cls_name == "MTPrintSlot":
            a.desk_mesh.set_static_mesh(sm_slot)
            a.desk_mesh.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
            a.desk_mesh.set_material(0, mats["wood"])
            a.desk_mesh.set_material(1, m_gold)
            a.desk_mesh.set_material(2, m_floor)
            a.paper_mesh.set_relative_location(unreal.Vector(0.0, 0.0, 45.5), False, False)
            a.paper_mesh.set_relative_scale3d(unreal.Vector(0.74, 0.74, 0.015))
            a.paper_mesh.set_material(0, mats["paper"])
            a.block_snap_point.set_relative_location(unreal.Vector(0.0, 0.0, 58.0), False, False)
            a.slot_hint_widget_comp.set_relative_location(unreal.Vector(0.0, 0.0, 108.0), False, False)

        # 3. BridgeMechanism -> SM_WoodBridge + M_MT_InkDissolve
        elif cls_name == "MTBridgeMechanism":
            a.bridge_mesh.set_static_mesh(sm_bridge)
            a.bridge_mesh.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
            a.bridge_mesh.set_material(0, mats["dissolve_bridge"])
            a.bridge_mesh.set_material(1, mats["dissolve_bridge_red"])

        # 4. LiftMechanism -> SM_LiftPlatform
        elif cls_name == "MTLiftMechanism":
            a.platform_mesh.set_static_mesh(sm_lift)
            a.platform_mesh.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
            a.platform_mesh.set_material(0, m_wall)
            a.platform_mesh.set_material(1, m_gold)

        # 5. HeavyGateMechanism -> SM_HeavyWeight + SM_StoneGate
        elif cls_name == "MTHeavyGateMechanism":
            a.heavy_weight_mesh.set_static_mesh(sm_heavy)
            a.heavy_weight_mesh.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
            a.heavy_weight_mesh.set_material(0, mats["dissolve_heavy"])
            a.heavy_weight_mesh.set_material(1, m_gold)
            a.gate_mesh.set_static_mesh(sm_gate)
            a.gate_mesh.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
            a.gate_mesh.set_material(0, m_pillar)
            a.gate_mesh.set_material(1, m_gold)
            a.gate_mesh.set_material(2, m_wall)

        # 6. FinalAltar -> SM_FinalAltar
        elif cls_name == "MTFinalAltar":
            a.altar_mesh.set_static_mesh(sm_altar)
            a.altar_mesh.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
            a.altar_mesh.set_material(0, m_wall)
            a.altar_mesh.set_material(1, m_pillar)
            a.altar_mesh.set_material(2, m_gold)

        # 7. Victory Scroll Backdrop -> illuminated calligraphy scroll
        elif label == "R3_VictoryScrollBackdrop":
            a.static_mesh_component.set_material(0, mats["scroll"])

        # Collect old greybox lantern cube pillars/lamps to replace with SM_ChineseLantern
        elif "_Lantern_" in label and (label.endswith("_Pillar") or label.endswith("_Lamp")):
            if label.endswith("_Pillar"):
                loc = a.get_actor_location()
                # Determine base Z from pillar center & scale
                sc = a.get_actor_scale3d()
                base_z = loc.z - sc.z * 50.0
                lantern_positions.append((label.replace("_Pillar", ""), loc.x, loc.y, base_z))
            to_delete.append(a)

        # Remove old arch roofs if re-running
        elif label.startswith("ArchRoof_"):
            to_delete.append(a)
        elif label.startswith("SM_Lantern_"):
            to_delete.append(a)

    for a in to_delete:
        eas.destroy_actor(a)

    # Spawn SM_ChineseLantern at every lantern spot (pointing inward toward Y=0)
    for name, lx, ly, lz in lantern_positions:
        yaw = 90.0 if ly < 0 else -90.0
        la = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(lx, ly, lz), unreal.Rotator(0, yaw, 0))
        la.set_actor_label(f"SM_Lantern_{name}")
        la.static_mesh_component.set_static_mesh(sm_lantern)
        la.static_mesh_component.set_material(0, m_pillar)
        la.static_mesh_component.set_material(1, m_lantern_glow)
        la.static_mesh_component.set_material(2, m_gold)

    # Crown all courtyard archways & central altar with SM_ArchRoof!
    roof_placements = [
        ("ArchRoof_R1_R2",     (1800, 0, 445),    (0, 0, 0),   (1.0, 1.0, 1.0)),
        ("ArchRoof_R2_R3",     (3900, 0, 725),    (0, 0, 0),   (1.05, 1.05, 1.05)),
        ("ArchRoof_R3_Vault",  (4950, -450, 400), (0, 0, 90),  (0.95, 0.95, 0.95)),
        ("ArchRoof_R3_Altar",  (6020, 0, 470),    (0, 0, 0),   (1.15, 1.35, 1.15)),
    ]
    for rname, rloc, rrot, rsc in roof_placements:
        ra = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*rloc), unreal.Rotator(*rrot))
        ra.set_actor_label(rname)
        ra.static_mesh_component.set_static_mesh(sm_roof)
        ra.set_actor_scale3d(unreal.Vector(*rsc))
        ra.static_mesh_component.set_material(0, m_wall)
        ra.static_mesh_component.set_material(1, m_pillar)
        ra.static_mesh_component.set_material(2, m_gold)

    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    print("DAY2_ART_APPLIED_AND_SAVED")


def main():
    import_all_assets()
    mats = build_materials()
    apply_art_to_level(mats)


main()
