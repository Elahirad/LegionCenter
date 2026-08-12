<div align="center">

# LegionCenter

### A native Linux control center for Lenovo Legion laptops

**Battery conservation · Performance profiles · Fan mode · 4-zone keyboard RGB · Fn-lock · USB · Camera**

Control all the ACPI / firmware features your Legion's kernel exposes — the ones
Windows' *Lenovo Vantage* / *Legion Toolkit* give you but Ubuntu doesn't — from a
clean **GTK4 / libadwaita** app that feels at home on GNOME.

[![License: MIT](https://img.shields.io/github/license/Elahirad/LegionCenter?color=blue)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776ab?logo=python&logoColor=white)](https://www.python.org/)
![Platform: Linux](https://img.shields.io/badge/platform-Linux-333?logo=linux&logoColor=white)
![UI: GTK4 · libadwaita](https://img.shields.io/badge/UI-GTK4%20%C2%B7%20libadwaita-4a86cf)
![Made for: Lenovo Legion](https://img.shields.io/badge/for-Lenovo%20Legion-e2231a)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

<img src="docs/preview.svg" alt="LegionCenter interface preview: Power page (performance profile, battery conservation, fan mode), Keyboard page (4-zone RGB effects and colors), and System page (Fn lock, USB charging, camera power)" width="100%">

</div>

> **TL;DR** — Lenovo Legion controls for Linux: cap your battery charge, switch
> performance/thermal profiles, set your 4-zone RGB keyboard, toggle Fn-lock,
> always-on USB and the webcam — no root at runtime, no Windows, no reboot.

---

## Table of contents

- [Features](#features)
- [Interface preview](#interface-preview)
- [How it works](#how-it-works)
- [Requirements](#requirements)
- [Installation](#installation)
- [Usage](#usage)
- [Tested devices](#tested-devices)
- [Compatibility](#compatibility)
- [Troubleshooting](#troubleshooting)
- [Alternatives & related projects](#alternatives--related-projects)
- [Contributing](#contributing)
- [License](#license)

---

## Features

Every control LegionCenter currently exposes:

### 🔋 Power & battery
- **Battery conservation mode** — cap charging at ~55–60 % to prolong battery lifespan (great when docked/plugged in all day).
- **Performance / thermal profile** — switch between **Quiet**, **Balanced**, **Performance** and **Custom** (the Fn+Q modes), via the kernel `platform_profile`.
- **Fan mode** — ideapad fan mode control for models that expose it.
- **Battery info** — live charge %, charging status and cycle count (read-only).

### ⌨️ Keyboard RGB (4-zone, ITE 8295)
- **Effects** — Static, **Breathing**, **Wave**, and **Hue-cycle (rainbow)**.
- **Per-zone colors** — independent color for each of the 4 keyboard zones, with a **“link all zones”** mode for a single color.
- **Brightness** (Low / High) and **animation speed** (1–4).
- **Wave direction** (left-to-right / right-to-left).
- **Live preview** — changes apply to the keyboard as you tweak them.
- **Turn off** the backlight in one click.
- **Remembers your lighting** and can **re-apply it at login** (optional autostart).

### 🖥️ System
- **Fn lock** — use F1–F12 as function keys without holding Fn.
- **Always-on USB charging** — keep the USB port powered while the laptop sleeps.
- **Camera power** — hardware toggle for the built-in webcam.
- **Fn-lock indicator LED**.

### ✨ Design & safety
- **Native GTK4 / libadwaita** UI — light & dark, adaptive layout.
- **Runs unprivileged** — udev rules grant access, so the GUI never runs as root.
- **Fails gracefully** — unsupported controls are greyed out; write errors show a toast instead of crashing.
- **No heavy dependencies** — pure Python 3 + your system's PyGObject. No pyusb, no Electron, nothing from `pip`.

---

## Interface preview

The three pages — **Power**, **Keyboard** and **System**:

<div align="center">
<img src="docs/preview.svg" alt="LegionCenter Power, Keyboard and System pages" width="90%">
</div>

*(Illustration. Running on real hardware it uses your system's Adwaita theme.
Regenerate with `python3 docs/make_preview.py`.)*

---

## How it works

Everything is driven through interfaces the Linux kernel **already** exposes on
Legion laptops (`ideapad_laptop`, `lenovo-wmi-gamezone`, the ACPI
`platform_profile`, and the LED/HID subsystems):

| Feature | Kernel interface |
|---|---|
| Performance / thermal mode | `/sys/firmware/acpi/platform_profile` |
| Battery conservation | `/sys/bus/platform/drivers/ideapad_acpi/VPC2004:*/conservation_mode` |
| Fan mode | `…/VPC2004:*/fan_mode` |
| Fn lock / USB / camera | `…/VPC2004:*/{fn_lock,usb_charging,camera_power}` |
| Fn-lock LED | `/sys/class/leds/platform::fnlock/brightness` |
| Keyboard RGB | HID feature report → `/dev/hidrawN` (ITE 8295, `048d:c955`) |

The RGB keyboard has **no kernel LED interface** — LegionCenter drives it with a
raw **33-byte HID feature report** (report id `0xCC`) sent via the
`HIDIOCSFEATURE` ioctl. That means **no pyusb and no detaching the kernel HID
driver**. Protocol reference: Shara's [`l5p-kbl`](https://github.com/imShara/l5p-kbl)
and [OpenRGB](https://openrgb.org/).

All of these nodes are root-owned. Rather than run the GUI as root, the installer
ships **udev rules** that grant your user access, so the app runs unprivileged.

---

## Requirements

- A **Lenovo Legion** (or ideapad-based) laptop — see [Tested devices](#tested-devices).
- **Linux** with a reasonably recent kernel (`ideapad_laptop` + `platform_profile`).
- **Python 3.10+**
- **GTK 4 + libadwaita** GObject bindings — on Ubuntu / GNOME these are already installed:

  ```sh
  sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1
  ```

No Python packages need to be installed with `pip`.

---

## Installation

```sh
git clone https://github.com/Elahirad/LegionCenter.git
cd LegionCenter
sudo ./install.sh
```

The installer:

- installs **udev rules** + a small permissions helper,
- installs a launcher at `/usr/local/bin/legioncenter`, a desktop entry and an icon,
- adds you to a `legioncenter` group,
- and **grants your current session immediate access** (no reboot/logout needed).

Then launch **LegionCenter** from your app grid, or run `legioncenter`.

> If a control stays greyed out with a permission banner, log out and back in
> once so the group membership applies (or just re-run `sudo ./install.sh`).

### Run without installing

```sh
python3 -m legioncenter
```

Hardware writes will need permission — run the installer first, or (not
recommended on Wayland) launch with `sudo`.

### Uninstall

```sh
sudo ./uninstall.sh
```

Your settings in `~/.config/legioncenter/` are kept.

---

## Usage

| Action | How |
|---|---|
| Launch the GUI | App grid → **LegionCenter**, or `legioncenter` |
| Re-apply saved RGB (login/scripts) | `legioncenter --apply-saved` |
| Print version | `legioncenter --version` |

RGB settings are saved to `~/.config/legioncenter/config.json`. The optional
autostart entry runs `legioncenter --apply-saved` at login so your lighting is
restored automatically.

---

## Tested devices

> Legend: ✅ fully working · 🟡 partial · ❔ untested but expected to work · ❌ not working

| Model | BIOS id | Kernel | RGB controller | Status | Reported by |
|---|---|---|---|---|---|
| **Legion 5 15ARH05H** | `82B1` | 7.0 | ITE 8295 (`048d:c955`) | ✅ **Fully working** | [@Elahirad](https://github.com/Elahirad) |

Running a different Legion? **Please [open a Device support report](https://github.com/Elahirad/LegionCenter/issues/new?template=device-support.yml)**
or send a PR adding your row — it's the most useful contribution you can make.
See [CONTRIBUTING.md](CONTRIBUTING.md) for the (read-only, safe) commands to gather the details.

---

## Compatibility

- **Battery/profile/system toggles** work on most laptops handled by the
  `ideapad_laptop` driver, including many **Legion** and **IdeaPad** models.
- **Performance mode** requires the kernel `platform_profile` interface
  (present on modern kernels; backed by `lenovo-wmi-gamezone` on recent Legions).
- **Keyboard RGB** targets the **4-zone ITE 8295** controller (`048d:c955` /
  `c965` and siblings). **Per-key RGB** keyboards use a different controller and
  are **not** supported yet.
- This model exposes only the **binary conservation mode** (~60 % cap), not an
  arbitrary charge-limit percentage.

---

## Troubleshooting

<details>
<summary><strong>Controls are greyed out / a permission banner appears</strong></summary>

The udev rules aren't active for your session yet. Re-run `sudo ./install.sh`
(it grants immediate access), or log out and back in so the `legioncenter`
group applies.
</details>

<details>
<summary><strong>The RGB keyboard doesn't respond</strong></summary>

- Confirm the controller: `lsusb | grep -i 048d` — you should see an *ITE Device*.
- Make sure `/dev/hidraw*` for that device is accessible (the udev rule adds a
  `uaccess`/group ACL). Re-plug or re-run the installer.
- If your product id isn't in the list, add it to `PRODUCTS` in
  [`legioncenter/backend/rgb.py`](legioncenter/backend/rgb.py) and to the udev
  rules, then open an issue/PR.
</details>

<details>
<summary><strong>“No module named gi” / GTK errors</strong></summary>

Install the bindings: `sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1`.
</details>

<details>
<summary><strong>Performance mode has no “Performance” option</strong></summary>

Your kernel's `platform_profile_choices` differ. LegionCenter shows whatever the
kernel offers (`cat /sys/firmware/acpi/platform_profile_choices`).
</details>

---

## Alternatives & related projects

If LegionCenter doesn't fit your model, these are worth a look:

- **[LenovoLegionLinux](https://github.com/johnfanv2/LenovoLegionLinux)** — kernel module + tools for a wider range of Legion features (fan curves, etc.).
- **[l5p-kbl](https://github.com/imShara/l5p-kbl)** — the CLI RGB reference this project's protocol is based on.
- **[OpenRGB](https://openrgb.org/)** — universal RGB control across many devices.
- **[ideapad-cm](https://github.com/kmshr/ideapad-cm)** / `ideapad_acpi` sysfs — the underlying battery/conservation interface.

LegionCenter's goal is a **single, native, unprivileged GUI** that ties the
common Legion controls together on GNOME.

---

## Contributing

Contributions are very welcome — especially **new tested devices** and
**RGB controller support**. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE) © 2026 Ali Elahirad.

---

<div align="center">

**Keywords:** Lenovo Legion Linux · Legion 5 Linux · Legion RGB keyboard Linux ·
ITE 8295 Linux · battery conservation mode Ubuntu · Lenovo Vantage Linux
alternative · Legion Toolkit Linux · ideapad_laptop GUI · platform_profile GUI ·
GTK4 libadwaita hardware control · Legion fan control Linux · GNOME Legion control center

</div>
