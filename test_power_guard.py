"""Self-check for the power settings that turn a shutdown into a restart.

Run: python test_power_guard.py
"""

import sys

import power_guard as guard

# The console code page is not UTF-8 on a Vietnamese Windows.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass


def test_powerdown_must_be_one():
    # Anything but "1" leaves Windows powered on after the shutdown sequence.
    assert guard.needs_power_off_fix("0") is True
    assert guard.needs_power_off_fix(None) is True
    assert guard.needs_power_off_fix("garbage") is True
    assert guard.needs_power_off_fix("1") is False
    assert guard.needs_power_off_fix(1) is False


def test_wake_values_only_off_is_safe():
    assert guard.needs_wake_fix("1") is True
    assert guard.needs_wake_fix("garbage") is True
    assert guard.needs_wake_fix("0") is False
    # A card without the value cannot wake the machine, so it needs no repair.
    assert guard.needs_wake_fix(None) is False


def test_s5_wake_covers_every_mechanism():
    # Leaving one of these on still lets a single packet power the machine on.
    assert set(guard.S5_WAKE_VALUES) == {
        "S5WakeOnLan",
        "*WakeOnMagicPacket",
        "*WakeOnPattern",
    }


def with_fake_registry(values, check):
    """Run `check` against a dictionary instead of the real registry."""
    written = []

    def fake_read(path, name):
        return values.get((path, name))

    def fake_write(path, name, value):
        written.append((path, name, value))

    original_read, original_write = guard._read, guard._write
    guard._read, guard._write = fake_read, fake_write
    try:
        check(written)
    finally:
        guard._read, guard._write = original_read, original_write


WINLOGON_KEY = (guard.WINLOGON, guard.POWERDOWN_NAME)
CARD = guard.NETWORK_CLASS + "\\0001"


def test_apply_repairs_powerdown_and_every_wake_value():
    values = {
        WINLOGON_KEY: "0",
        (CARD, "S5WakeOnLan"): "1",
        (CARD, "*WakeOnMagicPacket"): "1",
        (CARD, "*WakeOnPattern"): "1",
    }

    def check(written):
        changed, failed = guard.apply()
        assert failed == [], failed
        assert len(changed) == 4, changed
        assert (guard.WINLOGON, guard.POWERDOWN_NAME, "1") in written, written

    with_fake_registry(values, check)


def test_apply_leaves_a_correct_machine_alone():
    values = {
        WINLOGON_KEY: "1",
        (CARD, "S5WakeOnLan"): "0",
        (CARD, "*WakeOnMagicPacket"): "0",
    }

    def check(written):
        changed, failed = guard.apply()
        assert (changed, failed, written) == ([], [], []), (changed, failed, written)

    with_fake_registry(values, check)


def test_apply_reports_a_write_it_cannot_make():
    """Without admin rights the write raises; it must be reported, not crash."""

    def check(written):
        def deny(path, name, value):
            raise PermissionError(5, "Access is denied")

        original = guard._write
        guard._write = deny
        try:
            changed, failed = guard.apply()
        finally:
            guard._write = original
        assert changed == [], changed
        assert len(failed) == 2, failed
        assert all("Access is denied" in item for item in failed), failed

    with_fake_registry({WINLOGON_KEY: "0", (CARD, "S5WakeOnLan"): "1"}, check)


if __name__ == "__main__":
    test_powerdown_must_be_one()
    test_wake_values_only_off_is_safe()
    test_s5_wake_covers_every_mechanism()
    test_apply_repairs_powerdown_and_every_wake_value()
    test_apply_leaves_a_correct_machine_alone()
    test_apply_reports_a_write_it_cannot_make()
    print("power_guard self-check OK")
    sys.exit(0)
