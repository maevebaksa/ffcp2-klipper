"""Check the local OrcaSlicer presets and build a deterministic import ZIP."""

import argparse
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
PRESETS = ROOT / "presets"
PORTABLE = ROOT / "FFCP2-Orca-Klipper.zip"
WINDOWS = ROOT / "FFCP2-Windows.zip"
WIN_DIR = "C:/Users/Public/FFCP2"
BED = {"bed_custom_texture": "FFCP2-grid-10mm.svg", "bed_custom_model": "FFCP2.stl"}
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
            entries[path.name] = raw

    machines = {name: p for name, p in presets.items() if p["type"] == "machine"}
    require(len(machines) == 2, "Expected two nozzle variants")
    families = {}
    for name, machine in machines.items():
        size = machine["printer_variant"]
        require(set(machine["nozzle_diameter"]) == {size}, name)
        families.setdefault(machine["printer_model"], set()).add(size)
        for default in [machine["default_print_profile"], *machine["default_filament_profile"]]:
            require(name in presets[default]["compatible_printers"], default)
        require(machine["gcode_flavor"] == "klipper", name)
        require(machine["printer_agent"] == "moonraker", name)
    require(len(families) == 1 and all(v == {"0.4", "0.6"} for v in families.values()),
            "The printer needs matching 0.4 and 0.6 variants")

    for name, preset in presets.items():
        if preset["type"] == "machine":
            continue
        targets = set(preset["compatible_printers"])
        require(targets and targets <= machines.keys(), name)
        if preset["type"] == "process":
            require(preset["ooze_prevention"] == "1" and preset["preheat_time"] == "120", name)
            require(preset["standby_temperature_delta"] == "-15", name)
            require(preset["raft_layers"] == "0", name)
            require(all(machines[t]["printer_variant"] == preset["line_width"] for t in targets), name)
            require(not any(k.startswith(("filament_", "nozzle_temperature")) for k in preset), name)
    for name, machine in machines.items():
        require(machine["is_imex"] == "1" and machine["imex_tool_layout"] == "front-right", name)
        require(machine["imex_mode_names"] == ["primary", "Copy", "Mirror"], name)
        require(machine["imex_mode_active_tools"] == ["0:P", "0:P,1:C", "0:P,1:M"], name)
        require(machine["printable_area"] == ["15x0", "213x0", "213x148", "15x148"], name)
        require(all(machine[key] == "" for key in BED), name)
    return entries


def pack(entries):
    # Only preset JSON belongs in an import ZIP. A bundle_structure.json
    # would move these presets to a separate submenu in Orca.
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        for name, data in entries.items():
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
    return stream.getvalue()


def windows_files(entries):
    # Windows users extract to WIN_DIR before importing the inner ZIP.
    configured = entries.copy()
    for name, data in entries.items():
        preset = json.loads(data)
        if preset["type"] == "machine":
            for option, filename in BED.items():
                preset[option] = f"{WIN_DIR}/{filename}"
            configured[name] = (json.dumps(preset, indent=2) + "\n").encode()
    files = {"FFCP2-User-Presets.zip": pack(configured)}
    for filename in BED.values():
        files[filename] = (ROOT / "bed" / filename).read_bytes()
    return files


def verify(source, entries):
    with ZipFile(source) as archive:
        require(archive.namelist() == list(entries), "File list changed. Rebuild the ZIPs.")
        for name, data in entries.items():
            if name.endswith(".zip"):
                with ZipFile(BytesIO(data)) as expected:
                    verify(BytesIO(archive.read(name)), {k: expected.read(k) for k in expected.namelist()})
            else:
                require(archive.read(name) == data, f"Rebuild the ZIPs for {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify both downloads without writing")
    args = parser.parse_args()
    entries = collect()
    for path, files in [(PORTABLE, entries), (WINDOWS, windows_files(entries))]:
        if not args.check:
            path.write_bytes(pack(files))
        verify(path, files)
        print(f"Verified {path.name}")


if __name__ == "__main__":
    main()
