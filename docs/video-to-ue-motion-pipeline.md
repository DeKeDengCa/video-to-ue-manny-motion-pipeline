# Video to UE Manny Motion Pipeline

## Goal

输入一个单人动作视频，得到一个 UE 可导入的 FBX，然后在 UE 5.8 `GVHMRPreview` 工程里自动导入、retarget 到 Manny，并创建可直接查看的预览场景。

当前已验证工程：

- UE project: `C:\Users\Deke Deng\Documents\Codex\2026-06-20\superpowers-plugin-superpowers-openai-curated-remote-2\outputs\ue_preview\GVHMRPreview.uproject`
- UE editor: `C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe`
- Preview level: `/Game/GVHMRPreview/LVL_GVHMR_DancePreview`
- UE-importable FBX: `outputs\ue_preview\Assets\smpl_dance_preview_mesh_anim.fbx`
- Manny animation: `/Game/GVHMRPreview/MannyRetarget/MannyFull_smpl_dance_preview_mesh_anim_Anim`
- Verification screenshot: `outputs\ue_preview\Saved\Screenshots\WindowsEditor\manny_retarget_preview.png`

## Main Commands

复用当前已经跑通的 GVHMR capture，并完整导出 FBX、导入 UE、retarget 到 Manny：

```powershell
python work\video_to_ue_motion_pipeline.py --reuse-current-capture
```

只输出 UE 可用 FBX，不进入 UE：

```powershell
python work\video_to_ue_motion_pipeline.py --reuse-current-capture --skip-ue
```

输入一个新视频并跑 GVHMR。这个路径依赖 WSL、`work\tools\micromamba\bin\micromamba` 和 `/var/tmp/codex_gvhmr/env`：

```powershell
python work\video_to_ue_motion_pipeline.py --video "C:\path\to\motion_clip.mp4" --run-gvhmr
```

如果 GVHMR 已经在别处跑完，传入结果目录。目录中应包含 `hmr4d_results.pt`、`0_input_video.mp4`、`1_incam.mp4` 或 `1_incam_overlay.mp4`、`2_global.mp4` 或 `2_global_motion.mp4`、以及横向对比视频：

```powershell
python work\video_to_ue_motion_pipeline.py --gvhmr-result "C:\path\to\gvhmr\result_dir"
```

每次运行都会写 manifest：

```text
outputs\video_to_ue_motion_manifest.json
```

如果 `outputs\gvhmr_dance_capture\smpl_motion_params.npz` 已经比 `hmr4d_results.pt` 新，编排脚本会自动复用它。需要强制重导出 NPZ 时加：

```powershell
--force-npz-export
```

公开打包版本不包含 SMPL 官方模型和 GVHMR checkpoint。如果 `work\repos\GVHMR\...\SMPL_NEUTRAL.pkl` 不存在但样例 BVH 已存在，脚本会自动复用 `outputs\gvhmr_dance_capture\smpl_dance_animation_only.bvh`。也可以显式加：

```powershell
--reuse-exported-bvh
```

## Pipeline

1. GVHMR/AI mocap

   输入视频通过 GVHMR 得到 `hmr4d_results.pt`，并规范化到：

   ```text
   outputs\gvhmr_dance_capture\hmr4d_results.pt
   outputs\gvhmr_dance_capture\0_input_video.mp4
   outputs\gvhmr_dance_capture\1_incam_overlay.mp4
   outputs\gvhmr_dance_capture\2_global_motion.mp4
   outputs\gvhmr_dance_capture\3_incam_global_compare.mp4
   ```

2. GVHMR tensor 到 SMPL NPZ

   脚本：

   ```powershell
   wsl.exe sh -lc "<micromamba> run -p /var/tmp/codex_gvhmr/env python work/export_gvhmr_npz.py --source ... --output ..."
   ```

   输出：

   ```text
   outputs\gvhmr_dance_capture\smpl_motion_params.npz
   ```

3. SMPL NPZ 到 BVH

   脚本：

   ```powershell
   python work\export_smpl_motion_to_bvh.py --motion outputs\gvhmr_dance_capture\smpl_motion_params.npz --output outputs\gvhmr_dance_capture\smpl_dance_animation_only.bvh --scale 100 --space global
   ```

