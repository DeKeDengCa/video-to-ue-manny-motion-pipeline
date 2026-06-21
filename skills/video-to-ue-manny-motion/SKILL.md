---
name: video-to-ue-manny-motion
description: Use when converting video/GVHMR/SMPL motion to UE animation assets, importing FBX into Unreal, retargeting to Manny, Paragon Muriel, or another skeletal mesh, creating preview levels, or debugging repeated UE import/IK Retarget failures.
---

# Video to UE Manny Motion

## Workflow

1. Locate the active project root. For this project, use `C:\Users\Deke Deng\Documents\Codex\2026-06-20\superpowers-plugin-superpowers-openai-curated-remote-2`.
2. Read `references/workflow.md` if paths, commands, expected assets, or troubleshooting details are needed.
3. For UE import, retargeting, preview scene creation, or any failed Unreal step, read `references/ue-import-checklist.md` before running Unreal.
4. Prefer the scripted entrypoint for the full Manny pipeline:

```powershell
python work\video_to_ue_motion_pipeline.py --reuse-current-capture
```

5. For a new input video, run:

```powershell
python work\video_to_ue_motion_pipeline.py --video "C:\path\to\motion_clip.mp4" --run-gvhmr
```

6. To stop after producing a UE-importable FBX, add `--skip-ue`.
7. If GVHMR has already been run elsewhere, pass `--gvhmr-result <dir>` instead of re-running inference.
8. Use `work\ue_remote_exec.py` for direct UE Python execution when only import, retarget, or verification needs to be repeated.

## Required Verification

Run or confirm the relevant checks before reporting success:

- `python work\verify_gvhmr_deliverables.py --dir outputs\gvhmr_dance_capture`
- `python work\verify_smpl_bvh.py --bvh outputs\gvhmr_dance_capture\smpl_dance_animation_only.bvh`
- Blender FBX verification through `work\blender_verify_preview_fbx.py`
- UE SMPL preview verification through `work\ue_verify_preview.py`
- UE Manny verification through `work\ue_verify_manny_retarget.py`

If a dependency such as WSL, micromamba, Blender, Unreal, or GVHMR checkpoints is missing, report the exact missing dependency and continue with the furthest deterministic artifact available.

## Key Rules

- Do not hand-edit UE assets when a Python script exists for the same step.
- Treat UE import as a checkpointed pipeline: probe, import, verify source animation, retarget, create preview level, verify preview. Do not skip directly to retargeting.
- Keep `import_uniform_scale = 0.01` for UE FBX import.
- Keep the Manny target mesh at `/MoverTests/Characters/Mannequins/Meshes/SKM_Manny.SKM_Manny` unless a new target mesh is verified to expose a usable skeleton.
- For UE 5.8 Manny, keep the IK Retargeter `Pelvis Motion` scale at `0.01` horizontally and vertically to avoid 100x root motion. For UE 5.5, set root settings `scale_horizontal` and `scale_vertical` to `0.01` because `Pelvis Motion` and some 5.8 APIs may not exist.
- For non-Manny targets such as Paragon Muriel, always probe the target mesh/skeleton with UE Python first; never infer asset class, skeleton, or bone names from `.uasset` filenames.
- Write or update `outputs\video_to_ue_motion_manifest.json` for every full run.
- Every Unreal script that changes assets must write a JSON result under `Saved\Automation\...` or `outputs\...`; read that JSON before claiming success.
