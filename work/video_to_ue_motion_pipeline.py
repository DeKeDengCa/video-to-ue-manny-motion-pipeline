from __future__ import annotations

import argparse
import json
import re
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work"
CAPTURE_DIR = ROOT / "outputs" / "gvhmr_dance_capture"
UE_PREVIEW_DIR = ROOT / "outputs" / "ue_preview"
PREVIEW_FBX = UE_PREVIEW_DIR / "Assets" / "smpl_dance_preview_mesh_anim.fbx"
SOURCE_BVH = CAPTURE_DIR / "smpl_dance_animation_only.bvh"
MOTION_NPZ = CAPTURE_DIR / "smpl_motion_params.npz"
HMR4D_RESULTS = CAPTURE_DIR / "hmr4d_results.pt"
DEFAULT_MANIFEST = ROOT / "outputs" / "video_to_ue_motion_manifest.json"
DEFAULT_BLENDER = Path(r"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe")
DEFAULT_UE_EXE = Path(r"C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe")
DEFAULT_UPROJECT = UE_PREVIEW_DIR / "GVHMRPreview.uproject"
DEFAULT_SMPL_MODEL = (
    WORK
    / "repos"
    / "GVHMR"
    / "inputs"
    / "checkpoints"
    / "body_models"
    / "smpl"
    / "SMPL_NEUTRAL.pkl"
)
GVHMR_REPO = WORK / "repos" / "GVHMR"
GVHMR_ENV_PREFIX = "/var/tmp/codex_gvhmr/env"
MICROMAMBA = WORK / "tools" / "micromamba" / "bin" / "micromamba"


