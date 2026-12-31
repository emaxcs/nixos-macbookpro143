{ writeShellScriptBin, python3, iw }:
writeShellScriptBin "mbp143-vht80" ''
  exec ${python3}/bin/python3 -I ${./vht80.py} ${iw}/bin/iw "$@"
''
