#!/usr/bin/env python3
"""Intake and QA contract runner for the perfect-youtube-editor skill.

This script is deliberately conservative. It can scaffold the project, classify
raw inputs, record ffprobe/hash proof, and validate final artifacts. It does not
pretend a video is perfect without the proof reports produced by the edit loop.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v", ".mkv", ".webm"}
READINESS_READY = "ready_no_review_required"
READINESS_BLOCKED = "blocked_unproven"
READINESS_DRAFT = "draft_only"

PROOF_REQUIREMENTS = {
    "gap_report": "source/edit/proofs/gap-report.json",
    "retake_report": "source/edit/proofs/retake-report.json",
    "caption_report": "source/edit/proofs/caption-report.json",
    "layout_report": "source/edit/proofs/layout-report.json",
    "motion_collision_report": "source/edit/proofs/motion-collision-report.json",
    "audio_report": "source/edit/proofs/audio-report.json",
}


def now_iso() -> str:
    return datetime.now().astimezone().isoformat()


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def command_path(name: str) -> str | None:
    return shutil.which(name)


def run_command(args: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(args, text=True, capture_output=True, check=False)
    return proc.returncode, proc.stdout, proc.stderr


def ffprobe(path: Path) -> dict[str, Any]:
    if not command_path("ffprobe"):
        return {"status": "missing_tool", "tool": "ffprobe"}
    code, stdout, stderr = run_command(
        [
            "ffprobe",
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(path),
        ]
    )
    if code != 0:
        return {"status": "error", "stderr": stderr.strip()}
    try:
        payload = json.loads(stdout)
    except json.JSONDecodeError as exc:
        return {"status": "error", "stderr": f"invalid ffprobe json: {exc}"}
    payload["status"] = "ok"
    return payload


def video_stream(probe: dict[str, Any]) -> dict[str, Any] | None:
    for stream in probe.get("streams", []):
        if stream.get("codec_type") == "video":
            return stream
    return None


def has_audio(probe: dict[str, Any]) -> bool:
    return any(stream.get("codec_type") == "audio" for stream in probe.get("streams", []))


def duration_seconds(probe: dict[str, Any]) -> float | None:
    raw = probe.get("format", {}).get("duration")
    if raw is None:
        return None
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


def dimensions(probe: dict[str, Any]) -> tuple[int | None, int | None]:
    stream = video_stream(probe)
    if not stream:
        return None, None
    width = stream.get("width")
    height = stream.get("height")
    return int(width) if width else None, int(height) if height else None


def discover_videos(input_path: Path) -> list[Path]:
    input_path = input_path.expanduser().resolve()
    if input_path.is_file():
        if input_path.suffix.lower() not in VIDEO_EXTENSIONS:
            raise ValueError(f"Input file is not a supported video: {input_path}")
        return [input_path]
    if not input_path.is_dir():
        raise FileNotFoundError(f"Input path does not exist: {input_path}")
    videos = [
        path
        for path in sorted(input_path.rglob("*"))
        if path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS
    ]
    if not videos:
        raise FileNotFoundError(f"No supported videos found in: {input_path}")
    return videos


def score_file(path: Path, probe: dict[str, Any]) -> dict[str, Any]:
    name = path.name.lower()
    width, height = dimensions(probe)
    duration = duration_seconds(probe)
    audio = has_audio(probe)
    screen_score = 0.0
    camera_score = 0.0
    notes: list[str] = []

    if any(token in name for token in ["screen", "desktop", "loom", "slides", "share"]):
        screen_score += 3.0
        notes.append("filename suggests screen")
    if any(token in name for token in ["camera", "cam", "webcam", "face", "talking", "video"]):
        camera_score += 3.0
        notes.append("filename suggests camera")
    if width and height:
        aspect = width / max(height, 1)
        pixels = width * height
        if aspect >= 1.55 and pixels >= 1_500_000:
            screen_score += 1.5
            notes.append("wide high-resolution frame suggests screen")
        if pixels <= 1_500_000:
            camera_score += 0.75
            notes.append("lower-resolution frame can suggest webcam")
        if aspect < 1.2:
            camera_score += 0.5
            notes.append("portrait/square-ish frame can suggest camera")
    if audio:
        camera_score += 0.5
        notes.append("audio stream present")

    return {
        "path": str(path),
        "filename": path.name,
        "screen_score": round(screen_score, 3),
        "camera_score": round(camera_score, 3),
        "duration_seconds": duration,
        "width": width,
        "height": height,
        "has_audio": audio,
        "notes": notes,
    }


def classify_sources(videos: list[Path], probes: dict[str, dict[str, Any]]) -> dict[str, Any]:
    scored = [score_file(path, probes[str(path)]) for path in videos]
    blockers: list[str] = []

    if len(videos) == 1:
        item = scored[0]
        if item["screen_score"] > item["camera_score"] + 1:
            source_type = "screen_composite"
        elif item["camera_score"] > item["screen_score"] + 1:
            source_type = "talking_head"
        else:
            source_type = "unknown_single"
        return {
            "input_mode": "single_source",
            "confidence": 0.72 if source_type != "unknown_single" else 0.55,
            "source_type": source_type,
            "camera": str(videos[0]) if source_type == "talking_head" else None,
            "screen": str(videos[0]) if source_type == "screen_composite" else None,
            "single_source": str(videos[0]),
            "scored_sources": scored,
            "blockers": [],
        }

    screen_candidate = max(scored, key=lambda item: item["screen_score"])
    camera_candidate = max(scored, key=lambda item: item["camera_score"])
    if screen_candidate["path"] == camera_candidate["path"]:
        blockers.append("camera_screen_classification_conflict")

    screen_margin = screen_candidate["screen_score"] - sorted(
        [item["screen_score"] for item in scored], reverse=True
    )[1]
    camera_margin = camera_candidate["camera_score"] - sorted(
        [item["camera_score"] for item in scored], reverse=True
    )[1]
    confidence = max(0.0, min(0.95, 0.55 + (screen_margin + camera_margin) / 8))

    if confidence < 0.7:
        blockers.append("camera_screen_classification_low_confidence")

    durations = [item["duration_seconds"] for item in scored if item["duration_seconds"] is not None]
    max_delta = max(durations) - min(durations) if len(durations) >= 2 else None
    if max_delta is not None and max_delta > 5:
        blockers.append("raw_duration_delta_exceeds_5_seconds")

    return {
        "input_mode": "separate_camera_screen_or_multi_source",
        "confidence": round(confidence, 3),
        "camera": camera_candidate["path"] if camera_candidate["path"] != screen_candidate["path"] else None,
        "screen": screen_candidate["path"] if camera_candidate["path"] != screen_candidate["path"] else None,
        "single_source": None,
        "scored_sources": scored,
        "duration_delta_seconds": round(max_delta, 3) if max_delta is not None else None,
        "blockers": blockers,
    }


def relative_to_output(path: Path, output: Path) -> str:
    try:
        return str(path.relative_to(output))
    except ValueError:
        return str(path)


def ensure_dirs(output: Path) -> None:
    for rel in [
        "source/raw",
        "source/edit/proofs",
        "source/edit/verify",
        "source/edit/work",
        "source/shorts",
    ]:
        (output / rel).mkdir(parents=True, exist_ok=True)


def write_loop_ledger(output: Path, stage: str, lines: list[str]) -> None:
    ledger = output / "source/edit/loop-ledger.md"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    existing = ledger.read_text(encoding="utf-8") if ledger.exists() else "# Perfect YouTube Editor Loop Ledger\n"
    entry = "\n\n" + f"## {now_iso()} - {stage}\n" + "\n".join(f"- {line}" for line in lines) + "\n"
    ledger.write_text(existing.rstrip() + entry, encoding="utf-8")


def write_initial_manifests(output: Path, raw_manifest: dict[str, Any], blockers: list[str]) -> None:
    readiness = READINESS_BLOCKED if blockers else READINESS_DRAFT
    edit_manifest = {
        "schema_version": "1.0",
        "produced_by": "perfect-youtube-editor",
        "generated_at": now_iso(),
        "readiness_status": readiness,
        "transcript_final": False,
        "video_final": False,
        "shorts_final": False,
        "video_path": "source/video.mp4",
        "transcript_path": "source/transcript.md",
        "shorts_count": 0,
        "qa_status": "blocked" if blockers else "not_run",
        "edit_qa_path": "edit-qa.json",
        "raw_manifest_path": "source/raw/raw-input-manifest.json",
        "blocking_reasons": blockers,
    }
    edit_qa = {
        "schema_version": "1.0",
        "generated_at": now_iso(),
        "readiness_status": readiness,
        "qa_status": "blocked" if blockers else "not_run",
        "strict_gates": {},
        "proof_requirements": PROOF_REQUIREMENTS,
        "blocking_reasons": blockers,
    }
    write_json(output / "source/raw/raw-input-manifest.json", raw_manifest)
    write_json(output / "edit-manifest.json", edit_manifest)
    write_json(output / "edit-qa.json", edit_qa)


def write_work_order(output: Path, classification: dict[str, Any], brief: Path | None, config: Path | None) -> None:
    work_order = output / "source/edit/work-order.md"
    work_order.parent.mkdir(parents=True, exist_ok=True)
    work_order.write_text(
        "\n".join(
            [
                "# Perfect YouTube Editor Work Order",
                "",
                f"Generated: {now_iso()}",
                f"Input mode: {classification.get('input_mode')}",
                f"Classification confidence: {classification.get('confidence')}",
                f"Brief: {brief if brief else 'not provided; infer from transcript'}",
                f"Config: {config if config else 'not provided; use default preset'}",
                "",
                "## Required Edit Loop",
                "",
                "1. Transcribe with word-level timestamps.",
                "2. Infer or read title/promise/audience/CTA.",
                "3. Select strongest opening using existing spoken material.",
                "4. Remove retakes, false starts, low-value tangents, and accidental gaps over 0.25s.",
                "5. Render 16:9 long edit with bottom-right camera at 100 rounded corners when camera exists.",
                "6. Add first 30-60 seconds of collision-free motion graphics.",
                "7. Export up to five standalone captioned Shorts.",
                "8. Produce proof reports in source/edit/proofs/.",
                "9. Run this script with --stage qa.",
                "",
                "Do not mark ready without passing QA.",
            ]
        )
        + "\n",
        encoding="utf-8",
    )


def stage_intake(args: argparse.Namespace) -> int:
    output = args.output.expanduser().resolve()
    ensure_dirs(output)
    videos = discover_videos(args.input)
    probes = {str(path): ffprobe(path) for path in videos}

    blockers: list[str] = []
    for path, probe in probes.items():
        if probe.get("status") != "ok":
            blockers.append(f"ffprobe_failed:{path}:{probe.get('stderr') or probe.get('status')}")

    classification = classify_sources(videos, probes) if not blockers else {"blockers": blockers}
    blockers.extend(classification.get("blockers", []))

    raw_sources = []
    for path in videos:
        path = path.resolve()
        raw_sources.append(
            {
                "path": str(path),
                "sha256": sha256_file(path),
                "bytes": path.stat().st_size,
                "ffprobe": probes[str(path)],
            }
        )

    raw_manifest = {
        "schema_version": "1.0",
        "skill": "perfect-youtube-editor",
        "generated_at": now_iso(),
        "input_root": str(args.input.expanduser().resolve()),
        "raw_sources": raw_sources,
        "classification": classification,
        "sync": {
            "method": "not_yet_performed",
            "confidence": 0,
            "status": "pending_agent_edit_loop" if not blockers else "blocked",
        },
        "blocking_reasons": blockers,
    }

    write_initial_manifests(output, raw_manifest, blockers)
    write_work_order(output, classification, args.brief, args.config)

    lines = [
        f"intake discovered {len(videos)} video source(s)",
        f"classification status: {'blocked' if blockers else 'draft_ready_for_edit_loop'}",
    ]
    for blocker in blockers:
        lines.append(f"BLOCKER: {blocker}")
    write_loop_ledger(output, "intake", lines)

    if blockers:
        write_blockers(output, blockers)
    print(json.dumps({"stage": "intake", "output": str(output), "blockers": blockers}, indent=2))
    return 1 if blockers else 0


def proof_pass(path: Path) -> tuple[bool, str]:
    if not path.exists():
        return False, "missing"
    try:
        payload = read_json(path)
    except Exception as exc:
        return False, f"invalid_json:{exc}"
    status = str(payload.get("status") or payload.get("qa_status") or "").lower()
    if status != "pass":
        return False, f"status_not_pass:{status or 'missing'}"
    return True, "pass"


def check_video(path: Path, vertical: bool | None = None) -> tuple[bool, str, dict[str, Any]]:
    if not path.exists():
        return False, "missing", {}
    if path.stat().st_size <= 0:
        return False, "empty", {}
    probe = ffprobe(path)
    if probe.get("status") != "ok":
        return False, f"ffprobe_failed:{probe.get('stderr') or probe.get('status')}", probe
    width, height = dimensions(probe)
    if vertical is True and width and height and height <= width:
        return False, f"not_vertical:{width}x{height}", probe
    return True, "pass", probe


def write_blockers(output: Path, blockers: list[str]) -> None:
    blocker_path = output / "source/edit/blockers.md"
    blocker_path.parent.mkdir(parents=True, exist_ok=True)
    blocker_path.write_text(
        "# Perfect YouTube Editor Blockers\n\n"
        + f"Generated: {now_iso()}\n\n"
        + "\n".join(f"- {blocker}" for blocker in blockers)
        + "\n",
        encoding="utf-8",
    )


def stage_qa(args: argparse.Namespace) -> int:
    output = args.output.expanduser().resolve()
    blockers: list[str] = []
    strict_gates: dict[str, Any] = {}

    raw_manifest = output / "source/raw/raw-input-manifest.json"
    if not raw_manifest.exists():
        blockers.append("missing_raw_input_manifest")

    transcript = output / "source/transcript.md"
    if not transcript.exists() or transcript.stat().st_size == 0:
        blockers.append("missing_or_empty_transcript")
    else:
        strict_gates["transcript_exists"] = "pass"

    video_ok, video_msg, video_probe = check_video(output / "source/video.mp4")
    strict_gates["long_video"] = video_msg
    if not video_ok:
        blockers.append(f"long_video_{video_msg}")

    for name, rel in PROOF_REQUIREMENTS.items():
        ok, msg = proof_pass(output / rel)
        strict_gates[name] = msg
        if not ok:
            blockers.append(f"{name}_{msg}")

    shorts_dir = output / "source/shorts"
    shorts = sorted(shorts_dir.glob("*.mp4")) if shorts_dir.exists() else []
    shorts_results = []
    for short in shorts:
        ok, msg, probe = check_video(short, vertical=True)
        shorts_results.append({"path": relative_to_output(short, output), "status": msg})
        if not ok:
            blockers.append(f"short_failed:{short.name}:{msg}")

    readiness = READINESS_READY if not blockers else READINESS_BLOCKED
    qa_status = "pass" if not blockers else "blocked"
    edit_manifest = {
        "schema_version": "1.0",
        "produced_by": "perfect-youtube-editor",
        "generated_at": now_iso(),
        "readiness_status": readiness,
        "transcript_final": not any(blocker.startswith("missing_or_empty_transcript") for blocker in blockers),
        "video_final": video_ok and not blockers,
        "shorts_final": not any(blocker.startswith("short_failed") for blocker in blockers),
        "video_path": "source/video.mp4",
        "transcript_path": "source/transcript.md",
        "shorts_count": len(shorts),
        "shorts": [relative_to_output(path, output) for path in shorts],
        "qa_status": qa_status,
        "edit_qa_path": "edit-qa.json",
        "raw_manifest_path": "source/raw/raw-input-manifest.json",
        "blocking_reasons": blockers,
    }
    edit_qa = {
        "schema_version": "1.0",
        "generated_at": now_iso(),
        "readiness_status": readiness,
        "qa_status": qa_status,
        "strict_gates": strict_gates,
        "proof_requirements": PROOF_REQUIREMENTS,
        "ffprobe_results": {"long_video": video_probe},
        "shorts": shorts_results,
        "blocking_reasons": blockers,
    }
    write_json(output / "edit-manifest.json", edit_manifest)
    write_json(output / "edit-qa.json", edit_qa)
    if blockers:
        write_blockers(output, blockers)
    write_loop_ledger(
        output,
        "qa",
        [f"qa_status: {qa_status}", f"readiness_status: {readiness}"]
        + [f"BLOCKER: {blocker}" for blocker in blockers],
    )

    print(json.dumps({"stage": "qa", "output": str(output), "readiness_status": readiness, "blockers": blockers}, indent=2))
    return 0 if not blockers else 1


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Raw video file or folder containing raw videos")
    parser.add_argument("--output", required=True, type=Path, help="Output folder for source/edit artifacts")
    parser.add_argument("--brief", type=Path, help="Optional brief markdown or JSON")
    parser.add_argument("--config", type=Path, help="Optional project YAML/JSON config")
    parser.add_argument("--stage", choices=["intake", "qa", "all"], default="intake")
    parser.add_argument("--max-attempts", type=int, default=3, help="Repair attempts expected before blocking")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.stage == "intake":
        return stage_intake(args)
    if args.stage == "qa":
        return stage_qa(args)
    intake_code = stage_intake(args)
    if intake_code != 0:
        return intake_code
    return stage_qa(args)


if __name__ == "__main__":
    raise SystemExit(main())
