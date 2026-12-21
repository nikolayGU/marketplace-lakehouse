# P08. Этап 9: доставка читателям

Статус: выпуск исполнен 11.12.2026: PR #2 слит (`f0883da`), тег и выпуск `v1.1.0` («Итоги»
ниже); остаётся GitHub Pages отдельным шагом по «ок». Пересмотрен 11.12.2026 под выпуск версии (P09, часть
Д): раздел «Пересмотр 11.12.2026: выпуск» ниже заменяет границы, шаги и «Готово, когда» первой
редакции там, где они расходятся. Числа «Входа» записаны на утро 11.12 и не правятся: на вечер
ветка впереди на 41 коммит, ветка и PR #2 на GitHub есть, тестов `handbook/tests` 1351.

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

## Итог, 11.12.2026: проверка PR и шаг 1

Решения владельца 11.12 (~19:20 UTC, ответ на вопрос в начале сессии): рутина сессии с push в
`study/handbook`; В-1 Б, В-4 `v1.1.0`, В-5 (а) merge commit, В-6 оставить, В-7 новый файл, В-8
лёгкий тег, В-9 без CHANGELOG, В-10 по черновику (точный текст до «ок»), В-11 оставить `0.1.0`,
В-12 добавить; GitHub Pages: да, отдельным шагом после выпуска. Сверх пакета владелец попросил ADR
и раздел сайта о том, почему справочник это docs-as-code, а не OpenMetadata или DataHub, и правку
всего устаревшего.

Проверка всего PR (`origin/main..45e99ad`, 40 коммитов): три свежих `auditor`, отчёты в
`audit-2026-12-11/` (`S-security.md`, `F-fidelity.md`, `W-site.md`); два `scout`: факты для ADR
(цитаты документации каталогов перепроверены отдельным чтением страниц) и список устаревшего.
Высоких находок нет.

| Находка | Серьёзность | Что сделано |
|---|---|---|
| F-01: 174 ссылки `file:line` на 16 страницах не держит ни один тест, а тело PR обещало проверку каждой | средняя | формулировки исправлены (ADR-031, страница, тело PR, текст выпуска); тест на все страницы и якоря к 122 ссылкам в бэклог |
| W-01: 6 ссылок зеркал на папки без `index.html` (на статическом хостинге 404) | средняя | `stage.py`: в зеркале ссылка на папку становится текстом; тест первым; на сайте 0 |
| W-02: «собирается локально», «не входит в CI» на главной и странице тестов | средняя | исправлено на страницах и в `handbook/README.md` |
| F-02: тест описаний gold не видел модель без записи в yml | низкая | тест `test_sql_model_without_yml_entry_fails` |
| F-03, W-07, S-2: ссылка `scripts/report.sh:26-52`, `connect/snapshot.sh:3`, слово «ок» в уроке | низкие | исправлено |
| S-1: упоминания Claude в `OPERATIONS.md:509`, `docs/evidence.md:429` и ещё пяти местах, все уже в `main` | низкая | не правилось, решение владельца |
| S-3, W-03...W-06, W-08...W-10 | низкие | бэклог ниже |

Шаг 1, коммит `aa10c77` (`implementer` трижды: workflow, страницы, `stage.py` и тесты; Markdown
корня и ADR писал оркестратор):

- Критерий: workflow `handbook` (В-7). Изменение: `.github/workflows/handbook.yml` по черновику с
  `persist-credentials: false`, четыре теста в `tests/unit/test_workflows.py`. Проверка: `gh pr
  checks 2` -> `build-and-check pass 2m3s` и 12 проверок `ci` зелёные, run 48863633024 на
  `aa10c77`, 11.12 20:03 UTC; артефакт `handbook-site` содержит `ru/index.html` и `en/index.html`
  (675 файлов). До push: чистый клон `45e99ad` с пустыми кэшами, `./build.sh --check` -> `build ok
  (check, 184 s)`.
- ADR-031 в `DECISIONS.md` и страница `handbook/docs/architecture/docs-as-code.md` с переводом.
  Числа: OpenMetadata «at least 6 GiB of memory and 4 vCPUs», DataHub «2 CPUs, 8GB RAM, 2GB Swap
  area, and 13GB disk space» (документация, чтение 11.12); стенд 8.33 из 11.7 GiB
  (`OPERATIONS.md`, «Profiles and what runs together»). Строка индекса сдвинула файл на строку:
  86 ссылок `DECISIONS.md:N` (N от 39) в 22 файлах `handbook/docs` увеличены на 1; две старые
  неточные ссылки в `d06-lineage-gmv/facts.md` и `d10-cdc-sequence/facts.md` переставлены на
  строки с цитатой. `DECISIONS.md` теперь 42 КБ (цель P12 пакета 21 была 40 КБ, теста нет).
