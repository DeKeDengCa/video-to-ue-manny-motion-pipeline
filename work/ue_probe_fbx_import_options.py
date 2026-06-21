from __future__ import annotations

import json
from pathlib import Path

import unreal


OUT = Path(__file__).resolve().parents[1] / "outputs" / "ue_preview" / "ue_fbx_import_options_probe.json"


def read_property(obj: object, name: str) -> object:
    try:
        value = obj.get_editor_property(name)
    except Exception as exc:
        return {"available": False, "error": str(exc)}
    return {"available": True, "value": str(value)}


def main() -> None:
    options = unreal.FbxImportUI()
    skeletal = options.get_editor_property("skeletal_mesh_import_data")
    anim = options.get_editor_property("anim_sequence_import_data")
    static = options.get_editor_property("static_mesh_import_data")

    names = [
        "convert_scene",
        "convert_scene_unit",
        "import_uniform_scale",
        "force_front_x_axis",
        "import_as_skeletal",
        "import_mesh",
        "import_animations",
        "mesh_type_to_import",
        "automated_import_should_detect_type",
    ]
    result = {
        "FbxImportUI": {name: read_property(options, name) for name in names},
        "FbxSkeletalMeshImportData": {name: read_property(skeletal, name) for name in names},
        "FbxAnimSequenceImportData": {name: read_property(anim, name) for name in names},
        "FbxStaticMeshImportData": {name: read_property(static, name) for name in names},
    }
    OUT.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
