# ![LineageOS 21 для Teclast T40 Air T1D1 · неофициальный порт TrebleDroid](docs/assets/t1d1.svg)

![Android 14](docs/assets/badge-android.svg)
![LineageOS 21](docs/assets/badge-lineage.svg)
![Unisoc T616](docs/assets/badge-platform.svg)
![ARM64](docs/assets/badge-architecture.svg)
![Экспериментальный порт](docs/assets/badge-status.svg)

Неофициальный порт **LineageOS 21 TrebleDroid (Android 14)** для Teclast T40 Air **T1D1** на Unisoc T616, ARM64 Virtual A/B. Используем готовую GSI Andy Yan и исправляем [first-stage fstab](vendor2/fstab) в заводском `vendor_boot` версии **V1.04 от 22.11.2023**. В репозитории есть исходники патча, тесты и инструкции. Образы прошивок остаются у владельца.

[Состояние стенда](docs/context.md) · [План Vanilla 1.0](docs/roadmap.md) · [Сборка](docs/release.md#build) · [Установка и возврат](docs/install.md) · [Правила для агентов](AGENTS.md)

**[Поддержка Google Play](docs/install.md#google-play)** доступна в отдельном профиле LineageOS 21. При [локальной сборке](docs/release.md#mindthegapps) в копию Vanilla добавляются три приложения из MindTheGapps 14 ARM64 и четыре XML. Исходная Vanilla остаётся без Google.

## Состояние на 2 января 2027 года

**На T1D1 загрузилась LineageOS 21 с [минимальным MindTheGapps](docs/diagnostics.md#mtg-live).** Без сброса заменили только `system_a`. Сверили три раздела, открыли Play Маркет и вернулись в Quickstep. Основной язык — русский. Вход и загрузку приложений не проверяли.

Этот эксперимент оцениваем отдельно от Vanilla 1.0 Stable. [Обновления GmsCore и Play Маркета находятся в пользовательском разделе](docs/diagnostics.md#mtg-return). [В модели на ПК](docs/diagnostics.md#migration-pc) обновления могут остаться после замены системы, а данные исчезнувших пакетов могут быть удалены. Реальный возврат с сохранением данных пока не проверен. [Системное OTA отключено](docs/ota.md).

[На ПК проверены копии исходной Vanilla, MIN RU и заводской V1.04](docs/diagnostics.md#return-recheck). [Копию MindTheGapps с подписью AVB проекта](docs/diagnostics.md#mtg-avb) проверили отдельно. На планшете осталась версия без этой подписи. [Уровень исправлений vendor](docs/diagnostics.md#mtg-protection) остаётся от 5 ноября 2023 года. [Копии данных](docs/diagnostics.md#data-check) неполные. [Девять баз MIN RU восстановили на ПК](docs/diagnostics.md#sqlite-restore). Для [испытания импорта в Etar](docs/diagnostics.md#etar-copies) подготовили отдельные ICS. [На ПК Etar передал редактору только первое событие общего файла](docs/diagnostics.md#migration-parsers). Сохранение на Android ещё не проверено. При [переносе будильников](docs/diagnostics.md#alarm-transfer) через SET_ALARM можно случайно включить выключенные записи. [DeskClock различает системную мелодию и тишину](docs/diagnostics.md#alarm-match).

> **Не повторяйте установку или очистку.** [Подписи пакетов различаются](docs/diagnostics.md#vanilla-signers). В [копии настроек Vanilla](docs/diagnostics.md#vanilla-settings) не нашли доверенного ключа ПК. [Автоматическое восстановление доступа](docs/diagnostics.md#trust-reset) пока не обеспечено.
>
> **Используйте только доверенную сеть и USB-хост.** При [сетевой проверке](docs/diagnostics.md#adb-tls) служба ADB сообщила, что не требует аутентификации. После [отключения беспроводной отладки](docs/diagnostics.md#usb-offline) adbd перестал слушать TCP, но обязательная аутентификация осталась выключенной. Доверие к ПК не подтверждено. [Текущая точка Wi-Fi отсутствует в списке ADB из Vanilla](docs/diagnostics.md#mtg-ap-match). [Проверка с ПК](docs/diagnostics.md#host-roaming) отклоняет смену точки во время сверки USB и Wi-Fi. [Обе версии adbd в исходной Vanilla](docs/diagnostics.md#vanilla-adbd) читают `ro.adb.secure`. На текущем профиле значение равно 0. [После смены загрузки с MindTheGapps](docs/diagnostics.md#mtg-usb-trust) в таблицах TCP оболочки видели только локальные слушатели AmneziaVPN.

[На Vanilla](docs/diagnostics.md#vanilla-usb-listen) при трёх проверках по USB оболочка не видела слушающих TCP-сокетов. [Сбой подсчёта температур](docs/diagnostics.md#vanilla-thermal-count) воспроизвели на ПК в заводских библиотеках. [На MindTheGapps](docs/diagnostics.md#mtg-thermal-ready) Android показывает готовность HAL и статус 0 даже при пустом списке температур. [Оболочка не получила доступ через su](docs/diagnostics.md#mtg-protection). Защита от перегрева пока не подтверждена.

На профиле Google Play [сверили подписи и разрешения после обновлений](docs/diagnostics.md#mtg-grants). [Ошибка поиска subscribedfeeds повторилась](docs/diagnostics.md#mtg-messages). Уведомления GmsCore ограничены. Play Маркет получил разрешение на уведомления. [Показания PowerStats](docs/diagnostics.md#mtg-powerstats) непригодны для оценки расхода по компонентам. Доставка push и расход без USB пока не проверены.

[На планшете сверили обработчики импорта и компоненты ярлыков](docs/diagnostics.md#migration-input). Для части ярлыков из MIN RU нет установленных приложений. [Одному доступному ярлыку нужно другое место на видимой панели](docs/diagnostics.md#quickstep-grid). [Скрытие значков и видимость виджетов](docs/diagnostics.md#quickstep-filter) проверять отдельно.

## Интерфейс T1D1

| Рабочий стол Quickstep | Настройки экрана |
| :---: | :---: |
| [![Ярлыки Google Play, F-Droid, браузера и настроек](docs/assets/quickstep.png)](docs/assets/quickstep.png) | [![Ночная подсветка и LiveDisplay на русском языке](docs/assets/display.png)](docs/assets/display.png) |

Фрагменты снимков от 30 декабря 2026 года. На MIN RU набор ярлыков может отличаться.

В патч и установочный комплект входят [10 космических обоев](docs/wallpapers.md) для главного экрана. [Как перенести альбом и выбрать фон](docs/install.md#wallpapers) без перепрошивки.

## Три варианта системы

![Распакованные образы в МиБ. Google GSI — 3 057,2. MIN RU — 3 008,9. Vanilla — 2 433,1.](docs/assets/system-size.svg)

| Образ | Состав | Проверка |
| --- | --- | --- |
| [Google GSI](docs/working.sha256) | Полная `bgN` | [Загрузилась](docs/diagnostics.md#stock-boot). Сохранена для возврата |
| [**MIN RU**](docs/diagnostics.md#min-ru) | Google Play и F-Droid для установки приложений. Удалили 16 приложений | Вариант возврата. После замены `system_a` без очистки сверены три раздела |
| [Vanilla](docs/diagnostics.md#vanilla) | `bvN` без Google и заменителей, со [штатными приложениями](docs/packages.md) | На ПК проверены [образ](docs/release.md#vanilla), [ресурсы и обработчики файлов](docs/packages.md#vanilla-intents). [Первый запуск подтверждён](docs/diagnostics.md#stand-transition) |
| [Vanilla с MindTheGapps](docs/diagnostics.md#mindthegapps) | 2 600 МиБ, добавлены сервисы Google Play, Google Services Framework и Play Маркет | [Загрузка и запуск Play Маркета](docs/diagnostics.md#mtg-live) |

**[AmneziaVPN](docs/install.md#amnezia) — обязательное пользовательское приложение T1D1.** На стенде [открыли версию 5.1.1.10 из Quickstep и проверили Xray](docs/diagnostics.md#amnezia-live). [Без VPN проверенные запросы блокируются](docs/diagnostics.md#vpn-lockdown). [Встроенный Xray](docs/xray.md) пока доступен только в исходниках экспериментального дерева.

[Комплект MIN RU](docs/release.md#return-min-ru) содержит сжатый `system`, исправленный `vendor_boot` и два варианта `boot` — заводской и с Magisk. [Суммы полной GSI](docs/working.sha256) относятся к отдельному установочному комплекту. Сохраняйте данные, настройки и конфигурацию модулей отдельно.

MIN RU меньше полной GSI на **48,3 МиБ**. Vanilla меньше MIN RU ещё на **575,8 МиБ**. При [одинаковом сжатии](docs/diagnostics.md#same-gzip) разница составляет **117,1 МиБ**. После очистки на Vanilla [сняли показания /data](docs/diagnostics.md#vanilla-boot2). Объём пользовательских данных изменился, сравнение свободного места пока некорректно.

## Проверки на планшете

[Наблюдения на полной GSI и MIN RU](docs/diagnostics.md) по 31 декабря 2026 года. На Vanilla [проверили выбор приложений Android](docs/diagnostics.md#vanilla-resolution). Открытие файлов и работу оборудования проверяем отдельно.

1 января в заводских файлах нашли [модули охлаждения CPU и GPU](docs/diagnostics.md#thermal-static). На MIN RU [ядро показало температуры 15 зон](docs/diagnostics.md#min-ru-live), а Thermal HAL не вернул температур. На [Vanilla](docs/diagnostics.md#vanilla-boot2) HAL тоже не показал температур. До проверки защиты на устройстве исключены нагрузочные тесты.

| Подсистема | Что подтверждено | Что проверить |
| --- | --- | --- |
| [Экран](docs/diagnostics.md#display-thermal) | Quickstep, 1200 × 2000, Android сообщает 56 Гц | Два окна, плавность |
| Память и запуск | Доступ к `/data`, перезагрузка | Холодный старт, первый запуск MIN RU после очистки |
| Wi-Fi и USB | Сеть, ADB, fastbootd | Авторизация ADB, [возврат обоих каналов](docs/diagnostics.md#host-access), MTP и OTG |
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

## Сборка и возврат

[Скачать исходный патч от 2 января 2027 года](https://github.com/orasft/T1D1/releases/tag/patch-2027.01.02) · [Результаты проверки](docs/diagnostics.md#patch-20270102)

Для сборки на ПК нужен собственный заводской `vendor_boot.img` версии V1.04. Образы разделов и GSI в выпуск не входят.

![Локальная сборка vendor_boot проверена по SHA-256](docs/assets/badge-build.svg)

[Инструкция по установке](docs/install.md) описывает полную Google GSI. Размер раздела и порядок очистки из этой инструкции к Vanilla не применяются.

| Задача | Где начать |
| --- | --- |
| Подготовить файлы | [Заводская база Teclast](https://en.teclast.com/firmwaredownload/) · [GSI Andy Yan от 20.12.2026](https://sourceforge.net/projects/andyyan-gsi/files/lineage-21-pre-qpr2-td/) |
| Собрать `vendor_boot` | [Команды для Linux](docs/release.md#build) · [Сборщик](vendor2/build.py) · [SHA-256](vendor2/check.sha256) |
| Установить полную GSI | [Инструкция для разблокированного T1D1](docs/install.md) · [Возврат к V1.04](docs/install.md#возврат) |
| Проверить CI | [Синтаксис в ветках](.github/workflows/syntax.yml) · [Выпуск по новому тегу](.github/workflows/release.yml) |

> **Возможна потеря данных.** До записи нужны резервная копия, устойчивая зарядка, заряд от 30% и проверенный путь возврата. После записи сверьте SHA-256 каждого раздела полным чтением. Полное восстановление на стенде ещё не проверено. Не прошивайте полный PAC или старый `vendor-gsi.img`. Не блокируйте загрузчик.

[История](docs/history.md) · [Решения](docs/decisions.md) · [Границы публикации](docs/audit.md) · [LineageOS](https://wiki.lineageos.org/) · [AOSP и Apache 2.0](docs/Apache-2.0.txt)
