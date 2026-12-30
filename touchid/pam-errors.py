# SPDX-License-Identifier: MIT
"""Negative-only D-Bus fixtures in a private Nix build. No biometric operations."""
from pathlib import Path
import subprocess
from gi.repository import Gio, GLib

name = 'net.reactivated.Fprint'
root = '/net/reactivated/Fprint'
device = root + '/Device/0'
bus = Gio.bus_get_sync(Gio.BusType.SESSION)
# Don't queue or replace any existing owner.
reply = bus.call_sync('org.freedesktop.DBus', '/org/freedesktop/DBus',
                      'org.freedesktop.DBus', 'RequestName',
                      GLib.Variant('(su)', (name, 4)), None, 0, 2000, None)
assert reply.unpack() == (1,)
xml = Gio.DBusNodeInfo.new_for_xml("""
<node>
 <interface name="net.reactivated.Fprint.Manager">
  <method name="GetDevices"><arg type="ao" direction="out"/></method>
 </interface>
 <interface name="net.reactivated.Fprint.Device">
  <method name="ListEnrolledFingers"><arg type="s" direction="in"/><arg type="as" direction="out"/></method>
  <method name="Claim"><arg type="s" direction="in"/></method>
 </interface>
</node>""")


def respond(conn, sender, path, iface, method, params, invocation):
    calls.append(method)
    if method == 'GetDevices':
        invocation.return_value(GLib.Variant('(ao)', ([] if case == 'absent' else [device],)))
    elif method == 'ListEnrolledFingers' and case != 'error':
        invocation.return_value(GLib.Variant('(as)', (['right-index-finger'] if case == 'busy' else [],)))
    else:
        code = 'AlreadyInUse' if method == 'Claim' else 'NoEnrolledPrints'
        invocation.return_dbus_error(name + '.Error.' + code, 'test only')


bus.register_object(root + '/Manager', xml.interfaces[0], respond)
bus.register_object(device, xml.interfaces[1], respond)
for case, length in [('absent', 1), ('empty', 2), ('error', 2), ('busy', 3)]:
    calls = []
    marker = Path('reached')
    marker.unlink(missing_ok=True)
    with subprocess.Popen(['./check', str(Path('conf').resolve())]) as proc:
        while proc.poll() is None:
            GLib.MainContext.default().iteration(False)
            GLib.usleep(5000)
        assert proc.returncode == 0 and marker.exists(), case
    assert calls == ['GetDevices', 'ListEnrolledFingers', 'Claim'][:length], calls
    print(case, 'fallback reached, access denied')
