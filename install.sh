#!/usr/bin/env bash
# LegionCenter installer.
# Installs udev rules, a permissions helper, a launcher, desktop entry and icon,
# then grants the current user immediate access (no logout/reboot required).
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GROUP=legioncenter

# --- must be root -----------------------------------------------------------
if [[ $EUID -ne 0 ]]; then
    echo "This installer needs root. Re-running with sudo..." >&2
    exec sudo -E bash "$0" "$@"
fi

# The unprivileged user we are installing for.
TARGET_USER="${SUDO_USER:-$(logname 2>/dev/null || true)}"
if [[ -z "${TARGET_USER}" || "${TARGET_USER}" == "root" ]]; then
    echo "WARNING: could not determine your normal username; skipping group add." >&2
fi

echo ">> Installing LegionCenter from ${PROJECT_DIR}"

# --- 1. group ---------------------------------------------------------------
if ! getent group "${GROUP}" >/dev/null; then
    echo ">> Creating group '${GROUP}'"
    groupadd --system "${GROUP}"
fi
if [[ -n "${TARGET_USER}" && "${TARGET_USER}" != "root" ]]; then
    echo ">> Adding '${TARGET_USER}' to group '${GROUP}'"
    usermod -aG "${GROUP}" "${TARGET_USER}"
fi

# --- 2. permissions helper --------------------------------------------------
install -Dm755 "${PROJECT_DIR}/data/udev/legioncenter-perms" \
    /usr/lib/udev/legioncenter-perms

# --- 3. udev rules ----------------------------------------------------------
install -Dm644 "${PROJECT_DIR}/data/udev/99-legioncenter.rules" \
    /etc/udev/rules.d/99-legioncenter.rules

# --- 4. launcher ------------------------------------------------------------
echo ">> Installing launcher /usr/local/bin/legioncenter"
cat > /usr/local/bin/legioncenter <<EOF
#!/bin/sh
exec python3 -m legioncenter "\$@"
EOF
sed -i "1a export PYTHONPATH=\"${PROJECT_DIR}\${PYTHONPATH:+:\$PYTHONPATH}\"" \
    /usr/local/bin/legioncenter
chmod 755 /usr/local/bin/legioncenter

# --- 5. desktop entry + icon ------------------------------------------------
install -Dm644 "${PROJECT_DIR}/data/applications/legioncenter.desktop" \
    /usr/local/share/applications/legioncenter.desktop
install -Dm644 \
    "${PROJECT_DIR}/data/icons/hicolor/scalable/apps/io.github.legioncenter.LegionCenter.svg" \
    /usr/local/share/icons/hicolor/scalable/apps/io.github.legioncenter.LegionCenter.svg
update-desktop-database /usr/local/share/applications 2>/dev/null || true
gtk-update-icon-cache -f /usr/local/share/icons/hicolor 2>/dev/null || true

# Optional: re-apply saved RGB at login.
if [[ -n "${TARGET_USER}" && "${TARGET_USER}" != "root" ]]; then
    USER_HOME="$(getent passwd "${TARGET_USER}" | cut -d: -f6)"
    if [[ -n "${USER_HOME}" ]]; then
        install -Dm644 -o "${TARGET_USER}" -g "${TARGET_USER}" \
            "${PROJECT_DIR}/data/applications/legioncenter-autostart.desktop" \
            "${USER_HOME}/.config/autostart/legioncenter-autostart.desktop"
    fi
fi

# --- 6. reload udev and apply to already-present devices --------------------
echo ">> Reloading udev rules"
udevadm control --reload
udevadm trigger --subsystem-match=hidraw
udevadm trigger --subsystem-match=platform
udevadm trigger --subsystem-match=platform-profile
udevadm trigger --subsystem-match=leds

# --- 7. immediate access for the current session ----------------------------
# Group membership only takes effect on next login, so also chown the live
# nodes to the target user right now.
if [[ -n "${TARGET_USER}" && "${TARGET_USER}" != "root" ]]; then
    echo ">> Granting '${TARGET_USER}' immediate access to current nodes"
    fix() { [[ -e "$1" ]] && chown "${TARGET_USER}" "$1" 2>/dev/null && chmod u+w "$1" 2>/dev/null || true; }

    for d in /sys/bus/platform/drivers/ideapad_acpi/VPC2004:*; do
        for a in conservation_mode fan_mode fn_lock usb_charging camera_power; do
            fix "$d/$a"
        done
    done
    fix /sys/firmware/acpi/platform_profile
    fix /sys/class/leds/platform::fnlock/brightness

    # hidraw: grant an ACL to the user for the current nodes (uaccess handles
    # future re-plugs / logins).
    for h in /sys/class/hidraw/hidraw*; do
        uev="$h/device/uevent"
        if grep -q "HID_ID=.*048D:0000C9\|HID_ID=.*048D:0000C100" "$uev" 2>/dev/null; then
            node="/dev/$(basename "$h")"
            setfacl -m "u:${TARGET_USER}:rw" "$node" 2>/dev/null \
                || { chgrp "${GROUP}" "$node"; chmod g+rw "$node"; }
        fi
    done
fi

echo
echo ">> Done. LegionCenter is installed."
echo "   Launch it from your app grid or run: legioncenter"
echo "   (If any control is greyed out, log out and back in once so the"
echo "    '${GROUP}' group membership takes effect.)"
