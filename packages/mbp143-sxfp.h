/* SPDX-License-Identifier: GPL-2.0 */
/*
 * Adapted from Francisco Beltrán Millalén's Thunderbolt SXFP v4 proposal
 * https://lore.kernel.org/r/20261103115104.13845-1-fbeltranmillalen@gmail.com
 * Restricted to the two on-board Alpine Ridge domains of MacBookPro14,3.
 */
#include <linux/acpi.h>
#include <linux/dmi.h>
#include <linux/pci.h>
#include <linux/suspend.h>

#define MBP143_PLUG_CS20 0x14
#define MBP143_FORCE_POWER BIT(26)

struct mbp143_peer {
	struct device *nhi;
	struct pci_dev *xhci;
};

static void mbp143_unlink(void *data)
{
	struct mbp143_peer *peer = data;

	device_link_remove(&peer->xhci->dev, peer->nhi);
	pci_dev_put(peer->xhci);
}

/* Both functions are behind separate downstream ports of the same switch. */
static struct pci_dev *mbp143_switch(struct pci_dev *pdev)
{
	struct pci_dev *port = pci_upstream_bridge(pdev);

	return port ? pci_upstream_bridge(port) : NULL;
}

static struct pci_dev *mbp143_link_xhci(struct tb *tb)
{
	struct device *nhi = tb->dev.parent;
	struct pci_dev *bridge, *xhci = NULL;
	struct mbp143_peer *peer;

	if (!dmi_match(DMI_SYS_VENDOR, "Apple Inc.") ||
	    !dmi_match(DMI_PRODUCT_NAME, "MacBookPro14,3") ||
	    !dev_is_pci(nhi) || to_pci_dev(nhi)->vendor != PCI_VENDOR_ID_INTEL ||
	    to_pci_dev(nhi)->device != 0x15d2 || !ACPI_HANDLE(nhi) ||
	    !acpi_has_method(ACPI_HANDLE(nhi), "SXFP"))
		return NULL;

	bridge = mbp143_switch(to_pci_dev(nhi));
	if (!bridge || bridge->vendor != PCI_VENDOR_ID_INTEL ||
	    bridge->device != PCI_DEVICE_ID_INTEL_ALPINE_RIDGE_4C_BRIDGE ||
	    pci_pcie_type(bridge) != PCI_EXP_TYPE_UPSTREAM)
		return NULL;

	peer = devm_kzalloc(nhi, sizeof(*peer), GFP_KERNEL);
	if (!peer)
		return NULL;

	while ((xhci = pci_get_device(PCI_VENDOR_ID_INTEL, 0x15d4, xhci))) {
		if (xhci->class != PCI_CLASS_SERIAL_USB_XHCI ||
		    mbp143_switch(xhci) != bridge)
			continue;

		/* Order system PM only. No driver detach or runtime PM dependency. */
		if (!device_link_add(&xhci->dev, nhi, DL_FLAG_STATELESS)) {
			pci_dev_put(xhci);
			break;
		}
		peer->xhci = xhci;
		peer->nhi = nhi;
		if (devm_add_action_or_reset(nhi, mbp143_unlink, peer))
			return NULL;
		tb_info(tb, "SXFP: xHCI sleep ordering established\n");
		return xhci;
	}
	tb_warn(tb, "SXFP skipped: no ordered integrated xHCI\n");
	return NULL;
}

/* Called by the software connection manager with the control channel live. */
static void mbp143_sxfp(struct tb *tb, struct pci_dev *xhci)
{
	struct tb_switch *sw = tb->root_switch;
	acpi_handle handle;
	unsigned int offset;
	acpi_status status;
	u32 value;
	int ret;

	if (!xhci || pm_suspend_target_state != PM_SUSPEND_MEM ||
	    !pm_suspend_via_firmware() || !sw || !sw->cap_plug_events)
		return;

	lockdep_assert_held(&tb->lock);
	if (!device_is_registered(&xhci->dev) ||
	    !xhci->dev.power.is_noirq_suspended) {
		tb_warn(tb, "SXFP skipped: xHCI suspend not confirmed\n");
		return;
	}

	handle = ACPI_HANDLE(tb->dev.parent);
	if (!handle || !acpi_has_method(handle, "SXFP"))
		return;

	offset = sw->cap_plug_events + MBP143_PLUG_CS20;
	ret = tb_sw_read(sw, &value, TB_CFG_SWITCH, offset, 1);
	if (ret || value == ~0U)
		goto skip;
	if (value & MBP143_FORCE_POWER) {
		value &= ~MBP143_FORCE_POWER;
		ret = tb_sw_write(sw, &value, TB_CFG_SWITCH, offset, 1);
		if (ret)
			goto skip;
		ret = tb_sw_read(sw, &value, TB_CFG_SWITCH, offset, 1);
		if (ret || (value & MBP143_FORCE_POWER))
			goto skip;
	}

	status = acpi_execute_simple_method(handle, "SXFP", 0);
	if (ACPI_FAILURE(status))
		tb_warn(tb, "SXFP failed: %s\n", acpi_format_exception(status));
	else
		tb_info(tb, "SXFP completed\n");
	return;
skip:
	tb_warn(tb, "SXFP skipped: CS_20 check failed\n");
}
