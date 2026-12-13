#!/bin/sh
# JG925A two-speed control: never stop fans. All values are policy, not OEM limits.
# GPIO fan input/target are nominal driver state, not measured tachometer RPM.
policy() {
    temp=$1 load=$2 alarm=$3 previous=$4
    case "$temp" in ''|*[!0-9]*) echo 8200; return;; esac
    case "$load" in ''|*[!0-9]*) echo 8200; return;; esac
    [ ${#temp} -le 6 ] && [ ${#load} -le 6 ] || { echo 8200; return; }
    [ "$temp" -ge 10000 ] && [ "$temp" -le 110000 ] &&
        [ "$load" -le 180000 ] && [ "$alarm" = 0 ] || { echo 8200; return; }
    if [ "$temp" -ge 60000 ] || [ "$load" -ge 90000 ]; then
        echo 8200
    elif [ "$temp" -le 50000 ] && [ "$load" -le 60000 ]; then
        echo 5000
    elif [ "$previous" = 5000 ]; then
        echo 5000
    else
        echo 8200
    fi
}
# Pure offline policy entry: no device access or writes.
if [ "$1" = --policy ] && [ "$#" = 5 ]; then
    shift; policy "$@"; exit
fi
[ "$#" = 0 ] || exit 2

fan= sensor= fans= duplicate=0
for d in /sys/class/hwmon/hwmon*; do
    n=$(cat "$d/name" 2>/dev/null)
    case "$n" in
        gpio_fan)
            [ -z "$fan" ] || duplicate=1
            fan=$d
            fans="$fans $d"
            ;;
        cpu_thermal)
            [ -z "$sensor" ] || duplicate=1
            sensor=$d
            ;;
    esac
done
high() {
    # Request full speed on EVERY discovered gpio-fan, even on duplicate errors.
    # pwm1_enable=0 disables manual control and selects full speed in gpio-fan.
    high_rc=0
    for h in $fans; do
        printf '0\n' > "$h/pwm1_enable" || high_rc=1
    done
    [ -n "$fans" ] && [ "$high_rc" = 0 ]
}
trap 'high' EXIT
trap 'exit 0' INT TERM HUP
high || exit 1
[ "$duplicate" = 0 ] && [ -n "$fan" ] && [ -n "$sensor" ] || exit 1
[ "$(jsonfilter -i /etc/board.json -e '@.model.id')" = 'hpe,1920-24g-poe-180w' ] || exit 1
[ "$(cat "$fan/fan1_min")" = 5000 ] && [ "$(cat "$fan/fan1_max")" = 8200 ] || exit 1
state=8200 cool=0 previous_reason=
while :; do
    temp=$(cat "$sensor/temp1_input" 2>/dev/null)
    alarm=$(cat "$fan/fan1_alarm" 2>/dev/null)
    # ubus native timeout bounds unavailable/stuck PoE daemon reads to two seconds.
    info=$(ubus -t 2 call poe info 2>/dev/null) || info=
    watts=$(printf '%s' "$info" | jsonfilter -e '@.consumption' 2>/dev/null)
    # Convert validated finite numeric JSON output to milliwatts; no shell eval.
    load=$(printf '%s\n' "$watts" | awk '
      /^[0-9]+([.][0-9]+)?$/ { if ($0 <= 180) printf "%.0f", $0*1000 }')
    target=$(policy "$temp" "$load" "$alarm" "$state")
    if [ "$target" = 5000 ]; then
        cool=$((cool+1))
        [ "$state" = 5000 ] || [ "$cool" -ge 3 ] || target=8200
    else
        cool=0
    fi
    if [ "$target" = 8200 ]; then
        high || exit 1
        [ "$(cat "$fan/fan1_target")" = 8200 ] || exit 1
    else
        printf '1\n' > "$fan/pwm1_enable" || exit 1
        printf '5000\n' > "$fan/fan1_target" || exit 1
        [ "$(cat "$fan/fan1_target")" = 5000 ] || exit 1
    fi
    if [ "$target" != "$state" ]; then
        logger -t inf04-fan "Nominal fan target $target; CPU millidegrees=$temp; PoE milliwatts=$load"
    fi
    state=$target
    # Small RAM-only status; overwritten rather than appended.
    printf 'target=%s\ntemperature_mC=%s\npoe_mW=%s\nalarm=%s\n' "$state" "$temp" "$load" "$alarm" > /tmp/inf04-fan.status
    sleep 5
done
