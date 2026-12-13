#!/bin/sh
# JG925A physical port17 / DSA port16: one reversible indicator-only test.
# No global LED enable, GPIO, power, networking, fan or boot configuration writes.
set -eu
encode() {
    word=$1 mode=$2
    [ "${#word}" = 10 ] || return 1
    case "$word" in 0x*) digits=${word#0x};; *) return 1;; esac
    case "$digits" in *[!0-9a-fA-F]*) return 1;; esac
    case "$mode" in 0|5) ;; *) return 1;; esac
    printf '0x%08x\n' "$(( (word & ~448) | (mode << 6) ))"
}
if [ "$#" = 3 ] && [ "$1" = --encode ]; then
    encode "$2" "$3"; exit
fi
[ "$#" = 0 ] || exit 2
[ "$(id -u)" = 0 ]
[ "$(cat /tmp/sysinfo/board_name)" = 'hpe,1920-24g-poe-180w' ]
[ "$(cat /sys/class/net/lan17/phys_port_name)" = p16 ]
[ "$(ubus -t 2 call poe info | jsonfilter -e '@.ports.lan17.status')" = 'Delivering power' ]
base=/sys/kernel/debug/rtl838x/led
file=$base/led_sw_p_ctrl.16
original=$(cat "$file")
# Fixed known precondition: no existing software modes for this port.
[ "$original" = 0x00000000 ]
enables=$(cat "$base/led2_sw_p_en_ctrl")
encode "$enables" 0 >/dev/null
[ "$((enables & 65536))" = 65536 ]
armed=0
restore() {
    [ "$armed" = 1 ] || return 0
    current=$(cat "$file") || return 1
    encode "$current" 0 >/dev/null || return 1
    # Restore only our own entity2 setting, preserving concurrent other LED fields.
    [ "$((current & 448))" = 320 ] || {
        echo LED_TEST_OWNERSHIP_CHANGED_NOT_OVERWRITTEN >&2; return 1;
    }
    value=$(encode "$current" 0) || return 1
    printf '%s\n' "$value" > "$file" || return 1
    [ "$(cat "$file")" = "$value" ] || return 1
    armed=0
    echo LED_TEST_ENTITY2_RESTORED
}
trap 'restore || exit 1' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP
# Arm before the single write, so a caught signal cannot leave an unowned setting.
armed=1
printf '%s\n' "$(encode "$original" 5)" > "$file"
[ "$(cat "$file")" = 0x00000140 ]
echo LED_TEST_PORT17_ENTITY2_ON_FOR_20_SECONDS
sleep 20
restore
