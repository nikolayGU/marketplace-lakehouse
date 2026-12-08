# Соглашения по коду и ревью { #code-and-review-conventions }

Что сам репозиторий фиксирует о том, как пишут, проверяют и ревьюят код. Читатель: инженер, который собирается открыть первое изменение. У каждого правила ниже указаны файл и строка. То, чего в репозитории нет, помечено Not proven.

## Линтеры и их настройки { #linters-and-their-settings }

Все линтеры запускает одна команда, `make lint` (`Makefile:138`). По порядку она делает:

| Шаг | Команда | Настройки |
|---|---|---|
| ruff | `ruff check .` и `ruff format --check .` (`Makefile:139`) | длина строки 100, правила `E F I B UP N SIM RUF` (`pyproject.toml:30`, `pyproject.toml:48`) |
| синтаксис shell | `bash -n` для каждого `*.sh` под git (`Makefile:140`) | нет |
| shellcheck | `shellcheck -x -S warning` (`Makefile:141`) | предупреждения и выше |
| mypy | `mypy` (`Makefile:142`) | `strict = true`, папки в `files` (`pyproject.toml:58`) |
| yamllint | `yamllint -c .yamllint docker observability airflow .github` (`Makefile:143`) | длина строки 140 (`.yamllint:4`) |
| sqlfluff | `sqlfluff lint oltp/migrations`, затем `models macros tests` в dbt (`Makefile:144`, `Makefile:145`) | диалект `postgres`, длина строки 100 (`.sqlfluff:2`, `.sqlfluff:4`) |
| compose | `docker compose --profile '*' config -q` (`Makefile:146`) | нет |

`make test` запускает `pytest tests/unit` (`Makefile:154`). `make check` запускает обе команды и записывает, что это дерево прошло их (`Makefile:157`). Узкие формы запуска: [Запуск одного теста](tests.md#run-one-test).

## Хуки pre-commit { #pre-commit-hooks }

`make hooks` ставит их в `.git` (`Makefile:16`). Хуки работают при каждом коммите (`.pre-commit-config.yaml`):

- гигиена файлов: `trailing-whitespace`, `end-of-file-fixer`, `check-yaml`, `check-json`, `check-added-large-files` с лимитом 1024 КБ, `detect-private-key` (`.pre-commit-config.yaml:10` до `.pre-commit-config.yaml:18`);
- `ruff-check` с `--fix` и `ruff-format` (`.pre-commit-config.yaml:22`, `.pre-commit-config.yaml:24`);
- `yamllint` с `.yamllint` (`.pre-commit-config.yaml:28`);
- `gitleaks` (`.pre-commit-config.yaml:33`).

Хука на mypy, sqlfluff и тесты нет: они идут в `make check` и в CI. Сообщение коммита не проверяет ничто.

## Сообщения коммитов { #commit-messages }

В истории принят формат `<area>: <what was done>`. По подсчёту `git log --format=%s | cut -d: -f1 | sort | uniq -c` чаще всего встречаются области `docs`, `infra`, `handbook`, `lake`, `orchestrate`, `obs`, `ci` и `stream`. Примеры из `git log --oneline -20`:

```text
handbook: translations of the handbook's own pages in both directions
handbook: gold catalog page generated from dbt models, exposures and the build schedule
handbook: ten lessons, six deep on cdc, kafka, spark streaming, iceberg and silver, diagrams d19 d20 d21
docs: package 23 documentation audit 2026-12-08, completion plan P09
```

Формат взят из истории. Ни хук, ни тест его не проверяют. Как правило: Not proven.

## Язык { #language }

Код, комментарии, сообщения коммитов и публичные документы верхнего уровня (README, ARCHITECTURE, OPERATIONS, DECISIONS) написаны по-английски; это наблюдение, публичный файл такого правила не называет. Справочник исключение: у каждой страницы есть русская и английская версии, и они совпадают по заголовкам, таблицам, пунктам списков и блокам кода (`handbook/languages.toml:1`, [handbook/README.md](../../../handbook/README.md)). Это проверяют тесты `handbook/tests/test_translations.py` и `handbook/tests/test_public_rules.py`.

## Правила данных { #data-rules }

Любое изменение держит пять инвариантов: повтор ничего не меняет, silver равен источнику по семи таблицам, деньги это decimal, удаления мягкие, даты витрин берутся от времени покупки. Таблица с файлом и проверкой для каждого: [Процесс изменения, инварианты данных](../guides/change-process.md#data-invariants-a-change-must-keep). Изменение, которое нарушает один из них, требует записи решения и согласования владельца платформы данных.

## Записи решений { #decision-records }

`DECISIONS.md:3` говорит: одна запись на решение, которое кто-то может оспорить. Самая новая запись, ADR-026, состоит из пяти частей: Status, Context, Decision, Alternatives, Consequences (`DECISIONS.md:456`, `DECISIONS.md:459`, `DECISIONS.md:464`, `DECISIONS.md:473`, `DECISIONS.md:477`). Старые короче: из 25 записей Context есть у 22, Alternatives у 7; статус стоит в таблице вверху. Обязательный шаблон нигде не записан: как правило Not proven. Пометка у старой строки говорит, что запись заменяет её часть. Изменение контракта требует записи всегда (`contracts/README.md:3`). Когда её писать: [Процесс изменения](../guides/change-process.md), шаг 3.

## Закреплённые версии { #pinned-versions }

Каждый образ, который compose берёт из реестра, и каждый базовый образ в `FROM` имеет вид `name:tag@sha256:<digest>`; образы `lakehouse/*` собираются здесь и без digest (`docker/compose.yaml:9`). Каждый сторонний action имеет вид `owner/repo@<commit sha> # vX.Y.Z`. `tests/unit/test_pinning.py` падает на одном только теге. Как менять закрепление: [`docs/supply-chain.md`](../../../docs/supply-chain.md).

## Секреты { #secrets }

Секреты лежат только в `.env`, который не коммитится. `make secrets` создаёт его из `.env.example` (`README.md:78`). Утечки ищут две проверки: хук `gitleaks` в pre-commit (`.pre-commit-config.yaml:33`) и шаг `gitleaks-action` в CI (`.github/workflows/ci.yml:74`).

## Ревью и согласование { #review-and-approval }

Согласуют две роли, как записано в [Процесс изменения, что пишет данные и кто согласует](../guides/change-process.md#what-writes-data-and-who-approves): владелец платформы данных согласует всё, что делается со стендом и данными, владелец данных согласует, что значат данные и метрики. Правка тестов и документов в стенд ничего не пишет.

Кто сливает pull request, в репозитории не записано. Not proven: компания, которая берёт репозиторий себе, задаёт свой порядок, а первое слияние согласуйте с владельцем платформы данных.

## Источники { #sources }

- [`Makefile`](../../../Makefile)
- [`pyproject.toml`](../../../pyproject.toml)
- [`.pre-commit-config.yaml`](../../../.pre-commit-config.yaml)
- [`.yamllint`](../../../.yamllint)
- [`.sqlfluff`](../../../.sqlfluff)
- [`.github/workflows/ci.yml`](../../../.github/workflows/ci.yml)
- [DECISIONS](../../../DECISIONS.md)
- [Supply chain](../../../docs/supply-chain.md)
- [Процесс изменения](../guides/change-process.md)
