"""The Power page: performance profile, battery conservation, fan mode, info."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk  # noqa: E402

from ..backend import sysfs  # noqa: E402


class PowerPage(Adw.PreferencesPage):
    def __init__(self, ctx) -> None:
        super().__init__()
        self.ctx = ctx
        self.set_title("Power")
        self.set_icon_name("power-profile-performance-symbolic")

        self.profile = sysfs.PlatformProfile()
        self.conservation = ctx.toggles["conservation_mode"]
        self.fan = sysfs.FanMode()

        self._build_profile_group()
        self._build_battery_group()
        self._build_fan_group()

    # -- Performance profile --------------------------------------------------
    def _build_profile_group(self) -> None:
        group = Adw.PreferencesGroup()
        group.set_title("Performance mode")
        group.set_description(
            "Thermal / power profile (Fn+Q). Backed by the kernel "
            "platform_profile interface."
        )

        row = Adw.ComboRow()
        row.set_title("Profile")
        self._profile_tokens = self.profile.choices() or []
        model = Gtk.StringList()
        for tok in self._profile_tokens:
            model.append(self.profile.label(tok))
        row.set_model(model)

        if not self.profile.available or not self._profile_tokens:
            row.set_sensitive(False)
            row.set_subtitle("Not available on this system")
        else:
            try:
                current = self.profile.get()
                if current in self._profile_tokens:
                    row.set_selected(self._profile_tokens.index(current))
            except sysfs.AttrError:
                pass
            if not self.profile.writable:
                self.ctx.note_unwritable()
            row.connect("notify::selected", self._on_profile_changed)

        self._profile_row = row
        group.add(row)
        self.add(group)

    def _on_profile_changed(self, row, _param) -> None:
        idx = row.get_selected()
        if idx < 0 or idx >= len(self._profile_tokens):
            return
        token = self._profile_tokens[idx]
        self.ctx.guard(
            lambda: self.profile.set(token),
            f"Performance mode: {self.profile.label(token)}",
        )

    # -- Battery --------------------------------------------------------------
    def _build_battery_group(self) -> None:
        group = Adw.PreferencesGroup()
        group.set_title("Battery")

        row = Adw.SwitchRow()
        row.set_title(self.conservation.label)
        row.set_subtitle(self.conservation.description)
        if not self.conservation.available:
            row.set_sensitive(False)
            row.set_subtitle("Not available on this system")
        else:
            try:
                row.set_active(self.conservation.get())
            except sysfs.AttrError:
                pass
            if not self.conservation.writable:
                self.ctx.note_unwritable()
            row.connect("notify::active", self._on_conservation)
        self._conservation_row = row
        group.add(row)

        # Read-only battery info rows.
        info = sysfs.battery_info()
        if info.get("capacity"):
            r = Adw.ActionRow()
            r.set_title("Charge")
            status = info.get("status", "")
            r.set_subtitle(f"{info['capacity']}%  ·  {status}".strip(" ·"))
            group.add(r)
        if info.get("cycle_count"):
            r = Adw.ActionRow()
            r.set_title("Cycle count")
            r.set_subtitle(info["cycle_count"])
            group.add(r)

        self.add(group)

    def _on_conservation(self, row, _param) -> None:
        self.ctx.guard(
            lambda: self.conservation.set(row.get_active()),
            "Battery conservation "
            + ("enabled" if row.get_active() else "disabled"),
        )

    # -- Fan mode -------------------------------------------------------------
    def _build_fan_group(self) -> None:
        if not self.fan.available:
            return
        group = Adw.PreferencesGroup()
        group.set_title("Fan")
        group.set_description(
            "ideapad fan mode. On most Legion models the performance mode above "
            "is the primary fan control; adjust this only if you know you need it."
        )

        row = Adw.ComboRow()
        row.set_title("Fan mode")
        self._fan_keys = list(sysfs.FAN_MODES.keys())
        model = Gtk.StringList()
        for k in self._fan_keys:
            model.append(sysfs.FAN_MODES[k])
        row.set_model(model)
        try:
            cur = self.fan.get()
            if cur in self._fan_keys:
                row.set_selected(self._fan_keys.index(cur))
        except sysfs.AttrError:
            pass
        if not self.fan.writable:
            self.ctx.note_unwritable()
        row.connect("notify::selected", self._on_fan_changed)
        self._fan_row = row
        group.add(row)
        self.add(group)

    def _on_fan_changed(self, row, _param) -> None:
        idx = row.get_selected()
        if idx < 0 or idx >= len(self._fan_keys):
            return
        mode = self._fan_keys[idx]
        self.ctx.guard(
            lambda: self.fan.set(mode),
            f"Fan mode: {sysfs.FAN_MODES[mode]}",
        )