- Строка README (В-12), `handbook/` в карте репозитория, диапазон ADR до 031; `OPERATIONS.md`
  («CI»), `tests/README.md`, `handbook/README.md`, `docs/evidence.md` (последний прогон smoke
  47824474034 от 07.12): правки без сдвига строк, на которые ссылаются страницы.
- Пять низких замечаний ревью к тестам из шага 1 закрыты; для `plain_rows` новый тест закрытия
  fence.
- Независимо: `reviewer`, «принять с замечаниями» (1 среднее: фраза о проверке ссылок обещала
  больше тестов; 3 низких), после правок «принять», дерево
  `3360799150c6979c0dc99fcc7348ca1ab08e25e1`. Его мутации: без `is_dir` в `stage.py` и без
  `models_without_yml` новые тесты красные; сверка 1471 ссылки `file:line` в HEAD и в дереве.
- Проверки на дереве коммита, 11.12 ~19:56 UTC: `./build.sh --check` -> `1351 passed`, `build ok
  (check, 21 s)`; `make check` -> `2249 passed, 149 skipped`; `make verify-fast` -> `verify ok`;
  `browser_check.py` -> `26 ok, 1 fail` (поиск с диска); `gitleaks git
  --log-opts=origin/main..HEAD` -> `no leaks found`.

Уроки: (1) `/tmp` это tmpfs, и чистый клон с кэшами добил его до нуля при работающих агентах
(занято было 5,8 из 5,9 GiB черновиками сессий 02.12 и 04.12): перед копией смотреть `df -h
/tmp`. (2) `auditor` запустил `gitleaks dir .` и сканер прошёл по `.env` (значения скрыты
`--redact`, отчёт удалён): в брифе запрещать сканирование рабочей папки целиком. (3) Два
`auditor` из трёх упёрлись в 100 ходов без отчёта: бриф из шести пунктов на весь PR слишком широк,
делить. (4) Новый файл страницы не попадает в сборку, пока не добавлен в индекс git (`stage.py`
берёт `git ls-files`): `git add` делает оркестратор до проверки исполнителя.

Не проверено: сайт на настоящем GitHub Pages; тёмная тема, 1024 px, Firefox и Safari; скриншоты
`docs/img/marketplace-dashboard.png` и `superset-marketplace.png` на личные данные (в PR не
менялись).

Бэклог: тест ссылок `file:line` на все страницы и якоря к 122 ссылкам (F-01); HTML-ссылка на папку
в зеркале остаётся ссылкой (сейчас таких 0); английская `ru/404.html` и canonical от корня при
пустом `site_url` (W-03, W-04, нужны на шаге Pages); cron на странице DAG рвётся на две строки
(W-05); наезд текста в заметке D07 (W-06); русское зеркало `handbook/README.md` на английском сайте
без пометки (W-08); BPMN D12 на телефоне мелкая (W-09); у `dbt-docs` нет ссылки назад (W-10);
упоминания Claude в документах, которые уже в `main` (S-1).

## Итог, 11.12.2026: слияние, тег и выпуск

«ок» владельца 11.12 ~20:09 UTC на пять действий точным текстом (обновить тело PR #2, слить
merge-коммитом, после зелёных проверок тег `v1.1.0`, выпуск с показанным текстом, описание
репозитория): «ок и не забываем что без подписей ИИ в MR». Строк атрибуции нет ни в коммитах
диапазона, ни в теле PR, ни в merge-коммите, ни в тексте выпуска (`grep -i -c` по каждому: 0).

- Критерий: `gh run list --workflow handbook.yml --branch main --limit 1` -> `completed success`.
  Проверка: run 48865926366 на `f0883da`, 11.12 20:14 UTC.
- Критерий: `gh run list --workflow ci.yml --branch main --limit 1` -> `completed success`.
  Проверка: run 48865926365 на `f0883da`.
- Критерий: `git rev-parse v1.1.0` = `git rev-parse origin/main`; `gh release view v1.1.0` выводит
  текст В-10. Проверка: `tag f0883da main f0883da type commit`; выпуск `v1.1.0` `Latest`,
  опубликован 2026-12-11T20:15:41Z, текст с правками 11.12 (18 схем, проверка ссылок на страницах
  руководств, уроков, данных и схем, ADR-031). После коммита `docs:` с этим «Итогом» `origin/main`
  на один коммит впереди тега.
