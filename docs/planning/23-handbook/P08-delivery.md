# P08. Этап 9: доставка читателям

Статус: не начат. Пересмотрен 11.12.2026 под выпуск версии (P09, часть Д): раздел «Пересмотр
11.12.2026: выпуск» ниже заменяет границы, шаги и «Готово, когда» первой редакции там, где они
расходятся. Ждёт решений владельца В-1, В-4...В-12; без них не исполняется. Запуск:
`/task docs/planning/23-handbook/P08-delivery.md`.

## Цель

Читатель открывает справочник без клона и без `build.sh`, а сборка проверяется на каждый push.
Закрывает пробел П3 и остаток С4 (`implementation-plan.md`).

## Находки пакета

| Вариант | Что получается | Что требует |
|---|---|---|
| А | ничего не меняется: клон ветки и `./build.sh` | ничего |
| Б | CI собирает сайт и гоняет `./build.sh --check`, сайт лежит артефактом прогона | push ветки, новый workflow |
| В | то же и публикация на GitHub Pages | то же, плюс включение Pages и проверка публичных правил |

Рекомендация: Б сейчас, В после приёмки (P06) и чтения сайта владельцем.

## Решения владельца и действия класса C

Всё в этом пакете класс C: видимое снаружи. Каждое по «ок» на точный текст (§2 `13-harness.md`).

- В-1: вариант А, Б или В.
- В-2: как ветка попадает на GitHub: `git push origin study/handbook` (ветка остаётся отдельной)
  или слияние в `main`. Рекомендация: push ветки, `main` остаётся на `v1.0.1`.
- В-3, только для В: что публикуется. Рекомендация: без `dbt-docs` и `lineage-colibri` (риск R5,
  зависят от стенда), без `prototypes.md`.
- Точные тексты на «ок»: команда push; diff нового файла `.github/workflows/handbook.yml`;
  для В: `gh api` включения Pages.

## Зависимости

P01. Для В ещё P06 (критерий 2.16 проверен на всём сайте).

## Вход

1. `.github/workflows/`: `ci.yml` и `smoke.yml`; `handbook` в них не упоминается
   (`grep -n handbook .github/workflows/*.yml` пуст на `608b53d`).
2. `ci.yml:17-19`: job `lint-and-test` на `ubuntu-24.04`; действия и образы закреплены по SHA
   (`OPERATIONS.md`, «Pinned images and actions», строка 844): новый workflow делает так же.
3. Сборка не требует стенда и зависимостей проекта: `handbook/build.sh` берёт инструменты по
   SHA256 (`handbook/tools/versions.txt`) и Zensical через `uvx` (`build.sh:45`).
4. `git log origin/main..study/handbook`: ветка только локальная (критерий 2.15).
5. Правила публичных документов: `AGENTS.md`, «Язык и стиль»; `handbook/tools/stage.py:57-64`
   не копирует процессные документы на сайт.
6. Репозиторий публичный: всё, что уйдёт в ветку, станет видно, включая `docs/planning/`.

## Границы

Менять можно: новый `.github/workflows/handbook.yml`, `handbook/README.md`, план, HANDOFF.

Нельзя: `ci.yml`, `smoke.yml`, слияние в `main`, force-push, правка истории.

## Шаги

1. До push: свежий `auditor` проверяет всю ветку на правила публичных документов (имена, пути
   домашнего каталога, упоминания агентов вне разрешённых мест) и на секреты; `make check`.
2. Workflow (`implementer`): checkout с `fetch-depth: 0` (тест руководств проверяет хеши
   образцов через `git cat-file -e`, при истории глубиной 1 он красный), `uv` закреплённой версии, кэш `HANDBOOK_CACHE`,
   `cd handbook && ./build.sh --check`, загрузка `handbook/site` артефактом. Триггер: push в
   `study/handbook` и PR, пути `handbook/**`. Действия закреплены по SHA.
3. `reviewer` на diff (предмет «код»), гейт: `make check` и вердикт.
4. «ок» владельца на точную команду push. Push. `gh run list --workflow handbook.yml --limit 1`.
5. Вариант В: job публикации из артефакта без исключённых папок; «ок» на включение Pages;
   проверка ссылки и переключателя языков на опубликованном сайте.
