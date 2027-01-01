"""Проверки серии измерений без подключения к устройству."""
from contextlib import redirect_stderr, redirect_stdout
import io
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
    def simulate(self, boots, second=REPORT):
        out = io.StringIO()
        with (patch.object(power.access, 'target', return_value='testTablet'),
              patch.object(power.access, 'identify', side_effect=boots),
              patch.object(power.access, 'adb', side_effect=['1', REPORT, '1', second]) as adb,
              patch.object(power.time, 'monotonic', side_effect=[10, 41]),
              patch.object(power.time, 'sleep') as sleep,
              redirect_stdout(out), redirect_stderr(out)):
            status = power.run(2, 30)
        sleep.assert_called_once_with(30)
        for call in adb.call_args_list:
            self.assertIn(call.args, [('testTablet', 'shell', 'getprop', 'sys.boot_completed'),
                                      ('testTablet', 'shell', 'dumpsys', 'battery')])
        self.assertNotIn('testTablet', out.getvalue())
        return status, out.getvalue()

    def test_constant_counter_while_charging(self):
        status, text = self.simulate(['a'] * 4)
        self.assertEqual(status, 0)
        self.assertIn('31.0 с', text)
        self.assertIn('счётчика +0', text)

    def test_falling_counter(self):
        status, text = self.simulate(['a'] * 4, REPORT.replace('2017232', '2017230'))
        self.assertEqual(status, 0)
        self.assertIn('счётчика -2', text)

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
