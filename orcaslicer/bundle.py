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
    require(len(machines) == 2, "Expected two nozzle variants")
    families = {}
    for name, machine in machines.items():
        size = machine["printer_variant"]
        require(set(machine["nozzle_diameter"]) == {size}, name)
        families.setdefault(machine["printer_model"], set()).add(size)
        for default in [machine["default_print_profile"], *machine["default_filament_profile"]]:
            require(name in presets[default]["compatible_printers"], default)
        require(machine["gcode_flavor"] == "klipper", name)
    require(len(families) == 1 and all(v == {"0.4", "0.6"} for v in families.values()),
            "The printer needs matching 0.4 and 0.6 variants")

    for name, preset in presets.items():
        if preset["type"] == "machine":
            continue
        targets = {name.removeprefix("_local/ffcp2-klipper/") for name in preset["compatible_printers"]}
        require(targets and targets <= machines.keys(), name)
        if preset["type"] == "process":
            require(preset["raft_layers"] == "0", name)
            require(all(machines[t]["printer_variant"] == preset["line_width"] for t in targets), name)
            require(not any(k.startswith(("filament_", "nozzle_temperature")) for k in preset), name)
    # Orca installs these paths only from a named bundle. The keys must exactly
    # match the printer JSON paths and the numbered bed folders in the ZIP.
    manifest = {
        "id": "ffcp2-klipper",
        "name": "Flashforge Creator Pro 2 - Klipper",
        "version": "1.0.0",
        "description": "Primary, Copy and Mirror plate modes with 0.4 and 0.6 mm nozzles",
        "printer_asset": {},
    }
    for kind, label in (("machine", "printer"), ("process", "print"), ("filament", "filament")):
        manifest[label + "_presets"] = [n for n, item in presets.items() if item["type"] == kind]
    for index, (name, machine) in enumerate(machines.items()):
        require(machine["is_imex"] == "1" and machine["imex_tool_layout"] == "front-right", name)
        require(machine["imex_mode_names"] == ["primary", "Copy", "Mirror"], name)
        require(machine["imex_mode_active_tools"] == ["0:P", "0:P,1:C", "0:P,1:M"], name)
        require(machine["printable_area"] == ["15x0", "213x0", "213x148", "15x148"], name)
        key = "machine/" + name + ".json"
        assets = manifest["printer_asset"][key] = {}
        for slot, ext in (("model", ".stl"), ("texture", ".svg")):
            path = f"bed/{index}/{slot}{ext}"
            assets["bed_custom_" + slot] = path
            entries[path] = (ROOT / "bed" / ("FFCP2" + ext)).read_bytes()
    entries["bundle_structure.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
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
    print(f"Verified {len(entries)} entries in {BUNDLE.name}")


if __name__ == "__main__":
    main()
