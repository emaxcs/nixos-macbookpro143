# SPDX-License-Identifier: GPL-2.0-or-later
import json
from enrollment import enroll, french
import os
import subprocess
import threading
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gio, GLib, Gtk, Gdk
from policy import FINGERS, SERVICES, state

from artwork import Emblem
from pathlib import Path

FR = french()

def styled(widget, name):
    widget.get_style_context().add_class(name)
    return widget

def tr(fr, en):
    return fr if FR else en

NAMES = dict(zip(FINGERS, [f"{digit} {side}" for side in ("gauche", "droit")
                            for digit in ("Pouce", "Index", "Majeur", "Annulaire", "Auriculaire")]))
BUS = "net.reactivated.Fprint"


def call(bus, path, interface, method, arg=None):
    params = GLib.Variant("(s)", (arg,)) if arg is not None else None
    return bus.call_sync(BUS, path, BUS + "." + interface, method, params,
                         None, Gio.DBusCallFlags.NONE, 45000, None).unpack()


def device(delete=None):
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
    path, = call(bus, "/net/reactivated/Fprint/Manager", "Manager", "GetDefaultDevice")
    def invoke(method, arg=None):
        return call(bus, path, "Device", method, arg)
    if delete is not None:
        if delete not in FINGERS:
            raise ValueError()
        invoke("Claim", "")
        try:
            invoke("DeleteEnrolledFinger", delete)
        finally:
            invoke("Release")
    try:
        fingers, = invoke("ListEnrolledFingers", "")
    except GLib.Error as err:
        if Gio.DBusError.get_remote_error(err) != BUS + ".Error.NoEnrolledPrints":
            raise
        fingers = []
    if not set(fingers).issubset(FINGERS):
        raise ValueError()
    return set(fingers)


def access_label(name, current, root=Path("/etc/pam.d")):
    """Describe the observed password path without changing the PAM draft."""
    labels = {"direct": tr("module biométrique présent", "fingerprint module present"),
              "absent": tr("aucune règle biométrique directe", "no direct fingerprint rule"),
              "unknown": tr("à examiner", "review needed"),
              "missing": tr("service absent", "service missing")}
    if name not in ("login", "gdm-password") or current not in ("absent", "unknown"):
        return labels[current]
    try:
        lines = (root / name).read_text().splitlines()
    except (OSError, UnicodeError):
        return labels[current]
    rules = [line.partition("#")[0].split() for line in lines]
    auth = [r for r in rules if r and r[0] in ("auth", "-auth", "@include")]
    if name == "gdm-password" and auth == [["auth", "substack", "login"]]:
        return tr("délègue à login", "delegates to login")
    if name == "login" and current == "absent" and any(
            len(r) >= 3 and Path(r[2]).name == "pam_unix.so" for r in auth):
        return tr("mot de passe Unix", "Unix password")
    return labels[current]


