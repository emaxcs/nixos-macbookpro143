/* SPDX-License-Identifier: ISC */
/*
 * Restore the BCM43602 discrete FEM control mode on MacBookPro14,3.
 *
 * The subsystem ID may be 0x0173 after boot or 0x0157 after a PCI power
 * reset. The DMI guard identifies the physical MacBookPro14,3 in both cases.
 * ChipCommon chipcontrol bit 4 is required for the board's 5 GHz RF path.
 */
static void mbp143_restore_fem(struct brcmf_pciedev_info *di)
{
	const struct pci_dev *pdev = di->pdev;
	u32 value, check;

	if (!di->ci || di->ci->chip != BRCM_CC_43602_CHIP_ID ||
	    pdev->vendor != PCI_VENDOR_ID_BROADCOM ||
	    pdev->device != 0x43ba ||
	    pdev->subsystem_vendor != PCI_VENDOR_ID_APPLE ||
	    (pdev->subsystem_device != 0x0157 &&
	     pdev->subsystem_device != 0x0173) ||
	    !dmi_match(DMI_PRODUCT_NAME, "MacBookPro14,3"))
		return;

	brcmf_pcie_select_core(di, BCMA_CORE_CHIPCOMMON);
	value = READCC32(di, chipcontrol);
	if (value == U32_MAX) {
		dev_warn(&pdev->dev, "mbp143-fem: ChipCommon unavailable\n");
		return;
	}

	if (value & BIT(4))
		return;

	WRITECC32(di, chipcontrol, value | BIT(4));
	check = READCC32(di, chipcontrol);
	if (check == U32_MAX || !(check & BIT(4))) {
		dev_warn(&pdev->dev, "mbp143-fem: FEM control readback failed\n");
		return;
	}

	dev_info(&pdev->dev, "mbp143-fem: discrete FEM control restored\n");
}
