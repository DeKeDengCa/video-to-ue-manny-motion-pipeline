import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE_BVH = Path(
    os.environ.get(
        "GVHMR_SOURCE_BVH",
        ROOT / "outputs" / "gvhmr_dance_capture" / "smpl_dance_animation_only.bvh",
    )
)
UE_PREVIEW_DIR = Path(os.environ.get("GVHMR_UE_PREVIEW_DIR", ROOT / "outputs" / "ue_preview"))
UE_ASSET_DIR = Path(os.environ.get("GVHMR_UE_ASSET_DIR", UE_PREVIEW_DIR / "Assets"))
PREVIEW_FBX = Path(
    os.environ.get("GVHMR_PREVIEW_FBX", UE_ASSET_DIR / "smpl_dance_preview_mesh_anim.fbx")
)
UE_PROJECT_FILE = Path(os.environ.get("GVHMR_UE_PROJECT_FILE", UE_PREVIEW_DIR / "GVHMRPreview.uproject"))
UE_CONTENT_DIR = Path(os.environ.get("GVHMR_UE_CONTENT_DIR", UE_PREVIEW_DIR / "Content"))
UE_IMPORT_DESTINATION = os.environ.get("GVHMR_UE_IMPORT_DESTINATION", "/Game/GVHMRPreview")
UE_PREVIEW_LEVEL = os.environ.get("GVHMR_UE_PREVIEW_LEVEL", "/Game/GVHMRPreview/LVL_GVHMR_DancePreview")
