# SPDX-License-Identifier: GPL-2.0-or-later
"""Widget checks only. No bus, sensor or authentication attempts."""
from unittest.mock import patch
from main import Window, Gtk
from policy import FINGERS

with patch.object(Window, "start"):
    window = Window()
for count in range(4):
    window.finish(set(FINGERS[:count]), "")
    assert window.actions["enroll"].get_sensitive() == (count < 3)
    assert not window.actions["delete"].get_sensitive()
    if count:
        window.buttons[FINGERS[0]].clicked()
        assert window.key == FINGERS[0]
        assert window.actions["delete"].get_sensitive()
        assert window.actions["verify"].get_sensitive()
        assert not window.actions["enroll"].get_sensitive()
        with patch.object(Gtk.MessageDialog, "run", return_value=Gtk.ResponseType.CANCEL):
            window.start(None, "delete")
            assert not window.busy
        window.buttons["right-index-finger"].clicked()
window.finish(None, "")
assert all(not window.actions[x].get_sensitive() for x in ("verify", "delete", "enroll"))
assert window.actions["list"].get_sensitive()
print("GTK controls OK")

from enrollment import french
assert french({"LANG": "fr_FR.UTF-8"})
assert french({"LANG": "fr_FR.UTF-8", "LC_ALL": "C.UTF-8"})
assert french({"LANG": "en_US.UTF-8", "LANGUAGE": "fr:en"})
assert not french({"LANG": "fr_FR.UTF-8", "LC_ALL": "C"})
assert not french({"LANG": "fr_FR.UTF-8", "LC_MESSAGES": "en_GB.UTF-8"})
window.enrolling = True
window.update_stage("start", 0, 5)
assert window.progress.get_fraction() == 0
for n in range(1, 5):
    window.update_stage("enroll-stage-passed", n, 5)
    assert window.progress.get_fraction() == n / 5
    assert window.emblem.fraction == n / 5
    window.update_stage("enroll-retry-scan", n, 5)
    assert window.progress.get_fraction() == n / 5
    assert window.emblem.fraction == n / 5
window.cancel()
window.update_stage("enroll-stage-passed", 5, 5)
assert window.progress.get_fraction() == .8
window.finish(None, "cancel")
assert not window.progress.get_visible()
print("Locale and progress OK")
assert window.actions["enroll"].get_label() == ("Inscrire" if french() else "Enroll")
assert window.stop.get_label() == ("Annuler l’inscription" if french() else "Cancel enrollment")
assert window.get_title() == ("Gestion de Touch ID" if french() else "Touch ID Manager")
print("UI language:", "fr" if french() else "en")
assert window.emblem.fraction == 0
window.finish({"right-index-finger"}, "")
assert window.emblem.fraction == 1
window.buttons["left-index-finger"].clicked()
assert window.emblem.fraction == 0
assert not window.progress.get_visible()
assert window.actions["enroll"].get_visible()
assert not window.actions["delete"].get_visible()
from artwork import svg
from pathlib import Path
assert Path(__file__).with_name("org.mbp143.TouchID.svg").read_text().strip() == svg(1, 128, icon=True)

from tempfile import TemporaryDirectory
from main import access_label, tr
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "login").write_text("auth sufficient /lib/security/pam_unix.so\n")
    assert access_label("login", "absent", root) == tr("mot de passe Unix", "Unix password")
    gdm = root / "gdm-password"
    gdm.write_text("auth substack login # NixOS\n")
    assert access_label(gdm.name, "unknown", root) == tr("délègue à login", "delegates to login")
    gdm.write_text("auth substack login\nauth include other\n")
    assert access_label(gdm.name, "unknown", root) == tr("à examiner", "review needed")
