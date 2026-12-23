"""Regenerate the docs screenshots from the real widgets without stealing focus.

Run: python make_screenshots.py
"""

import sys

from PyQt5.QtCore import QPointF, Qt
from PyQt5.QtGui import QColor, QPainter, QPixmap
from PyQt5.QtWidgets import QApplication

import AutoShutdown as ui

app = QApplication(sys.argv)
app.setFont(ui.QFont("Segoe UI", 10))


def grab(widget, path):
    # Render off-screen so running this never flashes windows on the desktop.
    widget.setAttribute(Qt.WA_DontShowOnScreen, True)
    widget.show()
    app.processEvents()
    widget.grab().save(path)
    widget.hide()


popup = ui.ModernPopup()
popup.switch_page(0)
grab(popup, "docs/screenshot-schedule.png")

popup.switch_page(1)
popup.refresh_ports()
grab(popup, "docs/screenshot-ports.png")

popup.switch_page(2)
popup._set_wake_status("Đã hẹn bật máy lúc 06:30 04/11/2026", "on")
grab(popup, "docs/screenshot-wake.png")
popup.close()

panel = ui.CountdownPanel()
panel.setAttribute(Qt.WA_DontShowOnScreen, True)
panel.start(3725, False)
app.processEvents()
grab(panel, "docs/screenshot-countdown.png")
panel.hide_panel()
panel.close()

# The collapsed ring docks fully in the nearest screen corner.
peek = ui.PeekIndicator()
peek.set_state(0.42, "1h02")
peek.place_at_edge("right", QPointF(1700, 900))
peek.setAttribute(Qt.WA_DontShowOnScreen, True)
peek.show()
app.processEvents()
badge = peek.grab()
peek.hide()
peek.close()

canvas = QPixmap(120, 116)
canvas.fill(QColor("#3A4A5E"))
painter = QPainter(canvas)
painter.drawPixmap(18, 16, badge)
painter.end()
canvas.save("docs/screenshot-peek.png")

print("screenshots updated")
