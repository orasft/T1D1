# ![LineageOS 21 для Teclast T40 Air T1D1 · неофициальный порт TrebleDroid](docs/assets/t1d1.svg)

![Android 14](docs/assets/badge-android.svg)
![LineageOS 21](docs/assets/badge-lineage.svg)
![Unisoc T616](docs/assets/badge-platform.svg)
![ARM64](docs/assets/badge-architecture.svg)
![Экспериментальный порт](docs/assets/badge-status.svg)

[Установка и возврат](docs/install.md) · [Сборка](docs/release.md#build) · [Диагностика](docs/diagnostics.md) · [План до 1.0](docs/roadmap.md)

**На Teclast T40 Air T1D1 работает MIN RU.** Планшет загрузил Android 14 в слоте A с русским интерфейсом и SELinux Enforcing. Для запуска готовой GSI от Andy Yan исправили [fstab](vendor2/fstab) в заводском `vendor_boot`.

> **Переход на Vanilla отложен.** У [93 общих пакетов и платформы](docs/diagnostics.md#vanilla-signers) различаются сертификаты подписантов. Устойчивая зарядка и возврат доступа после очистки не подтверждены. При проверке [ADB не требовал аутентификации](docs/diagnostics.md#adb-tls). Подключайтесь только к доверенной сети и проверенному USB-хосту. При последней проверке беспроводная отладка была выключена.

## Интерфейс T1D1

| Рабочий стол Quickstep | Настройки экрана |
| :---: | :---: |
| [![Ярлыки Google Play, F-Droid, браузера и настроек](docs/assets/quickstep.png)](docs/assets/quickstep.png) | [![Ночная подсветка и LiveDisplay на русском языке](docs/assets/display.png)](docs/assets/display.png) |

Фрагменты снимков от 30 декабря 2026 года. На MIN RU набор ярлыков может отличаться.

В сборку входят [10 космических обоев](docs/wallpapers.md) для главного экрана. [Как перенести альбом и выбрать фон](docs/install.md#wallpapers) без перепрошивки.

## Три варианта системы

![Распакованные образы в МиБ. Google GSI — 3 057,2. MIN RU — 3 008,9. Vanilla — 2 433,1.](docs/assets/system-size.svg)

| Образ | Состав | Проверка |
| --- | --- | --- |
| [Google GSI](docs/working.sha256) | Полная `bgN` | [Загрузилась](docs/diagnostics.md#stock-boot). Сохранена для возврата |
| [**MIN RU**](docs/diagnostics.md#min-ru) | Google Play и F-Droid для установки приложений. Удалили 16 приложений | На планшете. После замены `system_a` без очистки сверены три раздела |
| [Vanilla](docs/diagnostics.md#vanilla) | `bvN` без Google и заменителей, со [штатными приложениями](docs/packages.md) | [Проверена на ПК](docs/release.md#vanilla). На планшете не запускалась |

На ПК проверены [образы для возврата к MIN RU](docs/release.md#return-min-ru) и [размеры комплектов](docs/diagnostics.md#return-check). Восстановление данных ещё предстоит проверить.

MIN RU меньше полной GSI на **48,3 МиБ**. Vanilla меньше MIN RU ещё на **575,8 МиБ**.

## Проверки на планшете

Наблюдения на полной GSI и MIN RU по 31 декабря 2026 года. [Результаты по профилям](docs/diagnostics.md)

| Подсистема | Что подтверждено | Что проверить |
| --- | --- | --- |
| [Экран](docs/diagnostics.md#display-thermal) | Quickstep, 1200 × 2000, Android сообщает 56 Гц | Два окна, плавность |
| Память и запуск | Доступ к `/data`, перезагрузка | Холодный старт, первый запуск MIN RU после очистки |
| Wi-Fi и USB | Сеть, ADB, fastbootd | Авторизация ADB, MTP и OTG |
| [Питание](docs/diagnostics.md#vanilla) | За 10 минут по USB заряд остался на 69% | Зарядка от адаптера, [температурная защита](docs/diagnostics.md#thermal-static), глубокий сон без USB |
| Датчики | События движения и приближения | Поворот, точность, нагрев |
| Камеры и звук | Видны три камеры, динамик и микрофон | Съёмка, воспроизведение, запись |
| Bluetooth и GPS | Службы запущены | Сопряжение, приём спутников |
| LTE, SIM, microSD | Нет результатов | Функциональные тесты |

[Паспорт и фото Teclast](https://www.teclast.com/zt/T40Air/) · [Следующие проверки](docs/next-chat.md) · [Почему OTA отключено](docs/ota.md)

## Как загружается полная GSI

![Слот A с заводским boot, исправленным vendor_boot и разделами super](docs/assets/partitions.svg)
![От ядра через раннее обнаружение vbmeta и проверку AVB до Quickstep](docs/assets/boot-flow.svg)

| Компонент | Роль |
| --- | --- |
| `boot_a` | В базовом комплекте заводской. На MIN RU [запущен Magisk 31.1](docs/diagnostics.md#magisk-min-ru). Выдача root приложению после загрузки не подтверждена |
| `vendor_boot_a` | Ранний поиск `vbmeta_system` и `vbmeta_product` устранил [цикл загрузки](docs/diagnostics.md#boot-loop) |
| `vendor`, `odm`, `vendor_dlkm` | Заводские разделы с проверкой AVB |

## Сборка и возврат

![Локальная сборка vendor_boot проверена по SHA-256](docs/assets/badge-build.svg)

Только **T1D1 V1.04 от 22.11.2023**, ARM64 Virtual A/B. В репозитории есть исходники и проверки. Образы хранятся локально.

| Задача | Где начать |
| --- | --- |
| Подготовить файлы | [Заводская база Teclast](https://en.teclast.com/firmwaredownload/) · [GSI Andy Yan от 20.12.2026](https://sourceforge.net/projects/andyyan-gsi/files/lineage-21-pre-qpr2-td/) |
| Собрать `vendor_boot` | [Команды для Linux](docs/release.md#build) · [Сборщик](vendor2/build.py) · [SHA-256](vendor2/check.sha256) |
| Установить полную GSI | [Инструкция для разблокированного T1D1](docs/install.md) · [Возврат к V1.04](docs/install.md#возврат) |
| Проверить CI | [Синтаксис в ветках](.github/workflows/syntax.yml) · [Выпуск по новому тегу](.github/workflows/release.yml) |

> **Возможна потеря данных.** До записи нужны резервная копия, устойчивая зарядка, заряд от 30% и проверенный путь возврата. После записи сверьте SHA-256 каждого раздела полным чтением. Полное восстановление на стенде ещё не проверено. Не прошивайте полный PAC или старый `vendor-gsi.img`. Не блокируйте загрузчик.

[История](docs/history.md) · [Решения](docs/decisions.md) · [Границы публикации](docs/audit.md) · [LineageOS](https://wiki.lineageos.org/) · [AOSP и Apache 2.0](docs/Apache-2.0.txt)
