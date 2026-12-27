{ lib, stdenv, kernel, kernelModuleMakeFlags, gnutar, xz, patch }:
stdenv.mkDerivation {
  pname = "mbp143-thunderbolt-sxfp";
  version = kernel.version;
  nativeBuildInputs = kernel.moduleBuildDependencies ++ [ gnutar xz patch ];
  hardeningDisable = [ "pic" "format" ];
  dontUnpack = true;
  dontConfigure = true;
  buildPhase = ''
    kbuild="${kernel.dev}/lib/modules/${kernel.modDirVersion}/build"
    bash ${../scripts/build-sxfp.sh} "$kbuild" "${kernel.src}" \
      ${./thunderbolt-sxfp.patch} ${./mbp143-sxfp.h} ${lib.escapeShellArgs kernelModuleMakeFlags}
    cd thunderbolt
  '';
  installPhase = ''
    make -C "$kbuild" M="$PWD" ${lib.escapeShellArgs kernelModuleMakeFlags} \
      CONFIG_USB4_DMA_TEST= CONFIG_USB4_STREAM= INSTALL_MOD_PATH="$out" \
      INSTALL_MOD_DIR=updates DEPMOD=true modules_install
    test "$(find "$out" -type f -name '*.ko*' ! -name '*.cer' | wc -l)" = 1
  '';
  meta = {
    description = "Experimental Alpine Ridge S3 workaround for MacBookPro14,3";
    license = lib.licenses.gpl2Only;
    platforms = [ "x86_64-linux" ];
  };
}
