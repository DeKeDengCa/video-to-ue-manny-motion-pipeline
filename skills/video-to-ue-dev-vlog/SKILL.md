---
name: video-to-ue-dev-vlog
description: Create and maintain technical vlog and issue logs for the video-to-UE motion capture pipeline, including GVHMR/SMPL/BVH/FBX conversion, Unreal import, Manny retargeting, debugging, root causes, fixes, verification evidence, and prevention notes. Use when the user asks to record the development process, write a technical vlog, summarize encountered problems, or preserve lessons learned for this workflow.
---

# Video to UE Dev Vlog

## Workflow

1. Locate the active project root. For this project, use `C:\Users\Deke Deng\Documents\Codex\2026-06-20\superpowers-plugin-superpowers-openai-curated-remote-2`.
2. Read `references/vlog-template.md` before adding new entries.
3. Update these files when recording this pipeline:

```text
docs\video-to-ue-dev-vlog.md
docs\IssueLog.md
```

4. Append new issue log entries newest first. Preserve existing entries unless the user explicitly asks to correct them.
5. Keep each entry factual: include context, symptom, root cause, fix, verification, prevention, and related files or screenshots.
6. Mark uncertain details as `Unknown` or `Not verified`; do not invent commands, logs, or outcomes.

## Evidence To Prefer

- Exact script path and command.
- UE asset path.
- JSON verification result path.
- Screenshot path.
- Short error text or failed check name.
- Concrete fix in file or UE setting.

## Style

Write the vlog in Chinese unless the user requests English. Keep the writing technical and chronological, with short sections and no chat transcript dumps.
