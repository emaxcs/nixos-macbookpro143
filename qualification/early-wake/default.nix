{ lib, stdenv, kernel, kernelModuleMakeFlags, kmod }:
assert kernel.modDirVersion == "6.18.70";
stdenv.mkDerivation {
  pname = "mbp143-wake-diagnostic";
  version = kernel.modDirVersion;
  src = ./.;
  nativeBuildInputs = kernel.moduleBuildDependencies ++ [ kmod ];
  # Keep the verified Kbuild object unchanged. No userspace ELF fixups.
  dontFixup = true;
  hardeningDisable = [ "pic" "format" ];
  buildPhase = ''
    make -C ${kernel.dev}/lib/modules/${kernel.modDirVersion}/build M="$PWD" \
      ${lib.escapeShellArgs kernelModuleMakeFlags} KCFLAGS=-Werror modules
    test "$(modinfo -F name mbp143_wake.ko)" = mbp143_wake
    [[ $(modinfo -F vermagic mbp143_wake.ko) == "${kernel.modDirVersion} "* ]]
  '';
  installPhase = ''
    install -Dm444 mbp143_wake.ko "$out/lab/mbp143_wake.ko"
  '';
}
