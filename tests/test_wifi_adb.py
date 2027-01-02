import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'review/android/wifi-adb.sh'


def connected(name='Тест сети', bssid='02:11:22:33:44:55'):
    return (f'Wifi is enabled\nWifi is connected to "{name}"\n'
            f'WifiInfo: SSID: "{name}", BSSID: {bssid}, RSSI: -58')


MOCKS = """
getenforce() { echo "$SELINUX"; }
getprop() {
    case "$1" in
        sys.boot_completed) echo "$BOOT" ;;
        ro.adb.secure) echo "$SECURE" ;;
        persist.sys.phh.adb_secure) echo "$PHH" ;;
        service.adb.tcp.port) echo "$TCP" ;;
        persist.adb.tcp.port) echo "$PERSIST" ;;
        service.adb.tls.port)
            if [ "$ENABLED" = 1 ]; then echo "$PORT"; else echo "$OLD_PORT"; fi ;;
        *) exit 2 ;;
    esac
}
cmd() {
    [ "$*" = "wifi status" ] || exit 2
    if [ "$CHANGE:$TICK:$ENABLED" = final:1:1 ]; then
        # The port was read between the two checks of this point.
        if [ -e "$MARK" ]; then WIFI=$POINT; else : > "$MARK"; fi
    fi
    printf '%s\\n' "$WIFI"
    return "$WIFI_RC"
}
settings() {
    case "$*" in
        'get global development_settings_enabled') echo "$DEV" ;;
        'get global adb_wifi_enabled') echo "$ENABLED" ;;
        'put global adb_wifi_enabled 1') echo "$*"; ENABLED=$ACCEPT ;;
        'put global adb_wifi_enabled 0') echo "$*"; ENABLED=$ROLLBACK ;;
        *) exit 2 ;;
    esac
}
sleep() {
    if [ "$1" = 2 ]; then WIFI=$LATER; return; fi
    TICK=$((TICK + 1))
    case "$CHANGE:$TICK" in
        deny:1) ENABLED=0 ;;
        roam:1) WIFI=$OTHER ;;
        point:1) WIFI=$POINT ;;
        signal:1) WIFI=$SIGNAL ;;
        legacy:1) PERSIST=12345 ;;
        permissive:1) SELINUX=Permissive ;;
        disconnect:1) WIFI='' ;;
        insecure:1) SECURE=0 ;;
        last:10) PORT=65535 ;;
        terminate:1) kill -TERM "$$" ;;
    esac
}
. "$1"
"""


class WifiAdbTests(unittest.TestCase):
    def simulate(self, status, writes, rollback=False, **changes):
        env = dict(BOOT='1', SECURE='1', PHH='1', DEV='1', PORT='34567',
                   SELINUX='Enforcing', TCP='', PERSIST='-1', OLD_PORT='0', WIFI_RC='0',
                   WIFI=connected(), OTHER=connected('other'),
                   POINT=connected(bssid='02:11:22:33:44:56'),
                   SIGNAL=connected().replace('-58', '-70'),
                   LATER='', ACCEPT='1', ENABLED='0',
                   TICK='0', CHANGE='', ROLLBACK='0')
        env.update(changes)
        result = subprocess.run(
            ['sh', '-c', MOCKS, 'test', str(SCRIPT)], env=env,
            text=True, capture_output=True, timeout=5)
        self.assertEqual(result.returncode, status, result.stderr)
        expected = 'put global adb_wifi_enabled 1\n' * writes
        if rollback:
            expected += 'put global adb_wifi_enabled 0\n'
        self.assertEqual(result.stdout, expected)
        self.assertEqual(result.stderr, '')

    def test_connected(self):
        self.simulate(0, 1)
        self.simulate(0, 0, ENABLED='1', OLD_PORT='34567')
        self.simulate(0, 1, OLD_PORT='-1', TCP='0', PERSIST='')
        self.simulate(0, 1, WIFI='', LATER=connected('test'))

    def test_access_point_change(self):
        self.simulate(1, 1, rollback=True, CHANGE='point')
        self.simulate(1, 0, ENABLED='1', CHANGE='point')
        with tempfile.TemporaryDirectory() as folder:
            self.simulate(1, 1, rollback=True, CHANGE='final', MARK=str(Path(folder) / 'read'))
        self.simulate(0, 1, CHANGE='signal')
        self.simulate(0, 1, WIFI=connected('Гость * [ab]'))

    def test_require_consistent_wifi_info(self):
        for status in (connected().split('\nWifiInfo')[0], connected() + '\nWifiInfo: invalid',
                       connected().replace('SSID: "Тест сети"', 'SSID: "other"'),
                       connected() + ', BSSID: 02:11:22:33:44:56', connected('<unknown ssid>'),
                       connected('')):
            with self.subTest(status=status):
                self.simulate(1, 0, WIFI=status)
        for point in ('', '02:00:00:00:00:00', '00:00:00:00:00:00', '01:11:22:33:44:55',
                      '02:11:22:33:44:5z', '02:11:22:33:44:5', '02:11:22:33:44::5'):
            with self.subTest(point=point):
                self.simulate(1, 0, WIFI=connected(bssid=point))

    def test_closed_by_default(self):
        for key in ('BOOT', 'SECURE', 'PHH', 'DEV', 'WIFI', 'ENABLED'):
            with self.subTest(key=key):
                self.simulate(1, 0, **{key: ''})

    def test_require_protected_transport_before_request(self):
        for key, value in [('SELINUX', 'Permissive'), ('TCP', '12345'), ('PERSIST', '12345'),
                           ('TCP', 'unknown'), ('OLD_PORT', '34567'), ('WIFI_RC', '1')]:
            with self.subTest(key=key):
                self.simulate(1, 0, **{key: value})

    def test_require_unambiguous_wifi(self):
        for status in ('unquoted', '""', '"<unknown ssid>"', '"one"\nWifi is connected to "two"'):
            with self.subTest(status=status):
                self.simulate(1, 0, WIFI='Wifi is connected to ' + status)

    def test_no_retry_after_denial_or_missing_listener(self):
        self.simulate(1, 1, ACCEPT='0')
        for port in ('', '-1', '0', '65536', '01234', '1234567890123456789012345'):
            self.simulate(1, 1, rollback=True, PORT=port)
        self.simulate(1, 1, CHANGE='deny')
        self.simulate(1, 0, ENABLED='1', PORT='')

    def test_listener_at_deadline(self):
        self.simulate(0, 1, PORT='', CHANGE='last', ENABLED='null')

    def test_cleanup_only_own_request(self):
        for event in ('disconnect', 'insecure', 'terminate', 'roam', 'legacy', 'permissive'):
            with self.subTest(event=event):
                self.simulate(1, 1, rollback=True, CHANGE=event)
                self.simulate(1, 0, ENABLED='1', CHANGE=event)

    def test_cleanup_failure_is_distinct(self):
        self.simulate(2, 1, rollback=True, PORT='', ROLLBACK='1')
