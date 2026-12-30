// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic only. No ACPI methods, wake policy changes or register writes.
#include <linux/acpi.h>
#include <linux/dmi.h>
#include <linux/module.h>
#include <linux/suspend.h>
#include <linux/utsname.h>
#include <trace/events/power.h>

#define GPE_COUNT 128
static const u32 fixed_bits[] = {
	ACPI_BITREG_POWER_BUTTON_STATUS, ACPI_BITREG_SLEEP_BUTTON_STATUS,
	ACPI_BITREG_RT_CLOCK_STATUS, ACPI_BITREG_PCIEXP_WAKE_STATUS,
	ACPI_BITREG_WAKE_STATUS,
};
static struct {
	bool valid;
	int fixed[ARRAY_SIZE(fixed_bits)];
	acpi_event_status gpe[GPE_COUNT];
	bool failed[GPE_COUNT];
} sample;

/* Single CPU, IRQs off, before Linux clears the GPEs in acpi_suspend_enter().
 * Use the reference machine's I/O-backed ACPICA reads only. Defer reporting.
 */
static void capture(void *unused, const char *action, int val, bool start)
{
	unsigned int i;
	u32 value;

	if (start || val != ACPI_STATE_S3 || strcmp(action, "acpi_suspend"))
		return;
	for (i = 0; i < ARRAY_SIZE(fixed_bits); i++) {
		acpi_status rc = acpi_read_bit_register(fixed_bits[i], &value);

		sample.fixed[i] = ACPI_SUCCESS(rc) ? (int)value : -1;
	}
	for (i = 0; i < GPE_COUNT; i++)
		sample.failed[i] = ACPI_FAILURE(acpi_get_gpe_status(NULL, i,
								  &sample.gpe[i]));
	smp_store_release(&sample.valid, true);
}

static int report(struct notifier_block *nb, unsigned long event, void *unused)
{
	unsigned int i, errors = 0, pending = 0;

	if (event == PM_SUSPEND_PREPARE)
		WRITE_ONCE(sample.valid, false);
	if (event != PM_POST_SUSPEND || !smp_load_acquire(&sample.valid))
		return NOTIFY_DONE;
	pr_info("mbp143-wake: S3 power=%d sleep=%d rtc=%d pcie=%d wak=%d\n",
		sample.fixed[0], sample.fixed[1], sample.fixed[2],
		sample.fixed[3], sample.fixed[4]);
	for (i = 0; i < GPE_COUNT; i++) {
		acpi_event_status flags = sample.gpe[i];

		if (sample.failed[i]) {
			errors++;
			continue;
		}
		if (!(flags & ACPI_EVENT_FLAG_STATUS_SET))
			continue;
		pending++;
		pr_info("mbp143-wake: GPE=%02X enabled=%d wake_mask=%d\n", i,
			!!(flags & ACPI_EVENT_FLAG_ENABLE_SET),
			!!(flags & ACPI_EVENT_FLAG_WAKE_ENABLED));
	}
	pr_info("mbp143-wake: pending=%u unreadable=%u\n", pending, errors);
	WRITE_ONCE(sample.valid, false);
	return NOTIFY_OK;
}

static struct notifier_block observer = { .notifier_call = report };

static int __init wake_init(void)
{
	int rc;

	if (!dmi_match(DMI_PRODUCT_NAME, "MacBookPro14,3") ||
	    !dmi_match(DMI_SYS_VENDOR, "Apple Inc.") ||
	    strcmp(utsname()->release, "6.18.70") || acpi_disabled ||
	    acpi_gbl_FADT.gpe0_block_length != GPE_COUNT / 4 ||
	    acpi_gbl_FADT.gpe1_block_length ||
	    acpi_gbl_FADT.xgpe0_block.space_id != ACPI_ADR_SPACE_SYSTEM_IO ||
	    acpi_gbl_FADT.xpm1a_event_block.space_id != ACPI_ADR_SPACE_SYSTEM_IO ||
	    acpi_gbl_FADT.xpm1b_event_block.address)
		return -ENODEV;
	rc = register_pm_notifier(&observer);
	if (rc)
		return rc;
	rc = register_trace_suspend_resume(capture, NULL);
	if (rc)
		unregister_pm_notifier(&observer);
	return rc;
}

static void __exit wake_exit(void)
{
	unregister_trace_suspend_resume(capture, NULL);
	tracepoint_synchronize_unregister();
	unregister_pm_notifier(&observer);
}
module_init(wake_init);
module_exit(wake_exit);
MODULE_LICENSE("GPL v2");
MODULE_DESCRIPTION("MacBookPro14,3 early ACPI S3 wake status observer");
