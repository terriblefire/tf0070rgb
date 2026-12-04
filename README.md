# TF0070RGB

[![Generate Gerbers](https://github.com/terriblefire/tf0070rgb/actions/workflows/gerbers.yml/badge.svg)](https://github.com/terriblefire/tf0070rgb/actions/workflows/gerbers.yml)
[![Generate Assembly Files](https://github.com/terriblefire/tf0070rgb/actions/workflows/generate_assembly.yml/badge.svg)](https://github.com/terriblefire/tf0070rgb/actions/workflows/generate_assembly.yml)
[![Generate Schematic PDF](https://github.com/terriblefire/tf0070rgb/actions/workflows/schematic-pdf.yml/badge.svg)](https://github.com/terriblefire/tf0070rgb/actions/workflows/schematic-pdf.yml)
[![Create Release](https://github.com/terriblefire/tf0070rgb/actions/workflows/release.yml/badge.svg)](https://github.com/terriblefire/tf0070rgb/actions/workflows/release.yml)
[![License: CC BY 4.0](https://img.shields.io/badge/License-CC%20BY%204.0-blue.svg)](LICENSE)

Drop-in replacement for the Taito **TC0070RGB** custom: a ceramic SIL hybrid
module that converts 15-bit palette data (5 bits per colour) to analogue RGB.
Used on Chase H.Q., Operation Wolf (later revisions), Rainbow Islands, Bonze
Adventure, Cadash, Continental Circus, Final Blow, The Ninja Warriors and others.

Status: **schematic + fully routed 4-layer board (EAGLE DRC clean), not yet built or tested.**

![TF0070RGB board, top side](images/TF0070RGB_top.png)

*Top side, rendered from `eagle/TF0070RGB.brd` (`make -C eagle render`).*

## Community

Questions, build reports and general chat: [join the Discord](https://discord.gg/awMzHfB86T).

## Pinout

From the Taito Chase H.Q. CPU board schematic (W5100290A, sheet 7, IC1). It
agrees with jrok's reverse-engineered drawing of the module.

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1, 21 | +5V | 17, 25 | GND |
| 12–16 | D0–D4 = R0–R4 (LSB first) | 18 | /H-BL (BLNK1) |
| 7–11 | D5–D9 = G0–G4 | 19 | /V-BL (BLNK2) |
| 2–6 | D10–D14 = B0–B4 | 20 | VDCK (pixel clock) |
| 24 / 23 / 22 | R / G / B out (CL1/CL2/CL3) | | |

The pins are **not** on a regular 25-way row. They sit in 28 positions at
**1.778 mm** pitch, with empty positions between pins 1–2, 20–21 and 21–22
(48.0 mm from pin 1 to pin 25). The footprint geometry comes from the
TC0070RGB package (`1X28_1778`) in the TFTaitoZ Chase H.Q. library.

## Circuit

The circuit follows jrok's reverse engineering of an original module
(LS08 + 2× LS374 + resistor ladders + NPN followers), built with current SMD parts:

- **Blanking**: `/H-BL AND /V-BL` is ANDed into every colour bit
  (4× 74HCT08), so black is loaded whenever either blank is low.
- **Latch**: 2× 74HCT574 clock the gated bits on the rising edge of VDCK.
  The 574 is the flow-through-pinout version of the original's 374.
- **DAC**: each colour has a 5-bit binary-weighted ladder, 1k (MSB), 2k, 4.02k,
  8.06k, 16k (LSB), into a summing node. That node drives an MMBT3904 emitter
  follower with a 100 Ω emitter resistor to GND, which is the original output stage.
- **Level matching**: an LS374 output swings between about 0.2 V and 3.4 V,
  while HCT swings from 0 to 5 V. Each summing node has 1k to GND
  (R6/R13/R20) and 8.2k to +5V (R22/R23/R24). Together they scale the HCT
  swing down and add back the offset from the LS 0.2 V low level. An ngspice
  model of a test line agrees with the original to within 30 mV on all
  32 codes, including the dark end.
  A plain 1.1k shunt to GND matched white but left mid-tones up to 0.14 V
  dark. With no original to measure, this is simulated, not measured.

## Board

- 4 layers, JLC 4-layer CAM: inner layer 2 = GND plane, inner layer 15 = +5V plane.
- All SMD on the top side (SOIC-14, SOIC-20W, SOT-23, 0402/0805).
- 51.6 × 29.3 mm, standing vertically like the original (2–3 cm tall).
- The 25 module legs are through-hole (0.8 mm drill, 1.25 mm pad), for
  0.5 mm round or square pins, e.g. pins cut from a 1.778 mm SDIP strip
  or turned pins.
- Signal flow runs bottom to top in module pin order (B, G, R left to right),
  so nothing crosses: pins → 74HCT08 row → 74HCT574 row → one vertical 0402
  ladder resistor directly above each latch output. Each colour's summing node
  is a short bus along the top edge (B: U5 Q1–5, G: U5 Q6–8 + U6 Q1–2,
  R: U6 Q3–7). The three buses drop to the shunt resistor, emitter follower
  and 100 Ω above output pins 22–24.
- Every SMD power pad has its own via into the GND/+5V plane. Signals use
  0.2 mm tracks on top and bottom, 0.3/0.6 mm vias, 0.2 mm clearance.
  EAGLE ratsnest shows 0 airwires and DRC (jlcpcb-4-layer rules) shows 0 errors.

## Building

GitHub Actions build the Gerbers, schematic PDF and JLCPCB BOM/CPL on every
push. Pushing a `v*` tag publishes them as a release zip. To build locally, run
the following from `eagle/` (Gerbers and PDF need Docker):

```
make help       # targets
make check      # zero-width polygon check
make assembly   # JLCPCB BOM + CPL
make gerbers    # Gerber zip (terriblefire78/eagle:v1)
make pdf        # schematic PDF (terriblefire78/eagle-pdf)
```

The LCSC numbers for the ICs, the 16k/8.06k/4.02k/2k/8.2k resistors and the
module pins are still blank. Fill these in before ordering.

## Open items

- Fill in the missing LCSC part numbers.
- Choose and source the leg pins, and confirm hole size against a real board.
- Check the pin positions against a real TC0070RGB or socket before
  ordering in volume.
- First article: compare brightness against a known-good board and tune
  R6/R13/R20 and R22/R23/R24.

## References

- Taito Chase H.Q. schematic W5100290A, sheet 7
- jrok, [TC0070RGB example schematic](http://jrok.com/xfer/misc/tc007rgb_example_schematic.png)
  and [arcade-museum thread](https://forums.arcade-museum.com/threads/taito-custom-tc0070rgb-tech-info-for-repairers.288778/)
- Caius, [TC0070RGB reproduction](https://jammarcade.net/taito-tc0070rgb-reproduction/)

## License

Copyright (c) 2026 Stephen Leary (TerribleFire). CC BY 4.0, as TF0060DCA.
