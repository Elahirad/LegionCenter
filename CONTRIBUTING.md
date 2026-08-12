# Contributing to LegionCenter

Thanks for helping improve LegionCenter! Contributions of all kinds are
welcome — bug reports, new tested devices, protocol fixes, and features.

## Reporting a new device / adding it to the tested list

The most valuable contribution is confirming whether LegionCenter works on your
Legion model. Please open a **Device support** issue (there's a template) or a
PR that adds a row to the *Tested devices* table in the README.

Useful information to include (all read-only, safe to run):

```sh
# Model + BIOS id
cat /sys/class/dmi/id/product_name /sys/class/dmi/id/product_version

# Which knobs the kernel exposes
ls /sys/bus/platform/drivers/ideapad_acpi/VPC*/ 2>/dev/null
cat /sys/firmware/acpi/platform_profile_choices 2>/dev/null

# RGB controller (if any)
for h in /sys/class/hidraw/hidraw*; do
  grep -H HID_NAME "$h/device/uevent" 2>/dev/null
done
lsusb | grep -i "048d"
```

Then note which features worked, which didn't, and your kernel version
(`uname -r`).

## Adding support for a new RGB controller

RGB keyboards use different HID protocols per controller. The current
implementation targets the **ITE 8295** 4-zone controller (`048d:c955` /
`c965`). If your keyboard uses a different product id:

1. Add the id to `PRODUCTS` in [`legioncenter/backend/rgb.py`](legioncenter/backend/rgb.py).
2. Add it to the udev rules in [`data/udev/99-legioncenter.rules`](data/udev/99-legioncenter.rules).
3. If the report layout differs, adjust `RgbKeyboard.build_report`.

Please credit the protocol reference you used.

## Development

```sh
git clone https://github.com/Elahirad/LegionCenter.git
cd LegionCenter
python3 -m legioncenter        # run in place (writes need install.sh first)
```

The code is plain Python 3 + PyGObject (GTK 4 / libadwaita) — no build step.

- Backend logic lives in `legioncenter/backend/` and must not import GTK.
- UI lives in `legioncenter/ui/`.
- Keep hardware writes funneled through the `ctx.guard()` helper so failures
  surface as toasts instead of crashes.

Before opening a PR:

```sh
python3 -m compileall legioncenter
ruff check .    # if you have ruff installed
```

## Code of conduct

Be kind and constructive. This is a hobby project maintained in spare time.

## License

By contributing you agree that your contributions are licensed under the
project's [MIT License](LICENSE).
