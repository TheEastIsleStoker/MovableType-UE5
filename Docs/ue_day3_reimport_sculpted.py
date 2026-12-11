import os
import unreal

FBX_DIR = r"C:\ProgramD\UEProject\finalwork\ArtAssets\FBX"
MESH_DEST = "/Game/MovableType/Meshes"
MAT_DEST = "/Game/MovableType/Materials"


def main():
    tasks = []
    for fname in sorted(os.listdir(FBX_DIR)):
        if not fname.lower().endswith(".fbx"):
            continue
        task = unreal.AssetImportTask()
        task.filename = os.path.join(FBX_DIR, fname)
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

    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)

    # Force-save EVERY imported/reimported mesh to disk and set ComplexAsSimple collision where needed
    complex_set = {"SM_WoodBridge", "SM_PrintSlot", "SM_FinalAltar", "SM_LiftPlatform"}
    for fname in sorted(os.listdir(FBX_DIR)):
        if not fname.lower().endswith(".fbx"):
            continue
        name = os.path.splitext(fname)[0]
        asset_path = f"{MESH_DEST}/{name}"
        m = unreal.EditorAssetLibrary.load_asset(asset_path)
        if m:
            if name in complex_set and m.get_editor_property("body_setup"):
                m.get_editor_property("body_setup").set_editor_property(
                    "collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
                )
            saved = unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
            bb = m.get_bounding_box()
            ext = bb.max - bb.min
            mats = m.get_editor_property("static_materials")
            print(f"SCULPT_SAVED {name}: saved={saved} | {ext.x:.1f} x {ext.y:.1f} x {ext.z:.1f} cm | slots={len(mats)}")

    # Load level & bind upgraded slots + spawn SM_TypeRack workshop props
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    les.load_level("/Game/MovableType/Maps/L_MovableType")
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    m_wood = unreal.EditorAssetLibrary.load_asset(f"{MAT_DEST}/M_MT_WoodBody")
    m_gold = unreal.EditorAssetLibrary.load_asset(f"{MAT_DEST}/M_MT_GoldTrim")
    m_paper = unreal.EditorAssetLibrary.load_asset(f"{MAT_DEST}/M_MT_XuanPaperTex")
    sm_rack = unreal.EditorAssetLibrary.load_asset(f"{MESH_DEST}/SM_TypeRack")

    to_delete = []
    for a in eas.get_all_level_actors():
        label = a.get_actor_label()
        cls_name = a.get_class().get_name()

        if cls_name == "MTTypeBlock":
            # Ensure newly added Slot 2 (Mat_BrassAccent) receives gilded bronze material!
            if a.block_mesh.get_num_materials() >= 3 and m_gold:
                a.block_mesh.set_material(2, m_gold)
        elif label.startswith("Workshop_TypeRack_"):
            to_delete.append(a)

    for a in to_delete:
        eas.destroy_actor(a)

    if sm_rack:
        rack_spots = [
            ("Workshop_TypeRack_R1_L", (260, -490, 0),  (0, 0, 90)),
            ("Workshop_TypeRack_R1_R", (1450, 490, 0),  (0, 0, -90)),
            ("Workshop_TypeRack_R3_L", (5420, -835, 0), (0, 0, 90)),
            ("Workshop_TypeRack_R3_R", (5420, 835, 0),  (0, 0, -90)),
        ]
        for rname, loc, rot in rack_spots:
            ra = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(*rot))
            ra.set_actor_label(rname)
            ra.static_mesh_component.set_static_mesh(sm_rack)
            if m_wood:
                ra.static_mesh_component.set_material(0, m_wood)
            if m_paper:
                ra.static_mesh_component.set_material(1, m_paper)
            if m_gold:
                ra.static_mesh_component.set_material(2, m_gold)

    les.save_current_level()
    print("SCULPTED_ASSETS_APPLIED_AND_SAVED")


if __name__ == "__main__":
    main()
