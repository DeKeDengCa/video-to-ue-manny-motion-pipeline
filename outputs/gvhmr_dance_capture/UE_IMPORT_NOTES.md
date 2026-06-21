# UE Import Notes

Generated files:

- `smpl_dance_animation_only.bvh`: SMPL-style animation-only BVH, 125 frames at 25 fps.
- `smpl_dance_animation_only.fbx`: Blender-converted animation-only FBX with a 22-bone SMPL-style armature and no mesh.

Important limits:

- This is a SMPL source animation, not a UE Manny or Quinn native animation.
- Unreal animation import still needs a compatible Skeleton asset. Use this FBX with an existing matching SMPL-style Skeleton, then retarget to Manny, Quinn, or a project character.
- To import directly onto Manny or Quinn without an intermediate retarget step, a target skeleton FBX or Unreal project skeleton reference is needed.

Suggested Unreal flow:

1. Import or create a SMPL-style source Skeleton in the project.
2. Import `smpl_dance_animation_only.fbx` as an animation using that Skeleton.
3. Create an IK Rig for the SMPL source Skeleton.
4. Create or reuse an IK Rig for Manny, Quinn, or the target character.
5. Use an IK Retargeter to generate the final UE character animation.
