"""Persistence of user settings (mainly the last-applied RGB state).

Stored as JSON under ``$XDG_CONFIG_HOME/legioncenter/config.json``.
"""

from __future__ import annotations

import json
import os

from .backend.rgb import NUM_ZONES, RgbState


def config_dir() -> str:
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, "legioncenter")


def config_path() -> str:
    return os.path.join(config_dir(), "config.json")


def load() -> dict:
    try:
        with open(config_path(), "r") as fh:
            data = json.load(fh)
            return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save(data: dict) -> None:
    os.makedirs(config_dir(), exist_ok=True)
    tmp = config_path() + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(data, fh, indent=2)
    os.replace(tmp, config_path())


# --- RGB (de)serialization ---------------------------------------------------

def load_rgb() -> RgbState:
    data = load().get("rgb", {})
    zones = data.get("zones")
    if not isinstance(zones, list) or len(zones) != NUM_ZONES:
        zones = None
    state = RgbState()
    if zones:
        state.zones = [tuple(int(c) for c in z)[:3] for z in zones]
    state.effect = str(data.get("effect", state.effect))
    state.speed = int(data.get("speed", state.speed))
    state.brightness = int(data.get("brightness", state.brightness))
    return state.clamped()


def save_rgb(state: RgbState, wave_direction: str = "ltr") -> None:
    data = load()
    data["rgb"] = {
        "effect": state.effect,
        "zones": [list(z) for z in state.zones],
        "speed": state.speed,
        "brightness": state.brightness,
        "wave_direction": wave_direction,
    }
    save(data)


def load_wave_direction() -> str:
    return str(load().get("rgb", {}).get("wave_direction", "ltr"))
