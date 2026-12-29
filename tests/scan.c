// Exercise the firmware scanner with a simulated ADS1118 and scheduler.
#include <assert.h>
#include <setjmp.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include "command.h"
#include "sched.h"
#undef shutdown
#undef sendf
static jmp_buf trap;
static const char *reason;
static int result, channel, reports;
#define shutdown(s) do {reason = (s); longjmp(trap, 1);} while (0)
#define sendf(fmt,oid,clock,index,value) do {assert((oid)==0 && (clock)>0); \
    channel=(index); result=(value); reports++;} while (0)
#define irq_disable() ((void)0)
#define irq_enable() ((void)0)
#include "ads1118.c"

static struct ads device;
static int bad_echo, input;
static uint16_t requested;
void *oid_alloc(uint8_t id, void *type, uint16_t size) {
    assert(id == 0 && size == sizeof(device));
    memset(&device, 0, size);
    return &device;
}
void *oid_lookup(uint8_t id, void *type) { return &device; }
void *oid_next(uint8_t *n, void *type) { return ++*n ? NULL : &device; }
void sched_del_timer(struct timer *t) {}
void sched_add_timer(struct timer *t) {}
void sched_wake_task(struct task_wake *w) {w->wake=1;}
uint8_t sched_check_wake(struct task_wake *w) {
    int prev = w->wake;
    w->wake=0;
    return prev;
}
struct spidev_s *spidev_oid_lookup(uint8_t oid) {return NULL;}
void spidev_transfer(struct spidev_s *s, uint8_t rx, uint8_t len, uint8_t *msg) {
    assert(rx && len == 4);
    requested=(msg[0]<<8)|msg[1];
    msg[2]=bad_echo ? 0 : msg[0] & 0x7f;
    msg[3]=bad_echo ? 0 : msg[1];
    msg[0]=input>>8;
    msg[1]=input;
}
static void sample(int value) {
    input=value;
    assert(ads_event(&device.timer)==SF_RESCHEDULE);
    ads1118_task();
}
static void start(void) {
    command_query_ads1118((uint32_t[]){0, 1234, 1000});
}
int main(void) {
    command_config_ads1118((uint32_t[]){0,1});
    command_add_ads1118((uint32_t[]){0,0x819b,-1280,10880});
    command_add_ads1118((uint32_t[]){0,0x8f4b,-445,1300});
    command_add_ads1118((uint32_t[]){0,0xbf4b,-445,1300});
    start();
    sample(32767);
    assert(!reports && requested==0x819b);
    sample(3200);
    assert(reports==1 && channel==0 && result==3200 && requested==0x8f4b);
    sample(914);
    assert(reports==2 && channel==1 && result==914 && requested==0xbf4b);
    sample(-50);
    assert(reports==3 && channel==2 && result==-50 && requested==0x819b);
    sample(3200);
    if (!setjmp(trap)) {sample(32767); abort();}
    assert(strstr(reason,"outside limits"));
    start();
    bad_echo=1;
    if (!setjmp(trap)) {sample(0); abort();}
    assert(strstr(reason,"mismatch"));
    start();
    if (!setjmp(trap)) {ads_event(&device.timer); ads_event(&device.timer); abort();}
    assert(strstr(reason,"missed sample"));
    puts("Scanner timing, signed samples, channel order and fault paths passed");
}
