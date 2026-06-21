from __future__ import annotations

import math

import unreal


ACTOR_LABEL = "SMPL_DancePreview_Actor"
UE_PREVIEW_LEVEL = "/Game/GVHMRPreview/LVL_GVHMR_DancePreview"
SKELETAL_MESH = "/Game/GVHMRPreview/smpl_dance_preview_mesh_anim.smpl_dance_preview_mesh_anim"
ANIM_SEQUENCE = "/Game/GVHMRPreview/smpl_dance_preview_mesh_anim_Anim.smpl_dance_preview_mesh_anim_Anim"


def main() -> None:
    close_asset_editors()
    level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    level_subsystem.load_level(UE_PREVIEW_LEVEL)
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for actor in actor_subsystem.get_all_level_actors():
        if actor.get_actor_label() == "Preview_SkySphere":
            actor_subsystem.destroy_actor(actor)

    preview_actor = recreate_preview_actor(actor_subsystem)
    restore_animation_asset(preview_actor)
    assign_high_contrast_material(preview_actor)
    actor_subsystem.set_selected_level_actors([preview_actor])
    enable_viewport_show_flags()

    target = unreal.Vector(0.0, 0.0, 85.0)
    camera_location = unreal.Vector(-90.0, -520.0, 125.0)
    camera_rotation = look_at_rotation(camera_location, target)
    for viewport_key in level_subsystem.get_viewport_config_keys():
        level_subsystem.set_level_viewport_fov(45.0, viewport_key)
        level_subsystem.set_level_viewport_camera_info(
            camera_location,
            camera_rotation,
            viewport_key,
        )
    try:
        unreal.EditorLevelLibrary.set_level_viewport_camera_info(camera_location, camera_rotation)
    except Exception:
        pass

    camera_actor = next(
        (
            actor
            for actor in actor_subsystem.get_all_level_actors()
            if actor.get_actor_label() == "Preview_Camera"
        ),
        None,
    )
    if camera_actor:
        camera_actor.set_actor_location(camera_location, False, False)
        camera_actor.set_actor_rotation(camera_rotation, False)
        camera_actor.set_editor_property("auto_activate_for_player", unreal.AutoReceiveInput.PLAYER0)
        camera_component = camera_actor.get_component_by_class(unreal.CameraComponent)
        if camera_component:
            camera_component.set_editor_property("field_of_view", 45.0)
    setup_player_start(actor_subsystem, camera_location, camera_rotation)
    level_subsystem.save_current_level()
    print("ue_frame_motion_view=ok")


def close_asset_editors() -> None:
    try:
        asset_editor = unreal.get_editor_subsystem(unreal.AssetEditorSubsystem)
    except Exception:
        return
    if not hasattr(asset_editor, "close_all_editors_for_asset"):
        return
    for asset_path in (
        SKELETAL_MESH,
        ANIM_SEQUENCE,
        "/Game/GVHMRPreview/smpl_dance_preview_mesh_anim_Skeleton.smpl_dance_preview_mesh_anim_Skeleton",
        "/Game/GVHMRPreview/M_SMPL_HighContrast.M_SMPL_HighContrast",
        "/Game/GVHMRPreview/MI_SMPL_DancePreview.MI_SMPL_DancePreview",
    ):
        asset = unreal.load_asset(asset_path)
        if asset is not None:
            asset_editor.close_all_editors_for_asset(asset)


