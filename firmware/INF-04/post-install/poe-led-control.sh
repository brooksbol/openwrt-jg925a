#!/bin/sh
# JG925A: mirror cached PoE status into ASIC LED entity2 only.
# GPIO/power/network/global/enable-mask registers are never written.
set -eu
encode() {
    word=$1 mode=$2
    [ "${#word}" = 10 ] || return 1
    case "$word" in 0x*) digits=${word#0x};; *) return 1;; esac
    case "$digits" in *[!0-9a-fA-F]*) return 1;; esac
    case "$mode" in 0|4|5) ;; *) return 1;; esac
    encoded=$(printf '0x%08x' "$(( (word & ~448) | (mode << 6) ))")
}
policy() {
    case "$1" in
        'Delivering power') mode=5;;
        'Fault'|'Other fault') mode=4;;
        'Disabled'|'Searching'|'Requesting power') mode=0;;
        *) mode=0; degraded=1;;
    esac
}
# Pure offline entries return before root, sysfs or ubus access.
if [ "$#" = 3 ] && [ "$1" = --encode ]; then
    encode "$2" "$3"; printf '%s\n' "$encoded"; exit
fi
if [ "$#" = 2 ] && [ "$1" = --policy ]; then
    degraded=0; policy "$2"; printf '%s:%s\n' "$mode" "$degraded"; exit
fi
[ "$#" = 0 ] || { [ "$#" = 1 ] && [ "$1" = --clear ]; }
[ "$(id -u)" = 0 ]
[ "$(cat /tmp/sysinfo/board_name)" = hpe,1920-24g-poe-180w ]
base=/sys/kernel/debug/rtl838x/led
read -r enables < "$base/led2_sw_p_en_ctrl"
encode "$enables" 0
[ "$((enables & 16777215))" = 16777215 ]
# Refuse a changed hardware/physical map or foreign software-LED mode.
p=1
while [ "$p" -le 24 ]; do
    index=$((p-1))
    [ "$(cat "/sys/class/net/lan$p/phys_port_name")" = "p$index" ]
    file=$(printf '%s/led_sw_p_ctrl.%02d' "$base" "$index")
    read -r word < "$file"
    encode "$word" 0
    existing=$(( (word & 448) >> 6 ))
    case "$existing" in 0|4|5) ;; *) exit 1;; esac
    p=$((p+1))
done
set_led() {
    # p and mode are internal validated loop/policy values, never user paths.
    file=$(printf '%s/led_sw_p_ctrl.%02d' "$base" "$((p-1))")
    read -r word < "$file" || return 1
    encode "$word" "$mode" || return 1
    if [ "$encoded" != "$word" ]; then
        # Native BusyBox printf can report failure after a successful debugfs write.
        # echo of this fixed validated hex token was verified by status + readback.
        echo "$encoded" > "$file" || return 1
        read -r actual < "$file" || return 1
        [ "$actual" = "$encoded" ] || return 1
    fi
}
clear_leds() {
    p=1; clear_rc=0
    while [ "$p" -le 24 ]; do
        mode=0
        set_led || clear_rc=1
        p=$((p+1))
    done
    return "$clear_rc"
}
if [ "${1-}" = --clear ]; then clear_leds; exit; fi
trap 'clear_leds' EXIT
trap 'exit 0' INT TERM HUP
last_health=
while :; do
    info=$(ubus -t 2 call poe info 2>/dev/null) || info=
    degraded=0; p=1
    while [ "$p" -le 24 ]; do
        status=$(jsonfilter -s "$info" -e "@.ports.lan$p.status" 2>/dev/null) || status=
        policy "$status"
        set_led || exit 1
        p=$((p+1))
    done
    if [ "$last_health" != "$degraded" ]; then
        logger -t inf04-poe-led "LED status mirror active; unavailable status flag=$degraded (unknown indicators off)"
        last_health=$degraded
    fi
    sleep 5
done
