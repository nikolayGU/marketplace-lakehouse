# P02. Этап 8: руководства по изменениям G0-G8

Статус: не начат, «ок» владельца на этап 8 дан 02.12. Исполняет новая сессия на Opus:
`/task docs/planning/23-handbook/P02-guides.md`.

## Цель

Раздел сайта Guides на двух языках: как пользоваться данными и как менять платформу. Девять
страниц и индекс, каждая по одному шаблону, каждый шаг привязан к файлу, проверке и образцу из
истории. Закрывает пробелы П1, П5, П6 (`implementation-plan.md`, «Пересмотр 02.12»).

Пакет платформу не меняет: шаги руководств не исполняются. Точность держат «Вход», diff образца,
`auditor` и тест ссылок `file:line`.

## Находки пакета

| ID | Руководство | Файл в `handbook/docs/guides/` | Образец | Что не доказано |
|---|---|---|---|---|
| G0 | Change process | `change-process.md` | нет, это порядок | |
| G1 | Connect and query gold | `query-gold.md` | прогон `scout` | живые `select` 02.12 не выполнены |
| G2 | Add a source table up to silver | `add-source-table.md` | частичные `d8b00cd`, `1ec9df4`, `1029e48` | восьмую таблицу никто не добавлял |
| G3 | Add or change a column | `add-column.md` | частичный `db3e27f` | всё после источника: контракт, silver, dbt |
| G4 | Add a dbt model, metric or gold column | `add-dbt-model.md` | `b279ae4` | `docs.md`, exposure, новая модель целиком |
| G5 | Add a DAG or a task | `add-dag.md` | `84772f8`, `617a8b0` | правила `dags-check` появились позже образцов |
| G6 | Add an alert with a runbook | `add-alert.md` | `610694d`, `c2d711c` | новый файл runbook |
| G7 | Add a data quality check | `add-quality-check.md` | `85f84bb`, `8164afe` | новая проверка dbt |
| G8 | Change the handbook | `change-handbook.md` | коммиты пакета 23 | |

## Решения владельца и действия класса C

- «ок» 02.12 на этап 8; язык: английский источник и русский перевод каждой страницы
  («язык по возможности оставить переключатель анг рус»).
- Образец читает владелец: после шага 4 стоп, остальные руководства только после его слов.
  Образец G4, а не G3, как стояло в плане: у G3 образец покрывает только источник (см. «Вход»).
- Действий класса C нет. G1 требует работающего `trino` (только `select`); если он стоит, стоп и
  вопрос владельцу. Отметка `make verify-fast` нужна для коммита тестов.
- Слияние в `main` и push запрещены.

## Зависимости

P01, часть Б (пара файлов `x.md` и `x.ru.md`, тест пары, два конфига).

## Вход

Собрано `scout` 02.12 на `608b53d`, строки ниже перепроверены оркестратором. Первым шагом сверить
заново: `scout` получает этот раздел и возвращает расхождения.

Общее. Цели `Makefile`: `migrate` 22, `verify` 62, `verify-fast` 65, `reconcile` 68, `trino` 86,
`cdc-snapshot` 115, `connector-status` 118, `airflow-init` 127, `lint` 138, `alerts-test` 150,
`test` 154, `check` 157, `test-spark` 167, `dags-check` 175, `dbt-parse` 205, `dbt-build` 208.

G1.
- `Makefile:86`: `make trino` открывает каталог `lake`, а не `lake_ro`. Каталог только для чтения:
  `docker/trino/etc/catalog/lake_ro.properties:9`, `iceberg.security=read_only`. Правила доступа:
  `docker/trino/etc/rules.json`; `OPERATIONS.md:279` (Query), `:300` (Access control).
- Руководство обязано вести аналитика в `lake_ro` и сказать, почему не `lake`.
- Superset: `docker/superset/dashboards/databases/Lakehouse_Trino_lake_ro.yaml` (SQL Lab включён,
  DML и CTAS выключены); 4 датасета в `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/`.
