"""Check the local OrcaSlicer presets and build a deterministic import ZIP."""

import argparse
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
PRESETS = ROOT / "presets"
BUNDLE = ROOT / "FFCP2-Orca-Klipper.zip"
IDS = {"machine": "printer_settings_id", "filament": "filament_settings_id",
       "process": "print_settings_id"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def collect():
    presets = {}
    entries = {}
    for kind, key in IDS.items():
        for path in sorted((PRESETS / kind).glob("*.json")):
            raw = path.read_bytes()
            preset = json.loads(raw)
            name = preset["name"]
            expected = [name] if kind == "filament" else name
            require(name not in presets and name == path.stem, path)
            require(preset["type"] == kind and preset[key] == expected, path)
            require(not preset.get("inherits"), path)
            presets[name] = preset
            entries[path.relative_to(PRESETS).as_posix()] = raw

    machines = {name: p for name, p in presets.items() if p["type"] == "machine"}
    require(len(machines) == 6, "Expected three modes with two nozzle sizes each")
    families = {}
    for name, machine in machines.items():
        size = machine["printer_variant"]
        require(set(machine["nozzle_diameter"]) == {size}, name)
        families.setdefault(machine["printer_model"], set()).add(size)
        for default in [machine["default_print_profile"], *machine["default_filament_profile"]]:
            require(name in presets[default]["compatible_printers"], default)
        require(machine["gcode_flavor"] == "klipper", name)
    require(len(families) == 3 and all(v == {"0.4", "0.6"} for v in families.values()),
            "Each mode needs matching 0.4 and 0.6 variants")

    for name, preset in presets.items():
        if preset["type"] == "machine":
            continue
        targets = set(preset["compatible_printers"])
        require(targets and targets <= machines.keys(), name)
        if preset["type"] == "process":
            require(preset["raft_layers"] == "0", name)
            require(all(machines[t]["printer_variant"] == preset["line_width"] for t in targets), name)
            require(not any(k.startswith(("filament_", "nozzle_temperature")) for k in preset), name)
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the checked-in archive without writing it")
    args = parser.parse_args()
    entries = collect()
    if not args.check:
        with ZipFile(BUNDLE, "w") as archive:
            for name, data in entries.items():
                archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
    with ZipFile(BUNDLE) as archive:
        require(archive.namelist() == list(entries), "Preset list changed. Rebuild the ZIP.")
        for name, data in entries.items():
            require(archive.read(name) == data, f"Rebuild the ZIP for {name}")
    print(f"Verified {len(entries)} presets in {BUNDLE.name}")


if __name__ == "__main__":
    main()
