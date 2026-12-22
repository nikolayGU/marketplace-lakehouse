# Подключиться и читать gold { #connect-and-query-gold }

## Когда применять { #when-to-use }

Вы хотите прочитать таблицы gold через SQL: проверить число с дашборда, посмотреть несколько строк или собрать запрос до того, как он станет графиком. Это руководство только читает. Он не добавляет таблицу, колонку или метрику: для этого см. [Добавить модель dbt, метрику или колонку gold](add-dbt-model.md).

## Уровень и что нужно знать { #level-and-prerequisites }

Уровень: базовый. Вы знаете `select`, `where`, `order by` и `limit`. Spark, dbt и Airflow не нужны.

Сначала прочитайте:

- [Справочник данных](../data/index.md), затем [Бизнес-метрики](../data/metrics.md), чтобы понять, что значат `gmv` и другие числа, [словарь колонок](../reference/columns.md) для самих колонок и [каталог gold](../reference/gold-catalog.md), чтобы узнать, что такое каждая модель gold, как она обновляется и кто её читает.
- [Порты и профили](../engineering/ports-profiles.md): Trino входит в профиль `query`, стенд должен быть запущен.
- [Процесс изменений](change-process.md), если после чтения вы собираетесь что-то менять.

## Файлы в порядке правки { #files-in-edit-order }

Это руководство не правит ни один файл. Ниже файлы, которые решают, что вам можно читать, в том порядке, в каком вы их встретите.

1. `Makefile:86` (`trino`): цель `make trino` открывает каталог `lake`, тот, что с правом записи. Для анализа его не используйте. Открыть [файл](../../../Makefile).
2. `docker/trino/etc/catalog/lake_ro.properties:9` (`iceberg.security`): каталог `lake_ro` только для чтения, те же таблицы, что в `lake`, без копий. Открыть [файл](../../../docker/trino/etc/catalog/lake_ro.properties).
3. `docker/trino/etc/rules.json:12` (`SELECT`): правило доступа для пользователей `grafana` и `superset`: `select` на `fct_*`, `dim_*` и `mart_*` в `lake_ro.gold`. Открыть [файл](../../../docker/trino/etc/rules.json).
4. `docker/superset/dashboards/databases/Lakehouse_Trino_lake_ro.yaml:8` (`allow_dml`): база Superset, SQL Lab включён, запись выключена. Открыть [файл](../../../docker/superset/dashboards/databases/Lakehouse_Trino_lake_ro.yaml).
5. `dbt/models/marts/_core.yml:114` (`is_deleted`): колонка мягкого удаления в `fct_order_items`. Открыть [файл](../../../dbt/models/marts/_core.yml).

## Шаги { #steps }

