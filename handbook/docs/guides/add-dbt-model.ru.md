# Добавить модель dbt, метрику или колонку gold { #add-a-dbt-model-metric-or-gold-column }

## Когда применять { #when-to-use }

Вам нужна новая колонка в таблице gold, новое определение метрики или новая модель dbt поверх silver, и её будет читать дашборд или аналитик. Gold пересобирает только dbt, поэтому изменение это правка файлов в `dbt/`. Новая колонка в silver или в источнике это другая задача: см. [Добавить или изменить колонку](add-column.md).

## Уровень и что нужно знать { #level-and-prerequisites }

Уровень: средний. Вы пишете SQL и читаете YAML; Spark не нужен.

Обе цели dbt, `dev` и `ci`, смотрят в `lake.gold` (`dbt/profiles.yml:12` (`schema`), `dbt/profiles.yml:22` (`schema`)); песочницы нет. Любой `dbt build` на стенде пишет в gold, который читают Superset и Grafana. Ничего не пишет `make dbt-parse` (`Makefile:205` (`dbt-parse`)): он проверяет синтаксис и `ref`, а не данные. Чтобы увидеть строки ничего не материализуя, выполните `cd dbt && uv run dbt show --profiles-dir . --target dev --select <model> --limit 20`: команда компилирует запрос модели, выполняет его в Trino и печатает строки; dbt не читает из построенной таблицы и ничего не пишет (документация dbt, [dbt show](https://docs.getdbt.com/reference/commands/show)). Модели, на которые она ссылается через `ref`, уже должны быть в gold. Not proven: на стенде не запускалось.
Проверка «на копии» в этом руководстве означает копию стенда: см. [Процесс изменений, Где проверять](change-process.md#where-to-check-a-copy-of-the-stand).

Сначала прочитайте:

- [Справочник данных](../data/index.md), затем [Бизнес-метрики](../data/metrics.md), чтобы узнать, где определена метрика, и [Lineage](../data/lineage.md), чтобы увидеть, что питает таблицу gold.
- [Словарь колонок](../reference/columns.md): нужная вам колонка может уже существовать.
- [Архитектура, Строительные блоки](../architecture/building-blocks.md): где dbt стоит между silver и дашбордами.
- [Процесс изменений](change-process.md): порядок проверок и когда нужна запись о решении.

## Файлы в порядке правки { #files-in-edit-order }

1. `tests/unit/test_dbt_bi_columns.py:12` (`test_fct_order_items_selects_the_customer_state`): тест, который закрепляет изменение, пишется первым; `tests/unit/test_dbt_bi_columns.py:18` (`test_core_yml_describes_the_customer_state_of_order_items`) проверяет, что колонка описана. Открыть [файл](../../../tests/unit/test_dbt_bi_columns.py).
2. `dbt/models/marts/fct_order_items.sql:15` (`customer_state`): SQL модели. Добавьте новую колонку в итоговый `select`. Открыть [файл](../../../dbt/models/marts/fct_order_items.sql).
3. `dbt/models/marts/_core.yml:120` (`customer_state`): описание колонки в YAML модели, рядом с её тестами. Открыть [файл](../../../dbt/models/marts/_core.yml). У моделей других витрин YAML лежит в [`_marts.yml`](../../../dbt/models/marts/_marts.yml), например `dbt/models/marts/_marts.yml:56` (`customer_state`).
4. `dbt/models/docs.md:8` (`gmv`): только для новой метрики, doc-блок с её определением; описание в YAML ссылается на него через `{{ doc('name') }}`. Открыть [файл](../../../dbt/models/docs.md).
5. `dbt/models/marts/_exposures.yml:4` (`marketplace_superset`) и `dbt/models/marts/_exposures.yml:39` (`marketplace_grafana`): только если дашборд начинает читать новую модель. Открыть [файл](../../../dbt/models/marts/_exposures.yml).
6. `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_order_items.yaml:145` (`customer_state`): только если датасет Superset должен показывать колонку. Открыть [файл](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_order_items.yaml).
7. `tests/unit/test_superset_bundle.py:151` (`EXPECTED_METRICS`): только для новой сохранённой метрики датасета Superset. Формула каждой метрики закреплена здесь, поэтому новая метрика это красный тест, пока её нет в словаре. Открыть [файл](../../../tests/unit/test_superset_bundle.py).
8. `handbook/tests/test_gen_reference.py:313` (`headings`): только для новой модели gold, см. шаг 11 в [Шагах](add-dbt-model.md#steps). Открыть [файл](../../../handbook/tests/test_gen_reference.py).

## Шаги { #steps }

Образец каждого шага назван в самом шаге. Метки есть в разделе [Статус](add-dbt-model.md#status), коммиты в [рабочем примере](add-dbt-model.md#worked-example).

1. Поставьте DAG `dbt_build` в Airflow на паузу до того, как тронете модель: `dbt/` смонтирован в работающий Airflow, и сохранённая правка иначе попадёт в `lake.gold` со следующим запуском ([dbt README](../../../dbt/README.md)). Команды (`airflow dags pause dbt_build` в контейнере scheduler) есть в [OPERATIONS, Airflow](../../../OPERATIONS.md#airflow). Образец: `scripts/chaos/silver-kill.sh:78` (`pause`), коммит `85f84bb`. Проверка: DAG показан на паузе в интерфейсе Airflow.
2. Сначала напишите тест, `tests/unit/test_dbt_bi_columns.py:12` (`test_fct_order_items_selects_the_customer_state`), и убедитесь, что он падает. Проверка: `uv run pytest tests/unit/test_dbt_bi_columns.py -q`, в последней строке `failed`.
3. Добавьте колонку в итоговый `select` модели, `dbt/models/marts/fct_order_items.sql:15` (`customer_state`). Если значения колонки нет на входе модели, сначала добавьте его туда: `fct_orders` читает `dbt/models/intermediate/int_orders_enriched.sql:32` (`items`), где по живым позициям считаются агрегаты заказа, например `items_count`. Что питает таблицу, видно в [Lineage](../data/lineage.md). Открыть [файл](../../../dbt/models/intermediate/int_orders_enriched.sql). Проверка: `make dbt-parse`, код 0 и ни одной строки `ERROR`, см. [Проверки](add-dbt-model.md#checks).
4. Опишите колонку в YAML модели, `dbt/models/marts/_core.yml:120` (`customer_state`). Тест `tests/unit/test_superset_bundle.py:100` (`test_every_dataset_column_is_described_in_dbt`) требует описание только для колонок, которые перечислены в датасете Superset; колонка gold, которой нет ни в одном датасете, проходит и без описания, поэтому колонку без описания удерживает тест из шага 2. Проверка: `make dbt-parse`, затем `uv run pytest tests/unit/test_dbt_bi_columns.py -q`, последняя строка `<n> passed in <t>s`.
5. Если датасет Superset должен показывать колонку, добавьте её в файл датасета, `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_order_items.yaml:145` (`customer_state`). Образец: `4a237fe`. Для новой сохранённой метрики датасета сначала добавьте её формулу в `tests/unit/test_superset_bundle.py:151` (`EXPECTED_METRICS`): тест `tests/unit/test_superset_bundle.py:184` (`test_saved_metrics_have_the_expected_expressions`) красный, пока её там нет. Проверка: `uv run pytest tests/unit/test_superset_bundle.py -q`, последняя строка `<n> passed in <t>s`. Работающий Superset видит файл датасета только после нового импорта bundle: пересоздайте одноразовый `superset-init` ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi), `OPERATIONS.md:471` (`superset-init`)); Trino должен работать. Импорт идёт с `overwrite=True` и заменяет правки датасета, сделанные в интерфейсе Superset. Проверка: колонка есть в списке колонок датасета в интерфейсе Superset. Not proven: ни один коммит не записывает повторный импорт. Он меняет работающий стенд, см. [Что пишет данные и кто согласует](add-dbt-model.md#what-writes-data-and-who-approves).
6. Для новой метрики добавьте блок в `dbt/models/docs.md:8` (`gmv`) и сошлитесь на него из YAML через `{{ doc('name') }}`. Для новой модели добавьте её SQL-файл и запись в YAML и, если её читает дашборд, её `ref` в `dbt/models/marts/_exposures.yml:4` (`marketplace_superset`) или `dbt/models/marts/_exposures.yml:39` (`marketplace_grafana`). Файл тестов `tests/unit/test_dbt_exposures.py` требует три вещи: refs `marketplace_superset` равны таблицам из файлов датасетов Superset, refs `marketplace_grafana` равны таблицам gold в SQL панелей Grafana, и у каждой метрики графика Superset есть doc-блок, который использует какой-нибудь YAML. Открыть [файл](../../../tests/unit/test_dbt_exposures.py). Образцы: `580e608` (блоки, exposures, тест) и `2d8d60e` (новые модели с их YAML). Проверка: `uv run pytest tests/unit/test_dbt_exposures.py -q`, последняя строка `<n> passed in <t>s`.
7. Запустите unit-тесты и lint: `make check` (он запускает `make lint` и `make test`, `Makefile:157` (`check`)). Проверка: [Проверки](add-dbt-model.md#checks).
8. Соберите gold: `make dbt-build`. Вручную запускайте его, только пока `dbt_build` на паузе и нет запуска `iceberg_maintenance` ([dbt README](../../../dbt/README.md)). Он пишет в `lake.gold`; см. [Что пишет данные и кто согласует](add-dbt-model.md#what-writes-data-and-who-approves). Проверка: последняя строка `Done. PASS=<n> WARN=<n> ERROR=0 ...`.
9. Колонке, добавленной в инкрементальную витрину `mart_daily_sales`, нужен полный refresh: у модели `on_schema_change='fail'` (`dbt/models/marts/mart_daily_sales.sql:8` (`on_schema_change`)), поэтому обычная сборка останавливается с ошибкой при изменённой схеме (см. `on_schema_change` в документации dbt, [incremental models](https://docs.getdbt.com/docs/build/incremental-models)). `make dbt-build` флаг не передаёт (`Makefile:209` (`dbt`)). Команда: `cd dbt && uv run dbt build --profiles-dir . --target dev --select mart_daily_sales --full-refresh`; она пересобирает всю витрину в `lake.gold` и требует одобрения владельца платформы данных. Not proven: ни один коммит не добавляет колонку в эту витрину. Проверка на копии стенда: выполните шаг 8, прочитайте ошибку, запустите команду, ждите `ERROR=0` в последней строке.
10. Снимите `dbt_build` с паузы и один раз запустите вручную, потому что Airflow не ставит в очередь событие Asset для DAG на паузе: команды есть в [OPERATIONS, Airflow](../../../OPERATIONS.md#airflow). Образец: `scripts/chaos/silver-kill.sh:45` (`unpause`) и `scripts/chaos/silver-kill.sh:49` (`trigger`), коммит `85f84bb`; потерянное событие записано в [сценариях отказов](../../../docs/failure-scenarios.md), запуск 2026-11-06. Проверка: запуск заканчивается зелёным в интерфейсе Airflow.
11. Новая модель gold меняет сгенерированную страницу каталога gold этого сайта. `test_real_repo_smoke` ждёт на ней 9 заголовков `##` (`handbook/tests/test_gen_reference.py:313` (`headings`)), поэтому поправьте это число. Генератор берёт upstream и потребителей из YAML dbt и требует, чтобы каждый `ref` был моделью gold, моделью staging или intermediate или seed (`handbook/tools/gen_reference.py:911` (`staging`)), а у каждого SQL-файла в `dbt/models/marts` была запись в YAML этой папки (`handbook/tools/gen_reference.py:862` (`yml`)). Проверка: `./build.sh --check` в `handbook/`. Not proven: ни один коммит не добавляет модель gold после появления каталога. Проверка на копии: добавьте модель и прочитайте падение теста.

## Проверки { #checks }

| Команда | Ожидаемая последняя строка | Что доказывает |
|---|---|---|
| `make dbt-parse` | код 0, ни одной строки `ERROR`; точная последняя строка не записана, `Not proven`. Цель: `Makefile:205` (`dbt-parse`) | проект разбирается, refs и doc-блоки находятся; склад не нужен |
| `make check` | код 0; итог pytest `<n> passed in <t>s`, с `<m> skipped` там, где нет Java 17 (`Makefile:154` (`skip`)); точная строка не записана, `Not proven`. Цель: `Makefile:157` (`check`) | `make lint` (ruff, mypy, yamllint и `sqlfluff lint models macros tests` в `dbt/`) и unit-тесты, среди них два ниже |
| `tests/unit/test_superset_bundle.py:100` (`test_every_dataset_column_is_described_in_dbt`) | `<n> passed in <t>s` | у каждой обычной колонки датасета Superset есть описание в YAML dbt её модели |
| `tests/unit/test_superset_bundle.py:112` (`test_every_dataset_column_is_selected_by_its_model`) | `<n> passed in <t>s` | каждая обычная колонка датасета Superset выбрана итоговым `select` её модели; только имена, не типы и не значения |
| `make dbt-build` | `Done. PASS=<n> WARN=<n> ERROR=0 ...`; запуск 2026-11-20: 0 ошибок и 4 предупреждения ([evidence](../../../docs/evidence.md)). Цель: `Makefile:208` (`dbt-build`) | модели собираются и тесты dbt проходят на живых данных; нужен `make start` |

`make dbt-parse` и `make check` не требуют запущенного стенда. `make lint` внутри `make check` читает `.env` (`Makefile:2` (`COMPOSE`)) и требует docker CLI; `make secrets` создаёт `.env` (`Makefile:13` (`secrets`)). Стенд нужен только для `make dbt-build`.

## Что пишет данные и кто согласует { #what-writes-data-and-who-approves }

- Шаги со 2 по 4, 6, 7 и 11 меняют только файлы. Шаг 5 меняет файлы, а его импорт в Superset меняет работающий стенд, см. ниже.
- `make dbt-build` пишет в `lake.gold` через Trino. Каждая табличная модель это `CREATE OR REPLACE TABLE`, поэтому таблица пересобирается целиком ([dbt README](../../../dbt/README.md)).
- Пауза и снятие паузы `dbt_build` меняют работающий стенд, как и запуск вручную (шаги 1 и 10; правила монтирования и паузы в [dbt README](../../../dbt/README.md) и [OPERATIONS, Airflow](../../../OPERATIONS.md#airflow)).
- Пересоздание `superset-init` (шаг 5) заменяет bundle в работающем Superset.
- Одобрение: владелец платформы данных одобряет сборку в `lake.gold`, полный refresh, паузу DAG и пересоздание `superset-init`; владелец данных (бизнес-владелец метрики) одобряет изменённое определение метрики и новую колонку с новым смыслом, как в разделе [Что пишет данные и кто согласует](change-process.md#what-writes-data-and-who-approves). Запись в `lake.gold` руками, мимо dbt, в это руководство не входит.

## Откат { #rollback }

1. Сначала поставьте `dbt_build` на паузу, как в шаге 1, чтобы откат не попал в `lake.gold` со следующим merge silver.
2. Сделайте `git revert` коммита, который изменил модели и тесты.
3. Снова запустите `make dbt-build`. Таблица заменится старыми колонками, потому что каждая табличная модель пересобирается целиком. Для инкрементальной `mart_daily_sales` используйте команду полного refresh из шага 9.
4. Модель, которую вы добавили и затем откатили, оставляет свою таблицу в `lake.gold`: dbt её не удаляет. Удаление таблицы это разрушающее действие, оно требует одобрения владельца платформы данных; в Lakekeeper удалённая таблица хранит файлы 7 дней ([dbt README](../../../dbt/README.md)).
5. Снимите `dbt_build` с паузы и один раз запустите вручную, как в шаге 10.

Not proven: ни один откат изменения dbt не записан. Проверьте на копии.

## Разобранный пример { #worked-example }

Основной образец: коммит `b279ae4` добавил штат клиента к позициям заказа, чтобы Superset мог фильтровать по штату. `git show --stat b279ae4`:

| Файл | Изменение | Шаг руководства |
|---|---|---|
| `dbt/models/marts/fct_order_items.sql` | 1 строка: `o.customer_state` | 3 |
| `dbt/models/marts/_core.yml` | 44 строки: колонка и описания остальных колонок | 4 |
| `dbt/models/marts/_marts.yml` | 21 строка: описания колонок, которые уже были в `mart_daily_sales` и `mart_delivery_sla`; не шаг 4, их потребовал новый тест `tests/unit/test_superset_bundle.py:100` (`test_every_dataset_column_is_described_in_dbt`) | Проверки |
| `tests/unit/test_dbt_bi_columns.py` | новый файл, 2 теста | 2 |
| `tests/unit/test_superset_bundle.py` | 2 новых теста, сейчас на `tests/unit/test_superset_bundle.py:100` (`test_every_dataset_column_is_described_in_dbt`) и `tests/unit/test_superset_bundle.py:112` (`test_every_dataset_column_is_selected_by_its_model`) | Проверки |

Строки тестов даны по текущему дереву: в `b279ae4` оба теста стояли на строках 97 и 109, а проверка, что колонка выбрана итоговым `select`, приняла нынешний вид в `4a237fe`.

Другие коммиты, которые закрывают шаги, не вошедшие в `b279ae4`:

| Коммит | Что изменил | Шаг руководства |
|---|---|---|
| `4a237fe` | добавляет `customer_state` в датасет Superset `fct_order_items.yaml` | 5 |
| `580e608` | блоки метрик в `dbt/models/docs.md` (+47 строк), описания в YAML переведены на `doc()`, новый `_exposures.yml` (+50), новый `tests/unit/test_dbt_exposures.py` (+72) | 6 |
| `2d8d60e` | новые модели `mart_daily_sales`, `mart_delivery_sla`, `mart_seller_performance`, `int_daily_sales` с записями в YAML и тестом dbt | 6 |
| `85f84bb` | `scripts/chaos/silver-kill.sh` ставит `dbt_build` на паузу, затем снимает паузу и один раз запускает его | 1 и 10 |

Живой запуск 2026-11-06 в [сценариях отказов](../../../docs/failure-scenarios.md) показывает, зачем нужен шаг 10: событие Asset у `dbt_build` на паузе потерялось, и gold отстал от silver.

Ни одним коммитом не покрыто: полный refresh инкрементальной витрины (шаг 9) и откат.

## Статус { #status }

| Часть | Метка |
|---|---|
| Файлы и привязки к строкам | Implemented: код существует |
| Шаги со 2 по 7 и два теста bundle Superset в [Проверках](add-dbt-model.md#checks) | Verified: их покрывают тесты; образцы `b279ae4`, `4a237fe`, `580e608`, `2d8d60e` |
| Шаги 1 и 10 | Implemented: это делает скрипт `85f84bb`; потеря события без запуска вручную записана в живом запуске 2026-11-06 |
| `make dbt-build`, шаг 8 | Measured: 2026-11-20, 0 ошибок, 4 предупреждения ([evidence](../../../docs/evidence.md)); для этого руководства не запускался |
| Шаг 9 и откат | Not proven: образца нет, проверка дана в шаге |
| Повторный импорт bundle в шаге 5 и каталог в шаге 11 | Not proven: ни один коммит их не записывает, проверка дана в шаге |

Руководство Implemented и Verified для колонки, блока метрики, exposure и новой модели, и Not proven только для полного refresh инкрементальной витрины, повторного импорта bundle, шага каталога и отката. Метки определены в [Архитектура, Метки статуса](../architecture/index.md#status-labels).
