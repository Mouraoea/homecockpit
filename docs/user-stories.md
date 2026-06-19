# User Stories

> **Status:** Living document  
> **Last Updated:** June 2026  
> **Sources:** Product vision, protocol design, hardware plan, and team process (see `US-K*` foundation stories for artifact list).

Stories use **abstract placeholders** (`<name>`, `0x<addr>`, `<n>`, etc.) so they apply across module types and protocol versions.  
**Milestone** and **Priority** are intentionally unset — assign during team planning.

**Story prefixes:** `US-K*` = foundation (specs, repo, process — do these first); `US-D*` … `US-C*` = product/runtime behavior; `US-M*` = mechanical structure and mounting.

**Transport phases:** **v1 (first phase)** uses **I2C** on the inter-module harness. **CAN bus** is deferred to a later iteration; see [Epic: Inter-module transport — CAN _(deferred)_](#epic-inter-module-transport--can-deferred).

## Epic summary

| Epic | Stories | Purpose |
| ---- | ------- | ------- |
| **[Foundation — specifications](#epic-foundation--specifications-produce-before-coding)** | `US-K01`–`K12`, `K26`–`K27` (14) | Frozen specs: protocol, transport API, hardware baseline, mechanical & intra-module wiring — **produce before coding** |
| **[Foundation — project and process](#epic-foundation--project-and-process)** | `US-K13`–`K19` (7) | Repo layout, build envs, contributing, gates, checklists, story catalog |
| **[Foundation — bench and procurement](#epic-foundation--bench-and-procurement)** | `US-K20`–`K23` (4) | BOM, bench tools, reference schematic, UUID provisioning |
| **[Foundation — host integration decisions](#epic-foundation--host-integration-decisions)** | `US-K24`–`K25` (2) | How events reach the sim; debug output format |
| **[Discovery and addressing](#epic-discovery-and-addressing)** | `US-D01`–`D11` (11) | Module detection, UUID/address assignment, hot-plug, registry |
| **[Input events](#epic-input-events)** | `US-I01`–`I10` (10) | Buttons, encoders, axes, intra-module panel I/O, event buffering |
| **[Multi-module reliability](#epic-multi-module-reliability)** | `US-R01`–`R06` (6) | Fair polling, fault isolation, long-run stability, I2C recovery, scale |
| **[Outputs and host integration](#epic-outputs-and-host-integration)** | `US-O01`–`O08` (8) | LED/display/servo outputs; Mobiflight path; single USB to PC |
| **[Firmware update and bootloader](#epic-firmware-update-and-bootloader)** | `US-F01`–`F03` (3) | Over-I2C updates, version prompts, forced bootloader entry |
| **[Inter-module transport (I2C)](#epic-inter-module-transport-i2c)** | `US-T01`–`T03` (3) | Transport abstraction, sim mock, hardware I2C bring-up |
| **[Hardware and manufacturing](#epic-hardware-and-manufacturing)** | `US-H01`–`H09` (9) | I2C harness, protection, power budget, PCBs, intra-module cables |
| **[Mechanical structure and mounting](#epic-mechanical-structure-and-mounting)** | `US-M01`–`M13` (13) | Module boxes, panel slots, CAD, mounting, blank panels |
| **[Software quality and tooling](#epic-software-quality-and-tooling)** | `US-S01`–`S04` (4) | Unit tests, bus capture, inventory utility, mapping backup |
| **[Documentation and product](#epic-documentation-and-product)** | `US-P01`–`P05` (5) | Quick start, troubleshooting, sim matrix, community spec, factory test |
| **[Safety and compliance](#epic-safety-and-compliance-product-phase)** | `US-C01`–`C02` (2) | ESD protection, burn-in _(product phase)_ |
| **[Inter-module transport — CAN _(deferred)_](#epic-inter-module-transport--can-deferred)** | — | CAN transceiver, termination, bus-off recovery — **later iteration** |

**Recommended order:** Foundation epics first (see [Story dependency](#story-dependency-recommended-order)), then transport + hardware in parallel with mechanical, then discovery/input/output stories.

---

## Nomenclature

Use these terms consistently in all stories, specs, and CAD. Do **not** use _panel_ for a bus-addressed unit or _module_ for a removable faceplate.

| Term              | Definition                                                                                                                                                                           | Bus / firmware                                                     |
| ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------ |
| **Module**        | Physical box (also **module box**, **module rack**) containing one **slave board** and `<n_slots>` **module slots**. One module = one `uuid=<uuid>`, one logical `node_id=0x<addr>`. | Discovered and polled on the **inter-module I2C bus** (v1)         |
| **Panel**         | Removable **face** installed in a single **module slot**. Holds one or more I/O components (buttons, encoders, LEDs, …).                                                             | No bus address; I/O wired electrically to the module’s slave board |
| **Module slot**   | One bay position **inside a module** where a panel mounts (live panel or blank).                                                                                                     | —                                                                  |
| **Cockpit frame** | Optional larger structure that mounts one or more **modules** in the sim pit (desk, overhead, pedestal).                                                                             | —                                                                  |

**Wiring domains:**

- **Inter-module** — **I2C bus** on harness from master to each module rear `<connector>`: `<V_bus>`, GND, `SDA`, `SCL`. Standard for v1 (short bench runs; longer pit harnesses within documented `<L_max>` at `<f_i2c>`). CAN replaces I2C in a later iteration for higher node counts and longer runs.
- **Intra-module** — **flat cables** from slave board to each seated panel. Electrical I/O only (power, GPIO, shift-register lines, etc.); **no application comm protocol** between slave and panels in v1.

```text
Master ──I2C bus (RJ45 harness)──► Module box (slave board, I2C slave / mux channel)
                                    ├── flat cable ──► Panel (slot 1) [I/O wiring]
                                    ├── flat cable ──► Panel (slot 2) [I/O wiring]
                                    └── (empty slot) ──► Blank / filler panel
```

---

## Personas

| Persona                   | Description                                                                                    |
| ------------------------- | ---------------------------------------------------------------------------------------------- |
| **Builder**               | Assembles modules and panels, connects inter-module harness, validates behavior on host output |
| **Pilot**                 | Uses the cockpit in a flight simulator; expects controls to feel like real hardware            |
| **Hardware lead**         | Designs wiring, BOM, connectors, power, manufacturing (inter- and intra-module)                |
| **Firmware developer**    | Implements protocol, master/slave firmware, transport layers                                   |
| **Integration tester**    | Runs acceptance and stress tests, signs off releases                                           |
| **End user**              | Buys or receives a kit; expects plug-and-play without firmware skills                          |
| **Manufacturer**          | Produces modules in batch with consistent identity and QA                                      |
| **Architect / tech lead** | Owns specs, ADRs, layer boundaries, and gate sign-off                                          |
| **Product owner**         | Defines scope, priorities, and acceptance for releases                                         |
| **Mechanical designer**   | Designs module boxes, panel slots, 3D printed parts, and mounting standards                    |

---

## Epic: Foundation — specifications (produce before coding)

These stories **create** the documents and decisions that implementation stories depend on. Without them, `US-D*`, `US-I*`, etc. have no frozen contract to implement against.

### US-K01 — Product scope and vision

**As a** product owner,  
**I want** a written scope defining target user, module types in scope, plug-and-play definition, and explicit out-of-scope items,  
**So that** the team shares one definition of “done” before building.

**Acceptance criteria:**

- Document lists `<module_type>` in scope, `<n>` module instances, host integration target `<host>`, and out-of-scope list
- Stakeholders sign off on scope artifact `<artifact_scope>`

**Milestone:** ? | **Priority:** ?

---

### US-K02 — Application protocol specification

**As an** architect,  
**I want** a frozen application protocol spec defining frames, message types, and discovery sequence,  
**So that** master and slave firmware implement the same on-wire contract.

**Acceptance criteria:**

- Spec defines `<frame_size>`-byte frame layout, `<crc_algo>`, all `<msg_*>` types in scope, addressing (`0x<broadcast_addr>`, `0x<addr_min>`–`0x<addr_max>`), UUID format, discovery flow
- Status marked frozen at version `<version>`; changes require `<change_process>`

**Milestone:** ? | **Priority:** ?

---

### US-K03 — Transport API specification

**As a** firmware developer,  
**I want** a transport layer API that wraps **inter-module I2C** and allows a **simulated/mock** backend for development,  
**So that** application protocol code does not depend on MCU TWI register details or SimulIDE quirks.

**Acceptance criteria:**

- API lists init, send, receive, probe, reset, timeouts, and error codes
- Document states master-initiated rules, slave buffering expectations, and mapping from logical `node_id=0x<addr>` to `<i2c_addr>`
- Hardware backend: MCU I2C (master/slave) or documented mux (e.g. `<i2c_mux>`); sim backend: documented mock with same frame contract

**Milestone:** ? | **Priority:** ?

---

### US-K04 — EEPROM and identity layout

**As a** firmware developer,  
**I want** byte-level EEPROM layouts for master and slave documented,  
**So that** UUID, node ID, and registry persistence are implemented consistently.

**Acceptance criteria:**

- Slave map: `uuid=<uuid>` offsets, `node_id`, `fw=<version>`, `name=<name>` field sizes
- Master map (if used): registry entry format, magic bytes, version field

**Milestone:** ? | **Priority:** ?

---

### US-K05 — Software architecture and layer rules

**As an** architect,  
**I want** documented folder layout, layer boundaries, and forbidden dependencies,  
**So that** protocol, transport, master, and slave code do not entangle.

**Acceptance criteria:**

- Diagram or table: `protocol/` > no `<transport>` includes; `master/` > no input drivers; build env matrix documented
- State machines for master and slave reference `<state_*>` names

**Milestone:** ? | **Priority:** ?

---

### US-K06 — Hardware baseline and connector plan

**As a** hardware lead,  
**I want** a hardware baseline with BOM (bill of materials), **inter-module I2C** pinout, pull-ups, and cable limits,  
**So that** bench and pit builds use one electrical design.

**Acceptance criteria:**

- `<connector>` (e.g. RJ45) pinout: `<V_bus>`, GND, `SDA`, `SCL`; `<R_pullup>` on SDA/SCL documented (master end and/or distributed per topology); optional `<i2c_mux>` part numbers if used
- Clock rate `<f_i2c>`, max cable `<L_max>`, max modules `<n_max>` documented for v1
- Each module and master include I2C-capable MCU (or documented mux channel assignment); no CAN transceiver required in v1

**Milestone:** ? | **Priority:** ?

---

### US-K07 — Module type and capability registry

**As an** architect,  
**I want** a registry of module type codes and minimum capability fields,  
**So that** new module types and panel layouts extend the system without ad hoc message inventing.

**Acceptance criteria:**

- Table maps type byte > `<module_type>` > required capability fields (`buttons`, `encoders`, `leds`, …)
- v1 minimum schema documented for first `<module_type>`

**Milestone:** ? | **Priority:** ?

---

### US-K08 — Timing, polling, and error code registry

**As an** architect,  
**I want** single tables for timing constants and error codes,  
**So that** master, slave, and tests use the same `<T_*>` and `<err_*>` values.

**Acceptance criteria:**

- One timing table: `<T_poll>`, `<T_discover>`, `<T_retry>`, `<n_fail_max>`, I2C bus-stuck recovery `<T_recovery>`
- Sim/mock transport profile deltas documented separately (US-K11)
- One error code table with meanings and recovery behavior

**Milestone:** ? | **Priority:** ?

---

### US-K09 — Architecture decision records

**As an** architect,  
**I want** major choices recorded as ADRs (Architecture Decision Record) with context, decision, and consequences,  
**So that** future team members know why `<transport>`, `<frame_size>`, or `<host>` were chosen.

**Acceptance criteria:**

- ADR template exists; at minimum ADRs for **I2C as v1 inter-module transport**, frame size, UUID scheme, host integration approach; separate ADR planned for **CAN migration** when scoped
- New ADR required for breaking protocol or hardware baseline changes

**Milestone:** ? | **Priority:** ?

---

### US-K10 — State machine and sequence diagrams

**As a** firmware developer,  
**I want** diagrams for discovery, assignment, polling, and failure recovery,  
**So that** master and slave FSMs (Finite State Machine) are implemented against the same picture.

**Acceptance criteria:**

- Diagrams cover `<state_scanning>` > `<state_assigning>` > `<state_polling>` and slave `<state_unassigned>` > `<state_active>`
- Multi-slave collision path documented

**Milestone:** ? | **Priority:** ?

---

### US-K11 — SimulIDE / simulation transport profile

**As a** firmware developer,  
**I want** sim-specific **mock I2C transport** behavior documented separately from hardware I2C,  
**So that** sim quirks never change the application protocol spec.

**Acceptance criteria:**

- Profile doc lists mock timing, frame delivery semantics, delays `<T_sim_*>` , fixed UUID slots for `<n_sim_slaves>` if needed
- Application frames identical to hardware I2C path; no alternate protocol on sim

**Milestone:** ? | **Priority:** ?

---

### US-K12 — Protocol versioning and compatibility policy

**As an** architect,  
**I want** rules for breaking vs non-breaking changes and minimum compatible versions,  
**So that** mixed firmware versions fail predictably.

**Acceptance criteria:**

- Policy defines `<version>` encoding, negotiation (if any), and behavior when master `fw=<version>` ≠ slave `fw=<version>`

**Milestone:** ? | **Priority:** ?

---

### US-K26 — Mechanical mounting standard

**As a** mechanical designer,  
**I want** a written mechanical standard for **module boxes**, **module slots**, and **panel** form factors,  
**So that** any `<module_type>` panel mounts in any compatible slot on that module type’s box.

**Acceptance criteria:**

- Document defines module box envelope, `<n_slots>` layout, `<slot_pitch>`, panel `<form_factor>` (width/height in `<u>`), and intra-module `<flat_connector>` position per slot
- Inter-module `<connector>` position on module rear documented; aligns with US-K06 pinout
- CAD template `<artifact_cad>` checked into repo

**Milestone:** ? | **Priority:** ?

---

### US-K27 — Intra-module electrical interconnect standard

**As a** hardware lead,  
**I want** a standard for **electrical** flat-cable wiring from slave board to each panel slot,  
**So that** panels are interchangeable and wiring is repeatable inside every module box.

**Acceptance criteria:**

- Flat cable `<flat_connector>` pinout documents power and signal lines per slot (GPIO, shift-register lines, direct I/O as needed)
- No application-level comm protocol between slave and panels in v1; slave reads/writes panel I/O directly
- Maximum `<n_panels>` per module and cable length `<L_flat_max>` documented
- Optional patterns (e.g. `<chip>` shift register per panel) documented as **hardware wiring**, not a bus protocol

**Milestone:** ? | **Priority:** ?

---

## Epic: Foundation — project and process

### US-K13 — Repository and monorepo layout

**As a** firmware developer,  
**I want** a standard repo tree for `firmware/`, `docs/`, `hardware/`, `sim/`,  
**So that** all contributors find code and specs in the same places.

**Acceptance criteria:**

- Layout documented; shared lib `<lib_name>` holds protocol + transport; master/slave src separated

**Milestone:** ? | **Priority:** ?

---

### US-K14 — Build system and flash environments

**As a** firmware developer,  
**I want** PlatformIO (or equivalent) envs for `<master_board>`, `<slave_board>`, and optional `<sim_board>`,  
**So that** one command builds all targets.

**Acceptance criteria:**

- Documented build commands; each env produces flashable `<artifact_hex>`; debug flag `<debug_flag>` documented

**Milestone:** ? | **Priority:** ?

---

### US-K15 — Contributing and definition of done

**As a** team lead,  
**I want** branching rules, review expectations, and PR checklist,  
**So that** merges do not break flashability or skip doc updates.

**Acceptance criteria:**

- `CONTRIBUTING` or equivalent: branch model, DoD includes build + spec update when behavior changes

**Milestone:** ? | **Priority:** ?

---

### US-K16 — Team roles and ownership

**As a** team lead,  
**I want** named owners for protocol, master, slave, hardware, and integration,  
**So that** every epic has a default reviewer.

**Acceptance criteria:**

- Roster table filled; escalation path for scope and ADR disputes documented

**Milestone:** ? | **Priority:** ?

---

### US-K17 — Development plan and decision gates

**As a** team lead,  
**I want** an ordered gate sequence (scope > hardware > protocol > architecture > workflow > implementation),  
**So that** the team does not code before specs are signed off.

**Acceptance criteria:**

- Plan lists gates, artifact per gate, and “no firmware until gate `<n>`” rule agreed

**Milestone:** ? | **Priority:** ?

---

### US-K18 — Milestone acceptance checklists

**As an** integration tester,  
**I want** checklists mapping abstract user stories to concrete pass/fail tests,  
**So that** sign-off is repeatable.

**Acceptance criteria:**

- Per-milestone checklist exists with test IDs `<AT-*>` tied to `US-*` stories where applicable

**Milestone:** ? | **Priority:** ?

---

### US-K19 — User story catalog maintenance

**As a** product owner,  
**I want** this user story document kept as the single behavioral backlog,  
**So that** scope discussions reference story IDs not ad hoc requests.

**Acceptance criteria:**

- New behavior > new or updated `US-*` with acceptance criteria before implementation starts

**Milestone:** ? | **Priority:** ?

---

## Epic: Foundation — bench and procurement

### US-K20 — Bill of materials and procurement

**As a** hardware lead,  
**I want** a BOM with part numbers, quantities, and alternates for master and first slave module,  
**So that** the team can order parts once.

**Acceptance criteria:**

- BOM covers `<master_board>`, `<slave_board>`, `<chip_shift>`, `<connector>`, passives; linked to hardware baseline

**Milestone:** ? | **Priority:** ?

---

### US-K21 — Workbench and test equipment

**As a** hardware lead,  
**I want** a minimum bench setup list (soldering, multimeter, logic analyzer, USB hub, supplies),  
**So that** bring-up is not blocked by missing tools.

**Acceptance criteria:**

- Checklist of required vs recommended equipment; logic analyzer on `SDA`/`SCL` noted for inter-module validation

**Milestone:** ? | **Priority:** ?

---

### US-K22 — Reference prototype schematic

**As a** hardware lead,  
**I want** a buildable schematic for the first `<module_type>` slave (I2C slave / mux) and master I2C bench wiring,  
**So that** software and hardware tracks converge on one reference design.

**Acceptance criteria:**

- Schematic doc or PDF matches built prototype; pin map aligns with software `#define` or config

**Milestone:** ? | **Priority:** ?

---

### US-K23 — UUID provisioning procedure

**As a** manufacturer,  
**I want** a written procedure to program and verify `uuid=<uuid>` before modules join the bus,  
**So that** US-R04 is achievable in production.

**Acceptance criteria:**

- Step-by-step: program, read-back, label, log to `<batch_id>`; sim exception path documented

**Milestone:** ? | **Priority:** ?

---

## Epic: Foundation — host integration decisions

### US-K24 — Host integration strategy decision

**As an** architect,  
**I want** an explicit decision on how module events reach `<host>` (Mobiflight patch, bridge, custom profile),  
**So that** downstream stories US-O05/O08 have one chosen path.

**Acceptance criteria:**

- ADR accepted; lists pros/cons of each option and selected `<integration_option>`

**Milestone:** ? | **Priority:** ?

---

### US-K25 — Serial / debug output format

**As a** firmware developer,  
**I want** a defined human-readable log format for discovery and events during development,  
**So that** US-D* and US-I* are testable before `<host>` integration.

**Acceptance criteria:**

- Format spec for module map, `btn=<index>`, `enc=<index>`, `addr=0x<addr>` lines at baud `<baud>`

**Milestone:** ? | **Priority:** ?

---

## Epic: Discovery and addressing

### US-D01 — Automatic first module detection

**As a** builder,  
**I want** the master to detect and identify a newly connected module without manually assigning node IDs,
**So that** I can focus on wiring and layout instead of per-module configuration.

**Acceptance criteria:**

- Within `<T_discover>` of power-on, host output shows module map with `name=<name>`, assigned `addr=0x<addr>`, and `uuid=<uuid>`
- I did not flash different firmware per module solely for addressing

**Milestone:** ? | **Priority:** ?

---

### US-D02 — Self-describing capability

**As a** builder,  
**I want** each module to report its aggregate input and output counts (all installed panels) and human-readable name,  
**So that** the master and host layer know the cockpit layout automatically.

**Acceptance criteria:**

- Module map lists `buttons=<n>`, `encoders=<n>`, `leds=<n>`, and other capability fields after discovery (sum of seated panels, excluding blank slots)
- Reported `name=<name>` matches module EEPROM / capability frames

**Milestone:** ? | **Priority:** ?

---

### US-D03 — Multiple modules without address conflict

**As a** builder,  
**I want** each additional module to receive a distinct logical `node_id=0x<addr>`,  
**So that** multiple identical module boxes can coexist on one harness.

**Acceptance criteria:**

- Module map shows `<n>` entries with unique `addr=0x<addr>` and unique `uuid=<uuid>`
- Events include distinct `addr=` labels per module

**Milestone:** ? | **Priority:** ?

---

### US-D04 — Master reboot without address collision

**As a** builder,  
**I want** the master to rediscover slaves that retain assigned addresses after I reset only the master,  
**So that** two modules never respond on the same `addr=0x<addr>`.

**Acceptance criteria:**

- After `<n>` master reboot cycles with slaves powered: zero duplicate addresses, all modules remain in map

**Milestone:** ? | **Priority:** ?

---

### US-D05 — Hot-plug module while system running

**As a** builder,  
**I want** the master to detect a newly connected unassigned module while others are already active,  
**So that** I can expand the cockpit without a full power cycle.

**Acceptance criteria:**

- Background scan finds slave on broadcast address `0x<broadcast_addr>`; new entry appears in module map
- Existing modules continue to receive polls during discovery

**Milestone:** ? | **Priority:** ?

---

### US-D06 — Discovery when broadcast read collides

**As a** firmware developer,  
**I want** the master to provision slaves even when multiple unassigned modules answer on `0x<broadcast_addr>` at once,  
**So that** discovery works on simulated and crowded buses.

**Acceptance criteria:**

- If HELLO read fails CRC but broadcast address probes active: fallback assigns by `uuid=<uuid>` one module at a time until none remain on `0x<broadcast_addr>`

**Milestone:** ? | **Priority:** ?

---

### US-D07 — Bus-aware address allocation

**As a** firmware developer,  
**I want** the master to skip addresses already occupied on the wire before ASSIGN,  
**So that** assignment never targets an address another slave is already using.

**Acceptance criteria:**

- Next free address is chosen from `<addr_min>`–`<addr_max>` excluding registry entries and live bus probes

**Milestone:** ? | **Priority:** ?

---

### US-D08 — Heterogeneous module types

**As a** pilot,  
**I want** different module types (e.g. `<module_type_a>`, `<module_type_b>`) to be recognized by type code in `uuid=<uuid>`,  
**So that** one cockpit can mix module types without manual configuration.

**Acceptance criteria:**

- Module map shows correct `name=<name>` and capability counts per type
- ASSIGN matches UUID; unrelated modules ignore ASSIGN not meant for them

**Milestone:** ? | **Priority:** ?

---

### US-D09 — Persistent master module registry

**As a** builder,  
**I want** the master to remember known modules across power cycles,  
**So that** rediscovery is faster and mappings stay stable.

**Acceptance criteria:**

- Registry stored in master non-volatile memory with magic/version header
- On boot: known `uuid=<uuid>` > expected `addr=0x<addr>` reconciled with bus scan

**Milestone:** ? | **Priority:** ?

---

### US-D10 — Module heartbeat and stale detection

**As a** firmware developer,  
**I want** the master to detect unresponsive modules via heartbeat,  
**So that** stale entries are marked before they block the poll loop indefinitely.

**Acceptance criteria:**

- After `<T_stale>` without valid response: module status becomes stale; recovery attempted before removal
- Optional PING/PONG or failed poll counter reaches `<n_fail_max>`

**Milestone:** ? | **Priority:** ?

---

### US-D11 — Firmware version visibility

**As an** integration tester,  
**I want** each module to report `fw=<major>.<minor>` during discovery,  
**So that** version mismatches are visible before flight.

**Acceptance criteria:**

- Module map includes firmware version per entry
- Host may log warning when `fw=<version>` below expected minimum

**Milestone:** ? | **Priority:** ?

---

## Epic: Input events

### US-I01 — Button press and release

**As a** builder,  
**I want** each button press and release logged with a stable index and source address,  
**So that** I can verify wiring and later map controls in the host layer.

**Acceptance criteria:**

- Press > `btn=<index> PRESS`; release > `btn=<index> RELEASE`
- Each button `<index>` in `0..<n_buttons>-1` produces distinct events

**Milestone:** ? | **Priority:** ?

---

### US-I02 — Encoder rotation

**As a** pilot,  
**I want** encoder rotation to produce signed delta events,  
**So that** rotary controls behave correctly in the simulator.

**Acceptance criteria:**

- CW and CCW each produce non-zero `delta` for `enc=<index>`
- Normal rotation rate does not miss steps under target poll rate `<f_poll>`

**Milestone:** ? | **Priority:** ?

---

### US-I03 — Input latency

**As a** pilot,  
**I want** physical actions to appear on the host within `<T_latency>`,  
**So that** the cockpit feels responsive.

**Acceptance criteria:**

- Event logged within `<T_latency>` of physical action at poll interval `<T_poll>`

**Milestone:** ? | **Priority:** ?

---

### US-I04 — Clean idle at boot

**As a** builder,  
**I want** no false input events immediately after power-on,  
**So that** I trust debounce, pull-ups, and baseline sync.

**Acceptance criteria:**

- `<T_idle>` after boot with no touch: zero spurious PRESS events

**Milestone:** ? | **Priority:** ?

---

### US-I05 — Local processing on slave

**As a** firmware developer,  
**I want** debouncing, encoder decoding, and shift-register reads on the slave,  
**So that** the bus carries deltas only.

**Acceptance criteria:**

- Master receives `<msg_event_*>` frames only; no raw GPIO or shift-register bits on bus

**Milestone:** ? | **Priority:** ?

---

### US-I06 — Analog axis changes

**As a** pilot,  
**I want** potentiometer or axis movement to produce axis events when change exceeds threshold,  
**So that** throttle and trim-style inputs work without constant bus traffic.

**Acceptance criteria:**

- `EVENT_AXIS` (or equivalent) with `axis=<index>`, `value=<value>` on significant change only

**Milestone:** ? | **Priority:** ?

---

### US-I07 — Encoder push switch

**As a** pilot,  
**I want** the encoder shaft push to register as a button event,  
**So that** dual-function knobs match real avionics.

**Acceptance criteria:**

- Push > `btn=<index> PRESS/RELEASE` distinct from rotation `enc=<index> delta=<n>`

**Milestone:** ? | **Priority:** ?

---

### US-I08 — Per-panel I/O expansion on intra-module wiring

**As a** hardware lead,  
**I want** panels to expand digital inputs via `<chip>` shift registers (or equivalent) on the flat cable to the slave board, unless an I/O type requires direct wiring,  
**So that** one slave MCU serves many panel slots without a comm protocol to each panel.

**Acceptance criteria:**

- Wiring diagram per panel type; shift-register panels documented as hardware pattern per US-K27
- Module capability reports `buttons=<n>` reflecting all seated panels; each wired input produces events with correct `<index>`

**Milestone:** ? | **Priority:** ?

---

### US-I09 — Event buffer under load

**As a** firmware developer,  
**I want** slaves to buffer `<n>` events when the master poll rate is temporarily insufficient,  
**So that** brief input bursts are not lost.

**Acceptance criteria:**

- Queue depth `events_q=<n>` returns to `0` after polls catch up
- Overflow policy documented (drop oldest / drop newest)

**Milestone:** ? | **Priority:** ?

---

### US-I10 — Event delivery accounting

**As a** firmware developer,  
**I want** slave debug output to distinguish lifetime transmitted events vs queued events,  
**So that** I can diagnose stuck buffers during bring-up.

**Acceptance criteria:**

- Heartbeat shows `events_tx=<n>` and `events_q=<n>` with documented semantics

**Milestone:** ? | **Priority:** ?

---

## Epic: Multi-module reliability

### US-R01 — Fair polling across modules

**As a** builder with `<n>` modules,  
**I want** the master to poll each module in turn,  
**So that** every module gets bus access.

**Acceptance criteria:**

- Round-robin poll at interval `<T_poll>` per module
- Events from module `<addr_a>` not blocked indefinitely by module `<addr_b>`

**Milestone:** ? | **Priority:** ?

---

### US-R02 — Isolated failure of one module

**As a** builder,  
**I want** the master to stop polling a failed module but continue with others,  
**So that** one bad cable does not freeze the cockpit.

**Acceptance criteria:**

- After disconnect or `<n_fail_max>` failures: module removed from active poll set; others continue

**Milestone:** ? | **Priority:** ?

---

### US-R03 — Long-run bus stability

**As an** integration tester,  
**I want** continuous operation for `<T_stress>` without CRC error storms,  
**So that** the design is suitable for extended sim sessions.

**Acceptance criteria:**

- `<T_stress>` with `<n>` slaves: no runaway CRC failures on master host output

**Milestone:** ? | **Priority:** ?

---

### US-R04 — Unique factory identity

**As a** manufacturer,  
**I want** every module programmed with unique `uuid=<uuid>` and labeled on the product,  
**So that** addressing is deterministic in production.

**Acceptance criteria:**

- No two shipped modules share `uuid=<uuid>`
- Label shows `UUID: <byte0> <byte1> <byte2> <byte3>`

**Milestone:** ? | **Priority:** ?

---

### US-R05 — I2C bus recovery after fault

**As a** firmware developer,  
**I want** the master to recover when the **I2C bus** hangs or a slave stops responding (NACK, clock stretch timeout, stuck SDA),  
**So that** a single fault does not require power cycling the whole cockpit.

**Acceptance criteria:**

- After timeout or bus-stuck condition: documented recovery (bus clear / clock pulse sequence, peripheral reset); normal polling resumes within `<T_recovery>`

**Milestone:** ? | **Priority:** ?

---

### US-R06 — Scale to many modules

**As a** builder,  
**I want** the system to support `<n_max>` modules within documented bus limits,  
**So that** a full home cockpit panel set is feasible on one master.

**Acceptance criteria:**

- Documented max `<n_max>` at I2C cable length `<L_max>`, clock rate `<f_i2c>`, and poll rate `<f_poll>`
- Worst-case latency `<T_worst>` computed or measured

**Milestone:** ? | **Priority:** ?

---

## Epic: Outputs and host integration

### US-O01 — LED control from master

**As a** builder,  
**I want** the master to set LED state on a module via the bus,  
**So that** two-way communication is validated before sim integration.

**Acceptance criteria:**

- `<msg_control_led>` with `led=<index>`, `state=<state>` drives physical LED `<index>`

**Milestone:** ? | **Priority:** ?

---

### US-O02 — Display output

**As a** pilot,  
**I want** numeric or segmented displays on modules to be driven from the simulator via the master,  
**So that** COM/NAV frequencies and counters match the sim.

**Acceptance criteria:**

- `<msg_control_display>` updates digit `<index>` on display `<index>` to `value=<value>`

**Milestone:** ? | **Priority:** ?

---

### US-O03 — Servo and stepper outputs

**As a** builder,  
**I want** modules with mechanical outputs to receive position commands from the master,  
**So that** physical indicators can follow sim state.

**Acceptance criteria:**

- `<msg_control_servo>` / `<msg_control_stepper>` accepted with valid `<index>` and `<value>`
- Invalid index returns documented error

**Milestone:** ? | **Priority:** ?

---

### US-O04 — PWM and relay outputs

**As a** builder,  
**I want** dimmable lighting and relay switches controlled from the master,  
**So that** backlighting and power circuits integrate with the bus.

**Acceptance criteria:**

- `<msg_control_pwm>` sets duty `<value>` on output `<index>`
- `<msg_control_relay>` sets `state=<on|off>` on relay `<index>`

**Milestone:** ? | **Priority:** ?

---

### US-O05 — Simulator input via Mobiflight

**As a** pilot,  
**I want** physical controls to drive simulator functions through Mobiflight,  
**So that** I do not need custom plugins per aircraft or sim.

**Acceptance criteria:**

- Mapped control `<index>` on module `addr=0x<addr>` produces observable effect in sim `<sim>`

**Milestone:** ? | **Priority:** ?

---

### US-O06 — Simulator-driven outputs

**As a** pilot,  
**I want** simulator state (e.g. annunciators, backlight) to drive module outputs through the master,  
**So that** module outputs (LEDs, displays, … on installed panels) stay in sync with the virtual aircraft.

**Acceptance criteria:**

- Sim event > master > `<msg_control_*>` > module output `<index>` updates within `<T_latency>`

**Milestone:** ? | **Priority:** ?

---

### US-O07 — Single USB connection to PC

**As a** pilot,  
**I want** only the master connected to the PC,  
**So that** Mobiflight sees one device with many inputs, not many separate USB boards.

**Acceptance criteria:**

- All modules attach via bus harness; master is sole USB device

**Milestone:** ? | **Priority:** ?

---

### US-O08 — Automatic Mobiflight device map update

**As an** end user,  
**I want** newly plugged modules to appear in the Mobiflight configuration space without recompiling firmware,  
**So that** expanding my cockpit is plug-and-play.

**Acceptance criteria:**

- After discovery: host layer exposes `<n>` new inputs with labels derived from `name=<name>` and `<index>`

**Milestone:** ? | **Priority:** ?

---

## Epic: Firmware update and bootloader

### US-F01 — Over-the-I2C-bus firmware update

**As an** end user,  
**I want** module firmware updated from the master over the **inter-module I2C bus** without opening enclosures or using a separate programmer,  
**So that** bug fixes reach installed cockpits easily.

**Acceptance criteria:**

- Master sends `<msg_enter_bootloader>`, `<msg_fw_chunk>`, `<msg_fw_done>` to `uuid=<uuid>`
- Slave reboots on new `fw=<version>` with CRC verification

**Milestone:** ? | **Priority:** ?

---

### US-F02 — Version-driven update prompt

**As a** builder,  
**I want** the master to offer an update when connected module `fw=<version>` is older than bundled image,  
**So that** modules stay current without manual tracking.

**Acceptance criteria:**

- Module map flags outdated `fw=<version>`; update flow documented and recoverable on failure

**Milestone:** ? | **Priority:** ?

---

### US-F03 — Forced bootloader entry

**As a** builder,  
**I want** a physical button on each module to enter bootloader mode,  
**So that** I can recover a module with corrupted application firmware.

**Acceptance criteria:**

- Bootloader button held at power-on (or documented gesture) enters update mode regardless of app state

**Milestone:** ? | **Priority:** ?

---

## Epic: Inter-module transport (I2C)

Inter-module communication uses **I2C** on the module harness for all v1 builds. Intra-module panel wiring is out of scope for this epic. CAN bus transport is deferred — see [CAN _(deferred)_](#epic-inter-module-transport--can-deferred).

### US-T01 — Transport abstraction over I2C

**As a** firmware developer,  
**I want** application protocol code independent of MCU I2C hardware and sim mock details,  
**So that** discovery and events are tested in sim before slave boards are wired.

**Acceptance criteria:**

- Same `<frame_size>`-byte application frames on hardware I2C and sim mock; only transport backend implements send/receive

**Milestone:** ? | **Priority:** ?

---

### US-T02 — Simulated I2C bus for development

**As a** firmware developer,  
**I want** to run master and slave in simulation with a **mock I2C transport** distinct from hardware timing,  
**So that** protocol logic progresses before physical harness exists.

**Acceptance criteria:**

- Sim quirks (delivery delays, dropped frames, NACK injection) live in mock profile only; application frames unchanged vs hardware

**Milestone:** ? | **Priority:** ?

---

### US-T03 — Inter-module I2C on hardware

**As a** hardware lead,  
**I want** master and every module box on a real **I2C bus** (MCU TWI + harness, optional mux),  
**So that** inter-module comm works on short bench cables and documented pit runs with one standard.

**Acceptance criteria:**

- Discovery and event scenarios pass on physical I2C at `<f_i2c>` for cable lengths from `<L_min>` through `<L_max>`
- Pull-ups `<R_pullup>`, cabling, and slave/mux BOM documented; matches US-K06 pinout

**Milestone:** ? | **Priority:** ?

---

## Epic: Hardware and manufacturing

### US-H01 — Standard I2C bus harness

**As a** hardware lead,  
**I want** a documented `<connector>` pinout for `<V_bus>`, GND, `SDA`, `SCL`,  
**So that** inter-module harnesses are repeatable across builds.

**Acceptance criteria:**

- Pinout doc matches built cables; `<R_pullup>` placement documented; twisted or shielded pair for SDA/SCL recommended; daisy-chain topology documented

**Milestone:** ? | **Priority:** ?

---

### US-H02 — Hot-plug electrical protection on I2C

**As a** hardware lead,  
**I want** ESD/TVS and optional series resistors on `SDA`/`SCL` at **module** inter-module `<connector>` entry,  
**So that** hot-plugging a **module box** while powered does not damage MCUs or pull-up networks.

**Acceptance criteria:**

- Built module matches protection schematic; no MCU latch-up on documented hot-plug procedure

**Milestone:** ? | **Priority:** ?

---

### US-H03 — Power budget for N modules

**As a** hardware lead,  
**I want** a calculated power budget for `<n>` modules at `<V_bus>`,  
**So that** supply and cable gauge are adequate.

**Acceptance criteria:**

- Document lists `<I_max>` total; bench measurement within `<margin>`% of estimate

**Milestone:** ? | **Priority:** ?

---

### US-H04 — Production slave PCB

**As a** manufacturer,  
**I want** a production PCB with `<mcu_prod>`, **I2C slave interface** (and optional `<i2c_mux>`), and fixed peripherals,  
**So that** modules are cost-effective and consistent on the I2C bus.

**Acceptance criteria:**

- PCB matches BOM; passes same user stories as prototype on I2C at `<f_i2c>`

**Milestone:** ? | **Priority:** ?

---

### US-H05 — Master I2C interface board

**As a** hardware lead,  
**I want** a master shield or backplane with **I2C master** (MCU TWI or documented mux), bus `<connector>`s, pull-ups, and power distribution,  
**So that** bench and pit wiring is clean.

**Acceptance criteria:**

- Mega + shield exposes `<n>` I2C bus segments or mux channels; pull-up placement selectable per documented topology

**Milestone:** ? | **Priority:** ?

---

### US-H06 — Module box labeling

**As an** end user,  
**I want** each **module box** labeled for `uuid=<uuid>`, `name=<name>`, and inter-module `<connector>` orientation,  
**So that** harness and slot errors are reduced without opening the box.

**Acceptance criteria:**

- Label readable on module exterior; matches reported discovery fields
- Individual **panels** may carry local legends (see US-M11) but do not carry `uuid=<uuid>`

**Milestone:** ? | **Priority:** ?

---

### US-H07 — Intra-module flat cable harness

**As a** hardware lead,  
**I want** documented flat cables from the slave board to each **module slot** (electrical I/O only),  
**So that** panel swap only affects one slot’s cable mate.

**Acceptance criteria:**

- Harness diagram per `<module_type>`: slave board > `<flat_connector>` per `<module_slot>`; length `<L_flat>`, pinout per US-K27
- Removing one panel does not disturb flat cables to other seated panels

**Milestone:** ? | **Priority:** ?

---

### US-H08 — Direct-wiring exceptions on panels

**As a** hardware lead,  
**I want** a defined process when a panel needs direct GPIO/analog lines instead of shift-register expansion,  
**So that** exceptions use dedicated conductors on the flat cable without a separate panel protocol.

**Acceptance criteria:**

- Exception checklist: `<control_type>` > direct lines required > flat cable variant `<flat_variant>` documented
- Slave firmware maps direct-wired I/O into same module-level `<index>` space as shift-register panels

**Milestone:** ? | **Priority:** ?

---

### US-H09 — I2C pull-up network

**As a** hardware lead,  
**I want** documented `<R_pullup>` values and placement for SDA/SCL on each I2C segment (typically master end and/or per-module as required),  
**So that** signal integrity is maintained at `<f_i2c>` across `<L_max>` with `<n_max>` slaves.

**Acceptance criteria:**

- Pull-up placement and equivalent bus capacitance budget documented; optional switch/jumper for bench short-bus testing
- Verified error-free frames at max length `<L_max>` and max module count `<n_max>` (or documented test result)

**Milestone:** ? | **Priority:** ?

---

## Epic: Inter-module transport — CAN _(deferred)_

> **Status:** Out of scope for v1. Planned for a later iteration when node count, cable length, or noise immunity exceed I2C limits documented in US-K06 / US-R06. Application protocol (US-K02) and transport API (US-K03) should remain backend-swappable so CAN can replace I2C without rewriting discovery or event logic.

When scoped, expect new or revised stories covering:

| Area | Deferred work (indicative) |
| ---- | -------------------------- |
| Transport | CAN controller + transceiver backend; mapping `node_id` → `<can_id>`; mock CAN sim profile |
| Hardware | `CAN_H`/`CAN_L` harness pinout; `<R_term>` termination; MCP2515-class BOM; master CAN shield |
| Reliability | Bus-off recovery; longer `<L_max>` at `<f_can>`; higher `<n_max>` |
| Firmware update | Over-the-CAN-bus update path (successor to US-F01) |
| ADR | Migration path from I2C v1 harness to CAN (connector reuse, dual-stack period, or break) |

**Milestone:** CAN phase | **Priority:** deferred

---

## Epic: Mechanical structure and mounting

**Module box** = rack-like enclosure with `<n_slots>` **module slots** (one **slave board** inside). **Panel** = removable face with I/O, one per slot. Prototyping uses `<material_print>` parts; some may ship as printed in v1.

### US-M01 — Module box chassis with panel slots

**As a** builder,  
**I want** a **module box** that defines `<n_slots>` panel bays and overall footprint,  
**So that** I can build aircraft-style units that accept swapped faces without rebuilding the whole box.

**Acceptance criteria:**

- Box accepts `<n_slots>` per US-K26 `<form_factor>`; rigid enough that controls do not flex under normal use
- CAD/source in repo; printable or fabricatable with documented `<material_print>` settings

**Milestone:** ? | **Priority:** ?

---

### US-M02 — Add and remove panels in module slots

**As a** builder,  
**I want** to install or remove a **panel** from a **module slot** without disassembling the module box or the inter-module harness,  
**So that** I can swap, upgrade, or troubleshoot one face like real avionics panel units.

**Acceptance criteria:**

- Documented procedure: seat panel > latch/secure > mate `<flat_connector>`; reverse for removal
- Panel swap in `<T_mount>` does not require re-flashing the slave or changing `addr=0x<addr>` (module identity unchanged; see US-D04)

**Milestone:** ? | **Priority:** ?

---

### US-M03 — Standard panel-to-module-slot interface

**As a** mechanical designer,  
**I want** one mechanical interface (guides, latch, stop surfaces) shared by all panel types on a given module box,  
**So that** heterogeneous panels fit any compatible **module slot**.

**Acceptance criteria:**

- Interface drawing defines alignment features, latch type `<latch>`, insertion depth; `<n>` different panel types mount in same slot without modifying the box

**Milestone:** ? | **Priority:** ?

---

### US-M04 — Panel form factor and slot pitch

**As a** mechanical designer,  
**I want** standard panel sizes expressed in `<u>` (width units) and fixed `<slot_pitch>` **within a module box**,  
**So that** wide panels span multiple slots and small panels share a row like aircraft panel bays.

**Acceptance criteria:**

- Size table: `<u_min>` … `<u_max>` width multiples; height tiers documented; mixed sizes fit one module slot grid

**Milestone:** ? | **Priority:** ?

---

### US-M05 — 3D printed module box and panel parts

**As a** builder,  
**I want** printable STL/STEP for module box, slot guides, and panel carriers for bench use,  
**So that** we can iterate mechanical design before machined or molded parts.

**Acceptance criteria:**

- Print profile documented (`<material_print>`, infill, orientation); prototype box holds `<n_slots>` with no cracked brackets after `<n_cycles>` panel insert/remove cycles

**Milestone:** ? | **Priority:** ?

---

### US-M06 — 3D print vs production material decision

**As a** product owner,  
**I want** each mechanical part classified as prototype-only print, acceptable v1 print, or requires `<material_prod>`,  
**So that** cost and durability expectations are clear.

**Acceptance criteria:**

- Parts list tags each component; v1 ship set defined; known limitations of printed parts (UV, creep, wear) documented

**Milestone:** ? | **Priority:** ?

---

### US-M07 — Controls mounted on panel face

**As a** builder,  
**I want** switches, encoders, and LEDs mounted on the panel face with consistent spacing and reach,  
**So that** the cockpit feels like a real aircraft panel face, not a bare PCB on a box.

**Acceptance criteria:**

- Mounting pattern for `<control_type>` on **panel** front documented; sample meets `<reach>` and label visibility
- Cutout/drill template per panel design linked to CAD; I/O PCB fits behind face per US-K27

**Milestone:** ? | **Priority:** ?

---

### US-M08 — Slave board carrier inside module box

**As a** hardware lead,  
**I want** the **slave board** and inter-module `<connector>` mounted on a carrier **inside the module box**, with flat-cable headers to each **module slot**,  
**So that** panel faces stay thin and the bus connection is always at the module rear.

**Acceptance criteria:**

- Carrier positions slave board, `<connector>`, and per-slot `<flat_connector>` per US-K26 / US-K27; strain relief and service clearance documented
- Carrier printable or flat-packable in v1 prototype

**Milestone:** ? | **Priority:** ?

---

### US-M09 — Cable routing inside module and to master

**As a** builder,  
**I want** defined paths for **intra-module** flat cables and the **inter-module** harness from module rear to master,  
**So that** removing one panel or one module does not disturb unrelated wiring.

**Acceptance criteria:**

- Routing guide: flat cables per slot with min bend radius and `<L_slack>`; inter-module harness strain relief at module `<connector>`
- One panel removal leaves other intra-module cables seated; one module removal leaves other modules on harness connected

**Milestone:** ? | **Priority:** ?

---

### US-M10 — Mount modules and cockpit frame to desk or sim pit

**As a** pilot,  
**I want** **module boxes** (and optional `<cockpit_frame>` holding several modules) mountable at stable angle and height,  
**So that** controls stay in reach during long sessions.

**Acceptance criteria:**

- Mount option documented (desk clamp, feet, pit rail `<mount_type>`); no visible wobble at controls; angle `<angle>` adjustable or fixed per design

**Milestone:** ? | **Priority:** ?

---

### US-M11 — Faceplate, bezels, and legending

**As a** pilot,  
**I want** printed or labeled faceplates with aircraft-style legends where applicable,  
**So that** I can identify controls without memorizing layout.

**Acceptance criteria:**

- Faceplate attaches to standard panel front; legend source file (SVG/DXF) in repo; swap without disturbing electronics behind face

**Milestone:** ? | **Priority:** ?

---

### US-M12 — Panel insertion mates intra-module flat connector

**As a** builder,  
**I want** **panel** insertion to align and mate `<flat_connector>` automatically at full seat in the **module slot**,  
**So that** intra-module wiring is reliable without hand-plugging fragile pins.

**Acceptance criteria:**

- Keyed connector or guide rails prevent reversed insertion; mate completes within `<T_mount>` of latch engagement; no pin damage after `<n_cycles>` cycles
- Seated panel is electrically detected or enumerated per firmware policy (optional `<panel_present>` signal)

**Milestone:** ? | **Priority:** ?

---

### US-M13 — Blank / filler panel for empty module slots

**As a** builder,  
**I want** a **blank panel** (filler) that mounts in an unused **module slot** with the same mechanical interface as a live panel,  
**So that** empty bays look finished and dust ingress is reduced like capped positions on a real rack.

**Acceptance criteria:**

- Blank uses same US-M03 interface as live panels; no `<flat_connector>` mate required (or mates a dummy / open-circuit variant documented)
- Cosmetic finish matches module box; optional legend “SPARE” or `<blank_label>`; does not appear in module I/O capability counts

**Milestone:** ? | **Priority:** ?

---

## Epic: Software quality and tooling

### US-S01 — Protocol unit tests without hardware

**As a** firmware developer,  
**I want** CRC and frame encode/decode tests runnable on the host PC,  
**So that** regressions are caught before flash.

**Acceptance criteria:**

- Known vectors pass for `<crc_algo>` and all `<msg_*>` builders used in v1+

**Milestone:** ? | **Priority:** ?

---

### US-S02 — Bus capture validation

**As an** integration tester,  
**I want** to verify **I2C bus** transactions with a logic analyzer against protocol spec,  
**So that** timing and framing match documentation.

**Acceptance criteria:**

- Sample trace shows `<frame_size>`-byte responses with valid CRC for `<msg_poll>` / `<msg_event>`

**Milestone:** ? | **Priority:** ?

---

### US-S03 — PC module inventory utility

**As a** builder,  
**I want** a desktop utility showing connected modules, `uuid=<uuid>`, `fw=<version>`, and health,  
**So that** I can diagnose the bus without reading raw Serial logs.

**Acceptance criteria:**

- Utility lists `<n>` modules with fields matching master registry; refresh without reflash

**Milestone:** ? | **Priority:** ?

---

### US-S04 — Mapping backup and restore

**As a** builder,  
**I want** to backup and restore Mobiflight (or host) mappings tied to `uuid=<uuid>`,  
**So that** replacing a module does not require full reconfiguration when UUID is preserved.

**Acceptance criteria:**

- Export/import mapping file keyed by `uuid=<uuid>` documented and tested

**Milestone:** ? | **Priority:** ?

---

## Epic: Documentation and product

### US-P01 — Quick start for end user

**As an** end user,  
**I want** a short guide: plug modules, connect USB, verify in host tool, map in Mobiflight,  
**So that** I can fly without reading protocol specs.

**Acceptance criteria:**

- New user completes first mapped control in `<T_setup>` following guide alone

**Milestone:** ? | **Priority:** ?

---

### US-P02 — Troubleshooting guide

**As a** builder,  
**I want** documented fixes for no discovery, CRC errors, duplicate addresses, and floating inputs,  
**So that** bench time is not blocked on tribal knowledge.

**Acceptance criteria:**

- Guide covers `<symptom>` > `<check>` > `<fix>` for top `<n>` field issues

**Milestone:** ? | **Priority:** ?

---

### US-P03 — Cross-simulator compatibility

**As a** pilot,  
**I want** documented support for simulators `<sim_a>`, `<sim_b>`, … via Mobiflight,  
**So that** I know which combinations are validated.

**Acceptance criteria:**

- Compatibility matrix lists sim, Mobiflight version, and validation status

**Milestone:** ? | **Priority:** ?

---

### US-P04 — Community / third-party modules

**As a** third-party builder,  
**I want** published protocol and UUID allocation rules,  
**So that** I can build compatible modules without reverse engineering.

**Acceptance criteria:**

- Public spec version `<version>`; module type code registration process documented

**Milestone:** ? | **Priority:** ?

---

### US-P05 — Manufacturing acceptance test

**As a** manufacturer,  
**I want** a `<T_test>` automated or semi-automated test per module before shipment,  
**So that** DOA rate is minimized.

**Acceptance criteria:**

- Each unit log includes `uuid=<uuid>`, bus ACK, sample button/encoder loop, pass/fail flag

**Milestone:** ? | **Priority:** ?

---

## Epic: Safety and compliance (product phase)

### US-C01 — ESD and connector protection

**As a** manufacturer,  
**I want** ESD protection on external connectors,  
**So that** field static discharge does not destroy modules.

**Acceptance criteria:**

- Protection devices populated per schematic; sample meets `<esd_spec>` if tested

**Milestone:** ? | **Priority:** ?

---

### US-C02 — Long-run burn-in

**As a** manufacturer,  
**I want** optional `<T_burnin>` burn-in before shipment,  
**So that** early-life failures are caught in the factory.

**Acceptance criteria:**

- Burn-in log attached to batch `<batch_id>`; failure rate below `<threshold>`

**Milestone:** ? | **Priority:** ?

---

## Placeholder reference

| Placeholder                     | Meaning                                                        |
| ------------------------------- | -------------------------------------------------------------- |
| `<name>`                        | Module human-readable name from capability                     |
| `<uuid>`                        | 4-byte unique module identifier                                |
| `0x<addr>`                      | Logical node ID assigned to a module (maps to `<i2c_addr>` in v1) |
| `0x<broadcast_addr>`            | Unassigned / broadcast listen address                          |
| `<addr_min>` … `<addr_max>`     | Allowed assigned address range                                 |
| `<index>`                       | Input or output index within module                            |
| `<n>`, `<n_buttons>`, `<n_max>` | Counts                                                         |
| `<T_*>`                         | Time constants (discover, poll, latency, stress, …)            |
| `<f_poll>`                      | Poll frequency                                                 |
| `<msg_*>`                       | Protocol message type (defined in US-K02 artifact)             |
| `<module_type_*>`               | Module type from UUID byte 0                                   |
| `<transport>`                   | Inter-module physical layer — **I2C** in v1; **CAN** deferred  |
| `<f_i2c>`                       | I2C clock rate (e.g. 100 kHz, 400 kHz)                         |
| `<i2c_addr>`                    | 7-bit I2C address for a module (or mux channel + sub-address) |
| `<i2c_mux>`                     | Optional I2C multiplexer (e.g. TCA9548) when address space or fan-out requires it |
| `<R_pullup>`                    | I2C pull-up resistance on SDA/SCL (typically 2.2–10 kΩ, topology-dependent) |
| `<L_min>`, `<L_max>`            | Min / max inter-module I2C harness length                      |
| `<f_can>`                       | _(Deferred)_ CAN bit rate for future CAN iteration           |
| `<can_id>`                      | _(Deferred)_ CAN arbitration ID for a frame                    |
| `<R_term>`                      | _(Deferred)_ CAN bus termination resistance (typically 120 Ω)  |
| `<sim>`                         | Flight simulator name                                          |
| `<artifact_*>`                  | Named deliverable (spec PDF, ADR, BOM file, …)                 |
| `<change_process>`              | How to change frozen spec (ADR + version bump)                 |
| `<host>`                        | PC-side consumer (Serial, Mobiflight, custom bridge)           |
| `<AT-*>`                        | Concrete acceptance test ID linked to a user story             |
| `<module>`                      | Module box: one slave board, `<n_slots>`, one bus identity     |
| `<module_slot>`                 | One bay inside a module for a panel or blank                   |
| `<panel>`                       | Removable face in one module slot; I/O only, no bus address    |
| `<n_slots>`                     | Number of panel bays in a module box                           |
| `<cockpit_frame>`               | Optional structure mounting one or more modules in the sim pit |
| `<flat_connector>`              | Intra-module connector (flat cable) between slave and panel    |
| `<flat_variant>`                | Flat-cable pinout variant for direct-wired panel exceptions    |
| `<L_flat>`, `<L_flat_max>`      | Intra-module flat cable length (per link / maximum)            |
| `<form_factor>`                 | Panel width/height/depth standard for module slots             |
| `<slot_pitch>`                  | Center-to-center spacing between module slots                  |
| `<u>`                           | Width unit for panel sizing within a module                    |
| `<material_print>`              | 3D print filament/material and print settings                  |
| `<material_prod>`               | Non-print production material (sheet metal, injection mold, …) |
| `<latch>`                       | Panel retention in module slot (clip, cam, screw captive, …)   |
| `<mount_type>`                  | How module or cockpit frame attaches to desk or sim pit        |
| `<blank_label>`                 | Optional text on filler panel (e.g. SPARE)                     |
| `<artifact_cad>`                | CAD source (STEP, STL, FCStd, …)                               |

---

## Story index

| ID     | Title                                              |
| ------ | -------------------------------------------------- |
| US-K01 | Product scope and vision                           |
| US-K02 | Application protocol specification                 |
| US-K03 | Transport API specification                        |
| US-K04 | EEPROM and identity layout                         |
| US-K05 | Software architecture and layer rules              |
| US-K06 | Hardware baseline and connector plan               |
| US-K07 | Module type and capability registry                |
| US-K08 | Timing, polling, and error code registry           |
| US-K09 | Architecture decision records                      |
| US-K10 | State machine and sequence diagrams                |
| US-K11 | SimulIDE / simulation transport profile            |
| US-K12 | Protocol versioning and compatibility policy       |
| US-K13 | Repository and monorepo layout                     |
| US-K14 | Build system and flash environments                |
| US-K15 | Contributing and definition of done                |
| US-K16 | Team roles and ownership                           |
| US-K17 | Development plan and decision gates                |
| US-K18 | Milestone acceptance checklists                    |
| US-K19 | User story catalog maintenance                     |
| US-K20 | Bill of materials and procurement                  |
| US-K21 | Workbench and test equipment                       |
| US-K22 | Reference prototype schematic                      |
| US-K23 | UUID provisioning procedure                        |
| US-K24 | Host integration strategy decision                 |
| US-K25 | Serial / debug output format                       |
| US-K26 | Mechanical mounting standard                       |
| US-K27 | Intra-module electrical interconnect standard      |
| US-D01 | Automatic first module detection                   |
| US-D02 | Self-describing capability                         |
| US-D03 | Multiple modules without address conflict          |
| US-D04 | Master reboot without address collision            |
| US-D05 | Hot-plug module while system running               |
| US-D06 | Discovery when broadcast read collides             |
| US-D07 | Bus-aware address allocation                       |
| US-D08 | Heterogeneous module types                         |
| US-D09 | Persistent master module registry                  |
| US-D10 | Module heartbeat and stale detection               |
| US-D11 | Firmware version visibility                        |
| US-I01 | Button press and release                           |
| US-I02 | Encoder rotation                                   |
| US-I03 | Input latency                                      |
| US-I04 | Clean idle at boot                                 |
| US-I05 | Local processing on slave                          |
| US-I06 | Analog axis changes                                |
| US-I07 | Encoder push switch                                |
| US-I08 | Per-panel I/O expansion on intra-module wiring     |
| US-I09 | Event buffer under load                            |
| US-I10 | Event delivery accounting                          |
| US-R01 | Fair polling across modules                        |
| US-R02 | Isolated failure of one module                     |
| US-R03 | Long-run bus stability                             |
| US-R04 | Unique factory identity                            |
| US-R05 | I2C bus recovery after fault                       |
| US-R06 | Scale to many modules                              |
| US-O01 | LED control from master                            |
| US-O02 | Display output                                     |
| US-O03 | Servo and stepper outputs                          |
| US-O04 | PWM and relay outputs                              |
| US-O05 | Simulator input via Mobiflight                     |
| US-O06 | Simulator-driven outputs                           |
| US-O07 | Single USB connection to PC                        |
| US-O08 | Automatic Mobiflight device map update             |
| US-F01 | Over-the-I2C-bus firmware update                   |
| US-F02 | Version-driven update prompt                       |
| US-F03 | Forced bootloader entry                            |
| US-T01 | Transport abstraction over I2C                     |
| US-T02 | Simulated I2C bus for development                  |
| US-T03 | Inter-module I2C on hardware                       |
| US-H01 | Standard I2C bus harness                           |
| US-H02 | Hot-plug electrical protection on I2C              |
| US-H03 | Power budget for N modules                         |
| US-H04 | Production slave PCB                               |
| US-H05 | Master I2C interface board                         |
| US-H06 | Module box labeling                                |
| US-H07 | Intra-module flat cable harness                    |
| US-H08 | Direct-wiring exceptions on panels                 |
| US-H09 | I2C pull-up network                                |
| US-M01 | Module box chassis with panel slots                |
| US-M02 | Add and remove panels in module slots              |
| US-M03 | Standard panel-to-module-slot interface            |
| US-M04 | Panel form factor and slot pitch                   |
| US-M05 | 3D printed module box and panel parts              |
| US-M06 | 3D print vs production material decision           |
| US-M07 | Controls mounted on panel face                     |
| US-M08 | Slave board carrier inside module box              |
| US-M09 | Cable routing inside module and to master          |
| US-M10 | Mount modules and cockpit frame to desk or sim pit |
| US-M11 | Faceplate, bezels, and legending                   |
| US-M12 | Panel insertion mates intra-module flat connector  |
| US-M13 | Blank / filler panel for empty module slots        |
| US-S01 | Protocol unit tests without hardware               |
| US-S02 | Bus capture validation                             |
| US-S03 | PC module inventory utility                        |
| US-S04 | Mapping backup and restore                         |
| US-P01 | Quick start for end user                           |
| US-P02 | Troubleshooting guide                              |
| US-P03 | Cross-simulator compatibility                      |
| US-P04 | Community / third-party modules                    |
| US-P05 | Manufacturing acceptance test                      |
| US-C01 | ESD and connector protection                       |
| US-C02 | Long-run burn-in                                   |

---

## Story dependency (recommended order)

```text
US-K01 scope > US-K06 I2C hardware baseline > US-K26 mechanical + US-K27 intra-module wiring
    > US-K02 protocol > US-K03/K04/K08 transport & EEPROM
    > US-K05/K09/K10 architecture & ADRs > US-K13–K18 repo & process
    > US-K14 build > US-T03/M01 module box prototype (parallel)
    > US-S01 tests > US-D*/US-I*/… implementation stories
```

Foundation stories **produce** artifacts (`protocol-spec`, `hardware-baseline`, `CONTRIBUTING`, etc.). Product stories **consume** them.

---

## Related artifacts (outputs of US-K\*, not prerequisites)

| Story  | Typical artifact                           |
| ------ | ------------------------------------------ |
| US-K01 | product-scope                              |
| US-K02 | protocol-spec                              |
| US-K03 | transport-api (I2C + sim mock)             |
| US-K04 | eeprom-layout                              |
| US-K05 | software-architecture                      |
| US-K06 | hardware-baseline, I2C connector plan      |
| US-K26 | mechanical-mounting-spec, CAD templates    |
| US-K27 | intra-module-wiring-spec (electrical only) |
| US-K09 | architecture-decisions (ADRs)              |
| US-K17 | development-plan                           |
| US-K15 | CONTRIBUTING                               |
| US-K18 | milestone checklists                       |
| US-K19 | user-stories (this file)                   |
