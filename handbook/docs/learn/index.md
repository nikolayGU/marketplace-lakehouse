# Учебный маршрут

Десять уроков с одним сквозным сюжетом: один заказ проходит всю платформу, от строки в PostgreSQL до графика в Superset. Читатель: ученик, который хочет понять и объяснить каждое решение. Уроки идут по порядку.

У каждого урока в шапке уровень, цель и что нужно знать заранее. Дальше: что происходит и почему так; схема; команды только на чтение (`make verify-fast`, `make reconcile`, `select` в Trino, `make kafka-topics`, `make kafka-groups`, просмотр DAG без запуска) с примером вывода и датой; самопроверка; 3-5 вопросов; ссылки в справочник и в вопросы [interview notes](../../../docs/interview-notes.md).

Шесть уроков глубокие: они разбирают CDC, Kafka, Spark и Iceberg. В них есть ещё три раздела: «Как это устроено вообще» со ссылками на официальную документацию, «Как сделано у нас» со ссылками на код и решения, «Что будет, если» со ссылками на сценарии отказов.

## План

| # | Урок | Вид |
|---|---|---|
| 1 | Платформа: безопасный запуск и результат, витрина GMV по дням в gold | короткий |
| 2 | Источник: заказ в Postgres, реплей Olist, сдвиг дат | короткий |
| 3 | CDC: WAL, логическая репликация, слот, publication, Debezium; как изменение становится событием | глубокий |
| 4 | Kafka: топик, ключ, партиция, offset, хранение, группы; Kafka Connect | глубокий |
| 5 | Spark Structured Streaming и bronze: micro-batch, checkpoint, журнал с повторами | глубокий |
| 6 | Iceberg изнутри: каталог Lakekeeper, метаданные, снимки, манифесты, файлы в MinIO | глубокий |
| 7 | Silver: MERGE по ключу и старшему LSN, AvailableNow, мягкие удаления, quarantine, merge-on-read и обслуживание таблиц | глубокий |
| 8 | Как проверяется правильность: verify, reconcile, fingerprints, dq_checks | короткий |
| 9 | Дальше по потоку: dbt на Trino, Airflow, BI только на чтение | короткий |
| 10 | Отказ и восстановление: один сценарий из [failure scenarios](../../../docs/failure-scenarios.md) через CDC, Kafka, Spark и Iceberg, без запуска chaos | глубокий |

Упражнения, которые меняют данные (chaos, реплей, `make silver`, `make iceberg-demo`, `make watermark-demo`), в уроках только описаны: условия, последствия, отдельный ручной запуск после явного согласования.

## Sources

- [README](../../../README.md)
- [ARCHITECTURE](../../../ARCHITECTURE.md)
- [OPERATIONS](../../../OPERATIONS.md)
- [DECISIONS](../../../DECISIONS.md)
- [evidence](../../../docs/evidence.md)
- [interview notes](../../../docs/interview-notes.md)
- [failure scenarios](../../../docs/failure-scenarios.md)

Страницы уроков: запланировано.
