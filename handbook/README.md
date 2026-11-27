# Локальный handbook

Небольшой сайт на [Zensical](https://zensical.org) для просмотра прототипов диаграмм. Конфигурация: `zensical.toml` (основной формат Zensical, `mkdocs.yml` поддерживается для совместимости). Страницы лежат в `docs/`. Сайт не трогает стек и не требует установки в проект: инструмент запускается через `uvx`.

## Предпросмотр

Из папки `handbook/`:

```bash
cd handbook
uvx zensical==0.1.3 serve
```

Адрес: <http://localhost:8000/>. Остановка: `Ctrl+C` в этом терминале. Другой порт: `uvx zensical==0.1.3 serve -a localhost:8001`. Из корня репозитория: `uvx zensical==0.1.3 serve -f handbook/zensical.toml`.

## Сборка в папку

```bash
cd handbook
uvx zensical==0.1.3 build
```

Результат в `handbook/site/` (задано `site_dir` в `zensical.toml`), точка входа `handbook/site/index.html`. Ссылки в сайте относительные (`use_directory_urls = false`), поэтому собранный сайт открывается и с диска двойным щелчком по `index.html`. Папки `site/` и `.cache/` не коммитятся: нужны строки `handbook/site/` и `handbook/.cache/` в `.gitignore`.

## SVG и PNG напрямую

Экспортированные файлы лежат в `docs/diagrams/prototypes/<id>/`. SVG открывается в браузере (`xdg-open файл.svg`, на Windows `start файл.svg`, на macOS `open файл.svg`) или перетаскиванием в окно браузера. PNG открывается любым просмотрщиком. Сервер для этого не нужен.
