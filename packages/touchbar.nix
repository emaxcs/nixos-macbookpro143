{ lib, stdenv, kernel, kernelModuleMakeFlags, src }:
stdenv.mkDerivation {
  pname = "mbp143-t1-touchbar";
  version = "0.1-20d65c7-${kernel.version}";
  inherit src;
  patches = [ ./t1-resume.patch ];
  patchFlags = [ "-p1" "--fuzz=0" ];
  sourceRoot = "source/apple-ib-drv";
  nativeBuildInputs = kernel.moduleBuildDependencies;
  hardeningDisable = [ "pic" "format" ];
  dontConfigure = true;
  buildPhase = ''
    runHook preBuild
    make -C "${kernel.dev}/lib/modules/${kernel.modDirVersion}/build" \
      M="$PWD" ${lib.escapeShellArgs kernelModuleMakeFlags} modules
    runHook postBuild
  '';
  installPhase = ''
    runHook preInstall
    make -C "${kernel.dev}/lib/modules/${kernel.modDirVersion}/build" \
      M="$PWD" ${lib.escapeShellArgs kernelModuleMakeFlags} \
      INSTALL_MOD_PATH="$out" INSTALL_MOD_DIR=updates DEPMOD=true modules_install
    install -Dm644 LICENSE "$out/share/licenses/mbp143-t1-touchbar/LICENSE"
    runHook postInstall
  '';
  meta = {
    description = "Experimental Apple iBridge and Touch Bar modules";
    homepage = "https://github.com/AJ-dev-i60/t1-touchbar";
    license = lib.licenses.gpl2Only;
    platforms = [ "x86_64-linux" ];
  };
}
