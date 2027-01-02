"""Локальная диагностика одного сеанса T1D1 по USB без изменения устройства."""
import fcntl
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from tools import check_access as access

ROOT = Path(__file__).resolve().parents[1]
SERVICES = ('battery', 'cpuinfo', 'power', 'thermalservice', 'bluetooth_manager',
            'media.audio_flinger', 'notification')
COMMANDS = {
    'android.log': ('logcat', '-b', 'main', '-b', 'system', '-b', 'events',
                    '-b', 'crash', '-v', 'threadtime', '-d'),
    'crash.log': ('logcat', '-b', 'crash', '-d'),
    **{f'{name}.txt': ('shell', 'dumpsys', name) for name in SERVICES},
    'exit-info.txt': ('shell', 'dumpsys', 'activity', 'exit-info'),
    'history.txt': ('shell', 'dumpsys', 'dropbox', '--print', 'SYSTEM_TOMBSTONE'),
    'state.txt': ('shell', 'getprop ro.lineage.version; getprop sys.boot_completed; '
                  'getprop init.svc.bootanim; getprop persist.sys.locale; getenforce; uptime'),
}


def collect():
    serial = access.target()
    if os.environ.get('T1D1_ADB', serial) != serial:
        raise access.Refused('Для сбора разрешён только привязанный USB.')
    boot = access.identify(serial, serial)
    if access.adb(serial, 'shell', 'getprop', 'ro.hardware') != 'ums9230_1h10':
        raise access.Refused('Не подтверждена аппаратная платформа.')
    base = ROOT / 'review/android'
    base.mkdir(parents=True, exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix='diag-', dir=base))
    for name, args in COMMANDS.items():
        if access.identify(serial, serial) != boot:
            raise access.Refused('Сменилась загрузка во время сбора.')
        with (dest / name).open('xb') as output:
            result = subprocess.run(['adb', '-s', serial, *args], stdin=subprocess.DEVNULL,
                                    stdout=output, stderr=subprocess.DEVNULL, timeout=45)
        if result.returncode:
            raise access.Refused(f'Не удалось получить {name}.')
    if access.identify(serial, serial) != boot:
        raise access.Refused('Сменилась загрузка в конце сбора.')
    return dest


def main():
    os.umask(0o077)
    try:
        work = ROOT / '.work'
        work.mkdir(exist_ok=True)
        with (work / 't1d1-usb.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            dest = collect()
        print('Приватный каталог:', dest.relative_to(ROOT))
        return 0
    except BlockingIOError:
        print('USB занят другим сеансом.', file=sys.stderr)
    except (access.Refused, access.Pending) as error:
        print(error, file=sys.stderr)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        print('Не удалось завершить сбор диагностики.', file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main())
