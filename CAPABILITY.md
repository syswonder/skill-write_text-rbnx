---
description: Text-writing skill — lay out Chinese/English text with the single-stroke font and write it with the plotter pen.
---

# write_text skill

Converts text into pen-up/pen-down waypoints using the single-stroke
font, then executes them through the hdu_cass_plc primitive. It never touches
the PLC directly.

## MCP tool

### `write` (`robonix/skill/write_text/write`)

Write Chinese/English text on the paper.

- `text` (string, required): ASCII `A-Z a-z 0-9`, space, newline, and the 3755
  GB2312 level-1 hanzi in the vendored single-stroke font.
- **Punctuation is not supported** (`，。！？：；、` etc.); such characters
  return `success=false` rather than being skipped. Strip or replace them
  before calling.
- Layout arguments (millimetres):
  - `font_size_mm` — cap height; default 10.0 mm, minimum 2.0 mm.
  - `line_spacing` — multiplier of `font_size_mm`; default 1.5.
  - `letter_spacing_mm` — extra gap per glyph; default 0.5 mm.
  - `origin_x` — left edge of the text block; default 5.0 mm.
  - `origin_y` — baseline of the first line, or `0`/negative to use the
    configured default; a negative configured value selects the top-aligned
    default (block top-aligned at the workspace top).
  - `workspace` — override only the drawable x/y rectangle; all-zero or invalid
    x/y bounds fall back to the configured workspace; pen heights (`z_up`/
    `z_down`) always come from `config/plotter.yaml`.
- `dry_run=true` returns the waypoint count and bounding box without moving.
- `auto_home=true` runs the primitive home routine after a successful write.

Numeric fields use `0` as "use the configured default" (and `origin_y <= 0`
selects the configured default).

## Motion parameters and homing

The hdu_cass_plc primitive has no speed parameter (speed is a PLC-side
constant), and pen heights come from `config/plotter.yaml`. The skill never
calls power or motion parameters of its own; the primitive's MCP tools are
available directly to Pilot/LLM:

- `power_on` / `power_off` — enable/disable the axis group.
- `home` — home the machine on request.
- `get_state` — read measured position and status.

## Coordinates

- Units: millimetres; paper origin at the lower-left, +X right, +Y up.
- Drawable area and pen heights are read from `config/plotter.yaml` on
  activation; this skill hardcodes none of them. A request `workspace`
  overrides only x/y for that call; pen heights never come from the request.
- Out-of-bounds plans return `success=false` before any motion.
