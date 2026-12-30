# SPDX-License-Identifier: MIT
{ config, lib, pkgs, ... }:
let
  cfg = config.hardware.macbookpro143;
  loader = config.boot.loader;
  probe = pkgs.writeShellApplication {
    name = "mbp143-boot-target";
    runtimeInputs = [ pkgs.efibootmgr pkgs.util-linux pkgs.gawk pkgs.gnugrep pkgs.coreutils ];
    text = ''
      set -- ${lib.escapeShellArg loader.efi.efiSysMountPoint} "$@"
      ${builtins.readFile ../scripts/boot-target.sh}
    '';
  };
in {
  options.hardware.macbookpro143.preferSystemdBootNext = lib.mkEnableOption
    "schedule an existing systemd-boot entry for the next boot on MacBookPro14,3";
  config = lib.mkIf cfg.enable {
    environment.systemPackages = lib.optional loader.systemd-boot.enable probe;
    assertions = [{
      assertion = !cfg.preferSystemdBootNext ||
        (loader.systemd-boot.enable && loader.efi.canTouchEfiVariables);
      message = "preferSystemdBootNext requires systemd-boot and EFI write permission.";
    }];
    systemd.services.mbp143-boot-next = lib.mkIf cfg.preferSystemdBootNext {
      wantedBy = [ "multi-user.target" ];
      after = [ "local-fs.target" ];
      unitConfig.ConditionPathIsDirectory = "/sys/firmware/efi/efivars";
      serviceConfig = {
        Type = "oneshot";
        RemainAfterExit = true;
        ExecStart = "${probe}/bin/mbp143-boot-target schedule";
      };
    };
  };
}
