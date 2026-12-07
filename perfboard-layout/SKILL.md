---
name: perfboard-layout
description: 'Design, DRC-verify, auto-route, and render 2.54mm perfboard / protoboard wiring layouts (Top Component View + Mirrored Bottom Solder View PNGs + Markdown build sheet). Use whenever the user asks to lay out breakout modules on a perfboard, optimize perfboard wire routing, eliminate wire crossovers, or render perfboard wiring diagrams.'
---

# Perfboard Layout (`perfboard-layout`)

Declarative `2.54 mm` (`0.1"`) perfboard layout designer, Design Rule Checker (DRC), orthogonal A*
auto-router, and high-contrast PNG diagram renderer (`Top / Component-Side View` + horizontally
mirrored `Bottom / Solder-Side View`).

```bash
PB=~/.claude/skills/perfboard-layout/perfboard-layout
```

## Workflow

1. **Inspect modules & pinouts:**
   - Check built-in module presets first:
     ```bash
     "$PB" presets
     ```
   - If the user provides photos of new breakout boards (`breakout_photos/`), view the images to
     record:
     - Pin count, pin order, and header edge (`N`, `S`, `E`, `W`).
     - Board outline in `0.1"` (`2.54 mm`) grid units relative to the header pins (remember standard
       pin pitch is `1` grid unit per pin).
     - Any overhang connectors (such as USB-C ports that should sit at a board perimeter edge).

2. **Choose module placements & rotations to eliminate crossovers:**
   - **Rule 1 (Match pin order by rotating `180°`):** Before accepting a crossover on a bus (I2C
     `SDA`/`SCL`, UART `TX`/`RX`/`PPS`, CAN `CRX`/`CTX`/`S`), check whether rotating the peripheral
     module `180°` reverses its header pin order so parallel tracks run straight into the MCU header
     without crossing.
   - **Rule 2 (Keep 1–2 rows/columns clear outside long headers):** Place perimeter headers at
     `Row 3` or `Row 4` (rather than `Row 1`) so `Row 1` and `Row 2` stay open as horizontal routing
     channels (`5V` outer ring, `GND` inner ring, pull-ups bridging over intermediate pins).
   - **Rule 3 (Use the center channel between dual-row MCU headers):** A dual-row MCU like the
     Seeed XIAO (`6` columns between left and right headers) has a `5`-column interior channel
     (`Cols c+1 .. c+5`) ideal for routing signals vertically down from top-mounted breakouts and
     turning horizontally into the MCU pins.

3. **Write `<project>/hardware/<family>/perfboard_<name>/layout.json` (or `.yaml`)** (the folder layout: `embedded/docs/topics/kicad-board-workflow.md` in the workspace):
   - Place modules using `preset` + `anchor: [col, row]` + `rotation: 0|90|180|270` (or custom inline
     `box` + `pins`).
   - Add discrete `axial_components` (resistors, diodes, jumpers) and off-board wire landings in
     `pins`.
   - Define `nets` with `connect: [[c1, r1], ...]` (for auto-routing and connectivity DRC) and/or
     explicit orthogonal `tracks: [[[c1, r1], [c2, r2], ...]]`.

4. **Route, verify DRC, and render Top + Mirrored Solder views:**
   ```bash
   "$PB" route layout.json        # optional: auto-routes any net with 'connect' and missing tracks
   "$PB" drc layout.json          # verifies bounds, orthogonality, 0 shorts/crossings, NC pins, connectivity
   "$PB" render layout.json       # renders perfboard_top_view.png and perfboard_solder_view.png
   ```

5. **Visually inspect both rendered PNGs (`view` tool):**
   - Always open both `perfboard_top_view.png` and `perfboard_solder_view.png` after rendering.
   - Check that no pin callout badge (`pos: "N"|"S"|"E"|"W"`) or module banner overlaps an adjacent
     pin or hides a critical track corner. Adjust `pos` in `pin_overrides` or `banner_pos` on the
     module until both views read cleanly.

## Spec Format (`layout.json`)

```json
{
  "board": {
    "cols": 20,
    "rows": 14,
    "title": "Project Name — 20×14 Perfboard Layout (Zero Crossings)"
  },
  "photo_dir": "../breakout_photos",
  "modules": [
    {
      "preset": "xiao-esp32c6",
      "anchor": [14, 14],
      "rotation": 180,
      "photo": "xiao_top.png",
      "pin_overrides": {
        "D8": {"label": "D8 GRX"},
        "D9": {"label": "D9 GTX"}
      }
    }
  ],
  "pins": {
    "4,12": {"label": "OBD 12V", "color": "#f50057", "pos": "N"}
  },
  "axial_components": [
    {"from": [10, 13], "to": [13, 13], "label": "2.2kΩ Shunt", "color": "#4fc3f7"}
  ],
  "nets": [
    {
      "id": "5V",
      "color": "#ff3b30",
      "description": "+5V Rail",
      "connect": [[6, 14], [8, 14], [3, 7], [15, 4], [18, 14]],
      "tracks": [
        [[6, 14], [8, 14]],
        [[6, 14], [1, 14], [1, 1], [20, 1], [20, 14], [18, 14]],
        [[1, 7], [3, 7]],
        [[15, 1], [15, 4]]
      ]
    }
  ]
}
```
