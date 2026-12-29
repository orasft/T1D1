# T1D1 · подготовка, установка и возврат

Комплект предназначен только для разблокированного Teclast T40 Air T1D1, T616, ums9230_1h10, ARM64 Virtual A/B. Заводская база строго T40Air_ROW_T1D1_11-05_V1.04_20231122_user. Используется готовый [Google GSI LineageOS 21 TrebleDroid](https://sourceforge.net/projects/andyyan-gsi/files/lineage-21-pre-qpr2-td/lineage-21.0-20261220-UNOFFICIAL-arm64_bgN-signed.img.gz/download). Не добавляйте GApps повторно.

## Применение патча

В пустом каталоге со всеми вложениями релиза выполните первые две команды. В checkout пропустите их. Нужен Linux x86_64, Python 3.11+, curl, dpkg-deb и e2fsprogs. Скопируйте собственный извлечённый vendor_boot.img в stock/ после распаковки.

```bash
sha256sum -c SHA256SUMS
tar xf T1D1-patch.tar
# После размещения заводского файла
bash tools/deps.sh
export PATH="$PWD/.deps/root/usr/bin:/usr/sbin:$PATH"
export LD_LIBRARY_PATH="$PWD/.deps/root/usr/lib/x86_64-linux-gnu"
python3 -m unittest discover -s tests
python3 vendor2/build.py
sha256sum -c vendor2/check.sha256
```

Для комплектов добавьте заводские stock/boot.img, stock/super.img и полный распакованный google/lineage-21.0-20261220-UNOFFICIAL-arm64_bgN-signed.img. Проверьте сумму архива .gz по docs/working.sha256 перед распаковкой. Выполните `python3 tools/release.py kits` при свободных 9 ГиБ. Сохраните private-kits/restore отдельно до установки. В обоих подкаталогах проверьте `sha256sum -c SHA256SUMS`. Файлы комплектов приватные.

## Ручная установка

1. Сохраните данные вне устройства. Возможна полная потеря данных. Убедитесь в стабильном питании и заряде от 30%, точной ревизии, серийном номере и доступности fastbootd даже при отказе Android. Используйте только адресные команды с -s. Остановитесь при любом несовпадении или отсутствии проверенного пути возврата.
2. Проверенная конфигурация использует активный слот A, без незавершённых обновлений и с заводской разметкой группы A размером 5867831296 байт. Сверьте её с устройством. Заводские boot_a, vendor_a, odm_a и vendor_dlkm_a оставьте без изменений. Не меняйте system_ext_a.
3. Только при первичном переходе с этой базы в fastbootd освободите product_a до нуля, измените размер system_a до 3205677056 байт. Запишите туда install/system.img и в vendor_boot_a запишите install/vendor_boot.img. После каждой записи прочитайте раздел целиком и сравните SHA-256. Если доступ к чтению не подготовлен, остановитесь до записи.
4. При первом переходе выполнялась очистка userdata и metadata. Проверьте создание F2FS metadata. Не повторяйте сброс на работающей системе. После загрузки проверьте sys.boot_completed=1, SELinux Enforcing и монтирование vendor, odm, vendor_dlkm. Ограничьте доступ к ADB, в GSI установлено ro.adb.secure=0.

## Возврат

После изменения одного boot_a верните только проверенный заводской boot.img. Для полного возврата в fastbootd восстановите заводские super, boot_a и vendor_boot_a из restore. Это заменит LineageOS. super.img в формате Android sparse, для проверки прочитанного раздела сравнивайте с развёрнутым образом с учётом пропущенных диапазонов, сумма контейнера применима только к файлу. Не прошивайте полный PAC, не меняйте vbmeta, модем, NV, IMEI и калибровки. Не блокируйте загрузчик. При недоступном fastbootd не запускайте стендовые сценарии автоматически.
