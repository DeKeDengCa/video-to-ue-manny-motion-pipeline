import unreal


names = [
    "AssetImportTask",
    "AssetToolsHelpers",
    "FbxImportUI",
    "EditorAssetLibrary",
    "EditorLevelLibrary",
    "LevelEditorSubsystem",
    "EditorActorSubsystem",
    "SkeletalMeshActor",
    "AnimSequence",
    "SkeletalMesh",
    "PointLight",
    "DirectionalLight",
    "CameraActor",
    "StaticMeshActor",
]

for name in names:
    print(f"{name}={hasattr(unreal, name)}")

if hasattr(unreal, "LevelEditorSubsystem"):
    subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    methods = [name for name in dir(subsystem) if "level" in name.lower() or "map" in name.lower()]
    print("LevelEditorSubsystem methods=" + ",".join(methods))

if hasattr(unreal, "EditorActorSubsystem"):
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    methods = [name for name in dir(subsystem) if "spawn" in name.lower() or "actor" in name.lower()]
    print("EditorActorSubsystem methods=" + ",".join(methods))
