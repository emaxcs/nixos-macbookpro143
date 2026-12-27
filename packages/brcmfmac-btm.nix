{ lib, stdenv, kernel, kernelModuleMakeFlags, gnutar, xz, patch, kmod, fem ? false }:
# Lab artifact only. Deliberately outside lib/modules and all system profiles.
stdenv.mkDerivation {
  pname = if fem then "mbp143-brcmfmac-fem-lab" else "mbp143-brcmfmac-btm-lab";
  version = kernel.version;
  nativeBuildInputs = kernel.moduleBuildDependencies ++ [ gnutar xz patch kmod ];
  hardeningDisable = [ "pic" "format" ];
  dontUnpack = true;
  dontPatchELF = true;
  dontConfigure = true;
  buildPhase = ''
    kbuild="${kernel.dev}/lib/modules/${kernel.modDirVersion}/build"
    cc -Wall -Wextra -Werror -I${./.} ${../tests/btm.c} -o test-btm
    ./test-btm
    ${lib.optionalString fem ''
      cc -Wall -Wextra -Werror -I${./.} ${../tests/fem.c} -o test-fem
      ./test-fem
    ''}
    bash ${../portable/wifi.sh} "$kbuild" "${kernel.src}" ${./.} ${if fem then "fem" else "btm"} \
      ${lib.escapeShellArgs kernelModuleMakeFlags}
    cd brcmfmac
    test "$(modinfo -F vermagic brcmfmac.ko | cut -d' ' -f1)" = "${kernel.modDirVersion}"
  '';
  installPhase = ''
    install -Dm644 brcmfmac.ko "$out/lab/brcmfmac.ko"
  '';
  meta.platforms = [ "x86_64-linux" ];
}
