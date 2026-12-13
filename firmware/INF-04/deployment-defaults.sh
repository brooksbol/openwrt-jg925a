#!/bin/sh
# Future private image first boot only. No password/private key is embedded.
set -eu
[ "$(cat /tmp/sysinfo/board_name 2>/dev/null)" = 'hpe,1920-24g-poe-180w' ] || exit 1
[ -s /etc/dropbear/authorized_keys ] || exit 1
[ "$(uci -q get dropbear.main)" = 'dropbear' ] || exit 1
chmod 700 /etc/dropbear
chmod 600 /etc/dropbear/authorized_keys
uci set dropbear.main.PasswordAuth='off'
uci set dropbear.main.RootPasswordAuth='off'
uci set dropbear.main.enable='1'
uci -q delete network.globals.ula_prefix || :
uci commit network
uci commit dropbear
/etc/init.d/dropbear enable
/etc/init.d/poe enable
/etc/init.d/uhttpd disable
/etc/init.d/sysntpd disable
# Explicit starts cover the first RAM boot before newly enabled links are iterated.
for service in inf04-fan inf04-poe-led; do
    [ ! -x "/etc/init.d/$service" ] || {
        "/etc/init.d/$service" enable
        "/etc/init.d/$service" start
    }
done
exit 0
