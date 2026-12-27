/* SPDX-License-Identifier: ISC */
/* Called only for outgoing management frames from cfg80211. */
static bool mbp143_btm_response(struct brcmf_if *ifp,
				struct brcmf_p2p_info *p2p,
				const struct brcmf_fil_af_params_le *params)
{
	const struct brcmf_fil_action_frame_le *frame = &params->action_frame;
	const struct brcmf_bus *bus = ifp->drvr->bus_if;
	struct brcmf_cfg80211_vif *vif = ifp->vif;

	/* Category, action, dialog token, status and termination delay. */
	if (le16_to_cpu(frame->len) < 5 ||
	    frame->data[0] != WLAN_CATEGORY_WNM || frame->data[1] != 8)
		return false;

	return bus->chip == BRCM_CC_43602_CHIP_ID && dev_is_pci(bus->dev) &&
	       dmi_match(DMI_PRODUCT_NAME, "MacBookPro14,3") &&
	       vif && vif == p2p->bss_idx[P2PAPI_BSSCFG_PRIMARY].vif &&
	       !p2p->block_gon_req_tx &&
	       !test_bit(BRCMF_P2P_STATUS_GO_NEG_PHASE, &p2p->status) &&
	       vif->wdev.iftype == NL80211_IFTYPE_STATION &&
	       test_bit(BRCMF_VIF_STATUS_CONNECTED, &vif->sme_state) &&
	       is_valid_ether_addr(vif->profile.bssid) &&
	       ether_addr_equal(frame->da, vif->profile.bssid) &&
	       ether_addr_equal(params->bssid, vif->profile.bssid);
}
