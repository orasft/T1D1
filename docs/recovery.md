# Lineage Recovery 21 для T1D1

**Этап подготовки на ПК.** На 2 января 2027 года есть исходники с патчем и входы сборки для V1.04. Образ с Lineage Recovery и подписанный ZIP для sideload ещё не собраны. Существующий [архив для ПК](google-kit.md) передавать через sideload нельзя.

## Как будет устроена установка

Владелец выбрал ручную установку через USB по образцу Poco X3 NFC. На T1D1 сначала потребуется совместимый и проверенный `vendor_boot` с Lineage Recovery. Затем в recovery планируется отдельно подтвердить очистку данных, выбрать **Apply update → Apply from ADB** и передать один подписанный ZIP выбранного профиля. Его содержимое должно включать всё необходимое для чистой установки на согласованную заводскую базу, включая сохранение доступа в recovery после смены слота. Пакеты Google и microG не смешивать. Нужен один ZIP на профиль. Очистка уничтожает данные и требует явного разрешения.

Взята только последовательность действий. Не использовать образ Poco, его разметку и команды записи. У T1D1 ядро и первый init находятся в `boot`, а среда восстановления входит в единственный фрагмент PLATFORM в `vendor_boot` v4. В [правилах LineageOS 21](https://github.com/LineageOS/android_build/blob/bc95152efc6a43f3b103b1848c946e9bf8d4e493/core/Makefile#L1586-L1598) этому соответствует `BOARD_MOVE_RECOVERY_RESOURCES_TO_VENDOR_BOOT` без отдельного фрагмента RECOVERY. См. также [формат v4 AOSP](https://source.android.com/docs/core/architecture/partitions/vendor-boot-partitions) и [результаты разбора V1.04](diagnostics.md#recovery-layout).

## Воспроизведение на доверенном ПК

Нужны [зависимости vendor_boot](release.md#build), GNU patch, C++17 для теста, заводские `stock/boot.img` и `stock/vendor_boot.img` с суммами из [манифеста](../manifest.sha256). Для чистого каталога запустить из корня проекта в Bash. Готовое дерево не перезаписывается.

```bash
set -euo pipefail
umask 077
mkdir -m 700 private-recovery
revision=8d9befac75660d6c62817dc16389c876f73e8f48
curl -fLSs "https://codeload.github.com/LineageOS/android_bootable_recovery/tar.gz/${revision}" \
  -o private-recovery/recovery.tar.gz
python3 tools/recovery.py
python3 tools/recovery.py --check
python3 -m unittest discover -s tests -p test_recovery.py
```

[Сценарий](../tools/recovery.py) проверяет SHA-256 исходного архива до распаковки. При расхождении нужно установить причину, а не менять сумму для обхода проверки. Результат в `private-recovery/lineage-21.0/` состоит из двух частей.

- `bootable/recovery` содержит исходники [Lineage Recovery 21](https://github.com/LineageOS/android_bootable_recovery/tree/8d9befac75660d6c62817dc16389c876f73e8f48) без каталога тестов upstream. В [обработчике установки](https://github.com/LineageOS/android_bootable_recovery/blob/8d9befac75660d6c62817dc16389c876f73e8f48/install/install.cpp) [патч](../tools/lineage_recovery/install.patch) запрещает интерактивное продолжение после ошибки подписи или проверки времени. [Фильтр](../tools/lineage_recovery/t1d1.h) отсекает чужое устройство, несколько моделей, признаки incremental, понижения версии и принудительного сброса. Для передачи смещения в update_engine нужен несжатый payload. Проверка метаданных не доказывает состав или полноту самого payload.
- `device/teclast/t1d1` содержит [конфигурацию платы](../tools/lineage_recovery/BoardConfig.mk), [профиль](../tools/lineage_recovery/lineage_t1d1.mk), ядро, DTB, модули, заводской Boot Control HAL с библиотекой Unisoc, конфигурацию USB и две таблицы монтирования. Это отдельное дерево для recovery. Не накладывать его на [черновик всей системы](official-lineageos-gap.md) или на работающий стенд.

При повторной проверке сценарий заново собирает дерево во временном каталоге и сверяет состав, права на исполнение и содержимое. Для проверки параметров упаковки воспроизводит тело заводского `vendor_boot` с исходным ramdisk. Временный файл удаляется. Эта проверка не подтверждает подпись нового образа.

## Что требуется для сборки и испытаний

1. На локальном диске с достаточным местом подготовить совместимое дерево LineageOS 21 с Soong и зависимостями платформы. В чистой копии соответствующей ревизии recovery применить только изменения `install/install.cpp` и `install/t1d1.h`, сохранить штатные тесты исходников. Подключить подготовленное дерево устройства. Не загружать заводские файлы на runner.
2. Установить доверенную цепочку AVB для `vendor_boot`, алгоритм и расположение индекса отката. Конфигурация ожидает локальный `vendor/teclast/security/t1d1-avb.mk` и сертификат `t1d1-release.x509.pem` в том же каталоге. Закрытые ключи хранить отдельно. Не наследовать тестовые ключи. Сверить конечный набор сертификатов recovery и подпись payload. Подпись прежнего файла system и доверие загрузчика к recovery проверяются независимо.
3. Только после этого выполнить `lunch lineage_t1d1-ap2a-user` и `m vendorbootimage` в окружении LineageOS. Полную ОС не собирать. Повторно распаковать результат, проверить размер, AVB, DTB, модули, параметры USB, Boot Control HAL, SELinux Enforcing, обе fstab и наличие minadbd, fastbootd, snapuserd, update_engine_sideload. Проверить совпадение `ro.product.device` в recovery с `pre-device=t1d1`. Аппаратная проверка `ro.product.vendor.device=T40Air_ROW` остаётся отдельной.
4. Для одного полного A/B ZIP нужны согласованные целевые [target-files и инструменты AOSP](https://source.android.com/docs/core/ota/tools), метаданные, `payload.bin`, `payload_properties.txt` и подписи. Проверить операции в манифесте, исходную базу V1.04, слоты, загрузочные компоненты, динамические разделы, место, отсутствие merge и сохранность заводских разделов. Не добавлять произвольный скрипт записи. Системное [OTA](ota.md) остаётся выключенным.
5. Сначала согласовать испытание recovery без очистки. Проверить экран, кнопки, сенсор, USB, отказ на чужой пакет, питание, проверку подписей и возврат. Отдельно согласовать чистую установку после резервной копии и сверок [по правилам проекта](../AGENTS.md). Проверить полное обратное чтение разделов, загрузку, завершение merge, шифрование, Magisk и выбранный профиль.
