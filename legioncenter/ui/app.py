"""Adwaita application + main window for LegionCenter."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, Gtk  # noqa: E402

from .. import APP_ID, __version__  # noqa: E402
from ..backend import sysfs  # noqa: E402
from ..backend.hidraw import HidrawError  # noqa: E402
from ..backend.rgb import RgbKeyboard, RgbUnavailable  # noqa: E402
from .power_page import PowerPage  # noqa: E402
from .rgb_page import RgbPage  # noqa: E402
from .system_page import SystemPage  # noqa: E402

WRITE_ERRORS = (sysfs.AttrError, RgbUnavailable, HidrawError)


class MainWindow(Adw.ApplicationWindow):
    """Holds shared backend handles and acts as the page context (``ctx``)."""

    def __init__(self, app: Adw.Application) -> None:
        super().__init__(application=app)
        self.set_title("LegionCenter")
        self.set_default_size(460, 720)

        # Shared backend handles used by the pages.
        self.toggles = sysfs.build_toggles()
        self.rgb = RgbKeyboard()
        self._warned_unwritable = False

        # --- widget tree -----------------------------------------------------
        self.toast_overlay = Adw.ToastOverlay()
        self.set_content(self.toast_overlay)

        toolbar = Adw.ToolbarView()
        self.toast_overlay.set_child(toolbar)

        # Permission warning banner — created before the pages, because a page
        # may call note_unwritable() while it is being built.
        self.banner = Adw.Banner()
        self.banner.set_title(
            "Some controls need permission. Install the udev rules to enable them."
        )
        self.banner.set_button_label("How to fix")
        self.banner.connect("button-clicked", self._on_fix_clicked)
        self.banner.set_revealed(False)

        self.stack = Adw.ViewStack()
        self.stack.add_titled_with_icon(
            PowerPage(self), "power", "Power", "power-profile-performance-symbolic"
        )
        self.stack.add_titled_with_icon(
            RgbPage(self), "keyboard", "Keyboard", "input-keyboard-symbolic"
        )
        self.stack.add_titled_with_icon(
            SystemPage(self), "system", "System", "preferences-system-symbolic"
        )

        header = Adw.HeaderBar()
        switcher = Adw.ViewSwitcher()
        switcher.set_stack(self.stack)
        switcher.set_policy(Adw.ViewSwitcherPolicy.WIDE)
        header.set_title_widget(switcher)
        header.pack_end(self._build_menu())
        toolbar.add_top_bar(header)
        toolbar.add_top_bar(self.banner)

        toolbar.set_content(self.stack)

        switcher_bar = Adw.ViewSwitcherBar()
        switcher_bar.set_stack(self.stack)
        toolbar.add_bottom_bar(switcher_bar)

        # Collapse to the bottom switcher bar when the window is narrow.
        breakpoint_ = Adw.Breakpoint.new(
            Adw.BreakpointCondition.parse("max-width: 500sp")
        )
        breakpoint_.add_setter(switcher, "visible", False)
        breakpoint_.add_setter(switcher_bar, "reveal", True)
        self.add_breakpoint(breakpoint_)

    # -- page-facing helpers (the "ctx" API) ---------------------------------
    def toast(self, message: str, timeout: int = 3) -> None:
        t = Adw.Toast.new(message)
        t.set_timeout(timeout)
        self.toast_overlay.add_toast(t)

    def guard(self, fn, success_msg: str | None = None, silent: bool = False) -> bool:
        """Run a hardware write, surfacing failures as toasts. Returns success."""
        try:
            fn()
        except WRITE_ERRORS as exc:
            if not silent:
                self.toast(str(exc))
            return False
        except Exception as exc:  # defensive: never crash on a bad write
            if not silent:
                self.toast(f"Unexpected error: {exc}")
            return False
        if success_msg and not silent:
            self.toast(success_msg)
        return True

    def note_unwritable(self) -> None:
        if self._warned_unwritable:
            return
        self._warned_unwritable = True
        self.banner.set_revealed(True)

    # -- menu / dialogs -------------------------------------------------------
    def _build_menu(self) -> Gtk.MenuButton:
        menu = Gio.Menu()
        menu.append("About LegionCenter", "win.about")
        btn = Gtk.MenuButton()
        btn.set_icon_name("open-menu-symbolic")
        btn.set_menu_model(menu)

        action = Gio.SimpleAction.new("about", None)
        action.connect("activate", lambda *_: self._show_about())
        self.add_action(action)
        return btn

    def _show_about(self) -> None:
        about = Adw.AboutDialog()
        about.set_application_name("LegionCenter")
        about.set_application_icon(APP_ID)
        about.set_version(__version__)
        about.set_developer_name("LegionCenter")
        about.set_comments(
            "Control battery conservation, performance profile, fan mode, "
            "keyboard RGB, and other ACPI features on Lenovo Legion laptops."
        )
        about.set_license_type(Gtk.License.MIT_X11)
        about.present(self)

    def _on_fix_clicked(self, _banner) -> None:
        dialog = Adw.AlertDialog()
        dialog.set_heading("Grant hardware access")
        dialog.set_body(
            "LegionCenter needs write access to root-owned kernel files.\n\n"
            "From the project folder, run:\n\n"
            "    sudo ./install.sh\n\n"
            "This installs udev rules that give your user group access, then "
            "you can log out and back in (or replug) — no root needed after that."
        )
        dialog.add_response("ok", "Got it")
        dialog.set_default_response("ok")
        dialog.present(self)


class LegionCenterApp(Adw.Application):
    def __init__(self) -> None:
        super().__init__(
            application_id=APP_ID,
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )
        self._window: MainWindow | None = None

    def do_activate(self) -> None:
        if self._window is None:
            self._window = MainWindow(self)
        self._window.present()


def run() -> int:
    # Re-apply the saved RGB profile at launch so the UI matches the hardware.
    app = LegionCenterApp()
    return app.run(None)
