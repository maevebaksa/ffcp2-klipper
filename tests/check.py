"""Offline checks against the actual dictionary and host from this build."""
import json
from pathlib import Path
import struct
import subprocess
import sys
from types import SimpleNamespace

tree, output, target = sys.argv[1:]
tree = Path(tree)
here = Path(__file__).resolve().parent
folder = Path(output) / target
dictionary = folder / 'klipper.dict'
d = json.loads(dictionary.read_text())
cfg = d['config']
assert cfg['MCU'] == 'stm32f407xx'
assert cfg['BUS_PINS_spi3_PC11_PC12_PC10'] == 'PC11,PC12,PC10'
assert 'ads1118_result oid=%c clock=%u channel=%c value=%hi' in d['responses']
if target == 'usb':
    assert cfg['RESERVE_PINS_USB'] == 'PA11,PA12'
    assert 'RESERVE_PINS_serial' not in cfg
else:
    assert cfg['RESERVE_PINS_serial'] == 'PA10,PA9'
    assert cfg['SERIAL_BAUD'] == 250000 and 'RESERVE_PINS_USB' not in cfg
build = (folder / 'build.config').read_text().splitlines()
assert 'CONFIG_STM32_CLOCK_REF_8M=y' in build
offset = 0x8000 if target == 'katapult-uart' else 0
base = 0x08000000 + offset
assert f'CONFIG_STM32_FLASH_START_{offset:04X}=y' in build
assert f'CONFIG_FLASH_APPLICATION_ADDRESS={base:#x}' in build
if offset:
    assert 'CONFIG_HAVE_BOOTLOADER_REQUEST=y' in build
binary = (folder / 'klipper.bin').read_bytes()
sp, reset = struct.unpack_from('<II', binary)
assert 0x20000000 < sp <= 0x20020000 and reset % 2 == 1
assert base <= reset < base + len(binary)
assert len(binary) + offset < 512 * 1024

sys.path.insert(0, str(tree / 'klippy'))
from extras import ads1118 as adc
for temp, mv in [(-50, -1.889), (0, 0), (25, 1.000), (100, 4.096),
                 (200, 8.138), (240, 9.747), (400, 16.397)]:
    assert abs(adc.emf(temp) - mv) < .001, (temp, adc.emf(temp))
    assert abs(adc.degrees(mv) - temp) < .03
errors, samples = [], []
chip = adc.ADS1118.__new__(adc.ADS1118)
chip.mcu = SimpleNamespace(clock32_to_clock64=int, clock_to_print_time=float)
chip.printer = SimpleNamespace(invoke_async_shutdown=errors.append)
chip.internal, chip.cold, chip.channels = [], None, []
for i in [1, 2]:
    sensor = adc.Sensor(chip, SimpleNamespace(get_name=lambda: str(i), error=ValueError))
    sensor.lsb = 256./32768
    sensor.setup_minmax(0., 240.)
    sensor.setup_callback(lambda t, temp, i=i: samples.append((i, t, temp)))
    chip.channels.append(sensor)

def inject(index, value):
    chip.receive(dict(clock=42, channel=index, value=value))

inject(1, 20)
assert len(errors) == 1 and not samples
inject(0, 25 * 128)
inject(1, 914)
inject(2, -50)
assert [x[:2] for x in samples] == [(1, 42.), (2, 42.)]
assert abs(samples[0][2] - 200) < .2 and 14 < samples[1][2] < 16
for index, value in [(1, 1200), (2, -300), (1, 32767), (0, 100*128)]:
    inject(index, value)
assert len(errors) == 5 and len(samples) == 2
profile = 'uart' if offset else target
cmd = [sys.executable, str(tree/'klippy/klippy.py'),
       str(here.parent/'config'/f'{profile}.cfg'), '-i', str(here/'smoke.gcode'),
       '-o', str(folder/'debug.dat'), '-d', str(dictionary)]
run = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                     text=True, timeout=80)
log = run.stdout
(folder/'test.log').write_text(log)
if (run.returncode or any(x in log for x in
        ['ERROR:', 'Traceback', 'Unknown command', 'Move out of range',
         'Shutdown due', 'Unable to parse'])
        or log.count("Activating extruder extruder1") < 3
        or log.count("Extruder 'extruder1' now syncing with 'extruder'") < 3
        or 'Exiting (print time' not in log):
    sys.exit(log)
(folder/'debug.dat').unlink()
print(target, len(binary), "bytes, protocol, thermocouples and IDEX tests passed")
if profile == 'uart':
    cmd[2] = str(here.parent/'config/check-sensors.cfg')
    cmd[4] = '/dev/null'
    run = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, timeout=30)
    if run.returncode or 'ERROR:' in run.stdout or 'Configured MCU' not in run.stdout:
        sys.exit(run.stdout)
    (folder/'debug.dat').unlink()
    print("Sensor-only configuration passed")