6. `handbook/README.md`: где открыть сайт. «Итог», HANDOFF, журнал «ок».

## Готово, когда

- [ ] `gh run list --workflow handbook.yml --limit 1` -> `completed success`
- [ ] артефакт прогона содержит `ru/index.html` и `en/index.html`
- [ ] для В: `curl -sI <адрес Pages>/ru/index.html | head -1` -> `200`
- [ ] `git log origin/main -1 --format=%h` не изменился

## Не входит

Домен, поиск по нескольким репозиториям, доступ по ролям, слияние в `main`.

## Риски и откат

- Публичность: после push история ветки видна всем. Шаг 1 до push, отката содержимого нет
  (можно удалить ветку на GitHub, кэши останутся).
- Абсолютные ссылки: на Pages сайт живёт в подпапке; сборка использует относительные ссылки
  (`use_directory_urls = false`), проверить на опубликованном.
- Откат варианта Б: удалить workflow коммитом. Вариант В: выключить Pages.

## Расхождения с отчётом аудита

Нет.

## Пересмотр 11.12.2026: выпуск

Задача владельца 08.12: после вычитки выпустить версию. Справочник уходит в `main` вместе с
документами пакетов 23 и тегом. Всё ниже класс C: каждое действие по «ок» на точный текст.

### Вход, 11.12.2026

1. Теги: `v1.0` (`1ed82ce`) и `v1.0.1` (`b969e2f`), оба лёгкие (`git cat-file -t v1.0.1` ->
   `commit`). На GitHub есть выпуски `v1.0` и `v1.0.1` (`Latest`). Текст `v1.0.1` (`gh release
   view v1.0.1`) это один абзац из четырёх частей: что изменилось, что проверено на коммите, как
   запустить, лицензия.
2. `origin/main` = `b969e2f` = `v1.0.1`. Ветка `study/handbook` впереди на 32 коммита (34 после
   коммитов части Д P09). `git merge-base --is-ancestor origin/main study/handbook` -> да, слияние
   без конфликтов. На GitHub ветки нет.
3. Вне `handbook/` и `docs/` ветка меняет 12 файлов (`git diff --stat origin/main..HEAD`, 169+,
   47-). Это `.gitignore`, `.pre-commit-config.yaml` (узкий exclude), `ARCHITECTURE.md`,
   `DECISIONS.md` (примечания As built), `OPERATIONS.md`, `README.md`, `airflow/README.md`,
   `dbt/README.md`, `streaming/README.md`, `tests/README.md`, а также `dbt/models/marts/_core.yml`
   и `_marts.yml`. В двух yml добавлены только `name` и `description` колонок: `tests`,
   `data_type`, `config` в diff не встречаются. SQL моделей, задачи Spark, DAG, compose и миграции
   не менялись.
4. `pyproject.toml:3` `version = "0.1.0"` с первого коммита, так же в `uv.lock` (`source = {
   virtual = "." }`); `README.md:5`: выпуск это тег git. CHANGELOG в репозитории нет, история
   выпусков в текстах выпусков GitHub.
5. CI: `ci.yml` на `pull_request` и push в `main`, `smoke.yml` по расписанию и вручную. Тесты
   `handbook/tests` (596 на 11.12) не входят ни в `make check`, ни в CI. Их запускает `./build.sh
   --check` (`build.sh:165-167`) вместе со сборкой, lychee и typos. Стенд сборке не нужен:
   артефакты dbt docs необязательны (`handbook/tools/gen_reference.py:561`).
6. Страницы справочника ссылаются на строки документов в корне (`OPERATIONS.md:574` и т. п.).
   Правка одного `OPERATIONS.md` может покраснить тесты справочника, поэтому фильтр путей
   `handbook/**` из шага 2 первой редакции недостаточен.
