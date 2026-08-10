#!/usr/bin/env python3
"""Generate the addon's icon.png and fanart.png.

Kodi's repository rules require an icon of exactly 512x512 and a fanart of
1280x720.  Rather than committing binaries nobody can diff, the artwork is
drawn here with zlib and struct only -- no Pillow, no build-time dependency.
Shapes are supersampled 3x so the edges do not look like a 1998 screensaver.
"""

import os
import struct
import sys
import zlib

BG_TOP = (13, 23, 42)
BG_BOTTOM = (26, 68, 124)
ACCENT = (77, 171, 247)
DISC = (244, 249, 255)
GLYPH = (16, 36, 64)

SAMPLES = 3


def _write_png(path, width, height, rows):
    raw = bytearray()
    for row in rows:
        raw.append(0)  # filter type: none
        raw.extend(row)

    def chunk(kind, payload):
        return (struct.pack('>I', len(payload)) + kind + payload
                + struct.pack('>I', zlib.crc32(kind + payload) & 0xFFFFFFFF))

    png = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(bytes(raw), 9))
    png += chunk(b'IEND', b'')
    with open(path, 'wb') as handle:
        handle.write(png)


def _mix(bottom, top, alpha):
    return tuple(int(round(b + (t - b) * alpha)) for b, t in zip(bottom, top))


def _background(x, y, width, height):
    """Vertical gradient with a soft off-centre glow."""
    vertical = y / max(1.0, height - 1.0)
    colour = _mix(BG_TOP, BG_BOTTOM, vertical)
    gx, gy = width * 0.72, height * 0.22
    radius = max(width, height) * 0.62
    distance = ((x - gx) ** 2 + (y - gy) ** 2) ** 0.5
    glow = max(0.0, 1.0 - distance / radius) ** 2
    return _mix(colour, ACCENT, glow * 0.22)


def _in_disc(x, y, cx, cy, radius):
    return (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2


def _in_ring(x, y, cx, cy, inner, outer):
    distance_sq = (x - cx) ** 2 + (y - cy) ** 2
    return inner ** 2 <= distance_sq <= outer ** 2


def _in_triangle(x, y, a, b, c):
    def side(p, q):
        return (x - q[0]) * (p[1] - q[1]) - (p[0] - q[0]) * (y - q[1])

    d1, d2, d3 = side(a, b), side(b, c), side(c, a)
    has_negative = min(d1, d2, d3) < 0
    has_positive = max(d1, d2, d3) > 0
    return not (has_negative and has_positive)


def _render(width, height, scale, opacity=1.0):
    """Draw the play mark centred in a ``width`` x ``height`` frame."""
    cx, cy = width / 2.0, height / 2.0
    disc_r = scale * 0.30
    ring_inner, ring_outer = scale * 0.335, scale * 0.365
    # Nudged right so the triangle looks centred rather than measuring centred.
    tri = scale * 0.155
    a = (cx - tri * 0.78 + scale * 0.02, cy - tri)
    b = (cx - tri * 0.78 + scale * 0.02, cy + tri)
    c = (cx + tri * 1.15 + scale * 0.02, cy)

    rows = []
    for py in range(height):
        row = bytearray()
        for px in range(width):
            base = _background(px, py, width, height)
            disc_hits = ring_hits = glyph_hits = 0
            for sy in range(SAMPLES):
                y = py + (sy + 0.5) / SAMPLES
                for sx in range(SAMPLES):
                    x = px + (sx + 0.5) / SAMPLES
                    if _in_disc(x, y, cx, cy, disc_r):
                        disc_hits += 1
                        if _in_triangle(x, y, a, b, c):
                            glyph_hits += 1
                    elif _in_ring(x, y, cx, cy, ring_inner, ring_outer):
                        ring_hits += 1
            total = float(SAMPLES * SAMPLES)
            colour = base
            if ring_hits:
                colour = _mix(colour, ACCENT, (ring_hits / total) * opacity)
            if disc_hits:
                colour = _mix(colour, DISC, (disc_hits / total) * opacity)
            if glyph_hits:
                colour = _mix(colour, GLYPH, (glyph_hits / total) * opacity)
            row.extend(colour)
        rows.append(row)
    return rows


def main(target_dir, accent=None):
    if accent:
        global ACCENT  # noqa: PLW0603 - a one-shot script knob
        ACCENT = accent
    icon = os.path.join(target_dir, 'icon.png')
    fanart = os.path.join(target_dir, 'fanart.png')

    _write_png(icon, 512, 512, _render(512, 512, 512))
    print('wrote %s (512x512)' % icon)

    # The fanart sits behind list text, so the mark is smaller and dimmed.
    _write_png(fanart, 1280, 720, _render(1280, 720, 720, opacity=0.35))
    print('wrote %s (1280x720)' % fanart)


if __name__ == '__main__':
    default = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           'plugin.video.webshare.cz', 'resources')
    target = sys.argv[1] if len(sys.argv) > 1 else default
    # Optional "R,G,B" so the repository addon gets a visually distinct icon.
    override = (tuple(int(part) for part in sys.argv[2].split(','))
                if len(sys.argv) > 2 else None)
    main(target, override)
