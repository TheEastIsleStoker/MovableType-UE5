import unreal

MAP_PATH = "/Game/MovableType/Maps/L_MovableType"
CUBE_PATH = "/Engine/BasicShapes/Cube.Cube"


def ensure_folder(path: str):
    if not unreal.EditorAssetLibrary.does_directory_exist(path):
        unreal.EditorAssetLibrary.make_directory(path)


def make_color_material(asset_dir: str, name: str, rgb: tuple, roughness: float = 0.75, emissive: tuple = None):
    asset_path = f"{asset_dir}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        return unreal.EditorAssetLibrary.load_asset(asset_path)

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    factory = unreal.MaterialFactoryNew()
    mat = asset_tools.create_asset(name, asset_dir, unreal.Material, factory)

    base_color = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, 0)
    base_color.constant = unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0)
    unreal.MaterialEditingLibrary.connect_material_property(base_color, "", unreal.MaterialProperty.MP_BASE_COLOR)

    rough_node = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 160)
    rough_node.r = roughness
    unreal.MaterialEditingLibrary.connect_material_property(rough_node, "", unreal.MaterialProperty.MP_ROUGHNESS)

    if emissive:
        em_node = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, 300)
        em_node.constant = unreal.LinearColor(emissive[0], emissive[1], emissive[2], 1.0)
        unreal.MaterialEditingLibrary.connect_material_property(em_node, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    unreal.MaterialEditingLibrary.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat)
    return mat


def spawn_box(label: str, loc: tuple, scale: tuple, mat=None, rot: tuple = (0, 0, 0), collision: bool = True):
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.StaticMeshActor,
        unreal.Vector(loc[0], loc[1], loc[2]),
        unreal.Rotator(rot[0], rot[1], rot[2]),
    )
    actor.set_actor_label(label)
    smc = actor.static_mesh_component
    smc.set_static_mesh(unreal.load_asset(CUBE_PATH))
    actor.set_actor_scale3d(unreal.Vector(scale[0], scale[1], scale[2]))
    if mat:
        smc.set_material(0, mat)
    if not collision:
        smc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    return actor


def spawn_cpp_actor(class_path: str, label: str, loc: tuple, rot: tuple = (0, 0, 0)):
    cls = unreal.load_class(None, class_path)
    if not cls:
        raise RuntimeError(f"Failed to load C++ class: {class_path}")
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        cls,
        unreal.Vector(loc[0], loc[1], loc[2]),
        unreal.Rotator(rot[0], rot[1], rot[2]),
    )
    actor.set_actor_label(label)
    return actor


