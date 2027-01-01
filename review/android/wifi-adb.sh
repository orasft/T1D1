#!/system/bin/sh
# One attempt per boot. Android retains control of network trust and pairing.
set -eu

secure_adb() {
    [ "$(getprop ro.adb.secure)" = 1 ] &&
        [ "$(getprop persist.sys.phh.adb_secure)" = 1 ] &&
        [ "$(settings get global development_settings_enabled)" = 1 ]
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
        cmd wifi status | grep -q '^Wifi is connected to '; then
        secure_adb || exit 1
        case "$(settings get global adb_wifi_enabled)" in
            0|null)
                trap cancel_request EXIT
                settings put global adb_wifi_enabled 1
                ;;
            1) ;;
            *) exit 1 ;;
        esac
        for attempt in 1 2 3 4 5 6 7 8 9 10; do
            sleep 1
            secure_adb || exit 1
            cmd wifi status | grep -q '^Wifi is connected to ' || exit 1
            [ "$(settings get global adb_wifi_enabled)" = 1 ] || exit 1
            port=$(getprop service.adb.tls.port)
            case "$port" in
                ''|*[!0-9]*) continue ;;
            esac
            if [ "$port" -gt 0 ] && [ "$port" -le 65535 ]; then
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