- Тесты: `tests/unit/test_trino_access.py`, `tests/unit/test_superset_bundle.py`.

G2, места в порядке правки.
1. Миграция `oltp/migrations/00N_*.sql` по образцу `001_schema.sql` (с `replica identity full`).
2. `oltp/init/01-debezium.sh:21`: publication на всю схему `shop`, её править не надо.
3. `connect/shop-connector.json:16`, `table.include.list`; перерегистрация `connect/register.sh`.
4. `contracts/silver/<table>.json`; silver создаёт таблицу сам, `silver_upsert.py:192` (`ensure_table`).
5. `streaming/spark_jobs/silver_upsert.py:41` и `:43`: только для особой раскладки.
6. `airflow/dags/lakehouse/settings.py:30` (`SILVER_KEYS`; от него `SOURCE_TABLES` 40 и
   `MAINTENANCE_TABLES` 44).
7. `airflow/dags/lakehouse/reconcile.py`, словарь `TABLES`.
8. `scripts/verify.sh:70-74`: литерал из 7 имён и `[ "$tables" = 7 ]`. Теста на это место `scout`
   не нашёл: проверить `grep -n "7" tests/unit/test_verify_script.py`.
9. dbt, если таблица нужна gold: `dbt/models/staging/_sources.yml`, `stg_<table>.sql`.
10. Строки, которые уже лежат в таблице источника: начальный снимок коннектора давно прошёл,
    нужен инкрементальный через таблицу сигналов (ADR-019, `DECISIONS.md:248`; `make cdc-snapshot`,
    `Makefile:115`; запись в источник, согласие владельца).
11. Кто пишет в новую таблицу: в стенде это реплеер (`oltp/replayer/load.py:24-29`, список
    исторических файлов; `oltp/replayer/state.py:24-27`, таблицы `replay.*`). Без писателя таблица
    пуста и сверка ничего не доказывает: в руководстве это отдельный шаг с меткой Not proven.
- Тесты: `tests/unit/test_contracts.py:78`, `:88`, `:144`; `tests/unit/test_reconcile.py:36`
  (`test_all_seven_source_tables_are_covered`); `tests/unit/test_dags.py`
  (`test_silver_keys_are_the_primary_keys_of_the_contracts`); `tests/unit/test_reconcile_sql.py`.
  В именах и числах тестов зашито «seven»: это места правки, не ослабление проверки.

G3.
- `db3e27f`: 9 файлов, только источник и реплеер (`oltp/migrations/evolution/003_orders_sales_channel.sql`,
  `oltp/replayer/replay.py`, `settings.py`, тесты). Контракта, silver и dbt в коммите нет.
- `OPERATIONS.md:252-253`: миграция 003 на стенде не применялась, правка контракта ждёт владельца.
  `contracts/silver/orders.json` колонки `sales_channel` не содержит.
- Порядок по `contracts/README.md:37`: поле в контракт, затем `ALTER TABLE lake.silver.<table> ADD
  COLUMN`; `ensure_table` колонку сам не добавляет и падает с текстом на `silver_upsert.py:212`.
  `ALTER TABLE` руками это запрет проекта без согласия владельца: так и написать.
- Между правкой контракта и `ALTER TABLE` каждый прогон `silver_upsert` падает на сверке схемы
  (`silver_upsert.py:206-213`): в руководстве шаг «пауза DAG `silver_upsert`» стоит до правки
  контракта, снятие паузы после `ALTER TABLE`.
- `contracts/` проверяется полным `make verify` (он пишет в silver): назвать в разделе Checks.
- Тесты: `tests/unit/test_contracts.py:88`, `:153`; `tests/unit/test_replay_evolution.py`;
  `tests/unit/test_reconcile.py:27`.

G4.
- `b279ae4`: `dbt/models/marts/_core.yml`, `_marts.yml`, `fct_order_items.sql`,
  `tests/unit/test_dbt_bi_columns.py`, `tests/unit/test_superset_bundle.py`.
