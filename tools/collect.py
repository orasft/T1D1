"""Локальная диагностика одного сеанса T1D1 по USB без изменения устройства."""
from datetime import datetime, timedelta
import fcntl
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from tools import check_access as access, usb_power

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
    initial = usb_power.session(serial)
    if access.adb(serial, 'shell', 'getprop', 'ro.hardware') != 'ums9230_1h10':
        raise access.Refused('Не подтверждена аппаратная платформа.')
    base = ROOT / 'review/android'
    base.mkdir(parents=True, exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix='diag-', dir=base))
    marker = dest / 'INCOMPLETE'
    marker.touch(exist_ok=False)
    for name, args in COMMANDS.items():
        if usb_power.session(serial) != initial:
            raise access.Refused('Сменилась загрузка или регистрация USB во время сбора.')
        with (dest / name).open('xb') as output:
            result = subprocess.run(['adb', '-s', serial, *args], stdin=subprocess.DEVNULL,
                                    stdout=output, stderr=subprocess.DEVNULL, timeout=45)
        if result.returncode:
            raise access.Refused(f'Не удалось получить {name}.')
    if usb_power.session(serial) != initial:
        raise access.Refused('Сменилась загрузка или регистрация USB в конце сбора.')
    marker.unlink()
    return dest


def bouncer_delays(lines):
    """Интервалы от тайм-аута экрана до запроса пробуждения SystemUI в threadtime."""
    start = dozing = None
    for line in lines:
        if ' PowerManagerService: ' not in line:
            continue
        fields = line.split(maxsplit=6)
        if len(fields) != 7 or fields[4:6] != ['I', 'PowerManagerService:']:
            continue
        day, clock, pid, _, _, _, message = fields
        try:
            # В threadtime нет года. Високосный год сохраняет 29 февраля.
            now = datetime.strptime(f'2000-{day} {clock}', '%Y-%m-%d %H:%M:%S.%f')
        except ValueError:
            start = dozing = None
            continue
        if message.startswith('Going to sleep'):
            start = (now, pid) if message.startswith('Going to sleep due to timeout (') else None
            dozing = None
        elif message.startswith('Dozing') and start and start[1] == pid:
            dozing = now
        elif message.startswith('Waking up'):
            if (start and dozing and start[1] == pid and start[0] <= dozing <= now
                    and message.startswith('Waking up from Dozing (')
                    and 'reason=WAKE_REASON_GESTURE, details=com.android.systemui:BOUNCER_DOZING)' in message):
                yield (now - start[0]) // timedelta(milliseconds=1)
            start = dozing = None


def report_wakes(path):
    with path.open(encoding='utf-8', errors='replace') as log:
        delays = list(bouncer_delays(log))
    if delays:
        print(f'Пробуждения SystemUI после тайм-аута экрана (BOUNCER_DOZING) — {len(delays)}. '
              f'От тайм-аута до пробуждения {min(delays)}–{max(delays)} мс. '
              'Проверьте непрерывность сна перед замером расхода.')


def main():
    os.umask(0o077)
    try:
        work = ROOT / '.work'
        work.mkdir(exist_ok=True)
        with (work / 't1d1-usb.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            dest = collect()
        print('Приватный каталог:', dest.relative_to(ROOT))
        report_wakes(dest / 'android.log')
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
