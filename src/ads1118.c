// FFCP2 ADS1118 scanner, derived from Christoph Nelles' 2024 driver.
// Copyright (C) 2024 Christoph Nelles <klipper-fw@evilazrael.de>
// SPDX-License-Identifier: GPL-3.0
#include "basecmd.h"
#include "board/irq.h"
#include "command.h"
#include "sched.h"
#include "spicmds.h"

struct channel {
    uint16_t config;
    int16_t lo, hi;
};
struct ads {
    struct timer timer;
    struct spidev_s *spi;
    uint32_t ticks;
    uint8_t count, next, primed, pending;
    struct channel channels[5];
};
static struct task_wake wake;

static uint_fast8_t
ads_event(struct timer *t)
{
    struct ads *a = container_of(t, struct ads, timer);
    if (a->pending)
        shutdown("ADS1118 missed sample");
    a->pending = 1;
    sched_wake_task(&wake);
    t->waketime += a->ticks;
    return SF_RESCHEDULE;
}

void
command_config_ads1118(uint32_t *args)
{
    struct ads *a = oid_alloc(args[0], command_config_ads1118, sizeof(*a));
    a->spi = spidev_oid_lookup(args[1]);
    a->timer.func = ads_event;
}
DECL_COMMAND(command_config_ads1118, "config_ads1118 oid=%c spi_oid=%c");

void
command_add_ads1118(uint32_t *args)
{
    struct ads *a = oid_lookup(args[0], command_config_ads1118);
    if (a->count >= ARRAY_SIZE(a->channels) || a->ticks)
        shutdown("Invalid ADS1118 configuration");
    struct channel *c = &a->channels[a->count++];
    c->config = args[1];
    c->lo = args[2];
    c->hi = args[3];
    if (c->lo >= c->hi || (c->config & 0x810f) != 0x810b)
        shutdown("Invalid ADS1118 limits or mode");
}
DECL_COMMAND(command_add_ads1118,
             "add_ads1118 oid=%c config=%hu low=%hi high=%hi");

void
command_query_ads1118(uint32_t *args)
{
    struct ads *a = oid_lookup(args[0], command_config_ads1118);
    sched_del_timer(&a->timer);
    a->pending = a->primed = a->next = 0;
    a->ticks = args[2];
    if (!a->ticks)
        return;
    if (!a->count)
        shutdown("No ADS1118 channels");
    a->timer.waketime = args[1];
    sched_add_timer(&a->timer);
}
DECL_COMMAND(command_query_ads1118,
             "query_ads1118 oid=%c clock=%u rest_ticks=%u");

void
ads1118_task(void)
{
    if (!sched_check_wake(&wake))
        return;
    uint8_t oid;
    struct ads *a;
    foreach_oid(oid, a, command_config_ads1118) {
        if (!a->pending)
            continue;
        irq_disable();
        uint32_t clock = a->timer.waketime - a->ticks;
        a->pending = 0;
        irq_enable();
        // Start the next single shot while retrieving the preceding result.
        uint8_t n = a->next;
        uint16_t cfg = a->channels[n].config;
        uint8_t msg[4] = {cfg >> 8, cfg, 0, 0};
        spidev_transfer(a->spi, 1, sizeof(msg), msg);
        uint16_t echo = (msg[2] << 8) | msg[3];
        // SS is write-only. Ignore NOP and reserved bits on read.
        if ((echo ^ cfg) & 0x7ff8)
            shutdown("ADS1118 SPI configuration mismatch");
        a->next = (n + 1 == a->count) ? 0 : n + 1;
        if (!a->primed) {
            a->primed = 1;
            continue;
        }
        uint8_t prev = n ? n - 1 : a->count - 1;
        struct channel *c = &a->channels[prev];
        int16_t raw = (msg[0] << 8) | msg[1];
        if (raw < c->lo || raw > c->hi)
            shutdown("ADS1118 sample outside limits");
        sendf("ads1118_result oid=%c clock=%u channel=%c value=%hi",
              oid, clock, prev, raw);
    }
}
DECL_TASK(ads1118_task);
