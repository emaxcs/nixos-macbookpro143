/* Fault injection for the real probe/remove control flow. */
static int fault, handlers, groups, opened, started;
static struct appletb_device *appletb_dev = &tb;
#define USB_DEVICE_ID_APPLE_TOUCHBAR_BACKLIGHT 9
#define HID_USAGE_APPLE_APP 1
#define appletb_tb_def_fn_mode 0
#define APPLETB_FN_MODE_MAX 1
#define APPLETB_FN_MODE_NORM 0
#define APPLETB_CMD_MODE_UPD 1
#define APPLETB_CMD_DISP_UPD 1
#define appletb_inp_event NULL
#define appletb_inp_connect NULL
#define appletb_inp_disconnect NULL
#define appletb_input_devices NULL
#define appletb_match_internal_device NULL
#define appletb_set_idle_timeout(t,v) ((void)0)
#define appletb_set_dim_timeout(t,v) ((void)0)
#define appletb_update_touchbar(t,v) ((void)0)
#define dev_err(...) ((void)0)
#define dev_dbg(...) ((void)0)
#define hid_set_drvdata(h,t) ((void)0)
#define hid_parse(h) (fault == 1 ? -EIO : 0)
#define hid_hw_start(h,f) (fault == 3 ? -EIO : (++started, 0))
#define hid_hw_open(h) (fault == 4 ? -EIO : (++opened, 0))
#define input_register_handler(h) (fault == 5 ? -EIO : (++handlers, 0))
#define sysfs_create_group(k,g) (fault == 6 ? -EIO : (++groups, 0))
#define sysfs_remove_group(k,g) assert(groups-- == 1)
#define input_unregister_handler(h) assert(handlers-- == 1)
#define hid_hw_close(h) assert(opened-- == 1)
#define hid_hw_stop(h) assert(started-- == 1)
#define usb_put_intf(u) assert((u)->refs-- == 1)
#define hid_hw_power(h,p) ((void)0)
#define cancel_delayed_work_sync(w) ((void)0)

static int appletb_extract_report_and_iface_info(struct appletb_device *t,
		struct hid_device *h, const struct hid_device_id *id)
{
	if (fault == 2)
		return -EIO;
	t->is_t1 = true;
	t->mode_iface.hdev = h;
	t->mode_iface.usb_iface = &usb;
	usb.refs++;
	return 1;
}
