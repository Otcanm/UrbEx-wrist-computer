#!/bin/bash
# Make the Urbex Wrist Computer start by itself every time the Pi powers on.
#
#   sudo ./install_autoboot.sh              install and start it now
#   sudo ./install_autoboot.sh --no-start   install; it starts at the next power on
#   sudo ./install_autoboot.sh --remove     stop it starting at power on
#   ./install_autoboot.sh --dry-run         print the service it would install, change nothing
#
# Run it from inside the urbex_wrist_computer_v10_6 folder (or anywhere: it finds the program
# in the folder above this script). It runs the program as the user who called sudo.
set -euo pipefail

SERVICE=urbex-wrist
UNIT_PATH=/etc/systemd/system/$SERVICE.service
UDEV_RULE=/etc/udev/rules.d/99-urbex-uinput.rules
SUDOERS=/etc/sudoers.d/urbex-wrist-shutdown
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DIR="$(cd "$HERE/.." && pwd)"
PROGRAM="$DIR/urbex_wrist_computer_v10_6.py"
# Sense HAT (framebuffer + joystick + I2C), GPIO, ESP32 gateway (serial), audio, keyboard mode (uinput)
WANT_GROUPS="video input i2c gpio spi dialout audio"

MODE=install
START=yes
for arg in "$@"; do
    case "$arg" in
        --dry-run) MODE=dry ;;
        --remove|--uninstall) MODE=remove ;;
        --no-start) START=no ;;
        -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
        *) echo "unknown option: $arg (try --help)" >&2; exit 2 ;;
    esac
done

if [ "$MODE" = remove ]; then
    [ "$(id -u)" -eq 0 ] || { echo "run with sudo: sudo $0 --remove" >&2; exit 1; }
    systemctl disable --now "$SERVICE" 2>/dev/null || true
    rm -f "$UNIT_PATH" "$SUDOERS"
    systemctl daemon-reload
    echo "Removed: the wrist computer no longer starts at power on."
    echo "(The keyboard-mode rule $UDEV_RULE was left in place; it is harmless.)"
    exit 0
fi

# Who to run as: the person who typed sudo, not root (data goes in their ~/urbex_data).
RUN_USER="${URBEX_USER:-${SUDO_USER:-$(id -un)}}"
if [ "$RUN_USER" = root ]; then
    echo "Run this as your normal user with sudo (sudo $0), not from a root shell." >&2
    echo "Or name the user: sudo URBEX_USER=pi $0" >&2
    exit 1
fi
RUN_GROUP="$(id -gn "$RUN_USER")"
RUN_HOME="$(getent passwd "$RUN_USER" | cut -d: -f6)"

[ -f "$PROGRAM" ] || { echo "can't find $PROGRAM" >&2; exit 1; }

# Use the venv from the setup notes if it exists, otherwise the system Python.
if [ -n "${URBEX_PYTHON:-}" ]; then
    PYTHON="$URBEX_PYTHON"
elif [ -x "$RUN_HOME/urbexenv/bin/python" ]; then
    PYTHON="$RUN_HOME/urbexenv/bin/python"
else
    PYTHON="$(command -v python3)"
fi

# Only groups that exist on this Pi (systemd refuses to start a service naming a missing group).
GROUPS_FOUND=""
for g in $WANT_GROUPS; do
    if getent group "$g" >/dev/null; then GROUPS_FOUND="$GROUPS_FOUND $g"; fi
done
GROUPS_FOUND="${GROUPS_FOUND# }"

render() {
    sed -e "s|@USER@|$RUN_USER|g" -e "s|@GROUP@|$RUN_GROUP|g" -e "s|@GROUPS@|$GROUPS_FOUND|g" \
        -e "s|@HOME@|$RUN_HOME|g" -e "s|@PYTHON@|$PYTHON|g" -e "s|@DIR@|$DIR|g" \
        "$HERE/urbex-wrist.service"
}

if [ "$MODE" = dry ]; then
    render
    exit 0
fi

[ "$(id -u)" -eq 0 ] || { echo "run with sudo: sudo $0" >&2; exit 1; }

echo "Program: $PROGRAM"
echo "Python:  $PYTHON"
echo "User:    $RUN_USER (data in $RUN_HOME/urbex_data)"

# Hardware checks: warn, don't stop (the service keeps retrying until they are fixed).
[ -e /dev/i2c-1 ] || echo "WARNING: /dev/i2c-1 missing. Turn on I2C: sudo raspi-config -> Interface Options -> I2C"
"$PYTHON" -c "import sense_hat" 2>/dev/null || echo "WARNING: $PYTHON can't import sense_hat (setup notes section 1)"

mkdir -p /etc/udev/rules.d /etc/modules-load.d /etc/sudoers.d /etc/systemd/system

# Same groups for the user, so running it by hand from a terminal works too.
for g in $GROUPS_FOUND; do
    id -nG "$RUN_USER" | tr ' ' '\n' | grep -qx "$g" || usermod -aG "$g" "$RUN_USER"
done

# Keyboard mode (Y) needs /dev/uinput, which only root can open by default.
echo 'KERNEL=="uinput", SUBSYSTEM=="misc", GROUP="input", MODE="0660", OPTIONS+="static_node=uinput"' > "$UDEV_RULE"
modprobe uinput 2>/dev/null || true
echo uinput > /etc/modules-load.d/urbex-uinput.conf
udevadm control --reload-rules && udevadm trigger --subsystem-match=misc 2>/dev/null || true

# Holding the joystick to shut down runs "sudo shutdown -h now": allow just that, with no password.
SHUTDOWN_BIN="$(command -v shutdown || echo /usr/sbin/shutdown)"
echo "$RUN_USER ALL=(root) NOPASSWD: $SHUTDOWN_BIN" > "$SUDOERS.tmp"
chmod 0440 "$SUDOERS.tmp"
if visudo -cf "$SUDOERS.tmp" >/dev/null; then mv "$SUDOERS.tmp" "$SUDOERS"; else rm -f "$SUDOERS.tmp"; echo "WARNING: sudoers rule not added"; fi

render > "$UNIT_PATH"
chmod 0644 "$UNIT_PATH"
systemctl daemon-reload
systemctl enable "$SERVICE" >/dev/null
echo "Installed: the wrist computer now starts at every power on."

if [ "$START" = yes ]; then
    systemctl restart "$SERVICE"
    sleep 3
    if systemctl is-active --quiet "$SERVICE"; then
        echo "Running now. Watch it with: journalctl -u $SERVICE -f"
    else
        echo "It did not stay running. See why with: journalctl -u $SERVICE -n 40"
        exit 1
    fi
fi
