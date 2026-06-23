#!/usr/bin/env python3
"""User-local dependency preflight for perfect-youtube-editor."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import venv
from datetime import datetime
from pathlib import Path
from typing import Any


TOOLS = {
    "python3": "required for skill scripts",
    "ffmpeg": "required for rendering and audio/video transforms",
    "ffprobe": "required for media inspection and QA",
    "npx": "optional for HyperFrames motion graphics",
}


def now_iso() -> str:
    return datetime.now().astimezone().isoformat()


def run(args: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(args, text=True, capture_output=True, check=False)
    return proc.returncode, proc.stdout, proc.stderr


def tool_status() -> list[dict[str, str]]:
    status = []
    for tool, reason in TOOLS.items():
        path = shutil.which(tool)
        status.append(
            {
                "tool": tool,
                "status": "available" if path else "missing",
                "path": path or "N/A",
                "reason": reason,
            }
        )
    return status


def create_venv(project_dir: Path) -> dict[str, Any]:
    venv_dir = project_dir / ".perfect-youtube-editor" / "venv"
    venv_dir.parent.mkdir(parents=True, exist_ok=True)
    if not venv_dir.exists():
        venv.EnvBuilder(with_pip=True, clear=False).create(venv_dir)
    python = venv_dir / "bin" / "python"
    pip = venv_dir / "bin" / "pip"
    return {"venv_dir": str(venv_dir), "python": str(python), "pip": str(pip)}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-dir", type=Path, default=Path.cwd(), help="Folder that should own the local cache/venv")
    parser.add_argument("--create-venv", action="store_true", help="Create a user-local virtualenv under the project folder")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    project_dir = args.project_dir.expanduser().resolve()
    payload: dict[str, Any] = {
        "schema_version": "1.0",
        "generated_at": now_iso(),
        "project_dir": str(project_dir),
        "tools": tool_status(),
        "venv": None,
    }
    if args.create_venv:
        payload["venv"] = create_venv(project_dir)
    print(json.dumps(payload, indent=2))
    missing_required = [
        item["tool"]
        for item in payload["tools"]
        if item["status"] == "missing" and item["tool"] in {"python3", "ffmpeg", "ffprobe"}
    ]
    return 1 if missing_required else 0


if __name__ == "__main__":
    raise SystemExit(main())
