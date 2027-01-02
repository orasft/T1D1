# ![LineageOS 21 для Teclast T40 Air T1D1 · неофициальный порт TrebleDroid](docs/assets/t1d1.svg)

![Android 14](docs/assets/badge-android.svg)
![LineageOS 21](docs/assets/badge-lineage.svg)
![Unisoc T616](docs/assets/badge-platform.svg)
![ARM64](docs/assets/badge-architecture.svg)
![Экспериментальный порт](docs/assets/badge-status.svg)

Неофициальный порт **LineageOS 21 для Teclast T40 Air T1D1** на Unisoc T616. Адаптируем готовую GSI ARM64 Virtual A/B под заводское ядро и драйверы V1.04. Цель версии 1.0 — чистая установка с microG, Magisk, LSPosed и русским интерфейсом.

[Состояние стенда](docs/context.md) · [План 1.0](docs/roadmap.md) · [Сборка](docs/release.md#build) · [Установка](docs/install.md) · [Правила для агентов](AGENTS.md)

| [![Teclast T40 Air со стороны экрана и задней панели](https://www.teclast.com/zt/T40Air/images/ztpic/5.jpg)](https://www.teclast.com/zt/T40Air/images/ztpic/5.jpg) | [![Вид T40 Air спереди, сзади и с четырёх торцов](https://www.teclast.com/zt/T40Air/images/ztpic/3.jpg)](https://www.teclast.com/zt/T40Air/images/ztpic/3.jpg) |
| :---: | :---: |
| [Экран и корпус](https://www.teclast.com/zt/T40Air/images/ztpic/5.jpg) | [Камеры, кнопки и разъёмы](https://www.teclast.com/zt/T40Air/images/ztpic/3.jpg) |

Изображения из [галереи производителя Teclast](https://www.teclast.com/zt/T40Air/). Снимки интерфейса с тестового планшета приведены ниже.

## Минимум при максимуме

Сохраняем рабочий стол Quickstep, штатные приложения LineageOS и привычные настройки. Для каждого дополнительного компонента проверяем, какую функцию он даёт и сколько места занимает.

- **Совместимость приложений.** В целевом профиле используем microG без GApps и магазина. Переводим «Настройки TrebleDroid» целиком, включая диалоги.
- **Права под контролем владельца.** В [Magisk 31.1](https://github.com/topjohnwu/Magisk/releases/tag/v31.1) владелец заранее выдаёт или отзывает доступ отдельного приложения в разделе «Суперпользователь».
- **Два каталога модулей.** В комплект должны входить менеджер с доступом к репозиторию модулей Magisk и [LSPosed](https://github.com/LSPosed/LSPosed) с [каталогом модулей Xposed](https://modules.lsposed.org/). Владелец сам выбирает расширения. Для LSPosed он также указывает приложения, в которых они будут работать.

## Состояние на 2 января 2027 года

**[Первая сборка microG снята с использования](docs/diagnostics.md#microg-r2).** После удаления кэша TrebleApp был повреждён файл Stk.odex приложения SIM Toolkit. В [комплекте R2](docs/release.md#microg-kit) исправили работу с общим блоком ext4. [Проверили повторную сборку и автономную распаковку R2](docs/diagnostics.md#microg-r2-zip). На ПК сверили [пакеты, перевод TrebleApp и параметры ядра V1.04](docs/diagnostics.md#microg-build).

**На планшете [записана первая сборка microG](docs/diagnostics.md#microg-flash).** После одной очистки и перезапуска USB ADB отклонил неподтверждённый ключ. Обратное чтение и первый запуск ещё не подтверждены. Не повторяйте сброс.

**Ранее** загрузилась LineageOS 21 с [минимальным MindTheGapps](docs/diagnostics.md#mtg-live). После замены `system_a` без сброса сверили три раздела и открыли Play Маркет без входа. [Автономный ZIP Google Play](docs/release.md#google-kit) проверили отдельно на ПК. [Системное OTA отключено](docs/ota.md).

**До безопасной эксплуатации** остаются [шесть задач P0](docs/roadmap.md). Помимо комплекта нужны проверка защиты данных, замеры зарядки от адаптера, подтверждение температурной защиты и авторизации ADB, а также десять успешных запусков с microG. До подтверждения температурной защиты исключите нагрузочные тесты.

Для установки одним ZIP через USB [подготовили исходники Lineage Recovery 21](docs/recovery.md) и конфигурацию T1D1. Образ recovery и ZIP для `adb sideload` ещё не собраны. Архив Google Play предназначен только для установки через ПК по прежней инструкции.

**Безопасность.** При проверке MindTheGapps [обязательная проверка клиента ADB была выключена](docs/diagnostics.md#mtg-usb-trust). Оставьте беспроводную отладку выключенной. Для [сбора диагностики](docs/diagnostics.md#qa-jan2) используйте доверенный ПК с Linux. После [смены регистрации USB](docs/diagnostics.md#mtg-usb-session) начните новую серию, даже если Android не перезагружался. [Проверку смены точки Wi-Fi](docs/diagnostics.md#wifi-roaming) выполнили на ПК.

**Сон на профиле Google Play.** В журнале [30 пробуждений SystemUI](docs/diagnostics.md#mtg-wake) примерно через пять секунд после тайм-аута экрана. Расход в покое пока неизвестен.

[Перенос данных между профилями](docs/install.md#profile-transfer) · [Диагностика устройства](docs/diagnostics.md#qa-jan2) · [Ограничения Google Play](docs/diagnostics.md#mtg-grants) · [Следующие проверки](docs/next-chat.md)

## Интерфейс T1D1

| Рабочий стол Quickstep | Настройки экрана |
| :---: | :---: |
| [![Ярлыки Google Play, F-Droid, браузера и настроек](docs/assets/quickstep.png)](docs/assets/quickstep.png) | [![Ночная подсветка и LiveDisplay на русском языке](docs/assets/display.png)](docs/assets/display.png) |

Фрагменты снимков от 30 декабря 2026 года. На MIN RU набор ярлыков может отличаться.

В патч и установочный комплект входят [10 космических обоев](docs/wallpapers.md) для главного экрана. [Как перенести альбом и выбрать фон](docs/install.md#wallpapers) без перепрошивки.

## Ранее проверенные варианты системы

![Распакованные образы в МиБ. Google GSI — 3 057,2. MIN RU — 3 008,9. Vanilla — 2 433,1.](docs/assets/system-size.svg)

| Образ | Состав | Проверка |
| --- | --- | --- |
| [Google GSI](docs/working.sha256) | Полная `bgN` | [Загрузилась](docs/diagnostics.md#stock-boot) |
| [**MIN RU**](docs/diagnostics.md#min-ru) | Google Play и F-Droid для установки приложений. Удалили 16 приложений | После замены `system_a` без очистки сверены три раздела |
| [Vanilla](docs/diagnostics.md#vanilla) | `bvN` без Google и заменителей, со [штатными приложениями](docs/packages.md) | На ПК проверены [образ](docs/release.md#vanilla), [ресурсы и обработчики файлов](docs/packages.md#vanilla-intents). [Первый запуск подтверждён](docs/diagnostics.md#stand-transition) |
| [Vanilla с MindTheGapps](docs/diagnostics.md#mindthegapps) | 2 600 МиБ, добавлены сервисы Google Play, Google Services Framework и Play Маркет | [Загрузка и запуск Play Маркета](docs/diagnostics.md#mtg-live) |

**[AmneziaVPN](docs/install.md#amnezia) — обязательное пользовательское приложение T1D1.** На прежнем профиле [открыли версию 5.1.1.10 из Quickstep и проверили Xray](docs/diagnostics.md#amnezia-live). [Без VPN проверенные запросы блокируются](docs/diagnostics.md#vpn-lockdown). [Встроенный Xray](docs/xray.md) пока доступен только в исходниках экспериментального дерева.

MIN RU меньше полной GSI на **48,3 МиБ**. Vanilla меньше MIN RU ещё на **575,8 МиБ**. При [одинаковом сжатии](docs/diagnostics.md#same-gzip) разница составляет **117,1 МиБ**. После очистки на Vanilla [сняли показания /data](docs/diagnostics.md#vanilla-boot2). Объём пользовательских данных изменился, сравнение свободного места пока некорректно.

## Проверки на планшете

[Наблюдения на полной GSI и MIN RU](docs/diagnostics.md) по 31 декабря 2026 года. На Vanilla [проверили выбор приложений Android](docs/diagnostics.md#vanilla-resolution). Открытие файлов и работу оборудования проверяем отдельно.

1 января в заводских файлах нашли [модули охлаждения CPU и GPU](docs/diagnostics.md#thermal-static). На MIN RU [ядро показало температуры 15 зон](docs/diagnostics.md#min-ru-live), а Thermal HAL не вернул температур. На [Vanilla](docs/diagnostics.md#vanilla-boot2) HAL тоже не показал температур. До проверки защиты на устройстве исключены нагрузочные тесты.

| Подсистема | Что подтверждено | Что проверить |
| --- | --- | --- |
| [Экран](docs/diagnostics.md#display-thermal) | Quickstep, 1200 × 2000, Android сообщает 56 Гц | Два окна, плавность |
| Память и запуск | Доступ к `/data`, перезагрузка | Холодный старт и первый запуск с microG после очистки |
| Wi-Fi и USB | Сеть, ADB, fastbootd | Авторизация ADB, [проверка обоих каналов](docs/diagnostics.md#host-access), MTP и OTG |
| [Питание](docs/diagnostics.md#usb-repeat) · [повторить замер](docs/diagnostics.md#usb-power) | В двух сериях по USB уровень остался на 84%, роста счётчика не было | Зарядка от адаптера, [температурная защита](docs/diagnostics.md#thermal-runtime), глубокий сон без USB |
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

[Деревья LineageOS для T1D1](docs/official-lineageos-gap.md) пока экспериментальные. Исходников ядра в репозитории нет. Для сборки патча эти деревья не нужны.

## Быстрая проверка без планшета

В корне репозитория на Linux x86_64 с Python 3.11+ и Bash выполните следующие команды. Для упаковки нужно 2 ГиБ свободного места. Если `dist/` уже существует, сохраните его под другим именем.

```bash
python3 -m unittest discover -s tests
python3 tools/release.py source
(cd dist && sha256sum -c SHA256SUMS)
```

Команда `source` упаковывает исходники и альбом «Космос» в `dist/T1D1-patch.tar`. Для проверки самого образа нужны оригинал `stock/vendor_boot.img` и [режим verified](docs/release.md#build). Для разработки доступны [Dev Container](.devcontainer/README.md) и [проверки перед публикацией](AGENTS.md#checks).

## Сборка и установка

[Скачать исходный патч от 2 января 2027 года](https://github.com/orasft/T1D1/releases/tag/patch-2027.01.02) · [Результаты проверки](docs/diagnostics.md#patch-20270102)

Для сборки на ПК нужен собственный заводской `vendor_boot.img` версии V1.04. Образы разделов и GSI в выпуск не входят.

![Локальная сборка vendor_boot проверена по SHA-256](docs/assets/badge-build.svg)

[Инструкция по установке](docs/install.md) разделяет план чистой установки и ранее проверенные профили. Не переносите размеры разделов Google GSI на новый образ.

| Задача | Где начать |
| --- | --- |
| Подготовить файлы | [Заводская база Teclast](https://en.teclast.com/firmwaredownload/) · [GSI Andy Yan от 20.12.2026](https://sourceforge.net/projects/andyyan-gsi/files/lineage-21-pre-qpr2-td/) |
| Собрать `vendor_boot` | [Команды для Linux](docs/release.md#build) · [Сборщик](vendor2/build.py) · [SHA-256](vendor2/check.sha256) |
| Подготовить установку | [Проверки на разблокированном T1D1](docs/install.md) |
| Проверить CI | [Синтаксис в ветках](.github/workflows/syntax.yml) · [Выпуск по новому тегу](.github/workflows/release.yml) |

**Чистая установка стирает данные.** Перед записью проверьте устройство, совместимость, устойчивую зарядку, заряд от 30% и SHA-256. После записи сверьте каждый раздел полным чтением. Не прошивайте полный PAC или старый `vendor-gsi.img`. Не блокируйте загрузчик.

[История](docs/history.md) · [Решения](docs/decisions.md) · [Границы публикации](docs/audit.md) · [LineageOS](https://wiki.lineageos.org/) · [AOSP и Apache 2.0](docs/Apache-2.0.txt)
