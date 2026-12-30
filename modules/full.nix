# Explicit full profile for a new MacBookPro14,3 installation.
{ lib, ... }: {
  imports = [ ../qualification/fem-candidate.nix ];
  hardware.macbookpro143 = {
    enable = true;
    experimentalAcknowledged = true;
    wifi.firmwareSupplicantWorkaround = true;
    audio.enable = true;
    touchbar.enable = lib.mkDefault true;
    touchbar.socwResume = lib.mkDefault true;
    power.alpineRidgeSxfp = true;
    power.nvmeD3coldWorkaround = true;
  };
  boot.loader.systemd-boot.configurationLimit = lib.mkDefault 3;
}
