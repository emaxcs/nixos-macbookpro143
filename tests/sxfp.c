/* Compile the same helpers as Kbuild. No ACPI, PCI or USB operations. */
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>

typedef unsigned u32;
typedef int acpi_status;
struct device {
	struct device *parent;
	struct { bool is_noirq_suspended; } power;
};
typedef struct device *acpi_handle;
struct pci_dev {
	struct device dev;
	int vendor, device, class;
	struct pci_dev *upstream;
};
struct tb_switch { unsigned cap_plug_events; };
struct tb { struct device dev; struct tb_switch *root_switch; };

static bool model = true, method = true, firmware = true, linked = true;
static int pm_suspend_target_state = 3, writes, reads, calls, fail_read;
static bool fail_write, stuck;
static u32 reg;
static struct pci_dev candidates[2];
static void (*cleanup)(void *);
static void *cleanup_data;

#define PCI_VENDOR_ID_INTEL 0x8086
#define PCI_DEVICE_ID_INTEL_ALPINE_RIDGE_4C_BRIDGE 0x1578
#define PCI_CLASS_SERIAL_USB_XHCI 0x0c0330
#define PCI_EXP_TYPE_UPSTREAM 5
#define PM_SUSPEND_MEM 3
#define BIT(n) (1U << (n))
#define dmi_match(f,s) model
#define dev_is_pci(d) true
#define to_pci_dev(d) ((struct pci_dev *)(d))
#define ACPI_HANDLE(d) (d)
#define acpi_has_method(h,n) (method && !strcmp(n, "SXFP"))
#define pci_upstream_bridge(d) ((d)->upstream)
#define pci_pcie_type(d) PCI_EXP_TYPE_UPSTREAM
#define devm_kzalloc(d,s,f) (&storage)
#define pci_dev_put(d) ((void)(d))
#define device_link_add(c,s,f) linked
#define device_link_remove(c,s) ((void)(s))
#define devm_add_action_or_reset(d,f,p) (cleanup = (f), cleanup_data = (p), 0)
#define tb_info(...) ((void)0)
#define tb_warn(...) ((void)0)
#define pm_suspend_via_firmware() firmware
#define device_is_registered(d) true
#define lockdep_assert_held(l) ((void)0)
#define ACPI_FAILURE(s) ((s) != 0)
#define TB_CFG_SWITCH 0
static struct mbp143_peer storage;

static struct pci_dev *pci_get_device(int vendor, int id, struct pci_dev *prev)
{
	assert(vendor == 0x8086 && id == 0x15d4);
	return !prev ? candidates : prev == candidates ? candidates + 1 : NULL;
}
static int tb_sw_read(struct tb_switch *sw, u32 *val, int space, unsigned off, int len)
{
	assert(off == sw->cap_plug_events + 0x14 && len == 1);
	*val = reg;
	return ++reads == fail_read ? -1 : 0;
}
static int tb_sw_write(struct tb_switch *sw, u32 *val, int space, unsigned off, int len)
{
	assert(off == sw->cap_plug_events + 0x14 && len == 1);
	assert(*val == (reg & ~BIT(26)));
	writes++;
	if (!fail_write && !stuck)
		reg = *val;
	return fail_write ? -1 : 0;
}
static int acpi_execute_simple_method(acpi_handle h, const char *name, int v)
{
	assert(h && !strcmp(name, "SXFP") && v == 0 && !(reg & BIT(26)));
	calls++;
	return 0;
}
#include "sxfp.h"

int main(void)
{
	struct pci_dev bridge = {.vendor = 0x8086, .device = 0x1578};
	struct pci_dev port = {.upstream = &bridge}, peer = {.upstream = &bridge};
	struct pci_dev nhi = {.vendor = 0x8086, .device = 0x15d2, .upstream = &port};
	struct tb_switch sw = {4};
	struct tb tb = {.dev.parent = &nhi.dev, .root_switch = &sw};
	struct pci_dev *x = candidates + 1;
	candidates[0].class = x->class = PCI_CLASS_SERIAL_USB_XHCI;
	x->upstream = &peer;
	model = false;
	assert(!mbp143_link_xhci(&tb));
	model = true;
	method = false;
	assert(!mbp143_link_xhci(&tb));
	method = true;
	linked = false;
	assert(!mbp143_link_xhci(&tb));
	linked = true;
	assert(mbp143_link_xhci(&tb) == x);
	mbp143_sxfp(&tb, NULL);
	mbp143_sxfp(&tb, x);
	x->dev.power.is_noirq_suspended = true;
	for (pm_suspend_target_state = 0; pm_suspend_target_state < 3; pm_suspend_target_state++)
		mbp143_sxfp(&tb, x);
	firmware = false;
	mbp143_sxfp(&tb, x);
	firmware = true;
	assert(!reads && !writes && !calls);
	reg = ~0U;
	mbp143_sxfp(&tb, x);
	reg = BIT(26) | 7;
	fail_read = reads + 1;
	mbp143_sxfp(&tb, x);
	assert(!writes && !calls);
	fail_write = true;
	mbp143_sxfp(&tb, x);
	fail_write = false;
	stuck = true;
	mbp143_sxfp(&tb, x);
	stuck = false;
	fail_read = reads + 2;
	mbp143_sxfp(&tb, x);
	assert(writes == 3 && !calls);
	reg = BIT(26) | 7;
	mbp143_sxfp(&tb, x);
	assert(calls == 1 && writes == 4 && reg == 7);
	mbp143_sxfp(&tb, x);
	assert(calls == 2 && writes == 4);
	cleanup(cleanup_data);
}
