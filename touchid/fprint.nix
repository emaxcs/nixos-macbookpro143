{ pkgs, source, archives }:
let
  arch = "${source}/packaging/arch";
  flags = [ "-p1" "--forward" "--fuzz=0" ];
  libfprint = pkgs.libfprint.overrideAttrs (old: {
    pname = "libfprint-t1bridge-lab";
    src = archives.libfprint;
    patchFlags = flags;
    patches = [
      "${arch}/libfprint-t1bridge/0001-Add-T1Bridge-fingerprint-driver.patch"
      "${arch}/libfprint-t1bridge/0002-Use-relative-test-helper-path.patch"
    ];
    mesonFlags = builtins.filter (s: s != "-Ddrivers=all") old.mesonFlags ++ [
      "-Ddrivers=t1bridge" "-Dinstalled-tests=false"
    ];
    doCheck = true;
    checkPhase = ''
      runHook preCheck
      meson test --no-rebuild --print-errorlogs t1bridge-protocol
      runHook postCheck
    '';
    doInstallCheck = false;
  });
  pamClient = pkgs.fprintd.overrideAttrs (old: {
    pname = "fprintd-t1-generic-prompt";
    src = archives.fprintd;
    patches = (old.patches or []) ++ [ ./pam-generic-prompt.patch ./pam-polkit-locale.patch ];
    patchFlags = flags;
  });
  fprintd = (pkgs.fprintd.override { inherit libfprint; }).overrideAttrs (old: {
    pname = "fprintd-t1bridge-lab";
    src = archives.fprintd;
    patchFlags = flags;
    patches = [
      "${arch}/fprintd-t1bridge/0001-Honor-driver-native-duplicate-detection.patch"
      "${arch}/fprintd-t1bridge/0002-Fix-tests-for-current-GLib.patch"
    ];
    mesonFlags = old.mesonFlags ++ [ "-Dpam=false" ];
    doCheck = false;
    postInstall = (old.postInstall or "") + ''
      test ! -e "$out/lib/security/pam_fprintd.so"
      test -x "$out/bin/fprintd-enroll"
      # Only systemd activation enforces the lab approval condition.
      service="$out/share/dbus-1/system-services/net.reactivated.Fprint.service"
      grep -qx SystemdService=fprintd.service "$service"
      sed -i 's|^Exec=.*|Exec=${pkgs.coreutils}/bin/false|' "$service"
    '';
  });
in { touchid-pam = pamClient; touchid-libfprint = libfprint; touchid-fprintd = fprintd; }
