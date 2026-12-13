#!/bin/sh
# Bind native HTTP-to-HTTPS redirects only to the existing management IPv4.
set -eu
validate() {
    listen=$1
    case "$listen" in *:443) address=${listen%:443};; *) return 1;; esac
    case "$address" in ''|*[!0-9.]*) return 1;; esac
    printf '%s\n' "$address" | awk -F. '
      NF!=4 {exit 1}
      {for(i=1;i<=4;i++)if($i !~ /^(0|[1-9][0-9]*)$/ || $i>255)exit 1}
      $1==0 || $1==127 || $1>=224 {exit 1}'
}
if [ "$#" = 2 ] && [ "$1" = --validate ]; then validate "$2"; exit; fi
[ "$#" = 0 ] || { [ "$#" = 1 ] && [ "$1" = --configure-only ]; }
[ "$(id -u)" = 0 ]
[ "$(cat /tmp/sysinfo/board_name)" = hpe,1920-24g-poe-180w ]
awk -F: '$1=="root" && $2 ~ /^\$/ {ok=1} END {exit !ok}' /etc/shadow
[ -z "$(uci changes uhttpd)" ]
[ "$(uci show uhttpd | grep -c '=uhttpd$')" = 1 ]
[ "$(uci -q get uhttpd.main)" = uhttpd ]
validate "$(uci -q get uhttpd.main.listen_https)"
http=$(uci -q get uhttpd.main.listen_http || :)
[ -z "$http" ] || [ "$http" = "$address:80" ]
if [ "$http" = "$address:80" ] && [ "$(uci -q get uhttpd.main.redirect_https)" = 1 ]; then
    echo 'Management root redirect already configured.'
    exit 0
fi
# Keep a protected one-time pre-change copy; refuse unexpected prior state.
umask 077
backup=/root/inf04-root-url-before.conf
[ ! -e "$backup" ] && [ ! -L "$backup" ]
cp /etc/config/uhttpd "$backup"
[ -n "$http" ] || uci add_list "uhttpd.main.listen_http=$address:80"
uci set uhttpd.main.redirect_https=1
uci commit uhttpd
[ "${1-}" = --configure-only ] || /etc/init.d/uhttpd restart
echo 'Management-only HTTP-to-HTTPS root navigation configured.'
