{ config, lib, ... }:
let cfg = config.hardware.macbookpro143;
in {
  options.hardware.macbookpro143.power = {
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
    (lib.mkIf cfg.power.s2idle {
      boot.kernelParams = [ "mem_sleep_default=s2idle" ];
    })
  ]);
}
