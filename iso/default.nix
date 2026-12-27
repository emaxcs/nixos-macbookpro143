{ candidate ? false }:
{ lib, modulesPath, ... }:
{
  imports = [ (modulesPath + "/installer/cd-dvd/installation-cd-graphical-gnome.nix") ];
  hardware.macbookpro143 = {
    enable = true;
    experimentalAcknowledged = candidate;
    touchbar.enable = candidate;
    audio.enable = candidate;
  };
  # No partitioning, firmware writes, or automated installation.
  services.logind.settings.Login.HandleLidSwitch = "ignore";
  systemd.sleep.settings.Sleep = {
    AllowSuspend = false;
    AllowHibernation = false;
    AllowSuspendThenHibernate = false;
    AllowHybridSleep = false;
  };
  isoImage.edition = lib.mkForce (if candidate then "mbp143-test" else "mbp143-base");
  system.stateVersion = "26.11";
}
