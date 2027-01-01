"""Проверка чтения через USB и Wi-Fi на ранее сопряжённом T1D1 в доверенной сети."""
import argparse
from dataclasses import dataclass
import ipaddress
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
TLS = '_adb-tls-connect._tcp'


class Refused(Exception):
    """Only fixed messages may reach the console."""


class Pending(Exception):
    """The target transport or Android service is not ready yet."""


def target():
    serial = (ROOT / '.target').read_bytes().strip()
    with (ROOT / 'session.log').open('rb') as log:
        first = next((line.split()[0] for line in log if b'product:T40Air_ROW' in line), None)
    if not re.fullmatch(rb'[A-Za-z0-9][A-Za-z0-9_-]{1,63}', serial) or first != serial:
        raise Refused('Привязка T1D1 не совпала.')
    return serial.decode('ascii')


def adb(device, *args):
    try:
        result = subprocess.run(['adb', '-s', device, *args], capture_output=True,
                                stdin=subprocess.DEVNULL, timeout=6)
    except subprocess.TimeoutExpired:
        raise Pending('Истекло время ответа ADB.') from None
    if (b'unauthorized' in result.stderr or result.stdout.strip() == b'unauthorized'
            or (args[0] == 'connect' and b'failed to authenticate' in result.stdout.lower())):
        raise Refused('Клиент ADB не авторизован.')
    if result.returncode:
        if args == ('get-state',) and b'not found' in result.stderr:
            return 'absent'
        raise Pending('Канал ADB недоступен.')
    return result.stdout.decode('utf-8').rstrip('\r\n')


@dataclass(frozen=True)
class Snapshot:
    boot: str
    ssid: str
    bssid: str
    address: str
    port: str


def identify(device, serial):
    if adb(device, 'get-state') != 'device':
        raise Pending('USB не готов.' if device == serial else 'Wi-Fi ADB не готов.')
    if adb(device, 'get-devpath').startswith('usb:') != (device == serial):
        raise Refused('Не подтверждён тип подключения.')

    def shell(*args):
        return adb(device, 'shell', *args)

    if shell('getprop', 'ro.serialno') != serial:
        raise Refused('Идентификатор устройства не совпал.')
    if shell('getprop', 'ro.product.vendor.device') != 'T40Air_ROW':
        raise Refused('Устройство не подтверждено.')
    boot = shell('cat', '/proc/sys/kernel/random/boot_id')
    if not re.fullmatch(r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}', boot):
        raise Refused('Не удалось определить сеанс загрузки.')
    return boot


def valid_port(value):
    return bool(re.fullmatch('[1-9][0-9]{0,4}', value)) and int(value) <= 65535


def wifi_identity(status):
    """Match the connected network and the single WifiInfo record on Android 14."""
    lines = status.split('\n')
    names = [line for line in lines if line.startswith('Wifi is connected to ')]
    info = [line for line in lines if line.startswith('WifiInfo:')]
    if len(names) != 1 or len(info) != 1:
        raise Pending('Нет однозначных данных о подключении Wi-Fi.')
    match = re.fullmatch(r'Wifi is connected to "([^\r\n]+)"', names[0])
    if not match or match[1] == '<unknown ssid>':
        raise Pending('Нет однозначного имени сети.')
    ssid = match[1]
    prefix = f'WifiInfo: SSID: "{ssid}", BSSID: '
    if not info[0].startswith(prefix) or info[0].count(', BSSID:') != 1:
        raise Pending('Нет однозначных данных о точке Wi-Fi.')
    point = info[0][len(prefix):].partition(',')[0].lower()
    if not re.fullmatch(r'(?:[0-9a-f]{2}:){5}[0-9a-f]{2}', point):
        raise Pending('Недоступен идентификатор точки Wi-Fi.')
    octets = bytes.fromhex(point.replace(':', ''))
    if octets[0] & 1 or octets in (bytes(6), b'\x02' + bytes(5)):
        raise Pending('Недопустимый идентификатор точки Wi-Fi.')
    return ssid, point