class Window(Gtk.Window):
    def __init__(self):
        super().__init__(title=tr("Gestion de Touch ID", "Touch ID Manager"))
        self.set_default_size(710, 595)
        css = Gtk.CssProvider()
        css.load_from_path(str(Path(__file__).with_name("style.css")))
        Gtk.StyleContext.add_provider_for_screen(self.get_screen(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        styled(self, "touchid")
        self.busy = False
        self.fingers = None
        self.connect("delete-event", lambda *_: self.busy)
        self.connect("destroy", Gtk.main_quit)
        tabs = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE)
        header = Gtk.HeaderBar(show_close_button=True, title=self.get_title())
        header.set_custom_title(Gtk.StackSwitcher(stack=tabs))
        self.set_titlebar(header)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll.add(tabs)
        self.add(scroll)
        body = Gtk.Box(spacing=16, margin=20)
        tabs.add_titled(body, "prints", tr("Empreintes", "Fingerprints"))
        card = styled(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True), "card")
        body.add(card)
        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=22,
                        valign=Gtk.Align.CENTER)
        card.pack_start(panel, True, True, 0)
        self.emblem = Emblem()
        panel.add(self.emblem)
        self.heading = styled(Gtk.Label(), "title")
        panel.add(self.heading)
        self.status = Gtk.Label(wrap=True, justify=Gtk.Justification.CENTER,
                                max_width_chars=36, lines=4)
        self.status.set_size_request(295, 52)
        panel.add(self.status)
        self.progress = Gtk.ProgressBar(show_text=True)
        self.progress.connect("notify::fraction", lambda bar, _: self.emblem.show_fraction(bar.get_fraction()))
        self.stop = Gtk.Button(label=tr("Annuler l’inscription", "Cancel enrollment"))
        self.stop.connect("clicked", self.cancel)
        for widget in (self.progress, self.stop):
            widget.set_no_show_all(True)
            panel.add(widget)
        self.cancelled = threading.Event()
        self.suspended = False
        self.enrolling = False
        try:
            self.sleep_bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
            self.sleep_bus.signal_subscribe("org.freedesktop.login1",
                "org.freedesktop.login1.Manager", "PrepareForSleep",
                "/org/freedesktop/login1", None, Gio.DBusSignalFlags.NONE, self.sleep)
        except GLib.Error:
            pass
        side = styled(Gtk.Box(orientation=Gtk.Orientation.VERTICAL), "card")
        body.add(side)
        self.grid = Gtk.Grid(row_spacing=3, margin=12)
        self.grid.set_size_request(212, -1)
        side.add(self.grid)
        self.buttons = {}
        self.labels = {}
        self.marks = {}
        for i, key in enumerate(FINGERS):
            y = i + i // 5
            if i % 5 == 0:
                title = tr("Main gauche", "Left hand") if not i else tr("Main droite", "Right hand")
                self.grid.attach(styled(Gtk.Label(label=title, xalign=0), "hand"), 0, y, 1, 1)
            b = styled(Gtk.ToggleButton(hexpand=True), "choice")
            b.connect("clicked", self.select, key)
            line = Gtk.Box(spacing=8)
            self.labels[key] = Gtk.Label(xalign=0, hexpand=True)
            self.marks[key] = Gtk.Image.new_from_icon_name("object-select-symbolic", Gtk.IconSize.MENU)
            line.add(self.labels[key])
            line.add(self.marks[key])
            b.add(line)
            self.buttons[key] = b
            self.grid.attach(b, 0, y + 1, 1, 1)
        self.count = styled(Gtk.Label(margin=8), "sub")
        side.pack_end(self.count, False, False, 6)
        self.key = "right-index-finger"
        self.actions = {}
        row = Gtk.Box(spacing=8, halign=Gtk.Align.CENTER)
        panel.add(row)
        for action, label in (("list", tr("Actualiser", "Refresh")),
                              ("enroll", tr("Inscrire", "Enroll")),
                              ("verify", tr("Vérifier", "Verify")),
                              ("delete", tr("Supprimer", "Delete"))):
            b = Gtk.Button(label=label)
            b.connect("clicked", self.start, action)
            if action == "list":
                b.set_image(Gtk.Image.new_from_icon_name("view-refresh-symbolic", Gtk.IconSize.BUTTON))
                b.set_label("")
                b.set_always_show_image(True)
                b.set_tooltip_text(label)
                b.get_accessible().set_name(label)
            else:
                styled(b, "action")
                styled(b, "remove" if action == "delete" else "suggested-action")
                b.set_no_show_all(True)
            row.add(b)
            self.actions[action] = b
        policy = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=26)
        tabs.add_titled(policy, "policy", tr("Accès PAM", "PAM access"))
        policy.add(styled(Gtk.Label(xalign=0, label=tr("Authentification", "Authentication")), "title"))
        policy.add(Gtk.Label(xalign=0, wrap=True, max_width_chars=65, label=tr(
            "Les cases préparent un brouillon. Elles ne changent pas les accès du système.",
            "Checkboxes edit a draft. They do not change system access.")))
        self.options = {}
        roles = {
            "sudo": tr("Commandes administrateur", "Administrator commands"),
            "polkit-1": tr("Autorisations du bureau", "Desktop permissions"),
            "login": tr("Connexion en console", "Console sign-in"),
            "gdm-password": tr("Mot de passe GNOME", "GNOME password"),
            "gdm-fingerprint": tr("Empreinte GNOME", "GNOME fingerprint"),
        }
        for name in SERVICES:
            current = state(name)
            item = Gtk.CheckButton()
            row = Gtk.Box(spacing=10)
            row.add(Gtk.Label(label=roles.get(name, name), xalign=0, hexpand=True))
            if name in roles:
                row.add(styled(Gtk.Label(label=name), "sub"))
            detail = access_label(name, current)
            row.add(Gtk.Label(label=detail, xalign=1))
            item.add(row)
            item.get_accessible().set_name(f"{roles.get(name, name)} {name} {detail}")
            item.set_active(current == "direct")
            item.set_sensitive(current not in ("missing", "unknown"))
            policy.add(item)
            self.options[name] = item
        policy.add(Gtk.Label(xalign=0, wrap=True, max_width_chars=65, label=tr(
            "Profil GNOME - mot de passe à la connexion. Après verrouillage ou veille, utilisez le mot de passe ou Touch ID. Les cases concernent uniquement les empreintes.",
            "GNOME profile - sign in with a password. After locking or sleep, use your password or Touch ID. Checkboxes refer only to fingerprints.")))
        copy = Gtk.Button(label=tr("Copier le projet de politique (JSON)", "Copy policy draft (JSON)"))
        copy.connect("clicked", self.copy)
        policy.add(copy)
        self.show_all()
        self.start(None, "list")

    def copy(self, *_):
        draft = {name: item.get_active() for name, item in self.options.items()
                 if item.get_sensitive()}
        Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(
            json.dumps({"requestedFingerprint": draft}, indent=2), -1)

    def select(self, button, key):
        if not self.busy and button.get_active():
            if key != self.key:
                self.progress.hide()
                self.status.set_text(tr("Empreinte inscrite", "Enrolled") if key in (self.fingers or set())
                    else tr("Choisissez un doigt inscrit à supprimer pour libérer une place.", "Delete an enrolled finger to free a slot.")
                    if len(self.fingers or ()) >= 3 else tr("Prêt pour l’inscription", "Ready to enroll"))
            self.key = key
            self.render()
        elif key == self.key and not button.get_active():
            button.set_active(True)

    def render(self):
        known = self.fingers is not None
        fingers = self.fingers or set()
        for key, button in self.buttons.items():
            label = NAMES[key] if FR else key.replace("-", " ").title()
            self.labels[key].set_text(label.split()[0] if FR else label.split(" ", 1)[1])
            self.marks[key].set_visible(key in fingers)
            button.get_accessible().set_name(label + (tr(", inscrit", ", enrolled") if key in fingers else ""))
            button.set_active(key == self.key)
        self.heading.set_text(NAMES[self.key] if FR else self.key.replace("-", " ").title())
        self.count.set_text(tr("Empreintes", "Fingerprints") + (f"   {len(fingers)} / 3" if known else "   -"))
        if not self.busy:
            self.emblem.show_fraction(float(self.key in fingers))
        self.grid.set_sensitive(known and not self.busy)
        for action, button in self.actions.items():
            allowed = action == "list" or (known and (
                (self.key not in fingers and len(fingers) < 3)
                if action == "enroll" else self.key in fingers))
            button.set_visible(not self.enrolling and (action == "list" or
                (action == "enroll") == (self.key not in fingers)))
            button.set_sensitive(not self.busy and allowed)

    def start(self, _, action):
        if self.busy:
            return
        key = self.key
        if action == "delete":
            dialog = Gtk.MessageDialog(transient_for=self, modal=True,
                message_type=Gtk.MessageType.WARNING, buttons=Gtk.ButtonsType.NONE,
                text=tr(f"Supprimer uniquement cette empreinte ({NAMES[key]}) ?",
                        f"Delete only this fingerprint ({key.replace('-', ' ')})?"))
            dialog.add_button(tr("Annuler", "Cancel"), Gtk.ResponseType.CANCEL)
            dialog.add_button(tr("Supprimer", "Delete"), Gtk.ResponseType.OK)
            dialog.set_default_response(Gtk.ResponseType.CANCEL)
            ok = dialog.run() == Gtk.ResponseType.OK
            dialog.destroy()
            if not ok:
                return
        self.busy = True
        self.enrolling = action == "enroll"
        self.suspended = False
        self.cancelled.clear()
        self.stop.set_visible(self.enrolling)
        self.progress.set_visible(self.enrolling)
        self.progress.set_fraction(0)
        if self.enrolling:
            self.emblem.show_fraction(0)
        self.progress.set_text(tr("Autorisation…", "Authorizing…"))
        self.render()
        self.status.set_text(tr("Posez puis relevez le doigt à chaque demande.",
                                "Touch and lift your finger at each prompt.")
                             if action in ("verify", "enroll") else tr("Lecture…", "Reading…"))
        if self.enrolling:
            self.status.set_text(tr("Validez la demande de sécurité, puis attendez le signal.",
                                    "Approve the security prompt, then wait for the signal."))
        threading.Thread(target=self.worker, args=(action, key), daemon=True).start()

    def cancel(self, *_):
        self.cancelled.set()
        self.status.set_text(tr("Annulation en cours…", "Cancelling…"))

    def sleep(self, _bus, _sender, _path, _iface, _name, args):
        if self.enrolling and args.unpack()[0]:
            self.suspended = True
            self.cancel()

    def update_stage(self, code, count, total):
        if not self.enrolling or self.cancelled.is_set():
            return
        if total > 0:
            self.progress.set_fraction(min(count / total, .99))
            self.progress.set_text(tr(f"Étape {min(count + 1, total)} sur {total}",
                                      f"Step {min(count + 1, total)} of {total}"))
        else:
            self.progress.pulse()
            self.progress.set_text(tr(f"Passages validés : {count}", f"Accepted scans: {count}"))
        hint = {
            "start": tr("Posez le doigt sans enfoncer le bouton.", "Rest your finger without pressing the button."),
            "enroll-stage-passed": tr("Relevez le doigt puis reposez-le légèrement décalé, sans appuyer.",
                                      "Lift and touch again at a slightly different angle. Do not press."),
            "enroll-finger-not-centered": tr("Recentrez le doigt.", "Center your finger."),
            "enroll-remove-and-retry": tr("Relevez le doigt puis reposez-le.", "Lift and touch again."),
            "enroll-too-fast": tr("Gardez le doigt posé plus longtemps.", "Hold your finger longer."),
        }
        self.status.set_text(hint.get(code, tr("Relevez le doigt et réessayez sans appuyer.",
                                              "Lift and retry without pressing.")))

    def worker(self, action, key):
        try:
            message = ""
            if action == "enroll":
                result = enroll(key, lambda *args: GLib.idle_add(self.update_stage, *args), self.cancelled)
                message = {
                    "enroll-duplicate": tr("Ce doigt est déjà inscrit.", "Finger already enrolled."),
                    "enroll-data-full": tr("Mémoire du lecteur pleine.", "Reader storage full."),
                    "cancelled": tr("Inscription annulée.", "Enrollment cancelled."),
                    "enroll-disconnected": tr("Lecteur déconnecté.", "Reader disconnected."),
                }.get(result, tr("Inscription interrompue. Vérifiez la liste.", "Enrollment interrupted. Check the list."))
            elif action == "verify":
                proc = subprocess.run(["fprintd-" + action, "-f", key],
                    env=dict(os.environ, LC_ALL="C"), timeout=120,
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                lines = proc.stdout.splitlines()
                if action == "verify" and proc.returncode == 0 and "Verify result: verify-match (done)" in lines:
                    message = tr("Empreinte reconnue.", "Match.")
                elif action == "verify" and "Verify result: verify-no-match (done)" in lines:
                    message = tr("Empreinte refusée.", "No match.")
                else:
                    message = tr("Opération non confirmée.", "Operation unconfirmed.")
            fingers = device(key if action == "delete" else None)
            if action == "enroll" and result == "enroll-completed" and key in fingers:
                message = tr("Inscription terminée.", "Enrollment complete.")
                GLib.idle_add(self.completed)
            if action == "delete" and key in fingers:
                raise ValueError()
            GLib.idle_add(self.finish, fingers, message or tr(
                f"{len(fingers)} empreintes inscrites" if len(fingers) > 1 else ("Une empreinte inscrite" if fingers else "Aucune empreinte inscrite"), f"Enrolled fingers: {len(fingers)}"))
        except (GLib.Error, OSError, subprocess.TimeoutExpired, ValueError):
            GLib.idle_add(self.finish, None, tr("État inconnu. Vérifiez le lecteur et les autorisations, puis actualisez.",
                                               "Unknown state. Check reader and permissions, then refresh."))

    def completed(self):
        self.progress.set_fraction(1)
        self.progress.set_text("100 %")

    def finish(self, fingers, message):
        self.stop.hide()
        self.enrolling = False
        if self.suspended:
            message = tr("Veille pendant l’inscription. Actualisez avant de réessayer sans appuyer.",
                         "Sleep interrupted enrollment. Refresh before trying again without pressing.")
        if self.progress.get_fraction() < 1:
            self.progress.hide()
        self.fingers = fingers
        self.status.set_text(message)
        self.render()
        self.busy = False
        self.render()


if __name__ == "__main__":
    if os.geteuid() == 0:
        raise SystemExit(tr("Lancez l’application dans votre session graphique sans sudo.",
                            "Run in your desktop session without sudo."))
    Window()
    Gtk.main()
