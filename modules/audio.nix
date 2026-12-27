{ config, lib, ... }:
let cfg = config.hardware.macbookpro143;
in {
  options.hardware.macbookpro143.audio.enable = lib.mkEnableOption "experimental Cirrus CS8409 replacement codec";
  config = lib.mkIf (cfg.enable && cfg.audio.enable) {
    # Use the same module name; verify actual resolution using modinfo after boot.
    boot.extraModulePackages = [ cfg.audio.package ];
    # Do not force a card profile, volume, raw ALSA playback or power parameters.
  };
}
