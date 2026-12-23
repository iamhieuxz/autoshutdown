"""Windows settings that decide whether "shutdown" really turns the machine off.

Two settings make a shutdown end in a restart:

* ``PowerdownAfterShutdown = 0`` tells Windows not to cut the power once the
  shutdown sequence finishes, so the machine starts again instead of staying off.
* A network card with ``S5WakeOnLan``, wake-on-magic-packet or wake-on-pattern
  enabled can power the machine on from S5 with a single packet.

Both live in HKEY_LOCAL_MACHINE, so repairing them needs administrator rights;
a non-elevated run reports the failure instead of pretending it worked.
"""

import winreg

WINLOGON = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon"
POWERDOWN_NAME = "PowerdownAfterShutdown"

NETWORK_CLASS = (
    r"SYSTEM\CurrentControlSet\Control\Class"
    r"\{4d36e972-e325-11ce-bfc1-08002be10318}"
)

# Values that let a network card power the machine on from S5 (fully off).
S5_WAKE_VALUES = ("S5WakeOnLan", "*WakeOnMagicPacket", "*WakeOnPattern")


def needs_power_off_fix(value):
    """PowerdownAfterShutdown must be "1"; "0" restarts after a shutdown."""
    return str(value) != "1"


def needs_wake_fix(value):
    """A network wake value is safe only when it is "0"; absent is left alone."""
    return value is not None and str(value) != "0"


def _read(path, name):
    """Read one machine-wide value, or None when it does not exist."""
    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE, path, 0, winreg.KEY_READ
        ) as key:
            return winreg.QueryValueEx(key, name)[0]
    except OSError:
        return None


def _write(path, name, value):
    """Write one machine-wide string value. Raises OSError without admin rights."""
    with winreg.OpenKey(
        winreg.HKEY_LOCAL_MACHINE, path, 0, winreg.KEY_SET_VALUE
    ) as key:
        winreg.SetValueEx(key, name, 0, winreg.REG_SZ, str(value))


def shutdown_powers_off():
    """True when Windows cuts the power after shutdown instead of restarting."""
    return not needs_power_off_fix(_read(WINLOGON, POWERDOWN_NAME))


def _enabled_wake_values():
    """(key path, value name) for every network card wake setting still on."""
    entries = []
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, NETWORK_CLASS) as classes:
            index = 0
            while True:
                try:
                    name = winreg.EnumKey(classes, index)
                except OSError:
                    break
                index += 1
                # Adapter subkeys are "0000", "0001", ...; skip "Properties".
                if not name.isdigit():
                    continue
                path = NETWORK_CLASS + "\\" + name
                for value_name in S5_WAKE_VALUES:
                    if needs_wake_fix(_read(path, value_name)):
                        entries.append((path, value_name))
    except OSError:
        pass
    return entries


def apply():
    """Repair both settings.

    Returns (changed, failed), two lists of readable labels. Both empty means
    the machine was already configured and nothing was touched.
    """
    changed = []
    failed = []

    if needs_power_off_fix(_read(WINLOGON, POWERDOWN_NAME)):
        try:
            _write(WINLOGON, POWERDOWN_NAME, "1")
            changed.append("ngắt điện khi tắt máy")
        except OSError as error:
            failed.append(f"ngắt điện khi tắt máy ({error})")

    for path, name in _enabled_wake_values():
        try:
            _write(path, name, "0")
            changed.append(f"tự bật máy từ card mạng: {name}")
        except OSError as error:
            failed.append(f"{name} ({error})")

    return changed, failed
