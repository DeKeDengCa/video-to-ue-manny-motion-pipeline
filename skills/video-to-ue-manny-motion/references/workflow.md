# Workflow Reference

Project root:

```text
C:\Users\Deke Deng\Documents\Codex\2026-06-20\superpowers-plugin-superpowers-openai-curated-remote-2
```

Detailed project documentation:

```text
docs\video-to-ue-motion-pipeline.md
docs\video-to-ue-dev-vlog.md
docs\IssueLog.md
```

Main script:

```powershell
python work\video_to_ue_motion_pipeline.py --reuse-current-capture
```

Important outputs:

```text
outputs\gvhmr_dance_capture\hmr4d_results.pt
outputs\gvhmr_dance_capture\smpl_motion_params.npz
outputs\gvhmr_dance_capture\smpl_dance_animation_only.bvh
outputs\ue_preview\Assets\smpl_dance_preview_mesh_anim.fbx
outputs\ue_preview\GVHMRPreview.uproject
outputs\ue_preview\ue_manny_retarget_result.json
outputs\ue_preview\ue_manny_retarget_verification.json
```

UE assets:

```text
/Game/GVHMRPreview/smpl_dance_preview_mesh_anim
/Game/GVHMRPreview/smpl_dance_preview_mesh_anim_Anim
/Game/GVHMRPreview/IK/IK_SMPL_GVHMR
/Game/GVHMRPreview/IK/IK_Manny_Simple
/Game/GVHMRPreview/IK/RTG_SMPL_to_Manny
/Game/GVHMRPreview/MannyRetarget/MannyFull_smpl_dance_preview_mesh_anim_Anim
/Game/GVHMRPreview/LVL_GVHMR_DancePreview
```

Known good Manny target:

```text
/MoverTests/Characters/Mannequins/Meshes/SKM_Manny.SKM_Manny
```

If UE is already open, `work\ue_remote_exec.py` should select the remote node whose `project_name` is `GVHMRPreview`. Ignore unrelated Unreal Editor processes.

If no remote node is available:

- Use `--launch-mode editor` plus a `_and_quit` fallback script for scene-editing or asset-editing steps such as `ue_import_preview.py` and `ue_attempt_manny_retarget.py`.
- Use `--launch-mode commandlet` for read-only verification scripts such as `ue_verify_preview.py` and `ue_verify_manny_retarget.py`.
- Do not run actor-spawning scene setup in commandlet mode; it has crashed during verification.
