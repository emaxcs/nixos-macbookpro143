/* SPDX-License-Identifier: ISC */
#include <assert.h>
#include <stdbool.h>
#include <string.h>

#define WLAN_CATEGORY_WNM 10
#define BRCM_CC_43602_CHIP_ID 43602
#define P2PAPI_BSSCFG_PRIMARY 0
#define NL80211_IFTYPE_STATION 2
#define BRCMF_VIF_STATUS_CONNECTED 0
#define BRCMF_P2P_STATUS_GO_NEG_PHASE 1
#define le16_to_cpu(x) (x)
#define test_bit(bit, p) (*(p) & (1UL << (bit)))
#define dev_is_pci(dev) (dev)
#define dmi_match(field, name) (model && !strcmp(name, "MacBookPro14,3"))
#define ether_addr_equal(a, b) (!memcmp(a, b, 6))
#define is_valid_ether_addr(a) ((a)[0] == 2)

static bool model = true;
struct brcmf_fil_action_frame_le { unsigned len; unsigned char data[5], da[6]; };
struct brcmf_fil_af_params_le {
	struct brcmf_fil_action_frame_le action_frame;
	unsigned char bssid[6];
};
struct brcmf_bus { int chip; bool dev; };
struct brcmf_cfg80211_vif {
	struct { int iftype; } wdev;
	struct { unsigned char bssid[6]; } profile;
	unsigned long sme_state;
};
struct brcmf_if {
	struct brcmf_cfg80211_vif *vif;
	struct driver { struct brcmf_bus *bus_if; } *drvr;
};
struct brcmf_p2p_info {
	struct { struct brcmf_cfg80211_vif *vif; } bss_idx[1];
	bool block_gon_req_tx;
	unsigned long status;
};
#include "mbp143-btm.h"

int main(void)
{
	struct brcmf_bus bus = {43602, true};
	struct driver driver = {&bus};
	struct brcmf_cfg80211_vif vif = { {2}, {{2}}, 1 };
	struct brcmf_if iface = {&vif, &driver};
	struct brcmf_p2p_info p2p = { .bss_idx = {{&vif}} };
	struct brcmf_fil_af_params_le params = {{5, {10, 8}, {2}}, {2}};
#define allowed() mbp143_btm_response(&iface, &p2p, &params)
#define reject(field, value) do { __typeof__(field) saved = field; \
	field = (value); assert(!allowed()); field = saved; } while (0)
	assert(allowed());
	reject(model, false);
	reject(bus.chip, 1);
	reject(bus.dev, false);
	reject(iface.vif, NULL);
	reject(p2p.bss_idx[0].vif, NULL);
	reject(p2p.block_gon_req_tx, true);
	reject(p2p.status, 2);
	reject(vif.wdev.iftype, 3);
	reject(vif.sme_state, 0);
	reject(params.action_frame.len, 4);
	reject(params.action_frame.data[0], 11);
	reject(params.action_frame.data[1], 7);
	reject(params.action_frame.da[1], 1);
	reject(params.bssid[1], 1);
	assert(allowed());
}
