# SPDX-License-Identifier: MIT
# Private GEN 11 flake layout only. Supply an immutable store path, never copy host files here.
{ project, reference, stage, rendererUsers ? [] }:
let
  lib = project.inputs.nixpkgs.lib;
  base = (builtins.getFlake ("path:" + toString reference)).nixosConfigurations.macbookpro143.config;
  wifi = builtins.filter (drv: lib.hasPrefix "mbp143-brcmfmac-fem-" drv.name) base.boot.extraModulePackages;
  probe = stage == "probe";
in
assert builtins.elem stage [ "probe" "display" "biometric" ];
assert base.boot.kernelPackages.kernel.modDirVersion == "6.18.70";
assert base.hardware.macbookpro143.touchbar.socwResume;
assert base.hardware.macbookpro143.power.alpineRidgeSxfp;
assert base.hardware.macbookpro143.power.suppressOpenLidWake;
assert builtins.length wifi == 1;
project.inputs.nixpkgs.lib.nixosSystem {
  system = "x86_64-linux";
  modules = [
    (reference + "/configuration.nix") (reference + "/mbp143.nix")
    project.nixosModules.base project.nixosModules.touchid
    {
      # Reuse the exact FEM derivation. The historical qualification module requires HID.
      boot.extraModulePackages = wifi;
      nix.settings.experimental-features = [ "nix-command" "flakes" ];
      # Limit boot entries only. Never remove Nix profiles or run garbage collection.
      boot.loader.systemd-boot.configurationLimit = lib.mkForce 3;
      # Keep the entire Intel microcode archive. Only compress the main cpio.
      boot.initrd.compressor = lib.mkForce "xz";
      boot.initrd.compressorArgs = lib.mkForce [ "--check=crc32" "-7" "-T1" ];
      hardware.macbookpro143 = {
        power.suppressOpenLidWake = true;
        power.alpineRidgeSxfp = true;
        touchbar.enable = lib.mkForce probe;
        touchbar.socwResume = probe;
        touchId = {
          enable = true;
          bootLab = !probe;
          gnomeControls = !probe;
          biometrics = stage == "biometric";
          rendererUsers = lib.optionals (!probe) rendererUsers;
        };
      };
    }
  ];
}