- Критерий: артефакт прогона содержит `ru/index.html` и `en/index.html`. Проверка: `gh run
  download 48863633024 -n handbook-site` (прогон PR на `aa10c77`): оба файла и
  `ru/architecture/docs-as-code.html`, 675 файлов.
- Слияние: `gh pr merge 2 --merge`, 2026-12-11T20:10:07Z, merge-коммит `f0883da` (родители
  `b969e2f` и `e6f8166`); `git diff e6f8166 f0883da` пуст. До слияния на `e6f8166`: 13 проверок
  зелёные, `MERGEABLE`, `CLEAN`.
- Стенд после слияния: `make verify-fast` -> `verify ok` (11.12 ~20:15 UTC).
- Описание репозитория: к прежнему тексту добавлено «Documentation site in Russian and English
  with diagrams, guides and lessons.»; homepage пуст до Pages.
- Ветка `study/handbook` на GitHub оставлена (`delete_branch_on_merge: false`).

Осталось: GitHub Pages (решение владельца 11.12: «да, после выпуска»): job публикации, W-03 и
W-04, «ок» на включение Pages; затем homepage репозитория, ссылка в README и фразы «не
публикуется» на страницах.

## Задел под GitHub Pages, 11.12.2026 (не закончен, перенесён владельцем)

Владелец 11.12 ~20:25 UTC: «давай на потом оставим на следующую сессию». `implementer` остановлен
на отчёте по сделанному; его правки не проверены ревью, не закоммичены и лежат в
`git stash` (`git stash list`: «pages-wip 2026-12-11», 4 файла, 160+, 10-). Pages не включены,
на GitHub ничего не менялось.

- Готово с тестами, по отчёту исполнителя (не принято оркестратором): в `handbook.yml` шаг
  `actions/upload-pages-artifact` `v5.0.0` (`fc324d3547104276b827a68afc52ff2a11cc49c9`) и job
  `deploy` только при push в `main` с `actions/deploy-pages` `v5.0.1`
  (`368f82528645a54fb793d4d04e342629a3f51346`), права `pages: write` и `id-token: write` только
  у него; `uv run pytest tests/unit/test_workflows.py tests/unit/test_pinning.py -q` -> `33
  passed`. В `handbook/build.sh` функция `write_site_404`: корневой `site/404.html` на двух
  языках, скрипт берёт базовый путь из первого сегмента адреса; `test_build_scripts.py` -> `13
  passed`.
- Ревьюеру смотреть первым: исполнитель добавил исключение для job `deploy` в существующий тест
  `test_no_job_widens_the_read_only_permissions` (точный словарь прав).
- Опыт с `site_url` (W-03) отрицательный: с `site_url =
  "https://nikolaygu.github.io/marketplace-lakehouse/ru/"` canonical становится верным, но
  переключатель языков строится от пути из `site_url`, и lychee даёт 85 ошибок
  (`site/ru/marketplace-lakehouse/ru/roles/index.html: File not found`); сайт перестаёт быть
  переносимым и открываться с диска. Конфиги возвращены к `site_url = ""`. Вариант на пробу:
  правка canonical после сборки в `build.sh` или отказ от правки (W-03 низкая).
- Не проверено: `make check` и полный `./build.sh --check` с правками из stash; страница
  `404.html` в браузере; сама публикация.
- Вопрос владельцу до включения Pages: адрес сайта `https://nikolaygu.github.io/marketplace-
  lakehouse/` содержит логин GitHub и попадёт в README и на страницы.

## Итог, 21.12.2026: GitHub Pages

Владелец 21.12 в начале сессии: адрес с логином GitHub устраивает; ~06:19 UTC «ок» на четыре
команды точным текстом (включение Pages, `git push origin main`, homepage, `git stash drop`).
Задел из stash принят после двух кругов ревью; W-03 оставлен (`site_url` не ставится).

- Коммит `654e13f` (`handbook:`): job `deploy` в `handbook.yml` (только push в `main`, после
  `build-and-check`, `pages: write` и `id-token: write` только у него; `upload-pages-artifact`
  v5.0.0, `deploy-pages` v5.0.1 по SHA), корневой `site/404.html` из `build.sh` (база пути из
  первого сегмента адреса), проверка `pages-404` в `browser_check.py` (эмуляция Pages под
  `/marketplace-lakehouse/` через route), тесты на job-уровень `if` и `continue-on-error`; тексты:
  адрес сайта в README, `handbook/README.md`, `index.md:3`, `index.en.md:3`,
  `docs-as-code(.ru).md:53`, `OPERATIONS.md:842-843` (число строк то же), `tests/README.md`.
