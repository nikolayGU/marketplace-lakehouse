# Урок 10. Отказ и восстановление, сценарий 2b

Уровень: продвинутый

Вид: глубокий

Нужно знать: уроки [3](03-cdc.md), [4](04-kafka.md), [5](05-spark-bronze.md), [6](06-iceberg.md), [7](07-silver.md), [8](08-checks.md)

Цель: объяснить на примере жёсткой остановки Kafka Connect, откуда берутся повторы событий, почему bronze их принимает, чем silver их отбрасывает и чем `reconcile` это доказывает, и не называть такой конвейер сквозным exactly-once.

## Что происходит и почему так

Один отказ проходит все слои. Сценарий «2b. Kafka Connect killed» описан в [failure-scenarios.md](../../../docs/failure-scenarios.md) (`docs/failure-scenarios.md:111` (`2b`)). Контейнер Connect убивают командой `docker kill`: завершающий обработчик не запускается, последний сброс offset не делается. Через 5 секунд контейнер запускают снова.

Что видно по слоям:

1. **Connect и Kafka.** Connect раз в 60 секунд сохраняет (сбрасывает, flush) offset источника: у Debezium это позиция в WAL с LSN, она лежит в служебном топике `connect-offsets` и не равна Kafka offset записи. После рестарта он продолжает с последнего сохранённого offset, поэтому всё, что было отправлено в Kafka после него, уходит второй раз. У повтора новый Kafka offset и тот же LSN.
2. **Bronze.** Повторы попадают в таблицу как новые записи. Bronze по контракту at-least-once: дубли по `(source_table, key, lsn)` ожидаемы ([ADR-007](../../../DECISIONS.md), `DECISIONS.md:113` (`ADR-007`)).
3. **Silver.** Слияние оставляет одну строку на ключ и не меняет строку при равном LSN ([ADR-021](../../../DECISIONS.md), `DECISIONS.md:303` (`ADR-021`)).
4. **Сверка.** `reconcile` сравнивает Postgres и silver по семи таблицам и подтверждает равенство.

Потерь нет. Документ сценария объясняет это так: и сохранённый offset, и позиция слота стоят позади того, что дошло до Kafka (`docs/failure-scenarios.md:130` (`behind`)). Это объяснение проекта: роль слота официальные страницы прямо не описывают (ниже, «Слот и крах сервера»), а результат подтверждает сверка после прогона. Повторы есть, и их число зависит от времени с последнего сброса offset: прогон 07.10.2026 дал 253 повторных события после остановки примерно через 9 секунд после сброса, прогон 26.09.2026 дал 11 после остановки через 2 секунды (оба факта в разделе 2b `docs/failure-scenarios.md`).

Запасной пример для сравнения: сценарий 1 «Spark bronze killed mid-batch» (`docs/failure-scenarios.md:31` (`Spark`)). Там убивают Spark, а не Connect. Позиция берётся из checkpoint, поэтому повторов offset в bronze нет: незавершённый микропакет проигрывается заново, а уже записанная эпоха пропускается.

## Схема

[![D14, сценарии отказов и восстановления](../diagrams/d14-failures/enterprise.svg)](../diagrams/d14-failures/enterprise.svg)

Схема [D14](../diagrams/d14-failures/enterprise.svg) рисует четыре сценария, по колонке на каждый: симптом, алерт и runbook, диагностика, действие, проверка, измеренный результат и отдельная рамка для шага, который решает человек. Это сценарии 1, 6, 7 и 10b. Сценария 2b на схеме нет (`handbook/docs/diagrams/d14-failures/facts.md:67` (`2b`)). Читайте колонку сценария 1 как образец: тот же порядок шагов (симптом, диагностика, действие, проверка) проходит и 2b. Отличие в алерте: остановка короче `for: 1m` у `ConnectorNotRunning` его не вызывает (`docs/failure-scenarios.md:122` (`ConnectorNotRunning`)); документ сценария ждёт `ContainerRestarting` для `kafka-connect`, проверено это на Postgres и Kafka в сценариях 5 и 8 (`docs/failure-scenarios.md:123` (`ContainerRestarting`)).

## Как это устроено вообще

