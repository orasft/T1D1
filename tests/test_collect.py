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
        self.enterContext(patch.object(collect.access, 'adb', return_value='ums9230_1h10'))
        self.run = self.enterContext(patch.object(subprocess, 'run', side_effect=self.capture))

    def capture(self, cmd, **kwargs):
        self.assertEqual(cmd[:3], ['adb', '-s', 'sampleTablet'])
        if 'SYSTEM_TOMBSTONE' in cmd:
            kwargs['stdout'].write(b'previous crash')
        return subprocess.CompletedProcess(cmd, 0)

    def test_empty_crash_buffer_preserves_history(self):
        dest = collect.collect()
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

    def test_failure_is_not_an_empty_report(self):
        self.run.side_effect = None
        self.run.return_value = subprocess.CompletedProcess([], 1)
        with self.assertRaises(collect.access.Refused):
            collect.collect()
        self.assertEqual(self.run.call_count, 1)
