from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_UE_EXE = Path(r"C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe")
DEFAULT_UE_CMD = DEFAULT_UE_EXE.with_name("UnrealEditor-Cmd.exe")
DEFAULT_UPROJECT = ROOT / "outputs" / "ue_preview" / "GVHMRPreview.uproject"
DEFAULT_REMOTE_PY = (
    DEFAULT_UE_EXE.parents[3]
    / "Engine"
    / "Plugins"
    / "Experimental"
    / "PythonScriptPlugin"
    / "Content"
    / "Python"
)


def main() -> int:
    args = parse_args()
    if args.code is None and args.script is None:
        raise SystemExit("pass either --code or --script")

    command, exec_mode = build_remote_command(args)
    if try_running_editor(args, command, exec_mode):
        return 0

    if not args.launch_if_missing:
        raise SystemExit(f"no running Unreal Python node matched project: {args.project_name}")

    if args.script is None:
        raise SystemExit("--launch-if-missing requires --script because UnrealEditor -ExecutePythonScript needs a file")
    return launch_editor_for_script(args)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Execute a Python script or snippet in Unreal Editor.")
    parser.add_argument("--project-name", default="GVHMRPreview")
    parser.add_argument("--script", type=Path, default=None)
    parser.add_argument("--fallback-script", type=Path, default=None)
    parser.add_argument("--code", default=None)
    parser.add_argument("--timeout", type=float, default=15.0)
    parser.add_argument("--ue-exe", type=Path, default=DEFAULT_UE_EXE)
    parser.add_argument("--ue-cmd", type=Path, default=DEFAULT_UE_CMD)
    parser.add_argument("--uproject", type=Path, default=DEFAULT_UPROJECT)
    parser.add_argument("--remote-python-dir", type=Path, default=DEFAULT_REMOTE_PY)
    parser.add_argument("--launch-if-missing", action="store_true")
    parser.add_argument("--launch-mode", choices=["commandlet", "editor"], default="commandlet")
    parser.add_argument("--print-nodes", action="store_true")
    return parser.parse_args()


def build_remote_command(args: argparse.Namespace) -> tuple[str, str]:
    sys.path.insert(0, str(args.remote_python_dir))
    import remote_execution

    if args.script is not None:
        script = args.script.resolve()
        if not script.exists():
            raise SystemExit(f"script does not exist: {script}")
        return str(script), remote_execution.MODE_EXEC_FILE
    return str(args.code), remote_execution.MODE_EXEC_FILE


def try_running_editor(args: argparse.Namespace, command: str, exec_mode: str) -> bool:
    sys.path.insert(0, str(args.remote_python_dir))
    import remote_execution

    remote = remote_execution.RemoteExecution()
    remote.start()
    try:
        deadline = time.monotonic() + args.timeout
        selected = None
        while time.monotonic() < deadline:
            nodes = list(remote.remote_nodes)
            if args.print_nodes and nodes:
                print(json.dumps(nodes, indent=2, ensure_ascii=False))
            selected = select_node(nodes, args.project_name)
            if selected is not None:
                break
            time.sleep(0.25)

        if selected is None:
            return False

        remote.open_command_connection(selected["node_id"])
        result = remote.run_command(command, unattended=True, exec_mode=exec_mode, raise_on_failure=False)
        print(json.dumps({"remote_node": selected, "result": result}, indent=2, ensure_ascii=False))
        if not result.get("success", False):
            raise SystemExit(f"Unreal remote command failed: {result.get('result')}")
        return True
    finally:
        remote.stop()


def select_node(nodes: list[dict], project_name: str) -> dict | None:
    for node in nodes:
        if str(node.get("project_name", "")).lower() == project_name.lower():
            return node
    return nodes[0] if nodes and not project_name else None


def launch_editor_for_script(args: argparse.Namespace) -> int:
    if not args.uproject.exists():
        raise SystemExit(f"uproject does not exist: {args.uproject}")
    script = (args.fallback_script or args.script).resolve()
    if not script.exists():
        raise SystemExit(f"fallback script does not exist: {script}")
    if args.launch_mode == "commandlet":
        if not args.ue_cmd.exists():
            raise SystemExit(f"UnrealEditor-Cmd.exe does not exist: {args.ue_cmd}")
        script_arg = str(script).replace("\\", "/")
        command = [
            str(args.ue_cmd),
            str(args.uproject),
            "-run=pythonscript",
            f"-script={script_arg}",
            "-unattended",
            "-nop4",
        ]
    else:
        if not args.ue_exe.exists():
            raise SystemExit(f"UnrealEditor.exe does not exist: {args.ue_exe}")
        script_arg = str(script).replace("\\", "/")
        command = [
            str(args.ue_exe),
            str(args.uproject),
            f"-ExecutePythonScript={script_arg}",
            "-unattended",
            "-nosplash",
        ]
    completed = subprocess.run(command, check=False)
    return int(completed.returncode)


if __name__ == "__main__":
    raise SystemExit(main())
