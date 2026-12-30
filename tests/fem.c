/* SPDX-License-Identifier: ISC */
/* Exercise the actual FEM helper with simulated PCI config and ChipCommon. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
typedef uint32_t u32;
#define U32_MAX UINT32_MAX
#define BIT(n) (1U << (n))
#define PCI_VENDOR_ID_APPLE 0x106b
#define PCI_VENDOR_ID_BROADCOM 0x14e4
#define BRCM_CC_43602_CHIP_ID 43602
#define BCMA_CORE_CHIPCOMMON 0x800
#define DMI_PRODUCT_NAME 1
struct pci_dev {
	unsigned vendor, device, subsystem_vendor, subsystem_device;
	struct { int unused; } dev;
};
struct chip { unsigned chip; };
struct brcmf_pciedev_info { struct pci_dev *pdev; struct chip *ci; };
static bool model = true, ignore_write;
static int selects, reads, writes, warnings, infos;
static u32 reg;
#define dmi_match(field, name) (model && !strcmp(name, "MacBookPro14,3"))
#define brcmf_pcie_select_core(di, id) (++selects)
#define READCC32(di, field) (++reads, reg)
#define WRITECC32(di, field, v) do { ++writes; if (!ignore_write) reg = (v); } while (0)
#define dev_info(dev, fmt, ...) (++infos)
#define dev_warn(dev, fmt, ...) (++warnings)
#include "mbp143-fem.h"

static void reset_counts(void) { selects = reads = writes = warnings = infos = 0; }

int main(void)
{
	struct pci_dev pci = {0x14e4, 0x43ba, 0x106b, 0x0173, {0}};
	struct chip chip = {43602};
	struct brcmf_pciedev_info di = {&pci, &chip};

	model = false; mbp143_restore_fem(&di); assert(!selects && !writes);
	model = true;
	pci.vendor = 0; mbp143_restore_fem(&di); assert(!selects && !writes);
	pci.vendor = 0x14e4;
	pci.device = 0; mbp143_restore_fem(&di); assert(!selects && !writes);
	pci.device = 0x43ba;
	pci.subsystem_vendor = 0; mbp143_restore_fem(&di); assert(!selects && !writes);
	pci.subsystem_vendor = 0x106b;
	pci.subsystem_device = 0x015a; mbp143_restore_fem(&di); assert(!selects && !writes);
	pci.subsystem_device = 0x0157;
	reg = 0; mbp143_restore_fem(&di);
	assert(selects == 1 && reads == 2 && writes == 1 && (reg & BIT(4)));
	reset_counts();
	reg = 0x10; mbp143_restore_fem(&di);
	assert(selects == 1 && reads == 1 && writes == 0);
	reset_counts();
	reg = U32_MAX; mbp143_restore_fem(&di);
	assert(selects == 1 && reads == 1 && writes == 0 && warnings == 1);
	reset_counts();
	reg = 0; ignore_write = true; mbp143_restore_fem(&di);
	assert(selects == 1 && reads == 2 && writes == 1 && warnings == 1);
}
