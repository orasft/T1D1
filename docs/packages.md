# Ожидаемый набор пакетов LineageOS 21 GSI

Составлено на основе конфигурационных файлов LineageOS `lineage-21.0`:
[common.mk](https://github.com/LineageOS/android_vendor_lineage/blob/lineage-21.0/config/common.mk),
[common_mobile.mk](https://github.com/LineageOS/android_vendor_lineage/blob/lineage-21.0/config/common_mobile.mk),
[common_mobile_full.mk](https://github.com/LineageOS/android_vendor_lineage/blob/lineage-21.0/config/common_mobile_full.mk),
[common_full_tablet.mk](https://github.com/LineageOS/android_vendor_lineage/blob/lineage-21.0/config/common_full_tablet.mk),
[tablet.mk](https://github.com/LineageOS/android_vendor_lineage/blob/lineage-21.0/config/tablet.mk),
[telephony.mk](https://github.com/LineageOS/android_vendor_lineage/blob/lineage-21.0/config/telephony.mk).

## Обязательные пользовательские приложения T1D1

[AmneziaVPN](install.md#amnezia) (`org.amnezia.vpn`) нужен для подключения к VPN. Учитываем его отдельно от штатных пакетов GSI.

## Что есть в образах от 20.12.2026

В шести каталогах приложений найдено 104 APK в Vanilla (`arm64_bvN`) и 120 в Google (`arm64_bgN-signed`). Все идентификаторы из Vanilla есть и в Google. Сравнение относится к готовым образам Andy Yan. На T1D1 проверяли загрузку [исходной Vanilla](diagnostics.md#stand-transition) и [полной Google GSI](diagnostics.md#stock-boot).

В [отдельном профиле Google Play](install.md#google-play) к Vanilla добавляются только `com.google.android.gms`, `com.android.vending` и `com.google.android.gsf`. [Назначение пакетов и XML](diagnostics.md#mindthegapps) проверяйте отдельно от состава полной Google GSI.

| Ожидаемый компонент | Идентификатор приложения | bvN | bgN | Запуск на T1D1 и отличия |
|---|---|---|---|---|
| LineageSetupWizard | `org.lineageos.setupwizard` | Да | Да | В журнале есть этапы вплоть до FinishActivity |
| Google SetupWizard | `com.google.android.setupwizard` | Нет | Да | Экран мастера показан. Дополнение профиля Google |
| TrebuchetQuickStep | `com.android.launcher3` | Да | Да | Открыт рабочий стол |
| LatinIME | `com.android.inputmethod.latin` | Да | Да | Ввод не проверен |
| Jelly | `org.lineageos.jelly` | Да | Да | Не проверен |
| Glimpse | `org.lineageos.glimpse` | Да | Да | Не проверен |
| Etar | `org.lineageos.etar` | Да | Да | Не проверен |
| Eleven | `org.lineageos.eleven` | Да | Да | Не проверен |
| Recorder | `org.lineageos.recorder` | Да | Да | Не проверен |
| ExactCalculator | `com.android.calculator2` | Да | Да | Не проверен |
| Seedvault | `com.stevesoltys.seedvault` | Да | Да | Восстановление не проверено |
| Aperture | `org.lineageos.aperture` | Да | Да | Съёмка не проверена |
| AudioFX | `org.lineageos.audiofx` | Да | Да | Эффекты не проверены |
| Телефон | `com.android.dialer` | Да | Да | Не проверен |
| Контакты | `com.android.contacts` | Да | Да | Не проверен |
| SMS | `com.android.messaging` | Да | Да | Не проверен |
| Updater | `org.lineageos.updater` | Нет | Нет | Ожидается по common.mk. Автор GSI сообщил о намеренном удалении OTA; добавление чужого APK не разрешено. [Анализ OTA](ota.md) |

В [обсуждении сборок Andy Yan](https://xdaforums.com/t/discontinued-gsi-14-lineageos-21-trebledroid-based.4654132/page-7) автор связал удаление OTA с риском для Magisk и рекомендацией обновляться рядом с ПК. Это объясняет отсутствие APK, но не подтверждает совместимость какого-либо стороннего пакета с T1D1.

`common_full_tablet.mk` наследует `common_mobile_full.mk`, `tablet.mk` и `telephony.mk`. Через `common_mobile.mk` подключается `common.mk`. Это ориентир для сравнения. Фактические параметры сборки GSI могут отличаться.

В обоих образах также найдены APK LineageParts, LineageSettingsProvider, SimpleDeviceConfig, Backgrounds, QuickAccessWallet, ThemePicker, ThemesStub, Profiles и Stk. Отдельный APK SimpleSettingsConfig не обнаружен. Overlay и системные утилиты ниже перечислены по конфигурации, их наличие отдельно не проверялось.

## Что меняется при переходе с MIN RU на Vanilla

[Локальное сравнение](release.md#vanilla) 31 декабря выявило 93 общих имени пакетов, 10 только в Vanilla и 11 только в MIN RU. Считаем уникальные идентификаторы приложений в шести каталогах, а не число файлов APK. Данные и обновления приложений из `/data` не учитываются.

| Где есть пакет | Отличия | Что проверить |
|---|---|---|
| Только Vanilla | Jelly, Etar, калькулятор, Recorder, Eleven, AudioFX | Открытие ссылок, локальный календарь, расчёты, запись, музыка и эффекты |
| Только Vanilla | BasicDreams, PhotoTable, EasterEgg, Backgrounds | Оценить заставки, обои и необязательные компоненты после проверки исходной Vanilla |
| Только MIN RU | Play Маркет, GmsCore, Google Services Framework, Google SetupWizard, PartnerSetup, Restore, адаптеры синхронизации календаря и контактов | Первый запуск без Google, локальные контакты и календарь |
| Только MIN RU | Google TalkBack, синтезатор речи Google, F-Droid | Проверить доступность и голосовые подсказки офлайн. Сторонний магазин в Vanilla не добавлять |

<a name="vanilla-intents"></a>
## Vanilla · русские ресурсы и открытие файлов

1 января 2027 года на ПК сверили SHA-256 архива и полного system от 20.12.2026. Прочитали 104 APK из шести каталогов через debugfs. В выводе aapt dump configurations отдельную конфигурацию ru нашли у всех 19 выбранных приложений и компонентов.

- Интерфейс и настройка — SystemUI, Quickstep, Настройки, LineageSetupWizard, LatinIME.
- Файлы и повседневные задачи — DocumentsUI, часы, Etar, калькулятор, Jelly, Seedvault.
- Связь — телефон, контакты, сообщения.
- Фото и звук — Aperture, Glimpse, Recorder, Eleven, AudioFX.

Наличие ru не показывает полноту перевода или выбор локали при загрузке. Проверить на планшете первый запуск, меню, ввод по-русски, диалоги разрешений и сохранение ru-RU после перезагрузки.

По aapt dump xmltree сопоставили VIEW, DEFAULT и данные в пределах одного intent-filter у экспортированных activity. Таблица показывает выборку объявлений. На Vanilla [проверили выбор приложений через PackageManager](diagnostics.md#vanilla-resolution). Отдельно открыть файлы из DocumentsUI и записать фактическое приложение, результат чтения и ошибки.

| Вход | Что объявлено в манифестах | Проверка на планшете |
|---|---|---|
| Ссылки HTTP и HTTPS | Jelly с BROWSABLE без ограничения на конкретный хост | Открыть внешнюю ссылку, перейти назад, сверить выбор браузера |
| Текст через content, text/plain | Jelly и HTMLViewer | Открыть документ UTF-8 с кириллицей, сверить текст до конца |
| Фото и видео через content | Glimpse с `image/*` и `video/*` | Проверить ориентацию фото, воспроизведение и перемотку видео со звуком |
| Аудио через content | Eleven с `audio/*` и application/ogg | Проверить Ogg, паузу и возобновление |
| Визитка | ImportVCardActivity в Контактах, text/vcard и text/x-vcard | Импортировать тестовую карточку в локальный профиль, сверить поля после перезапуска |
| Календарь через content | ImportActivity в Etar, text/calendar, application/ics и text/x-vcalendar | Проверить [ограничение при открытии ICS](diagnostics.md#etar-import) и сохранение события без аккаунта |

## Как повторить сверку

Для распакованных ext4 нужны Python 3.11+, debugfs и aapt. [Скрипт](../tools/gsi_inventory.py) сверяет SHA-256, читает app и priv-app в system, product и system_ext и извлекает из манифестов имена пакетов, действий и категорий. APEX, overlay и пользовательские установки в выборку не входят.

```bash
umask 077
gzip -dc lineage-21.0-20261220-UNOFFICIAL-arm64_bvN.img.gz > vanilla.img
python3 tools/gsi_inventory.py vanilla.img > vanilla.tsv
python3 tools/gsi_inventory.py private-mindthegapps/system.img > mindthegapps.tsv
diff -u vanilla.tsv mindthegapps.tsv
python3 tools/gsi_inventory.py google/lineage-21.0-20261220-UNOFFICIAL-arm64_bgN-signed.img > google.tsv
python3 tools/gsi_inventory.py minimal/MIN-RU-system.img > min-ru.tsv
diff -u vanilla.tsv google.tsv
diff -u min-ru.tsv vanilla.tsv
```

Trebuchet объявляет HOME, Jelly — VIEW и BROWSABLE, Dialer — DIAL, messaging — SENDTO. Манифесты показывают кандидатов. Выбор Android зависит от пользователя и завершения настройки. На подтверждённом T1D1 проверить роли HOME, BROWSER, DIALER и SMS для пользователя 0 и значение default_input_method. Отдельно проверить запуск приложений без звонков, отправки сообщений и входа в аккаунт.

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
- net.tethering.noprovisioning=true — tethering без проверки оператором
- ro.com.android.mobiledata=false — мобильные данные отключены по умолчанию

## Планшетные особенности (tablet.mk)

- persist.settings.large_screen_opt.enabled=true — оптимизация для больших экранов
- android.software.freeform_window_management.xml — freeform оконный менеджмент
