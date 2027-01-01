"""Серия чтений BatteryService на привязанном T1D1 по доверенному USB."""
import argparse
from dataclasses import dataclass
from pathlib import Path
import re
import sys
import time

from tools import check_access as access

USB_DEVICES = Path('/sys/bus/usb/devices')


def session(serial):
    boot = access.identify(serial, serial)
    path = access.adb(serial, 'get-devpath')
    if not re.fullmatch(r'usb:[1-9][0-9]*-[1-9][0-9]*(?:\.[1-9][0-9]*)*', path):
        raise access.Refused('Не удалось определить путь USB в Linux.')
    device = USB_DEVICES / path.removeprefix('usb:')
    try:
        inode = device.stat().st_ino
        bound = (device / 'serial').read_text(encoding='ascii').strip()
        number = (device / 'devnum').read_text(encoding='ascii').strip()
        if (bound != serial or not re.fullmatch(r'[1-9][0-9]{0,2}', number)
                or int(number) > 127 or device.stat().st_ino != inode):
            raise access.Refused('Не подтверждена регистрация T1D1 на шине USB.')
    except (OSError, UnicodeError):
        raise access.Refused('Не удалось сверить устройство в sysfs.') from None
    return boot, path, number, inode


@dataclass(frozen=True)
class Sample:
    level: int
    counter: int
    voltage: int
    temperature: int
    status: int


def parse_battery(report):
    def field(name):
        values = re.findall(r'^[ \t]*' + re.escape(name) + r':[ \t]*(\S+)[ \t]*$',
                            report.replace('\r', ''), re.M)
        if len(values) != 1:
            raise access.Refused('Нет однозначного поля BatteryService.')
        return values[0]

    if 'UPDATES STOPPED' in report.upper():
        raise access.Refused('Обновление данных батареи остановлено.')
    if (field('USB powered') != 'true' or field('AC powered') != 'false'
            or field('Wireless powered') != 'false' or field('Dock powered') != 'false'):
        raise access.Refused('Изменился источник питания.')
    if field('health') != '2' or field('present') != 'true':
        raise access.Refused('Проверьте состояние батареи.')
    if field('scale') != '100':
        raise access.Refused('Неизвестная шкала заряда.')
    try:
        sample = Sample(*(int(field(key)) for key in
                          ('level', 'Charge counter', 'voltage', 'temperature', 'status')))
    except ValueError:
        raise access.Refused('Неверный формат показаний.') from None
    if not (0 <= sample.level <= 100 and sample.counter > 0 and sample.voltage > 0):
        raise access.Refused('Недостоверные показания BatteryService.')
    return sample


def counter_cycle(sample):
    """Гипотеза для MIN RU с charge_full 7 400 000, без коррекции показаний."""
    center = sample.level * 10
    for permille in range(max(0, center - 5), min(1000, center + 4) + 1):
        cycle, remainder = divmod(7_400_000 * permille, 1 << 32)
        if remainder // 1000 == sample.counter:
            return cycle
    return None


def run(count, interval):
    try:
        serial = access.target()
        initial = session(serial)
        first = None
        cycles = set()
        for index in range(count):
            if index:
                time.sleep(interval)
                if session(serial) != initial:
                    raise access.Refused('Сменилась загрузка или USB-подключение между замерами.')
            if access.adb(serial, 'shell', 'getprop', 'sys.boot_completed') != '1':
                raise access.Pending('Загрузка не завершена.')
            sample = parse_battery(access.adb(serial, 'shell', 'dumpsys', 'battery'))
            if session(serial) != initial:
                raise access.Refused('Сменилась загрузка или USB-подключение во время чтения.')
            cycles.add(counter_cycle(sample))
            now = time.monotonic()
            if first is None:
                first, start = sample, now
            print(f'{now - start:.1f} с, {sample.level}%, {sample.voltage} мВ, '
                  f'{sample.temperature / 10:.1f} °C, счётчик {sample.counter}, '
                  f'статус {sample.status}', flush=True)
        if 1 in cycles:
            print('Возможное переполнение счётчика T1D1. Показания приведены без коррекции.')
        delta = ('разность счётчика скрыта из-за возможного перехода через границу'
                 if {0, 1} <= cycles else f'счётчика {sample.counter - first.counter:+d}')
        print(f'Изменение уровня {sample.level - first.level:+d} п. п., '
              f'{delta}. '
              'Устойчивая зарядка от адаптера требует отдельной проверки.')
        return 0
    except (access.Refused, access.Pending) as error:
        print(f'Серия не завершена. {error}', file=sys.stderr)
    except (OSError, UnicodeError):
        print('Ошибка локальной привязки или чтения ADB.', file=sys.stderr)
    return 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--count', type=int, default=5, help='число замеров, минимум 2')
    parser.add_argument('--interval', type=int, default=30, help='пауза в секундах')
    args = parser.parse_args()
    if args.count < 2 or args.interval < 1:
        parser.error('Нужны минимум два замера с паузой от одной секунды.')
    sys.exit(run(args.count, args.interval))
