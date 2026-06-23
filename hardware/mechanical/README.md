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
python hardware/mechanical/scripts/generate_module.py \
  --module module_radio \
  --output build/mechanical/module_radio/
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

```bash
python hardware/mechanical/scripts/convert_module.py --module module_radio --output build/mechanical/module_radio/
python hardware/mechanical/scripts/generate_homeracker.py --input build/mechanical/module_radio/
python hardware/mechanical/scripts/build_bom.py --input build/mechanical/module_radio/
python hardware/mechanical/scripts/export_assembly.py --input build/mechanical/module_radio/
```

## Module definitions

- Registry: [`modules/module_map.yaml`](modules/module_map.yaml)
- Example: [`modules/module_radio.yaml`](modules/module_radio.yaml) — 15×8×10 HR units (225×120×150 mm frame)

Frame topology follows C-B-C (connector-beam-connector) with **3D3W** corners. PoC generates the scaffold only; face panels are reserved in YAML for later.

## Axis convention

| Field | Axis | Meaning |
|-------|------|---------|
| `width` | +X | Front/back span |
| `depth` | +Y | Left/right span |
| `height` | +Z | Vertical span |

1 HR unit = 15 mm (`BASE_UNIT` in HomeRacker).
