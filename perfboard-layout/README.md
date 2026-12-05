---
tier: project
domain: meta
status: active
---

# perfboard-layout

Declarative `2.54 mm` (`0.1"`) perfboard layout designer, Design Rule Checker (DRC), orthogonal A*
auto-router, and PNG diagram generator (`Top / Component-Side View` and horizontally mirrored
`Bottom / Solder-Side View`).

## Commands

```bash
# List built-in breakout module presets and their 0° anchor pin coordinates
perfboard-layout presets

# Scaffold a new layout.json
perfboard-layout init layout.json --cols 20 --rows 14

# Auto-route orthogonal tracks for nets specifying "connect": [[col, row], ...]
perfboard-layout route layout.json

# Run Design Rule Check (orthogonality, bounds, 0 net crossings, NC pin isolation, full net connectivity)
perfboard-layout drc layout.json

# Render Top + Mirrored Solder PNGs (and optional Markdown build sheet)
perfboard-layout render layout.json --out-dir . --prefix perfboard --markdown BUILD.md
```

## Testing

```bash
python3 -m unittest discover -s meta/SKILLS/perfboard-layout/tests -v
```
