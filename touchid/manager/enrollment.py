# SPDX-License-Identifier: GPL-2.0-or-later
"""Consume fprintd's own enrollment events, never estimate scans from time."""
import os
from gi.repository import Gio, GLib

BUS = "net.reactivated.Fprint"
DEVICE = BUS + ".Device"


def french(env=os.environ):
    # A launcher may set C.UTF-8 while the desktop has a translated locale.
    lang = next((env[k] for k in ("LC_ALL", "LC_MESSAGES", "LANG")
                 if env.get(k, "").lower() not in ("", "c.utf-8", "c.utf8")), "C")
    if lang.lower() in ("c", "posix"):
        return False
    lang = next(filter(None, env.get("LANGUAGE", "").split(":")), lang)
    return lang.lower().replace("-", "_").split("_")[0].split(".")[0].split("@")[0] == "fr"


def enroll(key, progress, cancelled):
    ctx = GLib.MainContext.new()
    ctx.push_thread_default()
    bus = None
    try:
        # Own connection: disconnect also releases a claim if cleanup fails.
        bus = Gio.DBusConnection.new_for_address_sync(
            Gio.dbus_address_get_for_bus_sync(Gio.BusType.SYSTEM, None),
            Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT |
            Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)
        bus.set_exit_on_close(False)
        def request(path, iface, name, args=None, timeout=45000):
            return bus.call_sync(BUS, path, iface, name, args, None,
                                 Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION,
                                 timeout, None).unpack()
        path, = request("/net/reactivated/Fprint/Manager", BUS + ".Manager", "GetDefaultDevice")
        request(path, DEVICE, "Claim", GLib.Variant("(s)", ("",)))
        started = False
        try:
            if cancelled.is_set():
                return "cancelled"
            total, = request(path, "org.freedesktop.DBus.Properties", "Get",
                             GLib.Variant("(ss)", (DEVICE, "num-enroll-stages")))
            result = None
            count = 0
            def status(_bus, _sender, _path, _iface, _name, args):
                nonlocal result, count
                code, done = args.unpack()
                if result is not None:
                    return
                if done:
                    result = code
                elif code != "enroll-completed":
                    count += int(code == "enroll-stage-passed")
                    progress(code, count, total)
            bus.signal_subscribe(BUS, DEVICE, "EnrollStatus", path, None,
                                 Gio.DBusSignalFlags.NONE, status)
            request(path, DEVICE, "EnrollStart", GLib.Variant("(s)", (key,)))
            started = True
            progress("start", 0, total)
            deadline = GLib.get_monotonic_time() + 120_000_000
            while result is None:
                if cancelled.is_set():
                    return "cancelled"
                if bus.is_closed() or GLib.get_monotonic_time() >= deadline:
                    return "interrupted"
                if not ctx.iteration(False):
                    cancelled.wait(.04)
            return result
        finally:
            if started:
                request(path, DEVICE, "EnrollStop", timeout=5000)
            request(path, DEVICE, "Release", timeout=5000)
    finally:
        try:
            if bus and not bus.is_closed():
                bus.close_sync(None)
        finally:
            ctx.pop_thread_default()
