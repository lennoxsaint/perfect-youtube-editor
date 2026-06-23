# Perfect YouTube Editor

A Codex-first skill for turning raw footage into a proof-gated YouTube edit plus Shorts.

The core rule is simple: the skill only marks a video `ready_no_review_required` when automated QA can prove the edit passed. If it cannot prove that, it writes exact blockers instead of pretending the video is finished.

## Install

```sh
mkdir -p ~/.codex/skills
git clone https://github.com/lennoxsaint/perfect-youtube-editor.git ~/.codex/skills/perfect-youtube-editor
```

## Use

```sh
python3 ~/.codex/skills/perfect-youtube-editor/scripts/run_perfect_youtube_editor.py \
  --input /path/to/raw-or-folder \
  --output /path/to/output-folder
```

Then invoke Codex with the skill and ask it to complete the edit loop. Run QA at the end:

```sh
python3 ~/.codex/skills/perfect-youtube-editor/scripts/run_perfect_youtube_editor.py \
  --input /path/to/raw-or-folder \
  --output /path/to/output-folder \
  --stage qa
```

## What It Supports

- one raw talking-head video
- one Loom-style or composite screen recording
- separate camera and screen recordings
- bottom-right camera/webcam layout
- tight retention edits
- retake removal
- first 30-60 seconds of safe-zone motion graphics
- up to five strong captioned Shorts

## Boundary

This repository does not publish, upload, schedule, or post anywhere. It produces local review/export artifacts only.
