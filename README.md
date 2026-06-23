# Perfect YouTube Editor Has Moved To Eddy

This repo is now a redirect shim.

Use Eddy instead:

```bash
git clone https://github.com/lennoxsaint/eddy.git
cd eddy
python3 scripts/install_agent_skill.py --agent auto --install-editable
eddy doctor
eddy run /path/to/footage-or-folder
```

Eddy is the canonical editor skill and repo. It handles the long-form edit, Studio-Sound-style local
audio cleanup, blinkless screen-first renders, bottom-right long-form camera layout, stacked Shorts
with karaoke captions, and proof-gated QA.

This shim remains only so old prompts, links, and installed skills do not strand an agent on stale
instructions. It must not be extended with new editing logic.

Boundary: no publishing, uploading, sending, scheduling, or live social actions. Eddy produces local
review/export artifacts only.