**Debezium при сбое.** Документация Debezium 3.5 (раздел про PostgreSQL, [когда что-то идёт не так](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#postgresql-when-things-go-wrong)) говорит: когда система работает штатно или ею аккуратно управляют, Debezium доставляет каждую запись об изменении ровно один раз; при сбое события не теряются, но во время восстановления возможны повторы, и в таких нештатных ситуациях Debezium, как и Kafka, даёт доставку at least once. Другой раздел той же страницы: при падении процесса Connect задачи завершаются без записи последних offset, замена стартует с последнего записанного и может выдать часть тех же событий; дедуплицировать их можно по LSN ([Kafka Connect process crashes](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#postgresql-kafka-connect-process-crashes)).

**Когда Connect коммитит offset.** Kafka Connect 4.2 сбрасывает offset задач периодически: параметр воркера `offset.flush.interval.ms`, по умолчанию 60000 мс ([Kafka 4.2, kafka-connect-configs](https://kafka.apache.org/42/configuration/kafka-connect-configs/#connectconfigs_offset.flush.interval.ms)). Offset источников хранятся в топике из `offset.storage.topic` ([там же](https://kafka.apache.org/42/configuration/kafka-connect-configs/#connectconfigs_offset.storage.topic)). Значит события, которые коннектор отправил после последнего сброса, после жёсткой остановки могут уйти в Kafka второй раз (Debezium: «might generate some of the same change events», ссылка выше).

**Exactly-once в Connect выключен по умолчанию.** Для source-коннекторов он включается параметром воркера `exactly.once.source.support` и работает только в режиме distributed, а коннектор сам должен его поддерживать ([Kafka 4.2, user guide, Source connectors](https://kafka.apache.org/42/kafka-connect/user-guide/#source-connectors)). Debezium 3.5 пишет, что его коннектор PostgreSQL умеет участвовать в этом режиме (у воркера `exactly.once.source.support=enabled`, у коннектора `exactly.once.support=required`), а без него сам называет свою гарантию at-least-once ([Debezium 3.5, Exactly once delivery](https://debezium.io/documentation/reference/3.5/configuration/eos.html)). В проекте режим не включён (ниже, «Как сделано у нас»).

**Слот и крах сервера.** PostgreSQL 17: логический слот в штатной работе выдаёт каждое изменение один раз. Позицию слота сервер сохраняет только на checkpoint, поэтому после краха самого PostgreSQL слот может вернуться к более раннему LSN, и после рестарта сервера недавние изменения придут снова; не навредить повтором должен клиент ([PostgreSQL 17, replication slots](https://www.postgresql.org/docs/17/logicaldecoding-explanation.html#LOGICALDECODING-REPLICATION-SLOTS)). В сценарии 2b падает Connect, а не PostgreSQL, так что этот абзац про другой отказ. Как именно Debezium сочетает позицию слота и сохранённый offset, официальные страницы прямо не описывают, поэтому урок на это не опирается.

**Checkpoint Spark и `availableNow`.** Spark 3.5.9: движок пишет диапазон offset каждого триггера в checkpoint и журналы упреждающей записи, и по этим записям запрос после сбоя продолжает с того же места ([Fault tolerance semantics](https://spark.apache.org/docs/3.5.9/structured-streaming-programming-guide.html#fault-tolerance-semantics), [Recovering from failures with checkpointing](https://spark.apache.org/docs/3.5.9/structured-streaming-programming-guide.html#recovering-from-failures-with-checkpointing)). Триггер `availableNow` обрабатывает всё доступное и сам останавливается ([Triggers](https://spark.apache.org/docs/3.5.9/structured-streaming-programming-guide.html#triggers)).

**Идемпотентный приёмник.** Та же страница Spark 3.5.9: воспроизводимый источник и идемпотентный приёмник позволяют получить end-to-end exactly-once, но это условие, а не безусловная гарантия. Идемпотентность означает: повторное применение того же изменения оставляет тот же результат. На этом строится эффект, а не доставка.

## Как сделано у нас

Доставка в проекте at-least-once на каждом участке (Debezium, Kafka, bronze). Конечное состояние silver совпадает с источником за счёт идемпотентного слияния по LSN: это называется effectively-once ([ARCHITECTURE.md, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)). Сквозного exactly-once нет.

Настройки Connect в репозитории не трогают интервал: `offset.flush.interval.ms` и `exactly.once.source.support` в `docker/compose.yaml` и `connect/` не заданы, действуют значения по умолчанию (60 с, выключено). Документ сценария называет 60 с прямо (`docs/failure-scenarios.md:118` (`offset.flush.interval.ms`)). Слот: `connect/shop-connector.json:14` (`shop_slot`).

Что отбрасывает повторы:

- `streaming/spark_jobs/silver_upsert.py:132` (`latest_per_key`): из пакета берётся одна строка на ключ, новейшая по LSN.
- `streaming/spark_jobs/silver_upsert.py:158` (`newer`): условие слияния. Строка заменяется, только если у цели нет LSN или LSN события больше. Равный LSN (повтор) ничего не меняет.
- `streaming/spark_jobs/silver_upsert.py:325` (`availableNow`): silver запускается как короткое задание, а не как постоянный поток ([ADR-007](../../../DECISIONS.md), `DECISIONS.md:113` (`ADR-007`)).

Что проверяет:

- `scripts/chaos/lib.sh:234` (`bronze_offsets_ok`): ни один Kafka offset не встречается в bronze дважды и нет дыр между первым и последним offset партиции.
- `scripts/chaos/lib.sh:264` (`reconcile`): по семи таблицам сравнивает Postgres и silver (строки, ключи, суммы decimal, значения колонок).
- `scripts/chaos/lib.sh:296` (`lsn_duplicates_since`): считает события, которые bronze держит больше одного раза с тем же LSN.

Сам сценарий 2b: `scripts/chaos/connect-restart.sh` с `MODE=kill`. Он играет 180-секундный всплеск реплея (`scripts/chaos/connect-restart.sh:20` (`replay_burst`)), через 90 секунд убивает контейнер (`scripts/chaos/connect-restart.sh:37` (`kill`)), ждёт, пока коннектор снова RUNNING и слот подключён, а bronze догонит Kafka. Затем считает повторы (`scripts/chaos/connect-restart.sh:63` (`lsn_duplicates_since`)), запускает слияние silver (`scripts/chaos/connect-restart.sh:76` (`merge_silver`)) и сверку (`scripts/chaos/connect-restart.sh:77` (`reconcile`)). Скрипт выходит с кодом 1 как «неопределённый» в трёх случаях: всплеск кончился раньше убийства, по одну сторону от убийства не было событий CDC, убийство не породило ни одного повтора (пришлось сразу после сброса offset) (`scripts/chaos/connect-restart.sh:70` (`inconclusive`)).

Решения: [ADR-007](../../../DECISIONS.md) (bronze добавляет, гарантия от дублей живёт в silver), [ADR-008](../../../DECISIONS.md) (`DECISIONS.md:131` (`ADR-008`), bronze хранит payload как JSON, поэтому не падает от содержимого), [ADR-021](../../../DECISIONS.md) (`DECISIONS.md:303` (`ADR-021`), слияние по LSN идемпотентно), [ADR-019](../../../DECISIONS.md) (`DECISIONS.md:253` (`ADR-019`), начало топиков, удалённое retention, восстанавливается инкрементальным снимком).

Измерения (раздел 2b и [evidence](../../../docs/evidence.md#adr-007-duplicates-across-restarts)): 07.10.2026 остановка пришлась примерно через 9 секунд после сброса offset, 253 события пришли дважды (orders 173 на 152 ключах, order_items 40, payments 39, reviews 1), живые счётчики всех семи таблиц silver совпали с Postgres. Коннектор возобновился через 26 секунд после `docker start`.

## Что будет, если

- **Простой дольше retention Kafka.** Важно, что стоит. Стоит коннектор (сценарий 6, `docs/failure-scenarios.md:312` (`30`)): в Kafka ничего не приходит, в слоте копится WAL. Стоит Kafka (сценарий 8): потерь нет, пока простой короче retention (24 ч) и слот жив (`docs/failure-scenarios.md:411` (`retention`)). Стоит потребитель, Spark bronze, дольше retention: непрочитанное удаляется, Spark падает на `failOnDataLoss`, пропущенную историю восстанавливает `make cdc-snapshot`, решение пропустить потерянные offset принимает владелец ([runbook spark-stalled](../../../docs/runbooks/spark-stalled.md)). Chaos-прогона «дольше 24 ч» нет, но живой случай был: 22.09.2026 стек 26 часов работал без читателя Kafka, retention удалил начальный снимок, историю вернул инкрементальный снимок (`DECISIONS.md:255` (`26 hours`)).
- **Убит Spark bronze.** Сценарий 1 (`docs/failure-scenarios.md:31` (`Spark`)): позиция из checkpoint, повторов offset нет. Уже записанная эпоха пропускается, это воспроизводит `tests/unit/test_iceberg_sink.py:129` (`test_replayed_epoch_is_skipped`), на живом стенде оба убийства пришлись до фазы записи.
- **Убит silver между двумя таблицами.** Сценарий 10b (`docs/failure-scenarios.md:446` (`10b`)): слияние перезапускается повтором Airflow, bronze append-only, слияние по ключу, silver выравнивается с Postgres. Скрипт и его проверки покрыты `tests/unit/test_chaos_silver_kill.py:218` (`test_kill_and_retry_that_heals_ends_ok`).

## Команды на чтение

Ничего не меняют. Дата стенда: 04.12.2026, время UTC.

`make connector-status` показывает состояние коннектора и задачи:

```
04.12.2026 17:04 UTC
$ make connector-status
curl -s http://127.0.0.1:8083/connectors/shop-connector/status | python3 -m json.tool
{
    "name": "shop-connector",
    "connector": {
        "state": "RUNNING",
        "worker_id": "172.18.0.17:8083",
        "version": "3.5.2.Final"
    },
    "tasks": [
        {
            "id": 0,
            "state": "RUNNING",
            "worker_id": "172.18.0.17:8083",
            "version": "3.5.2.Final"
        }
    ],
    "type": "source"
}
```

`make reconcile` сверяет Postgres и silver:

```
04.12.2026 17:04 UTC
$ make reconcile | tail -12
customers    postgres    99441  silver    99441  rows ok   keys ok   sums -  values ok
order_items  postgres   109191  silver   109191  rows ok   keys ok   sums ok (13185717.93 2185367.16)  values ok
orders       postgres    96358  silver    96358  rows ok   keys ok   sums -  values ok
payments     postgres   100727  silver   100727  rows ok   keys ok   sums ok (15546020.44)  values ok
products     postgres    32951  silver    32951  rows ok   keys ok   sums -  values ok
reviews      postgres    93494  silver    93494  rows ok   keys ok   sums -  values ok
sellers      postgres     3095  silver     3095  rows ok   keys ok   sums -  values ok
```

## Упражнение с записью

Только описание, не запускать без согласия владельца стенда.

Команда: `MODE=kill make chaos-connect-restart`. Цель `chaos-%` в `Makefile` запускает `scripts/chaos/<имя>.sh`, значит это `scripts/chaos/connect-restart.sh`.

- **Что делает с контейнерами.** Выполняет `docker kill` контейнера Connect, через 5 секунд `docker start`. Параллельно играет реплей-всплеск 180 секунд на скорости 720x (`CHAOS_REPLAY_SPEED`). Если скрипт упадёт после `kill`, ловушка всё равно запускает Connect.
- **Что пишет в данные.** Реплей пишет события в Postgres и двигает виртуальные часы реплея примерно на 36 виртуальных часов (180 с на 720x, `docs/failure-scenarios.md:82` (`36`)): это расход бюджета реплея, часы назад не откатываются. Connect пишет события в топики Kafka и свои offset в `connect-offsets`; после `kill` часть событий уходит в топики второй раз с новым Kafka offset. Bronze дописывает всё это, включая повторы с тем же LSN. Слияние (`scripts/chaos/lib.sh:138` (`merge_silver`)) при работающем `airflow-scheduler` запускает DAG `silver_upsert`, и по его Asset (`airflow/dags/silver_upsert.py:56` (`Asset`)) `dbt_build` (`airflow/dags/dbt_build.py:15` (`Asset`)) перестраивает gold; при остановленном scheduler это `make silver`, только silver.
- **Сколько длится.** Всплеск 180 секунд, `kill` на 90-й секунде; ожидание коннектора и слота (до 180 секунд каждое) идёт, пока всплеск ещё играет. После всплеска догон bronze до 300 секунд, затем слияние silver (через Airflow скрипт ждёт до 900 секунд) и `reconcile`. Полное время прогона 2b в источниках не указано.
- **Как проверить.** Скрипт сам печатает повторы с тем же LSN и таблицу `reconcile`; ожидание: повторы есть, `reconcile` без `DIFF`. После прогона: `make connector-status` (RUNNING) и `make verify-fast`. Сразу после `docker start` статус может ещё показывать `RUNNING` из записей убитого воркера. Надёжнее слот: в `pg_replication_slots` слот `shop_slot` активен с новым `active_pid` (`scripts/chaos/lib.sh:254` (`slot_reattached`)).
- **Как убрать за собой.** Повторы в bronze не удаляются: это журнал приёма, он append-only. Убрать нужно только одно: убедиться, что контейнер Connect работает (`docker ps`). Удаления данных, томов и контейнеров в уроке не предлагаются, они требуют согласия владельца платформы данных.
- **Согласие.** `make chaos-*`, реплей, `make silver` и запись в silver и bronze относятся к действиям, которые требуют согласия владельца платформы данных. Скрипт откажется стартовать, если на порту 8000 уже отвечает другой реплеер (код 2, `docs/failure-scenarios.md`, вступление к сценариям).

## Самопроверка

До запуска `make reconcile` предскажите: в каждой строке `rows`, `keys` и `values` будут `ok`, а число строк в Postgres и в silver совпадёт. Сверьте: столбцы `postgres` и `silver` равны, `sums` у таблиц без денег прочерк. Если где-то `DIFF`, это стоп и разбор, а не повод править проверку.

До `make connector-status` предскажите состояние коннектора и задачи после нормальной работы: `RUNNING` у обоих. Если после `docker kill` посмотреть сразу, REST Connect может быть недоступен: контейнер не поднимет политика перезапуска, ручная остановка её не запускает (`docs/failure-scenarios.md:122` (`restarted`)).

Ответ проекта на вопрос 5 из раздела «Вопросы»: нет. Ни один компонент не даёт exactly-once: Debezium и Kafka at-least-once, Spark может перезапустить пакет. Конечное состояние верно, потому что приёмники идемпотентны. Условия: Kafka retention и слот переживают любой простой потребителя, у источника один писатель на ключ, восстановленный checkpoint согласован с таблицей. Это effectively-once, а не транзакционный exactly-once.

## Вопросы

1. После жёсткой остановки Connect в bronze появились записи с тем же LSN и новым Kafka offset. Откуда они и почему это не потеря и не ошибка?
2. Чем silver отличает повтор от нового изменения? Что произойдёт, если сравнивать не LSN, а время обработки?
3. Почему при `docker restart` (сценарий 2a, [сценарии отказов](../../../docs/failure-scenarios.md#2a-kafka-connect-restart)) повторов обычно нет, а при `docker kill` есть? При нарушении какого из двух условий (остановка в пределах 10 с, финальный сброс в пределах `offset.flush.timeout.ms`, `docs/failure-scenarios.md:105` (`stop`)) SIGTERM-рестарт тоже даст повторы?
4. Какие условия Spark 3.5.9 называет для end-to-end exactly-once, и почему проект не заявляет его, хотя silver и совпадает с источником?
5. Вопрос 15 из [interview notes](../../../docs/interview-notes.md) (раздел «Idempotency and exactly-once»): «Is the pipeline exactly-once?»

## Ссылки

- Справочник: [Выполнение](../architecture/runtime.md), [Тесты и проверки](../engineering/tests.md)
- Уроки: [3. CDC](03-cdc.md), [4. Kafka](04-kafka.md), [5. Spark и bronze](05-spark-bronze.md), [7. Silver](07-silver.md), [8. Проверки](08-checks.md)
- Документы репозитория: [Сценарии отказов](../../../docs/failure-scenarios.md), [evidence, ADR-007](../../../docs/evidence.md#adr-007-duplicates-across-restarts), [ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once), [OPERATIONS](../../../OPERATIONS.md), [DECISIONS](../../../DECISIONS.md), [interview notes](../../../docs/interview-notes.md)
