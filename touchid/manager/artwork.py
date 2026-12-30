# SPDX-License-Identifier: GPL-2.0-or-later
"""Original, fixed vector artwork. Only the progress fraction varies."""
import gi
gi.require_version("Rsvg", "2.0")
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Rsvg, Gtk, Gdk

RIDGES = """
M44 21 Q68 8 94 18
M25 47 C40 23 71 16 98 28 Q114 35 125 50
M21 71 C26 37 66 23 95 36 Q119 46 123 75
M22 91 Q27 85 29 69 C34 43 62 32 86 41
M95 45 Q114 55 115 79 Q116 95 126 102
M26 101 C43 84 30 63 55 51 Q75 41 92 53 C114 66 99 90 122 111
M32 108 C49 91 40 77 51 65
M58 59 C73 50 93 58 97 76 Q100 104 116 118
M39 114 C60 94 45 70 68 65 C80 63 89 71 89 84
M91 93 Q94 110 109 124
M46 120 C66 99 55 74 71 73 C84 72 77 94 89 114
M94 122 L101 130
M53 126 Q69 108 69 84
M74 104 Q78 122 90 134
M62 131 L70 118 Q73 128 79 135
"""

def svg(fraction, size, dark=False, icon=False):
    base = "#485366" if dark else "#cdd7e6"
    track = "#252e40" if dark else "#edf3ff"
    paths = "".join(f'<path d="{line}"/>' for line in RIDGES.splitlines() if line)
    y = 139 - 129 * fraction
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
        width="{size}" height="{size}" viewBox="0 0 148 148">
      <defs>
        <linearGradient id="ink" gradientUnits="userSpaceOnUse" x1="20" y1="15" x2="120" y2="128">
          <stop stop-color="#19c9c0"/><stop offset=".48" stop-color="#3385fa"/>
          <stop offset="1" stop-color="#8253ed"/>
        </linearGradient>
        <clipPath id="fill"><rect y="{y}" width="148" height="148"/></clipPath>
        <g id="print" fill="none" stroke-width="4.3" stroke-linecap="round"
           stroke-linejoin="round">{paths}</g>
      </defs>
      <rect width="148" height="148" rx="{36 if icon else 74}" fill="{'url(#ink)' if icon else track}"/>
      <g transform="translate(15 15) scale(.8)">
        <use xlink:href="#print" stroke="{base}"/>
        <use xlink:href="#print" clip-path="url(#fill)" stroke="{'white' if icon else 'url(#ink)'}"/>
      </g></svg>'''

class Emblem(Gtk.Image):
    def __init__(self):
        super().__init__()
        self.fraction = 0
        self.connect("style-updated", self.paint)
        self.connect("notify::scale-factor", self.paint)
        self.paint()

    def paint(self, *_):
        color = self.get_style_context().get_color(Gtk.StateFlags.NORMAL)
        scale = self.get_scale_factor()
        data = svg(self.fraction, 218 * scale, color.green > .55)
        pixel = Rsvg.Handle.new_from_data(data.encode()).get_pixbuf()
        self.set_from_surface(Gdk.cairo_surface_create_from_pixbuf(pixel, scale, None))

    def show_fraction(self, value):
        if self.fraction != value:
            self.fraction = value
            self.paint()