def build_greybox():
    ensure_folder("/Game/MovableType")
    ensure_folder("/Game/MovableType/Maps")
    ensure_folder("/Game/MovableType/Materials")

    # Create fresh level (remove previous if re-running)
    level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if unreal.EditorAssetLibrary.does_asset_exist(MAP_PATH):
        unreal.EditorAssetLibrary.delete_asset(MAP_PATH)
    level_subsystem.new_level(MAP_PATH)

    # Set WorldSettings DefaultGameMode = AMTGameMode
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    gm_cls = unreal.load_class(None, "/Script/finalwork.MTGameMode")
    if gm_cls:
        world.get_world_settings().set_editor_property("default_game_mode", gm_cls)

    char_enum = getattr(unreal, "MTCharType", None) or getattr(unreal, "EMTCharType")
    mat_floor = make_color_material("/Game/MovableType/Materials", "M_MT_StoneFloor", (0.16, 0.17, 0.19), 0.82)
    mat_wall = make_color_material("/Game/MovableType/Materials", "M_MT_CourtyardWall", (0.22, 0.24, 0.26), 0.88)
    mat_wood = make_color_material("/Game/MovableType/Materials", "M_MT_WarmWood", (0.36, 0.20, 0.12), 0.65)
    mat_pillar = make_color_material("/Game/MovableType/Materials", "M_MT_VermilionPillar", (0.58, 0.14, 0.10), 0.55)
    mat_water = make_color_material("/Game/MovableType/Materials", "M_MT_InkWater", (0.04, 0.08, 0.10), 0.12)
    mat_paper = make_color_material("/Game/MovableType/Materials", "M_MT_XuanPaper", (0.88, 0.83, 0.74), 0.70, (0.08, 0.07, 0.05))
    mat_lantern = make_color_material("/Game/MovableType/Materials", "M_MT_LanternGlow", (0.95, 0.62, 0.22), 0.4, (3.2, 1.5, 0.4))
    mat_gold = make_color_material("/Game/MovableType/Materials", "M_MT_GoldTrim", (0.72, 0.54, 0.22), 0.35)

    # Lighting & Atmosphere
    sun = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 1200), unreal.Rotator(-42, -35, 0))
    sun.set_actor_label("Sun_DirectionalLight")
    sun.light_component.set_intensity(4.5)
    sun.light_component.set_light_color(unreal.LinearColor(1.0, 0.90, 0.76, 1.0))

    sky = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 1000), unreal.Rotator(0, 0, 0))
    sky.set_actor_label("Courtyard_SkyLight")
    sky.light_component.set_editor_property("real_time_capture", True)
    sky.light_component.set_intensity(1.2)

    unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0)).set_actor_label("SkyAtmosphere")
    fog = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 200), unreal.Rotator(0, 0, 0))
    fog.set_actor_label("InkMist_Fog")
    fog.component.set_editor_property("fog_density", 0.012)

    # Helper for warm courtyard lanterns
    def add_lantern(name, x, y, z):
        spawn_box(f"{name}_Pillar", (x, y, z * 0.5), (0.32, 0.32, z / 100.0), mat_pillar)
        spawn_box(f"{name}_Lamp", (x, y, z + 25), (0.45, 0.45, 0.55), mat_lantern, collision=False)
        pt = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, y, z + 20), unreal.Rotator(0, 0, 0))
        pt.set_actor_label(f"{name}_Light")
        pt.point_light_component.set_intensity(1800.0)
        pt.point_light_component.set_attenuation_radius(950.0)
        pt.point_light_component.set_light_color(unreal.LinearColor(1.0, 0.72, 0.40, 1.0))

    # =========================================================================
    # ROOM 1: 初印成桥 (X: 0 .. 1800, Y: -550 .. 550)
    # =========================================================================
    spawn_box("R1_Floor_Start", (300, 0, -10), (6.0, 11.0, 0.2), mat_floor)
    spawn_box("R1_Floor_Far", (1450, 0, -10), (7.0, 11.0, 0.2), mat_floor)
    spawn_box("R1_InkWater", (850, 0, -130), (5.4, 11.0, 0.2), mat_water, collision=False)

    # Room 1 boundary walls
    spawn_box("R1_Wall_Back", (-10, 0, 220), (0.4, 11.4, 4.6), mat_wall)
    spawn_box("R1_Wall_Left", (900, -560, 220), (18.4, 0.4, 4.6), mat_wall)
    spawn_box("R1_Wall_Right", (900, 560, 220), (18.4, 0.4, 4.6), mat_wall)
    # Archway divider R1 -> R2 (gap Y: -200..200)
    spawn_box("R1_Arch_L", (1800, -380, 220), (0.4, 3.6, 4.6), mat_wall)
    spawn_box("R1_Arch_R", (1800, 380, 220), (0.4, 3.6, 4.6), mat_wall)
    spawn_box("R1_Arch_Top", (1800, 0, 400), (0.5, 4.2, 1.0), mat_pillar)

    # PlayerStart
    ps = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(160, 0, 105), unreal.Rotator(0, 0, 0))
    ps.set_actor_label("MT_PlayerStart")

    # Room 1 Zone & KillZone
    r1_zone = spawn_cpp_actor("/Script/finalwork.MTRoomZone", "R1_RoomZone", (300, 0, 150))
    r1_zone.set_editor_property("room_index", 1)
    r1_zone.set_editor_property("is_kill_zone", False)
    r1_zone.zone_box.set_box_extent(unreal.Vector(280, 520, 200))
    r1_zone.respawn_point.set_world_location(unreal.Vector(160, 0, 105), False, False)

    r1_kill = spawn_cpp_actor("/Script/finalwork.MTRoomZone", "R1_WaterKillZone", (850, 0, -145))
    r1_kill.set_editor_property("room_index", 1)
    r1_kill.set_editor_property("is_kill_zone", True)
    r1_kill.zone_box.set_box_extent(unreal.Vector(260, 540, 60))

    # Room 1 Pedestal + 「桥」 Block + PrintSlot + BridgeMechanism
    spawn_box("R1_BlockPedestal", (360, -190, 25), (0.9, 0.9, 0.5), mat_wood)
    r1_block = spawn_cpp_actor("/Script/finalwork.MTTypeBlock", "R1_Block_Bridge", (360, -190, 64))
    r1_block.set_editor_property("char_type", char_enum.BRIDGE)
    r1_block.set_editor_property("room_index", 1)
    r1_block.block_mesh.set_material(0, mat_wood)

    r1_bridge = spawn_cpp_actor("/Script/finalwork.MTBridgeMechanism", "R1_BridgeMechanism", (850, 0, -12))
    r1_bridge.bridge_mesh.set_relative_scale3d(unreal.Vector(5.4, 2.2, 0.24))
    r1_bridge.bridge_mesh.set_material(0, mat_wood)

    r1_slot = spawn_cpp_actor("/Script/finalwork.MTPrintSlot", "R1_PrintSlot_Bridge", (510, 160, 45), (0, 0, 180))
    r1_slot.set_editor_property("slot_display_name", unreal.Text("初印台"))
    r1_slot.set_editor_property("allowed_char_types", [char_enum.BRIDGE])
    r1_slot.set_editor_property("linked_mechanisms", [r1_bridge])
    r1_slot.desk_mesh.set_material(0, mat_wood)
    r1_slot.paper_mesh.set_material(0, mat_paper)

    add_lantern("R1_Lantern_L", 520, -420, 280)
    add_lantern("R1_Lantern_R", 1220, 420, 280)

    # =========================================================================
    # ROOM 2: 拆字登阁 (X: 1800 .. 3900, Y: -700 .. 700)
    # =========================================================================
    spawn_box("R2_Floor_Ground", (2850, 0, -10), (21.0, 14.0, 0.2), mat_floor)
    # Balcony A (Z = 340) & Balcony B (Z = 340) separated by X=2900..3400 gap
    spawn_box("R2_Balcony_A", (2600, -410, 330), (6.0, 5.6, 0.2), mat_floor)
    spawn_box("R2_Balcony_B", (3650, 0, 330), (5.0, 14.0, 0.2), mat_floor)

    # Walls
    spawn_box("R2_Wall_Left", (2850, -710, 350), (21.4, 0.4, 7.2), mat_wall)
    spawn_box("R2_Wall_Right", (2850, 710, 350), (21.4, 0.4, 7.2), mat_wall)
    # Divider R2 -> R3 on upper level (gap Y: -220..220 at Z>=340)
    spawn_box("R2_Arch_LowWall", (3900, 0, 170), (0.4, 14.2, 3.4), mat_wall)
    spawn_box("R2_Arch_L", (3900, -460, 520), (0.4, 4.8, 3.8), mat_wall)
    spawn_box("R2_Arch_R", (3900, 460, 520), (0.4, 4.8, 3.8), mat_wall)
    spawn_box("R2_Arch_Top", (3900, 0, 680), (0.5, 4.6, 1.0), mat_pillar)

    r2_zone = spawn_cpp_actor("/Script/finalwork.MTRoomZone", "R2_RoomZone", (2000, 0, 150))
    r2_zone.set_editor_property("room_index", 2)
    r2_zone.set_editor_property("is_kill_zone", False)
    r2_zone.zone_box.set_box_extent(unreal.Vector(220, 650, 200))
    r2_zone.respawn_point.set_world_location(unreal.Vector(1980, 0, 105), False, False)

    # Room 2 「升」 Block + LiftSlot + LiftMechanism (TransitionDuration = 2.6s for comfy boarding)
    spawn_box("R2_LiftBlockPedestal", (2150, -250, 25), (0.9, 0.9, 0.5), mat_wood)
    r2_lift_block = spawn_cpp_actor("/Script/finalwork.MTTypeBlock", "R2_Block_Lift", (2150, -250, 64))
    r2_lift_block.set_editor_property("char_type", char_enum.LIFT)
    r2_lift_block.set_editor_property("room_index", 2)
    r2_lift_block.block_mesh.set_material(0, mat_wood)

    r2_lift = spawn_cpp_actor("/Script/finalwork.MTLiftMechanism", "R2_LiftMechanism", (2560, -20, 12))
    r2_lift.set_editor_property("active_relative_offset", unreal.Vector(0, 0, 328))
    r2_lift.set_editor_property("transition_duration", 2.6)
    r2_lift.platform_mesh.set_relative_scale3d(unreal.Vector(2.4, 2.4, 0.24))
    r2_lift.platform_mesh.set_material(0, mat_gold)

    r2_lift_slot = spawn_cpp_actor("/Script/finalwork.MTPrintSlot", "R2_PrintSlot_Lift", (2360, 90, 45), (0, 0, 180))
    r2_lift_slot.set_editor_property("slot_display_name", unreal.Text("升台印座"))
    r2_lift_slot.set_editor_property("allowed_char_types", [char_enum.LIFT])
    r2_lift_slot.set_editor_property("linked_mechanisms", [r2_lift])
    r2_lift_slot.desk_mesh.set_material(0, mat_wood)
    r2_lift_slot.paper_mesh.set_material(0, mat_paper)

    # On Balcony A: 「桥」 Block + Upper Bridge Slot + Upper Bridge Mechanism
    spawn_box("R2_BridgeBlockPedestal", (2550, -520, 365), (0.9, 0.9, 0.5), mat_wood)
    r2_bridge_block = spawn_cpp_actor("/Script/finalwork.MTTypeBlock", "R2_Block_Bridge", (2550, -520, 404))
    r2_bridge_block.set_editor_property("char_type", char_enum.BRIDGE)
    r2_bridge_block.set_editor_property("room_index", 2)
    r2_bridge_block.block_mesh.set_material(0, mat_wood)

    r2_bridge = spawn_cpp_actor("/Script/finalwork.MTBridgeMechanism", "R2_BridgeMechanism", (3150, -390, 328))
    r2_bridge.bridge_mesh.set_relative_scale3d(unreal.Vector(5.4, 2.2, 0.24))
    r2_bridge.bridge_mesh.set_material(0, mat_wood)

    r2_bridge_slot = spawn_cpp_actor("/Script/finalwork.MTPrintSlot", "R2_PrintSlot_Bridge", (2810, -250, 385), (0, 0, 180))
    r2_bridge_slot.set_editor_property("slot_display_name", unreal.Text("飞桥印座"))
    r2_bridge_slot.set_editor_property("allowed_char_types", [char_enum.BRIDGE])
    r2_bridge_slot.set_editor_property("linked_mechanisms", [r2_bridge])
    r2_bridge_slot.desk_mesh.set_material(0, mat_wood)
    r2_bridge_slot.paper_mesh.set_material(0, mat_paper)

    add_lantern("R2_Lantern_1", 2200, 520, 300)
    add_lantern("R2_Lantern_2", 3550, -520, 560)
    add_lantern("R2_Lantern_3", 3550, 520, 560)

    # =========================================================================
    # ROOM 3: 排版成篇 (X: 3900 .. 6200, Y: -900 .. 900)
    # =========================================================================
    # Broad staircase descending from Z=340 (X=3900) to Z=0 (X=4380)
    num_steps = 8
    for i in range(num_steps):
        step_x = 3930 + i * 60
        step_h = 340 - (i + 1) * (340.0 / num_steps)
        if step_h > 5:
            spawn_box(f"R3_Stair_{i}", (step_x, 0, step_h * 0.5), (0.65, 4.4, step_h / 100.0), mat_floor)

    spawn_box("R3_Floor_Main", (5250, 0, -10), (20.0, 18.0, 0.2), mat_floor)
    # Perimeter walls
    spawn_box("R3_Wall_Left", (5050, -910, 350), (23.4, 0.4, 7.2), mat_wall)
    spawn_box("R3_Wall_Right", (5050, 910, 350), (23.4, 0.4, 7.2), mat_wall)
    spawn_box("R3_Wall_Back", (6260, 0, 350), (0.4, 18.6, 7.2), mat_wall)

    # Side Vault enclosing 「印」 block (X: 4650..5250, Y: -900..-450)
    spawn_box("R3_Vault_Wall_Back", (4650, -680, 200), (0.35, 4.6, 4.0), mat_wall)
    spawn_box("R3_Vault_Wall_Front", (5250, -680, 200), (0.35, 4.6, 4.0), mat_wall)
    spawn_box("R3_Vault_Roof", (4950, -680, 410), (6.4, 4.8, 0.3), mat_wall)
    # Vault doorway side pillars (leaving opening at X=4800..5100, Y=-450)
    spawn_box("R3_Vault_Frame_L", (4725, -450, 200), (1.5, 0.35, 4.0), mat_pillar)
    spawn_box("R3_Vault_Frame_R", (5175, -450, 200), (1.5, 0.35, 4.0), mat_pillar)

    r3_zone = spawn_cpp_actor("/Script/finalwork.MTRoomZone", "R3_RoomZone", (4500, 0, 150))
    r3_zone.set_editor_property("room_index", 3)
    r3_zone.set_editor_property("is_kill_zone", False)
    r3_zone.zone_box.set_box_extent(unreal.Vector(220, 800, 200))
    r3_zone.respawn_point.set_world_location(unreal.Vector(4500, 0, 105), False, False)

    # Room 3 「重」 Block
    spawn_box("R3_HeavyBlockPedestal", (4650, 380, 25), (0.9, 0.9, 0.5), mat_wood)
    r3_heavy_block = spawn_cpp_actor("/Script/finalwork.MTTypeBlock", "R3_Block_Heavy", (4650, 380, 64))
    r3_heavy_block.set_editor_property("char_type", char_enum.HEAVY)
    r3_heavy_block.set_editor_property("room_index", 3)
    r3_heavy_block.block_mesh.set_material(0, mat_wood)

    # HeavyGateMechanism (Pad outside vault at (4950, -250, 7), Gate sealing opening at Y=-450)
    r3_heavy_gate = spawn_cpp_actor("/Script/finalwork.MTHeavyGateMechanism", "R3_HeavyGateMechanism", (4950, -250, 8), (0, 0, -90))
    r3_heavy_gate.pressure_pad_mesh.set_material(0, mat_gold)
    r3_heavy_gate.heavy_weight_mesh.set_material(0, mat_wall)
    r3_heavy_gate.gate_mesh.set_relative_location(unreal.Vector(200, 0, 185), False, False)
    r3_heavy_gate.gate_mesh.set_relative_scale3d(unreal.Vector(0.35, 3.1, 3.8))
    r3_heavy_gate.gate_mesh.set_material(0, mat_wood)

    r3_heavy_slot = spawn_cpp_actor("/Script/finalwork.MTPrintSlot", "R3_PrintSlot_Heavy", (4760, -220, 45), (0, 0, 0))
    r3_heavy_slot.set_editor_property("slot_display_name", unreal.Text("镇石印座"))
    r3_heavy_slot.set_editor_property("allowed_char_types", [char_enum.HEAVY])
    r3_heavy_slot.set_editor_property("linked_mechanisms", [r3_heavy_gate])
    r3_heavy_slot.desk_mesh.set_material(0, mat_wood)
    r3_heavy_slot.paper_mesh.set_material(0, mat_paper)

    # 「印」 Block inside Vault
    spawn_box("R3_SealBlockPedestal", (4950, -700, 25), (0.9, 0.9, 0.5), mat_gold)
    r3_seal_block = spawn_cpp_actor("/Script/finalwork.MTTypeBlock", "R3_Block_Seal", (4950, -700, 64))
    r3_seal_block.set_editor_property("char_type", char_enum.SEAL)
    r3_seal_block.set_editor_property("room_index", 3)
    r3_seal_block.block_mesh.set_material(0, mat_pillar)

    # Central Typesetting Dais & Final Altar (排版总坛)
    spawn_box("R3_Dais_Step1", (5820, 0, 15), (4.8, 7.6, 0.3), mat_floor)
    spawn_box("R3_Dais_Step2", (5880, 0, 35), (3.4, 6.2, 0.3), mat_gold)

    altar_slot_1 = spawn_cpp_actor("/Script/finalwork.MTPrintSlot", "R3_AltarSlot_Seal", (5800, -140, 85), (0, 0, 180))
    altar_slot_1.set_editor_property("slot_display_name", unreal.Text("总坛左印"))
    altar_slot_1.set_editor_property("allowed_char_types", [char_enum.SEAL])
    altar_slot_1.desk_mesh.set_material(0, mat_pillar)
    altar_slot_1.paper_mesh.set_material(0, mat_paper)

    altar_slot_2 = spawn_cpp_actor("/Script/finalwork.MTPrintSlot", "R3_AltarSlot_Heavy", (5800, 140, 85), (0, 0, 180))
    altar_slot_2.set_editor_property("slot_display_name", unreal.Text("总坛右印"))
    altar_slot_2.set_editor_property("allowed_char_types", [char_enum.HEAVY])
    altar_slot_2.desk_mesh.set_material(0, mat_pillar)
    altar_slot_2.paper_mesh.set_material(0, mat_paper)

    # Victory monument backdrop (starts hidden, revealed on victory)
    victory_monument = spawn_box("R3_VictoryScrollBackdrop", (6020, 0, 290), (0.25, 4.4, 3.6), mat_lantern, collision=False)
    victory_monument.set_actor_hidden_in_game(True)

    final_altar = spawn_cpp_actor("/Script/finalwork.MTFinalAltar", "R3_FinalAltar", (5940, 0, 80))
    final_altar.set_editor_property("required_slots", [altar_slot_1, altar_slot_2])
    final_altar.set_editor_property("victory_visual_actors", [victory_monument])
    final_altar.altar_mesh.set_material(0, mat_wood)

    add_lantern("R3_Lantern_1", 5550, -420, 320)
    add_lantern("R3_Lantern_2", 5550, 420, 320)
    add_lantern("R3_Lantern_3", 6050, -420, 360)
    add_lantern("R3_Lantern_4", 6050, 420, 360)

    # Save level & set as startup map
    level_subsystem.save_current_level()
    print("SUCCESS: L_MovableType greybox built and saved!")


if __name__ == "__main__":
    build_greybox()
