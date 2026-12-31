# Explicit, reference-only extension of the GEN 8 host.
{ fem }:
{ config, lib, pkgs, ... }:
let
  kp = config.boot.kernelPackages;
  release = kp.kernel.modDirVersion;
  diagnostic = config.hardware.macbookpro143.wifi.vht80Diagnostics;
  report = pkgs.callPackage ./vht80.nix {};
  lab = kp.callPackage ../packages/brcmfmac-btm.nix { inherit fem diagnostic; };
  variant = if diagnostic then "fem-diag" else if fem then "fem" else "btm";
  candidate = pkgs.runCommand "mbp143-brcmfmac-${variant}-${release}" {} ''
    dest="$out/lib/modules/${release}/updates"
    mkdir -p "$dest"
    ${pkgs.binutils}/bin/objcopy --strip-debug ${lab}/lab/brcmfmac.ko brcmfmac.ko
    ${pkgs.xz}/bin/xz --check=crc32 -c brcmfmac.ko > "$dest/brcmfmac.ko.xz"
    test "$(${pkgs.kmod}/bin/modinfo -F vermagic "$dest/brcmfmac.ko.xz")" = \
      "$(${pkgs.kmod}/bin/modinfo -F vermagic ${lab}/lab/brcmfmac.ko)"
  '';
in {
  options.hardware.macbookpro143.wifi.vht80Diagnostics =
    lib.mkEnableOption "BCM43602 read-only VHT80 traces on the FEM profile (Linux 6.18.70)";
  config = {
    assertions = [{
      assertion = release == "6.18.70" && (!diagnostic || fem) &&
        config.hardware.macbookpro143.experimentalAcknowledged &&
        (config.hardware.macbookpro143.touchbar.socwResume ||
         (fem && (config.hardware.macbookpro143.touchId.experimentalSocw or false)));
      message = "BCM43602 qualification requires the acknowledged Linux 6.18.70 host with T1 SOCW.";
    }];
    boot.extraModulePackages = [ candidate ];
    environment.systemPackages = lib.optional diagnostic report;
    systemd.services.mbp143-vht80 = lib.mkIf diagnostic {
      description = "Read BCM43602 firmware channel and regulatory state once";
      serviceConfig = {
        Type = "oneshot";
        ExecStart = "${report}/bin/mbp143-vht80";
        CapabilityBoundingSet = [ "CAP_NET_ADMIN" ];
        RestrictAddressFamilies = [ "AF_NETLINK" "AF_UNIX" "AF_INET" ];
        ProtectSystem = "strict";
        ProtectHome = true;
        NoNewPrivileges = true;
        TimeoutStartSec = 45;
      };
    };
    systemd.timers.mbp143-vht80 = lib.mkIf diagnostic {
      wantedBy = [ "timers.target" ];
      timerConfig = { OnBootSec = "45s"; AccuracySec = "2s"; };
    };
  };
}
