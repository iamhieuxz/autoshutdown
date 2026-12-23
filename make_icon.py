"""Generate the app icon: a power glyph on the app's own warm/orange palette.

The same drawing is used for the .ico (exe, taskbar) and for the tray icon, so
the icon can never drift from the colour tokens in AutoShutdown.py.
"""

import math
import os
import sys

from PIL import Image, ImageDraw

SIZES = [16, 24, 32, 48, 64, 128, 256]

# Taken from Token in AutoShutdown.py.
SURFACE_TOP = (42, 33, 25)      # #2A2119, a touch lighter than surface_input
SURFACE_BOTTOM = (18, 15, 12)   # #120F0C = surface_input
BORDER = (166, 106, 52)         # #A66A34 = border_accent
ACCENT_BRIGHT = (255, 196, 143) # #FFC48F = accent_text
ACCENT = (240, 160, 90)         # #F0A05A = accent


def _vertical_gradient(size, top, bottom):
    gradient = Image.new("RGBA", (size, size))
    draw = ImageDraw.Draw(gradient)
    for y in range(size):
        ratio = y / max(1, size - 1)
        color = tuple(int(top[i] + (bottom[i] - top[i]) * ratio) for i in range(3))
        draw.line([(0, y), (size, y)], fill=color + (255,))
    return gradient


def _power_glyph(size):
    """The power symbol on its own transparent layer, so it can be composited.

    Mirrors `tray_pixmap()` in AutoShutdown.py: same arc box (0.234..0.766),
    same 280° arc, same stem endpoints and rounded caps, so the tray icon and
    the .ico/taskbar icon are the same mark.
    """
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    stroke = max(2.0, size * 0.094)
    width = max(1, int(round(stroke)))
    half = stroke / 2.0
    fill = ACCENT_BRIGHT + (255,)

    inset = size * 0.234
    box = (inset, inset, size - inset, size - inset)
    radius = (box[2] - box[0]) / 2.0
    # Pillow strokes inside the box; expand it by half the pen so the line is
    # centred on the ellipse just like Qt's QPen.
    arc_box = (box[0] - half, box[1] - half, box[2] + half, box[3] + half)
    draw.arc(arc_box, start=310, end=230, fill=fill, width=width)

    centre = size / 2.0
    for degrees in (230, 310):
        radians = math.radians(degrees)
        ex = centre + radius * math.cos(radians)
        ey = centre + radius * math.sin(radians)
        draw.ellipse((ex - half, ey - half, ex + half, ey + half), fill=fill)

    # Stem from the arc's opening down into the circle, round caps included.
    top = (centre, size * 0.14)
    bottom = (centre, size * 0.47)
    draw.line([top, bottom], fill=fill, width=width)
    for px, py in (top, bottom):
        draw.ellipse((px - half, py - half, px + half, py + half), fill=fill)
    return layer


def render_icon(size):
    """One icon at `size` px, supersampled 8x then downscaled for clean edges."""
    scale = 8 if size <= 64 else 4
    big = size * scale
    image = Image.new("RGBA", (big, big), (0, 0, 0, 0))

    margin = big * 0.023 - big * 0.015
    box = (margin, margin, big - margin, big - margin)
    radius = big * 0.235

    # Body: dark warm gradient, clipped to a rounded square.
    mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(mask).rounded_rectangle(box, radius=radius, fill=255)
    image.paste(_vertical_gradient(big, SURFACE_TOP, SURFACE_BOTTOM), (0, 0), mask)

    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(
        box,
        radius=radius,
        outline=BORDER + (255,),
        width=max(1, int(round(big * 0.03))),
    )

    image.alpha_composite(_power_glyph(big))
    return image.resize((size, size), Image.LANCZOS)


def build_ico(path):
    images = [render_icon(size) for size in SIZES]
    images[-1].save(path, format="ICO", sizes=[(s, s) for s in SIZES])
    return images


def main():
    base = os.path.dirname(os.path.abspath(__file__))
    icon_path = os.path.join(base, "icon.ico")
    build_ico(icon_path)
    print(f"icon.ico created ({os.path.getsize(icon_path)} bytes)")

    # A large PNG next to it: previews the design without opening the .ico.
    preview = os.path.join(base, "icon_preview.png")
    sheet = Image.new("RGBA", (352, 296), (26, 23, 20, 255))
    x = 16
    for size in (16, 32, 64, 128, 256):
        art = render_icon(size)
        sheet.alpha_composite(art, (x, 20))
        x += size + 12
    sheet.save(preview)
    print(f"icon_preview.png created ({os.path.getsize(preview)} bytes)")

    # Small PNG for the installer window (tkinter needs PNG/GIF, not .ico).
    installer_dir = os.path.join(base, "installer")
    os.makedirs(installer_dir, exist_ok=True)
    icon64 = os.path.join(installer_dir, "icon64.png")
    render_icon(64).save(icon64)
    print(f"installer/icon64.png created ({os.path.getsize(icon64)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
