{ config, lib, pkgs, ... }:
let
  cfg = config.hardware.macbookpro143;
  hook = pkgs.writeShellApplication {
    name = "mbp143-t1-socw";
    runtimeInputs = [ pkgs.coreutils pkgs.util-linux ];
    text = builtins.readFile ../scripts/t1-socw-sleep-hook.sh;
  };
in {
  options.hardware.macbookpro143.touchbar = {
    enable = lib.mkEnableOption "experimental Apple T1 keyboard-mode Touch Bar";
    socwResume = lib.mkEnableOption "MacBookPro14,3 ACPI SOCW calls around S3 suspend/resume";
  };

  config = lib.mkMerge [
    (lib.mkIf (cfg.enable && cfg.touchbar.enable) {
      boot.extraModulePackages = [ cfg.touchbar.package ];
      # Keep the iBridge driver's own ACPI power path disabled. The optional
      # SOCW hook below invokes only the firmware method proven on this model.
      boot.kernelParams = [ "apple_ibridge.skip_acpi_power=1" ];
      boot.kernelModules = [ "apple_ibridge" ];
      services.udev.extraRules = ''
        ACTION=="add", SUBSYSTEM=="usb", ATTR{idVendor}=="05ac", ATTR{idProduct}=="8600", ATTR{bConfigurationValue}="1"
        ACTION=="add", SUBSYSTEM=="usb", ATTR{idVendor}=="05ac", ATTR{idProduct}=="8600", TEST=="power/control", ATTR{power/control}="on"
      '';
    })
    (lib.mkIf (cfg.enable && cfg.touchbar.enable && cfg.touchbar.socwResume) {
      boot.extraModulePackages = [ config.boot.kernelPackages.acpi_call ];
      boot.kernelModules = [ "acpi_call" ];
      # A failed pre must stop suspend. ExecStopPost also runs if sleep aborts.
      systemd.services.systemd-suspend = {
        overrideStrategy = "asDropin";
        serviceConfig = {
          ExecStartPre = [ "${lib.getExe hook} pre suspend" ];
          ExecStopPost = [ "${lib.getExe hook} post suspend" ];
        };
      };
    })
  ];
}
