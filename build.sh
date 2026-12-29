#!/usr/bin/env bash
# Use a disposable Klipper source directory. No installation or flashing.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
tree=$(cd "${1:?supply Klipper source directory}" && pwd)
out=$(mkdir -p "${2:?supply output directory}" && cd "$2" && pwd)
cd "$tree"
test -f klippy/klippy.py
test -f src/stm32/Kconfig
grep -q '^src-$(CONFIG_WANT_THERMOCOUPLE) += thermocouple.c$' src/Makefile
if ! grep -q '^# FFCP2 ADS1118$' src/Makefile; then
    if [[ -e src/ads1118.c || -e klippy/extras/ads1118.py ]] || grep -qi ads1118 src/Makefile; then
        echo "Existing ADS1118 implementation, review required" >&2
        exit 1
    fi
    cat >> src/Makefile <<'MAKE'

# FFCP2 ADS1118
ifeq ($(CONFIG_MACH_STM32F407),y)
src-$(CONFIG_WANT_THERMOCOUPLE) += ads1118.c
endif
MAKE
fi
cp "$here/driver/ads1118.c" src/
cp "$here/driver/ads1118.py" klippy/extras/
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/board"
touch "$tmp/board/irq.h"
cc -std=gnu11 -O2 -I"$tmp" -Isrc "$here/tests/scan.c" -o "$tmp/scan"
"$tmp/scan"
for target in usb uart; do
    if [[ -f .config ]]; then make distclean; fi
    cat > .config <<'CONFIG'
CONFIG_MACH_STM32=y
CONFIG_MACH_STM32F407=y
CONFIG_LOW_LEVEL_OPTIONS=y
CONFIG_STM32_CLOCK_REF_8M=y
CONFIG_STM32_FLASH_START_0000=y
CONFIG_WANT_THERMOCOUPLE=y
CONFIG
    if [[ $target == usb ]]; then
        echo CONFIG_STM32_USB_PA11_PA12=y >> .config
    else
        echo CONFIG_STM32_SERIAL_USART1=y >> .config
        echo CONFIG_SERIAL_BAUD=250000 >> .config
    fi
    make olddefconfig
    make -j4
    mkdir -p "$out/$target"
    cp out/klipper.{bin,dict,elf} "$out/$target/"
    cp .config "$out/$target/build.config"
    python3 "$here/tests/check.py" "$tree" "$out" "$target"
done
