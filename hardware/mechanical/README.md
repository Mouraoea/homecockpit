# Cockpit mechanical generation (HomeRacker modules)

Parametric module boxes built from vendored [HomeRacker](vendor/homeracker/) supports and connectors.

## Prerequisites

- Python 3.10+
- PyYAML: `pip install -r hardware/mechanical/requirements.txt`

## One-time toolchain setup

From the HomeRacker vendor directory:

```bash
cd hardware/mechanical/vendor/homeracker
pip install -e cmd/scadm
scadm install
```

This installs bundled OpenSCAD nightly and BOSL2 under `vendor/homeracker/bin/openscad/`.

## Generate a module

From the repository root:

```bash
python build_model.py module_radio
python build_model.py module_radio_wide
```

Output goes to `build/mechanical/<module_name>/` by default.

Equivalent (explicit paths):

```bash
python hardware/mechanical/scripts/generate_module.py --module module_radio
```

Outputs:

| File | Description |
|------|-------------|
| `build_spec.json` | Topology, part counts, positioned instances |
| `assembly.scad` | OpenSCAD assembly for preview |
| `assembly.stl` | Combined 3D preview mesh |
| `parts/*.stl` | Printable part STLs (deduplicated) |
| `bom.json` / `bom.csv` | Bill of materials |
| `manifest.json` | Viewer metadata |
| `open_assembly.bat` / `.ps1` | Launch OpenSCAD with BOSL2 configured |

## Preview in OpenSCAD (GUI)

`assembly.scad` includes HomeRacker core, which depends on **BOSL2** via `OPENSCADPATH`. Opening the file directly in OpenSCAD (File → Open) will fail with `Can't open include file 'BOSL2/std.scad'`.

Use one of these instead:

```bash
# From repo root — launches bundled OpenSCAD with OPENSCADPATH set
python hardware/mechanical/scripts/open_assembly.py build/mechanical/module_radio/
```

Or double-click **`open_assembly.bat`** in the output folder (`build/mechanical/module_radio/`).

To open manually in your own OpenSCAD install, set the user environment variable:

```text
OPENSCADPATH = <repo>/hardware/mechanical/vendor/homeracker/bin/openscad/libraries
```

Then restart OpenSCAD and open `assembly.scad`.

## Individual steps

Prefer **`python build_model.py <module>`** from the repo root (runs all steps below automatically).

**After changing a module YAML**, re-run `build_model.py` — partial scripts only read existing `build_spec.json` / `assembly.scad`.

```bash
python hardware/mechanical/scripts/convert_module.py --module module_radio_wide --output build/mechanical/module_radio_wide/
python hardware/mechanical/scripts/generate_homeracker.py --input build/mechanical/module_radio_wide/
python hardware/mechanical/scripts/build_bom.py --input build/mechanical/module_radio_wide/
python hardware/mechanical/scripts/export_assembly.py --input build/mechanical/module_radio_wide/
```

Or use the orchestrator (same as `build_model.py`):

```bash
python hardware/mechanical/scripts/generate_module.py --module module_radio_wide
```

## Module definitions

- Shared settings: [`modules/settings.yaml`](modules/settings.yaml) (`print_limit_units`, connector policy)
- Module presets: any `modules/*.yaml` except `settings.yaml` (must include top-level `id:`)
- Examples: [`module_radio.yaml`](modules/module_radio.yaml), [`module_radio_wide.yaml`](modules/module_radio_wide.yaml)

Frame topology follows C-B-C (connector-beam-connector) with **3D3W** corners. PoC generates the scaffold only; face panels are reserved in YAML for later.

## Print-length splitting

Printer bed limit: **16 HR units (240 mm)** per support piece (`print_limit_units` in [`settings.yaml`](modules/settings.yaml)).

Segment count uses the smallest `n` where each piece is `<= 16` HR units and inline **1D2W** splices (1 unit each) fill the total span:

```text
n = ceil((L + 1) / 17)
material = L - (n - 1)
segments = even_split(material, n)   # each <= 16
```

| Beam length `L` | Segments | Example split | Splices |
|-----------------|----------|---------------|---------|
| 16 | 1 | `[16]` | 0 |
| 17 | 2 | `[8, 8]` | 1 × 1D2W |
| 33 | 2 | `[16, 16]` | 1 × 1D2W |
| 34 | 3 | `[11, 11, 10]` | 2 × 1D2W |
| 50 | 3 | `[16, 16, 16]` | 2 × 1D2W |

HomeRacker span rule: `sum(segment_lengths) + (n_segments - 1) == L`.

`build_spec.json` includes a `splits` map per beam for debugging. Generate the wide preset to exercise splices:

```bash
python hardware/mechanical/scripts/generate_module.py \
  --module module_radio_wide \
  --output build/mechanical/module_radio_wide/
```

Run unit tests: `python -m unittest hardware.mechanical.tests.test_support_split`

## Axis convention

| Field | Axis | Meaning |
|-------|------|---------|
| `width` | +X | Front/back span |
| `depth` | +Y | Left/right span |
| `height` | +Z | Vertical span |

1 HR unit = 15 mm (`BASE_UNIT` in HomeRacker).
