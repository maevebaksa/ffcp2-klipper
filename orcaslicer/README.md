# Flashforge Creator Pro 2 · OrcaSlicer

[Download FFCP2-Windows.zip](https://github.com/maevebaksa/ffcp2-klipper/raw/refs/heads/main/orcaslicer/FFCP2-Windows.zip) for Windows and OrcaSlicer 2.5.x. Includes both nozzle sizes, the bed model and a plain 10 mm grid. Rafts and brims are off. A one-loop skirt primes the nozzle.

![FFCP2 bed with a plain 10 mm grid](bed/preview.jpg)

## Windows setup

1. In Explorer, **Extract All** to `C:\Users\Public\FFCP2`. Check that `FFCP2-grid-10mm.svg`, `FFCP2.stl` and `FFCP2-User-Presets.zip` are directly inside that folder. Keep the SVG and STL there.
2. In Orca, choose **File → Import → Import Configs** and select **FFCP2-User-Presets.zip** inside that folder. Leave this inner ZIP intact. Back up any local changes before overwriting matching presets.
3. Open a new project. Under **User presets**, select **Flashforge Creator Pro 2 0.4 nozzle - Maeve** or **Flashforge Creator Pro 2 0.6 nozzle - Maeve**. From then on, use the nozzle dropdown. Both presets must stay installed for that selector to work. Match the nozzle diameter on both heads.
4. Check the plain grid and mode menu. To retire the old installation, save any local edits, then open **☰ → Preset Bundle**, right-click **Flashforge Creator Pro 2 - Klipper** and choose **Delete bundle**. Reopen Orca. Older projects may still have the previous printer selected. Switch those projects to the new user preset.

**Other locations and operating systems** — Import [FFCP2-Orca-Klipper.zip](https://github.com/maevebaksa/ffcp2-klipper/raw/refs/heads/main/orcaslicer/FFCP2-Orca-Klipper.zip) directly. This version leaves the custom bed paths empty. To add the bed or correct a missing grid, save the [model](bed/FFCP2.stl) and [texture](bed/FFCP2-grid-10mm.svg) locally. For each nozzle, edit the printer, open **Printable area → Set**, load the STL under **Model** and the SVG under **Texture**, and save. Leave the printable dimensions unchanged.

## Choose IDEX, Copy or Mirror

1. In **Prepare**, look along the right edge of the build plate. Right-click the **chess knight** just below the up arrow. Choose **Primary** for ordinary IDEX, **Copy** or **Mirror**. Left-click cycles through the modes. Orca saves this choice per plate. [See the menu in Orca's guide](https://www.orcaslicer.com/wiki/guides/idex_iqex_parallel_printing#choosing-a-mode-for-a-plate).
2. If the icon is missing, zoom out to see the full plate, check the selected printer and start a new project with that printer. The tested release is OrcaSlicer 2.5.5.
3. Choose the material under **Filament** and the quality under **Process**. For Copy or Mirror, put the same material in both heads, select the same preset for both slots, and assign the model to slot 1 only. Arrange one part on the right. Orca shows the second part automatically.
4. Inspect the first layer and the full preview. Check the indicated carriage separation and nozzle leveling on the printer before the first synchronized print. Start small and supervise the first run.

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

The display model uses an approximate 231 × 154 mm plate centered on the shared 198 × 148 mm region. The 10 mm grid has a slightly heavier line every 50 mm. The plate outline, edge details, thickness and knobs are illustrative. Do not use the STL for manufacturing.

The presets use [the repository macros](../config/macros.cfg) for homing, heating, tool selection, fans and shutdown. Parallel starts first call `START_PRINT` in independent mode with T0. After T1 reaches temperature, the slicer positions the two heads and issues Klipper's `SET_DUAL_CARRIAGE` and `SYNC_EXTRUDER_MOTION` commands. This preserves full-bed coordinates for Orca's previews. The separate manual COPY and MIRROR macros use a different origin. Do not run them before these jobs. No firmware edits are needed.

## Tool-change heating

In Prepare, switch Process to Advanced, then open **Multimaterial → Ooze prevention → Preheat time**. All four process presets use 120 seconds, the maximum in OrcaSlicer 2.5.5. Ooze prevention stays enabled with a −15 °C standby delta. Re-slice existing projects. Short sections may provide less preheat time.

The optional FFCP2 swap macro on Maeve's printer accepts a ±4 °C window for the first matching M109 after an in-print IDEX tool change. The ZIPs only change slicer behavior. Stock Klipper still waits for the temperature to settle.

## Settings and verification

Filament controls temperatures, cooling, flow, volumetric limits and retraction. PETG starts at 230 °C for compatibility with the repository's stock macro limit. Process controls geometry, speed, first-layer multiplier and support gaps using the previous PLA quality defaults. Review gaps for soluble support interfaces. Sources include the [FlashPrint 5.8.2 presets](https://github.com/AkiraNorthstar/FlashPrint-Profiles/tree/main/FlashPrint/5.8.2/Creator_Pro_2) and the [FFCP2 conversion guide](https://wiki.evilazrael.de/en/flashforge-creator-pro-2).

Tested with OrcaSlicer 2.5.5 in command-line mode and Klipper in offline file-output mode with simulated MCU pins and sensors. These checks cover generated G-code and motion limits. GUI import, real clearances, temperature accuracy and print quality still need hardware verification.

Edit [the presets](presets/) and run `python3 orcaslicer/bundle.py` from the repository root to rebuild. Use `python3 orcaslicer/bundle.py --check` to verify both ZIPs against the sources. Run [model.py](bed/model.py) with CadQuery 2.7 to regenerate the STL.
