# UE Import and Retarget Checklist

Use this file before any Unreal import, IK Retarget, target mesh change, or preview-level setup. The goal is to avoid repeated blind retries. Run one step, write/read a JSON result, then continue.

## Step Order

1. **Preflight project**
   - Read the target `.uproject`; record `EngineAssociation`, enabled plugins, and project path.
   - Resolve the exact `UnrealEditor.exe` and `UnrealEditor-Cmd.exe`.
   - Check running Unreal processes. Do not send commands to a different project. With remote execution, use `--print-nodes` and match `project_name`.
   - For asset/scene edits, prefer full editor plus a script that calls `unreal.SystemLibrary.quit_editor()`. Use commandlet mode only for read-only verification.

2. **Verify source motion artifact**
   - Confirm the FBX/BVH/NPZ exists before opening UE.
   - For the packaged dance capture, the FBX is:
     `E:\UE\Project\video-to-ue-manny-motion-pipeline\outputs\ue_preview\Assets\smpl_dance_preview_mesh_anim.fbx`
   - If importing FBX, set skeletal import, animation import, and `import_uniform_scale = 0.01`.

3. **Probe target assets in UE**
   - Write a small UE Python probe that loads the target `SkeletalMesh`, `Skeleton`, and one existing `AnimSequence`.
   - Verify class types with `isinstance`, not file names.
   - Spawn a temporary `SkeletalMeshActor` to read bone names via `SkeletalMeshComponent.get_bone_name`.
   - Save probe output to JSON before retargeting.

4. **Import source FBX**
   - Import to an isolated source folder such as `/Game/GVHMRPreview` or `/Game/GVHMRMuriel/Source`.
   - Verify that UE created a source `SkeletalMesh`, `Skeleton`, and `AnimSequence`.
   - Verify animation length and sampled frames. Empty or missing frames means stop.

5. **Create IK Rigs and Retargeter**
   - Source SMPL chains:
     `Spine spine1->head`, `LeftShoulder left_collar->left_shoulder`, `RightShoulder right_collar->right_shoulder`, `LeftArm left_shoulder->left_wrist`, `RightArm right_shoulder->right_wrist`, `LeftLeg left_hip->left_foot`, `RightLeg right_hip->right_foot`.
   - UE4/Paragon target chains:
     `Spine spine_01->head`, `LeftShoulder clavicle_l->upperarm_l`, `RightShoulder clavicle_r->upperarm_r`, `LeftArm upperarm_l->hand_l`, `RightArm upperarm_r->hand_r`, `LeftLeg thigh_l->foot_l`, `RightLeg thigh_r->foot_r`.
   - Set retarget root to `pelvis`.
   - Map chain names explicitly and log each mapping result.

6. **Retarget animation**
   - UE 5.8 path: `IKRigDefinitionFactory.create_new_ik_rig_asset`, `IKRetargetBatchOperationInputs`, `IKRetargetBatchOperation.run_batch_retarget`, optional `controller.add_default_ops()`.
   - UE 5.5 path: create IK Rig assets with `AssetTools.create_asset(..., unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())`, use `IKRetargetBatchOperation.duplicate_and_retarget(...)`, and set `controller.get_root_settings().scale_horizontal/scale_vertical = 0.01`.
   - UE 5.5 may create the retargeted animation in `/Game`. Move it into the intended target animation directory with `EditorAssetLibrary.rename_asset`.

7. **Create preview level**
   - Spawn a `SkeletalMeshActor`, assign the target mesh, set `AnimationMode.ANIMATION_SINGLE_NODE`, and assign the retargeted `AnimSequence`.
   - Add floor, directional light, fill light, skylight/sky atmosphere when available, and a camera.
   - Save the level and all changed asset directories.

8. **Verify preview**
   - Load the preview level.
   - Find exactly one preview actor by label.
   - Verify component mesh path equals the target mesh.
   - Verify assigned animation path equals the retargeted animation.
   - Verify animation skeleton equals the target skeleton, length > 0.1 seconds, sampled frames > 1, and actor bounds are non-empty.
   - Read `pelvis` and `head` socket locations to prove the skeleton is live.