def recreate_preview_actor(actor_subsystem: unreal.EditorActorSubsystem) -> unreal.SkeletalMeshActor:
    for actor in list(actor_subsystem.get_all_level_actors()):
        if actor.get_actor_label() in {
            ACTOR_LABEL,
            "SMPL_DancePreview_Actor_Fresh",
            "Preview_DebugBounds",
        }:
            actor_subsystem.destroy_actor(actor)

    skeletal_mesh = unreal.load_asset(SKELETAL_MESH)
    if skeletal_mesh is None:
        raise RuntimeError(f"Could not load skeletal mesh: {SKELETAL_MESH}")

    preview_actor = actor_subsystem.spawn_actor_from_class(
        unreal.SkeletalMeshActor,
        unreal.Vector(0.0, 0.0, 90.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    preview_actor.set_actor_label(ACTOR_LABEL)
    component = preview_actor.get_editor_property("skeletal_mesh_component")
    component.set_skeletal_mesh_asset(skeletal_mesh)
    component.set_visibility(True, True)
    component.set_render_in_main_pass(True)
    component.set_render_in_depth_pass(True)
    return preview_actor


def setup_player_start(
    actor_subsystem: unreal.EditorActorSubsystem,
    camera_location: unreal.Vector,
    camera_rotation: unreal.Rotator,
) -> None:
    for actor in list(actor_subsystem.get_all_level_actors()):
        if actor.get_actor_label() == "Preview_PlayerStart":
            actor_subsystem.destroy_actor(actor)

    if not hasattr(unreal, "PlayerStart"):
        return

    player_start = actor_subsystem.spawn_actor_from_class(
        unreal.PlayerStart,
        camera_location,
        camera_rotation,
    )
    player_start.set_actor_label("Preview_PlayerStart")


def assign_high_contrast_material(preview_actor: unreal.Actor) -> None:
    material = get_or_create_high_contrast_material()
    if material is None:
        return
    component = preview_actor.get_editor_property("skeletal_mesh_component")
    for index in range(component.get_num_materials()):
        component.set_material(index, material)


def restore_animation_asset(preview_actor: unreal.Actor) -> None:
    anim_sequence = unreal.load_asset(ANIM_SEQUENCE)
    if anim_sequence is None:
        return
    component = preview_actor.get_editor_property("skeletal_mesh_component")
    component.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    component.override_animation_data(anim_sequence, True, True, 0.0, 1.0)
    component.set_update_animation_in_editor(True)


def enable_viewport_show_flags() -> None:
    try:
        world = unreal.EditorLevelLibrary.get_editor_world()
    except Exception:
        world = None
    for command in (
        "showflag.SkeletalMeshes 1",
        "showflag.StaticMeshes 1",
        "showflag.Materials 1",
    ):
        try:
            unreal.SystemLibrary.execute_console_command(world, command)
        except Exception:
            pass


def get_or_create_high_contrast_material() -> unreal.Material | None:
    material_path = "/Game/GVHMRPreview/M_SMPL_HighContrast"
    material = unreal.load_asset(material_path)
    if material is not None:
        configure_high_contrast_material(material)
        return material

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = asset_tools.create_asset(
        "M_SMPL_HighContrast",
        "/Game/GVHMRPreview",
        unreal.Material,
        unreal.MaterialFactoryNew(),
    )
    if material is None:
        return None

    color = unreal.MaterialEditingLibrary.create_material_expression(
        material,
        unreal.MaterialExpressionConstant3Vector,
        -300,
        0,
    )
    color.set_editor_property("constant", unreal.LinearColor(1.0, 0.35, 0.02, 1.0))
    unreal.MaterialEditingLibrary.connect_material_property(
        color,
        "",
        unreal.MaterialProperty.MP_EMISSIVE_COLOR,
    )
    configure_high_contrast_material(material)
    return material


def configure_high_contrast_material(material: unreal.Material) -> None:
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("two_sided", True)
    unreal.MaterialEditingLibrary.set_base_material_usage(
        material,
        unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH,
        True,
    )
    unreal.MaterialEditingLibrary.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)


def look_at_rotation(start: unreal.Vector, target: unreal.Vector) -> unreal.Rotator:
    direction = target - start
    yaw = math.degrees(math.atan2(direction.y, direction.x))
    horizontal = math.sqrt(direction.x * direction.x + direction.y * direction.y)
    pitch = math.degrees(math.atan2(direction.z, horizontal))
    return unreal.Rotator(0.0, pitch, yaw)


if __name__ == "__main__":
    main()
