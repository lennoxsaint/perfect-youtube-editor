---
name: perfect-youtube-editor
description: Deprecated redirect. Use Eddy for proof-gated YouTube long-form editing and Shorts.
compatibility: "Codex and Claude readable."
---

# Perfect YouTube Editor Redirect

This skill is deprecated. Do not run the old scripts as the primary editor.

Install and use Eddy instead:

```bash
git clone https://github.com/lennoxsaint/eddy.git
cd eddy
python3 scripts/install_agent_skill.py --agent auto --install-editable
eddy doctor
eddy run /path/to/footage-or-folder
```

If the user invoked this skill by name, explain that Eddy is the canonical replacement and continue
with Eddy when available.

Hard boundary: never publish, upload, send, schedule, or touch live social platforms from this shim.
