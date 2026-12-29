"""Validate both linked images and assemble a first-install SWD binary."""
from pathlib import Path
import struct
import sys

boot, dest = map(Path, sys.argv[1:])
base, offset = 0x08000000, 0x8000
cfg = (dest / "katapult.config").read_text().splitlines()
for item in ("MACH_STM32F407=y", "STM32_SERIAL_USART1=y", "SERIAL_BAUD=250000",
             "STM32_CLOCK_REF_8M=y", "FLASH_APPLICATION_ADDRESS=0x8000000",
             "LAUNCH_APP_ADDRESS=0x8008000", "ENABLE_DOUBLE_RESET=y"):
    assert "CONFIG_" + item in cfg, item
assert "CONFIG_BUILD_DEPLOYER=y" not in cfg
pins = (boot / "out/compile_time_request.txt").read_text().splitlines()
assert "DECL_CONSTANT_STR RESERVE_PINS_serial PA10,PA9" in pins
loader = (boot / "out/katapult.bin").read_bytes()
app = (dest / "klipper.bin").read_bytes()
assert 0 < len(loader) <= offset
assert len(app) + offset <= 512 * 1024

def vectors(data, start):
    sp, entry = struct.unpack_from("<II", data)
    assert sp % 8 == 0 and 0x20000000 < sp <= 0x20020000
    assert entry & 1 and start <= entry < start + len(data)
    return sp, entry

sp, entry = vectors(loader, base)
assert sp <= 0x20020000 - 8  # room for the reboot flag
# Klipper's armcm_reset.c checks the signature just before ResetHandler.
sig = entry - base - 9
assert sig >= 0 and sig % 8 == 0
assert struct.unpack_from("<Q", loader, sig)[0] == 0x21746f6f426e6143
assert b"Request Serial Bootloader!!" in app
vectors(app, base + offset)
image = loader.ljust(offset, b"\xff") + app
assert image[:len(loader)] == loader and image[offset:] == app
assert image[offset:] != (dest.parent / "uart/klipper.bin").read_bytes()
(dest / "first-install-swd.bin").write_bytes(image)
print("Katapult pair passed: %d bytes at %#010x, Klipper %d bytes at %#010x"
      % (len(loader), base, len(app), base+offset))
