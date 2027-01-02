"""Проверки локальной диагностики без планшета."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import collect


class CollectTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(collect, 'ROOT', self.root))
        self.enterContext(patch.dict(os.environ, {'T1D1_ADB': 'sampleTablet'}))
        self.enterContext(patch.object(collect.access, 'target', return_value='sampleTablet'))
        self.identity = self.enterContext(patch.object(collect.access, 'identify', return_value='boot'))
        self.device = self.root / '1-2'
        self.device.mkdir()
        (self.device / 'serial').write_text('sampleTablet')
        (self.device / 'devnum').write_text('12')
        self.enterContext(patch.object(collect.usb_power, 'USB_DEVICES', self.root))
        self.enterContext(patch.object(collect.access, 'adb', side_effect=self.adb))
        self.run = self.enterContext(patch.object(subprocess, 'run', side_effect=self.capture))

    def adb(self, serial, *args):
        self.assertEqual(serial, 'sampleTablet')
        if args == ('get-devpath',):
            return 'usb:1-2'
        self.assertEqual(args, ('shell', 'getprop', 'ro.hardware'))
        return 'ums9230_1h10'

    def capture(self, cmd, **kwargs):
        self.assertEqual(cmd[:3], ['adb', '-s', 'sampleTablet'])
        if 'SYSTEM_TOMBSTONE' in cmd:
            kwargs['stdout'].write(b'previous crash')
        return subprocess.CompletedProcess(cmd, 0)

    def test_empty_crash_buffer_preserves_history(self):
        dest = collect.collect()
        self.assertFalse((dest / 'INCOMPLETE').exists())
        self.assertEqual(dest.stat().st_mode & 0o777, 0o700)
        self.assertEqual((dest / 'crash.log').read_bytes(), b'')
        self.assertEqual((dest / 'history.txt').read_bytes(), b'previous crash')
        self.assertTrue((dest / 'exit-info.txt').exists())

    def test_rejects_unverified_transport(self):
        os.environ['T1D1_ADB'] = 'another'
        with self.assertRaises(collect.access.Refused):
            collect.collect()
        self.identity.assert_not_called()
        self.run.assert_not_called()

    def test_stop_on_boot_change(self):
        self.identity.side_effect = ['first', 'first', 'next']
        with self.assertRaises(collect.access.Refused):
            collect.collect()
        self.assertEqual(self.run.call_count, 1)

    def test_reconnect_during_first_or_last_read(self):
        for at in (1, len(collect.COMMANDS)):
            with self.subTest(at=at):
                self.run.reset_mock()
                (self.device / 'devnum').write_text('12')

                def reconnect(cmd, **kwargs):
                    if self.run.call_count == at:
                        (self.device / 'devnum').write_text('13')
                    return self.capture(cmd, **kwargs)

                self.run.side_effect = reconnect
                with self.assertRaises(collect.access.Refused):
                    collect.collect()
                self.assertEqual(self.run.call_count, at)
                for dest in (self.root / 'review/android').glob('diag-*'):
                    self.assertTrue((dest / 'INCOMPLETE').is_file())

    def test_missing_usb_registration(self):
        (self.device / 'devnum').unlink()
        with self.assertRaises(collect.access.Refused):
            collect.collect()
        self.run.assert_not_called()

    def test_failure_is_not_an_empty_report(self):
        self.run.side_effect = None
        self.run.return_value = subprocess.CompletedProcess([], 1)
        with self.assertRaises(collect.access.Refused):
            collect.collect()
        self.assertEqual(self.run.call_count, 1)
        dest, = (self.root / 'review/android').glob('diag-*')
        self.assertTrue((dest / 'INCOMPLETE').is_file())


class WakeTests(unittest.TestCase):
    sleep = 'Going to sleep due to timeout (uid 1000, screenOffTimeout=60000)...'
    wake = ('Waking up from Dozing (uid=12345, reason=WAKE_REASON_GESTURE, '
            'details=com.android.systemui:BOUNCER_DOZING)...')

    @staticmethod
    def line(time, message, pid=20):
        return f'{time}  {pid}  30 I PowerManagerService: {message}\n'

    def cycle(self):
        return [self.line('02-28 23:59:58.000', self.sleep),
                self.line('02-28 23:59:58.800', 'Dozing...'),
                self.line('02-29 00:00:03.019', self.wake)]

    def test_timeout_to_wake(self):
        lines = self.cycle()
        lines.insert(1, '01-01 01:02:03.456  21  22 I Other: PowerManagerService: Waking up')
        self.assertEqual(list(collect.bouncer_delays(lines + lines[-1:])), [5019])

    def test_require_complete_ordered_cycle(self):
        sleep, doze, wake = self.cycle()
        for lines in ([sleep, wake], [doze, wake], [sleep, doze],
                      [sleep, doze, wake.replace('20  30', '21  30')],
                      [sleep, doze, wake.replace('02-29', '02-30')],
                      [sleep, doze, wake.replace('02-29', '02-27')],
                      [sleep.replace('timeout', 'power button'), doze, wake],
                      [sleep, doze, wake.replace('BOUNCER_DOZING', 'other'), wake],
                      [sleep, doze, wake.replace('WAKE_REASON_GESTURE', 'WAKE_REASON_LIFT')]):
            with self.subTest(lines=lines):
                self.assertEqual(list(collect.bouncer_delays(lines)), [])

    def test_report_contains_only_totals(self):
        with tempfile.TemporaryDirectory() as folder, patch('builtins.print') as output:
            path = Path(folder) / 'log'
            path.write_bytes(b'private\xff\n')
            collect.report_wakes(path)
            output.assert_not_called()
            with path.open('a') as log:
                log.writelines(self.cycle())
                log.writelines([line.replace('02-29', '03-01').replace('02-28', '02-29')
                                .replace('03.019', '03.042') for line in self.cycle()])
            collect.report_wakes(path)
            output.assert_called_once()
            summary = output.call_args.args[0]
            self.assertIn('— 2.', summary)
            self.assertIn('5019–5042', summary)
            self.assertNotIn('private', summary)
            self.assertNotIn('12345', summary)
