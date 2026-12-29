# Ожидаемый набор пакетов LineageOS 21 GSI

Составлено на основе конфигурационных файлов LineageOS `lineage-21.0`:
[common.mk](https://github.com/LineageOS/android_vendor_lineage/blob/lineage-21.0/config/common.mk),
[common_mobile.mk](https://github.com/LineageOS/android_vendor_lineage/blob/lineage-21.0/config/common_mobile.mk),
[common_mobile_full.mk](https://github.com/LineageOS/android_vendor_lineage/blob/lineage-21.0/config/common_mobile_full.mk),
[common_full_tablet.mk](https://github.com/LineageOS/android_vendor_lineage/blob/lineage-21.0/config/common_full_tablet.mk),
[tablet.mk](https://github.com/LineageOS/android_vendor_lineage/blob/lineage-21.0/config/tablet.mk),
[telephony.mk](https://github.com/LineageOS/android_vendor_lineage/blob/lineage-21.0/config/telephony.mk).

## Приложения и системные компоненты

| Пакет | Источник конфига | Статус на T1D1 | Примечание |
|-------|-----------------|----------------|------------|
| ExactCalculator | common.mk | ⬜ Не проверено | Калькулятор |
| Jelly | common.mk | ⬜ Не проверено | Браузер |
| LineageParts | common.mk | ⬜ Не проверено | Настройки LineageOS |
| LineageSetupWizard | common.mk | ⬜ Не проверено | Мастер настройки |
| LineageSettingsProvider | common.mk | ⬜ Не проверено | Провайдер настроек |
| Updater | common.mk | ⬜ Не проверено | Обновления LineageOS |
| SimpleDeviceConfig | common.mk | ⬜ Не проверено | Конфигурация устройства |
| SimpleSettingsConfig | common.mk | ⬜ Не проверено | Конфигурация настроек |
| Backgrounds | common_mobile.mk | ⬜ Не проверено | Обои |
| Glimpse | common_mobile.mk | ⬜ Не проверено | Галерея |
| LatinIME | common_mobile.mk | ⬜ Не проверено | Клавиатура |
| TrebuchetQuickStep | common_mobile.mk | ✅ Подтверждено | Лаунчер (работает) |
| TrebuchetOverlay | common_mobile.mk | ⬜ Не проверено | Оверлей лаунчера |
| QuickAccessWallet | common_mobile.mk | ⬜ Не проверено | Quick Access Wallet |
| LineageBlackTheme | common_mobile.mk | ⬜ Не проверено | Тёмная тема |
| ThemePicker | common_mobile.mk | ⬜ Не проверено | Выбор темы |
| ThemesStub | common_mobile.mk | ⬜ Не проверено | Заглушка тем |
| Eleven | common_mobile_full.mk | ⬜ Не проверено | Музыкальный плеер |
| Etar | common_mobile_full.mk | ⬜ Не проверено | Календарь |
| Profiles | common_mobile_full.mk | ⬜ Не проверено | Профили |
| Recorder | common_mobile_full.mk | ⬜ Не проверено | Диктофон |
| Seedvault | common_mobile_full.mk | ⬜ Не проверено | Резервное копирование |
| Aperture | common_mobile_full.mk | ⬜ Не проверено | Камера (если включена) |
| AudioFX | common_mobile_full.mk | ⬜ Не проверено | Эквалайзер (если не исключён) |
| messaging | telephony.mk | ⬜ Не проверено | SMS/MMS |
| Stk | telephony.mk | ⬜ Не проверено | SIM Toolkit |

## Системные утилиты

| Пакет | Источник | Примечание |
|-------|----------|------------|
| bash, curl, getcap, htop, nano, setcap, vim | common.mk | Командные инструменты |
| nano_recovery | common.mk | nano для recovery |
| fsck.ntfs, mkfs.ntfs, mount.ntfs | common.mk | NTFS утилиты |
| scp, sftp, ssh, sshd, ssh-keygen, start-ssh | common.mk | OpenSSH |
| rsync | common.mk | Синхронизация |
| adb_root | common.mk | ADB root (не для user builds) |
| su | common.mk | Root (только если WITH_SU=true) |
| unrar, zstd | common_mobile_full.mk | Архиваторы |

## Overlay и ресурсы

- Icon pack overlays (Circular, Filled, Kai, Rounded, Sam, Victor) — common_mobile.mk
- Icon shape overlays (Pebble, RoundedRect, Square, Squircle, etc.) — common_mobile.mk
- LineageNavigationBarNoHint, NavigationBarMode2ButtonOverlay — common_mobile.mk
- DocumentsUIOverlay, NetworkStackOverlay — common.mk
- FontLatoOverlay, FontRubikOverlay — common_mobile_full.mk
- fonts_customization.xml — common_mobile_full.mk
- bootanimation.zip — common.mk
- charger_res_images — common_mobile.mk
- lineage_charger_animation(_vendor) — common_mobile.mk (если WITH_LINEAGE_CHARGER)

## TextClassifier модели

- libtextclassifier_annotator_en_model
- libtextclassifier_annotator_universal_model
- libtextclassifier_actions_suggestions_universal_model
- libtextclassifier_lang_id_model

## Условные пакеты

| Условие | Пакеты |
|---------|--------|
| `PRODUCT_IS_ATV` не задан | ExactCalculator, Jelly |
| `PRODUCT_IS_AUTOMOTIVE` не задан | LineageParts, LineageSetupWizard |
| `PRODUCT_NO_CAMERA` != true | Aperture |
| `TARGET_EXCLUDES_AUDIOFX` != true | AudioFX |
| `WITH_LINEAGE_CHARGER` != false | lineage_charger_animation, lineage_charger_animation_vendor |
| `PRODUCT_TYPE` == go | TrebuchetQuickStepGo (вместо TrebuchetQuickStep) |
| `TARGET_BUILD_VARIANT` != user | procmem (debug) |
| `WITH_SU` == true + не user | su |
| `WITH_GMS` == true | GMS Comms Suite |

## Телефонные компоненты (telephony.mk)

- sensitive_pn.xml — список чувствительных номеров
- apns-conf.xml — конфигурация APN
- messaging — приложение обмена сообщениями
- Stk — SIM Toolkit
- ro.config.ringtone=Orion.ogg — стандартный рингтон
- net.tethering.noprovisioning=true — tethering безProvisionings
- ro.com.android.mobiledata=false — мобильные данные отключены по умолчанию

## Планшетные особенности (tablet.mk)

- persist.settings.large_screen_opt.enabled=true — оптимизация для больших экранов
- android.software.freeform_window_management.xml — freeform оконный менеджмент

## Следующие шаги

- [ ] Сверить с фактическим содержимым GSI arm64_bgN-signed
- [ ] Проверить запуск каждого приложения на T1D1
- [ ] Зафиксировать причины отличий для отсутствующих пакетов
- [ ] Проверить условные пакеты в зависимости от аппаратной конфигурации
