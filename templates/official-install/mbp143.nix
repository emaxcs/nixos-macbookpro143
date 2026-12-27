{ ... }: {
  hardware.macbookpro143 = {
    enable = true;
    # Enable the candidate only after reviewing the limitations and preserving Apple EFI.
    experimentalAcknowledged = false;
    wifi.firmwareSupplicantWorkaround = false;
    wifi.country = null;
    wifi.nvramFile = null;
    touchbar.enable = false;
    audio.enable = false;
    power.nvmeD3coldWorkaround = false;
  };
}
