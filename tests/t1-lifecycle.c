/* Compile actual driver transitions in userspace. No USB or kernel access. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stddef.h>

struct device { int kobj; };
struct hid_device { int id, product; struct device dev; struct { int usage; } *collection; };
struct hid_device_id { int dummy; };
struct usb_interface { int refs; } usb;
struct appletb_iface_info { struct hid_device *hdev; bool suspended; struct usb_interface *usb_iface; };
struct appletb_device {
	struct device *log_dev;
	int fn_mode, pnd_tb_mode, pnd_tb_disp, tb_autopm_off;
	struct { void *event, *connect, *disconnect, *id_table, *match, *private; const char *name; } inp_handler;
	bool active, setup_owned, is_t1, restore_autopm;
	int last_event_time, cur_tb_mode, cur_tb_disp;
	struct appletb_iface_info mode_iface, disp_iface;
};
static struct appletb_device tb;
static int updates;
typedef struct { int event; } pm_message_t;
#define PM_EVENT_SUSPEND 1
#define PM_EVENT_FREEZE 2
#define APPLETB_CMD_MODE_OFF 0
#define APPLETB_CMD_DISP_OFF 0
#define hid_get_drvdata(h) (&tb)
#define spin_lock_irqsave(l,f) ((f) = 0)
#define spin_unlock_irqrestore(l,f) ((void)(f))
#define cancel_delayed_work(w) ((void)0)
#define flush_delayed_work(w) ((void)0)
#define appletb_set_tb_mode(t,m) ((void)0)
#define appletb_set_tb_disp(t,m) ((void)0)
#define dev_info(...) ((void)0)
#define ktime_get() 42
#define appletb_update_touchbar_no_lock(t,r) (++updates)
#include "probe-stubs.h"
#include "transitions.h"
#include "probe-check.h"

int main(void)
{
	assert(mode_result(1) == 0);
	assert(mode_result(0) == -EIO);
	assert(mode_result(-EPIPE) == -EPIPE);
	struct hid_device mode = {1}, disp = {2}, other = {3};
	check_rollback(&mode);
	tb = (struct appletb_device){0};
	tb.mode_iface.hdev = &mode;
	assert(!appletb_test_and_mark_active(&tb));
	tb.is_t1 = true;
	assert(appletb_test_and_mark_active(&tb));
	appletb_suspend(&mode, (pm_message_t){PM_EVENT_SUSPEND});
	assert(!tb.active && tb.setup_owned);
	assert(!appletb_test_and_mark_active(&tb));
	appletb_resume(&other);
	assert(!updates);
	appletb_resume(&mode);
	appletb_reset_resume(&mode);
	assert(tb.active && updates == 1);
	appletb_suspend(&mode, (pm_message_t){PM_EVENT_FREEZE});
	assert(!appletb_test_and_mark_inactive(&tb, &other));
	assert(appletb_test_and_mark_inactive(&tb, &mode));
	assert(!appletb_test_and_mark_inactive(&tb, &mode));
	appletb_reset_resume(&mode);
	assert(!tb.active && !tb.setup_owned && updates == 1);
	tb.disp_iface.hdev = &disp;
	assert(appletb_test_and_mark_active(&tb));
	appletb_suspend(&disp, (pm_message_t){PM_EVENT_SUSPEND});
	appletb_suspend(&mode, (pm_message_t){PM_EVENT_SUSPEND});
	appletb_resume(&mode);
	assert(!tb.active);
	appletb_reset_resume(&disp);
	assert(tb.active && updates == 2);
	tb.is_t1 = false;
	appletb_resume(&mode);
	assert(updates == 2);
	appletb_reset_resume(&mode);
	assert(updates == 3);
}
