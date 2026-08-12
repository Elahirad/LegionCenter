"""RGB keyboard control for Lenovo Legion 4-zone keyboards (ITE 8295).

Protocol reference: Shara's ``l5p-kbl`` (MIT) and OpenRGB's Legion controller.
The controller accepts a 33-byte HID *feature* report (report id ``0xCC``):

    byte  0      0xCC   (report id / header)
    byte  1      0x16   (header)
    byte  2      effect (1=static, 3=breath, 4=wave, 6=hue)
    byte  3      speed  (1..4)         -- animation speed
    byte  4      brightness (1..2)     -- 1=low, 2=high
    byte  5..7   zone 1 RGB
    byte  8..10  zone 2 RGB
    byte 11..13  zone 3 RGB
    byte 14..16  zone 4 RGB
    byte 17      unused
    byte 18      wave right-to-left (1/0)
    byte 19      wave left-to-right (1/0)
    byte 20..32  unused

Note: this laptop reports the sibling product id ``0xC955`` ("ITE Device 8295")
rather than ``0xC965``; both use the same protocol. We try every matching
hidraw node because the controller exposes more than one HID interface and only
one accepts the LED feature report.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import hidraw

VENDOR = 0x048D
# Product ids seen on 4-zone Legion keyboards. First match wins.
PRODUCTS = (0xC955, 0xC965, 0xC975, 0xC985)

REPORT_LEN = 33
NUM_ZONES = 4

# Effect name -> protocol byte.
EFFECTS = {
    "static": 1,
    "breath": 3,
    "wave": 4,
    "hue": 6,
}
EFFECT_NAMES = list(EFFECTS.keys())

Color = tuple[int, int, int]


@dataclass
class RgbState:
    """A full description of the keyboard lighting to apply."""

    effect: str = "static"
    # Per-zone colors, 4 x (r, g, b). Used by static/breath.
    zones: list[Color] = field(
        default_factory=lambda: [(255, 255, 255)] * NUM_ZONES
    )
    speed: int = 1        # 1..4 (animation effects only)
    brightness: int = 2   # 1..2

    def clamped(self) -> "RgbState":
        eff = self.effect if self.effect in EFFECTS else "static"
        speed = min(4, max(1, int(self.speed)))
        bright = min(2, max(1, int(self.brightness)))
        zones = [
            tuple(min(255, max(0, int(c))) for c in (self.zones[i] if i < len(self.zones) else (0, 0, 0)))
            for i in range(NUM_ZONES)
        ]
        return RgbState(effect=eff, zones=zones, speed=speed, brightness=bright)


class RgbUnavailable(Exception):
    """No RGB controller found / not accessible."""


class RgbKeyboard:
    """High-level interface to the 4-zone RGB keyboard."""

    def __init__(self) -> None:
        self._nodes: list[str] = []
        self._product: int | None = None
        self._working_node: str | None = None
        self._discover()

    def _discover(self) -> None:
        for product in PRODUCTS:
            nodes = hidraw.find_hidraw_nodes(VENDOR, product)
            if nodes:
                self._nodes = nodes
                self._product = product
                return

    @property
    def available(self) -> bool:
        return bool(self._nodes)

    @property
    def product_id(self) -> int | None:
        return self._product

    @staticmethod
    def build_report(state: RgbState, wave_direction: str = "ltr") -> bytes:
        state = state.clamped()
        data = bytearray(REPORT_LEN)
        data[0] = 0xCC
        data[1] = 0x16
        data[2] = EFFECTS[state.effect]
        data[3] = state.speed
        data[4] = state.brightness

        # Colors only matter for static / breath; other effects ignore them,
        # but sending them is harmless.
        for i in range(NUM_ZONES):
            r, g, b = state.zones[i]
            base = 5 + i * 3
            data[base + 0] = r
            data[base + 1] = g
            data[base + 2] = b

        if state.effect == "wave":
            if wave_direction == "rtl":
                data[18] = 1
            else:
                data[19] = 1
        return bytes(data)

    def apply(self, state: RgbState, wave_direction: str = "ltr") -> None:
        """Send lighting to the keyboard. Raises :class:`RgbUnavailable`."""
        if not self._nodes:
            raise RgbUnavailable("no Legion RGB controller found")
        report = self.build_report(state, wave_direction)

        # Prefer the interface that worked last time.
        candidates = self._nodes
        if self._working_node:
            candidates = [self._working_node] + [
                n for n in self._nodes if n != self._working_node
            ]

        last_error: Exception | None = None
        for node in candidates:
            try:
                hidraw.send_feature_report(node, report)
                self._working_node = node
                return
            except hidraw.HidrawError as exc:
                last_error = exc
        raise RgbUnavailable(
            f"could not write to any RGB interface ({last_error})"
        )

    def turn_off(self) -> None:
        """Blank the keyboard (static black)."""
        self.apply(RgbState(effect="static", zones=[(0, 0, 0)] * NUM_ZONES))
