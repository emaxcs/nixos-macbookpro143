# The derivation provides a prepared Kbuild toolchain and pinned offline inputs.
# Makefile, the actual builder, does not call Nix.
{ pkgs, kernelPackages, inputs }:
let
  inherit (kernelPackages) kernel kernelModuleMakeFlags;
in pkgs.stdenv.mkDerivation {
  pname = "mbp143-portable-check";
  version = kernel.version;
  dontUnpack = true;
  dontConfigure = true;
  nativeBuildInputs = kernel.moduleBuildDependencies ++ (with pkgs; [
    git python3 patch xz kmod
  ]);
  hardeningDisable = [ "pic" "format" ];
  buildPhase = ''
    mkdir source
    cp ${../Makefile} source/Makefile
    cp ${../flake.lock} source/flake.lock
    cp -R ${../portable} source/portable
    cp -R ${../packages} source/packages
    cp -R ${../scripts} source/scripts
    cd source
    export KVERSION=${kernel.modDirVersion}
    export KDIR=${kernel.dev}/lib/modules/$KVERSION/build
    export LINUX_SRC=${kernel.src}
    export AUDIO_SRC=${inputs.audio-src}
    export T1_SRC=${inputs.touchbar-src}
    export DRIVERS="audio t1 sxfp wifi"
    make ${pkgs.lib.escapeShellArgs kernelModuleMakeFlags} modules WORKTREE="$PWD/patched"
    grep -Fq "brcmf_pcie_43602_apple_femctrl(devinfo);" patched/brcmfmac/pcie.c
    export DESTDIR="$PWD/stage"
    mkdir stage
    make install
    test "$(find stage -name '*.ko' | wc -l)" = 5
    if make install; then exit 1; fi
    make uninstall
    test -z "$(find stage -name '*.ko')"
  '';
  installPhase = ''
    mkdir "$out"
    cp build/*/*.ko "$out/"
  '';
}
