# SPDX-License-Identifier: MIT
{ writeShellScriptBin, python3, iw, networkmanager, iproute2, curl, lib, runCommand }:
let
  src = runCommand "mbp143-vht80-live-source" {} ''
    mkdir "$out"
    cp ${./vht80.py} "$out/vht80.py"
    cp ${./fr3_lab.py} "$out/fr3_lab.py"
    cp ${./vht80_live.py} "$out/vht80_live.py"
  '';
in writeShellScriptBin "mbp143-vht80-live" ''
  export PATH=${lib.makeBinPath [ iw networkmanager iproute2 curl ]}
  exec ${python3}/bin/python3 -I -u -c 'import sys, runpy; sys.path.insert(0, "${src}"); runpy.run_module("vht80_live", run_name="__main__")' "$@"
''
