# SPDX-License-Identifier: GPL-2.0-or-later
{ pkgs, fprintd }:
pkgs.stdenvNoCC.mkDerivation {
  pname = "mbp143-touchid-manager";
  version = "0.3.3";
  src = ./.;
  installPhase = ''
    mkdir -p "$out/bin" "$out/libexec/touchid" "$out/share/applications"
    cp style.css artwork.py main.py policy.py enrollment.py "$out/libexec/touchid/"
    cp *.desktop "$out/share/applications/"
    install -Dm444 org.mbp143.TouchID.svg "$out/share/icons/hicolor/scalable/apps/org.mbp143.TouchID.svg"
    install -Dm444 ${../../LICENSES/GPL-2.0-or-later.txt} "$out/share/licenses/mbp143-touchid-manager/COPYING"
    install -Dm444 ${../../LICENSE} "$out/share/licenses/mbp143-touchid-manager/NOTICE"
    cat > "$out/bin/mbp143-touchid" <<SCRIPT
    #!${pkgs.runtimeShell}
    export GI_TYPELIB_PATH=${pkgs.lib.makeSearchPath "lib/girepository-1.0" (with pkgs; [ gtk3 librsvg glib.out gobject-introspection at-spi2-core pango.out gdk-pixbuf harfbuzz freetype ])}
    export PYTHONPATH=${pkgs.python3Packages.pygobject3}/${pkgs.python3.sitePackages}:${pkgs.python3Packages.pycairo}/${pkgs.python3.sitePackages}
    export PATH=${fprintd}/bin:\$PATH
    exec ${pkgs.python3}/bin/python3 -sB "$out/libexec/touchid/main.py"
    SCRIPT
    chmod +x "$out/bin/mbp143-touchid"
  '';
  meta.mainProgram = "mbp143-touchid";
  meta.license = pkgs.lib.licenses.gpl2Plus;
}
