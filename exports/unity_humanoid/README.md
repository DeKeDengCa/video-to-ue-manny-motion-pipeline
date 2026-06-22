# Unity Humanoid Dance Motion FBX

Generated from the verified SMPL dance preview FBX:

```text
outputs/ue_preview/Assets/smpl_dance_preview_mesh_anim.fbx
```

Download/import target:

```text
unity_humanoid_dance_motion.fbx
```

## Unity Import

1. Drag `unity_humanoid_dance_motion.fbx` into a Unity project.
2. Select the FBX.
3. Open `Rig`.
4. Set `Animation Type` to `Humanoid`.
5. Set `Avatar Definition` to `Create From This Model`.
6. Click `Configure` and verify the mapped bones.
7. Apply the animation clip to another Humanoid character.

## Verification

- 22 humanoid bones are present.
- Required Unity-style bone names are present: `Hips`, `Spine`, `Chest`, `Head`, arms, legs, hands, feet, and toes.
- The animation range is frames `1..124` at 25 fps.
- Blender re-import verified 229 animation f-curves.
- Sampled `Hips`, `LeftHand`, and `RightHand` positions move over time.

## Notes

This is a Unity-friendly humanoid-named FBX generated from SMPL motion. It has a simple skinned preview mesh and no finger bones. Unity Avatar validation should still be checked in the Unity editor's Rig tab.
