# Input Detection And Sync

The skill supports three input shapes:

1. one talking-head file
2. one composite or Loom-style screen recording
3. separate camera and screen files

## Classification Signals

Use all available signals, not one filename guess:

- filename hints: `screen`, `screen-recording`, `loom`, `desktop`, `camera`, `cam`, `webcam`, `face`, `video`
- resolution and aspect ratio
- frame rate
- duration match
- audio stream presence
- sampled frames
- face detection when OpenCV or another local detector is available
- whether the image looks like a desktop capture or a face-first camera frame

## Confidence Rules

- A single file is valid as `single_source`; classify as `talking_head`, `screen_composite`, or `unknown_single`.
- Two files should resolve to exactly one `camera` and one `screen`.
- If both files score as the same type or confidence is low, block with a one-line instruction asking the user to label files.
- Do not guess silently. A wrong layer assignment ruins the edit.

## Sync Rules

Preferred sync order:

1. shared waveform cross-correlation
2. matching embedded timecode if present
3. matching duration and manual zero-offset only if both files start together

If no reliable sync signal exists, produce `blocked_unproven` and name the missing sync evidence.

## Raw Manifest

Always write `source/raw/raw-input-manifest.json` with:

- source paths
- SHA-256 hashes
- ffprobe metadata
- classification confidence
- sync method and confidence
- duration delta
- blocker status when unresolved