- Ревью: первый `reviewer` «принять с замечаниями» (3 средних, 2 низких), закрыты правкой
  `implementer` и фразами в OPERATIONS и tests/README по «да» владельца. Второй `reviewer`
  «принять с замечаниями» (1 среднее: откат через выключение Pages неверен, `deploy` при этом
  падает; исправлено текстом). Оставлены низкие: длинные строки 842-843 в OPERATIONS (номера
  строк), нет unit-теста на `pages-404` в `run_mode`, скрипт 404 на своём домене взял бы неверную
  базу (свой домен не планируется). Отметку ревью первый раз сорвала вторая строка «Дерево:» в
  отчёте (поле garbled, `_read_report`); ревьюер вернул отчёт с одной строкой.
- Проверки до коммита: `make check` exit 0, `2251 passed, 149 skipped`; `./build.sh --check`
  `build ok`; `browser_check.py` `27 ok, 1 fail` (поиск с диска, известно); `make verify-fast`
  `verify ok`.
- Включение: `gh api -X POST repos/nikolayGU/marketplace-lakehouse/pages -f build_type=workflow`
  -> `build_type: workflow`, `public: true`; окружение `github-pages` пускает только `main`.
- Публикация: run 50741998922 (`handbook`, 06:19-06:22 UTC) `build-and-check success`, `deploy
  success`; run 50741998852 (`ci`) `success`.
- Сайт https://nikolaygu.github.io/marketplace-lakehouse/: `curl` -> `/`, `/ru/index.html`,
  `/en/index.html`, `/ru/search.json` 200, корень ведёт на `ru/index.html`; `/nope/deeper.html`
  404 с телом «Страница не найдена». Headless Chromium на опубликованном сайте: переключатель
  языков ведёт на ту же страницу (`ru/architecture`, `en/guides`, `ru/start/glossary.html#offset`),
  поиск `kafka` (ru) и `iceberg` (en) по 10 результатов, ссылки 404
  `/marketplace-lakehouse/ru/index.html` и `/en/index.html`, клик открывает английскую главную.
- `gh repo edit --homepage` -> homepage `https://nikolaygu.github.io/marketplace-lakehouse/`;
  `git stash drop` -> stash пуст.

Откат: удалить job `deploy` коммитом, затем снять сайт `gh api -X DELETE
repos/nikolayGU/marketplace-lakehouse/pages` (класс C, по «ок»). P08 закрыт; бэклог справочника
в прежних «Итогах» P08 и P10.

## Итог, 21.12.2026: W-04, языковые 404 убраны

Владелец 21.12: «убираем языковые 404 из сборки, делай», затем «после ревью коммить и пушь».
До правки на опубликованном сайте `/ru/404.html` и `/en/404.html` отдавали 200 со страницей темы
«404 - Not found» (английский заголовок при `lang="ru"`); на неизвестный адрес Pages отдавал
только корневой двуязычный `404.html`; ссылок на языковые 404 на сайте и в `search.json` нет.

- Коммит `13de1c6`: `write_site_404` в `handbook/build.sh` удаляет `site/<язык>/404.html` (цикл по
  `langs`, `local lang`; строки 1-173 не сдвинуты), два теста в `test_build_scripts.py` (тест на
  отказ падал до правки: `1 failed, 14 passed`), фраза в `handbook/README.md:11`, комментарий
  `lychee.toml:5` без «404 page».
- Ревью `reviewer`: «принять с замечаниями» (2 низких: `local lang`, комментарий lychee), оба
  исправлены, второй круг «принять».
- Проверки: `make check` exit 0, `2251 passed, 149 skipped`; `./build.sh --check` `build ok`,
  `1357 passed`, языковых 404 в `site` нет; `browser_check.py` `27 ok, 1 fail` (поиск с диска);
  `make verify-fast` `verify ok`.

- Публикация: `git push origin main` (`155fa3f..13de1c6`), run 50745550268 (`handbook`)
  `build-and-check success`, `deploy success`; run 50745549960 (`ci`) `success`.
- Опубликованный сайт (`curl`): `/ru/404.html` и `/en/404.html` -> 404 с корневой страницей
  «Страница не найдена / Page not found», `/ru/nope.html` -> 404 так же, `/ru/index.html` и
  `/en/index.html` -> 200.

W-04 закрыт.
