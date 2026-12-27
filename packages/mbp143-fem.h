/* SPDX-License-Identifier: ISC */
/*
 * Apple BCM43602 discrete RF front-end selection. Based on the observation
 * by Hans Nelson in omacom/omarchy-pkgs#5619. No suspend reset on 14,3.
 * Caller selects ARM CR4 immediately afterwards on every path.
 */
static void mbp143_restore_fem(struct brcmf_pciedev_info *di)
{
	struct pci_dev *pdev = di->pdev;
	struct brcmf_core *cc;
	u32 window, value, check;

	if (!di->ci || di->ci->chip != BRCM_CC_43602_CHIP_ID ||
	    pdev->vendor != PCI_VENDOR_ID_BROADCOM || pdev->device != 0x43ba ||
	    pdev->subsystem_vendor != PCI_VENDOR_ID_APPLE ||
	    pdev->subsystem_device != 0x0173 ||
	    !dmi_match(DMI_PRODUCT_NAME, "MacBookPro14,3"))
		return;

	cc = brcmf_chip_get_core(di->ci, BCMA_CORE_CHIPCOMMON);
	if (!cc)
		goto unavailable;
	brcmf_pcie_select_core(di, BCMA_CORE_CHIPCOMMON);
	if (pci_read_config_dword(pdev, BRCMF_PCIE_BAR0_WINDOW, &window) ||
	    window != cc->base)
		goto unavailable;

	value = READCC32(di, chipcontrol);
	if (value == U32_MAX)
		goto unavailable;
	if (value & BIT(4)) {
		dev_info(&pdev->dev, "mbp143-fem: already set\n");
		return;
	}

	WRITECC32(di, chipcontrol, value | BIT(4));
	check = READCC32(di, chipcontrol);
	if (check == U32_MAX || !(check & BIT(4))) {
		dev_warn(&pdev->dev, "mbp143-fem: readback failed\n");
		return;
	}
	dev_info(&pdev->dev, "mbp143-fem: restored\n");
	return;

unavailable:
	dev_warn(&pdev->dev, "mbp143-fem: unavailable, skipped\n");
}
