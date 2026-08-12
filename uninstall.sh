#!/usr/bin/env bash
# Remove everything install.sh added (keeps your ~/.config/legioncenter settings).
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
    exec sudo -E bash "$0" "$@"
fi

TARGET_USER="${SUDO_USER:-$(logname 2>/dev/null || true)}"

echo ">> Removing LegionCenter system files"
rm -f /etc/udev/rules.d/99-legioncenter.rules
rm -f /usr/lib/udev/legioncenter-perms
rm -f /usr/local/bin/legioncenter
rm -f /usr/local/share/applications/legioncenter.desktop
rm -f /usr/local/share/icons/hicolor/scalable/apps/io.github.legioncenter.LegionCenter.svg

if [[ -n "${TARGET_USER}" && "${TARGET_USER}" != "root" ]]; then
    USER_HOME="$(getent passwd "${TARGET_USER}" | cut -d: -f6)"
    rm -f "${USER_HOME}/.config/autostart/legioncenter-autostart.desktop"
fi

udevadm control --reload || true
update-desktop-database /usr/local/share/applications 2>/dev/null || true

echo ">> Done. The '${TARGET_USER}' user is still in the 'legioncenter' group;"
echo "   remove it with:  sudo gpasswd -d ${TARGET_USER:-<user>} legioncenter"
echo "   and delete the group with: sudo groupdel legioncenter"
