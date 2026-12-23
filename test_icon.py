"""Check the generated icon: rounded corners, a visible glyph, at every size."""

import sys

from PIL import Image

import make_icon

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass


def main():
    ico = Image.open("icon.ico")
    print("ICO sizes:", sorted(ico.info.get("sizes", [])))

    for size in (16, 24, 32, 48, 64, 128, 256):
        image = make_icon.render_icon(size).convert("RGBA")
        pixels = image.load()

        transparent = sum(
            1 for y in range(size) for x in range(size) if pixels[x, y][3] < 8
        )
        glyph = sum(
            1
            for y in range(size)
            for x in range(size)
            if pixels[x, y][3] > 200
            and pixels[x, y][0] > 190
            and pixels[x, y][1] > 140
        )
        opaque = [
            (0.2126 * pixels[x, y][0] + 0.7152 * pixels[x, y][1]
             + 0.0722 * pixels[x, y][2])
            for y in range(size)
            for x in range(size)
            if pixels[x, y][3] > 200
        ]
        dark = sum(1 for value in opaque if value < 60)

        # Rounded square: all four corners must be cut away.
        for corner in ((0, 0), (size - 1, 0), (0, size - 1), (size - 1, size - 1)):
            assert pixels[corner][3] < 8, (size, "corner not rounded", corner)
        # The glyph has to survive, including on the 16px taskbar icon.
        assert glyph > 0, (size, "no glyph")
        assert dark > len(opaque) * 0.4, (size, "background not dark", dark, len(opaque))

        print(
            f"{size:>3}px: trong suốt {transparent * 100 // (size * size):>2}%"
            f" | glyph {glyph:>4}px | nền tối {dark:>4}/{len(opaque)}"
        )

    print("icon self-check OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
