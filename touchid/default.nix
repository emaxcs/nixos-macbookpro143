{ pkgs, kernelPackages ? pkgs.linuxPackages }:
let
  inherit (pkgs) lib;
  pins = builtins.fromJSON (builtins.readFile ./sources.json);
  archives = lib.mapAttrs (name: pin:
    if name == "t1bridge" then pkgs.fetchurl {
      name = "t1bridge.tar.gz";
      inherit (pin) sha256;
      url = "https://codeload.github.com/standardagents/t1bridge/tar.gz/${pin.rev}";
    } else pkgs.fetchzip {
      name = "${name}-${pin.rev}";
      hash = pin.narHash;
      url = "https://gitlab.freedesktop.org/libfprint/${name}/-/archive/${pin.rev}/${name}-${pin.rev}.tar.gz";
    }) pins;
  source = pkgs.runCommand "t1bridge-source-${pins.t1bridge.rev}" {} ''
    mkdir "$out"
    tar -xzf ${archives.t1bridge} -C "$out" --strip-components=1
    cmp ${./Cargo.lock} "$out/Cargo.lock"
  '';
in (import ./fprint.nix { inherit pkgs source archives; }) // {
  touchid-source = source;
  touchid-manager = import ./manager { inherit pkgs; fprintd = (import ./fprint.nix { inherit pkgs source archives; }).touchid-fprintd; };
  touchid-gnome = import ./gnome { inherit pkgs; };
  touchid-portable = import ./portable.nix { inherit pkgs kernelPackages archives; };
  touchid-usb = kernelPackages.callPackage ./modules.nix { inherit source; };
  touchid-display = kernelPackages.callPackage ./modules.nix { inherit source; display = true; };
  touchid-probe = pkgs.writeShellScriptBin "mbp143-touchid-probe" ''
    exec ${pkgs.python3}/bin/python3 ${./probe.py}
  '';
  touchid-import = pkgs.rustPlatform.buildRustPackage {
    pname = "t1-local-backup-import";
    version = "0.1.12";
    src = source;
    cargoLock.lockFile = ./Cargo.lock;
    postPatch = ''
      bash ${./offline-import.sh} "$PWD" ${./import-backup.rs}
    '';
    nativeBuildInputs = [ pkgs.pkg-config ];
    buildInputs = with pkgs; [ systemd xz ];
    cargoBuildFlags = [ "-p" "t1-import" "--bin" "t1-import-backup" ];
    doCheck = false;
    postInstall = ''
      mkdir -p "$out/libexec"
      mv "$out/bin/t1-import-backup" "$out/libexec/"
      rmdir "$out/bin"
      # Reject any recovery dependency in the offline binary.
      if readelf -d "$out/libexec/t1-import-backup" | grep -E 'lib(curl|archive|crypto)\.'; then
        exit 1
      fi
    '';
    meta.license = lib.licenses.mit;
  };
  touchid-tools = pkgs.rustPlatform.buildRustPackage {
    pname = "t1bridge-lab";
    version = "0.1.12";
    src = source;
    postPatch = ''
      patch -p1 --fuzz=0 < ${./greeter-layout.patch}
      bash ${./apply-locale.sh} "$PWD" ${./fr}
      substituteInPlace crates/t1-daemons/src/keybag_relay.rs \
        --replace-fail /usr/bin/sleep ${pkgs.coreutils}/bin/sleep \
        --replace-fail /usr/bin/systemctl ${pkgs.systemd}/bin/systemctl
    '';
    cargoLock.lockFile = ./Cargo.lock;
    buildInputs = [ pkgs.systemd pkgs.libdrm pkgs.libinput pkgs.libxkbcommon ];
    nativeBuildInputs = [ pkgs.pkg-config ];
    cargoBuildFlags = [
      "-p" "t1-daemons" "-p" "t1-touchbar" "-p" "t1-touchbar-hw"
      "--features" "t1-daemons/auth-broker-service,t1-daemons/keybag-relay-service,t1-touchbar-hw/service"
    ];
    cargoTestFlags = [ "-p" "t1-daemons" "-p" "t1-touchbar" "--lib" "--features" "auth-broker-service,keybag-relay-service" ];
    postInstall = ''
      mkdir -p "$out/libexec/t1bridge" "$out/share/licenses/t1bridge"
      for bin in t1-ncm-ready t1-xart-storage t1-keybag-relay t1-touchid-auth t1-touchbar t1-touchbar-hw; do
        mv "$out/bin/$bin" "$out/libexec/t1bridge/"
      done
      rm -rf "$out/bin"
      cp LICENSE THIRD_PARTY_NOTICES.md "$out/share/licenses/t1bridge/"
    '';
    meta.license = lib.licenses.mit;
  };
}
