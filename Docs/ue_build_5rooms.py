import os
import unreal

MAP_PATH = "/Game/MovableType/Maps/L_MovableType"
TEX_DIR = r"C:\ProgramD\UEProject\finalwork\ArtAssets\Textures"
MESH_DEST = "/Game/MovableType/Meshes"
TEX_DEST = "/Game/MovableType/Textures"
MAT_DEST = "/Game/MovableType/Materials"
AUDIO_DEST = "/Game/MovableType/Audio"
VFX_DEST = "/Game/MovableType/VFX"
CUBE_PATH = "/Engine/BasicShapes/Cube.Cube"
PLANE_PATH = "/Engine/BasicShapes/Plane.Plane"


def import_new_textures():
    tasks = []
    wanted = (
        "T_StoneFloor_D.png", "T_StoneFloor_N.png",
        "T_CourtyardWall_D.png", "T_CourtyardWall_N.png",
        "T_InkWater_N.png",
        "T_Plaque_R1_D.png", "T_Plaque_R2_D.png", "T_Plaque_R3_D.png",
        "T_Plaque_R4_D.png", "T_Plaque_R5_D.png",
    )
    for fname in wanted:
        src = os.path.join(TEX_DIR, fname)
        if not os.path.exists(src):
            continue
        t = unreal.AssetImportTask()
        t.filename = src
        t.destination_path = TEX_DEST
        t.destination_name = os.path.splitext(fname)[0]
        t.replace_existing = True
        t.automated = True
        t.save = True
        tasks.append(t)
    if tasks:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)

    # Set normal map compression cleanly
    for nname in ("T_StoneFloor_N", "T_CourtyardWall_N", "T_InkWater_N"):
        tex = unreal.EditorAssetLibrary.load_asset(f"{TEX_DEST}/{nname}")
        if tex:
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
            tex.set_editor_property("srgb", False)
            unreal.EditorAssetLibrary.save_loaded_asset(tex, only_if_is_dirty=False)


def recreate_mat(name):
    path = f"{MAT_DEST}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        mat = unreal.EditorAssetLibrary.load_asset(path)
        unreal.MaterialEditingLibrary.delete_all_material_expressions(mat)
        return mat
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, MAT_DEST, unreal.Material, unreal.MaterialFactoryNew()
    )


