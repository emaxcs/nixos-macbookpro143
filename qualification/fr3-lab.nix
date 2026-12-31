{ writeShellScriptBin, python3, iw, networkmanager, iproute2, lib, runCommand }:
let
  src = runCommand "mbp143-fr3-source" {} ''
    mkdir "$out"
    cp ${./vht80.py} "$out/vht80.py"
    cp ${./fr3_lab.py} "$out/fr3_lab.py"
  '';
in writeShellScriptBin "mbp143-fr3" ''
  export PATH=${lib.makeBinPath [ iw networkmanager iproute2 ]}
  exec ${python3}/bin/python3 -I -c 'import sys, runpy; sys.path.insert(0, "${src}"); runpy.run_module("fr3_lab", run_name="__main__")' "$@"
''
