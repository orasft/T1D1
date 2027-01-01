"""Проверки серии измерений без подключения к устройству."""
from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import usb_power as power

REPORT = """Current Battery Service state:
  AC powered: false
  USB powered: true
  Wireless powered: false
  Dock powered: false
  Charge counter: 2017232
  status: 2
  health: 2
  present: true
  level: 85
  scale: 100
  voltage: 4124
  temperature: 332
"""


class PowerTests(unittest.TestCase):
    def simulate(self, boots, second=REPORT, change=None, at=3, first=REPORT):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        device = root / '1-2.3'
        device.mkdir()
        (device / 'serial').write_text('testTablet\n')
        (device / 'devnum').write_text('19\n')
        out = io.StringIO()
        count = 0

        def adb(serial, *args):
            nonlocal count
            self.assertEqual(serial, 'testTablet')
            if args == ('get-devpath',):
                count += 1
                if count == at and change:
                    change(device)
                return 'usb:1-2.3'
            if args == ('shell', 'getprop', 'sys.boot_completed'):
                return '1'
            self.assertEqual(args, ('shell', 'dumpsys', 'battery'))
            return first if count == 1 else second

        with (patch.object(power, 'USB_DEVICES', root),
              patch.object(power.access, 'target', return_value='testTablet'),
              patch.object(power.access, 'identify', side_effect=boots),
              patch.object(power.access, 'adb', side_effect=adb),
              patch.object(power.time, 'monotonic', side_effect=[10, 41]),
              patch.object(power.time, 'sleep') as sleep,
              redirect_stdout(out), redirect_stderr(out)):
            status = power.run(2, 30)
        sleep.assert_called_once_with(30)
        for private in ('testTablet', str(root), '1-2.3', 'otherTablet'):
            self.assertNotIn(private, out.getvalue())
        return status, out.getvalue()

    def test_same_boot_reconnected_or_replaced(self):
        def replace_device(device):
            device.rename(device.with_name('old'))
            device.mkdir()
            (device / 'serial').write_text('testTablet')
            (device / 'devnum').write_text('19')

        for change in (replace_device,
                       lambda d: (d / 'serial').write_text('otherTablet'),
                       lambda d: (d / 'devnum').write_text('20'),
                       lambda d: (d / 'devnum').write_text('0'),
                       lambda d: (d / 'devnum').write_text('bad'),
                       lambda d: (d / 'serial').unlink()):
            for at in (3, 4):
                with self.subTest(change=change, at=at):
                    status, text = self.simulate(['a'] * 4, change=change, at=at)
                    self.assertEqual(status, 1)
                    self.assertEqual(text.count(' мВ'), 1)
                    self.assertNotIn('Изменение', text)

    def test_invalid_usb_path_stops_before_sysfs(self):
        for path in ('usb:', 'usb:../serial', 'usb:1-2/..', 'usb:1-2.3:1.0', 'unknown'):
            with (self.subTest(path=path),
                  patch.object(power.access, 'identify', return_value='boot'),
                  patch.object(power.access, 'adb', return_value=path),
                  patch.object(Path, 'stat', side_effect=AssertionError)):
                with self.assertRaises(power.access.Refused):
                    power.session('testTablet')

    def test_constant_counter_while_charging(self):
        status, text = self.simulate(['a'] * 4)
        self.assertEqual(status, 0)
        self.assertIn('31.0 с', text)
        self.assertIn('счётчика +0', text)

    def test_falling_counter(self):
        status, text = self.simulate(['a'] * 4, REPORT.replace('2017232', '2017230'))
        self.assertEqual(status, 0)
        self.assertIn('счётчика -2', text)

    def test_possible_wrap_in_both_directions(self):
        low = REPORT.replace('level: 85', 'level: 58').replace('2017232', '4292000')
        high = low.replace('4292000', '4432')
        for first, second in ((low, high), (high, low)):
            status, text = self.simulate(['a'] * 4, second, first=first)
            self.assertEqual(status, 0)
            self.assertIn('переполнение', text)
            self.assertIn('4292000', text)
            self.assertIn('4432', text)
            self.assertNotIn('4287568', text)
        for report in (low, high.replace('level: 58', 'level: 57')):
            status, text = self.simulate(['a'] * 4, report, first=report)
            self.assertEqual(status, 0)
            self.assertNotIn('переполнение', text)

    def test_interruptions(self):
        for boots in (['a', 'a', 'b'], ['a', 'a', 'a', 'b'],
                      ['a', 'a', power.access.Pending('USB не готов.')],
                      ['a', 'a', power.access.Refused('Нет привязки.')]):
            with self.subTest(boots=boots):
                status, text = self.simulate(boots)
                self.assertEqual(status, 1)
                self.assertEqual(text.count(' мВ'), 1)
                self.assertNotIn('Изменение', text)

    def test_invalid_or_simulated_data(self):
        for report in (REPORT + '  level: 85', REPORT + 'UPDATES STOPPED',
                       REPORT.replace('USB powered: true', 'USB powered: false'),
                       REPORT.replace('health: 2', 'health: 3'),
                       REPORT.replace('2017232', '-1'), REPORT.replace('85', '101'),
                       REPORT.replace('4124', 'private-value')):
            with self.subTest(report=report):
                status, text = self.simulate(['a'] * 4, report)
                self.assertEqual(status, 1)
                self.assertNotIn('Изменение', text)
                self.assertNotIn('private-value', text)
