import os
import unreal

AUDIO_SRC = r"C:\ProgramD\UEProject\finalwork\ArtAssets\Audio"
AUDIO_DEST = "/Game/MovableType/Audio"
VFX_DEST = "/Game/MovableType/VFX"


def ensure_dir(path: str):
    if not unreal.EditorAssetLibrary.does_directory_exist(path):
        unreal.EditorAssetLibrary.make_directory(path)


def import_audio_and_vfx():
    ensure_dir(AUDIO_DEST)
    ensure_dir(VFX_DEST)

    tasks = []
    for fname in sorted(os.listdir(AUDIO_SRC)):
        if not fname.lower().endswith(".wav"):
            continue
        task = unreal.AssetImportTask()
        task.filename = os.path.join(AUDIO_SRC, fname)
        task.destination_path = AUDIO_DEST
        task.destination_name = os.path.splitext(fname)[0]
        task.replace_existing = True
        task.automated = True
        task.save = True
        tasks.append(task)

    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)

    bgm = unreal.EditorAssetLibrary.load_asset(f"{AUDIO_DEST}/BGM_Courtyard")
    if bgm:
        bgm.set_editor_property("looping", True)
        unreal.EditorAssetLibrary.save_loaded_asset(bgm)

    # Duplicate Niagara templates into /Game/MovableType/VFX so packaging always includes them
    vfx_pairs = [
        ("/Niagara/DefaultAssets/Templates/Systems/RadialBurst", f"{VFX_DEST}/NS_StampBurst"),
        ("/Niagara/DefaultAssets/Templates/Systems/DirectionalBurst", f"{VFX_DEST}/NS_VictoryBurst"),
    ]
    for src, dst in vfx_pairs:
        if not unreal.EditorAssetLibrary.does_asset_exist(dst):
            if unreal.EditorAssetLibrary.does_asset_exist(src):
                unreal.EditorAssetLibrary.duplicate_asset(src, dst)

    print("AUDIO_AND_VFX_READY")


def wire_fx_audio_and_atmosphere():
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = eas.get_all_level_actors()

    sfx_stamp = unreal.EditorAssetLibrary.load_asset(f"{AUDIO_DEST}/SFX_WoodStamp")
    sfx_pickup = unreal.EditorAssetLibrary.load_asset(f"{AUDIO_DEST}/SFX_WoodPickup")
    sfx_ink = unreal.EditorAssetLibrary.load_asset(f"{AUDIO_DEST}/SFX_MechanismInk")
    sfx_heavy = unreal.EditorAssetLibrary.load_asset(f"{AUDIO_DEST}/SFX_HeavyStone")
    sfx_victory = unreal.EditorAssetLibrary.load_asset(f"{AUDIO_DEST}/SFX_VictoryGuzheng")
    bgm_sound = unreal.EditorAssetLibrary.load_asset(f"{AUDIO_DEST}/BGM_Courtyard")

    ns_stamp = unreal.EditorAssetLibrary.load_asset(f"{VFX_DEST}/NS_StampBurst")
    ns_victory = unreal.EditorAssetLibrary.load_asset(f"{VFX_DEST}/NS_VictoryBurst")
    dust_ps = unreal.EditorAssetLibrary.load_asset("/Game/StarterContent/Particles/P_Ambient_Dust")

    to_remove = []

    for a in actors:
        label = a.get_actor_label()
        cls_name = a.get_class().get_name()

        if cls_name == "MTPrintSlot":
            if ns_stamp:
                a.set_editor_property("stamp_vfx", ns_stamp)
            if sfx_stamp:
                a.set_editor_property("stamp_sound", sfx_stamp)
            if sfx_pickup:
                a.set_editor_property("remove_sound", sfx_pickup)

        elif cls_name in ("MTBridgeMechanism", "MTLiftMechanism"):
            if ns_stamp:
                a.set_editor_property("activate_vfx", ns_stamp)
            if sfx_ink:
                a.set_editor_property("activate_sound", sfx_ink)
            if sfx_pickup:
                a.set_editor_property("deactivate_sound", sfx_pickup)

        elif cls_name == "MTHeavyGateMechanism":
            if ns_stamp:
                a.set_editor_property("activate_vfx", ns_stamp)
            if sfx_heavy:
                a.set_editor_property("activate_sound", sfx_heavy)
            if sfx_pickup:
                a.set_editor_property("deactivate_sound", sfx_pickup)

        elif cls_name == "MTFinalAltar":
            if ns_victory:
                a.set_editor_property("victory_vfx", ns_victory)
            if sfx_victory:
                a.set_editor_property("victory_sound", sfx_victory)

        elif label == "Sun_DirectionalLight":
            a.set_actor_rotation(unreal.Rotator(-28.0, -32.0, 0.0), False)
            a.light_component.set_intensity(5.2)
            a.light_component.set_light_color(unreal.LinearColor(1.0, 0.84, 0.64, 1.0))

        elif label == "InkMist_Fog":
            a.component.set_editor_property("fog_density", 0.015)
            a.component.set_fog_inscattering_color(unreal.LinearColor(0.28, 0.34, 0.40, 1.0))

        elif label in ("MT_CourtyardBGM", "PP_NewChineseAtmosphere") or label.startswith("MT_AmbientDust_"):
            to_remove.append(a)

    for a in to_remove:
        eas.destroy_actor(a)

    # 1. Looping Chinese pentatonic BGM
    if bgm_sound:
        bgm_actor = eas.spawn_actor_from_class(unreal.AmbientSound, unreal.Vector(3000, 0, 300), unreal.Rotator(0, 0, 0))
        bgm_actor.set_actor_label("MT_CourtyardBGM")
        ac = bgm_actor.audio_component
        ac.set_sound(bgm_sound)
        ac.set_volume_multiplier(0.35)
        ac.set_editor_property("auto_activate", True)
        ac.set_editor_property("is_ui_sound", True)

    # 2. Unbound PostProcessVolume for crisp Song-dynasty warm bloom & balanced exposure
    pp = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(3000, 0, 200), unreal.Rotator(0, 0, 0))
    pp.set_actor_label("PP_NewChineseAtmosphere")
    pp.set_editor_property("unbound", True)
    settings = pp.get_editor_property("settings")
    settings.set_editor_property("override_bloom_intensity", True)
    settings.set_editor_property("bloom_intensity", 0.65)
    settings.set_editor_property("override_vignette_intensity", True)
    settings.set_editor_property("vignette_intensity", 0.35)
    settings.set_editor_property("override_auto_exposure_min_brightness", True)
    settings.set_editor_property("auto_exposure_min_brightness", 0.45)
    settings.set_editor_property("override_auto_exposure_max_brightness", True)
    settings.set_editor_property("auto_exposure_max_brightness", 1.8)
    pp.set_editor_property("settings", settings)

    # 3. Drifting ambient golden dust motes in all 3 courtyards
    if dust_ps:
        for idx, loc in enumerate([(800, 0, 180), (2800, -100, 260), (5400, 0, 220)], start=1):
            em = eas.spawn_actor_from_class(unreal.Emitter, unreal.Vector(*loc), unreal.Rotator(0, 0, 0))
            em.set_actor_label(f"MT_AmbientDust_{idx}")
            em.particle_system_component.set_template(dust_ps)
            em.set_actor_scale3d(unreal.Vector(2.8, 2.8, 1.8))

    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    print("DAY2_FX_AUDIO_ATMOSPHERE_SAVED")


def main():
    import_audio_and_vfx()
    wire_fx_audio_and_atmosphere()


main()
