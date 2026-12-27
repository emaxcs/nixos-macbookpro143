{ lib, stdenv, kernel, kernelModuleMakeFlags, src, gnutar, xz, patch, git, python3, resumeRecovery ? false }:
# Mainline recipes adapted from upstream pre617 and modern installers.
# No DKMS, network, sudo, host uname or writes to /lib/modules.
stdenv.mkDerivation {
  pname = "mbp143-cs8409";
  version = "0.1-1931615-${kernel.version}";
  inherit src;
  patches = lib.optional resumeRecovery ./cs8409-resume.patch;
  patchFlags = [ "-p1" "--fuzz=0" ];
  nativeBuildInputs = kernel.moduleBuildDependencies ++ [ gnutar xz patch git python3 ];
  hardeningDisable = [ "pic" "format" ];
  dontConfigure = true;
  buildPhase = ''
    runHook preBuild
    series="${lib.versions.majorMinor kernel.version}"
    kbuild="${kernel.dev}/lib/modules/${kernel.modDirVersion}/build"
    bash ${../scripts/build-cs8409.sh} "$series" "$kbuild" "${kernel.src}" ${../scripts} \
      ${lib.escapeShellArgs kernelModuleMakeFlags}
    runHook postBuild
  '';
  installPhase = ''
    runHook preInstall
    make -C "${kernel.dev}/lib/modules/${kernel.modDirVersion}/build" \
      M="$PWD/build/hda" ${lib.escapeShellArgs kernelModuleMakeFlags} \
      INSTALL_MOD_PATH="$out" INSTALL_MOD_DIR=updates DEPMOD=true modules_install
    install -Dm644 LICENSE "$out/share/licenses/mbp143-cs8409/LICENSE"
    runHook postInstall
  '';
  meta = {
    description = "Experimental Apple CS8409 codec replacement for audited Linux series";
    homepage = "https://github.com/davidjo/snd_hda_macbookpro";
    license = lib.licenses.gpl2Only;
    platforms = [ "x86_64-linux" ];
  };
}
