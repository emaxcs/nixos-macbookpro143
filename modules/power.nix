{ config, lib, pkgs, ... }:
let
  cfg = config.hardware.macbookpro143;
  lidHook = pkgs.writeShellApplication {
    name = "mbp143-lid-wake";
    runtimeInputs = [ pkgs.coreutils pkgs.util-linux pkgs.gnugrep ];
    text = builtins.readFile ../scripts/lid-wake.sh;
  };
in {
  options.hardware.macbookpro143.power = {
    suppressOpenLidWake = lib.mkEnableOption "experimental suppression of LID0 wake for S3 entered with the lid open";
    nvmeD3coldWorkaround = lib.mkEnableOption "disable D3cold on Apple NVMe PCI controller only";
    s2idle = lib.mkEnableOption "experimental s2idle preference (not a complete suspend fix)";
  };
  config = lib.mkIf cfg.enable (lib.mkMerge [
    (lib.mkIf cfg.power.nvmeD3coldWorkaround {
      # Match Apple vendor + NVMe class; never use fixed PCI addresses.
      services.udev.extraRules = ''
        ACTION=="add", SUBSYSTEM=="pci", ATTR{vendor}=="0x106b", ATTR{class}=="0x010802", TEST=="d3cold_allowed", ATTR{d3cold_allowed}="0"
      '';
    })
    (lib.mkIf cfg.power.suppressOpenLidWake {
      assertions = [{
        assertion = !cfg.power.s2idle && config.boot.kernelPackages.kernel.modDirVersion == "6.18.70";
        message = "Open-lid wake qualification requires deep sleep on Linux 6.18.70.";
      }];
      systemd.services.systemd-suspend = {
        overrideStrategy = "asDropin";
        serviceConfig = {
          ExecStartPre = lib.mkBefore [ "${lib.getExe lidHook} pre suspend" ];
          # Restore first. A failed restore must not skip the T1 post hook.
          ExecStopPost = lib.mkBefore [ "-${lib.getExe lidHook} post suspend" ];
        };
      };
    })
    (lib.mkIf cfg.power.s2idle {
      boot.kernelParams = [ "mem_sleep_default=s2idle" ];
    })
  ]);
}
