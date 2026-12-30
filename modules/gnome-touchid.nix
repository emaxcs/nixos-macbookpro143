# SPDX-License-Identifier: MIT
{ config, lib, ... }:
let
  pam = config.hardware.macbookpro143.touchId.pam;
  owner = config.hardware.macbookpro143.touchId.enrollmentUser;
  normal = lib.filterAttrs (_: user: user.isNormalUser) config.users.users;
  accounts = lib.attrNames normal;
in {
  imports = [ ./full.nix ./touchid.nix ];
  services.desktopManager.gnome.enable = lib.mkDefault true;
  services.displayManager.gdm.enable = lib.mkDefault true;
  networking.networkmanager.enable = lib.mkDefault true;
  boot.initrd.compressor = lib.mkDefault "xz";
  boot.initrd.compressorArgs = lib.mkDefault [ "--check=crc32" "-7" "-T1" ];
  assertions = [{
    assertion = owner != null && config.services.desktopManager.gnome.enable;
    message = "Full profile requires GNOME and one normal account. Set hardware.macbookpro143.touchId.enrollmentUser explicitly for multiple accounts.";
  }];
  hardware.macbookpro143 = {
    power.suppressOpenLidWake = lib.mkDefault true;
    touchbar.enable = false;
    touchbar.socwResume = false;
    touchId = {
      enable = true;
      bootLab = true;
      gnomeControls = true;
      biometrics = true;
      warmup = lib.mkDefault (pam.sudo || pam.polkit || pam.screenLock);
      enrollmentUser = lib.mkDefault (if builtins.length accounts == 1 then builtins.head accounts else null);
      rendererUsers = lib.optional (owner != null) owner;
      wakeDisplay = true;
      experimentalSocw = true;
      pam = {
        sudo = lib.mkDefault true;
        polkit = lib.mkDefault true;
        screenLock = lib.mkDefault true;
      };
    };
  };
}
