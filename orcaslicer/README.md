# Flashforge Creator Pro 2 · OrcaSlicer

[Download the combined ZIP](https://github.com/maevebaksa/ffcp2-klipper/raw/refs/heads/main/orcaslicer/FFCP2-Orca-Klipper.zip) for 0.4 and 0.6 mm nozzles. All processes print directly on the bed with a one-loop skirt. Rafts and brims are off.

## Import and select

1. In OrcaSlicer, choose **File → Import → Import Configs** and select the ZIP without extracting it.
2. Choose **Flashforge Creator Pro 2 IDEX** for normal printing. Pick the installed nozzle size in the variant selector. Both heads should use that diameter.
3. Choose a **Filament** preset for each tool you use. T0 is on the right and T1 is on the left.
4. Under **Process**, select **FFCP2 0.4 - Standard 0.18 mm** for a first 0.4 mm test. Preview the first layer before sending the job.

**Upgrading from the separate ZIPs?** Save any local edits under new names before accepting replacements. The printer names are unchanged so the nozzle selector keeps working. Older material-specific processes such as `FFCP2 0.4 - PLA Standard 0.18 mm` have different names and can still enable rafts. Select the new quality-only process on existing projects. You can remove the older FFCP2 processes after checking for custom changes.

| Nozzle | Process choices | Filament choices |
| --- | --- | --- |
| 0.4 mm | Fine 0.12 mm, Standard 0.18 mm, Fast 0.30 mm | PLA, ABS, PETG, HIPS, PVA T0, PVA T1 |
| 0.6 mm | Standard 0.18 mm | PLA, ABS, PETG |

## What the settings control

- **Filament** sets nozzle and bed temperatures, cooling, flow, volumetric limits and retraction. The 0.4 mm PVA presets use 210 °C on T0 and 220 °C on T1. PETG starts at 230 °C to stay below this repository's stock 240 °C macro limit. Check your spool's range.
- **Process** sets layer height, line width, walls, infill, speeds, first-layer flow multiplier and support gaps. These shared defaults come from the previous PLA quality profiles for each nozzle. The earlier material-specific speeds, infill densities and support gaps no longer switch with the material. Supports start disabled. For soluble interfaces, assign the correct support tool and review Z and XY gaps before slicing.
- **Printer** uses relative extrusion and the existing [Klipper macros](../config/macros.cfg). IDEX uses the shared X15–213 mm range. COPY and MIRROR use logical X0–75 mm. All modes use Y0–148 mm and a 150 mm height limit. Use a single filament slot with matching material in both heads for COPY or MIRROR. Check leveling, tool offsets and clearance before printing. See [Slicer and controls](../README.md#slicer-and-controls).

## Source and checks

The starting values come from the [FlashPrint 5.8.2 Creator Pro 2 archive](https://github.com/AkiraNorthstar/FlashPrint-Profiles/tree/main/FlashPrint/5.8.2/Creator_Pro_2). The [original Klipper guide](https://wiki.evilazrael.de/en/flashforge-creator-pro-2) describes the carriage setup.

The initial bundle passed 86 strict CLI slices with OrcaSlicer 2.5.5. Checks covered both nozzle sizes, individual tools, two-tool jobs, COPY and MIRROR, first-layer height, absence of raft paths, travel limits and heater commands. Physical calibration and print quality still need verification on the machine.

Edit the JSON files in [presets](presets/) and run `python3 orcaslicer/bundle.py` from the repository root to rebuild. Run `python3 orcaslicer/bundle.py --check` to verify the archive matches the source and all default presets resolve. This check only needs Python 3.
