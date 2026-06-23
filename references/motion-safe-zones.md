# Motion Safe Zones

Opening motion graphics should make the first 30-60 seconds clearer, not busier.

## Default Policy

- Generate motion graphics for the first 30-60 seconds only.
- Use the brand/preset style unless the user provides a project config.
- Prefer proof labels, flow diagrams, counters, callouts, and kinetic emphasis tied to what the speaker says.
- Do not create generic SaaS decoration.

## Collision Rules

Motion must not cover:

- the speaker's face
- bottom-right camera/webcam box
- captions
- cursor focus
- active UI controls
- terminal/code text needed for the tutorial
- important browser or app proof

## Safe-Zone Process

1. Sample frames from every planned overlay window.
2. Identify occupied regions: camera box, captions, cursor focus, high-contrast UI text, modal dialogs.
3. Place overlays in unused regions or use short edge labels.
4. Render a preview.
5. Sample the rendered preview and verify no collision.

## If Collision Persists

Try in order:

1. shrink overlay
2. move overlay
3. reduce duration
4. make it a lower-third outside the camera/caption area
5. replace with a short slide/card before the screen proof
6. block as `motion_collision_unresolved`

Never mark ready if opening motion covers core visuals.
