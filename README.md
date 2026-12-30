<h1 align="center">LineageOS 21 для Teclast T40 Air</h1>

<p align="center">
  <a href="docs/assets/quickstep.png"><img src="docs/assets/quickstep.png" width="420" alt="Рабочий стол Quickstep с ярлыками Google Play, F-Droid, браузера и настроек"></a>
  <a href="docs/assets/display.png"><img src="docs/assets/display.png" width="420" alt="Настройки экрана на русском языке с ночной подсветкой и LiveDisplay"></a>
</p>
<p align="center">
  <em>Фрагменты снимков с T1D1 от 30 декабря 2026 года · Рабочий стол Quickstep и настройки экрана</em>
</p>

<p align="center">
  <img src="docs/assets/badge-android.svg" alt="Android 14">
  <img src="docs/assets/badge-lineage.svg" alt="LineageOS 21">
  <img src="docs/assets/badge-platform.svg" alt="Unisoc T616">
  <img src="docs/assets/badge-architecture.svg" alt="ARM64">
</p>

<p align="center">
  <a href="#status"><img src="docs/assets/badge-status.svg" alt="Статус · экспериментальный"></a>
  <a href="#build"><img src="docs/assets/badge-build.svg" alt="Сборка vendor_boot · локально проверена"></a>
</p>

<p align="center">
  <a href="https://github.com/orasft/T1D1/actions/workflows/release.yml"><img src="https://github.com/orasft/T1D1/actions/workflows/release.yml/badge.svg" alt="GitHub Actions · выпуск по тегу"></a>
  <a href="https://github.com/orasft/T1D1/issues"><img src="https://img.shields.io/github/issues-raw/orasft/T1D1?label=%D0%97%D0%B0%D0%B4%D0%B0%D1%87%D0%B8" alt="Открытые задачи GitHub"></a>
  <a href="https://github.com/orasft/T1D1/commits/master/"><img src="https://img.shields.io/github/last-commit/orasft/T1D1/master?label=master" alt="Последний коммит в master"></a>
</p>

**Неофициальный порт TrebleDroid LineageOS 21 для ревизии T1D1.** Система взята из готовой Google GSI Andy Yan. Локально собирается только `vendor_boot.img`. Исходники и [контрольные суммы](docs/working.sha256) доступны в репозитории, образы нужно подготовить самостоятельно.

