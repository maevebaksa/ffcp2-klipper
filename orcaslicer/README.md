# Flashforge Creator Pro 2 · OrcaSlicer

[Download the combined ZIP](https://github.com/maevebaksa/ffcp2-klipper/raw/refs/heads/main/orcaslicer/FFCP2-Orca-Klipper.zip) for OrcaSlicer 2.5.5. One printer family includes both nozzle sizes and all three plate modes. Rafts and brims are off. A one-loop skirt primes the nozzle.

![Rendered FFCP2 display bed with T1 at left, T0 at right and 10 mm grid](bed/preview.jpg)

## Set up a plate

1. In **File → Import → Import Configs**, select the ZIP without extracting it. Select **Flashforge Creator Pro 2 0.4 nozzle - Klipper** or its 0.6 mm variant. Match the installed nozzle diameter on both heads.
2. **Right-click the mode icon beside the plate** and choose **Primary**, **Copy** or **Mirror**. Left-click cycles through the choices. The selection is saved with each plate. [OrcaSlicer mode guide](https://www.orcaslicer.com/wiki/guides/idex_iqex_parallel_printing)
3. Choose the material under **Filament** and the quality under **Process**. For Copy or Mirror, put the same material in both heads, select the same preset for both slots, and assign the model to slot 1 only. Arrange one part on the right. Orca shows the second part automatically.
4. Inspect the first layer and the full preview. Check the indicated carriage separation and nozzle leveling on the printer before the first synchronized print. Start small and supervise the first run.

**Upgrading** — The previous printer presets had IDEX, COPY or MIRROR in their names. Importing the new bundle leaves those entries intact. Back up local edits and select the new printer and process in existing projects. Remove old presets only after checking the new ones.

| Plate mode | Use | Placement |
| --- | --- | --- |
| Primary | Independent IDEX, one or both heads | X15–213, Y0–148, Z up to 150 mm |
| Copy | Two identical parts | Right-hand original, X114–213. Left head follows 99 mm to the left. |
| Mirror | Two reflected parts | Right-hand original, X134–213 including the skirt. Reflection is about X114. |

Orca numbers the slots from 1. Slot 1 is Klipper T0 on the right. Slot 2 is T1 on the left. For both synchronized modes keep the whole first layer, including skirts and brims, within **75 mm of width**. The Mirror exclusion strip reserves 26 mm from the centerline for the model to leave space for the default skirt. Keep later overhangs, supports and travel inside the usable zone too.

**If slicing stops with “Not a variable name” and an FFCP2 message**, read the line beginning with `FFCP2_`. The start template deliberately stops export on that branch. Match both temperature settings, assign the object to slot 1, move it into the right zone, or reduce the total first-layer width as indicated.

| Nozzle | Process choices | Filament choices |
| --- | --- | --- |
| 0.4 mm | Fine 0.12 mm, Standard 0.18 mm, Fast 0.30 mm | PLA, ABS, PETG, HIPS, PVA T0 and PVA T1 |
| 0.6 mm | Standard 0.18 mm | PLA, ABS, PETG |

## Bed and motion

Both nozzle variants include a [bed STL](bed/FFCP2.stl) and [SVG surface](bed/FFCP2.svg). If either is missing after import, download these two files and select them under the printer's printable-area settings as Model and Texture. Keep the existing printable area. The display model uses an approximate 231 × 154 mm plate centered on the shared 198 × 148 mm region. The surface marks the center, a 10 mm grid, left/right tool labels and three screw positions from [printer_hw.cfg](../config/printer_hw.cfg). The plate outline, edge details, thickness and knobs are illustrative. Do not use the STL for manufacturing.

The presets use [the repository macros](../config/macros.cfg) for homing, heating, tool selection, fans and shutdown. Parallel starts first call `START_PRINT` in independent mode with T0. After T1 reaches temperature, the slicer positions the two heads and issues Klipper's `SET_DUAL_CARRIAGE` and `SYNC_EXTRUDER_MOTION` commands. This preserves full-bed coordinates for Orca's previews. The separate manual COPY and MIRROR macros use a different origin. Do not run them before these jobs. No firmware edits are needed.

## Settings and verification

Filament controls temperatures, cooling, flow, volumetric limits and retraction. PETG starts at 230 °C for compatibility with the repository's stock macro limit. Process controls geometry, speed, first-layer multiplier and support gaps using the previous PLA quality defaults. Review gaps for soluble support interfaces. Sources include the [FlashPrint 5.8.2 presets](https://github.com/AkiraNorthstar/FlashPrint-Profiles/tree/main/FlashPrint/5.8.2/Creator_Pro_2) and the [FFCP2 conversion guide](https://wiki.evilazrael.de/en/flashforge-creator-pro-2).

Tested with OrcaSlicer 2.5.5 in command-line mode and Klipper in offline file-output mode with simulated MCU pins and sensors. These checks cover generated G-code and motion limits. GUI import, real clearances, temperature accuracy and print quality still need hardware verification.

Edit [the presets](presets/) and run `python3 orcaslicer/bundle.py` from the repository root to rebuild. Use `python3 orcaslicer/bundle.py --check` to verify the ZIP against the sources. Run [model.py](bed/model.py) with CadQuery 2.7 to regenerate the STL.