- Тесты: `tests/unit/test_superset_bundle.py:100` (колонка датасета без описания в dbt), `:112`
  (колонка не выбрана моделью).
- Проверки: `make dbt-parse`, `make lint` (sqlfluff), `make dbt-build` пишет в `lake.gold`.

G5.
- Файлы: `airflow/dags/<name>.py`, общий код `airflow/dags/lakehouse/`; Asset:
  `airflow/dags/dbt_build.py:15`; пулы: `make airflow-init`.
- `airflow/dags` смонтирован в живой Airflow: правка видна сразу. Порядок: пауза DAG, правка,
  тесты, `make dags-check`, снятие паузы последним.
- Тесты `tests/unit/test_dags.py` параметризованы по файлам DAG (таймауты, `auto_remove`, пулы).

G6.
- `observability/prometheus/alerts.yml`, `alerts_test.yml`, `docs/runbooks/<name>.md`, таблицы
  в `OPERATIONS.md` (`### Alerts` на строке 659, `## Runbooks` на 874).
- Тесты `tests/unit/test_alerts.py`: `:53` `test_sixteen_rules` (число правил правится вместе с
  правилом), `:58`, `:65`, `:73` (runbook существует, называет алерт, есть в OPERATIONS), `:83`.
- Проверка: `make alerts-test`. Применение к живому Prometheus меняет стенд: согласие владельца.

G7.
- `airflow/dags/dq_checks.py`, логика в `airflow/dags/lakehouse/checks.py`, `sql.py`,
  `reconcile.py`; dbt: `dbt/tests/*.sql`, `dbt/tests/_tests.yml`, `dbt/tests/generic/`;
  `scripts/reconcile_sql.py`, `scripts/verify.sh:69`.
- Правило проекта: проверку под результат не ослабляют.

G0. Источники: `README.md:116` (Quality, tests and CI), `OPERATIONS.md:809` (CI), `DECISIONS.md`
(когда нужен ADR), инварианты данных из `ARCHITECTURE.md`. Не `AGENTS.md`.

G8. Источники: `handbook/README.md` и раздел «Языки» после P01.

Замечание о разведке 02.12: `scout` включил в пачку проб `insert ... limit 0` в `lake_ro`,
классификатор отклонил всю пачку, записи не было. В брифе G1 писать дословно: только `select`.

## Границы

Менять можно: `handbook/docs/guides/`, `handbook/docs/roles/`, `handbook/zensical.toml`,
`handbook/zensical.en.toml`, `handbook/tests/`, `docs/planning/23-handbook/`, `docs/HANDOFF.md`,
`docs/NEXT_SESSION.md`.

Нельзя: любой файл платформы и документы `main`; исполнять шаги руководств; `insert`, DDL, запуск
и остановка контейнеров. Живой стек: только `select` в `lake_ro` и `make verify-fast`.

## Шаги

1. Сверка «Входа» (`scout`, только чтение). Расхождение: поправить здесь, шаг руководства без
   подтверждённого файла не писать.
2. Шаблон и каркас. Заголовки страницы: When to use; Level and prerequisites; Files in edit order;
   Steps; Checks; What writes data and who approves; Rollback; Worked example; Status. Индекс
   `guides/index.md` с таблицей «задача, роль, уровень, руководство». Раздел Guides в `nav` обоих
   конфигов после «Маршруты по ролям». Пишет `docs-writer`.
3. Тест `handbook/tests/test_guides.py` (`implementer`, тест первым): набор страниц равен точному
   списку (индекс и девять файлов из «Находок», у каждого перевод `*.ru.md`), лишняя или
   пропавшая страница это находка; у каждой страницы все заголовки шаблона; в Worked example хеш
   коммита, который есть в репо (`git cat-file -e`), или слова `Not proven`; в шапке уровень.
   Тест на отказ на временном дереве: страница без заголовка шаблона и пустая папка дают находки.
   Список растёт по шагам, чтобы коммит части был зелёным: на коммите образца (шаг 4) в нём
   индекс и G4 с переводами, с шага 5 полный список; сокращённого списка в итоговом коммите нет.
   Ссылки на код: `handbook/tests/test_facts_refs.py:101-105` проверяет только, что номер строки
   не больше длины файла, сдвиг строк он не видит. Поэтому в руководствах ссылка пишется с
   якорным словом, `` `path:N` (`имя`) ``, и новый тест проверяет, что имя стоит на строке N
   (логику разбора ссылок взять из `test_facts_refs.py`, не копировать).