7. История ветки: в коммите `6e3352f` (08.12) копия отчёта `A4-own-pages.md` содержит имя и
   фамилию владельца в шаблоне команды поиска. Строку убрал `2db0b16`, но в diff обоих коммитов
   она видна. В остальных 30 коммитах имя есть только в метаданных автора. Почта автора публична с
   `v1.0`, владелец решил её оставить (SEC-11, `docs/planning/15-audit-2026-10-30.md:161`).
8. В документах 90 строк в 24 файлах ссылаются на хеши коммитов ветки (Итоги пакетов, HANDOFF,
   отчёты): `git grep -c -E` по списку `git log --format=%h origin/main..HEAD`.
9. Последние версии действий: `actions/upload-artifact` `v7.0.2` =
   `cf430e030ddbb5b0abf93d22962f4752f3646cd9` (`gh api`, 11.12). Входы `name`, `path`,
   `if-no-files-found` сверены по документации действия (context7). `actions/checkout` и
   `astral-sh/setup-uv` берутся с теми же SHA, что в `ci.yml:38`, `:43`.

### Решения владельца

| Решение | Варианты | Рекомендация |
|---|---|---|
| В-1 доставка | А, Б, В (первая редакция) | Б: CI собирает и проверяет справочник; Pages (В) отдельным решением после чтения сайта |
| В-4 номер версии | `v1.1.0` или `v1.0.2` | `v1.1.0`: справочник с проверяемой сборкой это новая возможность; путь данных не менялся (п. 3 входа) |
| В-5 путь в `main` | (а) push ветки, PR, зелёные `ci` и `handbook`, merge commit кнопкой или `gh pr merge --merge`; (б) локальный `git merge --no-ff` и `git push origin main`; (в) squash в один коммит, ветка не публикуется | (а): проверки идут до изменения `main`, хеши в документах (п. 8) остаются доступны |
| В-6 имя в `6e3352f` | (а) оставить; (б) убрать вариантом squash В-5 (в) | (а): это шаблон поиска в рабочем отчёте, не текст страницы; та же фамилия есть в публичной почте автора каждого коммита. При (б) 90 ссылок на хеши ведут в никуда. Переписывать историю ветки не предлагаю: rebase под жёстким запретом, а squash даёт тот же итог без переписывания |
| В-7 CI справочника | новый `.github/workflows/handbook.yml` (текст ниже) или job в `ci.yml` | новый файл: `ci.yml` вне границ пакета, а отдельный workflow можно выключить одним коммитом |
| В-8 тег | лёгкий, как `v1.0` и `v1.0.1`, или аннотированный | лёгкий на merge commit: тот же вид, что у прежних выпусков |
| В-9 CHANGELOG | без файла, история в тексте выпуска GitHub; или новый `CHANGELOG.md` | без файла: у `v1.0` и `v1.0.1` его не было |
| В-10 текст выпуска | черновик ниже | черновик ниже, после правок владельца |
| В-11 версия в `pyproject.toml` | оставить `0.1.0`; или `1.1.0` с `uv lock` | оставить: пакет не публикуется, `README.md:5` называет тег источником версии. Смена тянет `uv.lock` и `make check` ради числа, которого никто не читает |
| В-12 строка о справочнике в `README.md` | добавить или нет | добавить: в `main` README справочник не упоминает (`grep -n -i handbook README.md` пуст) |

### Черновик `.github/workflows/handbook.yml` (В-7)

Окончательный текст `implementer` даёт на шаге 1, «ок» берётся на diff.

```yaml
name: handbook

# The handbook site: build, link check, typos and handbook/tests. Pages cite lines of the root
# documents, so a change outside handbook/ can break it too: no path filter.
on:
  pull_request:
  push:
    branches: [main]

concurrency:
  group: handbook-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

permissions:
  contents: read

jobs:
  build-and-check:
    runs-on: ubuntu-24.04
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09 # v5.1.0
        with:
          # test_guides.py checks the sample commits with git cat-file -e.
          fetch-depth: 0
      - uses: astral-sh/setup-uv@37802adc94f370d6bfd71619e3f0bf239e1f3b78 # v7.6.0
        with:
          python-version: "3.12"
          version: "0.12.17"
      - run: cd handbook && ./build.sh --check
      - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        with:
          name: handbook-site
          path: handbook/site
          if-no-files-found: error
```

