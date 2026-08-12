"""The System page: Fn lock, always-on USB, camera power, Fn-lock LED."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw  # noqa: E402

from ..backend import sysfs  # noqa: E402


class SystemPage(Adw.PreferencesPage):
    def __init__(self, ctx) -> None:
        super().__init__()
        self.ctx = ctx
        self.set_title("System")
        self.set_icon_name("preferences-system-symbolic")

        group = Adw.PreferencesGroup()
        group.set_title("Keyboard and ports")

        self._add_toggle(group, ctx.toggles["fn_lock"])
        self._add_toggle(group, ctx.toggles["usb_charging"])
        self._add_toggle(group, ctx.toggles["camera_power"])
        self._add_toggle(group, sysfs.FnLockLed())

        self.add(group)

    def _add_toggle(self, group: Adw.PreferencesGroup, toggle: sysfs.Toggle) -> None:
        row = Adw.SwitchRow()
        row.set_title(toggle.label)
        if toggle.description:
            row.set_subtitle(toggle.description)

        if not toggle.available:
            row.set_sensitive(False)
            row.set_subtitle("Not available on this system")
            group.add(row)
            return

        try:
            row.set_active(toggle.get())
        except sysfs.AttrError:
            pass
        if not toggle.writable:
            self.ctx.note_unwritable()

        row.connect(
            "notify::active",
            lambda r, _p: self.ctx.guard(
                lambda: toggle.set(r.get_active()),
                f"{toggle.label}: " + ("on" if r.get_active() else "off"),
            ),
        )
        group.add(row)
