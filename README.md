# Video to UE Manny Motion Pipeline

This repository packages the verified workflow for converting a monocular human motion video into a UE-usable motion asset and a Manny preview scene.

Current verified path:

```text
video -> GVHMR result -> SMPL NPZ -> BVH -> Blender FBX -> UE import -> UE IK Retargeter -> Manny AnimSequence -> preview level
```

## Quick Start

From this repository root:

```powershell
python work\video_to_ue_motion_pipeline.py --reuse-current-capture
```

To stop after producing a UE-importable FBX:

```powershell
python work\video_to_ue_motion_pipeline.py --reuse-current-capture --skip-ue
```

The packaged sample output includes:

- UE-importable FBX: `outputs\ue_preview\Assets\smpl_dance_preview_mesh_anim.fbx`
- UE preview project: `outputs\ue_preview\GVHMRPreview.uproject`
- Manny verification JSON: `outputs\ue_preview\ue_manny_retarget_verification.json`
- Preview screenshot: `outputs\ue_preview\Saved\Screenshots\WindowsEditor\manny_retarget_preview.png`

## Important Docs

- Full workflow: `docs\video-to-ue-motion-pipeline.md`
- Technical vlog: `docs\video-to-ue-dev-vlog.md`
- Issue log: `docs\IssueLog.md`
- Codex skills: `skills\video-to-ue-manny-motion` and `skills\video-to-ue-dev-vlog`

## Requirements

- Windows
- Unreal Engine 5.8
- Blender 4.2
- Python 3.11+ or 3.13 with NumPy for the non-UE scripts
- WSL + GVHMR/micromamba environment only when running new video inference locally

The sample capture can be reused without rerunning GVHMR.
The public package does not include SMPL official model files or GVHMR checkpoints. If those files are missing, the pipeline automatically reuses the packaged sample BVH; pass `--reuse-exported-bvh` to make that explicit.

## Notes

Large third-party environments, package caches, model checkpoints, and external source repositories are intentionally not vendored here. Use the scripts under `work\` to install or reconnect those dependencies when needed.

UE scene-editing scripts should run through full Unreal Editor fallback when no Python Remote Execution node is available. Commandlet mode is used only for read-only verification.
