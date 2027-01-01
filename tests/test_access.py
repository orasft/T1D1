"""Simulate the host, Android shell and time. No real network or device."""
import contextlib
import io
import ipaddress
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from uuid import UUID

from tools import check_access as access

USB = 'sampleTablet'
ADDRESS = str(ipaddress.IPv4Address(0xc0000201))  # TEST-NET-1
NAME = 'adb-' + USB + '-example'
SERVICE = NAME + '.' + access.TLS
NETWORK = 'Тест с пробелами'
AP = bytes((2, 0, 0, 0, 0, 10)).hex(':')
OTHER_AP = bytes((2, 0, 0, 0, 0, 11)).hex(':')


def wifi_status(network=NETWORK, point=AP):
    return (f'Wifi is enabled\nWifi is connected to "{network}"\n'
            f'WifiInfo: SSID: "{network}", BSSID: {point}, RSSI: -60')


class AccessTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(access, 'ROOT', root))
        (root / '.target').write_text(USB + '\n')
        (root / 'session.log').write_bytes(b'\xff\x00\n' + USB.encode() + b' device product:T40Air_ROW\n')
        self.enterContext(patch.object(access.subprocess, 'run', side_effect=self.run_adb))
        self.now = 0
        self.enterContext(patch.object(access.time, 'monotonic', side_effect=lambda: self.now))
        self.enterContext(patch.object(access.time, 'sleep', side_effect=self.advance))
        self.calls = []
        self.overrides = {}
        self.auto = True
        self.connected = False
        self.accept = True
        self.reboot = True
        self.change = None

    def advance(self, seconds):
        self.now += seconds
        if self.change:
            self.change()

    @property
    def endpoint(self):
        return ADDRESS + (':42001' if self.now and self.reboot else ':41001')

    def run_adb(self, cmd, **kwargs):
        self.assertEqual(cmd[:2], ['adb', '-s'])
        self.assertTrue(kwargs['capture_output'])
        self.assertIs(kwargs['stdin'], subprocess.DEVNULL)
        self.assertGreater(kwargs['timeout'], 0)
        device, action = cmd[2], ' '.join(cmd[3:])
        self.assertIn(device, (USB, SERVICE, self.endpoint))
        self.calls.append((device, action))
        value = self.overrides.get((device, action))
        if value is None:
            value = self.answer(device, action)
        if isinstance(value, Exception):
            raise value
        if value is False:
            return subprocess.CompletedProcess(cmd, 1, b'', device.encode() + b' not found')
        return subprocess.CompletedProcess(cmd, 0, (value + '\n').encode(), b'')

    def answer(self, device, action):
        if action.startswith('connect '):
            self.assertEqual((device, action), (USB, 'connect ' + self.endpoint))
            self.connected = self.accept
            return 'connected' if self.connected else 'failed'
        if device == SERVICE and not self.auto:
            return False
        if device == self.endpoint and not self.connected:
            return False
        return {
            'get-state': 'device',
            'get-devpath': 'usb:test' if device == USB else 'unknown',
            'shell getprop ro.serialno': USB,
            'shell getprop ro.product.vendor.device': 'T40Air_ROW',
            'shell cat /proc/sys/kernel/random/boot_id': str(UUID(int=2 if self.now and self.reboot else 1)),
            'shell getprop sys.boot_completed': '1',
            'shell id -u': '2000',
            'shell getenforce': 'Enforcing',
            'shell getprop ro.adb.secure': '1',
            'shell getprop persist.sys.phh.adb_secure': '1',
            'shell getprop service.adb.tcp.port': '',
            'shell getprop persist.adb.tcp.port': '-1',
            'shell settings get global adb_wifi_enabled': '1',
            'shell cmd wifi status': wifi_status(),
            'shell getprop service.adb.tls.port': self.endpoint.split(':')[1],
            'shell ip -o -4 addr show dev wlan0': f'4: wlan0 inet {ADDRESS}/24 scope global wlan0',
            'mdns services': f'List of discovered mdns services\n{NAME}\t{access.TLS}.\t{self.endpoint}',
        }[action]

    def simulate(self, code, seconds=0):
        log = io.StringIO()
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            self.assertEqual(access.main(seconds), code, log.getvalue())
        for private in (USB, ADDRESS, NETWORK, AP, OTHER_AP, str(UUID(int=1))):
            self.assertNotIn(private, log.getvalue())
        return log.getvalue()

    def test_incomplete_or_ambiguous_point_blocks_before_mdns(self):
        status = wifi_status()
        info = status.splitlines()[-1]
        cases = [status.split('\nWifiInfo')[0], status + '\n' + info,
                 status + ', BSSID: ' + OTHER_AP, status + '\nWifi is connected to <unknown ssid>',
                 status.replace(NETWORK, 'other', 1), wifi_status('<unknown ssid>')]
        for value in ('', '<none>', AP[:-1], AP + '0', AP[:-1] + 'z', bytes(6).hex(':'),
                      bytes([2, 0, 0, 0, 0, 0]).hex(':'), bytes([1] * 6).hex(':')):
            cases.append(wifi_status(point=value))
        for index, value in enumerate(cases):
            with self.subTest(index=index):
                self.calls.clear()
                self.overrides[USB, 'shell cmd wifi status'] = value
                self.simulate(1)
                self.assertNotIn((USB, 'mdns services'), self.calls)

    def test_roaming_during_one_check_never_counts_as_success(self):
        self.overrides[SERVICE, 'shell cmd wifi status'] = wifi_status(point=AP.upper())
        self.simulate(0)
        self.overrides[SERVICE, 'shell cmd wifi status'] = wifi_status(point=OTHER_AP)
        self.simulate(1)

    def test_roaming_before_connect_cancels_attempt(self):
        answer = self.answer

        def roam(device, action):
            if device == self.endpoint and action == 'get-state':
                self.overrides[USB, 'shell cmd wifi status'] = wifi_status(point=OTHER_AP)
            return answer(device, action)

        self.answer = roam
        self.change = lambda: setattr(self, 'auto', False)
        self.assertIn('USB изменилось', self.simulate(1, 10))
        self.assertFalse(any(action.startswith('connect ') for _, action in self.calls))

    def test_new_boot_can_use_another_point_on_the_same_network(self):
        def roam():
            for dev in (USB, SERVICE):
                self.overrides[dev, 'shell cmd wifi status'] = wifi_status(point=OTHER_AP)
        self.change = roam
        self.simulate(0, 10)

    def test_baseline_requires_reads_on_both_channels(self):
        self.simulate(0)
        for device in (USB, SERVICE):
            self.assertIn((device, 'shell getprop ro.serialno'), self.calls)
            self.assertIn((device, 'shell cat /proc/sys/kernel/random/boot_id'), self.calls)
            self.assertIn((device, 'shell cmd wifi status'), self.calls)
        self.assertFalse(any(action.startswith('connect ') for _, action in self.calls))

    def hide_port(self):
        for device in (USB, SERVICE):
            self.overrides[device, 'shell getprop service.adb.tls.port'] = ''

    def test_hidden_port_existing_named_transport_only(self):
        self.hide_port()
        self.assertEqual(self.simulate(0, 10).count('Свойство порта TLS недоступно'), 2)
        self.assertIn((SERVICE, 'shell getprop ro.serialno'), self.calls)
        self.assertTrue(all(device in (SERVICE, USB) and not action.startswith('connect ')
                            for device, action in self.calls))

    def test_hidden_port_no_connect_even_with_known_address(self):
        self.hide_port()
        self.connected = True
        self.change = lambda: setattr(self, 'auto', False)
        self.assertIn('Порт TLS не виден', self.simulate(1, 7))
        self.assertTrue(all(device in (SERVICE, USB) and not action.startswith('connect ')
                            for device, action in self.calls))

    def test_hidden_port_waits_for_auto_connection(self):
        self.hide_port()
        self.change = lambda: setattr(self, 'auto', self.now >= 6)
        self.simulate(0, 10)
        self.assertEqual(self.now, 6)
        self.assertFalse(any(action.startswith('connect ') for _, action in self.calls))

    def test_hidden_port_requires_matching_unique_service(self):
        self.hide_port()
        row = self.answer(USB, 'mdns services').splitlines()[-1]
        other = str(ipaddress.IPv4Address(0xc0000202))
        for bad in ('', row.replace(ADDRESS, other), row.replace('41001', '0'),
                    row.replace('41001', '65536'), row.replace('41001', '01'),
                    row.replace('41001', 'x'), row.replace(USB, 'other'),
                    row + '\n' + row.replace('41001', '42001')):
            with self.subTest(bad=bad):
                self.calls.clear()
                self.overrides[USB, 'mdns services'] = bad
                self.simulate(1)
                self.assertTrue(all(device == USB for device, _ in self.calls))

    def test_hidden_port_identity_and_security_still_required(self):
        for action, value in [('shell getprop ro.adb.secure', '0'),
                              ('shell getprop ro.serialno', 'other'),
                              ('shell getprop service.adb.tls.port', '41001'),
                              ('shell cat /proc/sys/kernel/random/boot_id', str(UUID(int=4)))]:
            with self.subTest(action=action):
                self.overrides = {}
                self.hide_port()
                self.overrides[SERVICE, action] = value
                self.simulate(1)

    def test_hidden_port_service_changed_during_read(self):
        self.hide_port()
        answer = self.answer

        def change(device, action):
            if device == SERVICE and action == 'shell id -u':
                row = answer(USB, 'mdns services')
                self.overrides[USB, 'mdns services'] = row.replace('41001', '42001')
            return answer(device, action)

        self.answer = change
        self.assertIn('Объявление', self.simulate(1))

    def test_service_changed_before_connect(self):
        answer = self.answer

        def change(device, action):
            if device == self.endpoint and action == 'get-state':
                self.overrides[USB, 'mdns services'] = answer(USB, 'mdns services').replace(
                    '-example', '-changed')
            return answer(device, action)

        self.answer = change
        self.change = lambda: setattr(self, 'auto', False)
        self.simulate(1, 10)
        self.assertFalse(any(action.startswith('connect ') for _, action in self.calls))

    def test_reconnect_after_boot_uses_new_port_and_rechecks_id(self):
        self.change = lambda: setattr(self, 'auto', False)
        self.assertIn('Новая загрузка', self.simulate(0, 10))
        self.assertIn((USB, 'connect ' + self.endpoint), self.calls)
        self.assertIn((self.endpoint, 'shell getprop ro.serialno'), self.calls)
        self.assertIn((self.endpoint, 'shell id -u'), self.calls)

    def test_no_retry_of_rejected_connection(self):
        self.change = lambda: setattr(self, 'auto', False)
        self.accept = False
        self.simulate(1, 10)
        self.assertEqual(self.calls.count((USB, 'connect ' + self.endpoint)), 1)

    def test_no_new_boot_no_success(self):
        self.reboot = False
        self.assertNotIn('Новая загрузка', self.simulate(1, 7))
        self.assertEqual(self.now, 7)

    def test_missing_bound_usb_never_falls_back_to_another_device(self):
        with (access.ROOT / 'session.log').open('ab') as log:
            log.write(b'otherTablet device product:T40Air_ROW\n')
        self.overrides[USB, 'get-state'] = False
        self.simulate(1)
        self.assertEqual(self.calls, [(USB, 'get-state')])

    def test_target_mismatch_stops_before_adb(self):
        (access.ROOT / '.target').write_text('foreign')
        self.simulate(1)
        self.assertEqual(self.calls, [])

    def test_block_before_network(self):
        for action, value in [
            ('get-state', 'unauthorized'), ('get-devpath', 'unknown'),
            ('shell getprop ro.serialno', 'foreign'), ('shell getprop ro.product.vendor.device', 'other'),
            ('shell id -u', '0'), ('shell getenforce', 'Permissive'),
            ('shell getprop ro.adb.secure', '0'), ('shell getprop persist.sys.phh.adb_secure', ''),
            ('shell getprop service.adb.tcp.port', '5555'),
            ('shell settings get global adb_wifi_enabled', '0'),
            ('shell cmd wifi status', 'Wifi is not connected'),
            ('shell getprop service.adb.tls.port', '65536'),
            ('shell getprop service.adb.tls.port', '-1'),
            ('shell ip -o -4 addr show dev wlan0', 'inet 999/24'),
            ('get-state', subprocess.TimeoutExpired(USB, 6)),
        ]:
            with self.subTest(action=action):
                self.calls.clear()
                self.overrides = {(USB, action): value}
                self.simulate(1)
                self.assertTrue(all(device == USB for device, _ in self.calls))
                self.assertNotIn((USB, 'mdns services'), self.calls)

    def test_ignore_unrelated_or_ambiguous_services(self):
        row = self.answer(USB, 'mdns services').splitlines()[-1]
        for data in (row.replace(USB, 'foreign'), row.replace('connect', 'pairing'),
                     row.replace('41001', '41002'), row + '\n' + row,
                     row + '\n' + row.replace(USB, 'other'), ''):
            self.overrides = {(USB, 'mdns services'): data}
            self.simulate(1)
            self.assertTrue(all(device == USB for device, _ in self.calls))

    def test_unrelated_service_on_another_port_is_ignored(self):
        row = self.answer(USB, 'mdns services').splitlines()[-1]
        other = row.replace(USB, 'other').replace('41001', '41002')
        self.overrides[USB, 'mdns services'] = row + '\n' + other
        self.simulate(0)

    def test_wifi_cannot_be_substituted(self):
        for action, value in [('get-state', 'offline'), ('get-devpath', 'usb:test'),
                              ('shell getprop ro.serialno', 'other'), ('shell id -u', False),
                              ('shell getprop ro.adb.secure', '0'),
                              ('shell cat /proc/sys/kernel/random/boot_id', str(UUID(int=5))),
                              ('shell cmd wifi status', wifi_status('other'))]:
            self.overrides = {(SERVICE, action): value}
            self.simulate(1)

    def test_different_network_after_boot(self):
        def roam():
            self.overrides[USB, 'shell cmd wifi status'] = wifi_status('other')
        self.change = roam
        self.simulate(1, 10)
        self.assertEqual(self.calls.count((USB, 'mdns services')), 2)  # Only the baseline.

    def test_disconnect_and_return(self):
        def reconnect_usb():
            self.overrides[USB, 'get-state'] = False if self.now < 6 else 'device'
        self.change = reconnect_usb
        self.simulate(0, 10)
        self.assertEqual(self.now, 6)

    def test_transport_timeout_does_not_trigger_connect(self):
        def timeout():
            self.overrides[SERVICE, 'get-state'] = subprocess.TimeoutExpired(SERVICE, 6)
        self.change = timeout
        self.simulate(1, 8)
        self.assertFalse(any(action.startswith('connect ') for _, action in self.calls))

    def test_existing_ip_transport(self):
        self.auto = False
        self.connected = True
        self.simulate(0)
        self.assertIn((self.endpoint, 'shell getprop ro.serialno'), self.calls)
        self.assertFalse(any(action.startswith('connect ') for _, action in self.calls))

    def test_changed_tls_port_stops_before_reconnect(self):
        answer = self.answer

        def change_port(device, action):
            if self.now and action == 'mdns services':
                self.overrides[USB, 'shell getprop service.adb.tls.port'] = '43001'
            return answer(device, action)

        self.answer = change_port
        self.change = lambda: setattr(self, 'auto', False)
        self.simulate(1, 10)
        self.assertFalse(any(action.startswith('connect ') for _, action in self.calls))

    def test_no_network_connect_during_baseline(self):
        self.auto = False
        self.simulate(1, 10)
        self.assertFalse(any(action.startswith('connect ') for _, action in self.calls))

    def test_authentication_failed_stops_immediately(self):
        def rejected():
            self.auto = False
            self.overrides[USB, 'connect ' + self.endpoint] = 'failed to authenticate to ' + self.endpoint
        self.change = rejected
        self.assertIn('не авторизован', self.simulate(1, 10))
        self.assertEqual(self.now, 3)

    def test_identity_change_during_wifi_reads(self):
        answer = self.answer

        def replace_device(device, action):
            if device == SERVICE and action == 'shell id -u':
                self.overrides[SERVICE, 'shell getprop ro.serialno'] = 'foreign'
            return answer(device, action)

        self.answer = replace_device
        self.simulate(1)

    def test_point_changes_during_final_usb_check_with_hidden_port(self):
        self.hide_port()
        answer = self.answer

        def roam(device, action):
            if device == SERVICE and action == 'shell cmd wifi status':
                self.overrides[USB, action] = wifi_status(point=OTHER_AP)
            return answer(device, action)

        self.answer = roam
        self.assertIn('точкам доступа', self.simulate(1))
        self.assertFalse(any(action.startswith('connect ') for _, action in self.calls))
