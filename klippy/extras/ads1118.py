# ADS1118 ADC with support for thermocouples
#
# Copyright (C) 2023 Christoph Nelles <klipper-fw@evilazrael.de>
#
# This file may be distributed under the terms of the GNU GPLv3 license.

# Taken from the "NIST - tables" at
# https://srdata.nist.gov/its90/download/type_k.tab
C_TO_V_COEFFICIENTS_SUB_ZERO = [
    0.0,
    0.394501280250e-1,
    0.236223735980e-4,
    -0.328589067840e-6,
    -0.499048287770e-8,
    -0.675090591730e-10,
    -0.574103274280e-12,
    -0.310888728940e-14,
    -0.104516093650e-16,
    -0.198892668780e-19,
    -0.163226974860e-22,
]

C_TO_V_COEFFICIENTS_ABOVE_ZERO = [
    -0.176004136860e-1,
    0.389212049750e-1,
    0.185587700320e-4,
    -0.994575928740e-7,
    0.318409457190e-9,
    -0.560728448890e-12,
    0.560750590590e-15,
    -0.320207200030e-18,
    0.971511471520e-22,
    -0.121047212750e-25,
]

C_TO_V_EXPONENTIALS = [0.1185976, -0.118343200000e-3, 0.126968600000e3]

import math
from . import bus

# The polynomials use mV. Invert the same curve over the printer's range.
def emf(t):
    coeff, correction = C_TO_V_COEFFICIENTS_SUB_ZERO, 0.
    if t > 0:
        coeff = C_TO_V_COEFFICIENTS_ABOVE_ZERO
        a, b, center = C_TO_V_EXPONENTIALS
        correction = a * math.exp(b * (t - center)**2)
    v = 0.
    for x in reversed(coeff):
        v = v * t + x
    return v + correction


def degrees(mv):
    lo, hi = -100., 500.
    if not emf(lo) <= mv <= emf(hi):
        raise ValueError("type K voltage outside supported range")
    for _ in range(22):
        mid = (lo + hi) * .5
        if emf(mid) < mv:
            lo = mid
        else:
            hi = mid
    return (lo + hi) * .5


def code(cfg, key, default=None):
    try:
        value = int(cfg.get(key, default), 0)
        if 0 <= value <= 7:
            return value
    except (TypeError, ValueError):
        pass
    raise cfg.error("ADS1118 %s must be a code from 0 to 7" % key)


class Sensor:
    def __init__(self, chip, cfg):
        self.chip = chip
        self.name = cfg.get_name()
        self.error = cfg.error

    def setup_minmax(self, low, high):
        self.low, self.high = low, high

    def setup_callback(self, callback):
        self.callback = callback

    def get_report_time_delta(self):
        return self.chip.interval

    def deliver(self, stamp, temp):
        if not self.low <= temp <= self.high:
            raise ValueError("%s outside temperature limits (%.2f C)"
                             % (self.name, temp))
        self.callback(stamp, temp)


class ADS1118:
    def __init__(self, config):
        self.printer = config.get_printer()
        self.error = config.error
        self.interval = config.getfloat("report_time", .300,
                                        minval=.05, maxval=.5)
        self.dr = code(config, "data_rate", "4")
        self.channels, self.internal = [], []
        self.cold = None
        self.spi = bus.MCU_SPI_from_config(config, 1)
        self.mcu = self.spi.get_mcu()
        self.oid = self.mcu.create_oid()
        self.mcu.register_serial_response(
            self.receive, "ads1118_result oid=%c clock=%u channel=%c value=%hi",
            self.oid)
        self.mcu.register_config_callback(self.build)
        heaters = self.printer.load_object(config, "heaters")
        name = config.get_name().split()[1]
        heaters.add_sensor_factory(name, self.add_probe)
        heaters.add_sensor_factory(name + "_temp", self.add_internal)

    def add_probe(self, cfg):
        s = Sensor(self, cfg)
        s.mux = code(cfg, "ads1118_mux")
        s.pga = code(cfg, "ads1118_pga")
        s.dr = code(cfg, "ads1118_dr")
        s.lsb = (6144, 4096, 2048, 1024, 512, 256, 256, 256)[s.pga] / 32768.
        if len(self.channels) >= 4 or any(c.mux == s.mux for c in self.channels):
            raise cfg.error("Excess or duplicate ADS1118 channel")
        self.channels.append(s)
        return s

    def add_internal(self, cfg):
        s = Sensor(self, cfg)
        self.internal.append(s)
        return s

    def build(self):
        slot = self.interval / (len(self.channels) + 1)
        rates = (8, 16, 32, 64, 128, 250, 475, 860)
        for dr in [self.dr] + [s.dr for s in self.channels]:
            if slot < 1.25 / rates[dr] + .002:
                raise self.error("ADS1118 report_time too short for data rate")
        cmd = self.mcu.add_config_cmd
        cmd("config_ads1118 oid=%d spi_oid=%d" % (self.oid, self.spi.get_oid()))
        # SS, single shot, pullup enabled, valid write, reserved bit.
        words = [(0x811b | self.dr << 5, -10 * 128, 85 * 128)]
        for s in self.channels:
            if not -100 <= s.low < s.high <= 500:
                raise s.error("ADS1118 type K limits must be within -100..500 C")
            word = 0x810b | s.mux << 12 | s.pga << 9 | s.dr << 5
            # Coarse independent MCU bounds for any allowed junction temp.
            words.append((word, math.floor((emf(s.low)-emf(85))/s.lsb),
                          math.ceil((emf(s.high)-emf(-10))/s.lsb)))
        for word, low, high in words:
            cmd("add_ads1118 oid=%d config=%d low=%d high=%d"
                % (self.oid, word, low, high))
        cmd("query_ads1118 oid=%d clock=%d rest_ticks=%d"
            % (self.oid, self.mcu.get_query_slot(self.oid),
               self.mcu.seconds_to_clock(slot)), is_init=True)

    def receive(self, params):
        clock = self.mcu.clock32_to_clock64(params['clock'])
        stamp = self.mcu.clock_to_print_time(clock)
        i, raw = params['channel'], params['value']
        try:
            if i == 0:
                self.cold = (raw >> 2) / 32.
                if not -10 <= self.cold <= 85:
                    raise ValueError("invalid reference temperature")
                for s in self.internal:
                    s.deliver(stamp, self.cold)
            else:
                if self.cold is None or i > len(self.channels):
                    raise ValueError("unexpected channel or missing reference")
                s = self.channels[i-1]
                s.deliver(stamp, degrees(raw*s.lsb + emf(self.cold)))
        except ValueError as exc:
            self.printer.invoke_async_shutdown("ADS1118: %s" % exc)


def load_config_prefix(config):
    return ADS1118(config)