4. Образец G4 по-английски, перевод `add-dbt-model.ru.md`, `auditor` сверяет каждый шаг с кодом и
   `git show --stat b279ae4`. Коммит части. Стоп: владелец читает оба языка.
5. После слов владельца: G0, G1, G5, G6, G7, G8 (по `docs-writer` на файл, параллельно), затем G3
   и G2. У G2 и G3 шаги без образца несут метку Not proven и строку, чем это проверить на копии.
6. G1: `scout` выполняет 3 `select` с `limit` в `lake_ro.gold`, вывод с датой UTC идёт в страницу.
7. Переводы `*.ru.md`: отдельный проход `docs-writer` после приёмки английского текста. Термины
   `start/glossary.md` не переводятся; метки состояния и команды не переводятся.
8. Маршруты по ролям: строка «что роль меняет» со ссылками (`audience-matrix.md`, «Уровни и что
   роль меняет»).
9. `auditor` (свежий, по одному на 3 руководства): факты против кода, пересказы arc42 и runbook
   (критерий 2.7), слова об агентах (2.26). Не больше двух кругов исправлений.
10. `./build.sh --check`, `make check`, `reviewer` (предмет «код» для тестов, «документ» для
    страниц), `make verify-fast`, коммит: `handbook: guides for querying and changing the
    platform, template test`. «Итог», критерии 2.18, 2.19, 2.24, 2.26, HANDOFF, NEXT_SESSION.

## Готово, когда

- [ ] `ls handbook/docs/guides/*.md | wc -l` -> `20`
- [ ] `cd handbook && ./build.sh --check` -> `build ok (check, N s)`
- [ ] `grep -rniE 'agent|claude|subagent|агент' handbook/docs/guides | wc -l` -> `0`
- [ ] `grep -c 'lake_ro' handbook/docs/guides/query-gold.md` -> не меньше 3
- [ ] `grep -c 'Not proven' handbook/docs/guides/add-source-table.md` -> не меньше 1
- [ ] `git diff main --stat -- . ':!handbook' ':!docs/planning' ':!docs/HANDOFF.md' ':!docs/NEXT_SESSION.md' ':!.pre-commit-config.yaml' ':!.gitignore'` -> пусто
- [ ] `make check` -> успех; `make verify-fast` -> `verify ok`
- [ ] Владелец прочитал G4 на двух языках и сказал «дальше»

## Не входит

Исполнение руководств на стенде, правка `main` (в том числе `sales_channel` в контракт), пробы
свежим агентом (P06), каталог витрин (P04).

## Риски и откат

- R11: шаги никто не исполнял. Метки Not proven и проба в P06.
- R14: пересказ arc42 и runbook. В шаблоне нет раздела «как устроено», только ссылки.
- G5 и G6 описывают шаги на живом стеке (пауза DAG, перечитывание правил Prometheus): в тексте
  это шаги с согласием владельца платформы, в пакете они не выполняются.
- Откат: `git revert` коммитов пакета.

## Расхождения с отчётом аудита

- План называл образцом G3 коммит `db3e27f` целиком. Он покрывает только источник и реплеер;
  колонка до silver не дошла (`OPERATIONS.md:252`). Образцом руководства стал G4.
- `scout` дал строки `tests/unit/test_alerts.py` и `test_contracts.py` по порядку; здесь стоят
  сверенные `grep -n '^def test'`.

## Итог

Заполняет исполнитель по разделу 6 `13-harness.md`.
