# SPDX-License-Identifier: MIT
# Supply only missing French strings. Preserve all policy decisions byte for byte.
{ pkgs, polkit }:
pkgs.runCommand "mbp143-polkit-exec-fr" {} ''
  file=share/polkit-1/actions/org.freedesktop.policykit.policy
  ${pkgs.python3}/bin/python3 - "${polkit.out}/$file" "$out/$file" <<'PY'
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
src, dst = map(Path, sys.argv[1:])
text = src.read_text()
action = ET.fromstring(text).find("./action[@id='org.freedesktop.policykit.exec']")
if action is None:
    raise ValueError("Missing pkexec policy")
for tag, translation in [
    ("description", "Exécuter un programme en tant qu’autre utilisateur"),
    ("message", "Une authentification est nécessaire pour exécuter un programme en tant qu’autre utilisateur"),
]:
    if any(n.get("{http://www.w3.org/XML/1998/namespace}lang") == "fr" for n in action.findall(tag)):
        continue
    original = f"<{tag}>{action.findtext(tag)}</{tag}>"
    if text.count(original) != 1:
        raise ValueError("Cannot safely locate pkexec text")
    text = text.replace(original, original + f'\n    <{tag} xml:lang="fr">{translation}</{tag}>')
ET.fromstring(text)
dst.parent.mkdir(parents=True)
dst.write_text(text)
PY
''
