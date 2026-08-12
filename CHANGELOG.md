# Changelog

All notable changes to LegionCenter are documented here.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-08-12

### Added
- **Performance mode** control (Quiet / Balanced / Performance / Custom) via the
  kernel `platform_profile` interface (`lenovo-wmi-gamezone`).
- **Battery conservation mode** toggle (`ideapad_laptop` `conservation_mode`).
- **4-zone keyboard RGB** control for the ITE 8295 controller (`048d:c9xx`):
  Static, Breathing, Wave and Hue-cycle effects, per-zone colors, linked-zone
  mode, brightness and animation speed, driven via a raw HID feature report
  (`HIDIOCSFEATURE`) — no pyusb, no kernel-driver detaching.
- **Fan mode** (ideapad) control.
- **Fn lock**, **always-on USB charging**, **camera power**, and **Fn-lock LED**
  toggles.
- Read-only **battery info** (capacity, charge status).
- Persistent settings in `~/.config/legioncenter/config.json` and optional
  `--apply-saved` autostart entry to restore lighting at login.
- udev rules + permissions helper so the app runs unprivileged, plus
  `install.sh` / `uninstall.sh`, a desktop entry and an icon.

[1.0.0]: https://github.com/Elahirad/LegionCenter/releases/tag/v1.0.0