### Черновик текста выпуска (В-10)

```text
Marketplace Lakehouse (mini) v1.1.0: a documentation handbook for the platform. The data path
did not change: no SQL model, Spark job, DAG, compose service or migration differs from v1.0.1.
What changed: `handbook/` builds a two-language site (Russian and English) with architecture,
data pages (gold catalog, metrics, caveats, dashboard), guides for querying and changing the
platform, an on-call page and lessons on CDC, Kafka, Spark, Iceberg and silver;
`./build.sh --check` checks links, typos and every code reference of the pages, and runs in CI
(workflow `handbook`). The root documents (`README.md`, `ARCHITECTURE.md`, `OPERATIONS.md`,
runbooks) were checked against the code; gold columns in `dbt/models/marts/*.yml` got
descriptions.
Checked on this commit: `ci` and `handbook` green; on the live stack `make verify-fast` matches
the source and silver on all 7 tables.
How to run: `make bootstrap` (`README.md`, `OPERATIONS.md`); the handbook: `cd handbook &&
./build.sh serve`, then http://localhost:8008/.
License: MIT, see `LICENSE.md`.
```

### Шаги выпуска

1. Код на ветке (`implementer`, затем `reviewer`, гейт): `handbook.yml` (В-7); строка README
   (В-12); пять низких замечаний ревью к тестам. Из 08.12: число «nine» в docstring
   `test_guides.py:266`, лишнее равенство в `test_empty_folder_reports_every_file`
   (`test_guides.py:421`), сообщение assert в тесте правила доступа
   (`test_gen_reference.py:561`). Из 11.12: пример в docstring `test_data_refs.py:13-14`, нет
   теста на правила закрытия fence в `plain_rows` (`test_guides.py:85`). Четыре низких к
   `test_list_indent.py` («Итог» P09, третий круг) по желанию. Затем `make check` и
   `./build.sh --check`.
2. Свежий `auditor` по всей ветке `origin/main..study/handbook` до push. Предмет: правила публичных
   документов (имена, пути домашнего каталога, упоминания агентов вне разрешённых мест) и секреты.
   CI запустит gitleaks по диапазону коммитов PR (`ci.yml:74`).
3. «ок» на `git push origin study/handbook`, затем на `gh pr create --base main --head
   study/handbook --title "handbook: documentation site and source documents checked against the
   code" --body-file <файл>` (текст тела показывается до «ок»).
4. `gh pr checks <номер> --watch`: `ci` и `handbook` зелёные; артефакт `handbook-site` содержит
   `ru/index.html` и `en/index.html`.
5. «ок» на `gh pr merge <номер> --merge`, затем `git fetch origin` и `git log origin/main -1`.
6. «ок» на `git tag v1.1.0 <merge commit>` и `git push origin v1.1.0`, затем на `gh release create
   v1.1.0 --title v1.1.0 --notes-file <файл>` с текстом В-10.
7. Push в `main` запускает `ci` и `handbook`: оба зелёные. «Итог», HANDOFF, журнал «ок».

### Готово, когда (замена первой редакции)

- [ ] `gh run list --workflow handbook.yml --branch main --limit 1` -> `completed success`
- [ ] `gh run list --workflow ci.yml --branch main --limit 1` -> `completed success`
- [ ] `git rev-parse v1.1.0` = `git rev-parse origin/main`; `gh release view v1.1.0` выводит текст В-10
- [ ] артефакт прогона содержит `ru/index.html` и `en/index.html`

### Риски и откат

- После push ветка публична навсегда, ветку на GitHub можно удалить, кэши останутся. Шаг 2 идёт
  до push.
- Слияние откатывается `git revert -m 1 <merge commit>` и push в `main`, тоже по «ок». Тег и выпуск
  удаляются `gh release delete v1.1.0 --cleanup-tag`.
- Если `handbook` в CI красный только из-за сети (скачивание инструментов `build.sh`), повтор
  прогона. Правка проверки под результат запрещена.

## Итог

Заполняет исполнитель по разделу 6 `13-harness.md`.