Метка каждого шага есть в разделе [Статус](query-gold.md#status) и в [рабочем примере](query-gold.md#worked-example).

### Какой каталог { #which-catalog }

Используйте `lake_ro`, не `lake`. Оба имени ведут к одним и тем же таблицам Iceberg в одном warehouse, ничего не копируется ([OPERATIONS, Access control](../../../OPERATIONS.md#access-control)). Разница в том, что сессии можно делать:

- В `lake_ro` стоит `iceberg.security=read_only` (`docker/trino/etc/catalog/lake_ro.properties:9` (`iceberg.security`)). Коннектор отклоняет DDL, DML и процедуры таблиц для любого пользователя, поэтому опечатка не изменит таблицу.
- `lake` это каталог с правом записи. `make trino` открывает его без имени пользователя (`Makefile:86` (`trino`)), поэтому сессия попадает в строку «все остальные» таблицы доступа и получает все права на таблицы `lake`. Процедуры таблиц `expire_snapshots`, `remove_orphan_files` и `optimize` в `lake` проходят при любых правилах, а первые две удаляют файлы ([OPERATIONS, Access control](../../../OPERATIONS.md#access-control)).

### Шаги запроса { #query-steps }

1. Подключитесь к `lake_ro`. В Trino нет аутентификации, имя пользователя это только метка (`OPERATIONS.md:72` (`label`)). Берите имя `superset`: правила дают ему `select` на таблицы gold и больше ничего. Запускайте команду из корня репозитория: она читает `.env` и `docker/compose.yaml`, поэтому `.env` должен существовать.

    ```
    docker compose --env-file .env -f docker/compose.yaml exec trino trino --user superset --catalog lake_ro --schema gold
    ```

    Проверка: открывается интерактивное приглашение (его точный текст не записан, `Not proven`). В приглашении каждый запрос заканчивается `;` (Trino CLI). Для одного запроса без приглашения добавьте `-T` после `exec` и `--execute "<select>"` в конец; вывод это CSV в кавычках.

2. Покажите таблицы gold.

    ```
    select table_name from lake_ro.information_schema.tables where table_schema = 'gold' order by 1
    ```

    Проверка: 8 таблиц gold видны пользователю `superset`, см. [Запрос 0](query-gold.md#query-0-the-gold-tables).

3. Прочитайте продажи последних дней из витрины.

    ```
    select purchase_date, seller_state, orders_count, canceled_orders, gmv
    from mart_daily_sales order by purchase_date desc, gmv desc limit 5
    ```

    Проверка: 5 строк, см. [Запрос 1](query-gold.md#query-1-sales-per-day-and-seller-state). Самая новая дата это дата реплея, а не сегодняшняя.

4. Прочитайте самые новые заказы.

    ```
    select order_id, order_status, order_purchase_timestamp, customer_state, items_value, payment_value
    from fct_orders order by order_purchase_timestamp desc limit 5
    ```

    Проверка: 5 строк, см. [Запрос 2](query-gold.md#query-2-the-newest-orders). В `fct_orders` одна строка на живой заказ (`dbt/models/marts/_core.yml:4` (`live`)).

5. Прочитайте позиции и отбросьте мягко удалённые.

    ```
    select order_id, order_item_id, product_category, seller_state, price, freight_value, is_deleted
    from fct_order_items where not is_deleted order by order_id, order_item_id limit 5
    ```

    Проверка: 5 строк, в каждой `is_deleted` равно `false`, см. [Запрос 3](query-gold.md#query-3-live-items). Удаления мягкие: `fct_order_items` хранит удалённые позиции, «kept for canceled GMV; live metrics filter it» (`dbt/models/marts/_core.yml:115` (`filter`)). Без `where not is_deleted` сумма по `price` считает и удалённые позиции. Это ещё не GMV. GMV также отбрасывает заказы со статусом `canceled` или `unavailable` ([Бизнес-метрики, Фильтры](../data/metrics.md#filters)): для суммы по `price` пишите `where not is_deleted and order_status not in ('canceled', 'unavailable')` или читайте `gmv` из `mart_daily_sales`. В `mart_daily_sales` `gmv` и `freight_value` считают живые позиции заказов, которые не `canceled` и не `unavailable` (`dbt/models/docs.md:9` (`GMV`), `dbt/models/marts/_marts.yml:39` (`Freight`)); `canceled_gmv` считает все позиции отменённых заказов, удалённые тоже (`dbt/models/docs.md:19` (`Canceled`)). `orders_count` там считает живые заказы всех статусов, отменённые тоже, и относит заказ к штату каждого его продавца, по удалённым позициям тоже (`dbt/models/marts/_marts.yml:32` (`deleted`)); заказ с продавцами в двух штатах попадает в обе строки. Поэтому сумма `orders_count` по штатам больше числа заказов дня; число заказов считайте как `count(*)` по `fct_orders`.

6. Всегда добавляйте `limit` или `where` по дате. Запрос без лимита вернёт все строки таблицы. По той же причине Superset ограничивает результат 10000 строками, см. ниже. В SQL Lab пишите таблицу как `gold.fct_orders` или выберите схему `gold` в редакторе; в сессии CLI из шага 1 схема уже задана.

### Superset SQL Lab { #superset-sql-lab }

То же чтение доступно в браузере, в Superset SQL Lab, без терминала. База `Lakehouse (Trino lake_ro)` подключается как `trino://superset@trino:8080/lake_ro` (`OPERATIONS.md:463` (`superset`)).

- Разрешено: `select` на `fct_*`, `dim_*` и `mart_*` в `lake_ro.gold` (`OPERATIONS.md:503` (`select`)). SQL Lab открыт для этой базы (`docker/superset/dashboards/databases/Lakehouse_Trino_lake_ro.yaml:4` (`expose_in_sqllab`)).
- Запрещено: DML (`docker/superset/dashboards/databases/Lakehouse_Trino_lake_ro.yaml:8` (`allow_dml`)) и CTAS (`docker/superset/dashboards/databases/Lakehouse_Trino_lake_ro.yaml:6` (`allow_ctas`)). Trino отклоняет и промежуточные представления `stg_*` и `int_*`, и seed `category_translation` (`OPERATIONS.md:319` (`stg_`)).
- Лимиты: 10000 строк на результат (`docker/superset/superset_config.py:24` (`SQL_MAX_ROW`)); данные графиков кэшируются на 300 с, поэтому график может отставать на это время (`OPERATIONS.md:499` (`300`)).
- Периоды: относительные периоды вроде «Last quarter» считаются от якоря данных `SUPERSET_DATA_ANCHOR`, а не от сегодняшнего дня (`docker/superset/superset_config.py:100` (`DEFAULT_RELATIVE_START_TIME`), умолчание `2026-07-01` в `docker/compose.yaml:775` (`SUPERSET_DATA_ANCHOR`)). Ваш запрос «за прошлый квартал» должен брать те же даты, см. [Дашборд](../data/dashboard.md).

### Из своего SQL-клиента { #from-your-own-sql-client }

Trino опубликован на хосте, поэтому клиент вне Docker читает gold без `docker compose exec`. Стенд должен работать (профиль `query`). Настройки:

| Настройка | Значение | Где записано |
|---|---|---|
| Хост | `127.0.0.1` | `.env.example:6` (`BIND_IP`); умолчание профиля dbt то же, `dbt/profiles.yml:9` (`127.0.0.1`). Ваш `.env` может отличаться: руководство его не читало |
| Порт | `8080` | `docker/compose.yaml:485` (`8080`), `dbt/profiles.yml:10` (`8080`) |
| Пользователь | `superset` | метка, пароля нет (`OPERATIONS.md:72` (`label`)) |
| Каталог и схема | `lake_ro`, `gold` | как в CLI шага 1 |

Строка JDBC в формате драйвера Trino: `jdbc:trino://127.0.0.1:8080/lake_ro/gold?user=superset`. Эту строку не запускали: JDBC-клиент не пробовали, `Not proven`. Запускали 2026-12-08 в 11:05 UTC с хоста обычный HTTP без пароля: `curl -s 127.0.0.1:8080/v1/info` ответил `"starting":false`, а этот скрипт на Python (только стандартная библиотека) выполнил `select` от пользователя `superset` в `lake_ro.gold`. Если запрос упал, скрипт печатает текст ошибки и выходит с кодом 1; с опечаткой в имени таблицы (`fct_order`) он напечатал `line 1:22: Table 'lake_ro.gold.fct_order' does not exist` (2026-12-08 UTC):

```
import json, sys, urllib.request
def run(sql):
    req = urllib.request.Request("http://127.0.0.1:8080/v1/statement", data=sql.encode(), method="POST",
        headers={"X-Trino-User": "superset", "X-Trino-Catalog": "lake_ro", "X-Trino-Schema": "gold"})
    page, rows = json.load(urllib.request.urlopen(req)), []
    while True:
        if "error" in page:
            sys.exit(page["error"]["message"])
        rows += page.get("data", [])
        if "nextUri" not in page:
            return rows
        page = json.load(urllib.request.urlopen(page["nextUri"]))
print(run("select count(*) from fct_orders"))
```

Пример вывода, 2026-12-08 UTC:

```
[[96358]]
```

Число это количество строк `fct_orders` в тот день. Другие клиенты (DBeaver, пакет Python `trino`) здесь не пробовали, `Not proven`; им нужны те же пять настроек. Любой, кто достучится до порта 8080, может указать любое имя пользователя, см. [Что пишет данные и кто согласует](query-gold.md#what-writes-data-and-who-approves).

### Насколько свежие данные { #how-fresh-is-the-data }

Три запроса только на чтение отвечают на вопрос «насколько стара эта цифра». Запущены 2026-12-08 в 11:04 UTC от пользователя `superset`; пример вывода, 2026-12-08 UTC.

1. Когда dbt последний раз писал таблицу, из метатаблицы Iceberg у `fct_orders`. Правила разрешают `superset` её читать, потому что имя подходит под `fct_.*` (`docker/trino/etc/rules.json:12` (`fct`)).

    ```
    select max(committed_at) from "fct_orders$snapshots"
    ```

    ```
    "2026-11-20 20:28:20.248 UTC"
    ```

    Это время коммита самого нового снимка: последняя сборка gold, записавшая `fct_orders`.

    Тот же запрос к инкрементной `mart_daily_sales` может показать старую дату, хотя витрина актуальна: прогон пишет снимок, только когда изменилась хотя бы одна дата. Для этой витрины сравните её отметку `source_updated_at` (`dbt/models/marts/_marts.yml:44` (`source_updated_at`)) с `updated_at` у `fct_orders` (`dbt/models/marts/mart_daily_sales.sql:30` (`updated_at`)). Запущено 2026-12-11 от пользователя `superset`; данные стоят, пока реплей не идёт:

    ```
    select (select max(source_updated_at) from mart_daily_sales) as mart_watermark, (select max(updated_at) from fct_orders) as orders_updated
    ```

    ```
    "2026-11-06 16:20:25.939239 UTC","2026-11-06 16:20:25.939239 UTC"
    ```

    Значения равны, значит витрина догнала `fct_orders`, хотя `select max(committed_at) from "mart_daily_sales$snapshots"` отвечает `"2026-11-06 16:20:50.759 UTC"`, на две недели раньше снимка `fct_orders`. Отметка старше `updated_at` значит, что витрина отстаёт; это правило «mart caught up» сверки GMV (`docs/runbooks/dq-checks.md:110` (`caught`)).

2. Насколько новые строки.

    ```
    select max(updated_at) from fct_orders
    ```

    ```
    "2026-11-06 16:20:25.939239 UTC"
    ```

    `updated_at` это самое позднее время изменения заказа, его позиций или платежей (`dbt/models/marts/fct_orders.sql:36` (`greatest`)). Это время обработки, не бизнес-время (`dbt/models/marts/fct_orders.sql:2` (`processing`)). Оно читается из gold, поэтому это последнее изменение, уже попавшее в gold: если `dbt_build` на паузе или красный, значение стоит, хотя silver новее.

3. Где данные кончаются по бизнес-времени.

    ```
    select max(purchase_date) from fct_orders
    ```

    ```
    "2026-07-18"
    ```

    Самая новая дата покупки, дата реплея, не сегодняшний день.

Три значения различаются, и это нормально: здесь gold собран 2026-11-20, последнее изменение строки от 2026-11-06, а последняя покупка от 2026-07-18. Первое отвечает «когда gold писали в последний раз», второе «когда менялись данные, которые уже есть в gold», третье «какой период покрывают цифры». Отстаёт ли gold от silver, этими запросами не видно: это показывает алерт `GoldStaleAtRest` (`observability/prometheus/alerts.yml:172` (`GoldStaleAtRest`), метрика `lakehouse_dq_gold_stale_runs` в `observability/prometheus/alerts.yml:173` (`lakehouse_dq_gold_stale_runs`)) или вопрос владельцу платформы данных.

### Учётные записи и правки в Superset { #accounts-and-edits-in-superset }

В Superset один вход, `admin`, с паролем из `.env` (`README.md:103` (`admin`)). На стенде, который поднимали не вы, спросите пароль у владельца платформы данных. Модель записана в решении: один пользователь на одном ноутбуке (`DECISIONS.md:537` (`laptop`)). Все, кто входит, работают под одним пользователем: личных учётных записей нет. Бандл импортируется с `overwrite=True` (`docker/superset/import_bundle.py:56` (`overwrite`)): правка графика или датасета бандла в интерфейсе заменяется следующим импортом (`OPERATIONS.md:467` (`overwrite`)). Свою работу делайте в копии графика под другим именем; копию здесь не пробовали, `Not proven`.

## Проверки { #checks }

| Проверка | Ожидается | Что доказывает |
|---|---|---|
| Шаг 1 | интерактивное приглашение | стенд и каталог доступны |
| Шаг 2 | 8 имён из [Запроса 0](query-gold.md#query-0-the-gold-tables) | вы в `lake_ro.gold` |
| `uv run pytest tests/unit/test_trino_access.py -q` | код 0, `passed` (точная последняя строка не записана, `Not proven`) | правила и `lake_ro.properties` такие, как сказано в руководстве; тест не запускает Trino (`OPERATIONS.md:327` (`does`)) |
| `uv run pytest tests/unit/test_superset_bundle.py -q` | код 0, `passed` (точная последняя строка не записана, `Not proven`) | у базы Superset нет флагов записи (`tests/unit/test_superset_bundle.py:48` (`test_database_allows_no_writes`)) |

Ограничения действуют дважды: через правила доступа и через коннектор только для чтения. Где и как: [OPERATIONS, Access control](../../../OPERATIONS.md#access-control). Пробовать тут нечего: руководство только читает.

## Что пишет данные и кто согласует { #what-writes-data-and-who-approves }

- Каждый шаг этого руководства это `select`. Он ничего не пишет: ни таблицу, ни файл, ни checkpoint.
- Что аналитику делать нельзя:
    - открывать `make trino` и запускать процедуры таблиц в `lake` (`expire_snapshots`, `remove_orphan_files`, `optimize`). Первые две удаляют файлы, а регулярного бэкапа у lake нет ([OPERATIONS, Access control](../../../OPERATIONS.md#access-control));
    - подставлять `--user dbt` или другое имя с правами на `lake`. В Trino нет аутентификации, поэтому так может сделать любой клиент, дошедший до порта 8080, и правила этому не мешают (`OPERATIONS.md:341` (`Residual`)). Это известный остаточный риск, а не разрешение;
    - менять таблицу gold руками. Gold пишет только dbt, см. [Добавить модель dbt, метрику или колонку gold](add-dbt-model.md#what-writes-data-and-who-approves).
- Одобрение: владелец платформы данных одобряет любую запись в `lake` и любое изменение правил доступа (их читают при старте Trino, нужен перезапуск). Владелец данных одобряет изменённое определение метрики. Чтение через `lake_ro` одобрения не требует.

## Откат { #rollback }

Откатывать нечего: руководство не меняет состояние. Если сессию по ошибке открыли на `lake`, закройте её и откройте `lake_ro` заново. Если в `lake` выполнили запись, остановитесь и сообщите владельцу платформы данных; сами не чините.

## Разобранный пример { #worked-example }

Руководство опирается на три коммита. Коммит `46f5282` добавил каталог `lake_ro` и правила доступа только для пользователя `grafana` (правило `select` на весь `lake_ro.gold`). Коммит `116fb3c` сузил его до таблиц `fct_*`, `dim_*` и `mart_*`: `git show --stat 116fb3c` меняет `docker/trino/etc/rules.json` на 2 строки и добавляет тесты в `tests/unit/test_trino_access.py`. Коммит `bd8ad43` добавил пользователя Trino `superset` с правами `grafana` и базу Superset `Lakehouse (Trino lake_ro)`: в его статистике `docker/superset/dashboards/databases/Lakehouse_Trino_lake_ro.yaml` (14 строк) и `tests/unit/test_superset_bundle.py` (71 строка). `git show --stat 46f5282` показывает 10 файлов, среди них:

| Файл | Изменение | Шаг руководства |
|---|---|---|
| `docker/trino/etc/catalog/lake_ro.properties` | новый файл, 20 строк | Какой каталог |
| `docker/trino/etc/rules.json` | новый файл, 32 строки; позже изменён `116fb3c` (фильтр `fct`, `dim`, `mart`) и `bd8ad43` (пользователь `superset`) | Какой каталог, шаги 2 и 5 |
| `docker/trino/etc/access-control.properties` | новый файл, 7 строк | Какой каталог |
| `tests/unit/test_trino_access.py` | новый файл, 257 строк | Проверки |
| `OPERATIONS.md` | 82 строки: раздел «Access control» | Какой каталог, Что пишет данные |

Вместе три коммита доказывают каталог, правила, базу Superset и тесты, которые их закрепляют. Ни один из них не показывает, как человек выполняет запросы ниже.

Запросы выполнены 2026-12-02 на живом стенде, только чтение, от пользователя `superset` в `lake_ro.gold`. Данные кончаются 2026-07-18, потому что это дата реплея, а не день запуска. Каждый вывод подписан «Пример вывода, 2026-12-02 UTC». Когда реплей сдвинется, числа изменятся.

### Запрос 0, таблицы gold { #query-0-the-gold-tables }

Выполнен в 15:19:07 UTC. Пример вывода, 2026-12-02 UTC:

```
"dim_customers"
"dim_products"
"dim_sellers"
"fct_order_items"
"fct_orders"
"mart_daily_sales"
"mart_delivery_sla"
"mart_seller_performance"
```

### Запрос 1, продажи по дням и штатам продавцов { #query-1-sales-per-day-and-seller-state }

Выполнен в 15:19:14 UTC. Пример вывода, 2026-12-02 UTC (`purchase_date`, `seller_state`, `orders_count`, `canceled_orders`, `gmv`):

```
"2026-07-18","SP","9","0","738.54"
"2026-07-18","RJ","3","0","165.70"
"2026-07-18","MA","1","0","122.99"
"2026-07-18","SC","1","0","89.90"
"2026-07-18","MG","1","0","69.00"
```

### Запрос 2, самые новые заказы { #query-2-the-newest-orders }

Выполнен в 15:19:16 UTC. Пример вывода, 2026-12-02 UTC (`order_id`, `order_status`, `order_purchase_timestamp`, `customer_state`, `items_value`, `payment_value`):

```
"569cb3533c4e55e00e6194974c746ec0","approved","2026-07-18 04:47:13.898000","SP","55.00","62.65"
"7b35b8f7e47a6895e3fc370d47dde02d","created","2026-07-18 03:29:46.898000","SP","124.99","143.08"
"e406f3cf4b3e23077d22eb4346d6471c","approved","2026-07-18 03:05:20.898000","SP","65.90","84.46"
"aa55fe8ca349feb37768777a5908d285","approved","2026-07-18 02:55:33.898000","RJ","72.00","88.69"
"dd24afdeaec4b19f1252b69021aa4ab8","approved","2026-07-18 01:23:00.898000","RJ","29.90","37.53"
```

### Запрос 3, живые позиции { #query-3-live-items }

Выполнен в 15:19:18 UTC. Пример вывода, 2026-12-02 UTC (`order_id`, `order_item_id`, `product_category`, `seller_state`, `price`, `freight_value`, `is_deleted`):

```
"00010242fe8c5a6d1ba2dd792cb16214","1","cool_stuff","SP","58.90","13.29","false"
"00018f77f2f0320c557190d7a144bdd3","1","pet_shop","SP","239.90","19.93","false"
"000229ec398224ef6ca0657da4fc703e","1","furniture_decor","MG","199.00","17.87","false"
"00024acbcdf0a6daa1e931b038114c75","1","perfumery","SP","12.99","12.79","false"
"00042b26cf59d7ce69dfabb4e55b4fd9","1","garden_tools","PR","199.90","18.14","false"
```

Что пример не покрывает:

- SQL Lab: в браузере ни один запрос не запускали. Лимиты и флаги выше взяты из файлов и `tests/unit/test_superset_bundle.py`. Как сессия: `Not proven`. Проверьте на стенде: откройте SQL Lab на базе `Lakehouse (Trino lake_ro)` и выполните шаг 3.
- Отклонённая запись в `lake_ro`: команды есть в OPERATIONS, это руководство их не запускало.

## Статус { #status }

| Часть | Метка |
|---|---|
| Файлы, правила, каталог и флаги Superset | Implemented: файлы существуют |
| Правила и свойства `lake_ro` закреплены тестами | Verified: их покрывают `tests/unit/test_trino_access.py` и `tests/unit/test_superset_bundle.py`, образцы `46f5282`, `116fb3c` и `bd8ad43`; тесты не запускают Trino |
| Шаги со 2 по 5 | Measured: четыре `select` от 2026-12-02 (15:19 UTC) выполнены на живом стенде через `exec -T ... --execute` и вернули строки выше как CSV в кавычках |
| Шаг 1, интерактивная сессия | Not proven: её не запускали; вывод это таблица, а не CSV. Проверьте, открыв сессию и выполнив шаг 2 |
| Сессия Superset SQL Lab | Not proven: запуска в браузере не было; проверка описана выше |
| Что сделает запись в `lake` | Not proven здесь намеренно: руководство её никогда не запускает |
| Подключение с хоста, три запроса свежести | Measured: проверка по HTTP и три `select` выполнены 2026-12-08 (11:04 и 11:05 UTC); JDBC и другие клиенты Not proven |

Метки определены в [Архитектура, Метки статуса](../architecture/index.md#status-labels).
