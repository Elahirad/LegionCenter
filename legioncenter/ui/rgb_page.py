"""The Keyboard RGB page: effect, brightness, speed, and per-zone colors."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GLib, Gtk  # noqa: E402

from ..backend.rgb import EFFECT_NAMES, NUM_ZONES, RgbState  # noqa: E402
from .. import settings  # noqa: E402

EFFECT_LABELS = {
    "static": "Static",
    "breath": "Breathing",
    "wave": "Wave",
    "hue": "Hue cycle (rainbow)",
}
ZONE_LABELS = ["Zone 1 (left)", "Zone 2", "Zone 3", "Zone 4 (right)"]


def _rgba(color) -> Gdk.RGBA:
    rgba = Gdk.RGBA()
    rgba.red, rgba.green, rgba.blue, rgba.alpha = (
        color[0] / 255.0,
        color[1] / 255.0,
        color[2] / 255.0,
        1.0,
    )
    return rgba


def _to_rgb(rgba: Gdk.RGBA):
    return (
        round(rgba.red * 255),
        round(rgba.green * 255),
        round(rgba.blue * 255),
    )


class RgbPage(Adw.PreferencesPage):
    def __init__(self, ctx) -> None:
        super().__init__()
        self.ctx = ctx
        self.set_title("Keyboard")
        self.set_icon_name("input-keyboard-symbolic")

        self.kb = ctx.rgb
        self.state: RgbState = settings.load_rgb()
        self.wave_direction: str = settings.load_wave_direction()
        self._apply_source = 0  # debounce handle
        self._loading = True

        self._build_effect_group()
        self._build_color_group()
        self._build_actions_group()

        self._loading = False
        self._update_visibility()

        if not self.kb.available:
            self._disable_all("No Legion RGB controller detected")

    # -- Effect / brightness / speed -----------------------------------------
    def _build_effect_group(self) -> None:
        group = Adw.PreferencesGroup()
        group.set_title("Lighting")
        pid = self.kb.product_id
        if pid:
            group.set_description(f"ITE controller 048d:{pid:04x} (4 zones)")

        # Effect
        self._effect_row = Adw.ComboRow()
        self._effect_row.set_title("Effect")
        model = Gtk.StringList()
        for name in EFFECT_NAMES:
            model.append(EFFECT_LABELS.get(name, name.title()))
        self._effect_row.set_model(model)
        if self.state.effect in EFFECT_NAMES:
            self._effect_row.set_selected(EFFECT_NAMES.index(self.state.effect))
        self._effect_row.connect("notify::selected", self._on_effect)
        group.add(self._effect_row)

        # Brightness (Low / High)
        self._bright_row = Adw.ComboRow()
        self._bright_row.set_title("Brightness")
        bmodel = Gtk.StringList()
        bmodel.append("Low")
        bmodel.append("High")
        self._bright_row.set_model(bmodel)
        self._bright_row.set_selected(0 if self.state.brightness <= 1 else 1)
        self._bright_row.connect("notify::selected", self._on_brightness)
        group.add(self._bright_row)

        # Speed (1..4) — animated effects only
        self._speed_row = Adw.SpinRow.new_with_range(1, 4, 1)
        self._speed_row.set_title("Speed")
        self._speed_row.set_subtitle("Animation speed")
        self._speed_row.set_value(self.state.speed)
        self._speed_row.connect("notify::value", self._on_speed)
        group.add(self._speed_row)

        # Wave direction — wave only
        self._dir_row = Adw.ComboRow()
        self._dir_row.set_title("Direction")
        dmodel = Gtk.StringList()
        dmodel.append("Left to right")
        dmodel.append("Right to left")
        self._dir_row.set_model(dmodel)
        self._dir_row.set_selected(0 if self.wave_direction != "rtl" else 1)
        self._dir_row.connect("notify::selected", self._on_direction)
        group.add(self._dir_row)

        self.add(group)

    # -- Colors ---------------------------------------------------------------
    def _build_color_group(self) -> None:
        group = Adw.PreferencesGroup()
        group.set_title("Zone colors")
        group.set_description("Used by Static and Breathing effects.")

        # Link toggle
        self._link_row = Adw.SwitchRow()
        self._link_row.set_title("Link all zones")
        self._link_row.set_subtitle("Set every zone to the same color")
        self._link_row.set_active(len({tuple(z) for z in self.state.zones}) == 1)
        self._link_row.connect("notify::active", lambda *_: self._update_visibility())
        group.add(self._link_row)

        self._color_buttons: list[Gtk.ColorDialogButton] = []
        self._color_rows: list[Adw.ActionRow] = []
        dialog = Gtk.ColorDialog()
        dialog.set_with_alpha(False)
        for i in range(NUM_ZONES):
            row = Adw.ActionRow()
            row.set_title(ZONE_LABELS[i])
            btn = Gtk.ColorDialogButton()
            btn.set_dialog(dialog)
            btn.set_rgba(_rgba(self.state.zones[i]))
            btn.set_valign(Gtk.Align.CENTER)
            btn.connect("notify::rgba", self._on_color, i)
            row.add_suffix(btn)
            row.set_activatable_widget(btn)
            self._color_buttons.append(btn)
            self._color_rows.append(row)
            group.add(row)

        self._color_group = group
        self.add(group)

    # -- Actions --------------------------------------------------------------
    def _build_actions_group(self) -> None:
        group = Adw.PreferencesGroup()

        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        box.set_halign(Gtk.Align.CENTER)
        box.set_margin_top(6)

        apply_btn = Gtk.Button(label="Apply")
        apply_btn.add_css_class("suggested-action")
        apply_btn.add_css_class("pill")
        apply_btn.connect("clicked", lambda *_: self._apply(now=True))
        box.append(apply_btn)

        off_btn = Gtk.Button(label="Turn off")
        off_btn.add_css_class("pill")
        off_btn.connect("clicked", self._on_off)
        box.append(off_btn)

        group.add(box)
        self.add(group)
        self._action_widgets = [apply_btn, off_btn]

    # -- Visibility rules -----------------------------------------------------
    def _update_visibility(self) -> None:
        if self._loading:
            return
        effect = self.state.effect
        animated = effect in ("wave", "hue")
        uses_color = effect in ("static", "breath")

        self._speed_row.set_visible(animated)
        self._dir_row.set_visible(effect == "wave")
        self._color_group.set_visible(uses_color)

        linked = self._link_row.get_active()
        # When linked, only show zone 1 as the master color.
        for i, row in enumerate(self._color_rows):
            row.set_visible(not linked or i == 0)
        if linked:
            self._color_rows[0].set_title("All zones")
        else:
            self._color_rows[0].set_title(ZONE_LABELS[0])

    # -- Signal handlers ------------------------------------------------------
    def _on_effect(self, row, _param) -> None:
        idx = row.get_selected()
        if 0 <= idx < len(EFFECT_NAMES):
            self.state.effect = EFFECT_NAMES[idx]
        self._update_visibility()
        self._apply()

    def _on_brightness(self, row, _param) -> None:
        self.state.brightness = 1 if row.get_selected() == 0 else 2
        self._apply()

    def _on_speed(self, row, _param) -> None:
        self.state.speed = int(row.get_value())
        self._apply()

    def _on_direction(self, row, _param) -> None:
        self.wave_direction = "rtl" if row.get_selected() == 1 else "ltr"
        self._apply()

    def _on_color(self, btn, _param, index: int) -> None:
        color = _to_rgb(btn.get_rgba())
        if self._link_row.get_active():
            self.state.zones = [color] * NUM_ZONES
            # keep the other (hidden) buttons in sync silently
            for i, b in enumerate(self._color_buttons):
                if i != index:
                    b.handler_block_by_func(self._on_color)
                    b.set_rgba(_rgba(color))
                    b.handler_unblock_by_func(self._on_color)
        else:
            self.state.zones[index] = color
        self._apply()

    def _on_off(self, _btn) -> None:
        if not self.kb.available:
            return
        self.ctx.guard(self.kb.turn_off, "Keyboard lighting off")

    # -- Apply (debounced) ----------------------------------------------------
    def _apply(self, now: bool = False) -> None:
        if self._loading or not self.kb.available:
            return
        if self._apply_source:
            GLib.source_remove(self._apply_source)
            self._apply_source = 0
        if now:
            self._do_apply()
        else:
            self._apply_source = GLib.timeout_add(120, self._do_apply)

    def _do_apply(self) -> bool:
        self._apply_source = 0
        ok = self.ctx.guard(
            lambda: self.kb.apply(self.state, self.wave_direction),
            silent=True,
        )
        if ok:
            settings.save_rgb(self.state, self.wave_direction)
        return False  # don't repeat the timeout

    # -- Disable when no device ----------------------------------------------
    def _disable_all(self, reason: str) -> None:
        for w in (
            self._effect_row,
            self._bright_row,
            self._speed_row,
            self._dir_row,
            self._link_row,
            self._color_group,
            *self._action_widgets,
        ):
            w.set_sensitive(False)
        self._effect_row.set_subtitle(reason)