4. BVH 到 UE 可导入 FBX

   Blender 创建一个简易 SMPL 骨骼可视网格，并把动作烘焙到 FBX。这个 FBX 包含骨架、动画和用于 UE 导入的 mesh，比纯 animation-only FBX 更稳定。

   ```powershell
   "C:\Program Files\Blender Foundation\Blender 4.2\blender.exe" --background --python work\blender_create_smpl_preview_fbx.py -- --bvh outputs\gvhmr_dance_capture\smpl_dance_animation_only.bvh --output outputs\ue_preview\Assets\smpl_dance_preview_mesh_anim.fbx
   ```

5. UE 导入 SMPL FBX

   UE Python 脚本：

   ```powershell
   python work\ue_remote_exec.py --project-name GVHMRPreview --script work\ue_import_preview.py --launch-if-missing
   ```

   `work\ue_remote_exec.py` 会优先连接已经打开并暴露 Python Remote Execution 的 `GVHMRPreview` 编辑器。若没有 remote node，导入和 retarget 这类会修改场景的步骤使用 full Editor fallback 和 `_and_quit` 包装脚本；只读验证步骤使用 `UnrealEditor-Cmd.exe -run=pythonscript` commandlet。

   不要用 commandlet 执行会 spawn actor 的场景编辑脚本。实际验证中，`ue_import_preview.py` 在 commandlet 下 spawn `SkeletalMeshActor` 会触发 UE 访问冲突；改用 `ue_import_preview_and_quit.py` 通过完整 Editor 执行后通过。

   关键导入设置：

   - SkeletalMesh import `import_uniform_scale = 0.01`
   - AnimSequence import `import_uniform_scale = 0.01`
   - Destination: `/Game/GVHMRPreview`
   - Actor label: `SMPL_DancePreview_Actor`

6. UE IK Retarget 到 Manny

   UE Python 脚本：

   ```powershell
   python work\ue_remote_exec.py --project-name GVHMRPreview --script work\ue_attempt_manny_retarget.py --launch-if-missing
   ```

   当前成功目标：

   - Target mesh: `/MoverTests/Characters/Mannequins/Meshes/SKM_Manny.SKM_Manny`
   - Target skeleton: `/MoverTests/Characters/Mannequins/Meshes/SK_Mannequin`
   - Retargeter: `/Game/GVHMRPreview/IK/RTG_SMPL_to_Manny`
   - Output anim: `/Game/GVHMRPreview/MannyRetarget/MannyFull_smpl_dance_preview_mesh_anim_Anim`

   注意：复制到 `/Game/Mannequins` 的 `SKM_Manny_Simple` 在这次测试里无法作为 retarget 目标，因为 UE 批量 retarget 取不到有效 target `USkeleton`。

7. 预览场景

   场景里保留两个 actor：

   - `SMPL_DancePreview_Actor`
   - `Manny_RetargetPreview_Actor`

   Manny actor 使用 single-node animation 播放 retarget 后的 AnimSequence。

## Verification

GVHMR deliverables：

```powershell
python work\verify_gvhmr_deliverables.py --dir outputs\gvhmr_dance_capture
```

BVH：

```powershell
python work\verify_smpl_bvh.py --bvh outputs\gvhmr_dance_capture\smpl_dance_animation_only.bvh
```

FBX：

```powershell
"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe" --background --python work\blender_verify_preview_fbx.py -- --fbx outputs\ue_preview\Assets\smpl_dance_preview_mesh_anim.fbx
```

UE SMPL preview：

```powershell
python work\ue_remote_exec.py --project-name GVHMRPreview --script work\ue_verify_preview.py
```

UE Manny retarget：

```powershell
python work\ue_remote_exec.py --project-name GVHMRPreview --script work\ue_verify_manny_retarget.py
```

Expected Manny verification facts from the current successful run:

- Animation length: about `4.96` seconds
- Frames: `124`
- Skeleton: `/MoverTests/Characters/Mannequins/Meshes/SK_Mannequin`
- Pelvis/head/feet/hands socket locations are finite and in normal scene scale
- Manny remains visible in the level after PIE ends

## Known Constraints

- This is a single-person monocular video workflow. Occlusion, fast spins, cropped limbs, multiple people, and heavy camera motion reduce quality.
- GVHMR inference is the heavy AI step and depends on the local WSL/micromamba environment. If that environment is missing, the script can still consume an existing GVHMR result directory.
- The exported FBX is a source SMPL preview skeleton FBX. The Manny result inside UE is a retargeted `AnimSequence` asset, not a separate exported Manny FBX.
- The scale fix is intentional: the source SMPL import uses centimeters, while UE retarget pelvis motion needed `scale_horizontal = 0.01` and `scale_vertical = 0.01` to avoid 100x root motion.
