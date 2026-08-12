"""Entry point for LegionCenter.

Usage:
    python3 -m legioncenter            launch the GTK app
    python3 -m legioncenter --apply-saved   re-apply saved RGB then exit (autostart)
    python3 -m legioncenter --version
"""

from __future__ import annotations

import sys

from . import __version__, settings
from .backend.rgb import RgbKeyboard, RgbUnavailable


def _apply_saved() -> int:
    kb = RgbKeyboard()
    if not kb.available:
        print("legioncenter: no RGB controller found", file=sys.stderr)
        return 1
    try:
        kb.apply(settings.load_rgb(), settings.load_wave_direction())
    except RgbUnavailable as exc:
        print(f"legioncenter: {exc}", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)

    if "--version" in argv:
        print(f"LegionCenter {__version__}")
        return 0

    if "--apply-saved" in argv:
        return _apply_saved()

    # Import the UI lazily so --apply-saved works without GTK present.
    from .ui.app import run

    return run()


if __name__ == "__main__":
    raise SystemExit(main())
