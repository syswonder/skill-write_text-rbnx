# Runtime config accepted by the write_text skill.
#
# This file documents the mapping passed as this package's `config:` value in
# robonix_manifest.yaml. Missing keys use the defaults below. Per-call MCP
# fields override these values; fields left at 0 / negative fall back to
# config as documented in each .srv.
#
# Everything is millimetres, matching the PLC and the paper frame.

config:
  # Workspace geometry (drawable area + pen heights) is read on activation
  # from the deployment repository's config/plotter.yaml (template:
  # config/plotter.example.yaml, also shipped in this repo). It is NOT
  # configured here; an optional `workspace:` mapping in config is only a
  # fallback used when that file is missing or malformed (the skill logs an
  # error) and accepts keys:
  #   x_min, x_max, y_min, y_max, z_up, z_down  (all floats, default 0.0)

  # ── write_text defaults ────────────────────────────────────────────
  # float mm >= 2.0, default: 10.0. Cap height of the text.
  font_size_mm: 10.0

  # float multiplier >= 1.0, default: 1.5. Baseline-to-baseline distance
  # = font_size_mm * line_spacing.
  line_spacing: 1.5

  # float mm >= 0, default: 0.5. Extra gap after every glyph.
  letter_spacing_mm: 0.5

  # float mm, default: 5.0. Left edge of the text origin.
  origin_x: 5.0

  # float mm, default: -1.0 (sentinel). Negative means "top-aligned default":
  # the top edge of the text block sits at the workspace top and lines
  # flow downward. A value >= 0 is the baseline of the first line.
  origin_y: -1.0

  # ── motion ─────────────────────────────────────────────────────────
  # The hdu_cass_plc primitive has no speed parameter: motion speed and
  # acceleration are PLC-side constants. This skill only sends one MCS
  # `move` per waypoint, blocking until PLC ACK.
  #
  # Pen heights (z_up/z_down) are planning geometry: they come from
  # config/plotter.yaml (never from a per-call workspace) and are encoded into
  # each waypoint's z.

  # bool, default: false. If true, run the primitive home routine after
  # every successful write_text. The per-call auto_home flag ORs with
  # this.
  auto_home: false

  # ── limits and timeouts ────────────────────────────────────────────
  # float seconds, default: 60.0. How long activation waits for the
  # primitive contracts to appear in Atlas.
  resolve_timeout_s: 60.0

  # int, default: 50000. Reject a plan larger than this before moving.
  max_points: 50000

  # float seconds, default: 600.0. Timeout applied to each move RPC and to
  # the home RPC; a job with N waypoints can take up to N × this value (the
  # primitive also has its own per-move ACK timeout). The key name is retained
  # for compatibility with existing deployment manifests.
  trajectory_timeout_s: 600.0