def upgrade_environment_materials():
    mel = unreal.MaterialEditingLibrary

    # 1. M_MT_StoneFloor (World-aligned XY tiling so every courtyard floor has crisp unstretched bluestone flagstones)
    m_floor = recreate_mat("M_MT_StoneFloor")
    wp = mel.create_material_expression(m_floor, unreal.MaterialExpressionWorldPosition, -780, 0)
    mask_xy = mel.create_material_expression(m_floor, unreal.MaterialExpressionComponentMask, -580, 0)
    mask_xy.set_editor_property("r", True)
    mask_xy.set_editor_property("g", True)
    mask_xy.set_editor_property("b", False)
    mel.connect_material_expressions(wp, "", mask_xy, "")
    div_uv = mel.create_material_expression(m_floor, unreal.MaterialExpressionDivide, -420, 0)
    div_uv.set_editor_property("const_b", 260.0)
    mel.connect_material_expressions(mask_xy, "", div_uv, "A")

    ts_d = mel.create_material_expression(m_floor, unreal.MaterialExpressionTextureSample, -220, -120)
    ts_d.texture = unreal.EditorAssetLibrary.load_asset(f"{TEX_DEST}/T_StoneFloor_D")
    mel.connect_material_expressions(div_uv, "", ts_d, "UVs")
    mel.connect_material_property(ts_d, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)

    ts_n = mel.create_material_expression(m_floor, unreal.MaterialExpressionTextureSample, -220, 140)
    ts_n.texture = unreal.EditorAssetLibrary.load_asset(f"{TEX_DEST}/T_StoneFloor_N")
    ts_n.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    mel.connect_material_expressions(div_uv, "", ts_n, "UVs")
    mel.connect_material_property(ts_n, "RGB", unreal.MaterialProperty.MP_NORMAL)

    rf = mel.create_material_expression(m_floor, unreal.MaterialExpressionConstant, -220, 340)
    rf.r = 0.72
    mel.connect_material_property(rf, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m_floor)
    unreal.EditorAssetLibrary.save_loaded_asset(m_floor, only_if_is_dirty=False)

    # 2. M_MT_CourtyardWall (World-aligned U=(X+Y)/220, V=Z/220 so no brick wall stretches!)
    m_wall = recreate_mat("M_MT_CourtyardWall")
    wpw = mel.create_material_expression(m_wall, unreal.MaterialExpressionWorldPosition, -900, 0)
    mx = mel.create_material_expression(m_wall, unreal.MaterialExpressionComponentMask, -700, -120)
    mx.set_editor_property("r", True); mx.set_editor_property("g", False); mx.set_editor_property("b", False)
    my = mel.create_material_expression(m_wall, unreal.MaterialExpressionComponentMask, -700, 0)
    my.set_editor_property("r", False); my.set_editor_property("g", True); my.set_editor_property("b", False)
    mz = mel.create_material_expression(m_wall, unreal.MaterialExpressionComponentMask, -700, 120)
    mz.set_editor_property("r", False); mz.set_editor_property("g", False); mz.set_editor_property("b", True)
    mel.connect_material_expressions(wpw, "", mx, "")
    mel.connect_material_expressions(wpw, "", my, "")
    mel.connect_material_expressions(wpw, "", mz, "")

    add_xy = mel.create_material_expression(m_wall, unreal.MaterialExpressionAdd, -540, -60)
    mel.connect_material_expressions(mx, "", add_xy, "A")
    mel.connect_material_expressions(my, "", add_xy, "B")

    app_uv = mel.create_material_expression(m_wall, unreal.MaterialExpressionAppendVector, -400, 20)
    mel.connect_material_expressions(add_xy, "", app_uv, "A")
    mel.connect_material_expressions(mz, "", app_uv, "B")

    div_w = mel.create_material_expression(m_wall, unreal.MaterialExpressionDivide, -260, 20)
    div_w.set_editor_property("const_b", 220.0)
    mel.connect_material_expressions(app_uv, "", div_w, "A")

    tw_d = mel.create_material_expression(m_wall, unreal.MaterialExpressionTextureSample, -60, -120)
    tw_d.texture = unreal.EditorAssetLibrary.load_asset(f"{TEX_DEST}/T_CourtyardWall_D")
    mel.connect_material_expressions(div_w, "", tw_d, "UVs")
    mel.connect_material_property(tw_d, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)

    tw_n = mel.create_material_expression(m_wall, unreal.MaterialExpressionTextureSample, -60, 140)
    tw_n.texture = unreal.EditorAssetLibrary.load_asset(f"{TEX_DEST}/T_CourtyardWall_N")
    tw_n.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    mel.connect_material_expressions(div_w, "", tw_n, "UVs")
    mel.connect_material_property(tw_n, "RGB", unreal.MaterialProperty.MP_NORMAL)

    rw = mel.create_material_expression(m_wall, unreal.MaterialExpressionConstant, -60, 340)
    rw.r = 0.84
    mel.connect_material_property(rw, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m_wall)
    unreal.EditorAssetLibrary.save_loaded_asset(m_wall, only_if_is_dirty=False)

    # 3. M_MT_InkWater (Animated dual-panner ink-pond water with crisp reflections!)
    m_water = recreate_mat("M_MT_InkWater")
    w_col = mel.create_material_expression(m_water, unreal.MaterialExpressionConstant3Vector, -300, -200)
    w_col.constant = unreal.LinearColor(0.018, 0.045, 0.058, 1.0)
    mel.connect_material_property(w_col, "", unreal.MaterialProperty.MP_BASE_COLOR)

    w_rough = mel.create_material_expression(m_water, unreal.MaterialExpressionConstant, -300, -40)
    w_rough.r = 0.07
    mel.connect_material_property(w_rough, "", unreal.MaterialProperty.MP_ROUGHNESS)

    w_spec = mel.create_material_expression(m_water, unreal.MaterialExpressionConstant, -300, 60)
    w_spec.r = 0.85
    mel.connect_material_property(w_spec, "", unreal.MaterialProperty.MP_SPECULAR)

    w_pos = mel.create_material_expression(m_water, unreal.MaterialExpressionWorldPosition, -920, 220)
    w_xy = mel.create_material_expression(m_water, unreal.MaterialExpressionComponentMask, -740, 220)
    w_xy.set_editor_property("r", True); w_xy.set_editor_property("g", True); w_xy.set_editor_property("b", False)
    mel.connect_material_expressions(w_pos, "", w_xy, "")
    w_div = mel.create_material_expression(m_water, unreal.MaterialExpressionDivide, -580, 220)
    w_div.set_editor_property("const_b", 320.0)
    mel.connect_material_expressions(w_xy, "", w_div, "A")

    pan1 = mel.create_material_expression(m_water, unreal.MaterialExpressionPanner, -420, 160)
    pan1.set_editor_property("speed_x", 0.045)
    pan1.set_editor_property("speed_y", 0.025)
    mel.connect_material_expressions(w_div, "", pan1, "Coordinate")

    pan2 = mel.create_material_expression(m_water, unreal.MaterialExpressionPanner, -420, 320)
    pan2.set_editor_property("speed_x", -0.032)
    pan2.set_editor_property("speed_y", 0.040)
    mel.connect_material_expressions(w_div, "", pan2, "Coordinate")

    wn1 = mel.create_material_expression(m_water, unreal.MaterialExpressionTextureSample, -220, 140)
    wn1.texture = unreal.EditorAssetLibrary.load_asset(f"{TEX_DEST}/T_InkWater_N")
    wn1.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    mel.connect_material_expressions(pan1, "", wn1, "UVs")

    wn2 = mel.create_material_expression(m_water, unreal.MaterialExpressionTextureSample, -220, 340)
    wn2.texture = unreal.EditorAssetLibrary.load_asset(f"{TEX_DEST}/T_InkWater_N")
    wn2.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    mel.connect_material_expressions(pan2, "", wn2, "UVs")

    lerp_n = mel.create_material_expression(m_water, unreal.MaterialExpressionLinearInterpolate, 20, 220)
    lerp_n.set_editor_property("const_alpha", 0.5)
    mel.connect_material_expressions(wn1, "RGB", lerp_n, "A")
    mel.connect_material_expressions(wn2, "RGB", lerp_n, "B")
    mel.connect_material_property(lerp_n, "", unreal.MaterialProperty.MP_NORMAL)

    mel.recompile_material(m_water)
    unreal.EditorAssetLibrary.save_loaded_asset(m_water, only_if_is_dirty=False)

    # 4. Five Calligraphy Plaque Materials
    plaque_mats = {}
    for key in ("R1", "R2", "R3", "R4", "R5"):
        mp = recreate_mat(f"M_MT_Plaque_{key}")
        tp = mel.create_material_expression(mp, unreal.MaterialExpressionTextureSample, -380, 0)
        tp.texture = unreal.EditorAssetLibrary.load_asset(f"{TEX_DEST}/T_Plaque_{key}_D")
        mel.connect_material_property(tp, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
        em = mel.create_material_expression(mp, unreal.MaterialExpressionMultiply, -120, 140)
        em.set_editor_property("const_b", 0.28)
        mel.connect_material_expressions(tp, "RGB", em, "A")
        mel.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        mel.recompile_material(mp)
        unreal.EditorAssetLibrary.save_loaded_asset(mp, only_if_is_dirty=False)
        plaque_mats[key] = mp

    print("UPGRADED_ENV_MATERIALS_AND_PLAQUES")
    return plaque_mats


def build_5_rooms(plaque_mats):
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if unreal.EditorAssetLibrary.does_asset_exist(MAP_PATH):
        les.load_level(MAP_PATH)
    else:
        les.new_level(MAP_PATH)

    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    keep_classes = {"WorldSettings", "Brush", "DefaultPhysicsVolume", "GameplayDebuggerCategoryReplicator"}
    for old_actor in list(eas.get_all_level_actors()):
        if old_actor and old_actor.get_class().get_name() not in keep_classes:
            eas.destroy_actor(old_actor)

    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    gm_cls = unreal.load_class(None, "/Script/finalwork.MTGameMode")
    if gm_cls:
        world.get_world_settings().set_editor_property("default_game_mode", gm_cls)

    char_enum = getattr(unreal, "MTCharType", None) or getattr(unreal, "EMTCharType")

    # Load sculpted meshes
    def lm(name): return unreal.EditorAssetLibrary.load_asset(f"{MESH_DEST}/{name}")
    def lmat(name): return unreal.EditorAssetLibrary.load_asset(f"{MAT_DEST}/{name}")

    sm_block   = lm("SM_TypeBlock")
    sm_slot    = lm("SM_PrintSlot")
    sm_bridge  = lm("SM_WoodBridge")
    sm_lift    = lm("SM_LiftPlatform")
    sm_heavy   = lm("SM_HeavyWeight")
    sm_gate    = lm("SM_StoneGate")
    sm_altar   = lm("SM_FinalAltar")
    sm_lantern = lm("SM_ChineseLantern")
    sm_roof    = lm("SM_ArchRoof")
    sm_rack    = lm("SM_TypeRack")
    sm_cube    = unreal.load_asset(CUBE_PATH)
    sm_plane   = unreal.load_asset(PLANE_PATH)

    # Load materials
    m_floor   = lmat("M_MT_StoneFloor")
    m_wall    = lmat("M_MT_CourtyardWall")
    m_wood    = lmat("M_MT_WoodBody")
    m_pillar  = lmat("M_MT_VermilionPillar")
    m_gold    = lmat("M_MT_GoldTrim")
    m_water   = lmat("M_MT_InkWater")
    m_paper   = lmat("M_MT_XuanPaperTex")
    m_lglow   = lmat("M_MT_LanternGlow")
    m_scroll  = lmat("M_MT_VictoryScroll")
    m_d_br0   = lmat("MI_InkDissolve_Bridge")
    m_d_br1   = lmat("MI_InkDissolve_BridgeRed")
    m_d_hvy   = lmat("MI_InkDissolve_Heavy")
    mi_glyphs = {
        char_enum.BRIDGE: lmat("MI_Glyph_Bridge"),
        char_enum.LIFT:   lmat("MI_Glyph_Lift"),
        char_enum.HEAVY:  lmat("MI_Glyph_Heavy"),
        char_enum.SEAL:   lmat("MI_Glyph_Seal"),
    }

    # Load audio & VFX
    sfx_stamp   = unreal.EditorAssetLibrary.load_asset(f"{AUDIO_DEST}/SFX_WoodStamp")
    sfx_pickup  = unreal.EditorAssetLibrary.load_asset(f"{AUDIO_DEST}/SFX_WoodPickup")
    sfx_ink     = unreal.EditorAssetLibrary.load_asset(f"{AUDIO_DEST}/SFX_MechanismInk")
    sfx_heavy   = unreal.EditorAssetLibrary.load_asset(f"{AUDIO_DEST}/SFX_HeavyStone")
    sfx_victory = unreal.EditorAssetLibrary.load_asset(f"{AUDIO_DEST}/SFX_VictoryGuzheng")
    bgm_sound   = unreal.EditorAssetLibrary.load_asset(f"{AUDIO_DEST}/BGM_Courtyard")
    ns_stamp    = unreal.EditorAssetLibrary.load_asset(f"{VFX_DEST}/NS_StampBurst")
    ns_victory  = unreal.EditorAssetLibrary.load_asset(f"{VFX_DEST}/NS_VictoryBurst")
    dust_ps     = unreal.EditorAssetLibrary.load_asset("/Game/StarterContent/Particles/P_Ambient_Dust")

    # Helpers
    def box(label, loc, scale, mat, rot=(0, 0, 0), collision=True):
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
        a.set_actor_label(label)
        a.static_mesh_component.set_static_mesh(sm_cube)
        a.set_actor_scale3d(unreal.Vector(*scale))
        if mat:
            a.static_mesh_component.set_material(0, mat)
        if not collision:
            a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        return a

    def spawn_cpp(cls_path, label, loc, rot=(0, 0, 0)):
        cls = unreal.load_class(None, cls_path)
        a = eas.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
        a.set_actor_label(label)
        return a

    def add_lantern(name, x, y, z, yaw):
        la = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
        la.set_actor_label(f"Lantern_{name}")
        la.static_mesh_component.set_static_mesh(sm_lantern)
        la.static_mesh_component.set_material(0, m_pillar)
        la.static_mesh_component.set_material(1, m_lglow)
        la.static_mesh_component.set_material(2, m_gold)
        import math
        rad = math.radians(yaw)
        lx = x + math.cos(rad) * 52.0
        ly = y + math.sin(rad) * 52.0
        pt = eas.spawn_actor_from_class(unreal.PointLight, unreal.Vector(lx, ly, z + 245.0), unreal.Rotator(0, 0, 0))
        pt.set_actor_label(f"Light_{name}")
        pt.point_light_component.set_intensity(2100.0)
        pt.point_light_component.set_attenuation_radius(1050.0)
        pt.point_light_component.set_light_color(unreal.LinearColor(1.0, 0.72, 0.38, 1.0))

    def add_roof(name, loc, rot=(0, 0, 0), scale=(1, 1, 1)):
        ra = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
        ra.set_actor_label(f"ArchRoof_{name}")
        ra.static_mesh_component.set_static_mesh(sm_roof)
        ra.set_actor_scale3d(unreal.Vector(*scale))
        ra.static_mesh_component.set_material(0, m_wall)
        ra.static_mesh_component.set_material(1, m_pillar)
        ra.static_mesh_component.set_material(2, m_gold)

    def add_rack(name, loc, yaw):
        ra = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
        ra.set_actor_label(f"TypeRack_{name}")
        ra.static_mesh_component.set_static_mesh(sm_rack)
        ra.static_mesh_component.set_material(0, m_wood)
        ra.static_mesh_component.set_material(1, m_paper)
        ra.static_mesh_component.set_material(2, m_gold)

    def add_plaque(key, loc, yaw):
        pa = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
        pa.set_actor_label(f"Plaque_{key}")
        pa.static_mesh_component.set_static_mesh(sm_cube)
        pa.set_actor_scale3d(unreal.Vector(0.08, 2.5, 1.25))
        pa.static_mesh_component.set_material(0, plaque_mats[key])
        pa.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)

    def make_block(label, loc, ctype, room_idx, pedestal_z=None):
        if pedestal_z is not None:
            box(f"{label}_Pedestal", (loc[0], loc[1], pedestal_z), (0.9, 0.9, 0.5), m_wood)
        b = spawn_cpp("/Script/finalwork.MTTypeBlock", label, loc)
        b.set_editor_property("char_type", ctype)
        b.set_editor_property("room_index", room_idx)
        b.set_editor_property("show_world_glyph_widget", False)
        if sfx_pickup:
            b.set_editor_property("pickup_sound", sfx_pickup)
        b.block_mesh.set_static_mesh(sm_block)
        b.block_mesh.set_relative_scale3d(unreal.Vector(1, 1, 1))
        b.block_mesh.set_material(0, m_wood)
        b.block_mesh.set_material(1, mi_glyphs[ctype])
        b.block_mesh.set_material(2, m_gold)
        return b

    def make_slot(label, loc, yaw, title, allowed, linked):
        s = spawn_cpp("/Script/finalwork.MTPrintSlot", label, loc, (0, 0, yaw))
        s.set_editor_property("slot_display_name", unreal.Text(title))
        s.set_editor_property("allowed_char_types", allowed)
        s.set_editor_property("linked_mechanisms", linked)
        if ns_stamp:   s.set_editor_property("stamp_vfx", ns_stamp)
        if sfx_stamp:  s.set_editor_property("stamp_sound", sfx_stamp)
        if sfx_pickup: s.set_editor_property("remove_sound", sfx_pickup)
        s.desk_mesh.set_static_mesh(sm_slot)
        s.desk_mesh.set_relative_scale3d(unreal.Vector(1, 1, 1))
        s.desk_mesh.set_material(0, m_wood)
        s.desk_mesh.set_material(1, m_gold)
        s.desk_mesh.set_material(2, m_floor)
        s.paper_mesh.set_relative_location(unreal.Vector(0, 0, 45.5), False, False)
        s.paper_mesh.set_relative_scale3d(unreal.Vector(0.74, 0.74, 0.015))
        s.paper_mesh.set_material(0, m_paper)
        s.block_snap_point.set_relative_location(unreal.Vector(0, 0, 58.0), False, False)
        s.slot_hint_widget_comp.set_relative_location(unreal.Vector(0, 0, 108.0), False, False)
        return s

    def make_bridge(label, loc, rot=(0, 0, 0)):
        br = spawn_cpp("/Script/finalwork.MTBridgeMechanism", label, loc, rot)
        if ns_stamp:   br.set_editor_property("activate_vfx", ns_stamp)
        if sfx_ink:    br.set_editor_property("activate_sound", sfx_ink)
        if sfx_pickup: br.set_editor_property("deactivate_sound", sfx_pickup)
        br.bridge_mesh.set_static_mesh(sm_bridge)
        br.bridge_mesh.set_relative_scale3d(unreal.Vector(1, 1, 1))
        br.bridge_mesh.set_material(0, m_d_br0)
        br.bridge_mesh.set_material(1, m_d_br1)
        return br

    def make_lift(label, loc, offset_z=328.0, dur=2.6):
        lf = spawn_cpp("/Script/finalwork.MTLiftMechanism", label, loc)
        lf.set_editor_property("active_relative_offset", unreal.Vector(0, 0, offset_z))
        lf.set_editor_property("transition_duration", dur)
        if ns_stamp:   lf.set_editor_property("activate_vfx", ns_stamp)
        if sfx_ink:    lf.set_editor_property("activate_sound", sfx_ink)
        if sfx_pickup: lf.set_editor_property("deactivate_sound", sfx_pickup)
        lf.platform_mesh.set_static_mesh(sm_lift)
        lf.platform_mesh.set_relative_scale3d(unreal.Vector(1, 1, 1))
        lf.platform_mesh.set_material(0, m_wall)
        lf.platform_mesh.set_material(1, m_gold)
        return lf

    def make_heavy_gate(label, loc, yaw, gate_rel_loc):
        hg = spawn_cpp("/Script/finalwork.MTHeavyGateMechanism", label, loc, (0, 0, yaw))
        if ns_stamp:   hg.set_editor_property("activate_vfx", ns_stamp)
        if sfx_heavy:  hg.set_editor_property("activate_sound", sfx_heavy)
        if sfx_pickup: hg.set_editor_property("deactivate_sound", sfx_pickup)
        hg.pressure_pad_mesh.set_material(0, m_gold)
        hg.heavy_weight_mesh.set_static_mesh(sm_heavy)
        hg.heavy_weight_mesh.set_relative_scale3d(unreal.Vector(1, 1, 1))
        hg.heavy_weight_mesh.set_material(0, m_d_hvy)
        hg.heavy_weight_mesh.set_material(1, m_gold)
        hg.gate_mesh.set_static_mesh(sm_gate)
        hg.gate_mesh.set_relative_scale3d(unreal.Vector(1, 1, 1))
        hg.gate_mesh.set_relative_location(unreal.Vector(*gate_rel_loc), False, False)
        hg.gate_mesh.set_material(0, m_pillar)
        hg.gate_mesh.set_material(1, m_gold)
        hg.gate_mesh.set_material(2, m_wall)
        return hg

    def make_zone(label, loc, extent, room_idx, respawn_loc=None, kill=False):
        z = spawn_cpp("/Script/finalwork.MTRoomZone", label, loc)
        z.set_editor_property("room_index", room_idx)
        z.set_editor_property("is_kill_zone", kill)
        z.zone_box.set_box_extent(unreal.Vector(*extent))
        if respawn_loc:
            z.respawn_point.set_world_location(unreal.Vector(*respawn_loc), False, False)
        return z

    # =========================================================================
    # GLOBAL LIGHTING, SKY, FOG, POST-PROCESS & BGM
    # =========================================================================
    sun = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 1400), unreal.Rotator(roll=0, pitch=-28, yaw=-32))
    sun.set_actor_label("Sun_DirectionalLight")
    sun.light_component.set_intensity(5.2)
    sun.light_component.set_light_color(unreal.LinearColor(1.0, 0.85, 0.65, 1.0))

    sky = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 1200), unreal.Rotator(0, 0, 0))
    sky.set_actor_label("Courtyard_SkyLight")
    sky.light_component.set_editor_property("real_time_capture", True)
    sky.light_component.set_intensity(1.25)

    eas.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0)).set_actor_label("SkyAtmosphere")
    fog = eas.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 220), unreal.Rotator(0, 0, 0))
    fog.set_actor_label("InkMist_Fog")
    fog.component.set_editor_property("fog_density", 0.013)
    fog.component.set_fog_inscattering_color(unreal.LinearColor(0.28, 0.34, 0.42, 1.0))

    pp = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(5000, 0, 200), unreal.Rotator(0, 0, 0))
    pp.set_actor_label("PP_NewChineseAtmosphere")
    pp.set_editor_property("unbound", True)
    pps = pp.get_editor_property("settings")
    pps.set_editor_property("override_bloom_intensity", True); pps.set_editor_property("bloom_intensity", 0.62)
    pps.set_editor_property("override_vignette_intensity", True); pps.set_editor_property("vignette_intensity", 0.32)
    pps.set_editor_property("override_auto_exposure_min_brightness", True); pps.set_editor_property("auto_exposure_min_brightness", 0.45)
    pps.set_editor_property("override_auto_exposure_max_brightness", True); pps.set_editor_property("auto_exposure_max_brightness", 1.8)
    pp.set_editor_property("settings", pps)

    if bgm_sound:
        bgm_a = eas.spawn_actor_from_class(unreal.AmbientSound, unreal.Vector(5000, 0, 300), unreal.Rotator(0, 0, 0))
        bgm_a.set_actor_label("MT_CourtyardBGM")
        bgm_a.audio_component.set_sound(bgm_sound)
        bgm_a.audio_component.set_volume_multiplier(0.34)
        bgm_a.audio_component.set_editor_property("auto_activate", True)
        bgm_a.audio_component.set_editor_property("is_ui_sound", True)

    if dust_ps:
        for i, loc in enumerate([(850, 0, 180), (2850, -80, 260), (5100, 0, 200), (7450, 0, 240), (9900, 0, 220)], start=1):
            em = eas.spawn_actor_from_class(unreal.Emitter, unreal.Vector(*loc), unreal.Rotator(0, 0, 0))
            em.set_actor_label(f"MT_AmbientDust_{i}")
            em.particle_system_component.set_template(dust_ps)
            em.set_actor_scale3d(unreal.Vector(2.8, 2.8, 1.8))

    # =========================================================================
    # ROOM 1: 初印成桥 (X: 0 .. 1800, Y: -550 .. 550)
    # =========================================================================
    box("R1_Floor_Start", (300, 0, -10), (6.0, 11.0, 0.2), m_floor)
    box("R1_Floor_Far", (1450, 0, -10), (7.0, 11.0, 0.2), m_floor)
    box("R1_InkWater", (850, 0, -130), (5.4, 11.0, 0.2), m_water, collision=False)
    box("R1_Wall_Back", (-10, 0, 220), (0.4, 11.4, 4.6), m_wall)
    box("R1_Wall_Left", (900, -560, 220), (18.4, 0.4, 4.6), m_wall)
    box("R1_Wall_Right", (900, 560, 220), (18.4, 0.4, 4.6), m_wall)
    box("R1_Arch_L", (1800, -380, 220), (0.4, 3.6, 4.6), m_wall)
    box("R1_Arch_R", (1800, 380, 220), (0.4, 3.6, 4.6), m_wall)
    box("R1_Arch_Top", (1800, 0, 400), (0.5, 4.2, 1.0), m_pillar)
    add_roof("R1_R2", (1800, 0, 445))

    ps = eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(160, 0, 105), unreal.Rotator(0, 0, 0))
    ps.set_actor_label("MT_PlayerStart")
    make_zone("R1_RoomZone", (300, 0, 150), (280, 520, 200), 1, (160, 0, 105), False)
    make_zone("R1_WaterKillZone", (850, 0, -145), (260, 540, 60), 1, None, True)

    make_block("R1_Block_Bridge", (360, -190, 62), char_enum.BRIDGE, 1, 25)
    r1_br = make_bridge("R1_BridgeMechanism", (850, 0, -12))
    make_slot("R1_PrintSlot_Bridge", (510, 160, 45), 180, "初印台", [char_enum.BRIDGE], [r1_br])

    add_lantern("R1_L", 520, -440, 0, 90)
    add_lantern("R1_R", 1220, 440, 0, -90)
    add_rack("R1_L", (260, -490, 0), 90)
    add_rack("R1_R", (1450, 490, 0), -90)
    add_plaque("R1", (360, 535, 220), -90)

    # =========================================================================
    # ROOM 2: 登阁飞虹 (X: 1800 .. 3900, Y: -700 .. 700)
    # =========================================================================
    box("R2_Floor_Ground", (2850, 0, -10), (21.0, 14.0, 0.2), m_floor)
    box("R2_Balcony_A", (2600, -410, 330), (6.0, 5.6, 0.2), m_floor)
    box("R2_Balcony_B", (3650, 0, 330), (5.0, 14.0, 0.2), m_floor)
    box("R2_Wall_Left", (2850, -710, 350), (21.4, 0.4, 7.2), m_wall)
    box("R2_Wall_Right", (2850, 710, 350), (21.4, 0.4, 7.2), m_wall)
    box("R2_Arch_LowWall", (3900, 0, 170), (0.4, 14.2, 3.4), m_wall)
    box("R2_Arch_L", (3900, -460, 520), (0.4, 4.8, 3.8), m_wall)
    box("R2_Arch_R", (3900, 460, 520), (0.4, 4.8, 3.8), m_wall)
    box("R2_Arch_Top", (3900, 0, 680), (0.5, 4.6, 1.0), m_pillar)
    add_roof("R2_R3", (3900, 0, 725), (0, 0, 0), (1.05, 1.05, 1.05))

    make_zone("R2_RoomZone", (2000, 0, 150), (220, 650, 200), 2, (1980, 0, 105), False)
    make_block("R2_Block_Lift", (2150, -250, 62), char_enum.LIFT, 2, 25)
    r2_lf = make_lift("R2_LiftMechanism", (2560, -20, 12), 328.0, 2.6)
    make_slot("R2_PrintSlot_Lift", (2360, 90, 45), 180, "升台印座", [char_enum.LIFT], [r2_lf])

    make_block("R2_Block_Bridge", (2550, -520, 402), char_enum.BRIDGE, 2, 365)
    r2_br = make_bridge("R2_BridgeMechanism", (3150, -390, 328))
    make_slot("R2_PrintSlot_Bridge", (2810, -250, 385), 180, "飞桥印座", [char_enum.BRIDGE], [r2_br])

    add_lantern("R2_1", 2200, 560, 0, -90)
    add_lantern("R2_2", 3550, -560, 340, 90)
    add_lantern("R2_3", 3550, 560, 340, -90)
    add_plaque("R2", (2180, 685, 220), -90)

    # =========================================================================
    # ROOM 3: 镇石启阁 (X: 3900 .. 6200, Y: -850 .. 850)
    # =========================================================================
    for i in range(8):
        sx = 3930 + i * 60
        sh = 340 - (i + 1) * (340.0 / 8)
        if sh > 5:
            box(f"R3_Stair_{i}", (sx, 0, sh * 0.5), (0.65, 4.4, sh / 100.0), m_floor)

    box("R3_Floor_West", (4800, 0, -10), (9.0, 17.0, 0.2), m_floor)
    box("R3_InkWater", (5500, 0, -130), (5.4, 17.0, 0.2), m_water, collision=False)
    box("R3_Floor_East", (5975, 0, -10), (4.5, 17.0, 0.2), m_floor)

    box("R3_Wall_Left", (5050, -860, 350), (23.4, 0.4, 7.2), m_wall)
    box("R3_Wall_Right", (5050, 860, 350), (23.4, 0.4, 7.2), m_wall)
    box("R3_Arch_L", (6200, -540, 350), (0.4, 6.4, 7.2), m_wall)
    box("R3_Arch_R", (6200, 540, 350), (0.4, 6.4, 7.2), m_wall)
    box("R3_Arch_Top", (6200, 0, 540), (0.5, 4.6, 3.4), m_wall)
    box("R3_Arch_Beam", (6200, 0, 400), (0.55, 4.6, 0.7), m_pillar)
    add_roof("R3_R4", (6200, 0, 445))

    # Side Vault (X: 4550..5150, Y: -850..-450)
    box("R3_Vault_W", (4550, -650, 200), (0.35, 4.2, 4.0), m_wall)
    box("R3_Vault_E", (5150, -650, 200), (0.35, 4.2, 4.0), m_wall)
    box("R3_Vault_Roof", (4850, -650, 410), (6.4, 4.4, 0.3), m_wall)
    box("R3_Vault_FL", (4625, -450, 200), (1.5, 0.35, 4.0), m_pillar)
    box("R3_Vault_FR", (5075, -450, 200), (1.5, 0.35, 4.0), m_pillar)
    add_roof("R3_Vault", (4850, -450, 405), (0, 0, 90), (0.95, 0.95, 0.95))

    make_zone("R3_RoomZone", (4500, 0, 150), (220, 780, 200), 3, (4480, 0, 105), False)
    make_zone("R3_WaterKillZone", (5500, 0, -145), (260, 820, 60), 3, None, True)

    make_block("R3_Block_Heavy", (4620, 340, 62), char_enum.HEAVY, 3, 25)
    r3_hg = make_heavy_gate("R3_HeavyGateMechanism", (4850, -250, 8), -90, (200, 0, 185))
    make_slot("R3_PrintSlot_Heavy", (4660, -220, 45), 0, "镇石印座", [char_enum.HEAVY], [r3_hg])

    make_block("R3_Block_Bridge", (4850, -680, 62), char_enum.BRIDGE, 3, 25)
    r3_br = make_bridge("R3_BridgeMechanism", (5500, 0, -12))
    make_slot("R3_PrintSlot_Bridge", (5140, 180, 45), 180, "水阁印台", [char_enum.BRIDGE], [r3_br])

    add_lantern("R3_1", 4480, 660, 0, -90)
    add_lantern("R3_2", 5900, -640, 0, 90)
    add_lantern("R3_3", 5900, 640, 0, -90)
    add_rack("R3_R", (4820, 785, 0), -90)
    add_plaque("R3", (4500, 835, 220), -90)

    # =========================================================================
    # ROOM 4: 连环拆印 (X: 6200 .. 8700, Y: -850 .. 850)
    # Interlocking Bridge -> Lift -> Elevated Heavy Gate!
    # =========================================================================
    box("R4_Floor_Entry", (6500, 0, -10), (6.0, 17.0, 0.2), m_floor)
    box("R4_InkWater", (7050, 0, -130), (5.4, 17.0, 0.2), m_water, collision=False)
    box("R4_Floor_Island", (7675, 0, -10), (7.5, 17.0, 0.2), m_floor)
    box("R4_Floor_Exit", (8375, 0, -10), (6.5, 17.0, 0.2), m_floor)
    # Elevated North Gallery (X: 7300..8050, Y: -850..-260, Z=340)
    box("R4_Gallery_North", (7675, -555, 330), (7.5, 5.9, 0.2), m_floor)
    # Safety low parapet along front edge of gallery (except where lift lands)
    box("R4_Gallery_Curb", (7450, -270, 365), (3.0, 0.16, 0.5), m_pillar)

    box("R4_Wall_Left", (7450, -860, 350), (25.4, 0.4, 7.2), m_wall)
    box("R4_Wall_Right", (7450, 860, 350), (25.4, 0.4, 7.2), m_wall)
    # Divider wall at X=8050 with doorway Y=-155..+155 sealed by R4_HeavyGateMechanism!
    box("R4_GateWall_L", (8050, -510, 350), (0.45, 7.1, 7.2), m_wall)
    box("R4_GateWall_R", (8050, 510, 350), (0.45, 7.1, 7.2), m_wall)
    box("R4_GateWall_Top", (8050, 0, 540), (0.45, 3.4, 3.4), m_wall)
    box("R4_GateWall_Beam", (8050, 0, 395), (0.55, 3.8, 0.55), m_pillar)
    add_roof("R4_Gate", (8050, 0, 440))

    # Open archway divider R4 -> R5 at X=8700
    box("R4_Arch_L", (8700, -560, 350), (0.4, 6.2, 7.2), m_wall)
    box("R4_Arch_R", (8700, 560, 350), (0.4, 6.2, 7.2), m_wall)
    box("R4_Arch_Top", (8700, 0, 540), (0.5, 5.2, 3.4), m_wall)
    box("R4_Arch_Beam", (8700, 0, 400), (0.55, 5.2, 0.7), m_pillar)
    add_roof("R4_R5", (8700, 0, 445), (0, 0, 0), (1.08, 1.08, 1.08))

    make_zone("R4_RoomZone", (6460, 0, 150), (240, 780, 200), 4, (6420, 0, 105), False)
    make_zone("R4_WaterKillZone", (7050, 0, -145), (260, 820, 60), 4, None, True)

    # Step A: Bridge across ink pond
    make_block("R4_Block_Bridge", (6500, -220, 62), char_enum.BRIDGE, 4, 25)
    r4_br = make_bridge("R4_BridgeMechanism", (7050, 0, -12))
    make_slot("R4_PrintSlot_Bridge", (6690, 160, 45), 180, "西桥印台", [char_enum.BRIDGE], [r4_br])

    # Step B: Lift up to North Gallery
    make_block("R4_Block_Lift", (7480, 320, 62), char_enum.LIFT, 4, 25)
    r4_lf = make_lift("R4_LiftMechanism", (7720, -135, 12), 328.0, 2.6)
    make_slot("R4_PrintSlot_Lift", (7520, -40, 45), 180, "中岛升台", [char_enum.LIFT], [r4_lf])

    # Step C: Heavy Gate on Gallery opening the massive X=8050 Palace Gate below!
    make_block("R4_Block_Heavy", (7460, -640, 402), char_enum.HEAVY, 4, 365)
    r4_hg = make_heavy_gate("R4_HeavyGateMechanism", (7910, -460, 348), 0, (140, 460, -163))
    make_slot("R4_PrintSlot_Heavy", (7740, -560, 385), 0, "高廊镇印", [char_enum.HEAVY], [r4_hg])

    add_lantern("R4_1", 6500, 660, 0, -90)
    add_lantern("R4_2", 7550, 660, 0, -90)
    add_lantern("R4_3", 7400, -680, 340, 90)
    add_lantern("R4_4", 8420, -560, 0, 90)
    add_lantern("R4_5", 8420, 560, 0, -90)
    add_rack("R4_R", (7660, 785, 0), -90)
    add_plaque("R4", (6500, -835, 220), 90)

    # =========================================================================
    # ROOM 5: 排版成篇 (X: 8700 .. 11300, Y: -950 .. 950)
    # Grand Sanctuary — 3-Slot Final Typesetting Altar (桥 + 印 + 重)!
    # =========================================================================
    box("R5_Floor_Main", (10000, 0, -10), (26.0, 19.0, 0.2), m_floor)
    box("R5_Wall_Left", (10000, -960, 380), (26.4, 0.4, 7.8), m_wall)
    box("R5_Wall_Right", (10000, 960, 380), (26.4, 0.4, 7.8), m_wall)
    box("R5_Wall_Back", (11310, 0, 380), (0.4, 19.6, 7.8), m_wall)

    make_zone("R5_RoomZone", (8950, 0, 150), (240, 880, 200), 5, (8880, 0, 105), False)

    # Left Wing (-Y): Sealed Treasury Vault holding 「印」
    box("R5_Vault_W", (9100, -725, 200), (0.35, 4.7, 4.0), m_wall)
    box("R5_Vault_E", (9700, -725, 200), (0.35, 4.7, 4.0), m_wall)
    box("R5_Vault_Roof", (9400, -725, 410), (6.4, 4.9, 0.3), m_wall)
    box("R5_Vault_FL", (9175, -500, 200), (1.5, 0.35, 4.0), m_pillar)
    box("R5_Vault_FR", (9625, -500, 200), (1.5, 0.35, 4.0), m_pillar)
    add_roof("R5_Vault", (9400, -500, 405), (0, 0, 90), (0.95, 0.95, 0.95))

    make_block("R5_Block_Heavy", (8980, -210, 62), char_enum.HEAVY, 5, 25)
    r5_hg = make_heavy_gate("R5_HeavyGateMechanism", (9400, -300, 8), -90, (200, 0, 185))
    make_slot("R5_PrintSlot_Heavy", (9200, -260, 45), 0, "总殿镇座", [char_enum.HEAVY], [r5_hg])
    make_block("R5_Block_Seal", (9400, -740, 62), char_enum.SEAL, 5, 25)

    # Right Wing (+Y): High Scripture Pavilion holding 「桥」
    box("R5_Pavilion_Deck", (9520, 720, 330), (7.0, 4.6, 0.2), m_floor)
    box("R5_Pavilion_P1", (9200, 510, 165), (0.35, 0.35, 3.3), m_pillar)
    box("R5_Pavilion_P2", (9840, 510, 165), (0.35, 0.35, 3.3), m_pillar)

    make_block("R5_Block_Lift", (8980, 210, 62), char_enum.LIFT, 5, 25)
    r5_lf = make_lift("R5_LiftMechanism", (9420, 360, 12), 328.0, 2.6)
    make_slot("R5_PrintSlot_Lift", (9200, 260, 45), 0, "藏经升座", [char_enum.LIFT], [r5_lf])
    make_block("R5_Block_Bridge", (9560, 730, 402), char_enum.BRIDGE, 5, 365)

    # Central Ceremonial Dais & 3-Slot Final Typesetting Altar
    box("R5_Dais_Step1", (10760, 0, 15), (5.8, 9.2, 0.3), m_floor)
    box("R5_Dais_Step2", (10840, 0, 35), (4.2, 7.6, 0.3), m_gold)

    altar_s1 = make_slot("R5_AltarSlot_Bridge", (10640, -220, 85), 180, "总坛左印", [char_enum.BRIDGE], [])
    altar_s2 = make_slot("R5_AltarSlot_Seal",   (10640,    0, 85), 180, "总坛中印", [char_enum.SEAL],   [])
    altar_s3 = make_slot("R5_AltarSlot_Heavy",  (10640,  220, 85), 180, "总坛右印", [char_enum.HEAVY],  [])

    # Giant illuminated "活字成篇" Victory Scroll (hidden until 3/3 stamped!)
    v_scroll = box("R5_VictoryScrollBackdrop", (11040, 0, 310), (0.22, 4.8, 3.9), m_scroll, collision=False)
    v_scroll.set_actor_hidden_in_game(True)

    altar = spawn_cpp("/Script/finalwork.MTFinalAltar", "R5_FinalAltar", (10850, 0, 80))
    altar.set_editor_property("required_slots", [altar_s1, altar_s2, altar_s3])
    altar.set_editor_property("victory_visual_actors", [v_scroll])
    if ns_victory:  altar.set_editor_property("victory_vfx", ns_victory)
    if sfx_victory: altar.set_editor_property("victory_sound", sfx_victory)
    altar.altar_mesh.set_static_mesh(sm_altar)
    altar.altar_mesh.set_relative_scale3d(unreal.Vector(1, 1, 1))
    altar.altar_mesh.set_material(0, m_wall)
    altar.altar_mesh.set_material(1, m_pillar)
    altar.altar_mesh.set_material(2, m_gold)

    add_roof("R5_Altar", (10960, 0, 500), (0, 0, 0), (1.25, 1.45, 1.25))
    add_lantern("R5_1", 10350, -520, 0, 90)
    add_lantern("R5_2", 10350, 520, 0, -90)
    add_lantern("R5_3", 11020, -560, 0, 90)
    add_lantern("R5_4", 11020, 560, 0, -90)
    add_rack("R5_L", (10080, -885, 0), 90)
    add_rack("R5_R", (10080, 885, 0), -90)
    add_plaque("R5", (10080, -935, 320), 90)

    les.save_current_level()
    print("FIVE_ROOM_SCULPTED_COURTYARD_BUILT_AND_SAVED")


def main():
    import_new_textures()
    pmats = upgrade_environment_materials()
    build_5_rooms(pmats)


if __name__ == "__main__":
    main()
