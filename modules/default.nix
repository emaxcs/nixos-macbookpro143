{ makePackages }:
{ config, lib, pkgs, ... }:
let
  cfg = config.hardware.macbookpro143;
  drivers = makePackages config.boot.kernelPackages;
  kernel = config.boot.kernelPackages.kernel;
  experimental = cfg.power.suppressOpenLidWake || cfg.power.alpineRidgeSxfp || cfg.touchbar.enable ||
    cfg.touchbar.socwResume || cfg.audio.enable ||
    cfg.wifi.firmwareSupplicantWorkaround || cfg.wifi.country != null ||
    cfg.wifi.nvramFile != null || cfg.power.nvmeD3coldWorkaround || cfg.power.s2idle;
in {
  imports = [ ./boot-target.nix ./touchbar.nix ./audio.nix ./wifi.nix ./power.nix ];
  options.hardware.macbookpro143 = {
    enable = lib.mkEnableOption "MacBookPro14,3 hardware profile";
    power.alpineRidgeSxfp = lib.mkEnableOption "experimental Alpine Ridge S3 power sequencing (MacBookPro14,3 only)";
    experimentalAcknowledged = lib.mkEnableOption "explicit acceptance of unvalidated hardware workarounds";
    touchbar.package = lib.mkOption {
      type = lib.types.package;
      default = drivers.touchbar;
      description = "T1 module built for the selected kernel.";
    };
    audio.package = lib.mkOption {
      type = lib.types.package;
      default = drivers.cs8409.override { resumeRecovery = true; };
      description = "CS8409 replacement module built for the selected kernel.";
    };
  };
  config = lib.mkIf cfg.enable {
    boot.extraModulePackages = lib.optional cfg.power.alpineRidgeSxfp drivers.thunderbolt-sxfp;
    assertions = [
      { assertion = !cfg.power.alpineRidgeSxfp ||
          (lib.versions.majorMinor kernel.version == "6.18" && !cfg.power.s2idle);
        message = "Alpine Ridge SXFP is an isolated Linux 6.18 deep-sleep experiment."; }
      { assertion = !cfg.touchbar.socwResume ||
          (cfg.touchbar.enable && !cfg.power.s2idle && lib.versions.majorMinor kernel.version == "6.18");
        message = "T1 SOCW resume requires Touch Bar enabled, deep sleep and Linux 6.18."; }
      { assertion = pkgs.stdenv.hostPlatform.system == "x86_64-linux";
        message = "MacBookPro14,3 is x86_64 Linux only."; }
      { assertion = !experimental || cfg.experimentalAcknowledged;
        message = "Explicitly acknowledge experimental MacBookPro14,3 features first."; }
      { assertion = !cfg.wifi.firmwareSupplicantWorkaround ||
          builtins.elem (lib.versions.majorMinor kernel.version) [ "6.12" "6.18" "7.3" "7.4" ];
        message = "Wi-Fi FWSUP workaround requires an audited kernel series."; }
      { assertion = !(cfg.audio.enable || cfg.touchbar.enable) ||
          builtins.elem (lib.versions.majorMinor kernel.version) [ "6.12" "6.18" ];
        message = "Module activation candidates only target Linux 6.12 or 6.18; newer kernels are build-only until hardware qualification."; }
    ];
    boot.kernelPackages = lib.mkDefault pkgs.linuxPackages;
    boot.initrd.kernelModules = [ "applespi" "spi_pxa2xx_platform" "intel_lpss_pci" ];
    boot.kernelModules = [ "applesmc" ];
    hardware.enableRedistributableFirmware = lib.mkDefault true;
    hardware.cpu.intel.updateMicrocode = lib.mkDefault true;
    services.libinput.enable = lib.mkDefault true;
    # Native graphics and Bluetooth; retain desktop/session choices.
    hardware.graphics.enable = lib.mkDefault true;
    hardware.bluetooth.enable = lib.mkDefault true;
    environment.systemPackages = [
      pkgs.pciutils pkgs.usbutils pkgs.kmod
      (pkgs.writeShellApplication {
        name = "mbp143-health";
        runtimeInputs = [ pkgs.coreutils pkgs.gnugrep pkgs.kmod ];
        text = builtins.readFile ../scripts/health.sh;
      })
    ];
  };
}
