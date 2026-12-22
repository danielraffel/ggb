"""Draws bikepath-share.png, the picture shown when someone shares bikepath.html: the next flood and that day's tide."""
import math
import os
from datetime import timedelta

from PIL import Image, ImageDraw, ImageFont

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "Inter.ttf")
SIZE, SHARP = (1200, 630), 2  # Drawn larger, then shrunk, for smooth edges
PAPER, INK, QUIET, LINE, TIDE = "#ffffff", "#111111", "#5f6368", "#d1d5db", "#0a8f9c"
COLORS = {"likely": ("#9a380b", "#f3dfd6"), "possible": ("#6b5600", "#efe9cf")}


def font(size, weight=400):
    f = ImageFont.truetype(FONT, size * SHARP)
    f.set_variation_by_axes([32, weight])  # Optical size, weight
    return f


def draw(path, kind, day, times, tide, start, end, peak, rows, local, clock):
    image = Image.new("RGB", (SIZE[0] * SHARP, SIZE[1] * SHARP), PAPER)
    d = ImageDraw.Draw(image)
    at = lambda *v: tuple(n * SHARP for n in v)
    ink, shade = COLORS[kind]
    d.text(at(64, 50), "Mill Valley–Sausalito Bike Path", INK, font(36, 600))
    d.text(at(64, 108), f"Flooding {kind}", ink, font(84, 700))
    d.text(at(64, 222), f"{day}, {times}", INK, font(46, 600))
    d.text(at(1136, 236), f"High tide {tide}", QUIET, font(28), anchor="ra")

    # Nine hours either side of the high tide
    top, bottom, first, last = 310, 560, peak - timedelta(hours=9), peak + timedelta(hours=9)
    x = lambda t: (t - first) / (last - first) * SIZE[0]
    y = lambda feet: top + 10 + (7.6 - feet) / 9.8 * (bottom - top - 10)
    d.rectangle(at(x(start), top, x(end), bottom), fill=shade)
    hour = local(first).replace(minute=0, second=0, microsecond=0)
    while hour < last:
        hour += timedelta(hours=1)
        if hour.hour % 3 == 0 and 50 < x(hour) < SIZE[0] - 50:
            d.line(at(x(hour), top, x(hour), bottom), fill=LINE, width=SHARP)
            d.text(at(x(hour), bottom + 16), clock(hour), QUIET, font(24), anchor="ma")
    level = y(6.1)
    for left in range(0, SIZE[0], 16):
        d.line(at(left, level, left + 9, level), fill=ink, width=2 * SHARP)
    d.text(at(20, level - 30), "Flooding starts around 6.1 ft", QUIET, font(20))
    points = []
    for p, q in zip(rows, rows[1:]):
        for i in range(24):
            t = p[0] + (q[0] - p[0]) * (i / 24)
            if -20 < x(t) < SIZE[0] + 20:
                points.append(at(x(t), y(p[1] + (q[1] - p[1]) * (1 - math.cos(math.pi * i / 24)) / 2)))
    d.line(points, fill=TIDE, width=6 * SHARP, joint="curve")
    image.resize(SIZE, Image.LANCZOS).save(path, optimize=True)
