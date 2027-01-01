# T1D1 Dev Container

Окружение для **локальной разработки** в VS Code, GitHub Codespaces и других инструментах с поддержкой [Development Containers](https://containers.dev).

> **Для GitHub Actions** используется улучшенное кэширование (`.deps/cache` + `.deps/root`), а не devcontainer-образ. См. `.github/workflows/release.yml`.

## Что внутри

| Компонент | Версия | Источник |
|---|---|---|
| Ubuntu | 24.04 | совпадает с CI runner |
| Python | 3.12 | из репозиториев Ubuntu 24.04 (требование: 3.11+) |
| mkbootimg | 34.0.5-12 | Debian package, SHA-256 проверен |
| lz4 / liblz4-1 | 1.10.0-4 | Debian package, SHA-256 проверен |
| actionlint | 1.7.12 | для проверки workflow |
| PyYAML | latest | для tests/workflow.py |
| gcc/g++/make | из Ubuntu 24.04 | для stock/crc16.c |
| e2fsprogs, jq, curl, git | из Ubuntu 24.04 | системные утилиты |

VS Code использует системный `/usr/bin/python3` и ищет тесты в `tests/`. Из корня проекта запустите `python3 -m unittest discover -s tests`. При поиске из `.` unittest может завершиться успешно, пропустив все тесты.

Контекст сборки Docker ограничен каталогом `.devcontainer/`. Рабочий каталог проекта подключается при запуске. Для облачной разработки используйте чистую копию репозитория без приватных файлов.

Зависимости предустановлены в `/opt/t1d1-deps/root` и доступны через `PATH` и `LD_LIBRARY_PATH`.

## Использование

### VS Code

1. Установите расширение [Dev Containers](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers).
2. Откройте репозиторий — VS Code предложит «Reopen in Container».
3. Дождитесь сборки образа (первый раз ~3-5 минут).

### GitHub Codespaces

Создайте codespace из репозитория — конфигурация применится автоматически.

### Локальный Docker

```bash
# Собрать образ
docker build -t t1d1-dev .devcontainer/

# Запустить интерактивную сессию
docker run --rm -it -v "$PWD:/workspace" -w /workspace t1d1-dev bash

# Запустить тесты
docker run --rm -v "$PWD:/workspace" -w /workspace t1d1-dev \
    python3 -m unittest discover -s tests
```

### Сборка образа

```bash
bash .devcontainer/build-image.sh
```

## Переменные окружения

| Переменная | Значение | Назначение |
|---|---|---|
| `PATH` | включает `/opt/t1d1-deps/root/usr/bin` | доступ к mkbootimg, lz4 |
| `LD_LIBRARY_PATH` | `/opt/t1d1-deps/root/usr/lib/x86_64-linux-gnu` | библиотеки lz4 |
| `T1D1_DEPS_ROOT` | `/opt/t1d1-deps/root` | корень распакованных пакетов |
| `T1D1_DEPS_CACHE` | `/opt/t1d1-deps/cache` | кеш .deb файлов |

## Кеш зависимостей в GitHub Actions

GitHub Actions workflow (`.github/workflows/release.yml`) кэширует **обе** директории:

- `.deps/cache` — скачанные .deb файлы
- `.deps/root` — распакованные файлы с marker-файлами `.installed-*`

При повторном запуске с тем же хешем `tools/deps.sh` шаг `bash tools/deps.sh` завершается почти мгновенно — все пакеты уже распакованы, marker-файлы присутствуют.

## Проверка окружения

После запуска контейнера выполните:

```bash
bash .devcontainer/post-create.sh
```

Скрипт проверит доступность всех инструментов и выведет шпаргалку по командам.
