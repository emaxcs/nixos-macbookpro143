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
    grep -qx CONFIG_BRCMFMAC=m "$kbuild/.config"
    grep -qx CONFIG_BRCMFMAC_PCIE=y "$kbuild/.config"
    tar -xf "${kernel.src}" --strip-components=6 --wildcards \
      '*/drivers/net/wireless/broadcom/brcm80211/*'
    cd brcmfmac
    cp ${./mbp143-btm.h} mbp143-btm.h
    cc -Wall -Wextra -Werror -I. ${../tests/btm.c} -o test-btm
    ./test-btm
    patch --batch --forward --fuzz=0 -p1 < ${./brcmfmac-btm.patch}
    ${lib.optionalString fem ''
      cp ${./mbp143-fem.h} mbp143-fem.h
      cc -Wall -Wextra -Werror -I. ${../tests/fem.c} -o test-fem
      ./test-fem
      patch --batch --forward --fuzz=0 -p1 < ${./brcmfmac-fem.patch}
    ''}
    make -C "$kbuild" M="$PWD" ${lib.escapeShellArgs kernelModuleMakeFlags} KCFLAGS=-Werror modules
    test "$(modinfo -F name brcmfmac.ko)" = brcmfmac
    test "$(modinfo -F vermagic brcmfmac.ko | cut -d' ' -f1)" = "${kernel.modDirVersion}"
    grep -aq 'MacBookPro14,3' brcmfmac.ko
    ${lib.optionalString fem "grep -aq 'mbp143-fem: restored' brcmfmac.ko"}
  '';
  installPhase = ''
    install -Dm644 brcmfmac.ko "$out/lab/brcmfmac.ko"
  '';
  meta.platforms = [ "x86_64-linux" ];
}
