# A hermetic test of the distribution-independent packaging scripts.
{ pkgs, kernelPackages, archives }:
let
  inherit (kernelPackages) kernel kernelModuleMakeFlags;
  vendor = pkgs.rustPlatform.importCargoLock { lockFile = ./Cargo.lock; };
in pkgs.stdenv.mkDerivation {
  name = "t1bridge-portable-check";
  dontUnpack = true;
  dontConfigure = true;
  dontFixup = true;
  hardeningDisable = [ "pic" "format" ];
  nativeBuildInputs = kernel.moduleBuildDependencies ++ (with pkgs; [
    python3 patch kmod cargo rustc pkg-config meson ninja gettext perl glib dbus
  ]);
  buildInputs = with pkgs; [
    systemd libdrm libinput libxkbcommon xz gusb pixman glib cairo libgudev openssl polkit dbus
  ];
  buildPhase = ''
    mkdir cache cargo
    export CARGO_HOME=$PWD/cargo KVER=${kernel.modDirVersion}
    export KDIR=${kernel.dev}/lib/modules/$KVER/build
    cat >cargo/config.toml <<CONFIG
    [source.crates-io]
    replace-with = "vendored"
    [source.vendored]
    directory = "${vendor}"
    CONFIG
    ${pkgs.lib.concatStringsSep "\n" (pkgs.lib.mapAttrsToList (n: a: "ln -s ${a} cache/${n}${pkgs.lib.optionalString (n == "t1bridge") ".tar.gz"}") archives)}
    python3 ${./.}/prepare.py cache work
    patchShebangs work/libfprint/tests work/fprintd/tests
    bash ${./.}/build.sh work staged ${pkgs.lib.escapeShellArgs kernelModuleMakeFlags}
  '';
  installPhase = ''
    test -x staged/usr/bin/fprintd-verify
    test -f staged/usr/lib/systemd/system/fprintd.service
    test -f staged/usr/share/dbus-1/system-services/net.reactivated.Fprint.service
    test -f staged/usr/share/polkit-1/actions/net.reactivated.fprint.device.policy
    test ! -e staged/nix
    test -x staged/usr/lib/t1bridge/t1-touchid-auth
    test "$(find staged/lib/modules -name '*.ko' | wc -l)" = 4
    touch "$out"
  '';
}