[Оборудование](#hardware) · [Паспорт](#device) · [Архитектура](#architecture) · [Схемы](#boot) · [Изменения](#changes) · [Бутлуп](#bootloop)

[Сборка](#build) · [Установка](#install) · [Возврат](#restore) · [Проблемы](#issues) · [Планы](#roadmap) · [Источники](#credits)

<a name="status"></a>
## Состояние на 30 декабря 2026 года

> [!WARNING]
> При [проверке ADB](docs/diagnostics.md#adb-tls) по Wi-Fi и USB служба сообщила, что не требует аутентификации. Используйте только доверенную сеть и USB-хост. Подключение с неизвестного ПК не проверяли.

| Проверка | Результат на T1D1 |
| --- | --- |
| [Перезагрузка](docs/diagnostics.md#stock-boot) | Через **56 с** Android сообщил о завершении загрузки. Холодный старт отложен. |
| [Разделы слота A](docs/working.sha256) | SHA-256 всех трёх разделов совпали с комплектом. Заводской `boot_a` без Magisk, исправленный `vendor_boot_a`, исходный `system_a` из GSI. |
| [Питание и сон](docs/diagnostics.md#usb-check) | По USB заряд колебался в пределах **9–10%**. За 4 мин 35 с с погашенным экраном счётчик вырос на 22,2 мА·ч. Устойчивую зарядку и глубокий сон подтвердить не удалось. |

**Следующий шаг** — измерить рост заряда от сетевого адаптера с погашенным экраном. До устойчивой зарядки, уровня не менее 30% и проверки пути возврата отложите запись разделов и тесты перезагрузки.

<details>
<summary>Версия системы, приложения и режим защиты</summary>

Проверена сборка `21.0-20261220-UNOFFICIAL-arm64_bgN`. Первоначальная настройка завершена. Рабочий стол — Quickstep, локаль — `ru-RU`. SELinux работает в режиме **Enforcing**, загрузчик разблокирован.

Play Маркет открывается до экрана входа. Присутствуют GmsCore и Google Services Framework. F-Droid установлен и запускается. Семь дополнительных приложений Google обратимо отключены для пользователя. Экспериментальная сборка с уменьшенным набором пакетов пока не установлена.

[Сводка](docs/context.md) · [Решения](docs/decisions.md) · [История](docs/history.md) · [Следующие проверки](docs/next-chat.md)

</details>

<a name="hardware"></a>
## Работоспособность оборудования

| Подсистема | Статус | Результат |
| --- | --- | --- |
| Экран и интерфейс | Подтверждено | Мастер настройки и Quickstep работают при 1200 × 2000. Android сообщает о режиме 56 Гц. [Замеры отрисовки](docs/diagnostics.md#display-thermal). |
| Накопитель | Подтверждено | Пользовательский раздел `/data` доступен после загрузки. |
| Wi-Fi и беспроводной ADB | Подтверждено | Установлено сетевое подключение и выполнены адресные ADB-проверки. |
| USB | Частично проверено | На стенде доступны fastbootd и сервисный режим Unisoc. MTP и OTG не проверены. |
| Bluetooth | Частично проверено | После возврата заводского boot служба ON, в отчёте BluetoothManager нет сбоев. Сопряжение не проверено. |
| Камеры | Обнаружены | Система видит две задние камеры и одну фронтальную. Фото и видео не проверены. |
| Зарядка | Требует проверки | По USB заряд менялся между 9% и 10%. Устойчивый рост и USB PD не подтверждены. |
| Звук и микрофон | Обнаружены | Встроенные динамик и микрофон есть в аудиополитике. Нужны тесты воспроизведения и записи. |
| LTE, SIM, GNSS, microSD | Не проверено | Нет функциональных тестов в LineageOS. |
| Датчики, сон и пробуждение | Частично проверено | Есть события акселерометра и датчика приближения. Экран гаснет по тайм-ауту и просыпается по команде ADB. [Глубокий сон не подтверждён](docs/diagnostics.md#usb-check). |

<a name="device"></a>
## Паспорт устройства

| Параметр | Teclast T40 Air · T1D1 |
| --- | --- |
| Платформа | Unisoc T616, 8 ядер · `ums9230_1h10` |
| Архитектура | ARM64 (`arm64-v8a`), Virtual A/B |
| Экран | IPS, 10,4″ · 1200 × 2000 |
| Память | 8 ГБ ОЗУ, накопитель 256 ГБ |
| Беспроводная связь | 4G, двухдиапазонный Wi-Fi, Bluetooth 5.0, спутниковая навигация |
| Камеры | Основная 13 Мп, фронтальная 8 Мп |
| Аккумулятор | 7200 мА·ч, USB Power Delivery до 18 Вт |
| Заводская ОС | Android 13 · V1.04 от 22.11.2023 |

Модель платформы, ABI, Virtual A/B и разрешение сверены на планшете. Ёмкость памяти, параметры панели, камер, связи и аккумулятора приведены по паспорту модели. Проверки функций в порте перечислены отдельно. [Спецификация и галерея Teclast](https://www.teclast.com/zt/T40Air/)

<a name="architecture"></a>
## Архитектура прошивки

В проекте собирается адаптированный `vendor_boot.img` для T1D1. Системный образ — готовая ARM64 GSI TrebleDroid от Andy Yan. Заводская база для аппаратных компонентов — `T40Air_ROW_T1D1_11-05_V1.04_20231122_user`.

| Слой | Рабочая конфигурация |
| --- | --- |
| Система Android | `system_a` из GSI `arm64_bgN-signed`, включая её `product` и `system_ext`. |
| Ядро и загрузочный ramdisk | Заводской `boot_a` из V1.04. |
| Аппаратный ramdisk | `vendor_boot_a` из V1.04 с исправленным first-stage fstab. |
| HAL, библиотеки и модули | Заводские `vendor_a`, `odm_a`, `vendor_dlkm_a` с сохранённой проверкой AVB. |

Virtual A/B описывает схему разделов и механизм обновления Android. В [обоих проверенных образах](docs/packages.md) отсутствует APK LineageOS Updater. [Системная установка OTA отключена](docs/ota.md). [Документация AOSP о Virtual A/B](https://source.android.com/docs/core/ota/virtual_ab)

<a name="boot"></a>
## Разделы и процесс загрузки

[Карта слота A](docs/assets/partitions.svg) показывает происхождение разделов. [Порядок загрузки](docs/assets/boot-flow.svg) объясняет, когда `init` использует [исправленный fstab](vendor2/fstab).

<p align="center">
  <img src="docs/assets/partitions.svg" width="410" alt="Разделы слота A. Заводской boot, адаптированный vendor_boot и отдельные vbmeta. В super находятся GSI и заводские аппаратные разделы.">
  <img src="docs/assets/boot-flow.svg" width="410" alt="Загрузчик запускает заводское ядро. Первый этап init читает fstab, подготавливает пути к vbmeta и монтирует систему и аппаратные разделы. Android запускает Quickstep.">
</p>

<a name="changes"></a>
## Отличия от заводской прошивки

| Заводская V1.04 | Рабочая конфигурация |
| --- | --- |
| Android 13 Teclast | Android 14 · LineageOS 21 TrebleDroid с русским интерфейсом |
| Заводской `system_a` | `system_a` из GSI с Google Play, GmsCore и Google Services Framework |
| Заводские `product_a` и `system_ext_a` | `product_a` уменьшен до нуля, `system_ext_a` сохранён без монтирования. Система использует компоненты из GSI. |
| Заводской first-stage fstab | Fstab адаптирован к GSI и сохраняет ранний доступ к заводским метаданным AVB для аппаратных разделов. |
| Заводской набор приложений | F-Droid установлен отдельно от GSI. Пользовательские настройки сохранились. |

[Рабочий fstab](vendor2/fstab) · [Возврат приложений](review/android/restore-apps.sh)

<a name="bootloop"></a>
## Как устранили бутлуп

1. Два независимых буфера ядра показали одну последовательность. Системный образ успевал смонтироваться как ext4. Затем `libfs_avb` не находила путь к `vbmeta_system_a`, проверка `vendor` останавливалась, и выход `init` приводил к панике ядра.
2. Заводские разделы `vbmeta` присутствовали на носителе. Предыдущий fstab перестал объявлять два устройства, нужных первому этапу `init`. Возврат заводского `boot_a` и инициализация `metadata` не меняли эту последовательность.
3. Исправленный fstab вернул раннюю подготовку устройств `vbmeta_system` и `vbmeta_product` с выбором текущего слота. После записи `vendor_boot_a` и сверки его полного SHA-256 Android загрузился без повторной очистки данных.

[Хронология диагностики](docs/diagnostics.md#почему-повторялась-заставка-teclast) · [FirstStageMount в AOSP](https://android.googlesource.com/platform/system/core/+/refs/heads/android13-release/init/first_stage_mount.cpp)

<a name="build"></a>
## Сборка vendor_boot

[Воспроизводимая сборка и выпуск](docs/release.md) · [Применение патча и локальные комплекты](docs/install.md) · [Границы публикации](docs/audit.md)

Зелёный бейдж сборки относится к локальной сверке SHA-256. Виджет GitHub Actions показывает состояние [выпуска по тегу](.github/workflows/release.yml). До первого запуска у него может отсутствовать результат.

В корне репозитория на Linux x86_64 с Python 3.11+ подготовьте [зависимости](docs/install.md). Скрипт проверяет суммы пакетов `mkbootimg` 34.0.5-12 и LZ4 1.10.0-4. Для стандартного каталога выполните команды в одной оболочке.

```bash
bash tools/deps.sh
export PATH="$PWD/.deps/root/usr/bin:/usr/sbin:$PATH"
export LD_LIBRARY_PATH="$PWD/.deps/root/usr/lib/x86_64-linux-gnu"
```

Для извлечения образов разделов из `payload.bin` полного OTA-обновления используйте [vm03/payload_dumper](https://github.com/vm03/payload_dumper). В каталоге утилиты установите зависимости из `requirements.txt` в отдельное окружение Python и поместите туда `payload.bin`. Команда `python3 payload_dumper.py payload.bin --out images` сохранит образы в `images/`. Для сборки из заводского PAC этот шаг не нужен.

Если `stock/vendor_boot.img` ещё не извлечён, подготовьте подлинный `stock/Firmware.pac` для **T1D1 V1.04**. Для этого этапа также нужен C-компилятор.

```sh
(
  cd stock
  cc -O2 -shared -fPIC crc16.c -o crc16.so
  python3 extract.py
)
```

```sh
python3 -m unittest discover -s tests
python3 vendor2/build.py
sha256sum -c vendor2/check.sha256
```

Сборщик сверяет SHA-256 заводского входа, распаковывает ramdisk и изменяет один файл fstab. Затем заново распаковывает результат, проверяет DTB, bootconfig, содержимое ramdisk и финальный хеш. Размер `vendor2/vendor_boot.img` — 104 857 600 байт.

[Исходник сборщика](vendor2/build.py) · [Проверенные хеши рабочего набора](docs/working.sha256)

<a name="install"></a>
## Установка

> [!IMPORTANT]
> Экспериментальная установка проверена на ревизии T1D1 со штатной базой V1.04 и разблокированным загрузчиком. Первичная установка на стенде сопровождалась очисткой пользовательских данных. Сохраните резервную копию и обеспечьте стабильное питание. Перед любой записью проверьте свежий уровень заряда, минимум 30% по руководству Teclast для Unisoc.

1. Сверьте ID **T1D1**, версию заводской базы, текущий слот, разметку и подтверждённый серийный номер локально. Адресуйте ADB и fastboot через `-s`. Подготовьте USB-кабель и проверенный способ возврата из fastbootd и сервисного режима Unisoc.
2. Подготовьте заводские `boot.img`, `vendor_boot.img` и `super.img`, собранный `vendor2/vendor_boot.img` и распакованную GSI [`arm64_bgN-signed` от 20.12.2026](https://sourceforge.net/projects/andyyan-gsi/files/lineage-21-pre-qpr2-td/lineage-21.0-20261220-UNOFFICIAL-arm64_bgN-signed.img.gz/download). Сверьте архив, распакованную GSI и загрузочные образы по [рабочему манифесту](docs/working.sha256).
3. Используйте [карту рабочего слота A](#architecture) как ориентир для проверенного стенда. Для динамического `system_a` применялся fastbootd, место в группе освобождалось за счёт `product_a`. Рабочий размер `system_a` — 3 205 677 056 байт. При подготовке записи `vendor_boot_a` доступ к разделу и способ восстановления проверяются отдельно. Сеансовые команды записи зависят от стенда, готового универсального установщика пока нет.
4. После записи считайте изменённые разделы обратно и сверьте хеши. После загрузки проверьте `sys.boot_completed=1`, SELinux Enforcing, доступность `/data` и аппаратных разделов. Выберите русский язык в настройках. F-Droid можно установить с [официального сайта](https://f-droid.org/).

Системное OTA отключено; этот раздел описывает первичную установку, а не проверенное обновление N → N+1 с сохранением данных. Не устанавливайте сторонний Updater. Для новой пары сборок нужен отдельный проверенный сценарий через ПК и условия из [разбора OTA](docs/ota.md).

Для этого проекта используются только образы T1D1 V1.04. Сохраните загрузчик разблокированным. Держите вне процедуры записи модем, NV, IMEI и калибровки. Используйте проверенную сборку `vendor2/vendor_boot.img`: ранний `vendor-gsi.img` вызывал бутлуп.

<a name="restore"></a>
## Восстановление заводского состояния

- **После эксперимента с Magisk** для возврата к рабочей LineageOS достаточно заводского `boot_a`, если остальные разделы не менялись.
- **Для возврата с LineageOS на V1.04** подготовьте проверенные образы `super.img`, `boot.img` и `vendor_boot.img`. Они восстанавливают заводскую разметку и содержимое `super` и загрузочные компоненты слота A. Предварительно сохраните данные. Сверьте хеши исходников и обратного чтения. Полный возврат отдельной сессией пока не подтверждён.
- **При отсутствии загрузки** используйте подготовленный путь восстановления для T1D1. Сервисный режим Unisoc и fastbootd — разные режимы, а совпадения USB VID/PID недостаточно для идентификации планшета. Проект использует точечные операции с разделами и сохраняет заводские данные устройства.

[Контрольные суммы](docs/working.sha256) · [Диагностика и возврат](docs/diagnostics.md#возврат-и-дальнейшая-работа) · [Поддержка Teclast](https://en.teclast.com/firmwaredownload/)

<a name="issues"></a>
## Известные проблемы

- **Питание.** Перед холодным стартом подтвердите устойчивую зарядку при погашенном экране, заряд не менее 30% и готовность восстановления.
- **Bluetooth и датчики.** В начале запуска зафиксированы сбои Bluetooth HAL. В двух замерах Thermal HAL не вернул текущих температур. Доступна температура батареи. Перед нагрузочным тестом нужно проверить контроль нагрева процессора.
- **Google.** Keystore вернул `CANNOT_ATTEST_IDS`, у Play Маркета отмечен сетевой тайм-аут. Вход, скачивания, уведомления и сертификация не проверены.
- **ADB.** При [проверке по Wi-Fi](docs/diagnostics.md#adb-tls) служба ADB сообщила, что не требует аутентификации клиента. Используйте только доверенную сеть и USB-хост. Отключайте беспроводную отладку после диагностики.
- **OTA.** Системное обновление отключено. По заявлению автора GSI, Updater удалён намеренно; для текущего T1D1 нет доверенных ключей, каталога и target-files точной пары сборок. Не устанавливайте сторонний APK и не упаковывайте raw GSI в payload. [Условия и ручной путь через ПК](docs/ota.md).
- **Root.** После возврата заводского `boot_a` менеджер Magisk остался установленным. Оболочка не нашла `su` и `magisk`, процесс `magiskd` не обнаружен.

[Подробные наблюдения](docs/diagnostics.md#открытые-вопросы)

<a name="roadmap"></a>
## План проверок

- [x] Загрузить LineageOS 21 на T1D1 с заводскими аппаратными компонентами и SELinux Enforcing.
- [x] Воспроизвести локальную сборку `vendor_boot` и подтвердить хеш результата.
- [ ] Подтвердить устойчивую зарядку, повторный холодный старт и сон.
- [ ] Проверить Bluetooth, камеры, звук, микрофон, LTE, GNSS и microSD.
- [ ] Восстановить авторизацию ADB с сохранением доступа доверенного ПК.
- [x] Сверить три раздела с комплектом и проверить перезагрузку без Magisk.
- [ ] Проверить GSI с минимальным набором Google и прогнать сценарий возврата к V1.04.

<a name="credits"></a>
## Благодарности и источники

- **LineageOS** — основа Android-системы и оформление страниц устройств. [LineageOS Wiki](https://lineageos.github.io/lineage_wiki/devices/gta4xlwifi/)
- **TrebleDroid и Andy Yan** — адаптация и публикация GSI. [Каталог сборок LineageOS 21 TrebleDroid](https://sourceforge.net/projects/andyyan-gsi/files/lineage-21-pre-qpr2-td/)
- **Teclast** — заводская база, спецификация и галерея модели. [T40 Air](https://www.teclast.com/zt/T40Air/) · [Прошивки и руководства](https://en.teclast.com/firmwaredownload/)
- **AOSP** — реализация раннего монтирования и утилиты распаковки образов. [Исходники init](https://android.googlesource.com/platform/system/core/+/refs/heads/android13-release/init/) · [Лицензия Apache 2.0 для unpack_bootimg.py](docs/Apache-2.0.txt)
- **F-Droid и Magisk** — инструменты для пользовательской конфигурации Android. [F-Droid](https://f-droid.org/) · [Magisk](https://github.com/topjohnwu/Magisk)

Схемы описывают рабочую конфигурацию T1D1. В репозитории хранятся исходники, проверенные контрольные суммы и обезличенная документация. Служебные журналы собираются локально после проверки идентичности устройства. [AGENTS.md](AGENTS.md) · [Границы публикации](docs/audit.md) · [Диагностика](docs/diagnostics.md) · [Коллектор журналов](tools/collect.sh)
