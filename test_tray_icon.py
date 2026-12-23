"""Verify the shared app mark: rounded body, power glyph, gap on top.

Run: python test_tray_icon.py
"""

import math
import sys

from PyQt5.QtWidgets import QApplication

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

app = QApplication(sys.argv)

import AutoShutdown as ui

SIZE = 64
image = ui.tray_pixmap(SIZE).toImage()


def bright(x, y):
    # Warm orange accent glyph (#FFC48F) on the dark warm body.
    red, green, blue, _ = image.pixelColor(x, y).getRgb()
    return red > 180 and green > 140


centre = SIZE / 2.0
radius = SIZE * 0.266  # half of the 0.532 arc box


def point_at(degrees):
    radians = math.radians(degrees)
    return (
        int(round(centre + radius * math.cos(radians))),
        int(round(centre - radius * math.sin(radians))),
    )


# The body must be a rounded square: corners cut away, edges opaque.
for corner in ((0, 0), (SIZE - 1, 0), (0, SIZE - 1), (SIZE - 1, SIZE - 1)):
    assert image.pixelColor(*corner).getRgb()[3] < 8, ("corner not rounded", corner)
assert image.pixelColor(SIZE // 2, 2).getRgb()[3] > 200, "body missing at top edge"

# The gap sits at the top, away from the stem on x=32.
for degrees in (70, 110):
    x, y = point_at(degrees)
    assert not bright(x, y), f"gap must be open at {degrees}° (got bright {x},{y})"

# The ring must be present on the other three sides.
for degrees, label in ((0, "phải"), (270, "dưới"), (180, "trái")):
    x, y = point_at(degrees)
    assert bright(x, y), f"ring missing on the {label} side ({x},{y})"

# A real power symbol has a stem crossing the gap into the circle.
for y in (int(SIZE * 0.14) + 1, int(SIZE * 0.3), int(SIZE * 0.45)):
    assert bright(int(centre), y), f"stem missing at y={y}"

print("tray icon self-check OK")
sys.exit(0)
