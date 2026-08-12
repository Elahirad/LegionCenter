"""Read/write access to the kernel-provided sysfs knobs on Legion laptops.

Everything here is exposed by the stock ``ideapad_laptop`` driver, the ACPI
``platform_profile`` interface (backed by ``lenovo-wmi-gamezone`` on this
model), and the LED class. All nodes are root-owned by default; the shipped
udev rules make them group-writable so this runs unprivileged.
"""

from __future__ import annotations

import glob
import os

# ---------------------------------------------------------------------------
# Path discovery
# ---------------------------------------------------------------------------

def _first_glob(pattern: str) -> str | None:
    matches = sorted(glob.glob(pattern))
    return matches[0] if matches else None


def _ideapad_dir() -> str | None:
    """Directory of the ideapad ACPI platform device (VPC2004:xx)."""
    return _first_glob("/sys/bus/platform/drivers/ideapad_acpi/VPC*")


IDEAPAD_DIR = _ideapad_dir()
PLATFORM_PROFILE = "/sys/firmware/acpi/platform_profile"
PLATFORM_PROFILE_CHOICES = "/sys/firmware/acpi/platform_profile_choices"
FNLOCK_LED = "/sys/class/leds/platform::fnlock/brightness"
BATTERY_DIR = _first_glob("/sys/class/power_supply/BAT*")
AC_DIR = _first_glob("/sys/class/power_supply/A[CD]*")


class AttrError(Exception):
    """Raised on a failed sysfs read/write."""


class SysfsAttr:
    """A single sysfs file exposing an integer-ish or text value."""

    def __init__(self, path: str | None, name: str = "") -> None:
        self.path = path
        self.name = name or (os.path.basename(path) if path else "?")

    @property
    def exists(self) -> bool:
        return bool(self.path) and os.path.exists(self.path)

    @property
    def writable(self) -> bool:
        return self.exists and os.access(self.path, os.W_OK)

    def read_raw(self) -> str:
        if not self.path:
            raise AttrError(f"{self.name}: not present on this system")
        try:
            with open(self.path, "r") as fh:
                return fh.read().strip()
        except OSError as exc:
            raise AttrError(f"reading {self.name}: {exc}") from exc

    def write_raw(self, value: str) -> None:
        if not self.path:
            raise AttrError(f"{self.name}: not present on this system")
        try:
            with open(self.path, "w") as fh:
                fh.write(value)
        except PermissionError as exc:
            raise AttrError(
                f"{self.name}: permission denied — is the udev rule installed? "
                "(run install.sh)"
            ) from exc
        except OSError as exc:
            raise AttrError(f"writing {self.name}: {exc}") from exc

    # Convenience helpers -----------------------------------------------------
    def read_int(self) -> int:
        return int(self.read_raw())

    def read_bool(self) -> bool:
        return self.read_int() != 0

    def write_bool(self, on: bool) -> None:
        self.write_raw("1" if on else "0")


class Toggle:
    """A boolean sysfs knob with a friendly label."""

    def __init__(self, path: str | None, label: str, description: str = "") -> None:
        self.attr = SysfsAttr(path, label)
        self.label = label
        self.description = description

    @property
    def available(self) -> bool:
        return self.attr.exists

    @property
    def writable(self) -> bool:
        return self.attr.writable

    def get(self) -> bool:
        return self.attr.read_bool()

    def set(self, on: bool) -> None:
        self.attr.write_bool(on)


# ---------------------------------------------------------------------------
# Named toggles (ideapad_laptop + LED class)
# ---------------------------------------------------------------------------

def _ideapad_path(attr: str) -> str | None:
    return os.path.join(IDEAPAD_DIR, attr) if IDEAPAD_DIR else None


def build_toggles() -> dict[str, Toggle]:
    return {
        "conservation_mode": Toggle(
            _ideapad_path("conservation_mode"),
            "Battery conservation mode",
            "Caps charging at ~60% to prolong battery lifespan.",
        ),
        "fn_lock": Toggle(
            _ideapad_path("fn_lock"),
            "Fn lock",
            "Use F1–F12 as function keys without holding Fn.",
        ),
        "usb_charging": Toggle(
            _ideapad_path("usb_charging"),
            "Always-on USB charging",
            "Keep the USB port powered to charge devices while asleep.",
        ),
        "camera_power": Toggle(
            _ideapad_path("camera_power"),
            "Camera power",
            "Hardware power to the built-in webcam.",
        ),
    }


# ---------------------------------------------------------------------------
# Fan mode (ideapad) — small integer enum
# ---------------------------------------------------------------------------

FAN_MODES = {
    0: "Auto / Normal",
    1: "Extreme (Dust cleaning off)",
    2: "Custom",
    4: "Cooling boost",
}


class FanMode:
    def __init__(self) -> None:
        self.attr = SysfsAttr(_ideapad_path("fan_mode"), "fan_mode")

    @property
    def available(self) -> bool:
        return self.attr.exists

    @property
    def writable(self) -> bool:
        return self.attr.writable

    def get(self) -> int:
        return self.attr.read_int()

    def set(self, mode: int) -> None:
        self.attr.write_raw(str(int(mode)))


# ---------------------------------------------------------------------------
# Platform / performance profile (Quiet / Balanced / Performance / Custom)
# ---------------------------------------------------------------------------

class PlatformProfile:
    # Pretty labels for the kernel profile tokens.
    LABELS = {
        "low-power": "Quiet",
        "balanced": "Balanced",
        "balanced-performance": "Balanced (Performance)",
        "performance": "Performance",
        "custom": "Custom",
    }

    def __init__(self) -> None:
        self.attr = SysfsAttr(PLATFORM_PROFILE, "platform_profile")
        self._choices_attr = SysfsAttr(PLATFORM_PROFILE_CHOICES, "profile_choices")

    @property
    def available(self) -> bool:
        return self.attr.exists

    @property
    def writable(self) -> bool:
        return self.attr.writable

    def choices(self) -> list[str]:
        if not self._choices_attr.exists:
            return []
        return self._choices_attr.read_raw().split()

    def label(self, token: str) -> str:
        return self.LABELS.get(token, token.replace("-", " ").title())

    def get(self) -> str:
        return self.attr.read_raw()

    def set(self, token: str) -> None:
        self.attr.write_raw(token)


# ---------------------------------------------------------------------------
# Fn-lock LED (independent of the fn_lock state attr)
# ---------------------------------------------------------------------------

class FnLockLed(Toggle):
    def __init__(self) -> None:
        super().__init__(FNLOCK_LED, "Fn-lock indicator LED")


# ---------------------------------------------------------------------------
# Read-only battery information
# ---------------------------------------------------------------------------

def battery_info() -> dict[str, str]:
    """Best-effort snapshot of BAT0 for display."""
    info: dict[str, str] = {}
    if not BATTERY_DIR:
        return info
    fields = {
        "capacity": "capacity",
        "status": "status",
        "cycle_count": "cycle_count",
        "health": "health",
    }
    for key, fname in fields.items():
        try:
            with open(os.path.join(BATTERY_DIR, fname), "r") as fh:
                info[key] = fh.read().strip()
        except OSError:
            pass
    if AC_DIR:
        try:
            with open(os.path.join(AC_DIR, "online"), "r") as fh:
                info["ac_online"] = fh.read().strip()
        except OSError:
            pass
    return info
