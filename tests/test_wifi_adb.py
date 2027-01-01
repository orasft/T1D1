import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'review/android/wifi-adb.sh'

MOCKS = """
getprop() {
    case "$1" in
        sys.boot_completed) echo "$BOOT" ;;
        ro.adb.secure) echo "$SECURE" ;;
        persist.sys.phh.adb_secure) echo "$PHH" ;;
        service.adb.tls.port) echo "$PORT" ;;
        *) exit 2 ;;
    esac
}
cmd() {
    [ "$*" = "wifi status" ] || exit 2
    echo "$WIFI"
}
settings() {
    case "$*" in
        'get global development_settings_enabled') echo "$DEV" ;;
        'get global adb_wifi_enabled') echo "$ENABLED" ;;
        'put global adb_wifi_enabled 1') echo "$*"; ENABLED=$ACCEPT ;;
        *) exit 2 ;;
    esac
}
sleep() {
    if [ "$1" = 2 ]; then WIFI=$LATER; fi
}
. "$1"
"""


class WifiAdbTests(unittest.TestCase):
    def simulate(self, status, writes, **changes):
        env = dict(BOOT='1', SECURE='1', PHH='1', DEV='1', PORT='34567',
                   WIFI='Wifi is connected to test', LATER='', ACCEPT='1', ENABLED='0')
        env.update(changes)
        result = subprocess.run(
            ['sh', '-c', MOCKS, 'test', str(SCRIPT)], env=env,
            text=True, capture_output=True, timeout=5)
        self.assertEqual(result.returncode, status, result.stderr)
        self.assertEqual(result.stdout, 'put global adb_wifi_enabled 1\n' * writes)

    def test_connected(self):
        self.simulate(0, 1)
        self.simulate(0, 0, ENABLED='1')
        self.simulate(0, 1, WIFI='', LATER='Wifi is connected to test')

    def test_closed_by_default(self):
        for key in ('BOOT', 'SECURE', 'PHH', 'DEV', 'WIFI', 'ENABLED'):
            with self.subTest(key=key):
                self.simulate(1, 0, **{key: ''})

    def test_no_retry_after_denial_or_missing_listener(self):
        self.simulate(1, 1, ACCEPT='0')
        for port in ('', '-1', '0', '65536'):
            self.simulate(1, 1, PORT=port)
