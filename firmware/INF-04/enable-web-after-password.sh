#!/bin/sh
# Future authorized operator action only; run passwd privately before this.
set -eu
[ "$(id -u)" = 0 ] || exit 1
[ "$(cat /tmp/sysinfo/board_name 2>/dev/null)" = 'hpe,1920-24g-poe-180w' ] || exit 1
awk -F: '$1 == "root" && $2 ~ /^\$/ { found=1 } END { exit !found }' /etc/shadow || {
    echo 'Set the root password privately with passwd before enabling LuCI.' >&2
    exit 1
}
# Refuse re-entry or an incomplete image before touching the active configuration.
[ -x /usr/sbin/inf04-root-url ] || exit 1
[ ! -e /root/inf04-root-url-before.conf ] && [ ! -L /root/inf04-root-url-before.conf ] || exit 1
[ -s /root/inf04/uhttpd.pending ] || exit 1
cp /root/inf04/uhttpd.pending /etc/config/uhttpd
chmod 600 /etc/config/uhttpd
# Validate and configure the native management-only redirect before web startup.
/usr/sbin/inf04-root-url --configure-only
/etc/init.d/uhttpd enable
/etc/init.d/uhttpd start
