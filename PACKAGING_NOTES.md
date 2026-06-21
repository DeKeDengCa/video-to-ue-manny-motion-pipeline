# Packaging Notes

Packaged from:

```text
C:\Users\Deke Deng\Documents\Codex\2026-06-20\superpowers-plugin-superpowers-openai-curated-remote-2
```

Target folder:

```text
E:\UE\Project\video-to-ue-manny-motion-pipeline
```

Included:

- `work\*.py` and `work\*.sh` pipeline scripts
- `work\assets` sample video files
- `work\hf_space_gvhmr` helper Space files
- `docs` workflow, vlog, and issue log
- `skills` Codex skill definitions for running and recording the workflow
- `outputs\gvhmr_dance_capture` sample GVHMR/SMPL/BVH outputs
- `outputs\video_checks` sample video check images
- `outputs\ue_preview` UE project file, preview FBX, `/Game/GVHMRPreview` content, verification JSON, and preview screenshot

Excluded:

- Python caches and `__pycache__`
- WSL/micromamba environments
- package caches
- Hugging Face caches
- external GVHMR source checkout
- UE `Intermediate`, generated logs, crashes, and Saved caches

Verification already run before packaging:

```powershell
python work\video_to_ue_motion_pipeline.py --reuse-current-capture
```

The final manifest is:

```text
outputs\video_to_ue_motion_manifest.json
```
