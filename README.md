# skill-write_text-rbnx

Robonix skill that converts Chinese/English text into pen-up/down
waypoints and executes them through the hdu_cass_plc primitive.

The skill never talks TCP or PLC. It resolves
`robonix/primitive/hdu_cass_plc/{move,home}` through Atlas and
sends one MCS `move` per planned waypoint (each blocks until PLC ACK).
Homing and power control remain primitive MCP tools (`home`,
`power_on` / `power_off` / `get_state`).

## Capability surface

| Contract | Mode | Transport | Source / handler |
| --- | --- | --- | --- |
| `robonix/skill/write_text/write` | rpc + MCP | MCP | `write(text, font_size_mm, line_spacing, letter_spacing_mm, origin_x, origin_y, dry_run, auto_home, workspace)` |

Lifecycle uses the framework-provided shared `robonix/lifecycle/driver`.

The MCP tool returns `success`, `message`, `points`, the planned bounding
box (`min_x`, `max_x`, `min_y`, `max_y`), and `elapsed_s`. Every call
validates the complete plan before moving. Out-of-workspace points, an
empty plan, or more than `max_points` waypoints return `success=false` with
no motion.

`dry_run=true` plans and validates only; `auto_home=true` runs the
primitive home routine after a successful write. Numeric request fields use
`0` as "use the configured default" (`origin_y <= 0` selects the configured
value, where a negative config means top alignment). `workspace` overrides
only the drawable x/y rectangle for this call; an all-zero or invalid x/y
rectangle falls back to the configured workspace, and pen heights always come
from `config/plotter.yaml` (request `z_up`/`z_down` are ignored).

## Text pipeline

```text
text
  ├─ ASCII A-Z a-z 0-9 ──→ geometry/hershey_simplex.py (single-stroke vector font)
  └─ 3755 GB2312 level-1 hanzi ─→ geometry/hanzi_data.py (stroke medians)
                │
                ▼
geometry/text.py   scale (cap height = font_size_mm), letter spacing, line
                   spacing, cursor, overflow checks
                │
                ▼
write_text/text.py   Workspace / TextOptions → geometry TextConfig → absolute (x, y, z)
                │
                ▼
write_text/plan.py   dedupe → workspace / pen-height checks → max_points → bounds
                │
                ▼
write_text/primitive_client.py   one MCS Move per waypoint → hdu_cass_plc primitive
```

The vendored single-stroke font contains **no punctuation**: `，。！？：；、`
and their ASCII equivalents raise `TextError` instead of being silently
dropped. ASCII letters (both cases), digits, spaces, and newlines are
supported. There is no left/centre/right alignment; horizontal placement is
`origin_x`.

## Boot ordering

This skill must come **after** the hdu_cass_plc primitive
(`primitive-hdu-cass-plc-rbnx`) in the deployment manifest. Activation resolves `move` and `home`; if the primitive is not
registered yet, activation returns `Deferred` and retries on the next MCP
call.

## Driver-init lifecycle

`scripts/start.sh` execs the package-local `.venv/bin/python -u -m write_text.main`.

1. `CMD_INIT`: parse and validate config only; no primitive connection.
2. `CMD_ACTIVATE`: resolve `move` and `home` through Atlas, then read
   `config/plotter.yaml` once to refresh the workspace and pen heights.
3. `CMD_DEACTIVATE` / `CMD_SHUTDOWN`: close the gRPC channels.

## Layout

```text
skill-write_text-rbnx/
├── package_manifest.yaml
├── pyproject.toml                       # package-local .venv dependencies
├── config/plotter.example.yaml          # deployment geometry template
├── capabilities/
│   ├── write.v1.toml                    # robonix/skill/write_text/write
│   ├── lib/plot/{msg,srv}/...           # Workspace.msg + WriteText.srv
│   ├── lib/hdu_cass_plc/srv/...         # mirrored primitive IDL (consume-only)
│   └── primitive/hdu_cass_plc/...       # mirrored, consume-only contracts
├── write_text/
│   ├── main.py                          # MCP tool + lifecycle
│   ├── text.py                          # Workspace/TextOptions → geometry → waypoints
│   ├── plan.py                          # dedupe, validation, bounds
│   ├── primitive_client.py              # Atlas discovery + gRPC calls
│   └── geometry/                        # vendored font + layout + plotter.yaml reader
├── scripts/{build,start}.sh
├── tests/{test_text,test_plan,test_primitive_client,test_plotter_config}.py
├── CAPABILITY.md / config.spec / LICENSE / THIRD_PARTY_NOTICES.md
└── licenses/ARPHICPL.TXT
```

