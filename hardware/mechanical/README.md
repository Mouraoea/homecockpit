# Cockpit mechanical generation (HomeRacker modules)

Parametric module boxes built from vendored [HomeRacker](vendor/homeracker/) supports and connectors.

## Prerequisites

- Python 3.10+

- Install the mechanical package (editable):

```bash

pip install -e hardware/mechanical

```

This installs the `cockpit-mechanical` CLI tools and the `cockpit_mechanical` Python package.

## CLI tools

| Command | Purpose |

|---------|---------|

| `cockpit-mechanical` | Full build (convert → render → BOM → manifest) |

| `cockpit-mechanical-convert` | YAML → `build_spec.json` + `assembly.scad` |

| `cockpit-mechanical-render` | OpenSCAD → STLs |

| `cockpit-mechanical-bom` | `build_spec.json` → BOM |

| `cockpit-mechanical-manifest` | BOM + STLs → `manifest.json` |

| `cockpit-mechanical-open` | Launch OpenSCAD GUI with BOSL2 configured |

From the repository root you can also use `python build_model.py <module>` (same as `cockpit-mechanical`).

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

Or:

```bash

cockpit-mechanical --module module_radio

```

Output goes to `build/mechanical/<module_name>/` by default.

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

cockpit-mechanical-open build/mechanical/module_radio/

```

Or double-click **`open_assembly.bat`** in the output folder (`build/mechanical/module_radio/`).

To open manually in your own OpenSCAD install, set the user environment variable:

```text

OPENSCADPATH = <repo>/hardware/mechanical/vendor/homeracker/bin/openscad/libraries

```

Then restart OpenSCAD and open `assembly.scad`.

## Individual steps

Prefer **`python build_model.py <module>`** or **`cockpit-mechanical --module <module>`** from the repo root.

**After changing a module YAML**, re-run the full build — individual step commands only read existing artifacts in the output directory.

```bash

cockpit-mechanical-convert --module module_radio_wide --output build/mechanical/module_radio_wide/

cockpit-mechanical-render --input build/mechanical/module_radio_wide/

cockpit-mechanical-bom --input build/mechanical/module_radio_wide/

cockpit-mechanical-manifest --input build/mechanical/module_radio_wide/

```

## Module definitions

- Shared settings: [`modules/settings.yaml`](modules/settings.yaml) (`print_limit_units`, connector policy)
- Module presets: any `modules/*.yaml` except `settings.yaml` (must include top-level `id:`)
- Per-side panel layout: top-level `panels:` key on each module (maps `front`/`back`/`left`/`right`/`top`/`bottom` to panel fill specs)
- Reusable panel segment presets: [`panels/*.yaml`](panels/) (referenced from module `panels` lists)
- Examples: [`module_radio.yaml`](modules/module_radio.yaml), [`module_prototyping.yaml`](modules/module_prototyping.yaml)

Frame topology follows C-B-C (connector-beam-connector) with **3D3W** corners.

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

cockpit-mechanical --module module_radio_wide --output build/mechanical/module_radio_wide/

```

Run unit tests (after `pip install -e hardware/mechanical`):

```bash

python -m unittest discover -s hardware/mechanical/tests -v

```

## Python API

Library code lives in `src/cockpit_mechanical/`:

```python
from cockpit_mechanical.convert import module_to_build_spec
from cockpit_mechanical.panels import build_panels
from cockpit_mechanical.pipeline import run_build_pipeline
```

## Axis convention

| Field | Axis | Meaning |

|-------|------|---------|

| `width` | +X | Front/back span |

| `depth` | +Y | Left/right span |

| `height` | +Z | Vertical span |

1 HR unit = 15 mm (`BASE_UNIT` in HomeRacker).
