# SPDX-License-Identifier: MIT
{ pkgs }:
let
  path = pkgs.lib.makeBinPath (with pkgs; [ coreutils gawk gnugrep glib.bin wireplumber libcanberra-gtk3 util-linux ]);
in pkgs.runCommand "t1bridge-gnome-controls" {} ''
  mkdir -p "$out/bin" "$out/share/licenses/t1bridge-gnome-controls"
  install -m444 ${./LICENSE} "$out/share/licenses/t1bridge-gnome-controls/LICENSE"
  extension="$out/share/gnome-shell/extensions/t1bridge-osd@t1bridge-ubuntu"
  mkdir -p "$extension"
  cp ${./osd}/* "$extension/"
  {
    echo '#!${pkgs.runtimeShell}'
    echo 'export PATH=${path}'
    tail -n +2 ${./provider}
  } > "$out/bin/t1bridge-gnome-provider"
  chmod 0555 "$out/bin/t1bridge-gnome-provider"
  bash -n "$out/bin/t1bridge-gnome-provider"
  test -x ${pkgs.libcanberra-gtk3}/bin/canberra-gtk-play
''
