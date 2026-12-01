#!/bin/sh
# On Spot's Orin, as root: add a WPA2/WPA3-Personal Wi-Fi network for the Orin to join, ahead of campus
# Wi-Fi when both are in range. Run it from the Mac, in the separate Terminal app:
#   ssh -t ADMIN@ORIN_ADDRESS sudo sh /home/opendubs/opendubs-spot/orin/add-wifi.sh SSID [PRIORITY]
# It asks for the Wi-Fi password on that terminal, without echoing it. The password goes only into
# NetworkManager's root-only file for that network: never into an argument, the environment or a repo.
#
# Adding it changes nothing at once: an Orin already on another network stays there. It joins SSID the
# next time it connects (a reboot, or the old network out of range), or straight away with
#   ssh -t ADMIN@ORIN_ADDRESS sudo nmcli con up SSID
# which drops every SSH session over the old network, the player's included, so Spot sits first.
# PRIORITY is 10 by default; campus Wi-Fi is 0. Running it again replaces that network's password.
set -eu
[ "$(id -u)" = 0 ] || { echo "refused: run it with sudo" >&2; exit 1; }
[ $# -ge 1 ] || { echo "usage: $0 SSID [PRIORITY]" >&2; exit 1; }
SSID=$1 PRIO=${2:-10}
echo "$SSID" | grep -Eq '^[A-Za-z0-9 ._-]{1,32}$' || { echo "refused: an SSID of letters, digits, space . _ -" >&2; exit 1; }
echo "$PRIO" | grep -Eq '^[0-9]{1,3}$' || { echo "refused: PRIORITY is a number" >&2; exit 1; }
FILE="/etc/NetworkManager/system-connections/$SSID.nmconnection"

printf 'Wi-Fi password for %s: ' "$SSID"
stty -echo; IFS= read -r PSK; stty echo; echo
[ ${#PSK} -ge 8 ] || { echo "refused: a WPA password is at least 8 characters" >&2; exit 1; }

umask 077
cat > "$FILE" <<EOF
[connection]
id=$SSID
type=wifi
interface-name=wlan0
autoconnect=true
autoconnect-priority=$PRIO

[wifi]
mode=infrastructure
ssid=$SSID

[wifi-security]
key-mgmt=wpa-psk
psk=$PSK

[ipv4]
method=auto

[ipv6]
method=auto
EOF
unset PSK
chown root:root "$FILE"
chmod 600 "$FILE"
nmcli con reload
nmcli -f NAME,AUTOCONNECT,AUTOCONNECT-PRIORITY con show | grep -E "^($SSID|NAME) " || true
echo "Done. The Orin joins $SSID next time it connects, or now with: sudo nmcli con up \"$SSID\""
