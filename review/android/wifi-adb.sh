#!/system/bin/sh
# One attempt per boot. Android retains control of network trust and pairing.
set -eu

inactive_port() {
    value=$(getprop "$1") || return 1
    case "$value" in
        ''|0|-1) return 0 ;;
        *) return 1 ;;
    esac
}

secure_adb() {
    [ "$(getenforce)" = Enforcing ] &&
        inactive_port service.adb.tcp.port &&
        inactive_port persist.adb.tcp.port &&
        [ "$(getprop ro.adb.secure)" = 1 ] &&
        [ "$(getprop persist.sys.phh.adb_secure)" = 1 ] &&
        [ "$(settings get global development_settings_enabled)" = 1 ]
}

# Compare the network and access point in memory. Android still decides trust.
wifi_network() {
    status=$(cmd wifi status) || return 1
    network=
    info=
    while IFS= read -r line; do
        case "$line" in
            'Wifi is connected to "<unknown ssid>"') return 1 ;;
            'Wifi is connected to "'?*'"')
                [ -z "$network" ] || return 1
                network=${line#'Wifi is connected to '}
                ;;
            'Wifi is connected to '*) return 1 ;;
            'WifiInfo:'*)
                [ -z "$info" ] || return 1
                info=$line
                ;;
        esac
    done <<EOF
$status
EOF
    [ -n "$network" ] || return 1
    prefix="WifiInfo: SSID: $network, BSSID: "
    case "$info" in
        *', BSSID: '*', BSSID: '*) return 1 ;;
        "$prefix"*) rest=${info#"$prefix"} ;;
        *) return 1 ;;
    esac
    point=${rest%%,*}
    case "$point" in
        00:00:00:00:00:00|02:00:00:00:00:00|*[!0-9a-fA-F:]*) return 1 ;;
        ?[02468aAcCeE]:??:??:??:??:??) ;;
        *) return 1 ;;
    esac
    case "$point" in
        *:*:*:*:*:*:*) return 1 ;;
    esac
    printf '%s %s' "$network" "$point"
}

# Only armed for a request made by this process. Never retry a denial.
cancel_request() {
    trap - EXIT
    trap '' HUP INT TERM
    case "$(settings get global adb_wifi_enabled)" in
        0|null) exit 1 ;;
        1) settings put global adb_wifi_enabled 0 || exit 2 ;;
        *) exit 2 ;;
    esac
    [ "$(settings get global adb_wifi_enabled)" = 0 ] || exit 2
    exit 1
}

trap 'exit 1' HUP INT TERM
remaining=90
while [ "$remaining" -gt 0 ]; do
    if [ "$(getprop sys.boot_completed)" = 1 ] &&
        initial=$(wifi_network); then
        secure_adb || exit 1
        case "$(settings get global adb_wifi_enabled)" in
            0|null)
                inactive_port service.adb.tls.port || exit 1
                [ "$(wifi_network)" = "$initial" ] || exit 1
                trap cancel_request EXIT
                settings put global adb_wifi_enabled 1
                ;;
            1) ;;
            *) exit 1 ;;
        esac
        for attempt in 1 2 3 4 5 6 7 8 9 10; do
            sleep 1
            secure_adb || exit 1
            [ "$(wifi_network)" = "$initial" ] || exit 1
            [ "$(settings get global adb_wifi_enabled)" = 1 ] || exit 1
            port=$(getprop service.adb.tls.port)
            case "$port" in
                ''|0*|*[!0-9]*|??????*) continue ;;
            esac
            if [ "$port" -gt 0 ] && [ "$port" -le 65535 ]; then
                [ "$(wifi_network)" = "$initial" ] || exit 1
                trap - EXIT
                exit 0
            fi
        done
        exit 1
    fi
    remaining=$((remaining - 1))
    sleep 2
done
exit 1
