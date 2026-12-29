# FFCP2 updates on a dedicated Raspberry Pi

Use [the klipper branch](https://github.com/maevebaksa/ffcp2-klipper/tree/klipper) for the Pi. The [main branch](https://github.com/maevebaksa/ffcp2-klipper) contains the build and test scripts. Each successful publication adds a regular Git commit if the files changed. The branch includes Klippy, the ADS1118 driver, MCU sources, example configurations and matched firmware. The workflow preserves history and publishes only after the build, offline tests and artifact upload succeed.

## Install once

These instructions assume KIAUH v6, Raspberry Pi OS, one printer and the default paths. Finish any prints, let the printer cool and leave the printer disconnected while preparing the host. Switching repos replaces ~/klipper, rebuilds ~/klippy-env and restarts all Klipper instances. Keep backups outside those folders. Reinstall any third-party extras separately.

1. For a new host, install [KIAUH](https://github.com/dw-0/kiauh). Choose **1 Install** and install one Klipper instance, Moonraker and Mainsail. Skip components already installed. If this Pi runs multiple printers, use a dedicated Pi instead of the timer below.
2. Back up the Pi installation before switching. In a terminal, run the following for a standard existing single-instance install.

   ```bash
   backup=$(mktemp -d "$HOME/ffcp2-backup.XXXXXXXX")
   cp -a ~/printer_data/config ~/klipper ~/klippy-env "$backup/" && echo "Backup in $backup"
   ```

3. Once the backup succeeds, open `~/kiauh/kiauh.sh`. Choose **S Settings → 1 Switch Klipper source repository → A Add repository**. Enter the URL `https://github.com/maevebaksa/ffcp2-klipper.git` and branch `klipper`. Confirm saving and **select the new numbered entry**. Wait for the switch to finish. Leave Moonraker on its official repo.
4. Verify the installation. Expect `klipper`, `origin/klipper`, the driver path, and no checksum errors.

   ```bash
   git -C ~/klipper branch --show-current
   git -C ~/klipper rev-parse --abbrev-ref '@{u}'
   PYTHONPATH="$HOME/klipper/klippy" ~/klippy-env/bin/python -c 'from extras import ads1118; print(ads1118.__file__)'
   (cd ~/klipper/ffcp2/firmware && sha256sum --quiet -c SHA256SUMS && echo OK)
   ```

5. For initial commissioning only, after backing up, install the sensor-only configuration. For Pi 3/4 UART enable serial hardware and disable the serial console in raspi-config, then reboot. Verify the device node on other models. The first file has no motion or heater outputs. The MCU will be unavailable until flashed and connected. Keep the stock LCD and heating elements disconnected for commissioning.

   ```bash
   sudo systemctl stop klipper
   cp ~/klipper/ffcp2/config/check-sensors.cfg ~/printer_data/config/printer.cfg
   ```

   See [the board guide](README.md) and [Katapult](KATAPULT.md) before flashing. Start Klipper after the board is ready. Keep working config files and calibration in ~/printer_data/config. Copy templates out of ~/klipper/ffcp2/config and review changes manually. Tracked edits under ~/klipper can block updates.

## Update with either tool

In ~/printer_data/config/moonraker.conf merge these keys into existing sections, adding only missing sections. Remove any old Klipper pinned_commit if you want to follow the tested branch.

```ini
[update_manager]
enable_auto_refresh: True
refresh_interval: 24

[update_manager klipper]
channel: dev
```

Restart Moonraker when idle, then refresh **Machine → Update Manager** in Mainsail. After Klippy connects, verify the detected source.

```bash
sudo systemctl restart moonraker
# Once started, refresh Mainsail and run
curl -fsS http://127.0.0.1:7125/machine/update/status | python3 -c 'import json,sys; k=json.load(sys.stdin)["result"]["version_info"]["klipper"]; print(k["owner"],k["repo_name"],k["branch"],k["channel"],k["is_valid"])'
```

Expected output is `maevebaksa ffcp2-klipper klipper dev True`. The dev channel follows this branch. Moonraker may report the unofficial origin and branch or infer a version like v0.0.0-N. Compare `cat ~/klipper/ffcp2/upstream.lock` with the upstream revision in the artifact. Do not add a second updater for ~/klipper. Avoid Moonraker recovery actions that assume master. Use KIAUH to reselect the branch if recovery is needed.

For attended updates choose **Klipper** or **Update All** in Mainsail, or **2 Update → Klipper** in KIAUH. Run one tool at a time while idle and cool. Mainsail auto-refresh checks availability. An installation can restart services. KIAUH itself is updated separately through its own updater.

## Optional unattended software updates

Enable only after commissioning. Reserve an idle maintenance window with no automatic job starts or external printer control. The timer runs at 04:30 in the Pi's timezone, skips missed windows and makes no changes to the MCU or active printer configuration. It calls current Moonraker's local /machine/update/upgrade API for pending registered applications individually, ending with Klipper and Moonraker. It excludes OS packages by default. Review any third-party updaters before opting in. Their own update hooks still run.

The check requires a ready, idle, unpaused dual-extruder printer, virtual_sdcard, pause_resume, print_stats, an empty Moonraker job queue, all three heaters off and below 40 °C, and a valid clean FFCP2 checkout. The script checks again after 30 seconds and before each upgrade. Missing data, denied local access or a failed check stops the run. These checks cannot lock out a print started during an update. If your setup accepts jobs at any hour, use attended updates. Do not disable authentication to enable the timer.

First check the time and run the preview on a cold printer after idle_timeout has elapsed. A sensor-only configuration cannot pass.

```bash
timedatectl
python3 ~/klipper/ffcp2/host/maintenance.py
```

If the preview lists pending updates or says none and the maintenance window works, install the timer as your normal Pi user. Linger keeps the user service available after SSH logout.

```bash
mkdir -p ~/.config/systemd/user
cp ~/klipper/ffcp2/host/ffcp2-update.{service,timer} ~/.config/systemd/user/
sudo loginctl enable-linger "$USER"
systemctl --user daemon-reload
systemctl --user enable --now ffcp2-update.timer
systemctl --user list-timers ffcp2-update.timer
```

Inspect logs with `journalctl --user -u ffcp2-update.service -n 50`. Disable future runs with `systemctl --user disable --now ffcp2-update.timer`. To include Moonraker-managed OS packages explicitly, append ` --system` to the service ExecStart line in the installed unit and run `systemctl --user daemon-reload`. System packages may require a manual reboot. Review the installed unit files if the templates change.

## Firmware and recovery

Keep the last working build and the full stock backup off the Pi. Check reconnect and all temperatures after updates. Klipper protocol changes can require a supervised MCU update. Use the [Katapult procedure](KATAPULT.md) from ~/klipper/ffcp2/firmware instead of the extracted artifact root. The first-install SWD image and the later UART application are different files. Use only katapult-uart/klipper.bin through an already installed Katapult. No script on the Pi automatically erases or writes printer flash. If Klipper stops connecting, pause the timer and inspect ~/printer_data/logs/klippy.log before trying to print.

See [KIAUH](https://github.com/dw-0/kiauh), [Moonraker configuration](https://moonraker.readthedocs.io/en/latest/configuration/#update_manager), [update API](https://moonraker.readthedocs.io/en/latest/external_api/update_manager/).
