# Подготовка к Official LineageOS: состояние и блокеры

Дата: 1 января 2027 года. Этот документ фиксирует разрыв между текущим
состоянием репозитория `orasft/T1D1` (патч prebuilt-GSI TrebleDroid) и
требованиями Official LineageOS для устройства Teclast T40 Air T1D1
(Unisoc T616 / ums512, Android 14 / LineageOS 21, ARM64, Virtual A/B).

## Что уже создано в этом репозитории

| Область | Путь | Состояние |
| --- | --- | --- |
| Device tree | `device/teclast/t1d1/` | Каркас: `BoardConfig.mk`, `device.mk`, `lineage_t1d1.mk`, `AndroidProducts.mk`, `lineage.dependencies`, `vendorsetup.sh` |
| Vendor tree | `vendor/teclast/t1d1/` | Каркас: `proprietary-files.txt`, `extract-files.sh`, `setup-makefiles.sh`, `BoardConfigVendor.mk`, `vendor.mk`, `fstab.t1d1` (схема проверена в `vendor2/fstab`) |
| Kernel tree | `kernel/teclast/t1d1/` | Только `README.md` с описанием блокера — исходников ядра нет |
| Local manifest | `.repo/local_manifests/t1d1.xml` | Три проектных дерева (после split репозитория по стандартным именам) |

## Блокеры по задачам

### 1. Inline-сборка ядра Unisoc — КРИТИЧЕСКИЙ БЛОКЕР
- Публичных исходников ядра ums512/T616 нет; ядро стока V1.04 — prebuilt.
- Без `kernel/teclast/t1d1` с `AndroidKernel.mk`, рабочими `t1d1_defconfig`,
  DTS/DTBO и модулями `tty-sdio`/Wi-Fi/BT сборка `mka bacon` невозможна,
  а prebuilt-ядро не допускается правилами Official.
- Действия: получить исходники ядра под лицензией, совместимой с
  требованиями LineageOS; снять версию ядра и cmdline с заводского `boot.img`
  (`stock/unpack_bootimg.py`).

### 2. Проприетарные блобы
- `proprietary-files.txt` составлен по типовой номенклатуре Unisoc
  (HAL, RIL/модем, Wi-Fi/BT, аудио, камеры, датчики, DRM/Widevine).
- Фактический состав нужно снять из стокового `super.img` (V1.04) и
  прогнать `extract-files.sh` / `setup-makefiles.sh`; возможны дубли и
  пропущенные зависимости — требуется сверка с `ldd` блобов.
- Исходные образы остаются у владельца и не публикуются (см. `docs/audit.md`).

### 3. SELinux
- На MIN RU GSI подтверждён Enforcing, но `avc: denied` для конкретных
  доменов T1D1/Unisoc не задокументированы: нужен сбор логов с чистой
  source-сборки. Правила размещать в `sepolicy/vendor` device и vendor
  деревьев; хаки через `permissive` недопустимы.

### 4. AVB / разметка / шифрование
- Схема разделов Virtual A/B подтверждена на GSI: `boot`, `vendor_boot`,
  `super` (system, vendor, odm, product, system_ext, vendor_dlkm),
  `vbmeta*`, `metadata`. `fstab.t1d1` в vendor-дереве дублирует
  проверенную first-stage схему из `vendor2/fstab`.
- `BOARD_AVB_*` в `BoardConfig.mk` — черновые; ключи подписи для Official
  должны быть выделенными, `vbmeta` подписывается на сборке.
- Шифрование `/data`: FDE через `fstab` + `vold` — проверить на source-сборке.

### 5. Recovery / OTA
- `lineage_recovery` с `adb sideload` и OTA: требуется рабочая source-сборка
  и доверенные OTA-ключи; системное OTA сейчас отключено (`docs/ota.md`).

### 6. Чистота дерева
- В репозитории нет патчей `frameworks/` и `system/` —=device-специфичные
  правки уже вынесены в device/vendor деревья и RRO-оверлеи.

## Следующие шаги

1. Split репозитория на `android_device_teclast_t1d1`,
   `android_vendor_teclast_t1d1`, `android_kernel_teclast_t1d1` либо
   symlink-и для локальной сборки.
2. Добыть исходники ядра ums512 (блокер №1).
3. Снять точный список блобов из `super.img` V1.04 и обновить
   `proprietary-files.txt` без дублей.
4. Первая source-сборка `breakfast t1d1 && mka bacon`, сбор `avc: denied`,
   составление sepolicy.
5. Черновики для `lineage_wiki` и `hudson` (`lineage-build-targets`).
