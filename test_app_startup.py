"""Self-check that the whole app can be built: tray menu, popup, countdown panel.

This catches startup crashes (e.g. a wrong icon type passed to QMenu.addAction)
that the per-widget self-checks cannot see. Run: python test_app_startup.py
"""

import sys

from PyQt5.QtCore import Qt

import AutoShutdown as ui


def test_app_starts():
    try:
        auto = ui.AutoShutdownApp()
    except SystemExit:
        # Another copy of the app owns the single-instance lock.
        print("app startup self-check skipped: Auto Shutdown is already running")
        return

    try:
        menu = auto.tray.contextMenu()
        assert menu is not None, "tray menu missing"
        actions = [action for action in menu.actions() if action.text()]
        assert len(actions) == 6, [action.text() for action in actions]
        # "Sửa cấu hình tắt máy (admin)" must be offered before the separator.
        assert "admin" in actions[3].text(), actions[3].text()
        # Every menu entry that shows an icon must really carry a QIcon.
        assert all(not action.icon().isNull() for action in actions[:4]), "missing icon"

        # Opening the window from the tray is the main entry point.
        assert auto.popup is None
        actions[0].trigger()
        assert auto.popup is not None, "tray action did not build the popup"
        assert auto.app.primaryScreen().availableGeometry().contains(auto.popup.geometry()), (
            auto.popup.geometry(), auto.app.primaryScreen().availableGeometry()
        )
        assert_tabs_fit(auto.popup)
        assert_countdown_fits(auto.countdown_panel, auto.app)

        auto.popup.hide()
        auto.tray.hide()
        auto.countdown_panel.hide_panel()
    finally:
        auto.app.quit()


def assert_tabs_fit(popup):
    """No tab may need more height than the window gives it.

    The wake tab used to need 294px inside a 275px page, so Qt squeezed its time
    card until the digits were clipped - invisible to every other test.
    """
    popup.grab()  # forces the layouts to run before we read their geometry
    available = popup.stack.height()
    assert available > 0, available
    for index in range(popup.stack.count()):
        popup.stack.setCurrentIndex(index)
        page = popup.stack.currentWidget()
        page.layout().activate()
        needed = page.layout().minimumSize().height()
        assert needed <= available, (index, needed, available)
        # Cards must not be clipped by their neighbours (UI-01).
        for card in page.findChildren(ui.QFrame, "noteCard"):
            label = card.findChild(ui.QLabel)
            assert label.height() >= label.heightForWidth(label.width()), (
                index, card.size(), label.height(), label.heightForWidth(label.width())
            )
            assert card.geometry().bottom() <= page.height(), (index, card.geometry(), page.height())


def assert_countdown_fits(panel, app):
    """FlipClock digits must stay inside their widget and the panel (UI-02)."""
    panel.setAttribute(Qt.WA_DontShowOnScreen, True)
    panel.show()
    app.processEvents()
    clock = panel.clock
    assert clock.sizeHint().width() <= clock.width(), (clock.sizeHint(), clock.size())
    for digit in clock.digits:
        assert digit.geometry().right() <= clock.rect().right(), (
            digit.geometry(), clock.rect()
        )

    # Collapse must not steal focus, must show the full ring in the nearest\n    # corner above the taskbar, and the ring must use the warm theme.
    panel.start(3725, False)
    app.processEvents()
    panel.collapse_to_edge()
    app.processEvents()
    peek = panel._peek
    assert peek is not None and peek.isVisible(), "peek ring did not appear"
    assert not panel.isVisible(), "panel still visible after collapsing"
    assert app.activeWindow() is not peek, "collapsing stole keyboard focus"
    screen = app.primaryScreen().availableGeometry()
    assert screen.contains(peek.geometry()), (peek.geometry(), screen)
    margin = peek.CORNER_MARGIN
    if peek._side == "right":
        assert peek.x() == screen.right() - peek.DIAMETER - margin + 1, (peek.geometry(), screen)
    else:
        assert peek.x() == screen.left() + margin, (peek.geometry(), screen)
    if peek._vertical_side == "bottom":
        assert peek.y() == screen.bottom() - peek.DIAMETER - margin + 1, (peek.geometry(), screen)
    else:
        assert peek.y() == screen.top() + margin, (peek.geometry(), screen)
    ring = peek.grab().toImage()
    centre = ring.pixelColor(peek.DIAMETER // 2, 12).getRgb()
    assert centre[0] >= centre[2], ("ring disc is not warm", centre)

    peek._arm_hover()
    panel.expand_from_edge()
    app.processEvents()
    assert panel.isVisible() and not peek.isVisible(), "expand did not restore panel"
    panel.hide_panel()



if __name__ == "__main__":
    test_app_starts()
    print("app startup self-check OK")
    sys.exit(0)
