# Explicit, reference-only extension of the GEN 8 host.
{ fem }:
{ config, pkgs, ... }:
let
  kp = config.boot.kernelPackages;
  release = kp.kernel.modDirVersion;
  lab = kp.callPackage ../packages/brcmfmac-btm.nix { inherit fem; };
  variant = if fem then "fem" else "btm";
  candidate = pkgs.runCommand "mbp143-brcmfmac-${variant}-${release}" {} ''
    dest="$out/lib/modules/${release}/updates"
    mkdir -p "$dest"
    ${pkgs.binutils}/bin/objcopy --strip-debug ${lab}/lab/brcmfmac.ko brcmfmac.ko
    ${pkgs.xz}/bin/xz --check=crc32 -c brcmfmac.ko > "$dest/brcmfmac.ko.xz"
    test "$(${pkgs.kmod}/bin/modinfo -F vermagic "$dest/brcmfmac.ko.xz")" = \
      "$(${pkgs.kmod}/bin/modinfo -F vermagic ${lab}/lab/brcmfmac.ko)"
  '';
in {
  assertions = [{
    assertion = release == "6.18.70" &&
      config.hardware.macbookpro143.experimentalAcknowledged &&
      (config.hardware.macbookpro143.touchbar.socwResume ||
       (fem && (config.hardware.macbookpro143.touchId.experimentalSocw or false)));
    message = "BCM43602 qualification requires the acknowledged Linux 6.18.70 host with T1 SOCW.";
  }];
  boot.extraModulePackages = [ candidate ];
}
