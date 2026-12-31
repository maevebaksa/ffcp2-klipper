# FlashForge Creator Pro 2 on current Klipper

**Raspberry Pi setup** — Follow [KIAUH and Moonraker updates](UPDATES.md) to install the full `klipper` branch, get matched firmware and optionally enable idle maintenance. Keep `main` for development.

This port targets the stock STM32F407 board with an 8 MHz crystal, SPI3 ADS1118 and two independent X carriages. Based on [Christoph Nelles' ffcp2 branch](https://github.com/eazrael/klipper/tree/67413c2dae0a91620963de313af2d6418f3f96cc). The main branch keeps the FFCP2 files here and builds them into a fresh Klipper checkout. The release baseline is v0.14.0. See [upstream.lock](upstream.lock) for the exact tested master revision.

**Experimental.** Compilation and offline tests cannot establish safe travel, temperature accuracy, heater wiring or UART operation on your board. Start with the sensor-only configuration and the heating elements physically disconnected. Always disconnect power before opening the base or changing wiring. Keep the stock LCD disconnected from the controller because its SPI lines are shared with the thermal ADC.

## Internal Raspberry Pi link

The [manufacturer schematic published by Frank Paynter](https://www.fpaynter.com/wp-content/uploads/2024/10/241028_FFCP2-Schematic-1.jpg) shows a separate J2 UART1 connector in the top right and J3 SWD in the bottom left. Check the revision, pin 1 marking and ground continuity on the actual board. The schematic gives electrical pin numbers, not a front view of the plug. A missing or unpopulated J2 needs board inspection.

| J2 pin | FFCP2 | Raspberry Pi 3 / 4 physical pin |
| --- | --- | --- |
| 1 | PA10, USART1 RX | 8, GPIO14 TXD |
| 2 | PA9, USART1 TX | 10, GPIO15 RXD |
| 3 | GND | 6, GND |
| 4 | D3V3 | Leave open |

Use short 3.3 V logic wiring, a common ground and separate regulated Pi power. Do not connect the power rails or use an RS-232 level cable. Avoid driving the pins of an unpowered device. Verify that no other device drives J2. J3 is for an SWD programmer. A UART firmware image uses J2 exclusively for Klipper host communication.

On a Pi 3 or 4, run `sudo raspi-config` → Interface Options → Serial Port. Disable the login shell, enable serial hardware and reboot. Verify `readlink -f /dev/serial0` and check that the port is free. Prefer PL011 for stable timing. See [Pi serial setup](https://www.raspberrypi.com/documentation/computers/configuration.html#configure-uarts) if Bluetooth has PL011 or if using Pi 5. The profile uses 250000 baud and command reset.

## Get a matched build

Download the artifact from the last successful **build** job in [Actions](https://github.com/maevebaksa/ffcp2-klipper/actions/workflows/ffcp2.yml). A scheduled check with no changes skips the build. Unzip and run `sha256sum -c SHA256SUMS` from inside the artifact. Choose one pair.

| Link | Firmware | Final printer configuration |
| --- | --- | --- |
| J2 UART1, direct SWD | uart/klipper.bin | config/uart.cfg |
| USB-B PA11/PA12 | usb/klipper.bin | config/usb.cfg with your real /dev/serial/by-id path |
| J2 UART1, Katapult first install | katapult-uart/first-install-swd.bin | config/uart.cfg |

For **[Katapult over UART](KATAPULT.md)** use the combined image on J3 first. Later updates use only `katapult-uart/klipper.bin` via J2 at a 32 KiB application offset. Direct USB and UART binaries use zero offset and will not work as Katapult applications.

All options require the matching Klippy module. Installing one replaces the original bootloader and application. **Back up and verify the original flash and recovery procedure first.** Do not assume a backup is restorable. Stop if the board differs, readout is protected, or recovery is uncertain. See the [original guide](https://wiki.evilazrael.de/en/flashforge-creator-pro-2) and [reported recovery problem](https://www.fpaynter.com/2024/10/klipperizing-my-flashforge-creator-pro-2-3d-printer/).

1. From the artifact folder, extract `klipper-ffcp2.tar.gz` to an empty directory. It contains full patched source. On an existing Pi installation you can instead use an exact matching upstream checkout and copy the supplied `ads1118.py` to its `klippy/extras/` after backing up your previous installation. The stock MCU firmware cannot read these probes. Do not mix this driver with eazrael's older MCU protocol.
2. For a separate Pi checkout, the following example assumes an existing Klipper virtual environment. Point your Klipper service at the new checkout, preserving its existing config, log and socket arguments. Keep the old service path for rollback.
   ```bash
   mkdir ~/klipper-ffcp2
   tar xzf klipper-ffcp2.tar.gz -C ~/klipper-ffcp2
   ~/klippy-env/bin/python -m pip install -r ~/klipper-ffcp2/scripts/klippy-requirements.txt
   systemctl cat klipper
   ```
3. With a verified recovery path, use ST-Link over J3 SWD to program and verify the chosen binary at 0x08000000. Check your programmer's voltage reference requirements. Do not power the board through a programmer output. J2 is for running Klipper and does not replace this first flash.
4. Start with `config/check-sensors.cfg` as printer.cfg. For USB replace its entire [mcu] section with the edited USB one. Check all four readings and warm each nozzle separately with an external gentle heat source. Confirm the correct probe rises, the other stays near ambient, and an independent thermometer agrees. Power down before disconnecting a probe to test loss of sensing. Never enable heat if an open probe gives a plausible value. The ADS1118 cannot reliably detect every open or shorted thermocouple.
5. With heat still disconnected, copy `printer_hw.cfg` and `macros.cfg` alongside the selected transport file renamed to printer.cfg. Add your Mainsail or Fluidd includes as needed. Verify endstops with QUERY_ENDSTOPS and check each motor with STEPPER_BUZZ. Check fan assignments, homing direction and clearances before any automatic movement. Calibrate Z endstop and both nozzles. The inherited -4 mm Z reference is a commissioning placeholder. Keep the 38 mm carriage separation until actual clearances are measured.
6. Only after sensor verification, check each heater and its corresponding temperature individually under continuous supervision. Calibrate PID for both hotends and the bed before printing. The ADC die measures the reference temperature below the chamber. The actual thermocouple junction may be elsewhere. Check accuracy again at operating temperature and with the enclosure warm. A chamber sensor alone cannot correct this without knowing where the metals transition.

## Slicer and controls

[Download OrcaSlicer presets for Windows](https://github.com/maevebaksa/ffcp2-klipper/raw/refs/heads/main/orcaslicer/FFCP2-Windows.zip) and follow the [installation instructions](orcaslicer/README.md) for Windows, macOS or Linux. Choose 0.4 or 0.6 mm in the nozzle dropdown. In Prepare, right-click the chess knight beside the plate for Primary (independent IDEX), Copy or Mirror. The Windows package includes the 3D bed and a plain grid. Rafts are off by default. The following manual macro examples use a separate coordinate convention for synchronized printing.

- T0 is right, T1 is left. Use relative extrusion (M83). X homing returns to T0 and restores independent extrusion. M106/M107 support P0 and P1. G12 wipes the active independent tool. Automatic wiping defaults off.
- The original full-relative coordinate convention is retained. Parks are X251 and X-23. With a 38 mm separation, the shared theoretical X interval is 15 to 213 mm before trim. Check physical bed edges and clips. Travel limits include parking space.
- Example single-tool start is `START_PRINT BED_TEMP=60 EXTRUDER_TEMP=200 START_EXTRUDER=1 IDEX_MODE=IDEX`. Use `END_PRINT` to turn off heaters and fans, lift if homed, home X and release motors.
- COPY and MIRROR require START_EXTRUDER=0 and matching filament temperatures. COPY starts at physical X115 and X0, MIRROR at X134 and X94. Both remap the right start to logical X0. Limit initial tests to small objects inside logical X0..75 mm and dry-run with no heat or extrusion first. Ensure both nozzles are level. Independent left-tool offsets do not apply in synchronized modes.
- Defaults cap Z travel at 150 mm and configure bed limits of 0 to 125 °C. The original nozzle limits are 0 to 240 °C. These are software bounds, not recommended operating temperatures. Tune the printer-specific values before use.

## Maintenance and local tests

The workflow checks Klipper master daily at 08:27 UTC and builds on push to main, pull requests or manual dispatch. It pins all three Klipper builds to one SHA and uses a separately pinned Katapult revision. A separate job updates upstream.lock only after a successful build and artifact upload on main. Requires Actions and permission for the workflow token to push that file. Failures keep the last tested pin. It never connects to a printer. Keep each working artifact for rollback, as GitHub expires old artifacts. Run the workflow manually to regenerate an expired artifact. Apply updates through the tested branch while idle. MCU installation remains a supervised step.

For a local build on Ubuntu 24.04, in this repository, use a **disposable** pair of checkouts. build.sh runs make distclean and edits the supplied tree.
```bash
sudo apt-get install build-essential python3-dev python3-venv libffi-dev gcc-arm-none-eabi binutils-arm-none-eabi libnewlib-arm-none-eabi libnewlib-dev
git clone https://github.com/Klipper3d/klipper.git klipper
git -C klipper checkout --detach "$(cat upstream.lock)"
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r klipper/scripts/klippy-requirements.txt
git clone https://github.com/Arksine/katapult.git katapult
git -C katapult checkout --detach "$(cat katapult.lock)"
bash build.sh klipper dist katapult
bash package.sh klipper dist "$(git -C klipper rev-parse HEAD)"
```

The MCU driver scans single shots of the internal sensor and both type K inputs. It checks configuration readback and raw bounds. Klippy checks compensated limits and uses MCU time. The SPI bus is PC11/PC12/PC10 with PF12 select. Default 300 ms cycles give each channel 100 ms. See the [TI ADS1118 datasheet](https://www.ti.com/lit/ds/symlink/ads1118.pdf). Tests exercise signed samples, initialization, timing, fault handling, type K reference points, firmware vectors, pin reservations, Klippy configuration and IDEX G-code in file-output mode. They do not simulate the thermal plant or mechanical collisions.

GPLv3. See COPYING. FFCP2 pin mapping, original macros and thermocouple work by Christoph Nelles. MCU scheduling follows Klipper's thermocouple implementation. Changes include the modern response interface, scanner, fault handling, profiles, macro fixes, tests and automated upstream tracking.
