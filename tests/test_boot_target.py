import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class BootTarget(unittest.TestCase):
    def test_selection(self):
        guid = "11111111-2222-3333-4444-555555555555"
        line = f"Boot00DB* Linux\tHD(3,GPT,{guid},0x800,0x10000)/\\EFI\\systemd\\systemd-bootx64.efi"
        script = Path("scripts/boot-target.sh").read_text()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            image = root / "EFI/systemd/systemd-bootx64.efi"
            image.parent.mkdir(parents=True)
            image.write_bytes(b"fixture")
            script = script.replace("/sys/firmware/efi/efivars", tmp).replace(
                "/sys/class/dmi/id/product_name", str(root / "model"))
            (root / "model").write_text("MacBookPro14,3")
            mock = """
findmnt() { if [[ $4 == FSTYPE ]]; then echo vfat; else echo "$GUID"; fi; }
efibootmgr() {
  if (($#)); then echo "$*" > ./called ; return; fi
  echo "$LIST"
  if [[ -f ./called ]]; then echo 'BootNext: 00DB'; fi
}
"""
            for entries, expected in [
                (line, True), (line.replace(guid, "other"), False),
                (line + "\n" + line.replace("00DB", "1234"), False),
                (line + "\nBootNext: 0020", False), (line.replace("*", " "), False),
                ("Boot0080* Linux\tVenHw(x)/nixos", False),
            ]:
                call = root / "called"
                call.unlink(missing_ok=True)
                subprocess.run(["bash", "-c", mock + script, "test", tmp, "schedule"],
                               env=dict(os.environ, GUID=guid, LIST="BootOrder: 0080\n" + entries),
                               cwd=root, check=True, capture_output=True)
                self.assertEqual(call.read_text().strip() if call.exists() else None,
                                 "-q -n 00DB" if expected else None)
