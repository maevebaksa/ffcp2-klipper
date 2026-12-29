# FFCP2 Katapult on UART1

Use this option for later Klipper updates from a Pi over J2. Initial installation uses J3 SWD. Both stages use an STM32F407 with an 8 MHz crystal and USART1 on PA10 (RX) and PA9 (TX) at 250000 baud. The build enables double reset. No BOOT0 modification is required. This pairing is build-tested only. UART continuity, boot and flashing on your board still need physical verification.

## First installation

1. Follow the wiring, backup and host setup in README.md. Check board identity and make a verified full flash backup with SWD before erasing anything. Keep the ST-Link for recovery. Stop if flash readout is protected or the target differs. With power disconnected, isolate all heaters and disconnect the stock LCD. Do not depend on firmware to keep the heaters off while programming.
2. Download the complete artifact and run `sha256sum -c SHA256SUMS` from its root. In STM32CubeProgrammer use ST-Link / SWD to program **katapult-uart/first-install-swd.bin at 0x08000000**. Verify the write. This single file contains Katapult, erased-byte padding and the matching Klipper application starting at 0x08008000. It replaces the existing firmware. No second write is needed.
3. Power down before removing the programmer or changing wiring. Use the matched Klipper host and start with config/check-sensors.cfg. Check communication and all four temperatures before enabling any outputs. The regular UART configuration is config/uart.cfg.
4. To test entry without writing flash, follow the status check below. Reset once to return to Klipper, then start the service. Do this before closing the enclosure.

## Check the bootloader from the Pi

On an idle, cool machine, keep heating elements disconnected for commissioning. From the extracted artifact root, with serial hardware enabled, Linux serial console disabled, and the correct port confirmed, run the commands below. The example uses the existing Klippy Python environment with pyserial. Stop on any error.

```bash
sha256sum -c SHA256SUMS
cd katapult-uart
sudo systemctl stop klipper
~/klippy-env/bin/python flashtool.py -d /dev/serial0 -b 250000 -r
~/klippy-env/bin/python flashtool.py -d /dev/serial0 -b 250000 -s
```

The request (-r) only asks Klipper to reboot into Katapult. The status command (-s) should identify stm32f407xx and application start 0x8008000 (0x08008000). The status check leaves Katapult active. If Klipper is unresponsive, press the board reset button twice within half a second and repeat only the status command. If status fails or differs, do not flash. Check the serial port and wiring, or use SWD for recovery.

## Later application updates

Use a fresh verified artifact. Enter Katapult and check status as above. Only after confirming the MCU and start address, run this from the **katapult-uart** directory on the Pi.

```bash
~/klippy-env/bin/python flashtool.py -d /dev/serial0 -b 250000 -f ./klipper.bin
```

Wait for verification to complete. Update the matching host source and ADS1118 module if needed, then run `sudo systemctl start klipper` and verify the sensor readings. If verification fails, keep Klipper stopped and recover with double reset or SWD.

**Never send first-install-swd.bin, uart/klipper.bin or usb/klipper.bin through Katapult.** Those images target 0x08000000. Only katapult-uart/klipper.bin targets 0x08008000. Future application uploads leave the bootloader in place.

## Build details

CI tracks Klipper and pins [Katapult](https://github.com/Arksine/katapult) in katapult.lock. The bootloader only changes with an explicit revision or configuration update and a new SWD installation. The artifact includes the Katapult source archive, build configuration and upstream flashing tool. See [Katapult serial programming](https://github.com/Arksine/katapult#serial-programming-usb-or-uart) and [Klipper bootloader entry](https://www.klipper3d.org/Bootloader_Entry.html).