The mirrored `capabilities/primitive/hdu_cass_plc/*` files exist only so
`rbnx codegen --mcp` emits the gRPC stubs this skill calls. They are not
listed in `package_manifest.yaml`, so Atlas does not treat the skill as a
provider of those contracts.

## Config

Deployment config lives in the `write_text` skill `config` block of the robot
deployment manifest (robot-hdu-cartesian). Full defaults and constraints are in
[`config.spec`](config.spec). Copy `config/plotter.example.yaml` to the
deployment repository's `config/plotter.yaml` (or a package-local
`config/plotter.yaml` when developing standalone) and edit it for the machine.

```yaml
# Drawable area and pen heights are NOT configured here. They are read
# on activation from config/plotter.yaml in the deployment repository
# (template: config/plotter.example.yaml).
font_size_mm: 10.0     # cap height; minimum 2.0 mm
line_spacing: 1.5      # baseline-to-baseline = font_size_mm * line_spacing
letter_spacing_mm: 0.5
origin_x: 5.0          # left edge of the text origin
origin_y: -1.0         # negative -> default: block top-aligned at workspace top
auto_home: true        # as shipped in robonix_manifest.yaml
resolve_timeout_s: 60.0
max_points: 50000
trajectory_timeout_s: 600.0
```

Per-call MCP fields override the config. Numeric fields use `0` as the
"use configured default" sentinel; a negative configured `origin_y` selects
the default top-aligned layout. An optional `workspace:` mapping in the config
is only a fallback used when `config/plotter.yaml` cannot be loaded; it accepts
`x_min`, `x_max`, `y_min`, `y_max`, `z_up`, `z_down`.

The hdu_cass_plc primitive has no speed parameter. The PLC owns motion
speed/acceleration; there is no skill-level override.

## Coordinates and pen heights

- Units: millimetres; paper origin at the lower-left, +X right, +Y up.
- The drawable area (`x_min`..`x_max`, `y_min`..`y_max`) and pen heights
  (`z_up`/`z_down`) are read from `config/plotter.yaml` on activation
  (`get_geometry()`); this skill hardcodes none of them. If the lookup fails,
  activation degrades to the configured fallback workspace (or all-zero, which
  rejects plans). Lookup order: absolute path, `$ROBONIX_WORKSPACE`, deployment
  root (walking up to `robonix_manifest*.yaml`), `$RBNX_INVOCATION_CWD`, cwd,
  package root.
- The skill encodes `z_up` / `z_down` into every waypoint; the PLC uses the
  per-point `z`.

## Build / run standalone

This repository is self-contained: `pyproject.toml` declares its dependencies
and `scripts/build.sh` creates/uses a package-local `.venv`, installs the
package plus `[dev]` and `$(rbnx path robonix-api)`, and runs `rbnx codegen`.
`scripts/start.sh` runs the skill with that `.venv`.

```bash
bash scripts/build.sh
.venv/bin/python -m pytest tests -q
rbnx build -p .                             # validate + build through rbnx
```

`rbnx boot` launches the skill from a deployment manifest. To run it manually,
use the same Atlas endpoint as the primitive:

```bash
ROBONIX_ATLAS=127.0.0.1:50051 bash scripts/start.sh
```

Tests cover the geometry/layout, plan validation, plotter configuration
lookup, and the gRPC client binding; they need Python packages `grpcio`,
`grpcio-tools`, and `robonix_api` (installed by `scripts/build.sh`) but no
running Robonix stack and no PLC.

## Verification

```bash
rbnx caps | grep skill/write_text
# Expected: write_text provider with
#   robonix/skill/write_text/write
```

Then use a dry run before moving:

```text
Ask Pilot: write "Hello XYZ" with dry_run=true and report the point count.
```

An empty plan or an out-of-bounds plan returns `success=false` before any
motion. Unsupported punctuation fails the same way.

## Limits

- No punctuation and no hanzi outside the 3755 level-1 set.
- No alignment modes; position with `origin_x` / `origin_y`.
- No per-point speed or pressure control.
- No STOP command; a failed job leaves the pen where it stopped.
- Power loss discards the absolute position; home manually before the next job.

## License

MIT. See [LICENSE](LICENSE).

The vendored Chinese stroke data (`write_text/geometry/hanzi_data.py`) is
derived from hanzi-writer-data / Arphic fonts under the Arphic Public License;
see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and
[`licenses/ARPHICPL.TXT`](licenses/ARPHICPL.TXT).