## Known Good Targets

Manny in the UE 5.8 preview project:

```text
/MoverTests/Characters/Mannequins/Meshes/SKM_Manny.SKM_Manny
```

Paragon Muriel in `E:\UE\Project\MCPGroundProject_5_5_4`:

```text
Target mesh: /Game/ParagonMuriel/Characters/Heroes/Muriel/Meshes/Muriel_GDC.Muriel_GDC
Skeleton: /Game/ParagonMuriel/Characters/Heroes/Muriel/Meshes/Muriel_Skeleton.Muriel_Skeleton
Generated anim: /Game/ParagonMuriel/Characters/Heroes/Muriel/Animations/GVHMR/GVHMR_Dance_smpl_dance_preview_mesh_anim_Anim.GVHMR_Dance_smpl_dance_preview_mesh_anim_Anim
Preview level: /Game/GVHMRMuriel/LVL_Muriel_GVHMR_DancePreview
Retargeter: /Game/GVHMRMuriel/IK/RTG_SMPL_to_Muriel.RTG_SMPL_to_Muriel
```

## Failure Log and Fixes

| Symptom | Cause | Fix | Verify |
|---|---|---|---|
| Remote execution talks to `GVHMRPreview` instead of target project | Multiple Unreal editors are open; remote node selection is wrong | Use exact `--project-name`, `--uproject`, `--ue-exe`, `--remote-python-dir`, and `--print-nodes`; if no target node exists, launch the target project directly | Printed remote node or process command line matches target `.uproject` |
| Command exits `0` but expected JSON is missing | Editor may still be running, `-ExecutePythonScript` may not have completed, or script did not run | Check target Unreal process and latest `Saved\Logs\*.log`; wait for or inspect script markers | Result JSON exists and log contains BEGIN/END marker |
| Import script fails with `can only concatenate list (not "Array") to list` | UE Python returned an Unreal `Array`, not a Python list | Wrap UE arrays with `list(...)` before concatenation | Script reaches next checkpoint JSON |
| `IKRigDefinitionFactory.create_new_ik_rig_asset` missing | UE 5.5 API differs from UE 5.8 | Use `AssetTools.create_asset` with `unreal.IKRigDefinition` and `unreal.IKRigDefinitionFactory()` | IK Rig `.uasset` exists and controller can set skeletal mesh/chains |
| `IKRetargetBatchOperationInputs` or `run_batch_retarget` missing | UE 5.5 retarget API differs | Use `IKRetargetBatchOperation.duplicate_and_retarget(...)` | Created asset list contains an `AnimSequence` |
| `add_default_ops` or `Pelvis Motion` missing | UE 5.5 retargeter controller differs | Set root settings scale to `0.01` instead of relying on `Pelvis Motion` op | Retargeted root motion is not 100x oversized |
| Retargeted animation appears in `/Game` | UE 5.5 duplicate-and-retarget ignores target folder | Rename/move the asset into the intended animation folder after creation | Final asset path is under the target folder |
| Source-control checkout dialog appears in unattended script | UE source control integration complains while saving generated assets | Treat as warning if packages are saved; do not stop unless files are missing | `.uasset` files exist and verification JSON passes |
| `.uasset` file names look correct but retarget fails | File name does not prove asset class, skeleton, or bones | Run the target asset probe first | Probe JSON shows `SkeletalMesh`, skeleton path, and required bones |
| Scene setup works in editor but fails/crashes in commandlet | Actor spawning and level editing are not commandlet-safe | Use full editor with `_and_quit` script for scene edits | Preview level loads and verification passes |

## Do Not Claim Success Until

- Source FBX import result JSON exists.
- Retarget result JSON says `ok` or equivalent.
- Verification JSON says `verified: true`.
- Final UE asset paths are listed in the response.
- If any step is not verified, report the exact blocker and the furthest usable artifact.