def read_channel(device, serial, before=None):
    boot = identify(device, serial)

    def shell(*args):
        return adb(device, 'shell', *args)

    if before and boot == before.boot:
        raise Pending('Новой загрузки пока нет.')
    if shell('getprop', 'sys.boot_completed') != '1':
        raise Pending('Android загружается.')
    if (shell('id', '-u') != '2000' or shell('getenforce') != 'Enforcing'
            or shell('getprop', 'ro.adb.secure') != '1'
            or shell('getprop', 'persist.sys.phh.adb_secure') != '1'):
        raise Refused('Не подтверждены защита ADB, UID оболочки или Enforcing.')
    if any(shell('getprop', key) not in ('', '0', '-1')
           for key in ('service.adb.tcp.port', 'persist.adb.tcp.port')):
        raise Refused('Обнаружена настройка ADB TCP без TLS.')
    if shell('settings', 'get', 'global', 'adb_wifi_enabled') != '1':
        raise Pending('Беспроводная отладка не включена.')
    ssid, bssid = wifi_identity(shell('cmd', 'wifi', 'status'))
    if before and ssid != before.ssid:
        raise Refused('После загрузки выбрана другая сеть.')
    port = shell('getprop', 'service.adb.tls.port')
    if port and not valid_port(port):
        raise Pending('Нет порта TLS.')
    addresses = re.findall(r'\binet ([0-9.]+)/', shell('ip', '-o', '-4', 'addr', 'show', 'dev', 'wlan0'))
    if len(addresses) != 1:
        raise Pending('Нет однозначного адреса Wi-Fi.')
    address = ipaddress.IPv4Address(addresses[0])
    if address.is_loopback or address.is_multicast or address.is_unspecified or address.is_reserved:
        raise Refused('Недопустимый адрес Wi-Fi.')
    if shell('getprop', 'ro.serialno') != serial or shell('cat', '/proc/sys/kernel/random/boot_id') != boot:
        raise Refused('Устройство или сеанс изменились во время чтения.')
    return Snapshot(boot, ssid, bssid, str(address), port)


def tls_service(serial, usb):
    services = []
    endpoints = []
    for line in adb(serial, 'mdns', 'services').splitlines():
        fields = line.split()
        if len(fields) != 3:
            continue
        name, kind, endpoint = fields
        if kind.removesuffix('.') != TLS:
            continue
        endpoints.append(endpoint)
        if re.fullmatch(r'adb-' + re.escape(serial) + r'-[A-Za-z0-9_-]+', name):
            services.append((name + '.' + TLS, endpoint))
    if len(services) != 1:
        raise Pending('Нет однозначного объявления ADB TLS для T1D1.')
    name, endpoint = services[0]
    if endpoints.count(endpoint) != 1:
        raise Pending('На одном адресе и порту объявлены разные службы ADB TLS.')
    address, _, port = endpoint.rpartition(':')
    if address != usb.address or not valid_port(port) or (usb.port and port != usb.port):
        raise Pending('Нет подтверждённого объявления для адреса Wi-Fi планшета.')
    return name, endpoint


def check(serial, before=None, reconnect=None):
    usb = read_channel(serial, serial, before)
    name, endpoint = tls_service(serial, usb)
    device = name
    if adb(name, 'get-state') == 'absent':
        # An mDNS record alone must never authorize a connection by address.
        if not usb.port:
            raise Pending('Порт TLS не виден. Ждём штатного подключения по имени службы.')
        device = endpoint
        if before and reconnect and adb(device, 'get-state') == 'absent':
            if read_channel(serial, serial) != usb or tls_service(serial, usb) != (name, endpoint):
                raise Refused('Состояние USB изменилось перед подключением.')
            reconnect(device)
    wifi = read_channel(device, serial)
    if usb != wifi or read_channel(serial, serial) != usb:
        raise Refused('Каналы относятся к разным загрузкам, сетям, точкам доступа или портам.')
    if tls_service(serial, usb) != (name, endpoint):
        raise Refused('Объявление ADB TLS изменилось во время проверки.')
    return usb


def watch(serial, before, seconds):
    end = time.monotonic() + seconds
    reason = 'Нет результата.'
    attempted = set()

    def reconnect(endpoint):
        if endpoint not in attempted and time.monotonic() < end:
            attempted.add(endpoint)
            adb(serial, 'connect', endpoint)

    while time.monotonic() < end:
        try:
            current = check(serial, before, reconnect)
        except Pending as error:
            reason = str(error)
            time.sleep(min(3, max(0, end - time.monotonic())))
        else:
            if time.monotonic() <= end:
                return current
            break
    raise Refused('Ожидание завершено. ' + reason)


def report_port(snapshot):
    if not snapshot.port:
        print('Свойство порта TLS недоступно. Проверен действующий канал по имени службы.')


def main(seconds):
    try:
        serial = target()
        before = check(serial)
        report_port(before)
        print('Текущая загрузка. Успешное чтение по USB и Wi-Fi.', flush=True)
        if seconds:
            report_port(watch(serial, before, seconds))
            print('Новая загрузка. Сеть и T1D1 совпали. Чтение по USB и Wi-Fi успешно.')
        print('Очистка данных и отказ незнакомому клиенту требуют отдельной проверки.')
        return 0
    except (Refused, Pending) as error:
        print(str(error), file=sys.stderr)
    except (OSError, ValueError):
        print('Ошибка локальной привязки, ADB или формата ответа.', file=sys.stderr)
    return 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--watch', type=int, default=0, metavar='SECONDS',
                        help='после исходной проверки ждать новую загрузку и проверить оба канала снова')
    args = parser.parse_args()
    if args.watch < 0:
        parser.error('Недопустимое время ожидания.')
    sys.exit(main(args.watch))
