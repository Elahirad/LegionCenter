"""Minimal hidraw access via ioctl (HIDIOCSFEATURE).

We talk to the RGB keyboard controller by sending a HID *feature* report
directly to ``/dev/hidrawN``. This avoids a pyusb dependency and, crucially,
avoids having to detach the kernel HID driver: with a matching udev rule the
node is group-writable and no root is required at runtime.
"""

from __future__ import annotations

import fcntl
import glob
import os

# --- ioctl number construction (see include/uapi/asm-generic/ioctl.h) --------
_IOC_NRBITS = 8
_IOC_TYPEBITS = 8
_IOC_SIZEBITS = 14

_IOC_NRSHIFT = 0
_IOC_TYPESHIFT = _IOC_NRSHIFT + _IOC_NRBITS      # 8
_IOC_SIZESHIFT = _IOC_TYPESHIFT + _IOC_TYPEBITS  # 16
_IOC_DIRSHIFT = _IOC_SIZESHIFT + _IOC_SIZEBITS   # 30

_IOC_WRITE = 1
_IOC_READ = 2


def _ioc(direction: int, type_: str, nr: int, size: int) -> int:
    return (
        (direction << _IOC_DIRSHIFT)
        | (ord(type_) << _IOC_TYPESHIFT)
        | (nr << _IOC_NRSHIFT)
        | (size << _IOC_SIZESHIFT)
    )


def _hidiocsfeature(size: int) -> int:
    # HIDIOCSFEATURE(len) = _IOWR('H', 0x06, len)
    return _ioc(_IOC_WRITE | _IOC_READ, "H", 0x06, size)


class HidrawError(Exception):
    """Raised for any hidraw discovery / write failure."""


def _parse_hid_id(uevent_path: str) -> tuple[int, int] | None:
    """Return (vendor, product) parsed from a hidraw device uevent, or None."""
    try:
        with open(uevent_path, "r") as fh:
            for line in fh:
                if line.startswith("HID_ID="):
                    # Format: BUS:VVVVVVVV:PPPPPPPP (hex)
                    _, vendor, product = line.strip().split("=", 1)[1].split(":")
                    return int(vendor, 16), int(product, 16)
    except OSError:
        return None
    return None


def find_hidraw_nodes(vendor: int, product: int) -> list[str]:
    """Return /dev/hidrawN paths whose USB vendor/product match."""
    matches: list[str] = []
    for sys_path in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
        node = "/dev/" + os.path.basename(sys_path)
        parsed = _parse_hid_id(os.path.join(sys_path, "device", "uevent"))
        if parsed and parsed == (vendor, product):
            matches.append(node)
    return matches


def send_feature_report(node: str, report: bytes) -> None:
    """Send a HID feature report to a hidraw node.

    ``report[0]`` must be the report ID. Raises :class:`HidrawError`.
    """
    try:
        fd = os.open(node, os.O_RDWR)
    except OSError as exc:
        raise HidrawError(f"cannot open {node}: {exc}") from exc
    try:
        buf = bytearray(report)
        fcntl.ioctl(fd, _hidiocsfeature(len(buf)), buf)
    except OSError as exc:
        raise HidrawError(f"HIDIOCSFEATURE on {node} failed: {exc}") from exc
    finally:
        os.close(fd)
