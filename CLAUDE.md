# Metropolaris: notes for Claude

The project rules live in `AGENTS.md` (shared with Codex); edit them there, not here.

@AGENTS.md

## Claude Code only
- A modal dialog in the live Houdini session (for example the Update button's confirmation) blocks the bridge until
  the owner answers it, so do not press that button through the bridge.
- The viewport renderer may be Karma XPU, which never draws guide-purpose prims (Points / Boxes / Spheres displays):
  switch the Scene Viewer to Houdini GL/VK to check them.
