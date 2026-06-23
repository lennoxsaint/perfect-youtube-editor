---
name: perfect-youtube-editor
description: "Turn raw footage into a proof-gated YouTube edit. Use this skill whenever the user gives raw video, Loom-style screen footage, separate camera and screen recordings, asks for a retention-optimized YouTube edit, wants word gaps removed, retakes removed, bottom-right picture-in-picture, opening motion graphics, or captioned Shorts. The skill must loop until strict QA passes or hard-block with exact blockers; never claim no-review readiness without proof."
compatibility: "Codex-first, Claude-readable. Requires local filesystem access, ffmpeg/ffprobe, Python 3.10+, and a local transcription/editing path such as video-use, WhisperX, or equivalent."
---

# Perfect YouTube Editor

This skill turns raw footage into a verified YouTube long-form edit plus up to five strong captioned Shorts.

The promise is not "always perfect." The promise is stricter and more honest:

> Only mark the output `ready_no_review_required` when automated proof gates pass. If proof fails, keep repairing. If proof still fails, hard-block with exact reasons.

## Quick Start

Run the deterministic intake and contract scaffold first:

```sh
python3 ~/.codex/skills/perfect-youtube-editor/scripts/run_perfect_youtube_editor.py \
  --input /path/to/raw-or-folder \
  --output /path/to/output-folder \
  --brief /path/to/brief.md
```

Then execute the edit loop described below. After rendering, run the same script in QA mode:

```sh
python3 ~/.codex/skills/perfect-youtube-editor/scripts/run_perfect_youtube_editor.py \
  --input /path/to/raw-or-folder \
  --output /path/to/output-folder \
  --stage qa
```

## Required References

Read only the references needed for the current stage:

- `references/editing-doctrine.md` before making editorial decisions.
- `references/input-detection-and-sync.md` before classifying footage.
- `references/retention-edit-rules.md` before cutting transcript.
- `references/motion-safe-zones.md` before building opening graphics.
- `references/shorts-selection.md` before selecting Shorts.
- `references/final-qa-gates.md` before claiming readiness.

## Inputs

Accept any of these shapes:

1. One talking-head video.
2. One Loom-style or composite screen recording.
3. Two files: camera/webcam video plus screen recording.

Optional brief or config can provide title, promise, audience, CTA, brand colors, caption style, correction dictionary, and layout overrides. If no brief exists, infer a working brief from the transcript and artifact it in `source/edit/inferred-brief.md`.

## Output Contract

Create this structure inside the output folder:

```text
source/
  video.mp4
  transcript.md
  shorts/
    short-01.mp4
    ...
  raw/
    raw-input-manifest.json
  edit/
    inferred-brief.md
    loop-ledger.md
    blockers.md              only when blocked
edit-manifest.json
edit-qa.json
```

`source/video.mp4` and Shorts may exist as draft assets, but they are not review-free until `edit-manifest.json` and `edit-qa.json` both mark `ready_no_review_required`.

## Non-Negotiable Edit Defaults

- Long-form canvas: 16:9, 1920x1080, 30fps unless source requires otherwise.
- Use the screen as primary canvas when screen footage exists.
- Place camera/webcam in the bottom-right corner by default.
- Set camera/webcam rounded corners to 100.
- Apply clean audio normalization and noise/studio-style cleanup when available.
- Remove retakes; keep the strongest final take of repeated phrases.
- Shorten retained accidental word gaps over `0.25s` to roughly `0.10-0.14s`.
- Preserve useful personality, jokes, swear words, emphasis, and real energy.
- Never use AI regenerate/overdub to invent words that were not spoken.
- Correct obvious transcript/product names before captions: Threadify, OpenClaw, Codex, ChatGPT, Notion, Skool, Kit, Descript, HyperFrames, video-use.

## Edit Loop

1. **Preflight and intake.** Run `run_perfect_youtube_editor.py --stage intake`. Confirm inputs are classified and raw hashes are recorded.
2. **Transcribe.** Use word-level timestamps. Prefer video-use/Scribe when available; local WhisperX forced alignment is the sanctioned fallback. Cache transcripts.
3. **Select hook.** Rebuild the opening from existing spoken material only. Start with the strongest cold-open promise, proof, or tension in the transcript.
4. **Build EDL.** Remove retakes, dead air, repeated setup, false starts, and low-value tangents. Keep the core promise, proof, tutorial steps, and CTA intact.
5. **Render long edit.** Use word-boundary cuts, small edge padding, and short fades so there are no clipped words or pops.
6. **Compose layout.** Use screen-first layout with bottom-right camera. Reframe or crop only to protect readable screen content.
7. **Create opening motion.** Build motion graphics only for the first 30-60 seconds unless the user asks otherwise. Confirm overlays do not cover the face, captions, cursor focus, or core UI.
8. **Select Shorts.** Export up to five standalone vertical Shorts only if they have cold-open hooks, clear context, and complete payoff.
9. **QA.** Run `run_perfect_youtube_editor.py --stage qa`, then fix every failure and rerender.
10. **Finalize or block.** Mark `ready_no_review_required` only when all strict gates pass. Otherwise write `source/edit/blockers.md`.

## Readiness Status

Use exactly one:

- `ready_no_review_required`: final exports exist and strict QA passed.
- `blocked_unproven`: the edit could not be proven clean after repair attempts.
- `draft_only`: useful render exists but still requires review or manual repair.

## Hard Stop Conditions

Stop and write exact blockers instead of guessing when:

- camera vs screen classification confidence is too low
- input durations or sync cannot be reconciled
- word-level transcription fails
- retake/gap/caption/collision QA cannot pass after repair attempts
- final render, transcript, manifest, or QA artifact is missing
- motion graphics cannot be proven collision-free
- fewer than five Shorts pass standalone gates; export only the passing Shorts

## Public Safety

This skill edits local footage only. It must not publish, upload, send, schedule, post, deploy, or touch live social platforms. Any public distribution is a separate explicit workflow.