def main() -> int:
    args = parse_args()
    manifest = {
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "input_video": str(args.video.resolve()) if args.video else None,
        "capture_dir": str(CAPTURE_DIR),
        "ue_preview_project": str(args.uproject),
        "steps": [],
        "artifacts": {},
        "warnings": [],
    }

    resolve_capture_source(args, manifest)
    write_manifest(args.manifest, manifest)

    if should_export_npz(args, manifest):
        run_micromamba_python(
            "export_gvhmr_npz",
            WORK / "export_gvhmr_npz.py",
            [
                "--source",
                wsl_path(HMR4D_RESULTS),
                "--output",
                wsl_path(MOTION_NPZ),
                "--fps",
                str(args.fps),
            ],
            manifest,
            args.manifest,
        )
    require(MOTION_NPZ.exists(), f"missing SMPL NPZ: {MOTION_NPZ}")
    manifest["artifacts"]["smpl_npz"] = str(MOTION_NPZ)

    if complete_gvhmr_visual_set_exists(CAPTURE_DIR):
        run_local_python(
            "verify_gvhmr_deliverables",
            [
                WORK / "verify_gvhmr_deliverables.py",
                "--dir",
                CAPTURE_DIR,
            ],
            manifest,
            args.manifest,
        )
    else:
        manifest["warnings"].append("GVHMR visual comparison videos are incomplete; verified hmr4d_results.pt and NPZ only.")
        write_manifest(args.manifest, manifest)

    if should_export_bvh(args, manifest):
        run_local_python(
            "export_smpl_bvh",
            [
                WORK / "export_smpl_motion_to_bvh.py",
                "--motion",
                MOTION_NPZ,
                "--output",
                SOURCE_BVH,
                "--scale",
                str(args.bvh_scale),
                "--space",
                args.space,
            ],
            manifest,
            args.manifest,
        )
    manifest["artifacts"]["smpl_bvh"] = str(SOURCE_BVH)

    run_local_python(
        "verify_smpl_bvh",
        [
            WORK / "verify_smpl_bvh.py",
            "--bvh",
            SOURCE_BVH,
        ],
        manifest,
        args.manifest,
    )

    run_blender(
        "create_preview_fbx",
        args.blender_exe,
        WORK / "blender_create_smpl_preview_fbx.py",
        ["--bvh", SOURCE_BVH, "--output", PREVIEW_FBX],
        manifest,
        args.manifest,
    )
    manifest["artifacts"]["ue_importable_fbx"] = str(PREVIEW_FBX)

    if not args.skip_fbx_verify:
        run_blender(
            "verify_preview_fbx",
            args.blender_exe,
            WORK / "blender_verify_preview_fbx.py",
            ["--fbx", PREVIEW_FBX],
            manifest,
            args.manifest,
        )

    if not args.skip_ue:
        run_ue_script(
            "ue_import_preview",
            WORK / "ue_import_preview.py",
            args,
            manifest,
            fallback_script=WORK / "ue_import_preview_and_quit.py",
            launch_mode="editor",
        )
        run_ue_script("ue_verify_preview", WORK / "ue_verify_preview.py", args, manifest)
        run_ue_script(
            "ue_retarget_manny",
            WORK / "ue_attempt_manny_retarget.py",
            args,
            manifest,
            fallback_script=WORK / "ue_attempt_manny_retarget_and_quit.py",
            launch_mode="editor",
        )
        run_ue_script("ue_verify_manny", WORK / "ue_verify_manny_retarget.py", args, manifest)
        manifest["artifacts"]["manny_anim"] = (
            "/Game/GVHMRPreview/MannyRetarget/MannyFull_smpl_dance_preview_mesh_anim_Anim"
        )
        manifest["artifacts"]["preview_level"] = "/Game/GVHMRPreview/LVL_GVHMR_DancePreview"

    manifest["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    write_manifest(args.manifest, manifest)
    print(f"manifest={args.manifest}")
    print(f"ue_importable_fbx={PREVIEW_FBX}")
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert a human motion video/GVHMR result into a UE-importable FBX and optional Manny preview scene."
    )
    parser.add_argument("--video", type=Path, default=None, help="Input video. Required when --run-gvhmr is used.")
    parser.add_argument("--run-gvhmr", action="store_true", help="Run GVHMR through WSL and micromamba.")
    parser.add_argument("--reuse-current-capture", action="store_true", help="Use outputs/gvhmr_dance_capture as-is.")
    parser.add_argument("--gvhmr-result", type=Path, default=None, help="GVHMR output dir or hmr4d_results.pt to collect.")
    parser.add_argument("--gvhmr-output-name", default=None, help="Output root name inside GVHMR/work/repos outputs.")
    parser.add_argument("--skip-npz-export", action="store_true", help="Reuse existing smpl_motion_params.npz.")
    parser.add_argument("--force-npz-export", action="store_true", help="Export NPZ even when an existing NPZ is current.")
    parser.add_argument("--skip-fbx-verify", action="store_true")
    parser.add_argument("--reuse-exported-bvh", action="store_true", help="Reuse an existing BVH instead of exporting from SMPL NPZ.")
    parser.add_argument("--skip-ue", action="store_true", help="Stop after producing and verifying the UE-importable FBX.")
    parser.add_argument("--fps", type=float, default=25.0)
    parser.add_argument("--bvh-scale", type=float, default=100.0)
    parser.add_argument("--space", choices=["global", "incam"], default="global")
    parser.add_argument("--blender-exe", type=Path, default=DEFAULT_BLENDER)
    parser.add_argument("--ue-exe", type=Path, default=DEFAULT_UE_EXE)
    parser.add_argument("--uproject", type=Path, default=DEFAULT_UPROJECT)
    parser.add_argument("--ue-project-name", default="GVHMRPreview")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    return parser.parse_args()


def resolve_capture_source(args: argparse.Namespace, manifest: dict) -> None:
    if args.run_gvhmr:
        require(args.video is not None, "--run-gvhmr requires --video")
        result_dir = run_gvhmr(args, manifest)
        collect_gvhmr_result_dir(result_dir, CAPTURE_DIR, manifest)
        return

    if args.gvhmr_result is not None:
        collect_gvhmr_result(args.gvhmr_result, CAPTURE_DIR, manifest)
        return

    if args.reuse_current_capture or HMR4D_RESULTS.exists():
        require(HMR4D_RESULTS.exists(), f"missing current capture: {HMR4D_RESULTS}")
        manifest["artifacts"]["hmr4d_results"] = str(HMR4D_RESULTS)
        return

    raise SystemExit("No GVHMR source. Use --run-gvhmr, --gvhmr-result, or --reuse-current-capture.")


