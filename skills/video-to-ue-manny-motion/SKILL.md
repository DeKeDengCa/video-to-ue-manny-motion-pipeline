---
name: video-to-ue-manny-motion
description: Convert monocular human motion videos or GVHMR/SMPL results into a UE-importable FBX, import it into Unreal Engine, retarget it to the UE 5.8 Manny mannequin, and create or verify a preview scene. Use when the user asks for video-to-UE animation, AI motion capture to FBX, SMPL/GVHMR/ComfyUI mocap conversion, Manny retargeting, or automated Unreal preview setup.
---

# Video to UE Manny Motion

## Workflow

1. Locate the active project root. For this project, use `C:\Users\Deke Deng\Documents\Codex\2026-06-20\superpowers-plugin-superpowers-openai-curated-remote-2`.
2. Read `references/workflow.md` if paths, commands, expected assets, or troubleshooting details are needed.
3. Prefer the scripted entrypoint:

```powershell
python work\video_to_ue_motion_pipeline.py --reuse-current-capture
```

4. For a new input video, run:

```powershell
python work\video_to_ue_motion_pipeline.py --video "C:\path\to\motion_clip.mp4" --run-gvhmr
```

5. To stop after producing a UE-importable FBX, add `--skip-ue`.
6. If GVHMR has already been run elsewhere, pass `--gvhmr-result <dir>` instead of re-running inference.
7. Use `work\ue_remote_exec.py` for direct UE Python execution when only import, retarget, or verification needs to be repeated.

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
- Keep `import_uniform_scale = 0.01` for UE FBX import.
- Keep the Manny target mesh at `/MoverTests/Characters/Mannequins/Meshes/SKM_Manny.SKM_Manny` unless a new target mesh is verified to expose a usable skeleton.
- Keep the IK Retargeter `Pelvis Motion` scale at `0.01` horizontally and vertically to avoid 100x root motion.
- Write or update `outputs\video_to_ue_motion_manifest.json` for every full run.
