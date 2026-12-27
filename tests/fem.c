/* SPDX-License-Identifier: ISC */
/* Exercise the actual helper with simulated PCI config and ChipCommon. */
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
struct pci_dev { unsigned vendor, device, subsystem_vendor, subsystem_device; };
struct brcmf_core { u32 base; };
struct chip { unsigned chip; };
struct brcmf_pciedev_info { struct pci_dev *pdev; struct chip *ci; };
static struct brcmf_core core = { 1234 };
static bool model = true, present = true, ignore_write;
static int selects, reads, writes, warnings, config_error;
static u32 window = 1234, reg;
#define dmi_match(field, name) (model && !strcmp(name, "MacBookPro14,3"))
#define brcmf_chip_get_core(ci, id) (present ? &core : NULL)
#define brcmf_pcie_select_core(di, id) (++selects)
static int read_window(u32 *out) { *out = window; return config_error; }
#define pci_read_config_dword(p, a, dst) read_window(dst)
#define READCC32(di, field) (++reads, reg)
#define WRITECC32(di, field, v) do { ++writes; if (!ignore_write) reg = (v); } while (0)
#define dev_info(dev, msg) ((void)0)
#define dev_warn(dev, msg) (++warnings)
#include "mbp143-fem.h"

int main(void)
{
	struct pci_dev pci = {0x14e4, 0x43ba, 0x106b, 0x0173};
	struct chip chip = {43602};
	struct brcmf_pciedev_info di = {&pci, &chip};
#define reject(field, value) do { __typeof__(field) saved = field; \
	field = (value); mbp143_restore_fem(&di); field = saved; \
	assert(!selects && !reads && !writes); } while (0)
	reject(model, false);
	reject(pci.vendor, 0);
	reject(pci.device, 1);
	reject(pci.subsystem_vendor, 0);
	reject(pci.subsystem_device, 0x0157);
	reject(pci.subsystem_device, 0x0152);
	reject(di.ci, NULL);
	reject(chip.chip, 1);
	reject(present, false);
	config_error = 1;
	mbp143_restore_fem(&di);
	config_error = 0;
	window++;
	mbp143_restore_fem(&di);
	assert(!reads && !writes && warnings == 3);
	window--;
	reg = UINT32_MAX;
	mbp143_restore_fem(&di);
	assert(!writes && warnings == 4);
	reg = 0xa5a50005;
	mbp143_restore_fem(&di);
	assert(reg == 0xa5a50015 && writes == 1 && warnings == 4);
	mbp143_restore_fem(&di);
	assert(writes == 1);
	ignore_write = true;
	reg = 0;
	mbp143_restore_fem(&di);
	assert(writes == 2 && warnings == 5);
}
