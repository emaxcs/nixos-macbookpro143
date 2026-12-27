# Reference machine only. Keep the GEN 7 audio, T1 and Alpine Ridge options.
{ config, lib, ... }:
{
  hardware.macbookpro143 = {
    touchbar.socwResume = true;
    power.alpineRidgeSxfp = true;
  };
  assertions = [
    { assertion = with config.hardware.macbookpro143;
        enable && experimentalAcknowledged && touchbar.enable && audio.enable &&
        wifi.nvramFile != null && wifi.firmwareSupplicantWorkaround;
      message = "GEN 8 requires the acknowledged GEN 7 reference profile."; }
    { assertion = lib.versions.majorMinor config.boot.kernelPackages.kernel.version == "6.18";
      message = "GEN 8 requires Linux 6.18."; }
  ];
}
