#!/usr/bin/env python3
"""Validate the perfect-youtube-editor skill package."""

from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path


REQUIRED_REFERENCES = [
    "editing-doctrine.md",
    "input-detection-and-sync.md",
    "retention-edit-rules.md",
    "motion-safe-zones.md",
    "shorts-selection.md",
    "final-qa-gates.md",
]
REQUIRED_SCRIPTS = [
    "run_perfect_youtube_editor.py",
    "bootstrap_dependencies.py",
    "validate_perfect_youtube_editor_skill.py",
]
REQUIRED_TOP_LEVEL = [
    "SKILL.md",
    "README.md",
    "LICENSE",
    "evals/evals.json",
    "agents/openai.yaml",
]


def frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---\n"):
        raise ValueError("SKILL.md must start with YAML frontmatter")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError("SKILL.md frontmatter is not closed")
    result: dict[str, str] = {}
    for line in text[4:end].strip().splitlines():
        if ":" not in line:
            raise ValueError(f"invalid frontmatter line: {line}")
        key, value = line.split(":", 1)
        result[key.strip()] = value.strip().strip('"')
    return result


def validate_python(path: Path) -> str | None:
    try:
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except SyntaxError as exc:
        return f"{path}: syntax error: {exc}"
    return None


def validate(root: Path) -> tuple[list[str], list[str]]:
    failures: list[str] = []
    warnings: list[str] = []

    for rel in REQUIRED_TOP_LEVEL:
        path = root / rel
        if not path.exists() or path.stat().st_size == 0:
            failures.append(f"missing top-level artifact: {rel}")

    skill_md = root / "SKILL.md"
    if skill_md.exists():
        text = skill_md.read_text(encoding="utf-8")
        try:
            meta = frontmatter(text)
        except ValueError as exc:
            failures.append(str(exc))
            meta = {}
        if meta.get("name") != "perfect-youtube-editor":
            failures.append("frontmatter name must be perfect-youtube-editor")
        description = meta.get("description", "")
        if "Use this skill whenever" not in description:
            failures.append("frontmatter description must include trigger language")
        if len(description) > 1024:
            failures.append("frontmatter description exceeds 1024 characters")
        if len(text.splitlines()) > 220:
            warnings.append("SKILL.md is getting long; keep deeper mechanics in references")
        if "notion.com" in text.lower():
            failures.append("SKILL.md must not depend on the private Notion SOP")

    for reference in REQUIRED_REFERENCES:
        path = root / "references" / reference
        if not path.exists() or path.stat().st_size == 0:
            failures.append(f"missing reference: {reference}")

    for script in REQUIRED_SCRIPTS:
        path = root / "scripts" / script
        if not path.exists() or path.stat().st_size == 0:
            failures.append(f"missing script: {script}")
        else:
            error = validate_python(path)
            if error:
                failures.append(error)

    all_text = "\n".join(
        path.read_text(encoding="utf-8", errors="ignore")
        for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in {".md", ".py", ".json", ".yaml", ".yml", ""}
    )
    forbidden_patterns = [
        "dx_" + "bearer_",
        "dx_" + "secret_",
        r"app\.notion\.com/p/lennoxsaint",
        r"/Users/lennoxsaint/content-pipeline/2026-06-15-threadify-agent-lead-loop/source/.*\.(mp4|mov)",
    ]
    for pattern in forbidden_patterns:
        if re.search(pattern, all_text, flags=re.IGNORECASE):
            failures.append(f"forbidden private or secret pattern found: {pattern}")

    return failures, warnings


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill_root", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    failures, warnings = validate(args.skill_root.expanduser().resolve())
    if failures:
        print("verdict: fail")
        for failure in failures:
            print(f"FAIL: {failure}")
    else:
        print("verdict: pass")
    for warning in warnings:
        print(f"WARN: {warning}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