def should_export_npz(args: argparse.Namespace, manifest: dict) -> bool:
    if args.skip_npz_export:
        manifest["warnings"].append("Skipped NPZ export by request.")
        return False
    if args.force_npz_export:
        return True
    if MOTION_NPZ.exists() and HMR4D_RESULTS.exists() and MOTION_NPZ.stat().st_mtime >= HMR4D_RESULTS.stat().st_mtime:
        manifest["warnings"].append("Reused existing smpl_motion_params.npz because it is newer than hmr4d_results.pt.")
        return False
    return True


def should_export_bvh(args: argparse.Namespace, manifest: dict) -> bool:
    if args.reuse_exported_bvh:
        require(SOURCE_BVH.exists(), f"--reuse-exported-bvh requested but BVH is missing: {SOURCE_BVH}")
        manifest["warnings"].append("Reused existing SMPL BVH by request.")
        return False
    if not DEFAULT_SMPL_MODEL.exists() and SOURCE_BVH.exists():
        manifest["warnings"].append(
            "Reused existing SMPL BVH because the SMPL model file is not packaged. "
            "Install GVHMR checkpoints or pass --reuse-exported-bvh explicitly for public package use."
        )
        return False
    return True


def run_gvhmr(args: argparse.Namespace, manifest: dict) -> Path:
    require(GVHMR_REPO.exists(), f"missing GVHMR repo: {GVHMR_REPO}")
    require(MICROMAMBA.exists(), f"missing micromamba: {MICROMAMBA}")
    safe_stem = safe_name(args.video.stem)
    video_name = safe_stem + args.video.suffix.lower()
    output_name = safe_name(args.gvhmr_output_name or f"{safe_stem}_gvhmr")

    root_wsl = wsl_path(ROOT)
    repo_wsl = wsl_path(GVHMR_REPO)
    video_wsl = wsl_path(args.video)
    micromamba_wsl = wsl_path(MICROMAMBA)
    command = " ".join(
        [
            "set -eu;",
            "cd",
            shlex.quote(repo_wsl) + ";",
            "mkdir -p inputs/demo;",
            "cp",
            shlex.quote(video_wsl),
            shlex.quote(f"inputs/demo/{video_name}") + ";",
            shlex.quote(micromamba_wsl),
            "run -p",
            shlex.quote(GVHMR_ENV_PREFIX),
            "python tools/demo/demo.py",
            f"--video={shlex.quote(f'inputs/demo/{video_name}')}",
            f"--output_root={shlex.quote(f'outputs/{output_name}')}",
            "--static_cam;",
            "test -d",
            shlex.quote(f"{root_wsl}/work/repos/GVHMR/outputs/{output_name}/{safe_stem}"),
        ]
    )
    run_checked("run_gvhmr", ["wsl.exe", "sh", "-lc", command], manifest, args.manifest)
    result_dir = GVHMR_REPO / "outputs" / output_name / safe_stem
    require(result_dir.exists(), f"GVHMR result dir not found: {result_dir}")
    return result_dir


def collect_gvhmr_result(path: Path, capture_dir: Path, manifest: dict) -> None:
    if path.is_file():
        require(path.name == "hmr4d_results.pt", "--gvhmr-result file must be hmr4d_results.pt")
        capture_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, capture_dir / "hmr4d_results.pt")
        manifest["artifacts"]["hmr4d_results"] = str(capture_dir / "hmr4d_results.pt")
        manifest["warnings"].append("Only hmr4d_results.pt was collected; GVHMR comparison videos are not available.")
        return
    collect_gvhmr_result_dir(path, capture_dir, manifest)


