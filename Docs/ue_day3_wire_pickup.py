import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/MovableType/Maps/L_MovableType")

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
sfx_pickup = unreal.EditorAssetLibrary.load_asset("/Game/MovableType/Audio/SFX_WoodPickup")

count = 0
for a in eas.get_all_level_actors():
    if a.get_class().get_name() == "MTTypeBlock" and sfx_pickup:
        a.set_editor_property("pickup_sound", sfx_pickup)
        count += 1

les.save_current_level()
print(f"WIRED_PICKUP_SOUND_ON_{count}_BLOCKS")
