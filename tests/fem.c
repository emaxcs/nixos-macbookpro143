/* SPDX-License-Identifier: ISC */
/* Exercise the helper extracted from the prepared upstream driver. */
#include <assert.h>
#include <stdint.h>
typedef uint32_t u32;
#define BIT(n) (1U << (n))
#define PCI_VENDOR_ID_APPLE 0x106b
struct pci_dev { unsigned subsystem_vendor, subsystem_device; };
struct brcmf_pciedev_info { struct pci_dev *pdev; };
static unsigned selects, reads, writes;
static u32 reg;
#define brcmf_pcie_select_core(di, id) (++selects)
#define READCC32(di, field) (++reads, reg)
#define WRITECC32(di, field, v) do { ++writes; reg = (v); } while (0)
#define brcmf_dbg(...) ((void)0)
#include "upstream-fem.inc"

int main(void)
{
	struct pci_dev pci = { PCI_VENDOR_ID_APPLE, 0x0152 };
	struct brcmf_pciedev_info di = { &pci };
	const unsigned ids[] = { 0x0157, 0x015a, 0x0173 };

	brcmf_pcie_43602_apple_femctrl(&di);
	pci.subsystem_vendor = 0;
	pci.subsystem_device = 0x0173;
	brcmf_pcie_43602_apple_femctrl(&di);
	assert(!selects && !reads && !writes);
	pci.subsystem_vendor = PCI_VENDOR_ID_APPLE;
	for (unsigned i = 0; i < sizeof(ids) / sizeof(ids[0]); ++i) {
		pci.subsystem_device = ids[i];
		reg = 0xa5000005;
		brcmf_pcie_43602_apple_femctrl(&di);
		assert(reg == 0xa5000015 && writes == i + 1);
		brcmf_pcie_43602_apple_femctrl(&di);
		assert(writes == i + 1);
	}
	assert(selects == 6 && reads == 6);
}
