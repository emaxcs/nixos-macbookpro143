/* Compile the GPIO decision from both patched upstream headers. */
#include <assert.h>
struct cs8409_apple_spec { unsigned boot_gpio_mask, boot_gpio_dir; };
enum { PM_EVENT_ON, PM_EVENT_RESUME, PM_EVENT_RESTORE, PM_EVENT_THAW };
struct hda_codec {
	struct cs8409_apple_spec *spec;
	struct { struct { struct { struct { int event; } power_state; } power; } dev; } core;
};
static unsigned mask, direction, reads;
#define AC_VERB_GET_GPIO_MASK 1
#define AC_VERB_GET_GPIO_DIRECTION 2
#define snd_hda_codec_read(c,n,f,v,p) (reads++, (v) == AC_VERB_GET_GPIO_MASK ? mask : direction)
#define codec_info(...) ((void)0)
#include "gpio.h"

int main(void)
{
	struct cs8409_apple_spec spec = {0};
	struct hda_codec codec = {.spec = &spec};
	codec.core.dev.power.power_state.event = PM_EVENT_RESUME;
	assert(!cs_8409_apple_lost_state(&codec));
	mask = 0x27;
	direction = 0x22;
	cs_8409_apple_save_gpio_state(&codec);
	assert(!cs_8409_apple_lost_state(&codec));
	direction = 0;
	reads = 0;
	codec.core.dev.power.power_state.event = PM_EVENT_ON;
	assert(!cs_8409_apple_lost_state(&codec));
	codec.core.dev.power.power_state.event = PM_EVENT_THAW;
	assert(!cs_8409_apple_lost_state(&codec));
	assert(reads == 0);
	codec.core.dev.power.power_state.event = PM_EVENT_RESTORE;
	assert(cs_8409_apple_lost_state(&codec));
	codec.core.dev.power.power_state.event = PM_EVENT_RESUME;
	assert(cs_8409_apple_lost_state(&codec));
	mask = 0;
	assert(cs_8409_apple_lost_state(&codec));
	direction = ~0U;
	assert(!cs_8409_apple_lost_state(&codec));
	mask = ~0U;
	direction = 0;
	assert(!cs_8409_apple_lost_state(&codec));
	cs_8409_apple_save_gpio_state(&codec);
	mask = 0x27;
	assert(!cs_8409_apple_lost_state(&codec));
}
