{ kernel, kernelModuleMakeFlags, stdenv, lib, kmod, source, display ? false, wakeDisplay ? false, packaged ? false }:
stdenv.mkDerivation {
  pname = if display then "t1-display-lab" else "t1-usb-lab";
  version = kernel.modDirVersion;
  src = source;
  patches = [ ./usb-lab.patch ] ++ lib.optional (display && wakeDisplay) ./display-wake.patch;
  patchFlags = [ "-p1" "--forward" "--fuzz=0" ];
  nativeBuildInputs = kernel.moduleBuildDependencies ++ [ kmod ];
  hardeningDisable = [ "pic" "format" ];
  dontConfigure = true;
  dontFixup = !packaged;
  buildPhase = ''
    ${lib.optionalString (display && wakeDisplay) "make -C kernel/appletbdrm-t1 test"}
    kdir=${kernel.dev}/lib/modules/${kernel.modDirVersion}/build
    for component in ${if display then "appletbdrm-t1 uvcvideo-t1" else "t1-cfgsel apple-t1-ncm"}; do
      make -C "$kdir" M="$PWD/kernel/$component" ${lib.escapeShellArgs kernelModuleMakeFlags} modules
      for ko in kernel/"$component"/*.ko; do
        [[ $(modinfo -F vermagic "$ko") == "${kernel.modDirVersion} "* ]]
        install -Dm444 "$ko" "$out/lab/$(basename "$ko")"
      done
    done
    test "$(find "$out/lab" -name '*.ko' | wc -l)" = 2
    if [ -e "$out/lab/t1_cfgsel.ko" ]; then
      if modinfo -F alias "$out/lab/t1_cfgsel.ko" | grep -iE "p1281|p8600"; then exit 1; fi
      if nm "$out/lab/t1_cfgsel.ko" | grep -E 'recovery|misc_register'; then exit 1; fi
    fi
  '';
  installPhase = if !packaged then "true" else ''
    runHook preInstall
    for component in ${if display then "appletbdrm-t1 uvcvideo-t1" else "t1-cfgsel apple-t1-ncm"}; do
      make -C "$kdir" M="$PWD/kernel/$component" ${lib.escapeShellArgs kernelModuleMakeFlags} \
        INSTALL_MOD_PATH="$out" INSTALL_MOD_DIR=updates DEPMOD=true modules_install
    done
    rm -r "$out/lab"
    runHook postInstall
  '';
  meta.license = lib.licenses.gpl2Only;
}
