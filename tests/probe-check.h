static void check_rollback(struct hid_device *mode)
{
	for (fault = 1; fault <= 6; fault++) {
		assert(appletb_probe(mode, NULL) == -EIO);
		assert(!tb.log_dev && !tb.mode_iface.hdev && !usb.refs);
		assert(!tb.active && !tb.setup_owned);
		assert(!handlers && !groups && !opened && !started);
	}
	fault = 0;
	assert(!appletb_probe(mode, NULL));
	assert(handlers == 1 && groups == 1 && tb.log_dev == &mode->dev);
	appletb_suspend(mode, (pm_message_t){PM_EVENT_SUSPEND});
	appletb_remove(mode);
	assert(!tb.log_dev && !tb.mode_iface.hdev && !usb.refs);
	assert(!tb.active && !tb.setup_owned && !tb.mode_iface.suspended);
	assert(!handlers && !groups && !opened && !started);
}
