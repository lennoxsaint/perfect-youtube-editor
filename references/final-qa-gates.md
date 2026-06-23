# Final QA Gates

Only `ready_no_review_required` means the user can skip review.

## Required Artifacts

- `source/video.mp4`
- `source/transcript.md`
- `source/raw/raw-input-manifest.json`
- `edit-manifest.json`
- `edit-qa.json`
- `source/edit/loop-ledger.md`
- `source/shorts/*.mp4` when Shorts pass

## Required Status

`edit-manifest.json` and `edit-qa.json` must agree on:

- `readiness_status: ready_no_review_required`
- `qa_status: pass`
- no blocking reasons

## Long-Form Gates

- output file exists and is non-empty
- ffprobe can read the file
- duration is plausible for the retained transcript
- no accidental retained word gaps over threshold
- no obvious retakes remain
- no cut clips words
- no audible pops at cut boundaries
- captions, if present, are readable
- bottom-right camera is present when camera footage exists
- camera rounded corners are set to 100 or the local renderer's equivalent
- opening motion does not collide with face, captions, cursor focus, or core UI

## Shorts Gates

For each Short:

- vertical 1080x1920 or documented equivalent
- readable captions
- cold-open hook
- standalone context
- complete payoff
- no hidden face or proof UI

## Loop Policy

Repair failures and rerun QA. If the same symptom fails three times with no new evidence, stop that loop and write `source/edit/blockers.md` with:

- exact symptom
- evidence path
- repair attempts
- smallest next action