def collect_gvhmr_result_dir(result_dir: Path, capture_dir: Path, manifest: dict) -> None:
    require(result_dir.exists(), f"GVHMR result dir does not exist: {result_dir}")
    capture_dir.mkdir(parents=True, exist_ok=True)
    mapping = {
        "0_input_video.mp4": ["0_input_video.mp4"],
        "1_incam_overlay.mp4": ["1_incam_overlay.mp4", "1_incam.mp4"],
        "2_global_motion.mp4": ["2_global_motion.mp4", "2_global.mp4"],
        "3_incam_global_compare.mp4": ["3_incam_global_compare.mp4"],
        "hmr4d_results.pt": ["hmr4d_results.pt"],
    }
    copied = {}
    for target_name, candidates in mapping.items():
        source = first_existing(result_dir, candidates)
        if source is None and target_name == "3_incam_global_compare.mp4":
            matches = sorted(result_dir.glob("*_3_incam_global_horiz.mp4"))
            source = matches[0] if matches else None
        require(source is not None, f"missing GVHMR deliverable for {target_name} in {result_dir}")
        target = capture_dir / target_name
        shutil.copy2(source, target)
        copied[target_name] = str(target)
    manifest["artifacts"].update(copied)


def complete_gvhmr_visual_set_exists(directory: Path) -> bool:
    return all((directory / name).exists() for name in [
        "0_input_video.mp4",
        "1_incam_overlay.mp4",
        "2_global_motion.mp4",
        "3_incam_global_compare.mp4",
    ])


def first_existing(directory: Path, names: list[str]) -> Path | None:
    for name in names:
        candidate = directory / name
        if candidate.exists():
            return candidate
    return None


def run_local_python(label: str, args: list[object], manifest: dict, manifest_path: Path) -> None:
    command = [sys.executable] + [str(arg) for arg in args]
    run_checked(label, command, manifest, manifest_path)


def run_micromamba_python(label: str, script: Path, args: list[str], manifest: dict, manifest_path: Path) -> None:
    require(MICROMAMBA.exists(), f"missing micromamba: {MICROMAMBA}")
    command_text = " ".join(
        [
            shlex.quote(wsl_path(MICROMAMBA)),
            "run -p",
            shlex.quote(GVHMR_ENV_PREFIX),
            "python",
            shlex.quote(wsl_path(script)),
            *[shlex.quote(str(arg)) for arg in args],
        ]
    )
    run_checked(label, ["wsl.exe", "sh", "-lc", command_text], manifest, manifest_path)


def run_blender(
    label: str,
    blender_exe: Path,
    script: Path,
    script_args: list[object],
    manifest: dict,
    manifest_path: Path,
) -> None:
    require(blender_exe.exists(), f"missing Blender executable: {blender_exe}")
    command = [
        str(blender_exe),
        "--background",
        "--python",
        str(script),
        "--",
        *[str(arg) for arg in script_args],
    ]
    run_checked(label, command, manifest, manifest_path)


def run_ue_script(
    label: str,
    script: Path,
    args: argparse.Namespace,
    manifest: dict,
    *,
    fallback_script: Path | None = None,
    launch_mode: str = "commandlet",
) -> None:
    command = [
        sys.executable,
        str(WORK / "ue_remote_exec.py"),
        "--project-name",
        args.ue_project_name,
        "--script",
        str(script),
        "--launch-if-missing",
        "--launch-mode",
        launch_mode,
        "--ue-exe",
        str(args.ue_exe),
        "--uproject",
        str(args.uproject),
    ]
    if fallback_script is not None:
        command.extend(["--fallback-script", str(fallback_script)])
    run_checked(label, command, manifest, args.manifest)


def run_checked(label: str, command: list[str], manifest: dict, manifest_path: Path) -> None:
    print(f"[{label}] {' '.join(command)}")
    started = time.time()
    completed = subprocess.run(command, check=False)
    entry = {
        "label": label,
        "command": command,
        "returncode": int(completed.returncode),
        "seconds": round(time.time() - started, 3),
    }
    manifest["steps"].append(entry)
    write_manifest(manifest_path, manifest)
    if completed.returncode != 0:
        raise SystemExit(f"step failed: {label} returncode={completed.returncode}")


def wsl_path(path: Path) -> str:
    completed = subprocess.run(
        ["wsl.exe", "wslpath", "-a", str(path.resolve())],
        check=True,
        capture_output=True,
        text=True,
    )
    return completed.stdout.strip()


def safe_name(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", value).strip("._")
    return cleaned or "motion"


def write_manifest(path: Path, manifest: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(message)


if __name__ == "__main__":
    raise SystemExit(main())
